#!/usr/bin/env python3
"""Cut one picture of a Spanish deck into mus/cards/*.svg:  python3 tools/build_cards.py deck.jpg

Expects rows oros, copas, espadas, bastos, columns 1 to 12, and the back at the end of the first row, on black.
Files keep the names the mus table already uses, so a rebuild of that page keeps the deck.
"""
import base64
import io
import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mus", "cards")
SCALE, EDGE = 3, 3                  # enlarge; pixels of rounded border to cut away
deck = Image.open(sys.argv[1]).convert("RGB")
grey = deck.convert("L").load()
width, height = deck.size


def runs(lit, n):
    out, start = [], None
    for i in range(n + 1):
        on = i < n and lit(i)
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append((start, i))
            start = None
    return [r for r in out if r[1] - r[0] > 20]


cols = runs(lambda x: sum(grey[x, y] > 90 for y in range(height // 4)) > height / 15, width)
rows = runs(lambda y: sum(grey[x, y] > 90 for x in range(int(width * .85))) > width / 4, height)
assert len(cols) == 13 and len(rows) == 4, (cols, rows)


def write(name, col, row, back=False):
    art = deck.crop((col[0] + EDGE, row[0] + EDGE, col[1] - EDGE, row[1] - EDGE))
    art = art.resize((art.width * SCALE, art.height * SCALE), Image.LANCZOS)
    buf = io.BytesIO()
    art.save(buf, "WEBP", quality=86)
    w = 100
    h = w * art.height / art.width
    tall = 161.8                    # the table draws cards at this ratio; add white rather than stretch
    data = base64.b64encode(buf.getvalue()).decode()
    fit = f'y="0" height="{tall}" preserveAspectRatio="xMidYMid slice"' if back else f'y="{(tall - h) / 2:.1f}" height="{h:.1f}"'
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{tall}" viewBox="0 0 {w} {tall}">'
                 f'<rect width="{w}" height="{tall}" fill="#fbfbfb"/><image x="0" {fit} width="{w}" href="data:image/webp;base64,{data}"/></svg>\n')


for suit, row in zip(("coins", "cups", "swords", "clubs"), rows):
    for number in (1, 2, 3, 4, 5, 6, 7, 10, 11, 12):
        write(f"card_{suit}_{number:02d}.svg", cols[number - 1], row)
write("card_back.svg", cols[12], rows[0], back=True)
print("41 cards")
