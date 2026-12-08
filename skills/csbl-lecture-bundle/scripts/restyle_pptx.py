#!/usr/bin/env python3
"""restyle_pptx.py — Mode B: Restyle an existing .pptx onto the lecture-kit Slide Master template."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from lecture_deck_kit import LectureDeck  # noqa: E402


def extract_existing_pptx(src_pptx: Path, asset_dir: Path) -> list[dict[str, Any]]:
    prs = Presentation(str(src_pptx))
    asset_dir.mkdir(parents=True, exist_ok=True)
    slides_data: list[dict[str, Any]] = []

    for idx, slide in enumerate(prs.slides, 1):
        title = ""
        bullets: list[str] = []
        tables: list[dict[str, Any]] = []
        images: list[str] = []
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()

        # Sort shapes top-to-bottom, left-to-right for natural reading order
        ordered = sorted(slide.shapes, key=lambda sh: (int(sh.top or 0), int(sh.left or 0)))
        img_idx = 0
        for sh in ordered:
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                img_idx += 1
                ext = sh.image.ext or "png"
                out_img = asset_dir / f"s{idx:02d}_img{img_idx:02d}.{ext}"
                out_img.write_bytes(sh.image.blob)
                images.append(str(out_img))
            elif sh.has_table:
                tbl = sh.table
                rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in tbl.rows]
                if rows:
                    tables.append({"headers": rows[0], "rows": rows[1:]})
            elif sh.has_text_frame:
                lines = [p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip()]
                if not lines:
                    continue
                if not title:
                    title = lines[0]
                    bullets.extend(lines[1:])
                else:
                    bullets.extend(lines)

        slides_data.append({
            "index": idx,
            "title": title or f"Slide {idx}",
            "bullets": bullets,
            "tables": tables,
            "images": images,
            "notes": notes,
        })
    return slides_data


def rebuild_onto_master(
    slides_data: list[dict[str, Any]],
    out_pptx: Path,
    lang: str = "ko",
    footer: str = "Soongsil University · Jae Yong Ryu",
):
    deck = LectureDeck(lang=lang, footer=footer)

    for idx, sd in enumerate(slides_data, 1):
        title = sd["title"]
        bullets = sd["bullets"]
        tables = sd["tables"]
        images = sd["images"]
        notes = sd["notes"]

        if idx == 1:
            subtitle = " / ".join(bullets[:2]) if bullets else ""
            deck.add_cover(
                kicker="LECTURE SLIDES",
                title=title,
                subtitle=subtitle,
                author_line=footer,
                notes=notes,
            )
            continue

        lead = bullets[0] if (bullets and len(bullets[0]) <= 70 and len(bullets) > 1) else ""
        body_bullets = bullets[1:] if lead else bullets
        pairs = [("", b) for b in body_bullets[:8]]

        if images and pairs:
            deck.add_figure_slide(
                title=title,
                lead=lead,
                img_path=images[0],
                caption="",
                bullets=pairs,
                mode="split_left_fig",
                notes=notes,
            )
        elif images:
            deck.add_figure_slide(
                title=title,
                lead=lead,
                img_path=images[0],
                caption="",
                mode="full_fig",
                notes=notes,
            )
        elif tables:
            s = deck.add_slide(title=title, lead=lead, notes=notes)
            top_y = getattr(s, "_body_y", 1.72)
            t0 = tables[0]
            ncols = max(1, len(t0["headers"]))
            ratios = [1.0 / ncols] * ncols
            tbl_h = 3.2 if pairs else 4.6
            deck.add_table(s, 0.72, top_y, 11.89, tbl_h, t0["headers"], t0["rows"][:8], ratios)
            if pairs:
                deck.add_bullets(s, 0.72, top_y + tbl_h + 0.25, 11.89, 1.4, pairs[:4], size=12.8)
        else:
            s = deck.add_slide(title=title, lead=lead, notes=notes)
            top_y = getattr(s, "_body_y", 1.72)
            if pairs:
                deck.add_bullets(s, 0.72, top_y + 0.08, 11.89, 4.90, pairs, size=14.0, space_after=10)

    deck.save(str(out_pptx))


def main() -> int:
    ap = argparse.ArgumentParser(description="Restyle an existing PPTX deck onto the lecture-kit Slide Master.")
    ap.add_argument("--input", required=True, help="Existing input .pptx path")
    ap.add_argument("--output", required=True, help="Restyled output .pptx path")
    ap.add_argument("--lang", default="ko", choices=["ko", "en"])
    ap.add_argument("--footer", default="Soongsil University · Jae Yong Ryu", help="Slide Master footer credit (empty to omit)")
    ap.add_argument("--work-dir", default="", help="Directory for extracted images & JSON outline")
    args = ap.parse_args()

    src = Path(args.input)
    out = Path(args.output)
    work_dir = Path(args.work_dir) if args.work_dir else out.parent / "_restyle_work"
    slides_data = extract_existing_pptx(src, work_dir / "assets")
    (work_dir / "restyle_extract.json").write_text(
        json.dumps(slides_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    rebuild_onto_master(slides_data, out, lang=args.lang, footer=args.footer)
    print(f"RESTYLED PPTX: {src.name} ({len(slides_data)} slides) -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
