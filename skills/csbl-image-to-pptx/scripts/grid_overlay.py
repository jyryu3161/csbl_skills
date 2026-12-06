#!/usr/bin/env python3
"""
Overlay a labeled coordinate grid on a source image so Claude can read
pixel positions accurately instead of eyeballing them.

Usage:
    python grid_overlay.py <image_path> [--step 100] [--out gridded.png]

Produces an image with grid lines every `step` pixels, each line labeled
with its pixel coordinate. Use this BEFORE transcribing element positions —
view the gridded output and read off (x, y) for each element's corners
directly from the labels instead of guessing.
"""
import argparse
import os
from PIL import Image, ImageDraw, ImageFont


def get_font(size):
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(candidate):
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image_path")
    ap.add_argument("--step", type=int, default=100, help="grid spacing in px")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    img = Image.open(args.image_path).convert("RGB")
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    font = get_font(max(12, args.step // 8))
    line_color = (255, 0, 0, 140)
    label_bg = (255, 0, 0, 180)

    for x in range(0, w, args.step):
        draw.line([(x, 0), (x, h)], fill=line_color, width=1)
        draw.rectangle([x, 0, x + 34, 14], fill=label_bg)
        draw.text((x + 2, 0), str(x), fill="white", font=font)
    for y in range(0, h, args.step):
        draw.line([(0, y), (w, y)], fill=line_color, width=1)
        draw.rectangle([0, y, 34, y + 14], fill=label_bg)
        draw.text((2, y), str(y), fill="white", font=font)

    out = args.out or (
        os.path.splitext(args.image_path)[0] + "_grid.png"
    )
    img.save(out)
    print(f"Image size: {w}x{h}px")
    print(f"Gridded image saved to: {out}")
    print("View this image and read (x,y) pixel coordinates directly from the red labels.")


if __name__ == "__main__":
    main()
