#!/usr/bin/env python3
"""extract_source.py — Unified PDF / Markdown chapter extractor (+ optional PDF 300dpi figure extraction)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def run_cmd(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return res.stdout


def extract_pdf(pdf_path: Path, start_page: int, end_page: int, out_dir: Path, extract_figures: bool = False) -> dict[str, Any]:
    info_raw = run_cmd(["pdfinfo", str(pdf_path)])
    meta: dict[str, str] = {}
    for line in info_raw.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()

    total_pages = int(meta.get("Pages", "0") or 0)
    if end_page <= 0 or end_page > total_pages:
        end_page = total_pages
    if start_page < 1 or start_page > end_page:
        raise ValueError(f"Invalid page range: {start_page}..{end_page} (total {total_pages})")

    pages: list[dict[str, Any]] = []
    figures: list[dict[str, Any]] = []
    for p in range(start_page, end_page + 1):
        txt = run_cmd(["pdftotext", "-f", str(p), "-l", str(p), str(pdf_path), "-"])
        cleaned = txt.replace("\x0c", "").strip()
        for m in re.finditer(r"(Figure\s+\d+-\d+\.\s+[^\n]+(?:\n(?![A-Z][a-z]+:)[^\n]{1,90})?)", cleaned):
            cap = re.sub(r"\s+", " ", m.group(1)).strip()
            figures.append({"pdf_page": p, "caption": cap})
        pages.append({
            "pdf_page": p,
            "char_count": len(cleaned),
            "word_count": len(cleaned.split()),
            "text": cleaned,
        })

    extracted_images: list[dict[str, Any]] = []
    if extract_figures and shutil.which("pdfimages"):
        fig_dir = out_dir / "pdf_figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        for old in fig_dir.glob("fig-*.png"):
            old.unlink()
        subprocess.run(
            ["pdfimages", "-png", "-f", str(start_page), "-l", str(end_page), str(pdf_path), str(fig_dir / "fig")],
            check=True,
        )
        from PIL import Image
        for img_p in sorted(fig_dir.glob("fig-*.png")):
            w, h = Image.open(img_p).size
            extracted_images.append({"file": str(img_p), "name": img_p.name, "width": w, "height": h})

    combined = "\n\n---\n\n".join(f"<!-- pdf_page: {pg['pdf_page']} -->\n{pg['text']}" for pg in pages)
    return {
        "source_type": "pdf",
        "source_file": str(pdf_path.resolve()),
        "source_metadata": {
            "title": meta.get("Title", pdf_path.stem),
            "author": meta.get("Author", ""),
            "total_pages": total_pages,
            "start_page": start_page,
            "end_page": end_page,
        },
        "figures": figures,
        "extracted_images": extracted_images,
        "pages": pages,
        "markdown_text": combined,
        "total_words": sum(pg["word_count"] for pg in pages),
        "sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest(),
    }


def extract_markdown(md_path: Path, section_query: str = "") -> dict[str, Any]:
    raw = md_path.read_text(encoding="utf-8")
    sections: list[dict[str, Any]] = []
    cur_heading = md_path.stem
    cur_level = 1
    cur_lines: list[str] = []
    in_fence = False

    for line in raw.splitlines():
        if re.match(r"^\s*```", line):
            in_fence = not in_fence
            cur_lines.append(line)
            continue
        m = None if in_fence else re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            if cur_lines:
                sections.append({"level": cur_level, "heading": cur_heading, "text": "\n".join(cur_lines).strip()})
            cur_level = len(m.group(1))
            cur_heading = m.group(2).strip()
            cur_lines = [line]
        else:
            cur_lines.append(line)
    if cur_lines:
        sections.append({"level": cur_level, "heading": cur_heading, "text": "\n".join(cur_lines).strip()})

    if section_query:
        q = section_query.lower()
        selected = [s for s in sections if q in s["heading"].lower()]
        if not selected:
            raise ValueError(f"No markdown section matched query: {section_query!r}")
    else:
        selected = sections

    combined = "\n\n".join(s["text"] for s in selected)
    figures = [{"index": i, "caption": m.group(1), "path": m.group(2)} for i, m in enumerate(re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", combined), 1)]

    return {
        "source_type": "markdown",
        "source_file": str(md_path.resolve()),
        "source_metadata": {
            "title": selected[0]["heading"] if selected else md_path.stem,
            "section_query": section_query,
            "section_count": len(selected),
        },
        "figures": figures,
        "extracted_images": [],
        "sections": selected,
        "markdown_text": combined,
        "total_words": len(combined.split()),
        "sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract a PDF chapter (+ embedded images) or Markdown source into SSOT files.")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--chapter-id", default="ch01")
    ap.add_argument("--title", default="")
    ap.add_argument("--start-page", type=int, default=1)
    ap.add_argument("--end-page", type=int, default=0)
    ap.add_argument("--section", default="")
    ap.add_argument("--extract-figures", action="store_true", help="Extract embedded raster figures from PDF via pdfimages")
    args = ap.parse_args()

    src = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ext = src.suffix.lower()
    if ext == ".pdf":
        data = extract_pdf(src, args.start_page, args.end_page, out_dir, extract_figures=args.extract_figures)
    elif ext in {".md", ".markdown", ".txt"}:
        data = extract_markdown(src, args.section)
    else:
        print(f"ERROR: unsupported input extension: {ext}", file=sys.stderr)
        return 1

    data["chapter_id"] = args.chapter_id
    data["chapter_title"] = args.title or data["source_metadata"].get("title", args.chapter_id)

    json_payload = {k: v for k, v in data.items() if k != "markdown_text"}
    (out_dir / "chapter_extract.json").write_text(json.dumps(json_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    header = [
        f"# {data['chapter_title']}",
        "",
        f"- Chapter ID: `{data['chapter_id']}`",
        f"- Source Type: `{data['source_type']}`",
        f"- Source File: `{src.name}`",
        f"- Word Count: `{data['total_words']}`",
        f"- Figures Detected: `{len(data['figures'])}`",
        f"- Extracted Images: `{len(data['extracted_images'])}`",
        "",
        "---",
        "",
    ]
    (out_dir / "chapter_source.md").write_text("\n".join(header) + data["markdown_text"] + "\n", encoding="utf-8")
    print(f"EXTRACTED: {data['chapter_id']} ({data['source_type']}) -> {data['total_words']} words, {len(data['figures'])} captions, {len(data['extracted_images'])} images -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
