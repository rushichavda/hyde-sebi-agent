#!/usr/bin/env python3
"""Run evaluation on golden dataset.

Reports both strict (exact-match) and fuzzy (similarity-based) metrics
side by side, with micro-averaged aggregates and near-miss error analysis.
"""

import sys
from pathlib import Path
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.metrics import EvaluationMetrics, print_evaluation_results


def main():
    """Evaluate agent outputs against golden dataset."""
    evaluator = EvaluationMetrics()

    circulars = [
        "1757430792935",
        "1767785053772",
        "1759232056254",
    ]

    all_results = []

    print("\n" + "=" * 64)
    print("  SEBI REFERENCE EXTRACTION AGENT — EVALUATION")
    print("=" * 64)

    for circular_id in circulars:
        agent_output = f"data/outputs/{circular_id}_output.json"
        golden_annotation = f"data/golden_dataset/annotations/{circular_id}.json"

        if not Path(agent_output).exists():
            print(f"\n  Skipping {circular_id}: Agent output not found")
            continue
        if not Path(golden_annotation).exists():
            print(f"\n  Skipping {circular_id}: Golden annotation not found")
            continue

        results = evaluator.evaluate_circular(agent_output, golden_annotation)
        all_results.append(results)
        print_evaluation_results(results)

    if not all_results:
        print("\n  No results to evaluate")
        return

    # ── Aggregate Metrics ─────────────────────────────────────────
    print("\n" + "=" * 64)
    print("  AGGREGATE METRICS")
    print("=" * 64)

    n = len(all_results)

    # ── Macro-averaged (average of per-circular ratios) ───────────
    macro_strict_p = sum(r['strict']['precision'] for r in all_results) / n
    macro_strict_r = sum(r['strict']['recall'] for r in all_results) / n
    macro_strict_f1 = sum(r['strict']['f1_score'] for r in all_results) / n

    macro_fuzzy_p = sum(r['fuzzy']['precision'] for r in all_results) / n
    macro_fuzzy_r = sum(r['fuzzy']['recall'] for r in all_results) / n
    macro_fuzzy_f1 = sum(r['fuzzy']['f1_score'] for r in all_results) / n

    macro_page_acc = sum(r['page_accuracy']['page_accuracy'] for r in all_results) / n

    # ── Micro-averaged (pooled TP/FP/FN, then compute ratios) ────
    def micro_avg(key: str):
        tp = sum(r[key]['true_positives'] for r in all_results)
        fp = sum(r[key]['false_positives'] for r in all_results)
        fn = sum(r[key]['false_negatives'] for r in all_results)
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r_ = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * p * r_ / (p + r_) if (p + r_) > 0 else 0.0
        return {"precision": p, "recall": r_, "f1_score": f1, "tp": tp, "fp": fp, "fn": fn}

    micro_strict = micro_avg('strict')
    micro_fuzzy = micro_avg('fuzzy')

    # ── Error category totals ────────────────────────────────────
    total_artifacts = sum(r['errors']['summary']['matching_artifacts'] for r in all_results)
    total_true_misses = sum(r['errors']['summary']['true_misses'] for r in all_results)
    total_over_extractions = sum(r['errors']['summary']['over_extractions'] for r in all_results)

    # ── Print ────────────────────────────────────────────────────
    print(f"\n  Circulars evaluated: {n}")

    print(f"\n  MACRO-AVERAGED (avg of per-circular ratios)")
    print(f"  {'Metric':<20} {'Strict':>10} {'Fuzzy':>10}")
    print(f"  {'-'*40}")
    print(f"  {'Precision':<20} {macro_strict_p:>9.1%} {macro_fuzzy_p:>9.1%}")
    print(f"  {'Recall':<20} {macro_strict_r:>9.1%} {macro_fuzzy_r:>9.1%}")
    print(f"  {'F1 Score':<20} {macro_strict_f1:>10.3f} {macro_fuzzy_f1:>10.3f}")
    print(f"  {'Page Accuracy':<20} {'':>10} {macro_page_acc:>9.1%}")

    print(f"\n  MICRO-AVERAGED (pooled counts across all circulars)")
    print(f"  {'Metric':<20} {'Strict':>10} {'Fuzzy':>10}")
    print(f"  {'-'*40}")
    print(f"  {'Precision':<20} {micro_strict['precision']:>9.1%} {micro_fuzzy['precision']:>9.1%}")
    print(f"  {'Recall':<20} {micro_strict['recall']:>9.1%} {micro_fuzzy['recall']:>9.1%}")
    print(f"  {'F1 Score':<20} {micro_strict['f1_score']:>10.3f} {micro_fuzzy['f1_score']:>10.3f}")

    print(f"\n  Pooled Counts (strict → fuzzy):")
    print(f"    True Positives:  {micro_strict['tp']} → {micro_fuzzy['tp']}")
    print(f"    False Positives: {micro_strict['fp']} → {micro_fuzzy['fp']}")
    print(f"    False Negatives: {micro_strict['fn']} → {micro_fuzzy['fn']}")

    print(f"\n  Error Breakdown (across all circulars):")
    print(f"    Matching artifacts: {total_artifacts}  (title variation, not real errors)")
    print(f"    True misses:       {total_true_misses}  (agent failed to extract)")
    print(f"    Over-extractions:  {total_over_extractions}  (agent hallucinated)")

    strict_errors = micro_strict['fp'] + micro_strict['fn']
    if strict_errors > 0:
        print(f"\n  Insight: {total_artifacts} of {strict_errors} strict errors "
              f"({total_artifacts/strict_errors:.0%}) are matching artifacts,")
        print(f"  not real extraction failures. Fuzzy metrics reflect true agent quality.")

    print(f"\n{'='*64}\n")

    # ── Save results ─────────────────────────────────────────────
    results_file = "results/evaluation_results.json"
    Path("results").mkdir(exist_ok=True)
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump({
            "individual_results": all_results,
            "aggregate": {
                "circulars_evaluated": n,
                "macro_averaged": {
                    "strict": {
                        "precision": round(macro_strict_p, 3),
                        "recall": round(macro_strict_r, 3),
                        "f1_score": round(macro_strict_f1, 3),
                    },
                    "fuzzy": {
                        "precision": round(macro_fuzzy_p, 3),
                        "recall": round(macro_fuzzy_r, 3),
                        "f1_score": round(macro_fuzzy_f1, 3),
                        "page_accuracy": round(macro_page_acc, 3),
                    },
                },
                "micro_averaged": {
                    "strict": {
                        "precision": round(micro_strict['precision'], 3),
                        "recall": round(micro_strict['recall'], 3),
                        "f1_score": round(micro_strict['f1_score'], 3),
                        "true_positives": micro_strict['tp'],
                        "false_positives": micro_strict['fp'],
                        "false_negatives": micro_strict['fn'],
                    },
                    "fuzzy": {
                        "precision": round(micro_fuzzy['precision'], 3),
                        "recall": round(micro_fuzzy['recall'], 3),
                        "f1_score": round(micro_fuzzy['f1_score'], 3),
                        "true_positives": micro_fuzzy['tp'],
                        "false_positives": micro_fuzzy['fp'],
                        "false_negatives": micro_fuzzy['fn'],
                    },
                },
                "error_breakdown": {
                    "matching_artifacts": total_artifacts,
                    "true_misses": total_true_misses,
                    "over_extractions": total_over_extractions,
                },
            },
        }, f, indent=2)

    print(f"  Results saved to {results_file}")


if __name__ == "__main__":
    main()
