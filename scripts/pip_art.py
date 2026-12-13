"""Pip the Fox: the Curiosity Trail Kids mascot, drawn once and rendered two ways.

The artwork is a list of simple shapes. `draw_shapes` paints them onto a ReportLab
canvas (PDFs) and `to_svg` turns the same shapes into SVG files (website, brand kit).
Run `python scripts/pip_art.py` to (re)write the SVG files.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FUR = "#F08A24"
DARK = "#C96A12"
CREAM = "#FFF8E8"
NAVY = "#14285A"
RED = "#E8452C"
YELLOW = "#FFD91A"
PINK = "#F6A58B"
WHITE = "#FFFFFF"

# Shape kinds:
#   ("ellipse", cx, cy, rx, ry, fill, stroke_width)
#   ("rrect", x, y, w, h, radius, fill, stroke_width)
#   ("poly", [(x, y), ...], fill, stroke_width)
#   ("path", [("M", x, y), ("C", x1, y1, x2, y2, x, y), ("L", x, y), ("Z",)], fill_or_None, stroke_width)
#   ("line", x1, y1, x2, y2, colour, width)

HEAD = [
    ("poly", [(56, 72), (60, 20), (94, 56)], FUR, 3),
    ("poly", [(64, 62), (66, 36), (82, 56)], DARK, 0),
    ("poly", [(144, 72), (140, 20), (106, 56)], FUR, 3),
    ("poly", [(136, 62), (134, 36), (118, 56)], DARK, 0),
    ("ellipse", 100, 96, 54, 45, FUR, 3),
    ("ellipse", 100, 114, 40, 25, CREAM, 0),
    ("ellipse", 66, 112, 7, 5, PINK, 0),
    ("ellipse", 134, 112, 7, 5, PINK, 0),
    ("ellipse", 82, 92, 6, 7, NAVY, 0),
    ("ellipse", 118, 92, 6, 7, NAVY, 0),
    ("ellipse", 84, 89, 2, 2, WHITE, 0),
    ("ellipse", 120, 89, 2, 2, WHITE, 0),
    ("ellipse", 100, 106, 8, 6, NAVY, 0),
    ("path", [("M", 92, 118), ("C", 96, 126, 104, 126, 108, 118)], None, 3),
]
HEAD_VB = (40, 14, 120, 132)

BODY = [
    ("path", [("M", 140, 205), ("C", 178, 222, 210, 190, 192, 148), ("C", 186, 178, 160, 186, 140, 182), ("Z",)], FUR, 3),
    ("rrect", 52, 142, 42, 68, 8, YELLOW, 3),
    ("rrect", 58, 184, 30, 20, 5, "#F5C400", 2),
    ("ellipse", 84, 248, 15, 10, DARK, 3),
    ("ellipse", 118, 248, 15, 10, DARK, 3),
    ("ellipse", 100, 192, 42, 52, FUR, 3),
    ("ellipse", 100, 204, 26, 36, CREAM, 0),
    ("line", 50, 214, 38, 228, NAVY, 6),
    ("ellipse", 28, 238, 16, 16, "#CFE8FF", 4),
    ("line", 64, 168, 50, 212, NAVY, 18),
    ("line", 64, 168, 50, 212, FUR, 12),
    ("ellipse", 50, 214, 9, 9, FUR, 3),
    ("line", 136, 168, 166, 122, NAVY, 18),
    ("line", 136, 168, 166, 122, FUR, 12),
    ("ellipse", 168, 116, 10, 10, FUR, 3),
    ("ellipse", 100, 142, 36, 10, RED, 3),
    ("poly", [(116, 146), (138, 152), (130, 188), (112, 172)], RED, 3),
]
FULL = BODY + HEAD
FULL_VB = (8, 14, 204, 250)


def draw_shapes(c, shapes, vb, x, y, width):
    """Draw shapes with the bottom-left of the view box at (x, y). Returns the drawn height."""
    vx, vy, vw, vh = vb
    k = width / vw

    def X(px):
        return x + (px - vx) * k

    def Y(py):
        return y + (vy + vh - py) * k

    c.saveState()
    c.setLineJoin(1)
    c.setLineCap(1)
    for sh in shapes:
        kind = sh[0]
        if kind == "line":
            _, x1, y1, x2, y2, col, w = sh
            c.setStrokeColor(col)
            c.setLineWidth(w * k)
            c.line(X(x1), Y(y1), X(x2), Y(y2))
            continue
        if kind == "ellipse":
            _, cx, cy, rx, ry, fill, sw = sh
            _style(c, fill, sw, k)
            c.ellipse(X(cx - rx), Y(cy + ry), X(cx + rx), Y(cy - ry), stroke=1 if sw else 0, fill=1 if fill else 0)
        elif kind == "rrect":
            _, rx_, ry_, w, h, r, fill, sw = sh
            _style(c, fill, sw, k)
            c.roundRect(X(rx_), Y(ry_ + h), w * k, h * k, r * k, stroke=1 if sw else 0, fill=1 if fill else 0)
        elif kind == "poly":
            _, pts, fill, sw = sh
            _style(c, fill, sw, k)
            p = c.beginPath()
            p.moveTo(X(pts[0][0]), Y(pts[0][1]))
            for px, py in pts[1:]:
                p.lineTo(X(px), Y(py))
            p.close()
            c.drawPath(p, stroke=1 if sw else 0, fill=1 if fill else 0)
        elif kind == "path":
            _, ops, fill, sw = sh
            _style(c, fill, sw, k)
            p = c.beginPath()
            for op in ops:
                if op[0] == "M":
                    p.moveTo(X(op[1]), Y(op[2]))
                elif op[0] == "L":
                    p.lineTo(X(op[1]), Y(op[2]))
                elif op[0] == "C":
                    p.curveTo(X(op[1]), Y(op[2]), X(op[3]), Y(op[4]), X(op[5]), Y(op[6]))
                elif op[0] == "Z":
                    p.close()
            c.drawPath(p, stroke=1 if sw else 0, fill=1 if fill else 0)
    c.restoreState()
    return vh * k


def _style(c, fill, sw, k):
    if fill:
        c.setFillColor(fill)
    c.setStrokeColor(NAVY)
    c.setLineWidth(max(sw, 0.01) * k)


def to_svg(shapes, vb, title="Pip the Fox"):
    vx, vy, vw, vh = vb
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx} {vy} {vw} {vh}" role="img" aria-label="{title}">']
    out.append('<g stroke-linejoin="round" stroke-linecap="round">')
    for sh in shapes:
        kind = sh[0]
        if kind == "line":
            _, x1, y1, x2, y2, col, w = sh
            out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}"/>')
            continue
        if kind == "ellipse":
            _, cx, cy, rx, ry, fill, sw = sh
            geo = f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"'
        elif kind == "rrect":
            _, x, y, w, h, r, fill, sw = sh
            geo = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"'
        elif kind == "poly":
            _, pts, fill, sw = sh
            geo = '<polygon points="' + " ".join(f"{a},{b}" for a, b in pts) + '"'
        else:
            _, ops, fill, sw = sh
            d = " ".join(op[0] + " " + " ".join(str(n) for n in op[1:]) if len(op) > 1 else "Z" for op in ops)
            geo = f'<path d="{d}"'
        fill_attr = f'fill="{fill}"' if fill else 'fill="none"'
        stroke_attr = f'stroke="{NAVY}" stroke-width="{sw}"' if sw else 'stroke="none"'
        out.append(f"{geo} {fill_attr} {stroke_attr}/>")
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def main():
    (ROOT / "assets" / "logo").mkdir(parents=True, exist_ok=True)
    (ROOT / "website" / "img").mkdir(parents=True, exist_ok=True)
    full = to_svg(FULL, FULL_VB, "Pip the Fox waving")
    head = to_svg(HEAD, HEAD_VB, "Pip the Fox")
    (ROOT / "assets" / "logo" / "pip.svg").write_text(full, encoding="utf-8")
    (ROOT / "assets" / "logo" / "pip-head.svg").write_text(head, encoding="utf-8")
    (ROOT / "website" / "img" / "pip.svg").write_text(full, encoding="utf-8")
    (ROOT / "website" / "img" / "pip-head.svg").write_text(head, encoding="utf-8")
    print("Wrote pip.svg and pip-head.svg")


if __name__ == "__main__":
    main()
