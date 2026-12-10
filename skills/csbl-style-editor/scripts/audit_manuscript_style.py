#!/usr/bin/env python3
"""
Automated stylometric, IMRaD-gate, number-preservation, converged-workflow lock,
and DOCX Track Changes auditor for the csbl-style-editor (CSBL style 교정) skill.

Usage:
  python3 audit_manuscript_style.py <manuscript.docx|md|txt>
      [--orig <original.docx|md|txt>]
      [--extra <table_or_supp.docx> ...]
      [--tracked <tracked.docx>]
      [--require-converged <adversarial_95_output.json>]
      [--cover-letter]
      [--max-sent 45]
      [--strict]
"""

import argparse
import json
import re
import statistics
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style_rules  # noqa: E402

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

SECTION_PATTERNS = [
    ("abstract", re.compile(r"^(?:#+\s*)?abstract\b", re.I)),
    ("keywords", re.compile(r"^(?:#+\s*)?keywords?\s*:", re.I)),
    ("intro", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?introduction\b", re.I)),
    ("methods", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?(?:materials?\s+and\s+methods?|methods?|experimental\s+section)\b", re.I)),
    ("results", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?results?(?:\s+and\s+discussion)?\b", re.I)),
    ("discussion", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?discussion\b", re.I)),
    ("conclusion", re.compile(r"^(?:#+\s*)?(?:\d+\.?\s*)?conclusions?\b", re.I)),
    ("keypoints", re.compile(r"^(?:#+\s*)?key\s+points?\b", re.I)),
    ("figure_legends", re.compile(r"^(?:#+\s*)?(?:supplementary\s+)?figure\s+legends?\b", re.I)),
    ("table_captions", re.compile(r"^(?:#+\s*)?(?:supplementary\s+)?table\s+(?:captions?|legends?)\b", re.I)),
    ("backmatter", re.compile(r"^(?:#+\s*)?(?:author\s+contributions?|funding|conflict\s+of\s+interest|ethics\s+approval|data\s+and\s+code\s+availability|acknowledg?ments?|author\s+biographies?)\b", re.I)),
    ("references", re.compile(r"^(?:#+\s*)?(?:supplementary\s+)?references?\b", re.I)),
]


def strip_markup(text: str) -> str:
    t = re.sub(r"\*\*\*([^*]+)\*\*\*", r"\1", text)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"\*([^*]+)\*", r"\1", t)
    t = re.sub(r"\^\{([^}]+)\}", r"\1", t)
    t = re.sub(r"_\{([^}]+)\}", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def read_docx_paragraphs(path: Path, accept_tracked: bool = False):
    """Extract paragraph strings from DOCX; optionally simulate Word Accept-All."""
    with zipfile.ZipFile(path, "r") as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras = []
    for p in root.iter(f"{W}p"):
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
        "figure_legends": [],
        "table_captions": [],
        "backmatter": [],
        "references": [],
    }
    cur = "front"
    for p in paras:
        if re.match(r"^(?:#+\s*)?keywords?\s*:", p, re.I):
            buckets["keywords"].append(p)
            continue
        if len(p.split()) <= 6:
            matched = None
            for name, pat in SECTION_PATTERNS:
                if name != "keywords" and pat.match(p):
                    matched = name
                    break
            if matched:
                cur = matched
                continue
        if p == "—":
            continue
        buckets[cur].append(p)
    return buckets


def split_sentences(text):
    safe = re.sub(r"\b(et al|Fig|Figs|Eq|Eqs|Dr|Prof|No|nos|vs|e\.g|i\.e|v\d)\.", r"\1<DOT>", text)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\(])", safe)
    return [s.replace("<DOT>", ".").strip() for s in raw if len(s.split()) >= 4]


def extract_numbers(text):
    return style_rules.extract_data_numbers(text)


def audit_docx_track_changes(clean_path: Path, tracked_path: Path):
    issues = []

    def inspect(p: Path):
        with zipfile.ZipFile(p) as z:
            doc = ET.fromstring(z.read("word/document.xml"))
            settings = ET.fromstring(z.read("word/settings.xml"))
            has_tr = settings.find(f"{W}trackRevisions") is not None
            ins_els = list(doc.iter(f"{W}ins"))
            del_els = list(doc.iter(f"{W}del"))
            n_ins = len(ins_els)
            n_del = len(del_els)
            authors = sorted({
                el.attrib.get(f"{W}author", "").strip()
                for el in ins_els + del_els
                if el.attrib.get(f"{W}author", "").strip()
            })
            n_cmt = 0
            if "word/comments.xml" in z.namelist():
                croot = ET.fromstring(z.read("word/comments.xml"))
                n_cmt = len(list(croot.iter(f"{W}comment")))
        return has_tr, n_ins, n_del, n_cmt, authors

    c_tr, c_ins, c_del, c_cmt, _ = inspect(clean_path)
    t_tr, t_ins, t_del, t_cmt, t_authors = inspect(tracked_path)
    print("\n=== DOCX TRACK CHANGES & ACCEPT-ALL CHECK ===")
    print(f"  Clean  : trackRev={c_tr} | ins={c_ins} | del={c_del} | comments={c_cmt}")
    print(f"  Tracked: trackRev={t_tr} | ins={t_ins} | del={t_del} | comments={t_cmt} | authors={t_authors}")
    if c_tr or c_ins or c_del or c_cmt:
        issues.append(f"Clean DOCX must have trackRev=False, ins=0, del=0, comments=0 (got {c_tr},{c_ins},{c_del},{c_cmt})")
    if not t_tr:
        issues.append("Tracked DOCX is missing <w:trackRevisions/> in word/settings.xml")
    if t_ins == 0 and t_del == 0:
        issues.append("Tracked DOCX has 0 <w:ins> and 0 <w:del> elements")
    else:
        issues.extend(style_rules.validate_tracked_authors(t_authors))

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


def audit_converged_lock(target_paras: list[str], extra_paths: list[Path], converged_json: Path) -> list[str]:
    """Verify ZERO post-loop manual edits: every converged workflow paragraph matches the emitted output."""
    issues = []
    data = json.loads(converged_json.read_text(encoding="utf-8"))
    units = data.get("units", [])
    if not units:
        return [f"--require-converged: no units found in {converged_json}"]

    all_doc_paras = {re.sub(r"\s+", " ", p).strip() for p in target_paras}
    for ex in extra_paths:
        for p in read_text_paragraphs(ex):
            all_doc_paras.add(re.sub(r"\s+", " ", p).strip())

    print("\n=== CONVERGED WORKFLOW LOCK (ZERO POST-LOOP MANUAL EDITS) ===")
    mismatches = 0
    unpassed = 0
    for u in units:
        uid = u.get("id", "unknown")
        if not u.get("passed", False):
            unpassed += 1
            issues.append(
                f"Converged lock failed: unit '{uid}' did NOT pass >=target gate "
                f"(scores={u.get('best_scores')}, issues={u.get('best_total_issues')}). Re-run adversarial_95_workflow.py."
            )
        for pi, fp in enumerate(u.get("final_paragraphs", []), 1):
            norm = strip_markup(fp)
            if norm not in all_doc_paras:
                mismatches += 1
                issues.append(
                    f"Post-loop manual edit detected: {uid} P{pi} does not match emitted output verbatim: '{norm[:90]}...'. "
                    "Re-run adversarial_95_workflow.py instead of editing prose after convergence."
                )
    if unpassed == 0 and mismatches == 0:
        print(f"  [LOCK VERIFIED] All {len(units)} converged units passed >=target and match emitted output verbatim!")
    return issues


def main():
    ap = argparse.ArgumentParser(description="Audit manuscript against empirical top-journal reference style.")
    ap.add_argument("target", type=Path, help="Revised manuscript or cover letter (.docx, .md, or .txt)")
    ap.add_argument("--orig", type=Path, default=None, help="Original manuscript for global number-preservation check")
    ap.add_argument("--extra", type=Path, nargs="*", default=[], help="Additional split files (tables/supp) to include in number-preservation and converged-lock checks")
    ap.add_argument("--tracked", type=Path, default=None, help="Tracked DOCX paired with clean DOCX target")
    ap.add_argument("--require-converged", type=Path, default=None, help="JSON output from adversarial_95_workflow.py to prove zero post-loop manual edits")
    ap.add_argument("--cover-letter", action="store_true", help="Apply 1-page prose Cover Letter checks")
    ap.add_argument("--max-sent", type=int, default=45, help="Flag sentences exceeding this word count (default: 45)")
    ap.add_argument("--min-retention", type=float, default=None, help="Hard floor on word-level retention vs --orig (e.g., 0.85 for light-touch copyedits, R17)")
    ap.add_argument("--title", default="", help="Optional manuscript title to audit against CSBL + international/Korean title rules")
    ap.add_argument("--journal", default="", help="Optional target journal name for title/abstract limits (e.g. 'Nature', 'Briefings in Bioinformatics')")
    ap.add_argument("--triage", action="store_true", help="Print baseline LIGHT_TOUCH vs FULL_ALIGN edit-mode recommendation (R17)")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 if any hard-gate error is found")
    args = ap.parse_args()

    is_docx = args.target.suffix.lower() == ".docx"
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
        prose_keys = ["abstract", "intro", "methods", "results", "discussion", "conclusion", "figure_legends", "table_captions", "keypoints"]
        if sum(len(buckets[k]) for k in prose_keys) == 0:
            prose_blocks = {"body": [p for p in paras if p.strip() != "—"]}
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

        # Cross-Section Anti-Copy-Paste & IMRaD Section-Role Boundary Audit (R19)
        overlaps = style_rules.find_cross_section_verbatim_overlap(prose_blocks)
        role_issues = style_rules.audit_section_roles(prose_blocks)
        if overlaps or role_issues:
            print("\n=== CROSS-SECTION ANTI-COPY-PASTE & SECTION-ROLE AUDIT (R19) ===")
            for h in overlaps:
                msg = (
                    f"[R19:{h['rule']}] {h['source_section']} P{h['source_para']} <-> "
                    f"{h['target_section']} P{h['target_para']} (sim={h['similarity']:.2f}, contig={h['contiguous_words']}w): "
                    f"{h['advice']} | {h['source_section']}: '{h['source_excerpt'][:85]}...'"
                )
                if h["severity"] == "HIGH":
                    print("  [FLAG]", msg)
                    hard_errors.append(msg)
                else:
                    print("  [WARN]", msg)
                    warnings.append(msg)
            for ri in role_issues:
                msg = f"[R19:{ri['rule']}] ({ri['section']}) {ri['advice']}"
                if ri["severity"] == "HIGH":
                    print("  [FLAG]", msg)
                    hard_errors.append(msg)
                else:
                    print("  [WARN]", msg)
                    warnings.append(msg)
        else:
            print("\n=== CROSS-SECTION ANTI-COPY-PASTE & SECTION-ROLE AUDIT (R19) ===")
            print("  [OK] 0 verbatim Abstract<->Body overlaps and 0 IMRaD section-role boundary violations!")

    # Scan all prose blocks using Single Source of Truth (style_rules.py)
    print("\n=== DICTION, POSSESSIVE, TELEGRAPHIC, MARKUP & PUNCTUATION DIAGNOSTICS ===")
    diction_hits = 0
    long_sents = []
    colon_splices = []
    for sec, plist in prose_blocks.items():
        for pi, p in enumerate(plist, 1):
            # 1. Anti-AI / informal diction & em-dash / micro-sign
            for name, pat, advice, is_hard in style_rules.AI_WORD_REPLACEMENTS:
                for m in re.finditer(pat, p):
                    ctx = p[max(0, m.start() - 25) : min(len(p), m.end() + 25)]
                    if name == "versus_prose" and "observed versus predicted" in ctx.lower():
                        continue
                    diction_hits += 1
                    msg = f"[{sec} P{pi}] {name}: '...{ctx}...' -> {advice}"
                    print("  [FLAG]", msg)
                    if is_hard:
                        hard_errors.append(msg)
                    else:
                        warnings.append(msg)

            # 2. Inanimate possessives ('s / ’s) — HARD ERROR
            for hit in style_rules.find_inanimate_possessives(p):
                diction_hits += 1
                msg = f"[{sec} P{pi}] inanimate_possessive ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                print("  [FLAG]", msg)
                hard_errors.append(msg)

            # 3. Telegraphic / clipped compression slips
            for hit in style_rules.find_telegraphic_slips(p):
                diction_hits += 1
                msg = f"[{sec} P{pi}] {hit['rule']} ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                print("  [FLAG]", msg)
                if hit["hard"]:
                    hard_errors.append(msg)
                else:
                    warnings.append(msg)

            # 4. Clause-splicing semicolons ('; however,' etc.) — HARD ERROR
            for m in style_rules.SEMICOLON_CLAUSE_RE.finditer(p):
                diction_hits += 1
                ctx = p[max(0, m.start() - 20) : min(len(p), m.end() + 25)]
                msg = f"[{sec} P{pi}] semicolon_clause: '...{ctx}...' -> Split into two sentences instead of splicing with semicolon."
                print("  [FLAG]", msg)
                hard_errors.append(msg)

            # 5. Leaked inline markdown markup in rendered DOCX — HARD ERROR
            if is_docx:
                for hit in style_rules.find_docx_stray_markup(p):
                    diction_hits += 1
                    msg = f"[{sec} P{pi}] docx_stray_markup ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                    print("  [FLAG]", msg)
                    hard_errors.append(msg)

            # 5b. Non-corpus journalistic / essayistic clichés (R16) — HARD ERROR
            for hit in style_rules.find_essayistic_cliches(p):
                diction_hits += 1
                msg = f"[{sec} P{pi}] {hit['rule']} ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                print("  [FLAG]", msg)
                hard_errors.append(msg)

            # 5c. Domain-alien NLP jargon ('auxiliary corpora') & pedantic Intro meta-definitions (R18) — HARD ERROR
            for hit in style_rules.find_domain_alien_corpora(p):
                diction_hits += 1
                msg = f"[{sec} P{pi}] {hit['rule']} ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                print("  [FLAG]", msg)
                hard_errors.append(msg)
            if sec in ("intro", "introduction"):
                for hit in style_rules.find_intro_meta_definitions(p):
                    diction_hits += 1
                    msg = f"[{sec} P{pi}] {hit['rule']} ({hit['token']}): '...{hit['context']}...' -> {hit['advice']}"
                    print("  [FLAG]", msg)
                    hard_errors.append(msg)

            # 6. Explanatory independent-clause colons
            for m in re.finditer(r":\s+(?:because|this|these|those|each|it|they|however|whereas)\b", p):
                ctx = p[max(0, m.start() - 25) : min(len(p), m.end() + 30)]
                colon_splices.append(f"[{sec} P{pi}] Explanatory colon: '...{ctx}...'")

            # 7. Long sentences
            for s in split_sentences(p):
                sw = len(s.split())
                if sw > args.max_sent:
                    long_sents.append((sec, pi, sw, s[:110]))

    if diction_hits == 0:
        print("  [OK] 0 em-dashes, 0 inanimate possessives, 0 telegraphic slips, 0 stray DOCX markup, and 0 disallowed AI/informal hits!")
    if colon_splices:
        print(f"  [WARN] {len(colon_splices)} possible independent-clause explanatory colon(s):")
        for c in colon_splices[:10]:
            print("    ", c)
            warnings.append(c)
    if long_sents:
        print(f"  [INFO] {len(long_sents)} sentence(s) exceeding {args.max_sent} words:")
        for sec, pi, sw, snip in long_sents[:12]:
            print(f"    [{sec} P{pi}] ({sw}w) {snip}...")

    # Baseline Edit-Mode Triage (R17: recommend light_touch vs full_align before editing)
    if args.triage:
        all_prose_txt = " ".join(p for plist in prose_blocks.values() for p in plist)
        intro_txt = " ".join(prose_blocks.get("intro", []))
        tri = style_rules.triage_edit_mode(all_prose_txt, intro_text=intro_txt)
        print("\n=== BASELINE EDIT-MODE TRIAGE (R17) ===")
        print(
            f"  Recommended mode: {tri['recommended_mode'].upper()} "
            f"(words={tri['words']}, defects={tri['defect_count']}, rate={tri['defects_per_1k']}/1k, "
            f"suggested --min-retention={tri['suggested_min_retention']})"
        )

    # Global number preservation & author-voice word retention check against original manuscript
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

        # Author-Voice Word Retention Audit (R17)
        rev_body_only = " ".join(
            p for k in ("abstract", "intro", "methods", "results", "discussion", "conclusion") for p in prose_blocks.get(k, [])
        )
        if not rev_body_only.strip():
            rev_body_only = " ".join(p for plist in prose_blocks.values() for p in plist)
        overall_ret = style_rules.compute_word_retention(orig_body, rev_body_only)
        print("\n=== AUTHOR-VOICE WORD RETENTION (vs ORIGINAL, R17) ===")
        sec_rets = {}
        for k in ("abstract", "intro", "methods", "results", "discussion", "conclusion"):
            if orig_buckets.get(k) and prose_blocks.get(k):
                sr = style_rules.compute_word_retention(" ".join(orig_buckets[k]), " ".join(prose_blocks[k]))
                sec_rets[k] = sr
                print(f"  {k:14s}: {sr * 100:5.1f}%")
        print(f"  {'OVERALL':14s}: {overall_ret * 100:5.1f}%")
        if args.min_retention is not None:
            if overall_ret < args.min_retention:
                hard_errors.append(
                    f"Over-editing detected (R17): overall word retention {overall_ret * 100:.1f}% is below "
                    f"--min-retention {args.min_retention * 100:.1f}%. Preserve clean author sentences and apply surgical edits only."
                )
            for k, sr in sec_rets.items():
                # Allow slightly lower retention on Abstract when trimming to hard journal word limits
                sec_floor = max(0.0, args.min_retention - (0.05 if k == "abstract" else 0.03))
                if sr < sec_floor:
                    hard_errors.append(
                        f"Section over-editing detected (R17): '{k}' word retention {sr * 100:.1f}% is below "
                        f"section floor {sec_floor * 100:.1f}%. Revert unnecessary paraphrases in '{k}'."
                    )
        else:
            orig_tri = style_rules.triage_edit_mode(orig_body, intro_text=" ".join(orig_buckets.get("intro", [])))
            if orig_tri["recommended_mode"] == "light_touch" and overall_ret < 0.78:
                warnings.append(
                    f"Potential over-editing (R17): clean original manuscript ({orig_tri['defects_per_1k']} defects/1k) "
                    f"dropped to {overall_ret * 100:.1f}% word retention. Consider LIGHT_TOUCH surgical copyediting (--min-retention 0.85)."
                )

    # DOCX Track Changes & Accept-All check
    if args.tracked:
        if args.target.suffix.lower() != ".docx" or args.tracked.suffix.lower() != ".docx":
            hard_errors.append("--tracked requires both target and --tracked to be .docx files")
        else:
            hard_errors.extend(audit_docx_track_changes(args.target, args.tracked))

    # Optional Title & Title-Abstract Alignment check
    if args.title:
        ta = style_rules.audit_title(args.title, journal=args.journal)
        print("\n=== TITLE & TITLE-ABSTRACT ALIGNMENT AUDIT ===")
        print(
            f"  Title: '{ta['title']}' ({ta['words']}w, {ta['chars']}c, structure={ta['structure']}, "
            f"status={'PASS' if ta['passed'] else 'FAIL'})"
        )
        for e in ta["hard_errors"]:
            msg = f"[title:{e['rule']}] {e['advice']}"
            print("  [FLAG]", msg)
            hard_errors.append(msg)
        for w in ta["warnings"]:
            msg = f"[title:{w['rule']}] {w['advice']}"
            print("  [WARN]", msg)
            warnings.append(msg)
        abs_text = " ".join(prose_blocks.get("abstract", []))
        if abs_text:
            al = style_rules.check_title_abstract_alignment(args.title, abs_text, journal=args.journal)
            print(
                f"  Title-Abstract coverage: {int(al['coverage_ratio'] * 100)}% "
                f"({len(al['covered_in_abstract'])}/{len(al['title_key_terms'])}) | "
                f"First-100w frontload: {int(al['frontloaded_in_first_100w_ratio'] * 100)}%"
            )
            for iss in al["issues"]:
                msg = f"[title_abstract:{iss['rule']}] {iss['detail']}"
                if iss["severity"] == "HIGH":
                    print("  [FLAG]", msg)
                    hard_errors.append(msg)
                else:
                    print("  [WARN]", msg)
                    warnings.append(msg)

    # Converged workflow lock check (prevents post-loop manual edits)
    if args.require_converged:
        hard_errors.extend(audit_converged_lock(paras, args.extra, args.require_converged))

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
