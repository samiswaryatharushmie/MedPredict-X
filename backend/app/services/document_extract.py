"""Isolated PDF text extraction helper. Reads PDF bytes from stdin, writes JSON pages."""
import io
import json
import sys

MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 40
MAX_CHARS = 100_000


def extract(raw):
    from pypdf import PdfReader
    if not raw.startswith(b'%PDF-'):
        raise ValueError('Not a PDF')
    reader = PdfReader(io.BytesIO(raw), strict=True)
    if reader.is_encrypted or len(reader.pages) > MAX_PAGES:
        raise ValueError('Encrypted or too many pages')
    pages, total = [], 0
    for i, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ''
        total += len(text)
        if total > MAX_CHARS:
            raise ValueError('Text limit exceeded')
        pages.append({'page': i, 'text': text})
    return pages


if __name__ == '__main__':
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('File too large')
        print(json.dumps(extract(raw), ensure_ascii=True))
    except Exception:
        # Do not return parser diagnostics or document content to logs.
        sys.exit(2)
