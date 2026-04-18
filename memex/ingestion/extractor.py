import logging
from pypdf import PdfReader

def extract_text_from_pdf(file_path: str):
    """Extracts text from PDF page by page."""
    docs = []
    try:
        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                docs.append({"text": text, "page": i + 1, "source": file_path})
    except Exception as e:
        logging.error(f"Error reading {file_path}: {e}")
    return docs
