import os


async def parse_file(file_path: str, file_type: str) -> dict:
    """Parse uploaded file and extract text content."""
    if not os.path.exists(file_path):
        return {"text": "", "word_count": 0, "error": "File not found"}

    try:
        text = ""

        if file_type == "pdf":
            text = _parse_pdf(file_path)
        elif file_type in ("docx", "doc"):
            text = _parse_docx(file_path)
        elif file_type in ("xlsx", "xls"):
            text = _parse_xlsx(file_path)
        elif file_type == "csv":
            text = _parse_csv(file_path)
        elif file_type == "txt":
            text = _parse_txt(file_path)
        elif file_type in ("jpg", "jpeg", "png"):
            text = _parse_image(file_path)
        else:
            return {"text": "", "word_count": 0, "error": f"Unsupported type: {file_type}"}

        return {
            "text": text,
            "word_count": len(text.split()),
            "file_type": file_type,
        }
    except Exception as e:
        return {"text": "", "word_count": 0, "error": str(e)}


def _parse_pdf(path: str) -> str:
    import fitz  # PyMuPDF
    doc = fitz.open(path)
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return "\n\n".join(pages)


def _parse_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # Also extract tables
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))

    return "\n".join(paragraphs)


def _parse_xlsx(path: str) -> str:
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True)
    lines = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        lines.append(f"Sheet: {sheet}")
        for row in ws.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None]
            if cells:
                lines.append(" | ".join(cells))
    wb.close()
    return "\n".join(lines)


def _parse_csv(path: str) -> str:
    import csv
    lines = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.reader(f)
        for row in reader:
            if any(cell.strip() for cell in row):
                lines.append(" | ".join(row))
    return "\n".join(lines)


def _parse_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _parse_image(path: str) -> str:
    try:
        from PIL import Image
        import pytesseract
        img = Image.open(path)
        text = pytesseract.image_to_string(img, lang="eng+urd")
        return text
    except Exception as e:
        return f"OCR failed: {e}"
