#!/usr/bin/env python3
"""Update ebooks/library.json with age_label, type, featured, status."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY_PATH = ROOT / "ebooks" / "library.json"

# Optional: force one featured book
FEATURED_SLUG = "pip-and-the-map"

# Simple type inference rules
TYPE_RULES = [
    ("encyclopedia", "Encyclopedia"),
    ("phon", "Phonics reader"),
    ("letter", "Workbook"),
    ("trace", "Workbook"),
    ("mystery", "Mystery"),
    ("secret", "Mystery"),
    ("signal", "Mystery"),
    ("bird", "Picture story"),
]


def age_label(age_range: str) -> str:
    a = str(age_range).replace("-", "–").strip()
    if a == "3":
        return "Age 3"
    return f"Ages {a}"


def infer_type(book: dict) -> str:
    if book.get("type"):
        return book["type"]

    blob = " ".join(
        str(book.get(k, "")).lower()
        for k in ("title", "topic", "category", "summary", "slug")
    )

    for needle, label in TYPE_RULES:
        if needle in blob:
            return label

    category = str(book.get("category", "")).lower()
    if category == "reading":
        return "Phonics reader"
    if category == "adventures":
        return "Mystery"
    if category == "explore":
        return "Encyclopedia"
    return "Story"


def update_book(book: dict) -> dict:
    book = dict(book)  # shallow copy
    age = str(book.get("age_range", "")).strip()

    book["age_label"] = book.get("age_label") or age_label(age)
    book["type"] = infer_type(book)
    book["status"] = book.get("status") or "published"
    book["featured"] = bool(book.get("featured")) or book.get("slug") == FEATURED_SLUG

    # Keep field order tidy
    ordered = {
        "slug": book.get("slug"),
        "title": book.get("title"),
        "age_range": book.get("age_range"),
        "age_label": book.get("age_label"),
        "category": book.get("category"),
        "type": book.get("type"),
        "topic": book.get("topic"),
        "summary": book.get("summary"),
        "pages": book.get("pages"),
        "pdf": book.get("pdf"),
        "cover": book.get("cover"),
        "featured": book.get("featured"),
        "status": book.get("status"),
    }
    # Preserve any unexpected extra keys at the end
    for k, v in book.items():
        if k not in ordered:
            ordered[k] = v
    return ordered


def main() -> None:
    data = json.loads(LIBRARY_PATH.read_text(encoding="utf-8"))
    ebooks = data.get("ebooks", [])

    if not isinstance(ebooks, list):
        raise SystemExit("library.json must contain an 'ebooks' list")

    data["ebooks"] = [update_book(b) for b in ebooks]

    LIBRARY_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Updated {len(data['ebooks'])} books in {LIBRARY_PATH}")


if __name__ == "__main__":
    main()
