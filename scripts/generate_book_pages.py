#!/usr/bin/env python3
"""Generate website/books/<slug>.html pages from ebooks/library.json."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "ebooks" / "library.json"
OUT_DIR = ROOT / "website" / "books"
SITE = "https://curiositytrailkids-code.github.io/curiositytrailkids"


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def age_bounds(age_range: str) -> tuple[int, int]:
    nums = [int(x) for x in re.findall(r"\d+", str(age_range))]
    if not nums:
        return 4, 6
    if len(nums) == 1:
        return nums[0], nums[0]
    return nums[0], nums[1]


def rel_from_books(path: str) -> str:
    """Paths in JSON are site-root relative; pages live in website/books/."""
    path = (path or "").lstrip("/")
    if not path:
        return ""
    return "../" + path


def page_html(book: dict) -> str:
    slug = book["slug"]
    title = book.get("title") or slug
    summary = book.get("summary") or ""
    age_label = book.get("age_label") or f"Ages {book.get('age_range', '')}"
    book_type = book.get("type") or "Story"
    pages = book.get("pages") or ""
    cover = rel_from_books(book.get("cover") or "")
    pdf = rel_from_books(book.get("pdf") or "")
    amin, amax = age_bounds(book.get("age_range", "4-6"))
    page_url = f"{SITE}/books/{slug}.html"
    cover_abs = f"{SITE}/{book['cover']}" if book.get("cover") else f"{SITE}/img/pip-and-the-map-cover.jpg"
    pdf_abs = f"{SITE}/{book['pdf']}" if book.get("pdf") else page_url

    # Optional short-a game only for map-like phonics pages
    games = ""
    if "short a" in (book.get("topic") or "").lower() or slug == "pip-and-the-map":
        games = """
  <section class="panel" id="practice">
    <h2>Try a short‑a sound game</h2>
    <p>Tap the words that have the short <strong>a</strong> sound (like in <em>map</em> and <em>hat</em>).</p>
    <div class="game" id="sound-game">
      <button type="button" class="word-btn" data-ok="1">map</button>
      <button type="button" class="word-btn" data-ok="1">hat</button>
      <button type="button" class="word-btn" data-ok="0">tree</button>
      <button type="button" class="word-btn" data-ok="1">van</button>
      <button type="button" class="word-btn" data-ok="0">book</button>
      <button type="button" class="word-btn" data-ok="1">cat</button>
    </div>
    <p class="game-msg" id="game-msg" aria-live="polite">Find the short‑a words.</p>
    <button type="button" class="btn btn-line" id="reset-game">Play again</button>
  </section>
"""

    cover_img = (
        f'<img class="cover" src="{esc(cover)}" width="300" height="400" alt="Cover of {esc(title)}" decoding="async">'
        if cover
        else f'<div class="cover" style="display:grid;place-items:center;font-weight:700">{esc(title)}</div>'
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#234C3D">
<title>{esc(title)} – Free {esc(book_type)} ({esc(age_label)}) | Curiosity Trail Kids</title>
<meta name="description" content="{esc(summary)}">
<link rel="canonical" href="{page_url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="book">
<meta property="og:site_name" content="Curiosity Trail Kids">
<meta property="og:title" content="{esc(title)} – Free {esc(book_type)}">
<meta property="og:description" content="{esc(summary)}">
<meta property="og:url" content="{page_url}">
<meta property="og:image" content="{cover_abs}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)} – Free {esc(book_type)}">
<meta name="twitter:description" content="{esc(summary)}">
<meta name="twitter:image" content="{cover_abs}">
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "Book",
  "name": {json.dumps(title)},
  "bookFormat": "https://schema.org/EBook",
  "inLanguage": "en",
  "url": {json.dumps(page_url)},
  "image": {json.dumps(cover_abs)},
  "description": {json.dumps(summary)},
  "numberOfPages": {json.dumps(pages) if pages != "" else "null"},
  "audience": {{
    "@type": "PeopleAudience",
    "suggestedMinAge": {amin},
    "suggestedMaxAge": {amax}
  }},
  "publisher": {{"@type": "Organization", "name": "Curiosity Trail Kids"}},
  "offers": {{
    "@type": "Offer",
    "price": "0",
    "priceCurrency": "USD",
    "availability": "https://schema.org/InStock",
    "url": {json.dumps(pdf_abs)}
  }}
}}
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Fraunces:opsz,wght@9..144,600&display=swap" rel="stylesheet">
<style>
:root{{--green:#234C3D;--cream:#f7f2e8;--paper:#fdfbf6;--orange:#e8894a;--rust:#b5541a;--sand:#eedcb0;--line:#e4ebe4;--ink:#2b3a33;--muted:#5a6b62;--serif:'Fraunces',Georgia,serif;--sans:'Atkinson Hyperlegible',system-ui,sans-serif}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--cream);color:var(--ink);font:400 1.05rem/1.65 var(--sans)}}
a{{color:inherit}}.wrap{{max-width:900px;margin:0 auto;padding:0 28px}}
header.top{{border-bottom:1px solid var(--line);background:var(--cream)}}
.nav{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:14px 28px;max-width:1120px;margin:0 auto}}
.brand{{font:700 1.1rem var(--serif);color:var(--green);text-decoration:none}}
.links a{{margin-left:16px;color:var(--green);font-weight:700;text-decoration:none}}
.crumbs{{padding:18px 0 0;font-size:.92rem;color:var(--muted)}}.crumbs a{{color:var(--green);font-weight:700;text-decoration:none}}
.hero{{display:grid;grid-template-columns:220px 1fr;gap:28px;padding:28px 0 40px;align-items:start}}
.cover{{width:100%;max-width:220px;height:auto;aspect-ratio:3/4;object-fit:cover;object-position:center top;border-radius:16px;border:1px solid var(--line);background:#e8efe9;display:block}}
h1{{font:600 clamp(1.8rem,4vw,2.6rem)/1.15 var(--serif);color:var(--green);margin:0 0 10px}}
.pills{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}}
.pill{{border-radius:99px;padding:4px 12px;font-weight:700;font-size:.8rem;background:var(--sand);color:var(--green)}}
.pill.type{{background:#fbe9de;color:var(--rust)}}
.lead{{color:var(--muted);margin:0 0 18px;max-width:36em}}
.actions{{display:flex;flex-wrap:wrap;gap:12px}}
.btn{{display:inline-flex;align-items:center;justify-content:center;border-radius:99px;padding:12px 22px;font:700 1rem var(--sans);text-decoration:none;border:2px solid transparent;cursor:pointer;background:transparent}}
.btn-dark{{background:var(--green);color:#fff;border-color:var(--green)}}
.btn-line{{background:transparent;color:var(--green);border-color:var(--orange)}}
.panel{{background:var(--paper);border:1px solid var(--line);border-radius:20px;padding:22px 24px;margin:0 0 22px}}
.panel h2{{font:600 1.25rem var(--serif);color:var(--green);margin:0 0 8px}}
.game,.letters{{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}}
.word-btn{{border:2px solid var(--green);background:var(--paper);color:var(--green);font:700 1rem var(--sans);border-radius:999px;padding:10px 16px;cursor:pointer}}
.word-btn.correct{{background:#e8efe9}}.word-btn.wrong{{opacity:.45;text-decoration:line-through}}
.game-msg{{color:var(--muted);min-height:1.4em}}
footer{{background:var(--green);color:#d8e4dc;padding:28px;text-align:center;margin-top:40px}}footer a{{color:#eedcb0}}
@media(max-width:700px){{.hero{{grid-template-columns:1fr}}.cover{{max-width:200px}}}}
@media print{{header.top,.nav,.actions,footer,#practice{{display:none!important}}body{{background:#fff;color:#000}}.cover{{max-width:140px}}}}
</style>
</head>
<body>
<header class="top">
  <div class="nav">
    <a class="brand" href="../index.html">Curiosity Trail Kids</a>
    <nav class="links" aria-label="Main">
      <a href="../index.html">Home</a>
      <a href="../library.html">Library</a>
      <a href="../about.html">About</a>
      <a href="../support.html">Support</a>
    </nav>
  </div>
</header>
<main class="wrap">
  <p class="crumbs"><a href="../index.html">Home</a> / <a href="../library.html">Library</a> / <span>{esc(title)}</span></p>
  <section class="hero">
    {cover_img}
    <div>
      <div class="pills">
        <span class="pill">{esc(age_label)}</span>
        <span class="pill type">{esc(book_type)}</span>
        {f'<span class="pill">{int(pages)} pages</span>' if pages != "" else ""}
        <span class="pill">Free PDF</span>
      </div>
      <h1>{esc(title)}</h1>
      <p class="lead">{esc(summary)}</p>
      <div class="actions">
        {f'<a class="btn btn-dark" href="{esc(pdf)}" download>↓ Download free PDF</a>' if pdf else ""}
        <a class="btn btn-line" href="../library.html">Back to library</a>
        <button class="btn btn-line" type="button" onclick="window.print()">Print page</button>
      </div>
    </div>
  </section>
  <section class="panel">
    <h2>About this ebook</h2>
    <p>{esc(summary)}</p>
  </section>
  <section class="panel">
    <h2>Best for</h2>
    <ul>
      <li>{esc(age_label)}</li>
      <li>{esc(book.get("topic") or book_type)}</li>
      <li>Reading together at home or in class</li>
      <li>Print or tablet use</li>
    </ul>
  </section>
  {games}
</main>
<footer>
  <div>
    <a href="../index.html">Home</a> ·
    <a href="../library.html">Library</a> ·
    <a href="../privacy.html">Privacy</a><br>
    © Curiosity Trail Kids
  </div>
</footer>
<script>
(function(){{
  const root=document.getElementById('sound-game');
  if(!root) return;
  const msg=document.getElementById('game-msg');
  const buttons=[...root.querySelectorAll('.word-btn')];
  let found=0;
  const total=buttons.filter(b=>b.dataset.ok==='1').length;
  buttons.forEach(btn=>btn.addEventListener('click',()=>{{
    if(btn.dataset.ok==='1'){{
      if(!btn.classList.contains('correct')){{btn.classList.add('correct');found++;msg.textContent=found===total?'Great job! You found all the short‑a words.':'Yes! That has the short‑a sound.';}}
    }} else {{
      btn.classList.add('wrong');msg.textContent='Not that one. Listen for a as in map.';
    }}
  }}));
  const reset=document.getElementById('reset-game');
  if(reset) reset.addEventListener('click',()=>{{found=0;buttons.forEach(b=>b.classList.remove('correct','wrong'));msg.textContent='Find the short‑a words.';}});
}})();
</script>
</body>
</html>
"""


def main() -> None:
    data = json.loads(LIBRARY.read_text(encoding="utf-8"))
    books = [
        b
        for b in data.get("ebooks", [])
        if (b.get("status") or "published") == "published" and b.get("slug")
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for book in books:
        out = OUT_DIR / f"{book['slug']}.html"
        out.write_text(page_html(book), encoding="utf-8")
        written.append(out.relative_to(ROOT).as_posix())
        print("wrote", out)

    print(f"Generated {len(written)} pages in {OUT_DIR}")


if __name__ == "__main__":
    main()
