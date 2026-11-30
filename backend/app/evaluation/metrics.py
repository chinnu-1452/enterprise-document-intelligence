from typing import Dict, Any, List, Tuple
from difflib import SequenceMatcher


class EvaluationMetrics:
    """Computes field-level precision, recall, F1 score, exact match, and ANLS."""

    @staticmethod
    def normalized_levenshtein_similarity(pred: str, target: str, tau: float = 0.5) -> float:
        """
        Calculate Normalized Levenshtein Similarity (ANLS standard).
        If similarity is below threshold tau, score is 0.0.
        """
        p_clean = str(pred).strip().lower()
        t_clean = str(target).strip().lower()
        if not p_clean and not t_clean:
            return 1.0
        if not p_clean or not t_clean:
            return 0.0

        # Levenshtein ratio via SequenceMatcher
        sim = SequenceMatcher(None, p_clean, t_clean).ratio()
        if sim < tau:
            return 0.0
        return float(sim)

    @classmethod
    def calculate_anls(cls, predictions: List[str], ground_truths: List[str]) -> float:
        """Calculate Average Normalized Levenshtein Similarity across answer pairs."""
        if not predictions or not ground_truths:
            return 0.0
        scores = [
            cls.normalized_levenshtein_similarity(p, t)
            for p, t in zip(predictions, ground_truths)
        ]
        return round(sum(scores) / len(scores), 4)

    @classmethod
    def evaluate_field_f1(
        cls,
        predicted_dict: Dict[str, Any],
        ground_truth_dict: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Compute Field-Level Precision, Recall, F1, and Exact Match between prediction and ground truth.
        """
        tp = 0
        fp = 0
        fn = 0
        exact_matches = 0
        field_details: Dict[str, Any] = {}

        all_keys = set(ground_truth_dict.keys()).union(set(predicted_dict.keys()))
        # Exclude list objects (like line_items) from simple scalar evaluation
        scalar_keys = [k for k in all_keys if not isinstance(ground_truth_dict.get(k), list) and not isinstance(predicted_dict.get(k), list)]

        for k in scalar_keys:
            gt_val = ground_truth_dict.get(k)
            pr_val = predicted_dict.get(k)

            gt_str = str(gt_val).strip() if gt_val is not None else ""
            pr_str = str(pr_val).strip() if pr_val is not None else ""

            sim = cls.normalized_levenshtein_similarity(pr_str, gt_str, tau=0.5)
            is_exact = gt_str.lower() == pr_str.lower() and len(gt_str) > 0

            if is_exact:
                exact_matches += 1

            if pr_str and gt_str:
                if sim >= 0.80:
                    tp += 1
                else:
                    fp += 1
                    fn += 1
            elif pr_str and not gt_str:
                fp += 1
            elif not pr_str and gt_str:
                fn += 1

            field_details[k] = {
                "ground_truth": gt_val,
                "predicted": pr_val,
                "similarity": round(sim, 3),
                "exact_match": is_exact,
            }

        precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
        recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
        f1 = (
            round(2 * (precision * recall) / (precision + recall), 4)
            if (precision + recall) > 0
            else 0.0
        )
        exact_match_ratio = (
            round(exact_matches / len(scalar_keys), 4) if scalar_keys else 0.0
        )

        return {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "exact_match_ratio": exact_match_ratio,
            "evaluated_fields_count": len(scalar_keys),
            "field_details": field_details,
        }
