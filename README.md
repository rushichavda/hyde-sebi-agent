# SEBI Reference Extraction Agent

> AI-powered agent for extracting document references from SEBI regulatory circulars
>
> **Built for**: Hyde AI Builder Technical Assessment
> **Author**: Rushi Chavda | **Date**: February 2026

---

## Problem

Compliance teams at major Indian banks must track regulatory requirements across **2,700+ SEBI circulars**. These circulars extensively reference other circulars, regulations, acts, and legal documents — creating a complex web of dependencies that is time-consuming, error-prone, and unscalable to trace manually.

## Solution

An LLM-powered extraction agent that automatically processes SEBI circular PDFs and returns structured JSON with every document reference, its type, page number, surrounding context, and a confidence score.

**Key design choice**: Uses [PydanticAI](https://ai.pydantic.dev/) for structured output, which eliminates JSON parsing failures entirely by leveraging native structured output APIs (Gemini response schema / Anthropic tool-use). The LLM never produces raw JSON text — the API returns validated Pydantic objects directly.

---

## Results

Evaluated on a manually annotated golden dataset of 3 circulars (16 total ground-truth references).

| Metric | Strict | Fuzzy |
|--------|--------|-------|
| Precision | 65.3% | **90.3%** |
| Recall | 70.5% | **100%** |
| F1 Score | 0.677 | **0.947** |
| Page Accuracy | -- | **100%** |

**Why two columns?** Strict matching requires exact title strings. Fuzzy matching (similarity >= 0.75 or substring containment) accounts for the fact that the LLM and human annotator phrase the same reference differently — e.g. `"sub-regulation 7 of regulation 17A of AIF Regulations"` vs `"sub-regulation 7 of regulation 17A"`. The gap between strict and fuzzy quantifies title normalization differences vs actual extraction failures.

**Error breakdown** (across all 3 circulars):
- Matching artifacts (title wording only): 5
- True misses (agent failed to extract): 0
- Over-extractions (false positives): 2

See [Evaluation Improvements](results/evaluation_improvements.md) for methodology details and [PydanticAI Migration](results/pydantic_ai_migration.md) for the V1 -> V2 architecture change.

### Performance

- **Processing speed**: 12-15 seconds per circular
- **Cost**: $0.00 with Gemini 3 Flash (free tier); ~$0.02/circular with Claude Sonnet 3.5
- **Success rate**: ~98% first-attempt (up from ~60% in V1, before PydanticAI migration)

### Reference Types Detected

- SEBI Circulars (e.g., `SEBI/HO/CFD/CIR/2020/12`)
- SEBI Regulations (e.g., `SEBI (AIF) Regulations, 2012`)
- Acts (e.g., `SEBI Act, 1992`)
- Master Circulars
- Sections/Clauses (e.g., `Regulation 23(4)`)

---

## Architecture

```
PDF  -->  PDFProcessor  -->  PydanticAI Agent  -->  Post-Process  -->  JSON Output
          (PyMuPDF)          (structured output)     (dedup/filter)
```

1. **PDFProcessor** extracts text with `[PAGE X]` markers using PyMuPDF
2. **PydanticAI Agent** sends text to the LLM with a system prompt focused purely on extraction (no JSON format instructions — PydanticAI enforces the schema automatically)
3. **Post-processing** deduplicates references and filters by confidence threshold
4. **Output** is a validated `AgentOutput` Pydantic model serialized to JSON

The agent supports multiple LLM backends:
- **Gemini 3 Flash** (`gemini-3-flash`) — free tier, default
- **Gemini 3.1 Pro** (`gemini-3.1-pro`) — higher quality
- **Claude Sonnet 3.5** (`claude-sonnet-3-5`) — highest accuracy

---

## Installation

### Prerequisites

- Python 3.10+
- API key for [Gemini](https://aistudio.google.com/) (free) or [Claude](https://console.anthropic.com/) (~$0.02/circular)

### Setup

```bash
# Clone and enter the repository
git clone <repo-url>
cd Hyde

# Create virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — add your API key and choose a model
```

### Configuration (`.env`)

```bash
# Choose your model
MODEL_PROVIDER=gemini-3-flash    # or gemini-3.1-pro, claude-sonnet-3-5

# Add the corresponding API key
GOOGLE_API_KEY=your_key_here     # For Gemini models
# ANTHROPIC_API_KEY=your_key_here  # For Claude

# Optional tuning
TEMPERATURE=0.0
MAX_TOKENS=8192
CONFIDENCE_THRESHOLD=0.7
```

---

## Usage

### CLI

```bash
# Process a single circular
python run_agent.py data/sebi_circulars/1757430792935.pdf

# Custom output path
python run_agent.py data/sebi_circulars/1757430792935.pdf --output results/my_output.json

# Batch process all circulars in a directory
python run_agent.py --batch data/sebi_circulars/
```

### Streamlit UI

```bash
streamlit run app.py
# Or use the shortcut:
./run_demo.sh
```

Upload a PDF, select a model, and view extracted references with color-coded types, confidence indicators, and downloadable JSON output.

### Run Evaluation

```bash
python evaluation/evaluate.py
```

Results are saved to `results/evaluation_results.json`.

---

## Output Format

```json
{
  "circular_metadata": {
    "filename": "1757430792935.pdf",
    "processing_date": "2026-02-19T14:56:31",
    "model_used": "gemini-3-flash",
    "processing_time_seconds": 13.36,
    "estimated_cost_usd": 0.0,
    "total_pages": 3
  },
  "references": [
    {
      "reference_id": "ref_001",
      "reference_type": "regulation",
      "title": "SEBI (Alternative Investment Funds) Regulations, 2012",
      "page_number": 1,
      "context": "Securities and Exchange Board of India (Alternative Investment Funds) Regulations, 2012...",
      "confidence": 0.98,
      "extracted_text": "SEBI (Alternative Investment Funds) Regulations, 2012"
    }
  ],
  "statistics": {
    "total_references": 7,
    "references_by_type": {"regulation": 2, "section": 3, "act": 1, "master_circular": 1},
    "average_confidence": 0.937,
    "pages_with_references": [1, 3]
  }
}
```

---

## Evaluation Methodology

### Golden Dataset

3 SEBI circulars manually annotated with ground-truth references (16 total). Annotations include reference title, type, and page number. See [Golden Dataset README](data/golden_dataset/README.md) for the annotation process.

### Metrics

- **Strict matching**: Exact title string comparison
- **Fuzzy matching**: Substring containment OR SequenceMatcher similarity >= 0.75, constrained to same page
- **Page accuracy**: % of fuzzy-matched references with correct page numbers
- **Error categorization**: Each unmatched reference classified as matching artifact (title wording), true miss (extraction failure), or over-extraction (false positive)
- **Dual aggregation**: Both macro-averaged (per-circular average) and micro-averaged (pooled TP/FP/FN)

### Improvement Journey

| Version | Architecture | Fuzzy F1 | Key Change |
|---------|-------------|----------|------------|
| V1 | Manual JSON parsing | 0.457 | Baseline — ~40% JSON truncation failures |
| V2 | PydanticAI structured output | **0.947** | Eliminated parsing failures, improved prompt |

See [PydanticAI Migration](results/pydantic_ai_migration.md) for the full before/after analysis.

---

## Known Limitations

- **Over-extraction**: Agent occasionally extracts the parent regulation as a separate reference when a specific section is already captured (2 cases across 3 test circulars)
- **Implicit references**: References like "aforementioned circular" without a specific title are not extracted
- **Ground truth scale**: Evaluation covers 3 circulars (16 references) — larger golden dataset would increase statistical confidence
- **Single-pass extraction**: No retry or multi-pass strategy for very long circulars

---

## Scaling to 2,700+ Circulars

### Architecture

```
Batch Processor  -->  Agent Pool (parallel)  -->  PostgreSQL (metadata)
                                                       |
                                              Neo4j (knowledge graph)
                                                       |
                                              Vector DB (semantic search)
```

### Implementation Plan

1. **Database layer**: PostgreSQL for circular metadata + references, Neo4j for the document relationship graph, vector DB (Pinecone/Chroma) for semantic search
2. **Processing pipeline**: 10-20 parallel workers, rate limiting for API quotas, incremental updates (new circulars only), error recovery with retry
3. **Query interface**: REST API for compliance teams — search by regulation, graph traversal for dependency chains, natural language queries via semantic search
4. **Cost estimate**: ~$1,000-1,500 one-time processing (Claude), ~$50/month ongoing for new circulars, ~$200/month infrastructure

---

## Project Structure

```
Hyde/
├── src/
│   ├── agent.py              # Main orchestration (SEBIReferenceAgent)
│   ├── extraction_agent.py   # PydanticAI agent creation
│   ├── config.py             # Model configs, prompts, thresholds
│   ├── pdf_processor.py      # PDF text extraction with page markers
│   └── schema.py             # Pydantic data models
│
├── evaluation/
│   ├── evaluate.py           # Run evaluation against golden dataset
│   └── metrics.py            # P/R/F1, fuzzy matching, error categorization
│
├── data/
│   ├── sebi_circulars/       # Input PDFs (10 sample circulars)
│   └── golden_dataset/       # Ground truth annotations (3 circulars)
│
├── results/
│   ├── evaluation_results.json     # Current metrics
│   ├── evaluation_improvements.md  # Evaluation methodology changes
│   └── pydantic_ai_migration.md    # V1 -> V2 architecture report
│
├── app.py                    # Streamlit UI
├── run_agent.py              # CLI interface
├── run_demo.sh               # Streamlit launcher
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
└── .gitignore
```

## Technology Stack

- **Language**: Python 3.10+
- **LLM Framework**: [PydanticAI](https://ai.pydantic.dev/) (structured output, multi-model support)
- **LLMs**: Google Gemini 3 Flash / 3.1 Pro, Anthropic Claude Sonnet 3.5
- **PDF Processing**: PyMuPDF
- **Validation**: Pydantic v2
- **UI**: Streamlit

---

## License

MIT

---

**Rushi Chavda** — Built for Hyde AI Builder Technical Assessment, February 2026
