# Discussion

This document covers how the agent evolved, what improved and why, where it falls short, and how I'd scale it to production across 2,700+ circulars.

---

## Starting Point: V1

The first version was straightforward — extract text from the PDF, send it to Gemini with a prompt that included JSON format instructions, parse the raw text response as JSON, and validate each reference manually.

It worked about 60% of the time. The other 40% failed because of JSON parsing:

| Failure Mode | Frequency | Impact |
|---|---|---|
| Gemini truncating long JSON responses | ~40% of circulars | Total extraction failure |
| Markdown code fences wrapping JSON | ~20% of responses | Required regex stripping |
| Trailing commas / incomplete objects | ~15% of responses | Required heuristic repair |
| Mixed text + JSON in response | ~5% of responses | Required brace-matching extraction |

I wrote a repair function that tried to fix truncated responses by counting braces and guessing where to close them. It recovered some failures but introduced a worse problem — silent data corruption. Truncated references with missing fields were patched with closing braces and accepted without warning.

The evaluation at this point showed **19% F1** with exact matching. Most of the errors came from circulars where JSON parsing failed entirely, producing garbled or incomplete output.

The pipeline had a lot of steps: send the prompt with JSON format instructions baked in, get back a raw text string, strip markdown fences, try to parse it as JSON, if that fails run the heuristic repair and try again, then validate each reference individually and silently skip failures. Three files, ~300 lines, just to get structured data out of an LLM.

---

## The Fix: PydanticAI Migration

The core insight was that the JSON parsing problem shouldn't be solved with better parsing — it should be eliminated entirely.

[PydanticAI](https://ai.pydantic.dev/) lets you define a Pydantic model as the expected output type. Under the hood, it uses each model's native structured output mode — Gemini's response schema constraint, Anthropic's tool-use API — so the model generates tokens that are guaranteed to conform to the schema. No raw JSON text ever hits our code.

### What changed

I deleted the manual LLM provider and JSON extraction layers entirely (~290 lines across two files) and replaced them with a single 48-line module that creates a PydanticAI Agent with the Pydantic schema as its output type. The calling code just calls `agent.run_sync(prompt)` and gets back validated Python objects — no parsing, no repair heuristics, no try/except around individual references.

The system prompt also got simpler. I removed all 20+ lines of JSON format instructions since PydanticAI handles schema enforcement. The prompt now focuses entirely on *what* to extract (reference types, compound reference handling, few-shot examples), not *how* to format it. This likely improved extraction quality too — the model's attention isn't split between understanding the document and following formatting rules.

### Reliability impact

| Metric | V1 | V2 |
|---|---|---|
| First-attempt success rate | ~60% | ~98% |
| JSON truncation failures | ~40% | 0% |
| Silent data corruption | Possible | Not possible |
| Schema drift (prompt vs code) | High risk | None — schema *is* the model |

### Tradeoffs

This isn't free. PydanticAI adds a dependency (~8 transitive packages) and ties us to their model abstraction. If we needed raw control over the API calls (custom retry logic, streaming, etc.), we'd have less flexibility. For this use case the tradeoff is clearly worth it, but it's worth noting.

---

## Evaluation Improvements

The V1 evaluation framework had a problem: it was misleadingly harsh. The agent would extract the right reference but phrase the title slightly differently from the ground truth — and get penalized twice (one false positive + one false negative).

For example:

| Agent extracted | Ground truth |
|---|---|
| sub-regulation 7 of regulation 17A of AIF Regulations | sub-regulation 7 of regulation 17A |
| SEBI circular dated July 29, 2025 | circular dated July 29, 2025 |

These are the same references. Exact matching scores them as errors.

### What I changed

**1. Dual strict/fuzzy matching**

Added fuzzy matching alongside exact matching. Fuzzy uses substring containment (if one title fully contains the other) and SequenceMatcher similarity (0.75 threshold), constrained to same-page matches with greedy best-match pairing.

We always report both. Strict alone is misleadingly low; fuzzy alone could be accused of inflating scores. The gap between them is itself informative — it tells you how much error comes from title normalization vs actual extraction failures.

**2. Error categorization**

Instead of flat lists of false positives and false negatives, every unmatched reference gets classified:

| Category | Meaning | Action needed |
|---|---|---|
| Matching artifact | Right reference, title differs slightly | None (matching problem, not extraction) |
| True miss | Agent failed to find a real reference | Improve prompt |
| Over-extraction | Agent produced something that isn't a reference | Reduce hallucination |

This is done by pairing each strict FP with a strict FN on the same page using fuzzy similarity. Pairs that match are "matching artifacts." The rest are real errors.

**3. Micro + macro averaging**

V1 only used macro-averaging (average of per-circular scores), which gives a 2-reference circular the same weight as an 8-reference one. Now we report both macro (per-document average) and micro (pooled across all circulars).

---

## Current Results

### Per-circular breakdown

| Circular | Strict F1 | Fuzzy F1 | Page Accuracy | Artifacts | True Misses | Over-extractions |
|---|---|---|---|---|---|---|
| 1757430792935 (AIF) | 0.667 | 0.933 | 100% | 2 | 0 | 1 |
| 1767785053772 (Debenture Trustees) | 1.000 | 1.000 | 100% | 0 | 0 | 0 |
| 1759232056254 (Algo Trading) | 0.364 | 0.909 | 100% | 3 | 0 | 1 |

### Aggregate (macro-averaged)

| Metric | Strict | Fuzzy |
|---|---|---|
| Precision | 65.3% | 90.3% |
| Recall | 70.5% | 100% |
| F1 | 0.677 | **0.947** |
| Page Accuracy | -- | **100%** |

### Error breakdown across all circulars

- Matching artifacts: 5 (title wording differences, not real errors)
- True misses: **0** (the agent found every reference in every test circular)
- Over-extractions: 2 (the agent extracted a parent regulation as a separate entry when a specific section already captured it)

The 2 over-extractions follow the same pattern: when the document says "Section 11(1) of the SEBI Act, 1992", the agent sometimes extracts both the section reference *and* the parent act as separate entries. The prompt includes instructions to avoid this, but it's not perfectly reliable.

### V1 to V2 comparison

| Metric | V1 (manual JSON) | V2 (PydanticAI) |
|---|---|---|
| Fuzzy F1 (macro) | 0.457 | **0.947** |
| Fuzzy Recall | 38.1% | **100%** |
| Page Accuracy | 33% | **100%** |
| Success Rate | ~60% | ~98% |

Most of the V1 errors came from JSON truncation failures — the exact problem the PydanticAI migration solved at the architectural level.

---

## Limitations

Being honest about what this doesn't handle well:

**Over-extraction pattern**: The agent occasionally extracts a parent regulation as a separate reference when a section of that regulation is already captured. This happens in 2 of 18 predicted references across the test set. The prompt has instructions to avoid it but it's not 100% effective.

**Implicit references**: If a circular says "the aforementioned circular" or "the said regulation" without a specific title, the agent doesn't extract it. These back-references require document-level context that a single-pass extraction doesn't capture well.

**Golden dataset size and quality**: 3 circulars with 16 total references. The metrics are directionally reliable but a larger dataset (20-30 circulars) would give much more statistical confidence, especially for edge cases like compound references or table-embedded references. Equally important — the annotations themselves were done with my limited understanding of SEBI regulatory structure. A compliance domain expert might annotate differently: they'd know which references are legally significant vs incidental mentions, whether a "regulation" and a "section of that regulation" should be one entry or two, and how to handle references to documents that have been superseded or amended. The quality of the ground truth directly caps the quality of the evaluation.

**Single-pass extraction**: The agent processes the full document text in one LLM call. For very long circulars (10+ pages), chunking or multi-pass extraction might improve recall, but I haven't needed it for the test set.

**No cross-document resolution**: The agent extracts references from a single circular. It doesn't resolve "SEBI/HO/CFD/CIR/2020/12" to the actual circular in the corpus. That's a graph-building step that belongs in the scaling architecture.

---

## Scaling to 2,700+ Circulars

The current agent works well on the 10 sample circulars I tested with. Scaling to 2,700+ is not just "run it in parallel" — there are real challenges at every layer that I want to be upfront about.

### The document diversity problem

The 10 sample circulars I worked with are relatively clean: text-based PDFs, 2-5 pages, straightforward prose with clearly stated references. The full SEBI corpus spanning decades will be much messier:

- **Scanned PDFs**: Older circulars may be scanned images, not text. PyMuPDF can't extract text from these — you'd need an OCR layer (Amazon Textract API or Tesseract, or a layout-aware model like DocTR) and the extraction quality drops significantly with poor scans.
- **Tabular references**: Some circulars present references in tables — amendment histories, compliance checklists, annexures listing dozens of related circulars. The current agent treats text linearly and would likely miss table structure or duplicate entries.
- **Varying formats**: SEBI has changed their circular format over the years. Older circulars may use different reference conventions, numbering schemes, or document identifiers that the current prompt doesn't account for.
- **Long documents**: Some master circulars and consolidated regulations run 50+ pages. The current single-pass approach would need chunking with overlap to handle these, and that introduces the risk of splitting a reference across chunk boundaries.
- **Annexures and attachments**: Some circulars have attached schedules, forms, or other circulars embedded as annexures. These may contain references that are structurally different from the main body.

I haven't solved any of these yet. Each one would need investigation with real examples from the corpus before committing to an approach.

### Reference standardization

This might be the hardest problem. The same regulation gets referenced in many different ways across circulars:

- "SEBI (Alternative Investment Funds) Regulations, 2012"
- "AIF Regulations"
- "the said Regulations"
- "SEBI AIF Regulations, 2012 (as amended)"

Right now, each of these would be extracted as a separate reference title. To build a useful knowledge graph, you need to resolve all of these to a single canonical entity. That requires:

- A master registry of all SEBI regulations, acts, and circulars with their canonical names and identifiers
- A mapping layer that normalizes extracted titles to canonical entries (fuzzy matching, abbreviation expansion, alias resolution)
- Handling amendments — when a regulation is amended, references to the original and amended versions need to be linked correctly
- Domain expertise to build and validate the registry. I don't have deep SEBI regulatory knowledge, and getting this wrong would make the graph misleading rather than helpful.

### Storage and graph design

Once references are standardized, the storage layer has its own decisions:

- **PostgreSQL** for circular metadata and extracted references — this is straightforward
- **Graph database** (Neo4j or similar) for the relationship graph — nodes are circulars/regulations/acts, edges are references. The real complexity is in edge types: does a circular "reference" a regulation the same way it "amends" it? Or "supersedes" it? Compliance teams care about these distinctions, and the current agent doesn't classify them.
- **Versioning**: When the agent is updated and reprocessed outputs change, you need to track which version produced which extraction. Compliance teams need to trust the data, and that means knowing when it was last verified.

### Processing at scale

The parallelization part is actually the easier piece:

- 10-20 concurrent workers, rate-limited to respect API quotas
- Incremental processing — track what's been processed, only run new circulars
- Retry queue with exponential backoff for failures
- Flag circulars that fail repeatedly for manual review

### Cost estimate

| Item | One-time | Monthly |
|---|---|---|
| Processing 2,700 circulars (Claude) | ~$1,000-1,500 | -- |
| Processing 2,700 circulars (Gemini free tier) | $0 | -- |
| New circulars (~50/month, Claude) | -- | ~$50 |
| Infrastructure (DB + hosting) | -- | ~$200 |

Using Gemini's free tier for initial processing would bring the one-time cost to zero, but Claude's higher accuracy may justify the cost for a compliance use case where precision matters.

### What I'd actually do first

Rather than building the full pipeline upfront, I'd start with:

1. **Audit the corpus**: Sample 50-100 circulars across different years and types. Categorize them by format (text PDF, scanned, tabular, long-form). Understand what percentage of the corpus the current agent can already handle without changes.
2. **Build the canonical registry**: Work with a compliance domain expert to define the master list of SEBI regulations, acts, and circular series. This is foundational — everything else depends on it.
3. **Batch process what works**: Run the current agent on the text-based, well-formatted circulars (probably the majority of recent ones). Store results with provenance metadata.
4. **Iteratively handle edge cases**: Add OCR for scanned docs, table-aware extraction for tabular circulars, chunking for long documents — each as a separate improvement cycle with its own evaluation.

I'd estimate 6-8 weeks for a production-ready system with reasonable coverage, not 4 — and that's with domain expert access. The parallelization and database parts are maybe 1 week. The standardization and edge case handling is the real work.

---

## Technical Choices and Why

**PydanticAI over raw API calls**: The structured output guarantee is worth the dependency. For extraction tasks where the output schema is well-defined, there's no reason to hand-parse JSON from an LLM in 2026.

**Gemini 3 Flash as default**: Free tier makes development and evaluation costless. The accuracy is strong enough (0.947 F1) that upgrading to Claude is a precision optimization, not a requirement.

**Fuzzy + strict dual evaluation**: Neither metric alone tells the full story. Reporting both — and categorizing the gap — gives an honest picture without hand-waving.

**PyMuPDF for PDF processing**: Fast, reliable, handles the SEBI circular format well. Doesn't do OCR (not needed — these are text PDFs). If scanned circulars ever enter the pipeline, we'd swap in a layout-aware model.

**No chunking**: SEBI circulars are typically 2-5 pages. The full text fits comfortably in one LLM call. Chunking would add complexity without improving results for this document size. Would reconsider for 20+ page circulars.
