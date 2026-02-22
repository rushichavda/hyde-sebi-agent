"""Main SEBI Reference Extraction Agent — powered by PydanticAI."""

import os
import time
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from .pdf_processor import PDFProcessor
from .extraction_agent import create_extraction_agent, get_model_settings
from .schema import AgentOutput, CircularMetadata, Reference, Statistics
from .config import (
    MODEL_PROVIDER,
    MODEL_CONFIGS,
    CONFIDENCE_THRESHOLD,
    MAX_TOKENS,
    TEMPERATURE,
    EXTRACTION_USER_PROMPT,
)


class SEBIReferenceAgent:
    """Main agent for extracting references from SEBI circulars."""

    def __init__(self, model_provider: str = None):
        """Initialize the agent with PydanticAI extraction agent.

        Args:
            model_provider: Override MODEL_PROVIDER from config. If None, reads
                from env / config default.
        """
        # Re-read from env to support Streamlit dynamic selection
        self.model_provider = model_provider or os.getenv("MODEL_PROVIDER", MODEL_PROVIDER)
        if self.model_provider not in MODEL_CONFIGS:
            raise ValueError(
                f"Invalid model_provider: {self.model_provider}. "
                f"Must be one of {list(MODEL_CONFIGS.keys())}"
            )
        self.model_config = MODEL_CONFIGS[self.model_provider]
        self.extraction_agent = create_extraction_agent(self.model_provider)
        self.pdf_processor = PDFProcessor()
        print(f"✓ Initialized agent with {self.model_provider} (PydanticAI)")

    def process_circular(self, pdf_path: str, output_path: str = None) -> AgentOutput:
        """
        Main processing pipeline for a single circular.

        Args:
            pdf_path: Path to the PDF circular file
            output_path: Optional path to save JSON output

        Returns:
            AgentOutput with extracted references
        """
        print(f"\n{'='*60}")
        print(f"Processing: {Path(pdf_path).name}")
        print(f"{'='*60}")

        start_time = time.time()

        # Step 1: Extract PDF text with pages
        print("Step 1/4: Extracting text from PDF...")
        try:
            pages = self.pdf_processor.extract_text_with_pages(pdf_path)
            annotated_text = self.pdf_processor.create_annotated_text(pages)
            print(f"  ✓ Extracted {len(pages)} pages")
        except Exception as e:
            raise Exception(f"PDF processing failed: {str(e)}")

        # Step 2: Extract references using PydanticAI agent
        print("Step 2/4: Extracting references with LLM (PydanticAI)...")
        try:
            user_prompt = EXTRACTION_USER_PROMPT.format(circular_text=annotated_text)
            model_settings = get_model_settings(
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
            )

            result = self.extraction_agent.run_sync(
                user_prompt,
                model_settings=model_settings,
            )

            # Get validated references directly — no JSON parsing needed
            references = result.output.references

            # Assign reference IDs
            for i, ref in enumerate(references):
                ref.reference_id = f"ref_{i+1:03d}"

            # Track usage
            usage = result.usage()
            input_tokens = usage.input_tokens or 0
            output_tokens = usage.output_tokens or 0

            cost_usd = (
                (input_tokens / 1_000_000) * self.model_config["cost_per_million_input"]
                + (output_tokens / 1_000_000) * self.model_config["cost_per_million_output"]
            )

            print(f"  ✓ Extracted {len(references)} references")
            print(f"  ✓ Tokens: {input_tokens} in, {output_tokens} out")
            print(f"  ✓ Cost: ${cost_usd:.4f}")

        except Exception as e:
            raise Exception(f"Reference extraction failed: {str(e)}")

        # Step 3: Post-process and validate
        print("Step 3/4: Post-processing references...")
        references = self._post_process_references(references)
        print(f"  ✓ {len(references)} references after filtering (confidence ≥ {CONFIDENCE_THRESHOLD})")

        processing_time = time.time() - start_time

        # Step 4: Create metadata and output
        print("Step 4/4: Compiling results...")
        metadata = CircularMetadata(
            filename=Path(pdf_path).name,
            processing_date=datetime.now(),
            model_used=self.model_provider,
            processing_time_seconds=round(processing_time, 2),
            estimated_cost_usd=round(cost_usd, 4),
            total_pages=len(pages),
        )

        statistics = Statistics(
            total_references=len(references),
            references_by_type=self._count_by_type(references),
            average_confidence=self._avg_confidence(references),
            pages_with_references=self._get_pages_with_refs(references),
        )

        output = AgentOutput(
            circular_metadata=metadata,
            references=references,
            statistics=statistics,
        )

        if output_path:
            self._save_output(output, output_path)
            print(f"  ✓ Saved output to {output_path}")

        print(f"\n✓ Processing complete in {processing_time:.2f}s")
        print(f"{'='*60}\n")

        return output

    def _post_process_references(self, references: List[Reference]) -> List[Reference]:
        """Deduplicate and filter by confidence threshold."""
        seen = set()
        unique_refs = []

        for ref in references:
            key = (ref.title.lower().strip(), ref.page_number)
            if key not in seen:
                seen.add(key)
                unique_refs.append(ref)

        return [r for r in unique_refs if r.confidence >= CONFIDENCE_THRESHOLD]

    def _count_by_type(self, references: List[Reference]) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for ref in references:
            counts[ref.reference_type] = counts.get(ref.reference_type, 0) + 1
        return counts

    def _avg_confidence(self, references: List[Reference]) -> float:
        if not references:
            return 0.0
        return round(sum(r.confidence for r in references) / len(references), 3)

    def _get_pages_with_refs(self, references: List[Reference]) -> List[int]:
        return sorted(set(r.page_number for r in references))

    def _save_output(self, output: AgentOutput, output_path: str):
        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output.model_dump(), f, indent=2, default=str)

    def print_summary(self, output: AgentOutput):
        """Print a summary of the extraction results."""
        print("\n" + "=" * 60)
        print("EXTRACTION SUMMARY")
        print("=" * 60)
        print(f"File: {output.circular_metadata.filename}")
        print(f"Pages: {output.circular_metadata.total_pages}")
        print(f"Processing Time: {output.circular_metadata.processing_time_seconds}s")
        print(f"Cost: ${output.circular_metadata.estimated_cost_usd:.4f}")
        print(f"\nTotal References: {output.statistics.total_references}")
        print(f"Average Confidence: {output.statistics.average_confidence:.2%}")
        print(f"\nReferences by Type:")
        for ref_type, count in sorted(output.statistics.references_by_type.items()):
            print(f"  {ref_type}: {count}")
        print(f"\nPages with References: {output.statistics.pages_with_references}")
        print("=" * 60 + "\n")
