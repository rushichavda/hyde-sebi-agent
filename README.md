# SEBI Reference Extraction Agent

> AI-powered agent for extracting document references from SEBI regulatory circulars
>
> **Built for**: Hyde AI Builder Technical Assessment
> **Author**: Rushi Chavda | **Date**: February 2026

---

## Problem

Compliance teams at major Indian banks must track regulatory requirements across **2,700+ SEBI circulars**. These circulars extensively reference other circulars, regulations, acts, and legal documents — creating a complex web of dependencies that is time-consuming, error-prone, and unscalable to trace manually.

## Solution

An LLM-powered extraction agent that processes SEBI circular PDFs and returns structured JSON with every document reference, its type, page number, surrounding context, and a confidence score.

Uses [PydanticAI](https://ai.pydantic.dev/) for structured output — the LLM never produces raw JSON text. Instead, native structured output APIs (Gemini response schema / Anthropic tool-use) guarantee the response conforms to our Pydantic schema before our code ever sees it.

---

## Results

Evaluated on 3 manually annotated circulars (16 ground-truth references).

| Metric | Strict | Fuzzy |
|--------|--------|-------|
| Precision | 65.3% | **90.3%** |
| Recall | 70.5% | **100%** |
| F1 Score | 0.677 | **0.947** |
| Page Accuracy | -- | **100%** |

- **Processing speed**: 12-15 seconds per circular
- **Cost**: $0.00 with Gemini 3 Flash (free tier); ~$0.02 with Claude Sonnet 3.5
- **Success rate**: ~98% first-attempt

Strict matching requires exact title strings; fuzzy matching accounts for the LLM and annotator phrasing the same reference differently. We report both — the gap between them quantifies title normalization vs actual extraction failures. Full evaluation discussion, improvement journey from V1 (0.457 F1) to V2, error analysis, limitations, and scaling strategy are in [DISCUSSION.md](DISCUSSION.md).

---

## Architecture

```
PDF  -->  PDFProcessor  -->  PydanticAI Agent  -->  Post-Process  -->  JSON Output
          (PyMuPDF)          (structured output)     (dedup/filter)
```

1. **PDFProcessor** extracts text with `[PAGE X]` markers
2. **PydanticAI Agent** sends text to the LLM with a system prompt focused on extraction (no JSON format instructions needed)
3. **Post-processing** deduplicates and filters by confidence threshold
4. **Output** is a validated `AgentOutput` Pydantic model serialized to JSON

Supported models: **Gemini 3 Flash** (free, default), **Gemini 3.1 Pro**, **Claude Sonnet 3.5**

---

## Installation

```bash
git clone <repo-url>
cd Hyde

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env — add your API key and choose a model
```

**Prerequisites**: Python 3.10+, API key for [Gemini](https://aistudio.google.com/) (free) or [Claude](https://console.anthropic.com/)

### Configuration (`.env`)

```bash
MODEL_PROVIDER=gemini-3-flash    # or gemini-3.1-pro, claude-sonnet-3-5
GOOGLE_API_KEY=your_key_here     # For Gemini models
# ANTHROPIC_API_KEY=your_key_here  # For Claude
TEMPERATURE=0.0
MAX_TOKENS=8192
CONFIDENCE_THRESHOLD=0.7
```

---

## Usage

### CLI

```bash
# Single circular
python run_agent.py data/sebi_circulars/1757430792935.pdf

# Custom output path
python run_agent.py data/sebi_circulars/1757430792935.pdf --output results/my_output.json

# Batch process
python run_agent.py --batch data/sebi_circulars/
```

### Streamlit UI

```bash
streamlit run app.py
```

Upload a PDF, select a model, and view extracted references with confidence scores and downloadable JSON.

### Evaluation

```bash
python evaluation/evaluate.py
# Results saved to results/evaluation_results.json
```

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
│   └── evaluation_results.json
│
├── app.py                    # Streamlit UI
├── run_agent.py              # CLI interface
├── run_demo.sh               # Streamlit launcher
├── requirements.txt
├── .env.example
├── DISCUSSION.md             # Improvements, limitations, scaling strategy
└── README.md
```

## Technology Stack

- **Python 3.10+** with **PydanticAI** for structured LLM output
- **Google Gemini 3 Flash / 3.1 Pro**, **Anthropic Claude Sonnet 3.5**
- **PyMuPDF** for PDF text extraction
- **Pydantic v2** for data validation
- **Streamlit** for the web UI

---

**Rushi Chavda** — Built for Hyde AI Builder Technical Assessment, February 2026
