"""Draw the picture that social sites show when someone shares a link.

Run it once and commit the PNG:

    python -m tools.site_assets.make_link_preview_image
"""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path("site/public/link_preview.png")
WIDTH = 1200
HEIGHT = 630
BACKGROUND = (255, 255, 255)
INK = (27, 27, 27)
MUTED = (85, 95, 104)
ACCENT = (26, 94, 156)

TITLE = "Pain to Proof"
INTRO = (
    "Real problems people have with AI-built software. For each one, I build "
    "a small fix and prove it works with real numbers."
)
STRAPLINE = "Real problems. Small fixes. Real numbers."


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = (
        ["seguisb.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def draw_image() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    draw.rectangle([(0, 0), (WIDTH, 14)], fill=ACCENT)

    draw.text((80, 120), TITLE, font=load_font(86, bold=True), fill=INK)

    intro_font = load_font(38)
    y = 260
    for line in textwrap.wrap(INTRO, width=52):
        draw.text((80, y), line, font=intro_font, fill=MUTED)
        y += 54

    draw.text((80, HEIGHT - 120), STRAPLINE, font=load_font(34, bold=True), fill=ACCENT)
    return image


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    draw_image().save(OUTPUT, "PNG")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
