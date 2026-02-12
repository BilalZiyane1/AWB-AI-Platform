"""
PDF text extraction service.
Uses pdfplumber for reliable text extraction from uploaded loan PDFs.
"""

import pdfplumber
from pathlib import Path


def extract_text_from_pdf(file_path: str | Path) -> str:
    """
    Extract all text content from a PDF file.

    Args:
        file_path: Path to the PDF file on disk.

    Returns:
        Concatenated text from all pages.

    Raises:
        FileNotFoundError: If the PDF doesn't exist.
        ValueError: If no text could be extracted.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    pages_text: list[str] = []

    with pdfplumber.open(str(path)) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text.strip())

    full_text = "\n\n".join(pages_text)

    if not full_text.strip():
        raise ValueError(
            "No text could be extracted from the PDF. "
            "The file may be image-based or empty."
        )

    return full_text
