"""Regenerate the mobile app icons with Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent / "icons"
OUT.mkdir(exist_ok=True)
FONT = Path("C:/Windows/Fonts/segoeuib.ttf")


def icon(size, maskable=False):
    scale = 4
    edge = size * scale
    image = Image.new("RGB", (edge, edge), "#087b70" if maskable else "#f5f7f7")
    draw = ImageDraw.Draw(image)
    if not maskable:
        inset = edge // 10
        draw.rounded_rectangle((inset, inset, edge - inset, edge - inset), radius=edge // 6, fill="#087b70")
    font = ImageFont.truetype(str(FONT), int(edge * (0.48 if maskable else 0.54)))
    draw.text((edge // 2, edge // 2 - edge // 40), "E", anchor="mm", font=font, fill="white")
    return image.resize((size, size), Image.Resampling.LANCZOS)


icon(192).save(OUT / "icon-192.png")
icon(512).save(OUT / "icon-512.png")
icon(512, maskable=True).save(OUT / "icon-maskable-512.png")
