"""PydanticAI-based extraction agent for SEBI reference extraction.

Replaces the manual llm_provider.py + reference_extractor.py with a single
PydanticAI Agent that uses native structured outputs — eliminating JSON parsing
failures entirely.
"""

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.settings import ModelSettings

from .schema import ExtractionResult
from .config import MODEL_CONFIGS, EXTRACTION_SYSTEM_PROMPT, get_api_key


def create_extraction_agent(model_provider: str) -> Agent[None, ExtractionResult]:
    """Create a PydanticAI agent configured for the selected model.

    Args:
        model_provider: One of the keys in MODEL_CONFIGS (e.g. 'gemini-3-flash').

    Returns:
        PydanticAI Agent that returns ExtractionResult via structured output.
    """
    config = MODEL_CONFIGS[model_provider]
    model_id = config["model_id"]

    if "gemini" in model_provider:
        model = GoogleModel(model_id)
    else:
        api_key = get_api_key()
        model = AnthropicModel(model_id, api_key=api_key)

    return Agent(
        model,
        output_type=ExtractionResult,
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
    )


def get_model_settings(temperature: float = 0.0, max_tokens: int = 8192) -> ModelSettings:
    """Return ModelSettings for extraction runs."""
    return ModelSettings(
        temperature=temperature,
        max_tokens=max_tokens,
    )
