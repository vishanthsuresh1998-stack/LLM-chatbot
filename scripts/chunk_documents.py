import os
import re
import json
import pdfplumber
from uuid import uuid4
from bs4 import BeautifulSoup
import chardet


BASE_DIR = "data/pdfs"
OUTPUT_JSON = "data/chunks/chunks.json"

# Better chunking settings
MAX_CHARS = 900
MIN_CHARS = 250


def clean_text(text: str) -> str:
    """Normalize whitespace and remove PDF artifacts."""
    if not text:
        return ""

    text = text.replace("\u00A0", " ")   # non-breaking spaces
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def detect_heading(line: str) -> bool:
    """Detect section headings in financial reports."""
    if len(line.split()) <= 4 and line.isupper():
        return True
    if re.match(r"^(Note|NOTES)\s+\d+", line, re.I):
        return True
    if re.match(r"^\d+(\.\d+)*\s+[A-Za-z]", line):  # numbered headings like 2.3 Revenue
        return True
    return False


def detect_table_line(line: str) -> bool:
    """Check if a line looks like part of a financial table."""
    return bool(re.search(r"[0-9.,()]+", line) and re.search(r"[A-Za-z]", line))


def smart_chunk(page_text: str):
    """
    Smarter chunker:
    - Keeps table blocks intact
    - Keeps headings with next paragraph
    - Avoids splitting sentences
    """
    lines = [l.strip() for l in page_text.split("\n") if l.strip()]

    chunks = []
    current = ""

    for line in lines:

        if detect_heading(line):
            # Save previous chunk
            if len(current) >= MIN_CHARS:
                chunks.append(current.strip())
            current = line + "\n"
            continue

        if detect_table_line(line):
            # Keep tables intact—append direct
            current += line + "\n"
            continue

        # Normal paragraph handling
        if len(current) + len(line) > MAX_CHARS:
            chunks.append(current.strip())
            current = ""

        current += line + " "

    if len(current.strip()) > 0:
        chunks.append(current.strip())

    return chunks


def extract_from_pdf(pdf_path):
    """Extract structured text and smart chunks from PDFs."""
    all_chunks = []
    with pdfplumber.open(pdf_path) as pdf:

        for page_num, page in enumerate(pdf.pages, start=1):
            raw = page.extract_text()
            if not raw:
                continue

            text = clean_text(raw)
            chunks = smart_chunk(text)

            for idx, ch in enumerate(chunks):
                all_chunks.append((ch, page_num, idx))

    return all_chunks


def extract_from_html(html_path):
    """Extract and chunk HTML text."""
    with open(html_path, "rb") as f:
        raw_bytes = f.read()
        encoding = chardet.detect(raw_bytes)["encoding"]

    with open(html_path, "r", encoding=encoding, errors="ignore") as f:
        html = f.read()

    soup = BeautifulSoup(html, "html.parser")
    raw = soup.get_text("\n", strip=True)
    text = clean_text(raw)

    chunks = smart_chunk(text)
    return [(ch, None, idx) for idx, ch in enumerate(chunks)]


def process_file(file_path, company):
    ext = file_path.lower()

    if ext.endswith(".pdf"):
        extracted = extract_from_pdf(file_path)
    elif ext.endswith(".html") or ext.endswith(".htm"):
        extracted = extract_from_html(file_path)
    else:
        return []

    document_name = os.path.basename(file_path)
    results = []

    for text, page, chunk_index in extracted:
        cid = uuid4().hex[:12]

        results.append({
            "id": cid,
            "company": company,
            "document": document_name,
            "page": page,
            "chunk_index": chunk_index,
            "text": text
        })

    return results


def main():
    all_chunks = []

    for company in os.listdir(BASE_DIR):
        company_path = os.path.join(BASE_DIR, company)
        if not os.path.isdir(company_path):
            continue

        print(f"📁 Processing company: {company}")

        for filename in os.listdir(company_path):
            file_path = os.path.join(company_path, filename)
            print(f"   ➤ File: {filename}")

            chunks = process_file(file_path, company)
            all_chunks.extend(chunks)

    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, indent=2, ensure_ascii=False)

    print(f"\n✨ Completed. Total chunks created: {len(all_chunks)}")
    print(f"📌 Output saved at: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
