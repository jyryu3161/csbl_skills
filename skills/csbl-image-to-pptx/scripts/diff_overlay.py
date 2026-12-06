#!/usr/bin/env python3
"""
Compare the original source image against a rendered slide image, producing:
  1. A side-by-side image (original | rendered)
  2. A blended overlay (rendered at 50% opacity on top of original) that
     makes positional/size drift jump out visually.

Usage:
    python diff_overlay.py original.png rendered.png --out-prefix qa/round1

Run this after every render during the QA loop. Look at the blended overlay
first — misaligned edges show up as visible "ghosting"/doubling. Then check
the side-by-side for color, font, and content differences.
"""
import argparse
import os
from PIL import Image, ImageChops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("original")
    ap.add_argument("rendered")
    ap.add_argument("--out-prefix", default="diff")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out_prefix) or ".", exist_ok=True)

    orig = Image.open(args.original).convert("RGB")
    rend = Image.open(args.rendered).convert("RGB")

    # Match rendered to original's aspect/size for fair comparison
    rend_resized = rend.resize(orig.size)

    # Side by side
    sbs = Image.new("RGB", (orig.width * 2 + 20, orig.height), "white")
    sbs.paste(orig, (0, 0))
    sbs.paste(rend_resized, (orig.width + 20, 0))
    sbs_path = f"{args.out_prefix}_side_by_side.png"
    sbs.save(sbs_path)

    # Blended overlay
    blended = Image.blend(orig, rend_resized, alpha=0.5)
    blend_path = f"{args.out_prefix}_overlay.png"
    blended.save(blend_path)

    print(f"Side-by-side: {sbs_path}")
    print(f"Blended overlay: {blend_path}")
    print("View both. Ghosting/doubling in the overlay = position or size drift.")


if __name__ == "__main__":
    main()
