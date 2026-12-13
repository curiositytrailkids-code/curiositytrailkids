"""Shared helpers for the Curiosity Trail Kids pipeline."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EBOOKS_DIR = ROOT / "ebooks"

CATEGORIES = ["Reading", "Counting", "Adventures", "Explore", "Experiments"]
MIN_PAGES, MAX_PAGES = 10, 17

REQUIRED_KEYS = [
    "title",
    "age_range",
    "category",
    "topic",
    "summary",
    "learning_objectives",
    "phonics",
    "stories",
    "activities",
    "puzzles",
    "certificate",
]


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "ebook"


def pdf_filename(title: str) -> str:
    name = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")
    return f"{name or 'Ebook'}.pdf"


def validate_content(data: dict) -> list:
    """Return a list of problems. Empty list means the content is usable."""
    problems = []
    if not isinstance(data, dict):
        return ["Top level must be a JSON object"]
    for key in REQUIRED_KEYS:
        if key not in data:
            problems.append(f"Missing key: {key}")
    if problems:
        return problems

    if data["category"] not in CATEGORIES:
        problems.append(f"category must be one of {CATEGORIES}")
    ph = data.get("phonics") or {}
    if not ph.get("focus") or not ph.get("target_words"):
        problems.append("phonics needs focus and target_words")

    for key in ("stories", "activities", "puzzles"):
        if not isinstance(data[key], list) or not data[key]:
            problems.append(f"'{key}' must be a non-empty list")

    for i, s in enumerate(data.get("stories") or []):
        if not s.get("title") or not s.get("text"):
            problems.append(f"stories[{i}] needs title and text")
    for i, s in enumerate(data.get("science_explanations") or []):  # optional
        if not s.get("title") or not s.get("text"):
            problems.append(f"science_explanations[{i}] needs title and text")
    for i, a in enumerate(data.get("activities") or []):
        if not a.get("title") or not a.get("steps"):
            problems.append(f"activities[{i}] needs title and steps")
    for i, p in enumerate(data.get("puzzles") or []):
        qs, ans = p.get("questions"), p.get("answers")
        if not p.get("title") or not qs or not ans:
            problems.append(f"puzzles[{i}] needs title, questions and answers")
        elif len(qs) != len(ans):
            problems.append(f"puzzles[{i}] questions and answers differ in length")
    cert = data.get("certificate") or {}
    if not cert.get("heading") or not cert.get("text"):
        problems.append("certificate needs heading and text")
    return problems


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
