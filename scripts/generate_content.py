"""Ask Gemini for structured ebook content and save it as ebooks/<slug>/content.json.

Needs the GEMINI_API_KEY environment variable. The key is never printed.
Usage:
    python scripts/generate_content.py --title "Pip and the Map" \
        --age-range 4-6 --category Reading --topic "Short a sounds" --phonics "short a" --pages 14
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

from common import CATEGORIES, EBOOKS_DIR, MAX_PAGES, MIN_PAGES, ROOT, slugify, validate_content, write_json

PROMPT_FILE = ROOT / "content" / "prompts" / "ebook_prompt.md"
DEFAULT_SECTIONS = [
    "phonics sound practice page",
    "easy decodable stories",
    "activities",
    "puzzles",
    "parent answer guide",
    "completion certificate",
]


def build_prompt(args) -> str:
    template = PROMPT_FILE.read_text(encoding="utf-8")
    return template.format(
        title=args.title,
        age_range=args.age_range,
        topic=args.topic,
        page_count=args.pages,
        category=args.category,
        phonics_focus=args.phonics,
        sections=", ".join(DEFAULT_SECTIONS),
    )


def call_gemini(prompt: str, model: str) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    last_error = None
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )
            data = json.loads(response.text)
            problems = validate_content(data)
            if problems:
                raise ValueError("; ".join(problems))
            return data
        except Exception as exc:  # retry on bad JSON, schema problems or transient API errors
            last_error = exc
            print(f"Attempt {attempt} failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            time.sleep(5 * attempt)
    raise SystemExit(f"Gemini did not return usable content: {last_error}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--age-range", default="4-6")
    parser.add_argument("--topic", default="Short a sounds")
    parser.add_argument("--category", choices=CATEGORIES, default="Reading")
    parser.add_argument("--phonics", default="auto", help="e.g. 'short a'. 'auto' lets Gemini pick a simple sound.")
    parser.add_argument("--pages", type=int, default=14)
    parser.add_argument("--model", default="gemini-3.8-flash")
    args = parser.parse_args()

    args.pages = max(MIN_PAGES, min(MAX_PAGES, args.pages))

    if "GEMINI_API_KEY" not in os.environ:
        raise SystemExit("GEMINI_API_KEY is not set")

    slug = slugify(args.title)
    out_dir = EBOOKS_DIR / slug
    if (out_dir / "content.json").exists():
        raise SystemExit(f"ebooks/{slug}/content.json already exists. Pick a new title.")

    data = call_gemini(build_prompt(args), args.model)
    # Keep the request details authoritative
    data["title"] = args.title
    data["age_range"] = args.age_range
    data["topic"] = args.topic
    data["category"] = args.category
    data["generated_by"] = f"Gemini ({args.model}), pending human review"

    write_json(out_dir / "content.json", data)
    print(f"Saved ebooks/{slug}/content.json")

    # Expose the slug to later workflow steps
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output:
        with open(gh_output, "a", encoding="utf-8") as f:
            f.write(f"slug={slug}\n")


if __name__ == "__main__":
    main()
