"""The PoopWatch icon: the pile of poo emoji, drawn from the Windows emoji font.

Drawing it here means no image file has to be stored in the repo. If the font
is missing, a plain brown dot is drawn instead.
"""
from __future__ import annotations

import os
from pathlib import Path

POO = "\U0001F4A9"
GLYPH_PX = 109  # font size used to draw the glyph before it is scaled down


def _emoji_font_path() -> Path:
    return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Fonts" / "seguiemj.ttf"


def render(size: int):
    """A square RGBA image of the icon, `size` pixels on each side."""
    from PIL import Image, ImageDraw, ImageFont

    glyph = None
    try:
        font = ImageFont.truetype(str(_emoji_font_path()), GLYPH_PX)
        canvas = Image.new("RGBA", (GLYPH_PX + 60, GLYPH_PX + 60), (0, 0, 0, 0))
        ImageDraw.Draw(canvas).text((30, 30), POO, font=font, embedded_color=True)
        box = canvas.getbbox()
        if box:
            glyph = canvas.crop(box)
    except OSError:
        glyph = None

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if glyph is None:
        pad = size // 10
        ImageDraw.Draw(img).ellipse(
            (pad, pad, size - pad, size - pad), fill=(139, 90, 43, 255))
        return img

    # Fit the glyph inside the square, keeping its shape, with a small margin.
    room = int(size * 0.9)
    scale = min(room / glyph.width, room / glyph.height)
    fitted = glyph.resize(
        (max(1, round(glyph.width * scale)), max(1, round(glyph.height * scale))),
        Image.LANCZOS)
    img.paste(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2), fitted)
    return img
