#!/usr/bin/env python3
"""
Mine empirical writing-style benchmarks (sentence length, punctuation rates, voice ratios,
top active verbs, discourse openers, transitions, and preferred vs avoided lexical pairs)
from ANY folder of reference papers (.md, .txt, or .docx).

Usage:
  python3 extract_corpus_style.py <reference_papers_dir> [--out profile.md]
"""

import argparse
import re
import statistics
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"


def read_doc(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
        return "\n\n".join("".join(t.text or "" for t in p.iter(f"{W}t")).strip() for p in root.iter(f"{W}p"))
    return path.read_text(encoding="utf-8", errors="ignore")


def strip_refs_and_markup(text: str) -> str:
    m = re.search(r"\n(?:#+\s*)?(?:References|Acknowledgements?|Supporting Information)\b", text, re.I)
    body = text[: m.start()] if m else text
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = re.sub(r"&\w+;", " ", body)
    body = re.sub(r"\$[^$]+\$", "X", body)
    body = re.sub(r"\|[^\n]+\|", "", body)
    return body


def split_sections(md: str):
    body = strip_refs_and_markup(md)
    heads = list(re.finditer(r"(?:^|\n)(?:#{1,3}\s+|\*\*)([^\n*]{3,60})(?:\*\*)?\s*\n", body))
    secs = {"abstract": [], "intro": [], "methods": [], "results": [], "discussion": [], "conclusion": []}
    for i, h in enumerate(heads):
        title = h.group(1).strip().lower()
        chunk = body[h.end() : (heads[i + 1].start() if i + 1 < len(heads) else len(body))].strip()
        if len(chunk.split()) < 30:
            continue
        if "abstract" in title or "summary" in title:
            secs["abstract"].append(chunk)
        elif "introduction" in title:
            secs["intro"].append(chunk)
        elif "discussion" in title and "result" not in title:
            secs["discussion"].append(chunk)
        elif "conclusion" in title:
            secs["conclusion"].append(chunk)
        elif "method" in title or "experimental" in title or "materials" in title:
            secs["methods"].append(chunk)
        elif "result" in title:
            secs["results"].append(chunk)
    return secs, body


def main():
    ap = argparse.ArgumentParser(description="Extract empirical writing style profile from reference papers.")
    ap.add_argument("corpus_dir", type=Path, help="Folder containing reference .md, .txt, or .docx papers")
    ap.add_argument("--out", type=Path, default=None, help="Optional output Markdown report path")
    args = ap.parse_args()

    files = sorted(
        p
        for p in args.corpus_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in (".md", ".txt", ".docx") and not p.name.startswith("~$")
    )
    if not files:
        raise SystemExit(f"No .md, .txt, or .docx files found in {args.corpus_dir}")

    sec_texts = {k: [] for k in ("abstract", "intro", "methods", "results", "discussion", "conclusion")}
    verbs_we = Counter()
    to_openers = Counter()
    intro_last_openers = Counter()
    all_bodies = []

    stop_we = {
        "have", "had", "were", "are", "can", "could", "will", "would", "should", "may", "might",
        "did", "do", "not", "therefore", "thus", "here", "next", "then", "also", "first", "and",
    }

    for f in files:
        raw = read_doc(f)
        secs, body = split_sections(raw)
        all_bodies.append(body)
        for k, chunks in secs.items():
            if chunks:
                joined = "\n\n".join(chunks)
                sec_texts[k].append(joined)
                if k == "intro":
                    paras = [x.strip() for x in joined.split("\n\n") if len(x.strip().split()) > 25]
                    if paras:
                        m_op = re.match(r"^([A-Za-z]+(?:\s+[A-Za-z]+){0,3}[,:]?)", paras[-1])
                        if m_op:
                            intro_last_openers[m_op.group(1)] += 1

        for m in re.finditer(r"\b[Ww]e\s+(?:also\s+|further\s+|next\s+|then\s+|first\s+)?([a-z]+(?:ed|e|s)?)\b", body):
            v = m.group(1).lower()
            if v not in stop_we and len(v) > 2:
                verbs_we[v] += 1
        for m in re.finditer(r"(?:^|\.\s+)To\s+([a-z]+)\b", body):
            to_openers["To " + m.group(1).lower()] += 1

    lines = [
        f"# Custom Reference Corpus Style Profile ({len(files)} papers)",
        "",
        "## Per-Section Quantitative Benchmarks",
        "",
        "| Section | Docs | Sentences | Median w | Mean w | Em-dash / 1k | Colon-splice / 1k | Active `we` | Passive | `(Fig./Table)` : Subject |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for k in ("abstract", "intro", "methods", "results", "discussion", "conclusion"):
        joined = "\n\n".join(sec_texts[k])
        if not joined.strip():
            continue
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", joined) if 6 <= len(s.split()) <= 120]
        slens = [len(s.split()) for s in sents] or [0]
        wc = max(1, len(joined.split()))
        em = joined.count("—") * 1000 / wc
        col = len(re.findall(r"[a-z]\s*:\s+[a-z]", joined)) * 1000 / wc
        we_pct = 100.0 * sum(1 for s in sents if re.search(r"\b(?:we|our)\b", s, re.I)) / max(1, len(sents))
        pass_pct = 100.0 * sum(1 for s in sents if re.search(r"\b(?:was|were|been|is|are)\s+[a-z]+ed\b", s)) / max(1, len(sents))
        fp = len(re.findall(r"\((?:Fig|Figure|Table|Supplementary)[^)]*\)", joined, re.I))
        fs = len(re.findall(r"(?:^|\.\s+)(?:Fig\.|Figure|Table)\s+\d+[A-Za-z]?\s+(?:shows|illustrates|presents)", joined))
        lines.append(
            f"| **{k}** | {len(sec_texts[k])} | {len(sents)} | {statistics.median(slens):.1f} | "
            f"{statistics.mean(slens):.1f} | {em:.2f} | {col:.2f} | {we_pct:.1f}% | {pass_pct:.1f}% | {fp}:{fs} |"
        )

    low = "\n".join(all_bodies).lower()
    tot_w = len(low.split())
    lines += [
        "",
        f"Total cleaned body words analyzed: **{tot_w:,}**",
        "",
        "## Top Verbs Following `we`",
        ", ".join(f"`{k}` ({v})" for k, v in verbs_we.most_common(30)),
        "",
        "## Top `To [verb]...` Purpose Openers",
        ", ".join(f"`{k}` ({v})" for k, v in to_openers.most_common(20)),
        "",
        "## Top Introduction Final-Paragraph Openers",
        ", ".join(f"`{k}` ({v})" for k, v in intro_last_openers.most_common(10)) or "(none detected)",
        "",
        "## Key Lexical Ratios",
    ]
    pairs = [
        ("compared with / compared to", r"\bcompared\s+(?:with|to)\b", "versus", r"\bversus\b"),
        ("however,", r"\bhowever,", "nevertheless,", r"\bnevertheless,"),
        ("reduced / decreased", r"\b(?:reduced|decreased)\b", "lowered", r"\blowered\b"),
        ("achieved / showed", r"\b(?:achieved|showed)\b", "attained / conferred", r"\b(?:attained|conferred)\b"),
        ("compared / evaluated", r"\b(?:compared|evaluated)\b", "benchmarked", r"\bbenchmarked\b"),
    ]
    for a_lbl, a_pat, b_lbl, b_pat in pairs:
        ca = len(re.findall(a_pat, low))
        cb = len(re.findall(b_pat, low))
        lines.append(f"- `{a_lbl}` (**{ca}**) vs `{b_lbl}` (**{cb}**)")

    report = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(report, encoding="utf-8")
        print(f"Wrote custom style profile to {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
