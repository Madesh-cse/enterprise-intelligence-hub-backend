from io import BytesIO
import re
from pathlib import Path
from docx import Document
from pypdf import PdfReader

def extract_text(file_bytes: bytes, filename: str) -> str:
    """
    Extract readable text from PDF, DOCX, or TXT files.

    Args:
        file_bytes: Original document content.
        filename: Original uploaded filename.

    Returns:
        Extracted text as a string.
    """

    extension = Path(filename).suffix.lower()
    if not file_bytes:
        raise ValueError("The uploaded document is empty.")
    if extension == ".pdf":
        return extract_pdf_text(file_bytes)
    elif extension == ".docx":
        return extract_docx_text(file_bytes)
    elif extension == ".txt":
        return extract_txt_text(file_bytes)
    else:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

# Remove unwanted control characters.
# Normalize line endings.
# Remove trailing spaces
# Replace multiple spaces and tabs with one space.
# Limit consecutive blank lines to two newlines.
def clean_extracted_text(text: str) -> str:
    """Normalize extracted document text."""
    if not text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


    
# Extract a Text from a PDF
def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from PDF pages."""
    reader = PdfReader(BytesIO(file_bytes))
    extracted_pages = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        extracted_pages.append(page_text)

    return "\n".join(extracted_pages)

# Extract a Text from a Docx
def extract_docx_text(file_bytes: bytes) -> str:
    """Extract text from DOCX paragraphs and tables."""
    document = Document(BytesIO(file_bytes))
    extracted_content = []
    # Extract paragraphs
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            extracted_content.append(paragraph.text)
    # Extract table content
    for table in document.tables:
        for row in table.rows:
            row_content = [
                cell.text.strip() for cell in row.cells
            ]
            extracted_content.append(" | ".join(row_content))
    return "\n".join(extracted_content)


def extract_txt_text(file_bytes: bytes) -> str:
    """Extract text from TXT files."""
    try:
        return file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")
