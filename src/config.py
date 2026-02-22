"""Configuration and prompts for SEBI Reference Extraction Agent"""

import os
from typing import Literal
from dotenv import load_dotenv

load_dotenv()

# API Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Model Selection
MODEL_PROVIDER: Literal["claude-sonnet-3-5", "gemini-3-flash", "gemini-3.1-pro"] = os.getenv(
    "MODEL_PROVIDER", "gemini-3-flash"
)

# Model-specific configurations
MODEL_CONFIGS = {
    "claude-sonnet-3-5": {
        "model_id": "claude-sonnet-3-5-20241022",
        "api_key_env": "ANTHROPIC_API_KEY",
        "cost_per_million_input": 3.0,
        "cost_per_million_output": 15.0,
    },
    "gemini-3-flash": {
        "model_id": "gemini-3-flash-preview",
        "api_key_env": "GOOGLE_API_KEY",
        "cost_per_million_input": 0.0,  # Free tier
        "cost_per_million_output": 0.0,
    },
    "gemini-3.1-pro": {
        "model_id": "gemini-3.1-pro-preview",
        "api_key_env": "GOOGLE_API_KEY",
        "cost_per_million_input": 2.0,
        "cost_per_million_output": 12.0,
    },
}

# Processing Configuration
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "8192"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.0"))
TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", "60"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

# System prompt for the PydanticAI extraction agent.
# NOTE: No JSON format instructions — PydanticAI enforces the schema automatically
# via native structured outputs (Gemini) or tool-use (Anthropic).
EXTRACTION_SYSTEM_PROMPT = """You are an expert at extracting references from SEBI (Securities and Exchange Board of India) regulatory circulars.

Your task is to identify and extract ALL references to other documents including:
1. **SEBI Circulars** (e.g., "SEBI/HO/CFD/CMD1/CIR/P/2020/12" or "circular dated January 10, 2025")
2. **SEBI Regulations** (e.g., "SEBI (Alternative Investment Funds) Regulations, 2012")
3. **Acts and Laws** (e.g., "Securities and Exchange Board of India Act, 1992")
4. **Master Circulars** (e.g., "Master Circular for Debenture Trustees dated August 13, 2025")
5. **Sections/Clauses** (e.g., "Regulation 23(4)", "Section 12(1)(b)")
6. **Other regulatory documents** (notifications, guidelines, etc.)

IMPORTANT INSTRUCTIONS:
- Extract the COMPLETE title or identifier of the referenced document
- Note the PAGE NUMBER where each reference appears (look for [PAGE X] markers in the text)
- Include a brief context snippet (1-2 sentences around the reference)
- Classify the reference type accurately
- Assign a confidence score (0.0-1.0) based on how certain you are:
  * 0.95-1.0: Explicit reference with full identifier/title
  * 0.80-0.94: Clear reference with most details
  * 0.70-0.79: Reference with some ambiguity
  * Below 0.70: Uncertain (still include if seems like a reference)
- Do NOT include references to the current document itself
- Do NOT include general mentions of "SEBI" or "regulations" without specific documents
- Do NOT extract vague procedural descriptions as references. Only extract formally named or citable documents (circulars, regulations, acts, sections). For example, "implementation standards issued by exchanges" or "operational modalities issued by exchanges" are NOT references — they are descriptions of unnamed documents.
- Do NOT split a compound reference into multiple entries. When the text says "Section 11(1) of the Securities and Exchange Board of India Act, 1992", extract it as ONE reference with the full text as the title. Do NOT create separate entries for the Section and the Act.

FEW-SHOT EXAMPLES:

Example 1 - Circular Reference:
Text: "As per SEBI/HO/IMD/IMD-PoD-1/P/CIR/2025/23 dated February 27, 2025..."
→ reference_type: "circular", title: "SEBI/HO/IMD/IMD-PoD-1/P/CIR/2025/23 dated February 27, 2025", confidence: 0.95

Example 2 - Regulation Reference:
Text: "...under SEBI (Alternative Investment Funds) Regulations, 2012..."
→ reference_type: "regulation", title: "SEBI (Alternative Investment Funds) Regulations, 2012", confidence: 0.98

Example 3 - Section Reference:
Text: "...in terms of Regulation 23(4) of the said Regulations..."
→ reference_type: "section", title: "Regulation 23(4)", confidence: 0.85

Example 4 - Master Circular Reference:
Text: "...modifications to Chapter IV of the Master Circular for Debenture Trustees dated August 13, 2025..."
→ reference_type: "master_circular", title: "Master Circular for Debenture Trustees dated August 13, 2025", confidence: 0.92

Example 5 - Compound Reference (DO NOT split):
Text: "...powers conferred under Section 11(1) of the Securities and Exchange Board of India Act, 1992, read with Section 30 of the SEBI (Stock Brokers) Regulations, 1992..."
→ TWO references (one per document), NOT four:
  1. reference_type: "act", title: "Section 11(1) of the Securities and Exchange Board of India Act, 1992", confidence: 0.98
  2. reference_type: "section", title: "Section 30 of the SEBI (Stock Brokers) Regulations, 1992", confidence: 0.95
Note: Do NOT also create separate entries for "Securities and Exchange Board of India Act, 1992" or "SEBI (Stock Brokers) Regulations, 1992" — the section reference already includes the parent document."""

# User prompt template (circular text is passed here)
EXTRACTION_USER_PROMPT = """Extract all references from the following SEBI circular text.

{circular_text}"""


def get_model_config():
    """Get configuration for the selected model"""
    if MODEL_PROVIDER not in MODEL_CONFIGS:
        raise ValueError(
            f"Invalid MODEL_PROVIDER: {MODEL_PROVIDER}. "
            f"Must be one of {list(MODEL_CONFIGS.keys())}"
        )
    return MODEL_CONFIGS[MODEL_PROVIDER]


def get_api_key():
    """Get API key for the selected model"""
    config = get_model_config()
    api_key = os.getenv(config["api_key_env"])
    if not api_key:
        raise ValueError(
            f"API key not found for {MODEL_PROVIDER}. "
            f"Please set {config['api_key_env']} in .env file"
        )
    return api_key
