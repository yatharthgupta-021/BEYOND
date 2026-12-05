"""Resume parser module for extracting plain text from PDF bytes."""

import pymupdf


def extract_text_from_pdf(pdf_bytes):
    """Extract text from all pages of an in-memory PDF document.

    Args:
        pdf_bytes (bytes): Raw binary contents of a PDF file.

    Returns:
        str: Extracted text combined across all pages, or an empty string
        if the input is empty, invalid, or contains no readable text.
    """
    # Validate input type and ensure non-empty bytes before opening with PyMuPDF.
    if not isinstance(pdf_bytes, (bytes, bytearray)) or len(pdf_bytes) == 0:
        return ""

    raw_bytes = bytes(pdf_bytes)
    document = None

    try:
        # Open directly from memory without saving any temporary files to disk.
        document = pymupdf.open(stream=raw_bytes, filetype="pdf")

        if document.page_count == 0:
            return ""

        page_texts = []
        for page in document:
            text = page.get_text("text")
            if text and text.strip():
                page_texts.append(text.strip())

        return "\n".join(page_texts).strip()
    except Exception:
        # Return an empty string safely for corrupted, non-PDF, or unreadable bytes.
        return ""
    finally:
        if document is not None:
            document.close()
