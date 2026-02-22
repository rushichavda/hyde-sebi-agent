"""Evaluation metrics for SEBI Reference Extraction Agent.

Supports both strict (exact) and fuzzy title matching, with near-miss
error categorization to distinguish real extraction failures from
matching artifacts.
"""

import json
from difflib import SequenceMatcher
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# Fuzzy matching threshold — two titles with similarity >= this are considered
# a match. 0.75 catches substring differences like "Regulation 17A" vs
# "Regulation 17A of AIF Regulations" while rejecting genuinely different refs.
FUZZY_THRESHOLD = 0.75


class EvaluationMetrics:
    """Calculate evaluation metrics for reference extraction."""

    def load_references(self, file_path: str) -> List[Dict]:
        """Load references from JSON file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('references', [])

    def normalize_title(self, title: str) -> str:
        """Lowercase, strip, collapse whitespace."""
        return ' '.join(title.lower().strip().split())

    def normalize_reference(self, ref: Dict) -> Tuple[str, int]:
        """Return (normalized_title, page_number) for exact comparison."""
        return (self.normalize_title(ref['title']), ref['page_number'])

    def title_similarity(self, a: str, b: str) -> float:
        """Similarity score between two normalized titles (0.0 – 1.0).

        Uses SequenceMatcher ratio, boosted to 1.0 if one title fully
        contains the other (handles the common "agent adds qualifier" case).
        """
        if a == b:
            return 1.0
        # Substring containment — covers "Regulation 17A" vs
        # "Regulation 17A of AIF Regulations"
        if a in b or b in a:
            return 1.0
        return SequenceMatcher(None, a, b).ratio()

    # ------------------------------------------------------------------
    # Core metric calculation
    # ------------------------------------------------------------------

    def _compute_prf(self, tp: int, fp: int, fn: int) -> Dict[str, float]:
        """Precision / Recall / F1 from raw counts."""
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        return {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1_score": round(f1, 3),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
        }

    def calculate_strict_metrics(
        self,
        predicted_refs: List[Dict],
        ground_truth_refs: List[Dict],
    ) -> Dict:
        """Exact-match metrics: title must match character-for-character."""
        pred_set = {self.normalize_reference(r) for r in predicted_refs}
        true_set = {self.normalize_reference(r) for r in ground_truth_refs}

        tp = len(pred_set & true_set)
        fp = len(pred_set - true_set)
        fn = len(true_set - pred_set)

        return {
            **self._compute_prf(tp, fp, fn),
            "predicted_count": len(predicted_refs),
            "ground_truth_count": len(ground_truth_refs),
        }

    def calculate_fuzzy_metrics(
        self,
        predicted_refs: List[Dict],
        ground_truth_refs: List[Dict],
        threshold: float = FUZZY_THRESHOLD,
    ) -> Dict:
        """Fuzzy-match metrics: titles matched by similarity on the same page.

        Uses greedy best-match pairing — each ground-truth reference is matched
        to at most one predicted reference (and vice versa).
        """
        pred_items = [(self.normalize_title(r['title']), r['page_number']) for r in predicted_refs]
        true_items = [(self.normalize_title(r['title']), r['page_number']) for r in ground_truth_refs]

        # Build scored pairs (only same-page candidates)
        scored_pairs: List[Tuple[float, int, int]] = []
        for pi, (pt, pp) in enumerate(pred_items):
            for ti, (tt, tp_) in enumerate(true_items):
                if pp == tp_:
                    sim = self.title_similarity(pt, tt)
                    if sim >= threshold:
                        scored_pairs.append((sim, pi, ti))

        # Greedy match — highest similarity first
        scored_pairs.sort(key=lambda x: -x[0])
        matched_pred = set()
        matched_true = set()
        matches: List[Tuple[int, int, float]] = []  # (pred_idx, true_idx, score)

        for sim, pi, ti in scored_pairs:
            if pi not in matched_pred and ti not in matched_true:
                matched_pred.add(pi)
                matched_true.add(ti)
                matches.append((pi, ti, sim))

        tp = len(matches)
        fp = len(pred_items) - tp
        fn = len(true_items) - tp

        return {
            **self._compute_prf(tp, fp, fn),
            "predicted_count": len(predicted_refs),
            "ground_truth_count": len(ground_truth_refs),
            "fuzzy_threshold": threshold,
            "_matches": matches,          # internal: used by near-miss analysis
            "_pred_items": pred_items,
            "_true_items": true_items,
        }

    # ------------------------------------------------------------------
    # Page accuracy (uses fuzzy matching to find title pairs)
    # ------------------------------------------------------------------

    def page_number_accuracy(
        self,
        predicted_refs: List[Dict],
        ground_truth_refs: List[Dict],
    ) -> Dict[str, float]:
        """Page accuracy among fuzzy-matched reference pairs."""
        fuzzy = self.calculate_fuzzy_metrics(predicted_refs, ground_truth_refs)
        matches = fuzzy["_matches"]
        pred_items = fuzzy["_pred_items"]
        true_items = fuzzy["_true_items"]

        correct = 0
        total = len(matches)
        for pi, ti, _ in matches:
            if pred_items[pi][1] == true_items[ti][1]:
                correct += 1

        accuracy = correct / total if total > 0 else 0.0
        return {
            "page_accuracy": round(accuracy, 3),
            "correct_pages": correct,
            "total_matched_refs": total,
        }

    # ------------------------------------------------------------------
    # Near-miss error categorization
    # ------------------------------------------------------------------

    def categorize_errors(
        self,
        predicted_refs: List[Dict],
        ground_truth_refs: List[Dict],
        threshold: float = FUZZY_THRESHOLD,
    ) -> Dict:
        """Categorize every unmatched reference as one of:

        - **matching_artifact**: A predicted ref and a ground-truth ref that
          refer to the same thing but have slightly different titles. These
          inflate strict-match error counts without being real extraction errors.
        - **true_miss**: A ground-truth ref the agent genuinely failed to extract.
        - **over_extraction**: A predicted ref that doesn't correspond to any
          ground-truth ref — the agent hallucinated or over-extracted.
        """
        # Get strict match sets
        pred_set = {self.normalize_reference(r) for r in predicted_refs}
        true_set = {self.normalize_reference(r) for r in ground_truth_refs}

        strict_fp = pred_set - true_set   # unmatched predictions (strict)
        strict_fn = true_set - pred_set   # unmatched ground truth (strict)

        # Original titles for display
        pred_orig = {self.normalize_reference(r): r['title'] for r in predicted_refs}
        true_orig = {self.normalize_reference(r): r['title'] for r in ground_truth_refs}

        # Try to pair strict FPs with strict FNs by fuzzy similarity (same page)
        matching_artifacts = []
        remaining_fp = list(strict_fp)
        remaining_fn = list(strict_fn)

        # Score all cross-pairs
        pairs: List[Tuple[float, int, int]] = []
        for fi, (ft, fp_) in enumerate(remaining_fp):
            for ni, (nt, np_) in enumerate(remaining_fn):
                if fp_ == np_:  # same page
                    sim = self.title_similarity(ft, nt)
                    if sim >= threshold:
                        pairs.append((sim, fi, ni))

        pairs.sort(key=lambda x: -x[0])
        used_fp = set()
        used_fn = set()

        for sim, fi, ni in pairs:
            if fi not in used_fp and ni not in used_fn:
                used_fp.add(fi)
                used_fn.add(ni)
                fp_item = remaining_fp[fi]
                fn_item = remaining_fn[ni]
                matching_artifacts.append({
                    "agent_title": pred_orig.get(fp_item, fp_item[0]),
                    "golden_title": true_orig.get(fn_item, fn_item[0]),
                    "page": fp_item[1],
                    "similarity": round(sim, 2),
                })

        # What's left after pairing artifacts
        true_misses = []
        for ni, item in enumerate(remaining_fn):
            if ni not in used_fn:
                true_misses.append(f"{true_orig.get(item, item[0])} (page {item[1]})")

        over_extractions = []
        for fi, item in enumerate(remaining_fp):
            if fi not in used_fp:
                over_extractions.append(f"{pred_orig.get(item, item[0])} (page {item[1]})")

        return {
            "matching_artifacts": matching_artifacts,
            "true_misses": true_misses,
            "over_extractions": over_extractions,
            "summary": {
                "matching_artifacts": len(matching_artifacts),
                "true_misses": len(true_misses),
                "over_extractions": len(over_extractions),
            }
        }

    # ------------------------------------------------------------------
    # Top-level evaluator
    # ------------------------------------------------------------------

    def evaluate_circular(
        self,
        agent_output_path: str,
        golden_annotation_path: str,
    ) -> Dict:
        """Evaluate a single circular with both strict and fuzzy metrics."""
        predicted = self.load_references(agent_output_path)
        ground_truth = self.load_references(golden_annotation_path)

        strict = self.calculate_strict_metrics(predicted, ground_truth)
        fuzzy_raw = self.calculate_fuzzy_metrics(predicted, ground_truth)
        page_metrics = self.page_number_accuracy(predicted, ground_truth)
        errors = self.categorize_errors(predicted, ground_truth)

        # Strip internal fields from fuzzy metrics
        fuzzy = {k: v for k, v in fuzzy_raw.items() if not k.startswith('_')}

        return {
            "filename": Path(agent_output_path).stem.replace('_output', ''),
            "strict": strict,
            "fuzzy": fuzzy,
            "page_accuracy": page_metrics,
            "errors": errors,
        }


# ======================================================================
# Pretty printing
# ======================================================================

def print_evaluation_results(results: Dict):
    """Pretty print evaluation results for a single circular."""
    strict = results['strict']
    fuzzy = results['fuzzy']
    page = results['page_accuracy']
    errors = results['errors']

    print(f"\n{'='*64}")
    print(f"  {results['filename']}")
    print(f"{'='*64}")

    # Side-by-side strict vs fuzzy
    print(f"\n  {'Metric':<20} {'Strict':>10} {'Fuzzy':>10}")
    print(f"  {'-'*40}")
    print(f"  {'Precision':<20} {strict['precision']:>9.1%} {fuzzy['precision']:>9.1%}")
    print(f"  {'Recall':<20} {strict['recall']:>9.1%} {fuzzy['recall']:>9.1%}")
    print(f"  {'F1 Score':<20} {strict['f1_score']:>10.3f} {fuzzy['f1_score']:>10.3f}")
    print(f"  {'Page Accuracy':<20} {'':>10} {page['page_accuracy']:>9.1%}")

    print(f"\n  Counts (strict → fuzzy):")
    print(f"    True Positives:  {strict['true_positives']} → {fuzzy['true_positives']}")
    print(f"    False Positives: {strict['false_positives']} → {fuzzy['false_positives']}")
    print(f"    False Negatives: {strict['false_negatives']} → {fuzzy['false_negatives']}")
    print(f"    Predicted:       {strict['predicted_count']}")
    print(f"    Ground Truth:    {strict['ground_truth_count']}")

    # Error categorization
    summary = errors['summary']
    print(f"\n  Error Breakdown (of {strict['false_positives']} strict FPs + {strict['false_negatives']} strict FNs):")
    print(f"    Matching artifacts: {summary['matching_artifacts']}  (title variation, not real errors)")
    print(f"    True misses:       {summary['true_misses']}  (agent failed to extract)")
    print(f"    Over-extractions:  {summary['over_extractions']}  (agent hallucinated)")

    if errors['matching_artifacts']:
        print(f"\n  Matching Artifacts (same reference, different wording):")
        for art in errors['matching_artifacts']:
            print(f"    Agent:  \"{art['agent_title']}\"")
            print(f"    Gold:   \"{art['golden_title']}\"")
            print(f"    Page: {art['page']}, Similarity: {art['similarity']:.0%}")
            print()

    if errors['true_misses']:
        print(f"  True Misses (agent did not extract):")
        for m in errors['true_misses']:
            print(f"    - {m}")

    if errors['over_extractions']:
        print(f"  Over-Extractions (not in ground truth):")
        for o in errors['over_extractions']:
            print(f"    - {o}")

    print(f"{'='*64}")
