import hashlib
import re
from pathlib import Path
from typing import Tuple


MAGIC_SIGNATURES = {
    "pdf": [b"%PDF-"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "tiff": [b"II*\x00", b"MM\x00*"],
    "tif": [b"II*\x00", b"MM\x00*"],
}


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal and remove hazardous characters."""
    clean_name = Path(filename).name
    # Strip any characters that are not alphanumeric, dot, dash, or underscore
    clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", clean_name)
    return clean_name or "document"


def compute_file_hash(data: bytes) -> str:
    """Compute SHA-256 hex digest for document identification and deduplication."""
    return hashlib.sha256(data).hexdigest()


def validate_file_signature(data: bytes, filename: str) -> Tuple[bool, str]:
    """
    Validate that the file contents match the claimed extension using magic byte signatures.
    Returns (is_valid, detected_or_expected_type).
    """
    ext = Path(filename).suffix.lower().lstrip(".")
    if not ext:
        return False, "Unknown extension"

    signatures = MAGIC_SIGNATURES.get(ext)
    if not signatures:
        return False, f"Unsupported extension: {ext}"

    for sig in signatures:
        if data.startswith(sig):
            return True, ext

    return False, f"Header mismatch: file does not match signature for {ext}"
