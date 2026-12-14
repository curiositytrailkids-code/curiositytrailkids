"""Rebuild ebooks/library.json from every ebooks/<slug>/content.json that has a PDF.

Each entry also gets a "cover" image path when one exists:
  1. ebooks/<slug>/cover.jpg (or .jpeg, .png, .webp): an illustrated cover you upload. Always wins.
  2. ebooks/<slug>/cover-auto.jpg: made automatically from page 1 of the PDF.
"""
from common import EBOOKS_DIR, load_json, write_json

COVER_NAMES = ("cover.jpg", "cover.jpeg", "cover.png", "cover.webp", "cover-auto.jpg")


def find_cover(folder):
    for name in COVER_NAMES:
        if (folder / name).exists():
            return f"ebooks/{folder.name}/{name}"
    return None


def main() -> None:
    entries = []
    for content_path in sorted(EBOOKS_DIR.glob("*/content.json")):
        folder = content_path.parent
        pdfs = sorted(folder.glob("*.pdf"))
        if not pdfs:
            print(f"Skipping {folder.name}: no PDF yet")
            continue
        data = load_json(content_path)
        page_count = data.get("page_count")
        entry = {
            "slug": folder.name,
            "title": data["title"],
            "age_range": data["age_range"],
            "category": data["category"],
            "topic": data["topic"],
            "summary": data["summary"],
            "pages": page_count,
            "pdf": f"ebooks/{folder.name}/{pdfs[0].name}",
        }
        cover = find_cover(folder)
        if cover:
            entry["cover"] = cover
        entries.append(entry)
    entries.sort(key=lambda e: e["title"].lower())
    write_json(EBOOKS_DIR / "library.json", {"ebooks": entries})
    print(f"library.json now lists {len(entries)} ebook(s)")


if __name__ == "__main__":
    main()
