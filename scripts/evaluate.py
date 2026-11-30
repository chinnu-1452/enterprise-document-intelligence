import sys
import json
from pathlib import Path

# Add project root to path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.app.config import settings
from backend.app.database import init_db, SessionLocal
from backend.app.models.db_models import Document, DocumentPage
from backend.app.services.document_service import DocumentService
from backend.app.services.pipeline_service import PipelineService
from backend.app.evaluation.metrics import EvaluationMetrics

GROUND_TRUTH_INVOICE = {
    "invoice_number": "INV-2026-8842",
    "invoice_date": "2026-11-10",
    "vendor_name": "Apex Global Technologies Pvt Ltd",
    "customer_name": "Nexus Enterprise Solutions Corp",
    "currency": "INR",
    "subtotal": 450000.0,
    "tax_amount": 81000.0,
    "total_amount": 531000.0,
    "gst_number": "27AABCT9981K1Z2",
}

GROUND_TRUTH_CONTRACT = {
    "contract_id": "AGR-2026-CT-091",
    "contract_title": "Master Services Agreement",
    "effective_date": "2026-01-01",
    "expiration_date": "2027-12-31",
    "governing_law": "State of Delaware, USA",
}

GROUND_TRUTH_FORM = {
    "form_type": "Vendor Registration Form",
    "applicant_name": "Rajesh Kumar Sharma",
    "application_id": "APP-FORM-2026-441",
    "submission_date": "2026-11-15",
}


def run_evaluation():
    print("=" * 70)
    print("    ENTERPRISE DOCUMENT INTELLIGENCE - EVALUATION HARNESS")
    print("=" * 70)

    init_db()
    db = SessionLocal()

    test_cases = [
        ("Invoice Benchmark", settings.SAMPLE_DIR / "sample_invoice.pdf", GROUND_TRUTH_INVOICE),
        ("Contract Benchmark", settings.SAMPLE_DIR / "sample_contract.pdf", GROUND_TRUTH_CONTRACT),
        ("Form Benchmark", settings.SAMPLE_DIR / "sample_form.pdf", GROUND_TRUTH_FORM),
    ]

    report = {"benchmarks": [], "summary": {}}
    f1_list = []
    em_list = []

    for name, file_path, ground_truth in test_cases:
        if not file_path.exists():
            print(f"Skipping {name}: file {file_path.name} not found.")
            continue

        print(f"\n[Evaluating {name}] -> {file_path.name}")
        # Ingest
        content = open(file_path, "rb").read()
        file_hash = "eval_" + file_path.stem
        doc = db.query(Document).filter(Document.file_hash == file_hash).first()
        if not doc:
            doc = Document(
                original_filename=file_path.name,
                file_hash=file_hash,
                file_type="application/pdf",
                file_size_bytes=len(content),
                file_path=str(file_path),
                processing_status="uploaded",
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)
            DocumentService.process_pages(doc, db)

        # Execute extraction pipeline
        run = PipelineService.execute_pipeline(doc.id, db)
        pred_data = run.structured_json

        # Evaluate metrics
        eval_res = EvaluationMetrics.evaluate_field_f1(pred_data, ground_truth)
        f1_list.append(eval_res["f1_score"])
        em_list.append(eval_res["exact_match_ratio"])

        print(f"  Field-Level Precision: {eval_res['precision']*100:.1f}%")
        print(f"  Field-Level Recall:    {eval_res['recall']*100:.1f}%")
        print(f"  Field-Level F1 Score:  {eval_res['f1_score']*100:.1f}%")
        print(f"  Exact Match Ratio:     {eval_res['exact_match_ratio']*100:.1f}%")
        print(f"  Latency:               {run.latency_seconds:.3f} s")

        report["benchmarks"].append({
            "benchmark_name": name,
            "filename": file_path.name,
            "metrics": eval_res,
            "latency_seconds": run.latency_seconds,
            "confidence": run.overall_confidence,
        })

    db.close()

    avg_f1 = sum(f1_list) / len(f1_list) if f1_list else 0.0
    avg_em = sum(em_list) / len(em_list) if em_list else 0.0

    report["summary"] = {
        "macro_average_f1": round(avg_f1, 4),
        "macro_exact_match": round(avg_em, 4),
        "total_benchmarks_evaluated": len(report["benchmarks"]),
    }

    report_path = settings.DATA_DIR / "evaluation_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 70)
    print(f"SUMMARY: Macro F1 = {avg_f1*100:.1f}% | Exact Match = {avg_em*100:.1f}%")
    print(f"Evaluation report written to: {report_path}")
    print("=" * 70)


if __name__ == "__main__":
    run_evaluation()
