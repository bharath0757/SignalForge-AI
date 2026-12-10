"""Read bounded official NSE attachments linked by server-fetched announcement metadata."""

import io
from urllib.parse import urlparse

import httpx
from pypdf import PdfReader

MAX_PDF_BYTES = 2_000_000
MAX_PDF_PAGES = 8


def filing_passages(url: str, client: httpx.Client) -> str:
    """No arbitrary host, credentials, redirects, scripts or OCR execution are allowed."""
    parsed = urlparse(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"nsearchives.nseindia.com", "nsearchives.nseindia.in"}
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or not parsed.path.startswith("/corporate/")
        or not parsed.path.lower().endswith(".pdf")
    ):
        raise ValueError("Not an official NSE filing attachment")
    payload = bytearray()
    with client.stream("GET", url, follow_redirects=False, timeout=6) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Filing redirect rejected")
        for chunk in response.iter_bytes():
            if len(payload) + len(chunk) > MAX_PDF_BYTES:
                raise ValueError("Filing exceeds 2 MB")
            payload.extend(chunk)
    if not payload.startswith(b"%PDF-"):
        raise ValueError("Attachment is not a PDF")
    reader = PdfReader(io.BytesIO(payload), strict=True)
    if reader.is_encrypted:
        raise ValueError("Encrypted filing is unsupported")
    passages: list[str] = []
    for index, page in enumerate(reader.pages[:MAX_PDF_PAGES]):
        # Limit decoded page streams before text extraction to reduce decompression exposure.
        contents = page.get_contents()
        if contents is not None and len(contents.get_data()) > MAX_PDF_BYTES:
            raise ValueError("Decoded filing page exceeds processing budget")
        text = (page.extract_text() or "").strip()
        if text:
            passages.append(f"[PDF page {index + 1}]\n{text}")
        if sum(map(len, passages)) > 10000:
            break
    result = "\n\n".join(passages)[:12000]
    if not result:
        raise ValueError("No selectable text; scanned filings require manual transcription")
    return result
