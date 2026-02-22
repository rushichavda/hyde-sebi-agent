# Evaluation Framework Improvements

## What Changed

The evaluation framework was rebuilt to give an honest, nuanced picture of agent quality instead of a single misleading number.

### Before (V1 Evaluation)
- **Exact title matching only** — titles must match character-for-character
- **Single metric set** — one P/R/F1 number, no way to tell what's driving errors
- **Flat error listing** — false positives and false negatives listed without context
- **Macro averaging only** — small circulars disproportionately drag down scores

### After (V2 Evaluation)
- **Dual reporting** — strict AND fuzzy metrics side by side
- **Near-miss categorization** — errors classified as matching artifacts, true misses, or over-extractions
- **Micro + macro averaging** — both statistical approaches reported
- **Page accuracy on fuzzy matches** — more refs matched means more meaningful page accuracy

---

## Change 1: Fuzzy Title Matching (Dual Reporting)

### Problem
The LLM and the human annotator phrase the same reference differently:

| Agent Extracts | Golden Dataset |
|---|---|
| `sub-regulation 7 of regulation 17A of AIF Regulations` | `sub-regulation 7 of regulation 17A` |
| `Master Circular for AIFs` | `Chapter 15 of Master Circular for AIFs` |

These are the same reference. Exact matching scores them as 1 false positive + 1 false negative each — penalizing the agent twice for getting it right.

### Solution
Added `calculate_fuzzy_metrics()` alongside the existing exact matching. Fuzzy matching uses:

1. **Substring containment** — if one title fully contains the other, it's a match (covers the "agent adds qualifier" pattern)
2. **SequenceMatcher similarity** — for cases where neither is a substring, a 0.75 threshold catches rephrasings while rejecting genuinely different references
3. **Same-page constraint** — titles are only compared if they appear on the same page
4. **Greedy best-match pairing** — each ground-truth reference matches at most one prediction (no double-counting)

### Why Dual Reporting
We report **both** strict and fuzzy metrics, never just fuzzy. This is deliberate:
- Fuzzy alone could be accused of inflating scores
- Strict alone is misleadingly low
- The **gap** between them is itself a metric — it quantifies how much error comes from title normalization vs real extraction failures

---

## Change 2: Near-Miss Error Categorization

### Problem
V1 listed errors as flat lists:
```
False Positives (incorrectly extracted):
  - sub-regulation 7 of regulation 17A of AIF Regulations (page 1)
False Negatives (missed references):
  - sub-regulation 7 of regulation 17A (page 1)
```
You had to manually eyeball these to realize they're the same reference.

### Solution
`categorize_errors()` classifies every unmatched reference into one of three categories:

| Category | Meaning | Action Needed |
|---|---|---|
| **Matching artifact** | Agent extracted the right reference, title just differs slightly | None — this is a matching problem, not an extraction problem |
| **True miss** | Agent genuinely failed to extract a reference present in the document | Improve prompt or extraction logic |
| **Over-extraction** | Agent produced a reference that doesn't exist in ground truth | Improve precision / reduce hallucination |

The categorization works by trying to pair each strict false positive with a strict false negative on the same page using fuzzy similarity. Pairs that match are "matching artifacts." What's left are real errors.

### Output Example
```
Error Breakdown (of 3 strict FPs + 3 strict FNs):
  Matching artifacts: 3  (title variation, not real errors)
  True misses:       0  (agent failed to extract)
  Over-extractions:  0  (agent hallucinated)

Matching Artifacts (same reference, different wording):
  Agent:  "sub-regulation 7 of regulation 17A of AIF Regulations"
  Gold:   "sub-regulation 7 of regulation 17A"
  Page: 1, Similarity: 100%
```

---

## Change 3: Micro-Averaged Aggregates

### Problem
V1 used macro-averaging (average of per-circular ratios). This gives equal weight to every circular regardless of how many references it has. A circular with 2 references has the same impact as one with 8.

### Solution
Report both:

- **Macro-averaged**: Average of per-circular P/R/F1 — useful for "how well does the agent do on a typical document"
- **Micro-averaged**: Pool all TP/FP/FN across circulars, then compute P/R/F1 once — useful for "what's the overall extraction quality across the corpus"

When circular sizes vary (which they do — 6 to 8 references each), micro-averaging gives a more statistically robust picture.

---

## Results on Current Agent Outputs

Running against the existing V1 agent outputs (pre-PydanticAI, from the old Gemini extraction):

### Per-Circular

| Circular | Strict F1 | Fuzzy F1 | Artifacts | True Misses | Over-Extractions |
|---|---|---|---|---|---|
| 1757430792935 | 0.571 | **1.000** | 3 | 0 | 0 |
| 1767785053772 | 0.000 | 0.167 | 1 | 5 | 5 |
| 1759232056254 | 0.000 | 0.000 | 0 | 8 | 1 |

### Aggregate

| Metric | Strict | Fuzzy |
|---|---|---|
| Micro Precision | 28.6% | 57.1% |
| Micro Recall | 19.0% | 38.1% |
| Micro F1 | 0.229 | 0.457 |

### Insight
4 of 27 strict errors (15%) are matching artifacts. The remaining errors are dominated by circulars 2 and 3 which had real extraction failures (likely JSON truncation issues from V1's manual parsing — the exact problem the PydanticAI migration solves).

Circular 1757430792935 scores **perfect 1.000 fuzzy F1** — the agent extracted all 7 references correctly. Strict matching penalized it down to 0.571 purely due to title wording differences.

---

## Files Changed

| File | What Changed |
|---|---|
| `evaluation/metrics.py` | Added `calculate_fuzzy_metrics()`, `categorize_errors()`, `title_similarity()`. Restructured `evaluate_circular()` to return both strict/fuzzy. Rewrote `print_evaluation_results()` for dual reporting. |
| `evaluation/evaluate.py` | Added micro-averaging computation. Dual strict/fuzzy aggregate display. Error breakdown totals. Saves structured JSON with both metric types. |

---

## How to Read the Output

When you see:
```
Strict F1: 0.571    Fuzzy F1: 1.000
```

This means:
- The agent extracted all the right references (fuzzy = perfect)
- 43% of "errors" under strict matching are just title wording differences
- **True agent quality is reflected by fuzzy metrics; strict metrics show the matching ceiling**

When you see:
```
Matching artifacts: 3  (title variation, not real errors)
True misses:       0  (agent failed to extract)
Over-extractions:  0  (agent hallucinated)
```

This tells you exactly where to focus improvement effort — in this case, nowhere. The agent is working perfectly for this circular.
