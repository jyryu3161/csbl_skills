#!/usr/bin/env python3
"""
Sample exact hex colors from an image at given pixel coordinates.
Averages a small radius around each point to avoid anti-aliasing edge noise.

Usage:
    python color_sample.py <image_path> 120,340 500,80 900,600
    python color_sample.py <image_path> 120,340 --radius 5

Never eyeball colors from a screenshot description alone — sample them.
Mismatched fills/text colors are one of the most common visible defects
in reconstructions.
"""
import argparse
from PIL import Image


def sample(img, x, y, radius):
    w, h = img.size
    x0, x1 = max(0, x - radius), min(w, x + radius + 1)
    y0, y1 = max(0, y - radius), min(h, y + radius + 1)
    region = img.crop((x0, y0, x1, y1))
    pixels = list(region.getdata())
    n = len(pixels)
    r = sum(p[0] for p in pixels) // n
    g = sum(p[1] for p in pixels) // n
    b = sum(p[2] for p in pixels) // n
    return r, g, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image_path")
    ap.add_argument("points", nargs="+", help="x,y pixel coordinates")
    ap.add_argument("--radius", type=int, default=3)
    args = ap.parse_args()

    img = Image.open(args.image_path).convert("RGB")
    for p in args.points:
        x_str, y_str = p.split(",")
        x, y = int(x_str), int(y_str)
        r, g, b = sample(img, x, y, args.radius)
        print(f"({x},{y}) -> #{r:02X}{g:02X}{b:02X}  rgb({r},{g},{b})")


if __name__ == "__main__":
    main()
