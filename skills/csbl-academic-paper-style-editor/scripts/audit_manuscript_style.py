#!/usr/bin/env python3
"""
Automated stylometric, IMRaD-gate, number-preservation, and DOCX Track Changes auditor
for the csbl-academic-paper-style-editor skill.

Usage:
  python3 audit_manuscript_style.py <manuscript.docx|md|txt>
      [--orig <original.docx|md|txt>]
      [--tracked <tracked.docx>]
      [--cover-letter]
      [--max-sent 45]
      [--strict]
"""

import argparse
import re
import statistics
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

AI_REPLACEMENTS = [
    ("em_dash", r"—", "Replace with commas, parentheses, relative clause, or split sentence"),
    ("versus_prose", r"(?<!-)\bversus\b(?!-)", "Use 'compared with' or 'and ..., respectively' (keep 'observed-versus-predicted')"),
    ("attained", r"\battained\b", "Use 'achieved', 'reached', or 'showed'"),
    ("surpassed", r"\bsurpassed\b", "Use 'exceeded' or 'outperformed'"),
    ("lowered", r"\blowered\b", "Use 'reduced' or 'decreased'"),
    ("benchmarked", r"\bbenchmarked\b", "Use 'compared' or 'evaluated'"),
    ("conferred", r"\bconferred\b", "Use 'provided' or 'yielded'"),
    ("underscored", r"\bunderscored\b", "Use 'revealed', 'highlighted', or 'indicated'"),
    ("precluded", r"\bprecluded\b", "Use 'prevented' or 'was not possible'"),
    ("amortizing", r"\bamortiz\w*\b", "Use 'reducing the need to repeat'"),
    ("indispensable", r"\bindispensable\b", "Use 'necessary' or 'essential'"),
    ("albeit", r"\balbeit\b", "Use 'although'"),
    ("Critically,", r"\bCritically,", "Use 'Notably,'"),
    ("Nevertheless,", r"\bNevertheless,", "Use 'However,'"),
    ("merit_consideration", r"\bmerit(?:s)?\s+consideration\b", "Use 'of this study should be noted'"),
    ("delve", r"\bdelve[sd]?\b", "Use 'examine' or 'investigate'"),
    ("tapestry", r"\btapestry\b", "Remove or use concrete noun"),
    ("paramount", r"\bparamount\b", "Use 'important' or 'key'"),
    ("holistic", r"\bholistic\b", "Use 'comprehensive' or 'integrated'"),
    ("leveraging", r"\bleveraging\b", "Use 'using'"),
    ("micro_U00B5", "\u00b5", "Normalize U+00B5 micro sign to U+03BC Greek mu (μ)"),
]

SECTION_PATTERNS = [
    ("abstract", re.compile(r"^(?:#+\s*)?abstract\b", re.I)),
    ("keywords", re.compile(r"^(?:#+\s*)?keywords?\s*:", re.I)),
    ("intro", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?introduction\b", re.I)),
    ("methods", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?(?:materials?\s+and\s+methods?|methods?|experimental\s+section)\b", re.I)),
    ("results", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?results?(?:\s+and\s+discussion)?\b", re.I)),
    ("discussion", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?discussion\b", re.I)),
    ("conclusion", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?conclusions?\b", re.I)),
    ("keypoints", re.compile(r"^(?:#+\s*)?key\s+points?\b", re.I)),
    ("backmatter", re.compile(r"^(?:#+\s*)?(?:author\s+contributions?|funding|conflict\s+of\s+interest|ethics\s+approval|data\s+and\s+code\s+availability|acknowledg?ments?|author\s+biographies?|figure\s+legends?)\b", re.I)),
    ("references", re.compile(r"^(?:#+\s*)?(?:supplementary\s+)?references?\b", re.I)),
]


def read_docx_paragraphs(path: Path, accept_tracked: bool = False):
    """Extract paragraph strings from DOCX; optionally simulate Word Accept-All."""
    with zipfile.ZipFile(path, "r") as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras = []
    for p in root.iter(f"{W}p"):
        # Skip deleted paragraph marks when accepting tracked changes
        if accept_tracked:
            ppr = p.find(f"{W}pPr")
            if ppr is not None:
                rpr = ppr.find(f"{W}rPr")
                if rpr is not None and rpr.find(f"{W}del") is not None:
                    continue
            parts = []
            def walk(el):
                tag = el.tag
                if tag == f"{W}del" or tag == f"{W}delText":
                    return
                if tag == f"{W}t" and el.text:
                    parts.append(el.text)
                for ch in el:
                    walk(ch)
            walk(p)
            txt = "".join(parts).strip()
        else:
            txt = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
        if txt:
            paras.append(txt)
    return paras


def read_text_paragraphs(path: Path):
    ext = path.suffix.lower()
    if ext == ".docx":
        return read_docx_paragraphs(path, accept_tracked=False)
    raw = path.read_text(encoding="utf-8", errors="ignore")
    # Remove markdown fenced code blocks and tables
    raw = re.sub(r"```.*?```", "", raw, flags=re.S)
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    out = []
    for b in blocks:
        if b.startswith("|") and b.endswith("|"):
            continue
        b = re.sub(r"\s+", " ", b)
        out.append(b)
    return out


def classify_sections(paras):
    """Group paragraphs into IMRaD buckets."""
    buckets = {
        "front": [],
        "abstract": [],
        "keywords": [],
        "intro": [],
        "methods": [],
        "results": [],
        "discussion": [],
        "conclusion": [],
        "keypoints": [],
        "backmatter": [],
        "references": [],
    }
    cur = "front"
    for p in paras:
        if re.match(r"^(?:#+\s*)?keywords?\s*:", p, re.I):
            buckets["keywords"].append(p)
            continue
        # Heading heuristic: short line matching a known top-level section
        if len(p.split()) <= 6:
            matched = None
            for name, pat in SECTION_PATTERNS:
                if name != "keywords" and pat.match(p):
                    matched = name
                    break
            if matched:
                cur = matched
                continue
        # Strip standalone N/A table cells ("—")
        if p == "—":
            continue
        buckets[cur].append(p)
    return buckets


def split_sentences(text):
    # Protect common abbreviations before splitting
    safe = re.sub(r"\b(et al|Fig|Figs|Eq|Eqs|Dr|Prof|No|nos|vs|e\.g|i\.e|v\d)\.", r"\1<DOT>", text)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\(])", safe)
    return [s.replace("<DOT>", ".").strip() for s in raw if len(s.split()) >= 4]


def extract_numbers(text):
    # Remove citation brackets and 4-digit publication years
    s = re.sub(r"\[[\d,\s–\-]+\]", "", text)
    s = re.sub(r"\([^)]*(?:19|20)\d\d[a-z]?[^)]*\)", "", s)
    s = re.sub(r"\b(?:19|20)\d\d[a-z]?\b", "", s)
    return set(re.findall(r"\b\d+(?:,\d+)*(?:\.\d+)?%?\b", s))


def audit_docx_track_changes(clean_path: Path, tracked_path: Path):
    issues = []
    def inspect(p: Path):
        with zipfile.ZipFile(p) as z:
            doc = ET.fromstring(z.read("word/document.xml"))
            settings = ET.fromstring(z.read("word/settings.xml"))
            has_tr = settings.find(f"{W}trackRevisions") is not None
            n_ins = len(list(doc.iter(f"{W}ins")))
            n_del = len(list(doc.iter(f"{W}del")))
            n_cmt = 0
            if "word/comments.xml" in z.namelist():
                croot = ET.fromstring(z.read("word/comments.xml"))
                n_cmt = len(list(croot.iter(f"{W}comment")))
        return has_tr, n_ins, n_del, n_cmt

    c_tr, c_ins, c_del, c_cmt = inspect(clean_path)
    t_tr, t_ins, t_del, t_cmt = inspect(tracked_path)
    print("\n=== DOCX TRACK CHANGES & ACCEPT-ALL CHECK ===")
    print(f"  Clean  : trackRev={c_tr} | ins={c_ins} | del={c_del} | comments={c_cmt}")
    print(f"  Tracked: trackRev={t_tr} | ins={t_ins} | del={t_del} | comments={t_cmt}")
    if c_tr or c_ins or c_del or c_cmt:
        issues.append(f"Clean DOCX must have trackRev=False, ins=0, del=0, comments=0 (got {c_tr},{c_ins},{c_del},{c_cmt})")
    if not t_tr:
        issues.append("Tracked DOCX is missing <w:trackRevisions/> in word/settings.xml")
    if t_ins == 0 and t_del == 0:
        issues.append("Tracked DOCX has 0 <w:ins> and 0 <w:del> elements")

    clean_paras = read_docx_paragraphs(clean_path, accept_tracked=False)
    accepted_paras = read_docx_paragraphs(tracked_path, accept_tracked=True)
    if clean_paras == accepted_paras:
        print("  [EXACT MATCH] clean == accept_all(tracked)")
    else:
        issues.append(f"Accept-All mismatch: clean has {len(clean_paras)} paras vs accepted {len(accepted_paras)}")
        for i, (a, b) in enumerate(zip(clean_paras, accepted_paras)):
            if a != b:
                issues.append(f"  First diff at para #{i}:\n    CLEAN   : {a[:120]}\n    ACCEPTED: {b[:120]}")
                break
    return issues


def main():
    ap = argparse.ArgumentParser(description="Audit manuscript against empirical top-journal reference style.")
    ap.add_argument("target", type=Path, help="Revised manuscript or cover letter (.docx, .md, or .txt)")
    ap.add_argument("--orig", type=Path, default=None, help="Original manuscript for global number-preservation check")
    ap.add_argument("--extra", type=Path, nargs="*", default=[], help="Additional split files (tables/supp) to include in number-preservation check")
    ap.add_argument("--tracked", type=Path, default=None, help="Tracked DOCX paired with clean DOCX target")
    ap.add_argument("--cover-letter", action="store_true", help="Apply 1-page prose Cover Letter checks")
    ap.add_argument("--max-sent", type=int, default=45, help="Flag sentences exceeding this word count (default: 45)")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 if any hard-gate error is found")
    args = ap.parse_args()

    paras = read_text_paragraphs(args.target)
    hard_errors = []
    warnings = []

    print(f"=== STYLE AUDIT: {args.target.name} ===")

    if args.cover_letter:
        full = "\n".join(paras)
        wc = len(full.split())
        em = full.count("—")
        bullets = [p for p in paras if re.match(r"^(?:\d+\.|[-•*])\s+", p)]
        print(f"  Total words: {wc} (target 1-page body + header/sig: ~380–480w) | Em-dashes: {em} | Numbered/bullet lines: {len(bullets)}")
        if em > 0:
            hard_errors.append(f"Cover letter contains {em} em-dash(es)")
        if bullets:
            hard_errors.append(f"Cover letter contains {len(bullets)} numbered/bulleted items (use pure prose paragraphs)")
        if wc > 520:
            warnings.append(f"Cover letter has {wc} words; verify via PDF rendering that it fits cleanly on 1 page")
        prose_blocks = {"cover_letter": paras}
    else:
        buckets = classify_sections(paras)
        print("\n=== PER-SECTION STYLOMETRICS ===")
        print(f"  {'Section':14s} | {'Paras':>5s} | {'Words':>5s} | {'Mean':>5s} | {'Med':>5s} | {'Max':>4s} | {'Em':>3s} | {'Semi':>4s} | {'We%':>5s} | {'(Fig):Subj':>10s}")
        print("  " + "-" * 86)
        prose_keys = ["abstract", "intro", "methods", "results", "discussion", "conclusion", "keypoints"]
        # Fallback if unstructured document (no standard IMRaD headings)
        if sum(len(buckets[k]) for k in prose_keys) == 0:
            prose_blocks = {"body": paras}
            prose_keys = ["body"]
        else:
            prose_blocks = {k: buckets[k] for k in prose_keys if buckets[k]}

        for k in prose_keys:
            plist = prose_blocks.get(k, [])
            if not plist:
                continue
            txt = " ".join(plist)
            sents = split_sentences(txt)
            slens = [len(s.split()) for s in sents] or [0]
            em = txt.count("—")
            semi = txt.count(";")
            we_pct = 100.0 * sum(1 for s in sents if re.search(r"\b(?:we|our)\b", s, re.I)) / max(1, len(sents))
            fig_par = len(re.findall(r"\((?:Fig|Figure|Table|Supplementary)[^)]*\)", txt, re.I))
            fig_subj = len(re.findall(r"(?:^|\.\s+)(?:Fig\.|Figure|Table)\s+\d+[A-Za-z]?\s+(?:shows|illustrates|presents|summarizes)", txt))
            print(
                f"  {k:14s} | {len(plist):5d} | {len(txt.split()):5d} | {statistics.mean(slens):5.1f} | "
                f"{statistics.median(slens):5.1f} | {max(slens):4d} | {em:3d} | {semi:4d} | {we_pct:4.1f}% | {fig_par:4d}:{fig_subj:<5d}"
            )
            if em > 0:
                hard_errors.append(f"Section '{k}' contains {em} em-dash(es)")
            if k == "methods" and we_pct > 10.0:
                warnings.append(f"Methods uses first-person we/our in {we_pct:.1f}% of sentences (corpus benchmark: <2%)")
            if k == "intro":
                # Check for >1 "Here, we" / "In this study" closing paragraph or result-leak patterns
                pivot_paras = [
                    i + 1
                    for i, p in enumerate(plist)
                    if re.match(r"^(?:Here,\s+we|In\s+this\s+study,\s+we|In\s+this\s+work,\s+we|Overall,)", p)
                ]
                if len(pivot_paras) > 1:
                    warnings.append(f"Introduction has {len(pivot_paras)} study-pivot/summary paragraphs (paras {pivot_paras}); keep ONLY the final paragraph")
                elif pivot_paras and pivot_paras[0] != len(plist):
                    warnings.append(f"Introduction study-pivot appears at para {pivot_paras[0]} of {len(plist)} (should be the final paragraph only)")
                # Check for numeric result leaks in Intro
                for i, p in enumerate(plist, 1):
                    if re.search(r"\b(?:achieved|reached|outperformed|reduced\s+\w+\s+to|R²\s*=|AUC\s*=|p\s*[<≤=])\b", p):
                        warnings.append(f"Possible result leak in Intro P{i}: {p[:110]}...")

    # Scan all prose blocks for AI diction, clause-splicing colons, and >max-sent sentences
    print("\n=== DICTION, PUNCTUATION & LONG-SENTENCE DIAGNOSTICS ===")
    diction_hits = 0
    long_sents = []
    colon_splices = []
    for sec, plist in prose_blocks.items():
        for pi, p in enumerate(plist, 1):
            for name, pat, advice in AI_REPLACEMENTS:
                for m in re.finditer(pat, p):
                    ctx = p[max(0, m.start() - 25) : min(len(p), m.end() + 25)]
                    if name == "versus_prose" and "observed versus predicted" in ctx.lower():
                        continue
                    diction_hits += 1
                    msg = f"[{sec} P{pi}] {name}: '...{ctx}...' -> {advice}"
                    print("  [FLAG]", msg)
                    if name in ("em_dash", "micro_U00B5"):
                        hard_errors.append(msg)
                    else:
                        warnings.append(msg)
            # Explanatory independent-clause colons (heuristic: ': because/this/each/these/it/the/they')
            for m in re.finditer(r":\s+(?:because|this|these|those|each|it|they|however|whereas)\b", p):
                ctx = p[max(0, m.start() - 25) : min(len(p), m.end() + 30)]
                colon_splices.append(f"[{sec} P{pi}] Explanatory colon: '...{ctx}...'")
            # Long sentences
            for s in split_sentences(p):
                sw = len(s.split())
                if sw > args.max_sent:
                    long_sents.append((sec, pi, sw, s[:110]))

    if diction_hits == 0:
        print("  [OK] 0 em-dashes and 0 disallowed AI-diction hits!")
    if colon_splices:
        print(f"  [WARN] {len(colon_splices)} possible independent-clause explanatory colon(s):")
        for c in colon_splices[:10]:
            print("    ", c)
            warnings.append(c)
    if long_sents:
        print(f"  [INFO] {len(long_sents)} sentence(s) exceeding {args.max_sent} words:")
        for sec, pi, sw, snip in long_sents[:12]:
            print(f"    [{sec} P{pi}] ({sw}w) {snip}...")

    # Global number preservation check against original manuscript
    if args.orig:
        orig_paras = read_text_paragraphs(args.orig)
        orig_buckets = classify_sections(orig_paras)
        orig_body = " ".join(
            p for k in ("abstract", "intro", "methods", "results", "discussion", "conclusion") for p in orig_buckets[k]
        )
        if not orig_body.strip():
            orig_body = " ".join(orig_paras)
        rev_parts = [p for plist in prose_blocks.values() for p in plist]
        for ex in args.extra:
            rev_parts.extend(read_text_paragraphs(ex))
        rev_body = " ".join(rev_parts)
        lost = sorted(extract_numbers(orig_body) - extract_numbers(rev_body))
        print("\n=== GLOBAL NUMBER PRESERVATION CHECK ===")
        if not lost:
            print("  [OK] 0 numbers lost from original manuscript body!")
        else:
            print(f"  [WARN] Numbers in original not found verbatim in revised prose ({len(lost)}): {lost[:25]}")
            warnings.append(f"{len(lost)} original numbers not found verbatim (verify intentional deletion or unit conversion)")

    # DOCX Track Changes & Accept-All check
    if args.tracked:
        if args.target.suffix.lower() != ".docx" or args.tracked.suffix.lower() != ".docx":
            hard_errors.append("--tracked requires both target and --tracked to be .docx files")
        else:
            hard_errors.extend(audit_docx_track_changes(args.target, args.tracked))

    print("\n=== AUDIT SUMMARY ===")
    print(f"  Hard errors: {len(hard_errors)} | Warnings: {len(warnings)}")
    for e in hard_errors:
        print("  [ERROR]", e)
    for w in warnings:
        print("  [WARN] ", w)
    if args.strict and hard_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
