"""file_manager.py — TXT/CSV keyword import (web version)."""
from __future__ import annotations

import csv
import os

from .content_generator import parse_keywords

SUPPORTED_EXTENSIONS = (".txt", ".csv")


def _read_text(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def import_keywords_from_bytes(raw: bytes, filename: str) -> list[str]:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Please upload a .txt or .csv file.")
    text = _read_text(raw)
    if ext == ".csv":
        lines = []
        for row in csv.reader(text.splitlines()):
            lines.append(next((c.strip() for c in row if c and c.strip()), ""))
    else:
        lines = text.splitlines()
    keywords = parse_keywords("\n".join(lines))
    if not keywords:
        raise ValueError("No keywords were found in the uploaded file.")
    return keywords
