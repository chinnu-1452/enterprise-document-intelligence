import sys
import time
from pathlib import Path
import numpy as np

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.app.config import settings
from backend.app.database import init_db, SessionLocal
from backend.app.models.db_models import Document
from backend.app.services.document_service import DocumentService
from backend.app.services.pipeline_service import PipelineService


def run_benchmark(iterations: int = 5):
    print("=" * 70)
    print("    ENTERPRISE DOCUMENT INTELLIGENCE - PERFORMANCE BENCHMARK")
    print("=" * 70)

    init_db()
    db = SessionLocal()

    sample_invoice = settings.SAMPLE_DIR / "sample_invoice.pdf"
    if not sample_invoice.exists():
        print(f"Error: {sample_invoice} not found.")
        return

    # Ingest document
    content = open(sample_invoice, "rb").read()
    doc = db.query(Document).filter(Document.file_hash == "bench_invoice").first()
    if not doc:
        doc = Document(
            original_filename="benchmark_invoice.pdf",
            file_hash="bench_invoice",
            file_type="application/pdf",
            file_size_bytes=len(content),
            file_path=str(sample_invoice),
            processing_status="uploaded",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        DocumentService.process_pages(doc, db)

    page_count = len(doc.pages)
    print(f"Benchmarking Document ID={doc.id} ({page_count} pages) across {iterations} iterations...")

    latencies = []
    for i in range(iterations):
        t0 = time.time()
        run = PipelineService.execute_pipeline(doc.id, db)
        elapsed = time.time() - t0
        per_page = elapsed / page_count
        latencies.append(per_page)
        print(f"  Iteration {i+1}: Total={elapsed:.3f}s | Per Page={per_page:.3f}s")

    db.close()

    arr = np.array(latencies)
    p50 = np.percentile(arr, 50)
    p90 = np.percentile(arr, 90)
    p95 = np.percentile(arr, 95)
    mean_lat = np.mean(arr)

    target_met = p95 < 1.50

    print("\n" + "=" * 70)
    print("BENCHMARK RESULTS (Per-Page Latency):")
    print(f"  Mean:  {mean_lat:.3f} s / page")
    print(f"  p50:   {p50:.3f} s / page")
    print(f"  p90:   {p90:.3f} s / page")
    print(f"  p95:   {p95:.3f} s / page")
    print(f"  Target (< 1.50s): {'[PASSED] Target Met!' if target_met else '[FAILED] Exceeded Target'}")
    print("=" * 70)


if __name__ == "__main__":
    run_benchmark(iterations=5)
