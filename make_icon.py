"""Generate build/app.ico for the Windows executable."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def generate_ico(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Crimson badge with gold border
    draw.rounded_rectangle((12, 12, 244, 244), radius=48, fill=(184, 59, 43, 255), outline=(245, 209, 127, 255), width=10)

    font = None
    for font_candidate in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ):
        if Path(font_candidate).is_file():
            font = ImageFont.truetype(font_candidate, 132)
            break
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "劫", font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (size - w) / 2 - bbox[0]
    y = (size - h) / 2 - bbox[1]
    draw.text((x, y), "劫", font=font, fill=(255, 244, 214, 255))

    img.save(out_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "build" / "app.ico"
    generate_ico(target)
    print(f"Generated {target}")
