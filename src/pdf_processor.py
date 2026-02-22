"""PDF processing with page number tracking"""

import pymupdf  # PyMuPDF
from typing import Dict
from pathlib import Path


class PDFProcessor:
    """Handles PDF text extraction with page tracking"""

    def extract_text_with_pages(self, pdf_path: str) -> Dict[int, str]:
        """
        Extract text from PDF with page number tracking.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Dictionary mapping page_number (1-indexed) -> text_content

        Raises:
            FileNotFoundError: If PDF file doesn't exist
            Exception: If PDF cannot be read
        """
        pdf_path_obj = Path(pdf_path)
        if not pdf_path_obj.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        try:
            doc = pymupdf.open(pdf_path)
            pages = {}

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                pages[page_num + 1] = text  # 1-indexed pages

            doc.close()
            return pages

        except Exception as e:
            raise Exception(f"Error reading PDF {pdf_path}: {str(e)}")

    def create_annotated_text(self, pages: Dict[int, str]) -> str:
        """
        Create single text with page markers for LLM context.

        Format:
        [PAGE 1]
        <text from page 1>
        [PAGE 2]
        <text from page 2>

        Args:
            pages: Dictionary of page_number -> text

        Returns:
            Annotated text with page markers
        """
        annotated = []

        for page_num in sorted(pages.keys()):
            annotated.append(f"\n[PAGE {page_num}]\n")
            annotated.append(pages[page_num])

        return "".join(annotated)

    def get_page_count(self, pdf_path: str) -> int:
        """Get the total number of pages in a PDF"""
        try:
            doc = pymupdf.open(pdf_path)
            count = len(doc)
            doc.close()
            return count
        except Exception as e:
            raise Exception(f"Error reading PDF {pdf_path}: {str(e)}")
