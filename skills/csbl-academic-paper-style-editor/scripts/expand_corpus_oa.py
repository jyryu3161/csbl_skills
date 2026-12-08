#!/usr/bin/env python3
"""expand_corpus_oa — Balanced Open-Access Europe PMC JATS XML Corpus Expander & Rebuilder.

Expands and rebalances a local `CSBL_PAPER_CORPUS_DIR` across:
  - 4 balanced genre tracks: `ML_AI`, `Metabolic_Modeling`, `Metabolic_Engineering`, `Review`
  - All 8 granular manuscript sections: `abstract`, `introduction`, `results`, `discussion`,
    `conclusion`, `methods`, `figure_legends`, `table_captions`

Priority hierarchy:
  1. Core 5-Professor Lineage (`core_5prof`): Sang Yup Lee (KAIST), Hyun Uk Kim (KAIST),
     Jae Yong Ryu (Soongsil/KAIST), Dongsoo Yang (Korea Univ/KAIST), Kyeong Rok Choi (KAIST)
     verified by author + institutional affiliation inside lossless JATS XML.
  2. Aligned Tier-1/2 Systems Biology, GEM & AI-Drug OA JATS XML (`aligned_tier1`):
     Bernhard Palsson (UCSD/DTU), Jens Nielsen (Chalmers/DTU), and Tier-1 Nature/PNAS/BiB/
     Genome Biology/NAR/MSB papers to eliminate track and section imbalance (`ML_AI`,
     `Metabolic_Modeling`, `Review`, `table_captions`, `conclusion`, `abstract`, `figure_legends`).

Usage:
  python3 skills/csbl-academic-paper-style-editor/scripts/expand_corpus_oa.py \
      --corpus-dir /path/to/local_corpus [--target-per-track 80] [--max-exemplars 80] [--rebuild-only]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import hashlib
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

USER_AGENT = "csbl-corpus-expander/2.0 (https://github.com/jyryu3161/csbl_skills; mailto:csbl@ssu.ac.kr)"
EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"

SECTIONS_8 = [
    "abstract", "introduction", "results", "discussion",
    "conclusion", "methods", "figure_legends", "table_captions",
]
TRACKS_4 = ["ML_AI", "Metabolic_Modeling", "Metabolic_Engineering", "Review"]

TIER1_JOURNALS = {
    "nature", "science", "cell", "nature biotechnology", "nature chemical biology",
    "nature microbiology", "nature catalysis", "nature synthesis", "nature machine intelligence",
    "nature methods", "nature communications", "nature chemical engineering",
    "nature reviews drug discovery", "nature reviews microbiology", "nature reviews bioengineering",
    "nature reviews genetics", "nature reviews molecular cell biology",
    "proceedings of the national academy of sciences",
    "proceedings of the national academy of sciences of the united states of america",
    "proc natl acad sci u s a", "pnas", "cell systems", "cell metabolism", "molecular cell",
    "molecular systems biology", "genome biology", "nucleic acids research",
    "journal of the american chemical society", "angewandte chemie international edition",
    "science advances", "advanced science", "chem", "trends in biotechnology",
}
TIER2_JOURNALS = {
    "metabolic engineering", "briefings in bioinformatics", "bioinformatics",
    "plos computational biology", "acs synthetic biology", "biotechnology and bioengineering",
    "mbio", "npj systems biology and applications", "communications biology",
    "journal of cheminformatics", "chemical science", "computational and structural biotechnology journal",
    "microbial cell factories", "current opinion in biotechnology", "natural product reports",
    "scientific reports", "bmc bioinformatics", "bmc systems biology", "elife",
    "journal of chemical information and modeling", "biotechnology advances",
    "synthetic and systems biotechnology", "biotechnology journal", "microbial biotechnology",
    "applied and environmental microbiology", "frontiers in bioengineering and biotechnology",
    "plos biology", "gigascience", "database", "ismb", "bmc genomics",
    "nar genomics and bioinformatics", "patterns", "iscience",
}

SKIP_TITLE_RE = re.compile(
    r"^(?:author\s+correction|publisher\s+correction|erratum|corrigendum|retraction|editorial|"
    r"response\s+to|reply\s+to|comment\s+on|letter\s+to|book\s+review|in\s+memoriam|news|spotlight)\b",
    re.I,
)

OCR_GLITCH_RE = re.compile(
    r"(¢|\uFFFD|\ba en on\b|\be ect|\bdi erent|\bspeci c|\bpro le|\buorescence|\bgure\s+\d|\b[a-z]+tion\s+[a-z]\b)",
    re.I,
)

HEADING_MAP_RE = [
    ("abstract",     re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:abstract|summary)\b", re.I)),
    ("introduction", re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:introduction|background)\b", re.I)),
    ("results_disc", re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?results?\s*(?:and|&)\s*discussion\b", re.I)),
    ("results",      re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:results?|findings|performance|evaluation|benchmark)\b", re.I)),
    ("discussion",   re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:discussion|limitations|perspectives?|challenges|future\s+directions?)\b", re.I)),
    ("conclusion",   re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:conclusions?|concluding\s+remarks?|outlook|conclusions?\s+and\s+(?:outlook|future|perspectives?)|summary\s+and\s+outlook)\b", re.I)),
    ("methods",      re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:materials?\s+and\s+methods?|methods?|online\s+methods?|star\s+methods?|experimental(?:\s+section|\s+procedures?)?|computational\s+methods?|datasets?\s+and\s+methods?|implementation)\b", re.I)),
    ("stop",         re.compile(r"^(?:#+\s*)?(?:\d+(?:\.\d+)?\.?\s*)?(?:references|acknowledg|author\s+contributions?|competing\s+interests?|conflict\s+of\s+interest|data\s+availability|code\s+availability|funding|supplementary\s+information|supporting\s+information|peer\s+review|reporting\s+summary|additional\s+information|abbreviations|ethics|declarations?)\b", re.I)),
]

CONCLUSION_CUE_RE = re.compile(
    r"^(?:In\s+conclusion|Taken\s+together|In\s+summary|Collectively|Altogether|Overall,\s+(?:our|this|we)|To\s+summarize|To\s+conclude)\b",
    re.I,
)
DISCUSS_CUE_RE = re.compile(
    r"\b(?:suggest(?:s|ed)?\s+that|indicat(?:es?|ed)\s+that|may\s+be\s+attributed|limitation|future\s+(?:work|studies)|in\s+contrast\s+to\s+previous|consistent\s+with\s+(?:previous|earlier)|taken\s+together|implication)\b",
    re.I,
)

PASSIVE_RE = re.compile(r"\b(?:was|were|is|are|been|be)\s+[a-z]+(?:ed|en|wn|ht|pt|lt|nt|de|ne)\b", re.I)
WE_RE = re.compile(r"\b(?:we|our|us)\b", re.I)
TO_VERB_RE = re.compile(r"^To\s+[a-z]+", re.I)
FIG_PAREN_RE = re.compile(r"\((?:[^)]*?\b(?:Figs?\.|Figures?|Tables?|Extended Data|Supplementary)\s*\d)", re.I)
FIG_SUBJ_RE = re.compile(r"^(?:Fig\.|Figure|Table)\s+\d+[a-z]?\s+(?:shows|illustrates|depicts|presents|summarizes|displays|demonstrates)", re.I)

# Core 5 Professors & affiliation verification
CORE_PROF_SPECS = [
    ("SangYupLee",    re.compile(r"\blee\b", re.I),   re.compile(r"(sang\s*yup|s\.?\s*y\.?\b)", re.I),     re.compile(r"(kaist|korea\s+advanced\s+institute|metabolic\s+and\s+biomolecular)", re.I)),
    ("HyunUkKim",     re.compile(r"\bkim\b", re.I),   re.compile(r"(hyun\s*uk|h\.?\s*u\.?\b)", re.I),      re.compile(r"(kaist|korea\s+advanced\s+institute|systems\s+biology)", re.I)),
    ("JaeYongRyu",    re.compile(r"\bryu\b", re.I),   re.compile(r"(jae\s*yong|j\.?\s*y\.?\b)", re.I),     re.compile(r"(soongsil|kaist|korea\s+advanced\s+institute|duksung)", re.I)),
    ("DongsooYang",   re.compile(r"\byang\b", re.I),  re.compile(r"(dongsoo|dong\s*soo|d\.?\s*s\.?\b)", re.I), re.compile(r"(korea\s+univ|kaist|korea\s+advanced\s+institute|synthetic\s+biotech)", re.I)),
    ("KyeongRokChoi", re.compile(r"\bchoi\b", re.I),  re.compile(r"(kyeong\s*rok|k\.?\s*r\.?\b)", re.I),  re.compile(r"(kaist|korea\s+advanced\s+institute|metabolic\s+and\s+biomolecular)", re.I)),
]


def clean_ws(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    s = re.sub(r"\s+([,.;:?!])", r"\1", s)
    return s


def has_ocr_glitch(text: str, is_lossless_xml: bool = False) -> bool:
    if not text or len(text) < 28:
        return True
    if is_lossless_xml:
        return False
    if OCR_GLITCH_RE.search(text):
        return True
    singles = re.findall(r"\b[bcefghjklmoqrsuv]\b", text)
    return len(singles) > max(4, len(text.split()) * 0.04)


def split_sentences(text: str) -> list[str]:
    t = re.sub(r"\b(Fig|Figs|Ref|Refs|et al|e\.g|i\.e|vs|Dr|Prof|No|Eq|Supplementary Fig|Supplementary Table)\.", r"\1<DOT>", text)
    t = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", t)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", t)
    return [p.replace("<DOT>", ".").replace("<DEC>", ".").strip() for p in parts if len(p.split()) >= 4]


def journal_tier(journal_name: str) -> int:
    jl = re.sub(r"[^a-z0-9\s]", " ", (journal_name or "").lower())
    jl = re.sub(r"\s+", " ", jl).strip()
    if jl in TIER1_JOURNALS:
        return 1
    if jl in TIER2_JOURNALS:
        return 2
    if jl.startswith("nature ") or jl.startswith("cell ") or jl.startswith("science "):
        return 1
    return 3


def classify_genre_track(title: str, abstract: str, article_type: str, forced_track: str = "") -> tuple[str, str]:
    blob = f"{title} {abstract}".lower()
    atype = (article_type or "").lower()
    is_review = (
        "review" in atype
        or "perspective" in atype
        or bool(re.search(r"\b(a review|mini-?review|recent advances in|status and applications|perspectives? on|advances and challenges|progress and challenges|challenges and opportunities)\b", title.lower()))
    )
    if forced_track == "Review" or is_review:
        return "Review", "Review"
    if forced_track in {"ML_AI", "Metabolic_Modeling", "Metabolic_Engineering"}:
        return forced_track, "Research"

    ml_hits = len(re.findall(
        r"\b(deep learning|machine learning|neural network|graph neural|transformer|large language model|llm|"
        r"autoencoder|convolutional|random forest|xgboost|prediction of drug|drug-drug interaction|admet|"
        r"pharmacokinetic|virtual screening|protein language model|alphafold|deepddi|deepec|deeptfactor|classifier|auroc)\b",
        blob,
    ))
    gem_hits = len(re.findall(
        r"\b(genome-scale metabolic|metabolic model|flux balance|fba\b|constraint-based|cobra\b|memote|"
        r"recon\s*\d|metabolic network|flux variability|elementary flux|stoichiometric|pan-reactome|"
        r"metabolic reconstruction|biosynthetic gene cluster|antismash|mibig|systems biology|transcriptional regulatory network)\b",
        blob,
    ))
    me_hits = len(re.findall(
        r"\b(metabolic engineering|fed-batch|fermentation|titer|g/l|g l-1|engineered strain|"
        r"escherichia coli|corynebacterium|mannheimia|bacillus subtilis|saccharomyces cerevisiae|"
        r"biosynthesis of|microbial production|overexpression|knockout strain|cell factory|biopolymer|polyhydroxyalkanoate)\b",
        blob,
    ))
    if ml_hits >= 2 and ml_hits >= gem_hits:
        return "ML_AI", "Research"
    if gem_hits >= 2 and gem_hits >= me_hits:
        return "Metabolic_Modeling", "Research"
    if ml_hits >= 1 and me_hits == 0:
        return "ML_AI", "Research"
    if gem_hits >= 1 and me_hits == 0:
        return "Metabolic_Modeling", "Research"
    return "Metabolic_Engineering", "Research"


# ---------------------------------------------------------------------------
# Lossless JATS XML Parser (All 8 Granular Sections)
# ---------------------------------------------------------------------------

def _elem_text(el: ET.Element | None) -> str:
    """Extract clean prose from a JATS XML element, stripping inline <xref> citation clutter carefully."""
    if el is None:
        return ""
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = node.tag.split("}")[-1].lower()
        if tag in {"table", "alternatives", "graphic", "inline-graphic", "object-id", "tex-math"}:
            if node.tail:
                parts.append(node.tail)
            return
        if tag == "xref" and node.get("ref-type") in {"bibr", "fn"}:
            # Drop noisy numeric citation brackets inside prose while keeping figure/table refs!
            if node.tail:
                parts.append(node.tail)
            return
        if node.text:
            parts.append(node.text)
        for ch in node:
            walk(ch)
        if node.tail:
            parts.append(node.tail)

    walk(el)
    txt = clean_ws("".join(parts))
    # Clean leftover empty citation parens/brackets `()`, `[]`, `(, )`
    txt = re.sub(r"\(\s*[,;\-–\s]*\)", "", txt)
    txt = re.sub(r"\[\s*[,;\-–\s]*\]", "", txt)
    return clean_ws(txt)


def _match_heading(heading: str) -> str | None:
    h = clean_ws(heading)
    if not h:
        return None
    for bk, pat in HEADING_MAP_RE:
        if pat.match(h):
            return bk
    return None


def parse_jats_xml(xml_text: str, is_review_hint: bool = False) -> dict[str, Any] | None:
    """Parse Europe PMC / NCBI PMC JATS XML into metadata + clean 8-section paragraphs."""
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return None

    art_type = root.get("article-type", "research-article")
    title = clean_ws(_elem_text(root.find(".//article-meta//article-title")))
    if not title or SKIP_TITLE_RE.match(title):
        return None

    journal = clean_ws(_elem_text(root.find(".//journal-meta//journal-title")))
    # Year
    year = 0
    for pd in root.findall(".//article-meta//pub-date"):
        y_el = pd.find("year")
        if y_el is not None and y_el.text and y_el.text.strip().isdigit():
            y_val = int(y_el.text.strip())
            if 1995 <= y_val <= 2027:
                year = max(year, y_val)

    doi, pmid, pmcid = "", "", ""
    for aid in root.findall(".//article-meta//article-id"):
        tp = (aid.get("pub-id-type") or "").lower()
        val = (aid.text or "").strip()
        if tp == "doi" and not doi:
            doi = val
        elif tp == "pmid" and not pmid:
            pmid = val
        elif tp in {"pmc", "pmcid"} and not pmcid:
            pmcid = val if val.startswith("PMC") else f"PMC{val}"

    # Extract authors + affiliations for strict Core-5-Prof verification
    aff_blob = " ".join(_elem_text(a) for a in root.findall(".//article-meta//aff"))
    authors_parsed: list[tuple[str, str]] = []
    for c in root.findall(".//article-meta//contrib"):
        if c.get("contrib-type", "author") != "author":
            continue
        sn = _elem_text(c.find(".//surname"))
        gn = _elem_text(c.find(".//given-names"))
        if sn:
            authors_parsed.append((sn, gn))

    matched_profs: list[str] = []
    for pname, sn_re, gn_re, aff_re in CORE_PROF_SPECS:
        if aff_re.search(aff_blob):
            for sn, gn in authors_parsed:
                if sn_re.search(sn) and gn_re.search(gn):
                    matched_profs.append(pname)
                    break

    secs: dict[str, list[str]] = {k: [] for k in SECTIONS_8}
    seen_para: set[str] = set()

    def add_p(sec_key: str, text: str, min_w: int = 20, max_w: int = 480) -> None:
        t = clean_ws(text)
        wc = len(t.split())
        if not (min_w <= wc <= max_w):
            return
        sig = f"{sec_key}:{t[:120]}"
        if sig in seen_para:
            return
        seen_para.add(sig)
        secs[sec_key].append(t)

    # 1. Abstract (combine structured sub-paragraphs cleanly if short, or keep full paragraph)
    abs_parts: list[str] = []
    for ab in root.findall(".//article-meta//abstract"):
        if (ab.get("abstract-type") or "").lower() in {"graphical", "toc", "web-summary", "teaser"}:
            continue
        ps = [_elem_text(p) for p in ab.findall(".//p")]
        ps = [x for x in ps if len(x.split()) >= 8]
        if ps:
            joined = clean_ws(" ".join(ps))
            abs_parts.append(joined)
    if abs_parts:
        add_p("abstract", abs_parts[0], min_w=35, max_w=550)

    # 2. Body sections (recursive, keeping parent bucket context)
    body = root.find(".//body")
    is_review_xml = is_review_hint or ("review" in (art_type or "").lower()) or bool(
        re.search(r"\b(review|perspectives? on|recent advances|status and applications|challenges and opportunities)\b", title.lower())
    )
    if body is not None:
        top_secs = body.findall("sec")
        if not top_secs:
            # Flat body without <sec> wrappers
            for idx, p in enumerate(body.findall("p")):
                add_p("introduction" if idx < 3 else "results", _elem_text(p))
        else:
            for s_idx, sec in enumerate(top_secs):
                h_el = sec.find("title")
                heading = _elem_text(h_el) if h_el is not None else ""
                bucket = _match_heading(heading)
                if bucket == "stop":
                    continue
                if bucket is None:
                    # Nature/PNAS often omit "Introduction" title on first <sec>
                    if s_idx == 0 and not secs["introduction"]:
                        bucket = "introduction"
                    elif is_review_xml:
                        bucket = "discussion"
                    else:
                        # Infer from sec-type attribute
                        stype = (sec.get("sec-type") or "").lower()
                        if "intro" in stype or "back" in stype:
                            bucket = "introduction"
                        elif "method" in stype or "material" in stype:
                            bucket = "methods"
                        elif "result" in stype and "discuss" in stype:
                            bucket = "results_disc"
                        elif "result" in stype:
                            bucket = "results"
                        elif "discuss" in stype:
                            bucket = "discussion"
                        elif "conclu" in stype:
                            bucket = "conclusion"
                        else:
                            bucket = "results"

                # Collect paragraphs inside this top-level <sec> (and check subsection titles too)
                def walk_sec(node: ET.Element, cur_bucket: str) -> None:
                    for ch in node:
                        tag = ch.tag.split("}")[-1].lower()
                        if tag == "p":
                            ptxt = _elem_text(ch)
                            if cur_bucket == "results_disc":
                                if CONCLUSION_CUE_RE.match(ptxt):
                                    add_p("conclusion", ptxt, min_w=25, max_w=420)
                                elif DISCUSS_CUE_RE.search(ptxt):
                                    add_p("discussion", ptxt)
                                else:
                                    add_p("results", ptxt)
                            else:
                                add_p(cur_bucket, ptxt)
                        elif tag == "sec":
                            sh = _elem_text(ch.find("title"))
                            sb = _match_heading(sh)
                            if sb == "stop":
                                continue
                            walk_sec(ch, sb or cur_bucket)

                walk_sec(sec, bucket)

    # 3. Recover implicit Conclusion paragraph from closing Discussion paragraph if no explicit Conclusion section
    if not secs["conclusion"] and secs["discussion"]:
        last_d = secs["discussion"][-1]
        if CONCLUSION_CUE_RE.match(last_d) or len(secs["discussion"]) >= 3:
            if CONCLUSION_CUE_RE.match(last_d):
                add_p("conclusion", last_d, min_w=25, max_w=420)

    # 4. Figure legends (ALL <fig> in body & floats-group)
    for fig in root.findall(".//fig"):
        lbl = _elem_text(fig.find("label"))
        cap = fig.find("caption")
        if cap is None:
            continue
        cap_title = _elem_text(cap.find("title"))
        cap_ps = [_elem_text(p) for p in cap.findall("p")]
        parts = [x for x in (lbl, cap_title, *cap_ps) if x]
        full_leg = clean_ws(". ".join(p.rstrip(".") for p in parts) + ".")
        add_p("figure_legends", full_leg, min_w=15, max_w=520)

    # 5. Table captions (ALL <table-wrap> in body & floats-group)
    for tw in root.findall(".//table-wrap"):
        lbl = _elem_text(tw.find("label"))
        cap = tw.find("caption")
        if cap is None:
            continue
        cap_title = _elem_text(cap.find("title"))
        cap_ps = [_elem_text(p) for p in cap.findall("p")]
        parts = [x for x in (lbl, cap_title, *cap_ps) if x]
        full_cap = clean_ws(". ".join(p.rstrip(".") for p in parts) + ".")
        add_p("table_captions", full_cap, min_w=7, max_w=260)

    # Reject empty/corrupt XML stubs
    total_body = sum(len(secs[k]) for k in ("abstract", "introduction", "results", "discussion", "conclusion", "methods"))
    if total_body < 3:
        return None

    return {
        "title": title,
        "journal": journal,
        "journal_tier": journal_tier(journal),
        "year": year,
        "doi": doi,
        "pmid": pmid,
        "pmcid": pmcid,
        "article_type": art_type,
        "matched_profs": matched_profs,
        "sections": secs,
    }


# ---------------------------------------------------------------------------
# Upgraded MinerU Markdown Parser (Recovers Abstract, Intro, Tables, Conclusions!)
# ---------------------------------------------------------------------------

def parse_markdown_sections_v3(md_text: str) -> dict[str, list[str]]:
    secs: dict[str, list[str]] = {k: [] for k in SECTIONS_8}
    cur: str | None = "pre_body"
    seen: set[str] = set()
    past_title = False

    def add_p(sk: str, text: str, min_w: int = 22, max_w: int = 460) -> None:
        cb = clean_ws(text)
        wc = len(cb.split())
        if not (min_w <= wc <= max_w) or has_ocr_glitch(cb):
            return
        sig = f"{sk}:{cb[:120]}"
        if sig in seen:
            return
        seen.add(sig)
        secs[sk].append(cb)

    for blk in re.split(r"\n\s*\n", md_text):
        b = blk.strip()
        if not b or b.startswith("![") or b.startswith("<table") or b.startswith("|") or b.startswith("<small>"):
            continue
        first_line = b.splitlines()[0].strip()

        # Figure legends
        b_unbold = re.sub(r"^\*\*|\*\*$", "", b).strip()
        if re.match(r"^(?:Fig\.|Figure|Extended\s+Data\s+Fig\.?)\s+[1-9]\d?[\.\s\|:]", b_unbold) and len(b_unbold.split()) >= 14 and not b.startswith("#"):
            add_p("figure_legends", b_unbold.replace("\n", " "), min_w=14, max_w=520)
            continue

        # Table captions (also matches `**Table 1.**` and `# Table 1. ...`)
        b_tbl = re.sub(r"^(?:#+\s*)?\*{0,2}", "", b).strip()
        if re.match(r"^(?:Table|Supplementary\s+Table)\s+[1-9S]\d?[\.\s\|:]", b_tbl) and 6 <= len(b_tbl.split()) <= 200:
            add_p("table_captions", b_tbl.replace("\n", " ").replace("**", ""), min_w=6, max_w=240)
            continue

        # Inline `ABSTRACT: ...` or `Summary: ...`
        m_abs = re.match(r"^(?:\*{0,2})(?:ABSTRACT|Summary)\s*[:.]\s*\*{0,2}\s*(.+)$", b, re.I | re.S)
        if m_abs and len(m_abs.group(1).split()) >= 35:
            cleaned = re.sub(r"\$\^\{?[0-9,\-–]+\}?\$\s*", "", m_abs.group(1).replace("-\n", "").replace("\n", " "))
            cleaned = cleaned.replace("**", "")
            add_p("abstract", cleaned, min_w=35, max_w=520)
            cur = "introduction"
            continue

        # Headings
        if b.startswith("#") or (len(b.splitlines()) == 1 and len(b.split()) <= 9):
            if b.startswith("#") and not past_title:
                past_title = True
                continue
            matched = _match_heading(first_line)
            if matched == "stop":
                cur = None
                continue
            if matched:
                cur = matched
                continue
            if b.startswith("#"):
                continue

        # Clean prose block
        cleaned = re.sub(r"\$\^\{?[0-9,\-–]+\}?\$\s*", "", re.sub(r"!\[[^\]]*\]\([^)]*\)", "", b.replace("-\n", "").replace("\n", " ")))
        cleaned = re.sub(r"<sup[^>]*>.*?</sup>", "", cleaned)
        cleaned = cleaned.replace("**", "").strip()
        wc = len(cleaned.split())
        if wc < 25:
            continue
        # Skip affiliation / correspondence / received-date blocks in pre_body
        if cur == "pre_body":
            if re.search(r"(@|e-?mail|department\s+of|university|received\s+\d|accepted\s+\d|contributed\s+by|correspondence|tel\.?:|fax:)", cleaned, re.I) and wc < 110:
                continue
            if not secs["abstract"] and (b.startswith("**") or wc >= 65):
                add_p("abstract", cleaned, min_w=45, max_w=520)
                cur = "introduction"
                continue
            cur = "introduction"

        if cur == "results_disc":
            if CONCLUSION_CUE_RE.match(cleaned):
                add_p("conclusion", cleaned)
            elif DISCUSS_CUE_RE.search(cleaned):
                add_p("discussion", cleaned)
            else:
                add_p("results", cleaned)
        elif cur in ("abstract", "introduction", "results", "discussion", "conclusion", "methods"):
            if cur == "abstract" and sum(len(x.split()) for x in secs["abstract"]) >= 110:
                cur = "introduction"
            add_p(cur, cleaned)

    if not secs["conclusion"] and secs["discussion"]:
        if CONCLUSION_CUE_RE.match(secs["discussion"][-1]):
            add_p("conclusion", secs["discussion"][-1], min_w=25, max_w=420)

    return secs


# ---------------------------------------------------------------------------
# Europe PMC Discovery & Parallel XML Download
# ---------------------------------------------------------------------------

def epmc_search(query: str, max_hits: int = 120) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    cursor = "*"
    while len(out) < max_hits:
        ps = min(100, max_hits - len(out))
        url = (
            f"{EPMC_SEARCH}?query={urllib.parse.quote(query)}&format=json"
            f"&pageSize={ps}&resultType=core&cursorMark={urllib.parse.quote(cursor)}"
            f"&sort=CITED%20desc"
        )
        data = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except Exception:
                time.sleep(1.2 * (attempt + 1))
        if not data:
            break
        batch = (data.get("resultList") or {}).get("result") or []
        if not batch:
            break
        out.extend(batch)
        next_cursor = data.get("nextCursorMark")
        if not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
    return out


def fetch_epmc_xml(pmcid: str) -> str | None:
    url = EPMC_XML.format(pmcid=urllib.parse.quote(pmcid))
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                txt = resp.read().decode("utf-8", errors="ignore")
                if "<article" in txt:
                    return txt
            return None
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            time.sleep(1.0 * (attempt + 1))
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    return None


def compute_stylometrics(paragraphs: list[str]) -> dict[str, Any] | None:
    sents = [s for p in paragraphs for s in split_sentences(p)]
    if not sents:
        return None
    lens = [len(s.split()) for s in sents]
    total_w = sum(lens)
    return {
        "n_paragraphs": len(paragraphs),
        "n_sentences": len(sents),
        "total_words": total_w,
        "mean_sent_len": round(statistics.mean(lens), 1),
        "median_sent_len": round(statistics.median(lens), 1),
        "p90_sent_len": round(sorted(lens)[int(0.9 * len(lens))], 1),
        "em_dash_per_1k": round(sum(s.count("—") for s in sents) * 1000 / max(1, total_w), 2),
        "semicolon_per_1k": round(sum(s.count(";") for s in sents) * 1000 / max(1, total_w), 2),
        "colon_per_1k": round(sum(s.count(":") for s in sents) * 1000 / max(1, total_w), 2),
        "we_pct": round(100.0 * sum(1 for s in sents if WE_RE.search(s)) / len(sents), 1),
        "passive_pct": round(100.0 * sum(1 for s in sents if PASSIVE_RE.search(s)) / len(sents), 1),
        "to_verb_pct": round(100.0 * sum(1 for s in sents if TO_VERB_RE.match(s)) / len(sents), 1),
        "fig_paren_count": sum(len(FIG_PAREN_RE.findall(s)) for s in sents),
        "fig_subj_count": sum(1 for s in sents if FIG_SUBJ_RE.match(s)),
    }


def write_paper_dir(corpus_root: Path, doc_id: str, meta: dict[str, Any], secs: dict[str, list[str]], xml_text: str | None = None) -> None:
    pdir = corpus_root / "papers" / doc_id
    pdir.mkdir(parents=True, exist_ok=True)
    if xml_text and meta.get("pmcid"):
        xml_dir = corpus_root / "xml_pmc"
        xml_dir.mkdir(parents=True, exist_ok=True)
        xrel = f"xml_pmc/{doc_id}_{meta['pmcid']}.xml"
        (corpus_root / xrel).write_text(xml_text, encoding="utf-8")
        meta["xml_relpath"] = xrel

    meta["section_para_counts"] = {k: len(secs.get(k, [])) for k in SECTIONS_8}
    (pdir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (pdir / "sections.json").write_text(json.dumps(secs, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build clean paper.md if missing
    md_p = pdir / "paper.md"
    if not md_p.exists():
        lines = [f"# {meta.get('title', '')}", ""]
        for sk in SECTIONS_8:
            ps = secs.get(sk, [])
            if ps:
                lines.append(f"## {sk.replace('_', ' ').title()}")
                lines.extend(ps)
                lines.append("")
        md_p.write_text("\n\n".join(lines), encoding="utf-8")


def reparse_existing_papers(corpus_root: Path) -> tuple[set[str], set[str], set[str], Counter]:
    """Upgrade all existing papers in corpus_root with improved XML & MinerU parsers."""
    seen_dois: set[str] = set()
    seen_pmcids: set[str] = set()
    seen_titles: set[str] = set()
    track_counts: Counter = Counter()

    papers_dir = corpus_root / "papers"
    papers_dir.mkdir(parents=True, exist_ok=True)
    recovered_counts = Counter()

    for pdir in sorted(papers_dir.iterdir()):
        if not pdir.is_dir():
            continue
        mp = pdir / "meta.json"
        if not mp.is_file():
            continue
        meta = json.loads(mp.read_text(encoding="utf-8"))
        # Tag existing 4/5-professor corpus as core_5prof
        if not meta.get("lineage"):
            meta["lineage"] = "core_5prof" if meta.get("target_profs") else "aligned_tier1"

        old_c = meta.get("section_para_counts") or {}
        xml_rel = meta.get("xml_relpath", "")
        new_secs = None
        if xml_rel and (corpus_root / xml_rel).is_file():
            parsed = parse_jats_xml(
                (corpus_root / xml_rel).read_text(encoding="utf-8", errors="ignore"),
                is_review_hint=(meta.get("genre_track") == "Review"),
            )
            if parsed:
                new_secs = parsed["sections"]
                if not meta.get("target_profs") and parsed["matched_profs"]:
                    meta["target_profs"] = parsed["matched_profs"]
                    meta["lineage"] = "core_5prof"
        elif (pdir / "paper.md").is_file():
            new_secs = parse_markdown_sections_v3((pdir / "paper.md").read_text(encoding="utf-8", errors="ignore"))
            # Merge with existing sections.json so we NEVER lose paragraphs that were previously parsed
            sp = pdir / "sections.json"
            if sp.is_file():
                prev_secs = json.loads(sp.read_text(encoding="utf-8"))
                for sk in SECTIONS_8:
                    merged = list(prev_secs.get(sk, []))
                    seen_s = {x[:100] for x in merged}
                    for item in new_secs.get(sk, []):
                        if item[:100] not in seen_s:
                            merged.append(item)
                            seen_s.add(item[:100])
                    new_secs[sk] = merged

        if new_secs is not None:
            for sk in SECTIONS_8:
                delta = len(new_secs.get(sk, [])) - int(old_c.get(sk, 0))
                if delta > 0:
                    recovered_counts[sk] += delta
            meta["section_para_counts"] = {k: len(new_secs.get(k, [])) for k in SECTIONS_8}
            (pdir / "sections.json").write_text(json.dumps(new_secs, indent=2, ensure_ascii=False), encoding="utf-8")
            mp.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        if meta.get("doi"):
            seen_dois.add(meta["doi"].lower().strip())
        if meta.get("pmcid"):
            seen_pmcids.add(meta["pmcid"].upper().strip())
        if meta.get("title"):
            seen_titles.add(re.sub(r"[^a-z0-9]", "", meta["title"].lower())[:80])
        track_counts[meta.get("genre_track", "Metabolic_Engineering")] += 1

    print(f"[Phase 1] Re-parsed existing {sum(track_counts.values())} papers. Track counts: {dict(track_counts)}")
    print(f"[Phase 1] Newly recovered section items from existing papers: {dict(recovered_counts)}")
    return seen_dois, seen_pmcids, seen_titles, track_counts


def harvest_oa_papers(
    corpus_root: Path,
    seen_dois: set[str],
    seen_pmcids: set[str],
    seen_titles: set[str],
    track_counts: Counter,
    target_per_track: int = 80,
    workers: int = 6,
) -> int:
    """Harvest verified Open-Access Europe PMC JATS XMLs (Core 5 Profs first, then balanced Tier-1 top-up)."""
    # Stage A: Core 5 Professors (ALL high-impact OA XMLs!)
    core_queries = [
        ("SangYupLee",    'AUTH:"Lee SY" AND (AFF:"KAIST" OR AFF:"Korea Advanced Institute of Science") AND OPEN_ACCESS:Y AND IN_EPMC:Y', 180),
        ("HyunUkKim",     'AUTH:"Kim HU" AND (AFF:"KAIST" OR AFF:"Korea Advanced Institute of Science") AND OPEN_ACCESS:Y AND IN_EPMC:Y', 80),
        ("JaeYongRyu",    'AUTH:"Ryu JY" AND (AFF:"Soongsil" OR AFF:"KAIST" OR AFF:"Korea Advanced Institute") AND OPEN_ACCESS:Y AND IN_EPMC:Y', 40),
        ("DongsooYang",   'AUTH:"Yang D" AND (AFF:"Korea University" OR AFF:"KAIST") AND (metabolic OR synthetic OR strain OR biosynthesis OR engineering) AND OPEN_ACCESS:Y AND IN_EPMC:Y', 100),
        ("KyeongRokChoi", 'AUTH:"Choi KR" AND (AFF:"KAIST" OR AFF:"Korea Advanced Institute") AND OPEN_ACCESS:Y AND IN_EPMC:Y', 60),
    ]

    def process_candidate(hit: dict[str, Any], lineage: str, forced_track: str, require_core_prof: bool, prof_label: str) -> tuple[str, dict[str, Any], dict[str, list[str]], str] | None:
        pmcid = (hit.get("pmcid") or "").strip().upper()
        doi = (hit.get("doi") or "").strip()
        title = (hit.get("title") or "").strip()
        if not pmcid or pmcid in seen_pmcids:
            return None
        if doi and doi.lower() in seen_dois:
            return None
        tkey = re.sub(r"[^a-z0-9]", "", title.lower())[:80]
        if tkey and tkey in seen_titles:
            return None
        if SKIP_TITLE_RE.match(title):
            return None
        jtitle = (hit.get("journalInfo") or {}).get("journal", {}).get("title", "") or hit.get("journalTitle", "")
        jtier = journal_tier(jtitle)
        if jtier > 2:
            return None

        xml_text = fetch_epmc_xml(pmcid)
        if not xml_text:
            return None
        parsed = parse_jats_xml(xml_text, is_review_hint=(forced_track == "Review"))
        if not parsed:
            return None
        if require_core_prof and not parsed["matched_profs"]:
            return None
        # For aligned_tier1, require strong section completeness (abstract + intro + fig_legends!)
        secs = parsed["sections"]
        if lineage == "aligned_tier1":
            if not secs["abstract"] or not secs["introduction"] or not secs["figure_legends"]:
                return None

        abs_txt = " ".join(secs["abstract"])
        gtrack, gtype = classify_genre_track(parsed["title"], abs_txt, parsed["article_type"], forced_track=forced_track)
        seed = (parsed["doi"] or parsed["pmcid"] or parsed["title"]).lower().encode("utf-8")
        doc_id = hashlib.sha1(seed).hexdigest()[:16]
        meta = {
            "doc_id": doc_id,
            "source_collection": "Expanded_Balanced_OA_2026_v3",
            "lineage": "core_5prof" if parsed["matched_profs"] else lineage,
            "parse_source": "europepmc_jats_xml",
            "year": parsed["year"] or int(hit.get("pubYear") or 0),
            "journal": parsed["journal"] or jtitle,
            "journal_tier": min(parsed["journal_tier"], jtier),
            "title": parsed["title"],
            "doi": parsed["doi"] or doi,
            "pmid": parsed["pmid"] or (hit.get("pmid") or ""),
            "pmcid": pmcid,
            "target_profs": parsed["matched_profs"] or ([prof_label] if prof_label else []),
            "genre_track": gtrack,
            "type": gtype,
            "cited_by_count": int(hit.get("citedByCount") or 0),
            "pdf_relpath": "",
            "xml_relpath": "",
        }
        return doc_id, meta, secs, xml_text

    added_total = 0

    # --- Stage A: Core 5 Professors ---
    core_candidates: list[dict[str, Any]] = []
    seen_cand_pmcs: set[str] = set()
    for pname, q, lim in core_queries:
        hits = epmc_search(q, max_hits=lim)
        print(f"  [Core Query] {pname:15s}: {len(hits)} OA hits")
        for h in hits:
            pmc = (h.get("pmcid") or "").upper()
            if pmc and pmc not in seen_pmcids and pmc not in seen_cand_pmcs:
                seen_cand_pmcs.add(pmc)
                core_candidates.append(h)

    print(f"  [Core Harvest] Downloading & verifying {len(core_candidates)} unique Core-5-Prof OA XML candidates...")
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(process_candidate, h, "core_5prof", "", True, "") for h in core_candidates]
        for fut in cf.as_completed(futs):
            res = fut.result()
            if not res:
                continue
            doc_id, meta, secs, xml_text = res
            pmc = meta["pmcid"]
            doi_l = meta["doi"].lower()
            tkey = re.sub(r"[^a-z0-9]", "", meta["title"].lower())[:80]
            if pmc in seen_pmcids or (doi_l and doi_l in seen_dois) or tkey in seen_titles:
                continue
            write_paper_dir(corpus_root, doc_id, meta, secs, xml_text=xml_text)
            seen_pmcids.add(pmc)
            if doi_l:
                seen_dois.add(doi_l)
            seen_titles.add(tkey)
            track_counts[meta["genre_track"]] += 1
            added_total += 1

    print(f"[Stage A Complete] Added {added_total} verified Core-5-Prof OA XML papers! Track counts: {dict(track_counts)}")

    # --- Stage B: Balanced Track Top-Up with Aligned Tier-1/2 OA JATS XMLs ---
    aligned_queries: dict[str, list[tuple[str, str, int]]] = {
        "ML_AI": [
            ("Aligned_ML_Drug", '(JOURNAL:"Nature Communications" OR JOURNAL:"Briefings in Bioinformatics" OR JOURNAL:"Genome Biology" OR JOURNAL:"Nucleic Acids Research" OR JOURNAL:"Journal of Cheminformatics" OR JOURNAL:"PLOS Computational Biology") AND ("deep learning" OR "graph neural network" OR "machine learning") AND ("drug" OR "ADMET" OR "pharmacokinetics" OR "toxicity" OR "drug-drug" OR "enzyme" OR "molecular property") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND PUB_YEAR:[2020 TO 2026] AND NOT PUB_TYPE:"review"', 160),
            ("Aligned_ML_Bio", '(JOURNAL:"Nature Communications" OR JOURNAL:"Nature Biotechnology" OR JOURNAL:"Nature Methods" OR JOURNAL:"Genome Biology" OR JOURNAL:"Proc Natl Acad Sci U S A" OR JOURNAL:"Communications Biology") AND ("deep learning" OR "transformer" OR "foundation model") AND ("protein" OR "metabolite" OR "metabolism" OR "single-cell" OR "omics") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND PUB_YEAR:[2021 TO 2026] AND NOT PUB_TYPE:"review"', 120),
        ],
        "Metabolic_Modeling": [
            ("Palsson_GEM", 'AUTH:"Palsson BO" AND ("genome-scale" OR "metabolic model" OR "flux balance" OR "constraint-based") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND NOT PUB_TYPE:"review"', 90),
            ("Nielsen_GEM", 'AUTH:"Nielsen J" AND (AFF:"Chalmers" OR AFF:"DTU") AND ("genome-scale" OR "metabolic model" OR "flux" OR "yeast" OR "systems biology") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND NOT PUB_TYPE:"review"', 90),
            ("Aligned_GEM_Tier1", '(JOURNAL:"Nature Communications" OR JOURNAL:"Molecular Systems Biology" OR JOURNAL:"Genome Biology" OR JOURNAL:"Nucleic Acids Research" OR JOURNAL:"PLOS Computational Biology" OR JOURNAL:"npj Systems Biology and Applications" OR JOURNAL:"Metabolic Engineering") AND ("genome-scale metabolic" OR "flux balance analysis" OR "constraint-based modeling") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND PUB_YEAR:[2019 TO 2026] AND NOT PUB_TYPE:"review"', 120),
        ],
        "Review": [
            ("Aligned_Review_Tier1", '(JOURNAL:"Nature Communications" OR JOURNAL:"Genome Biology" OR JOURNAL:"Briefings in Bioinformatics" OR JOURNAL:"Advanced Science" OR JOURNAL:"Trends in Biotechnology" OR JOURNAL:"Molecular Systems Biology" OR JOURNAL:"Metabolic Engineering" OR JOURNAL:"Computational and Structural Biotechnology Journal") AND PUB_TYPE:"review" AND ("metabolic engineering" OR "genome-scale metabolic" OR "deep learning" OR "drug discovery" OR "systems biology" OR "ADMET") AND OPEN_ACCESS:Y AND IN_EPMC:Y AND PUB_YEAR:[2019 TO 2026]', 160),
        ],
    }

    for tr in ("ML_AI", "Metabolic_Modeling", "Review"):
        need = max(0, target_per_track - track_counts[tr])
        if need <= 0:
            print(f"  [Track {tr}] Already at {track_counts[tr]} >= {target_per_track}; skipping top-up.")
            continue
        print(f"  [Track {tr}] Need +{need} aligned Tier-1/2 papers to reach balanced target {target_per_track}...")
        cands: list[tuple[str, dict[str, Any]]] = []
        local_seen: set[str] = set()
        for plabel, q, lim in aligned_queries[tr]:
            hits = epmc_search(q, max_hits=lim)
            print(f"    Query {plabel}: {len(hits)} hits")
            for h in hits:
                pmc = (h.get("pmcid") or "").upper()
                if pmc and pmc not in seen_pmcids and pmc not in local_seen:
                    local_seen.add(pmc)
                    cands.append((plabel, h))

        # Process in batches until quota met (preferring papers with table_captions & conclusion too!)
        added_tr = 0
        batch_size = max(24, need * 2)
        for offset in range(0, len(cands), batch_size):
            if added_tr >= need:
                break
            chunk = cands[offset:offset + batch_size]
            with cf.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(process_candidate, h, "aligned_tier1", tr, False, plabel) for plabel, h in chunk]
                parsed_chunk = [f.result() for f in cf.as_completed(futs)]
            # Sort parsed_chunk to prefer Tier 1 + rich section coverage (tables + conclusions + figs)
            valid = [x for x in parsed_chunk if x is not None]
            valid.sort(key=lambda x: (
                x[1]["journal_tier"],
                -(1 if x[2]["table_captions"] else 0),
                -(1 if x[2]["conclusion"] else 0),
                -(1 if x[2]["discussion"] else 0),
                -int(x[1].get("cited_by_count") or 0),
            ))
            for doc_id, meta, secs, xml_text in valid:
                if added_tr >= need:
                    break
                pmc = meta["pmcid"]
                doi_l = meta["doi"].lower()
                tkey = re.sub(r"[^a-z0-9]", "", meta["title"].lower())[:80]
                if pmc in seen_pmcids or (doi_l and doi_l in seen_dois) or tkey in seen_titles:
                    continue
                write_paper_dir(corpus_root, doc_id, meta, secs, xml_text=xml_text)
                seen_pmcids.add(pmc)
                if doi_l:
                    seen_dois.add(doi_l)
                seen_titles.add(tkey)
                track_counts[meta["genre_track"]] += 1
                added_tr += 1
                added_total += 1
        print(f"  [Track {tr}] Added +{added_tr} papers (now {track_counts[tr]} total).")

    return added_total


def rebuild_balanced_bank(corpus_root: Path, max_exemplars: int = 80) -> dict[str, Any]:
    """Rebuild manifest_master.csv, balanced exemplar_bank/, and corpus_stylometrics_v3.json."""
    papers_dir = corpus_root / "papers"
    exemplar_dir = corpus_root / "exemplar_bank"
    exemplar_dir.mkdir(exist_ok=True)

    master_rows: list[dict[str, Any]] = []
    by_track: dict[str, dict[str, list[tuple[dict[str, Any], str]]]] = defaultdict(lambda: defaultdict(list))

    for pdir in sorted(papers_dir.iterdir()):
        if not pdir.is_dir():
            continue
        mp = pdir / "meta.json"
        sp = pdir / "sections.json"
        if not mp.is_file() or not sp.is_file():
            continue
        meta = json.loads(mp.read_text(encoding="utf-8"))
        secs = json.loads(sp.read_text(encoding="utf-8"))
        meta["section_para_counts"] = {k: len(secs.get(k, [])) for k in SECTIONS_8}
        if not meta.get("lineage"):
            meta["lineage"] = "core_5prof" if meta.get("target_profs") else "aligned_tier1"
        master_rows.append(meta)
        track = meta.get("genre_track", "Metabolic_Engineering")
        for sk in SECTIONS_8:
            for para in secs.get(sk, []):
                by_track[track][sk].append((meta, para))

    # Write unified manifest_master.csv
    master_rows.sort(key=lambda m: (
        m.get("genre_track", ""),
        0 if m.get("lineage") == "core_5prof" else 1,
        int(m.get("journal_tier") or 2),
        -int(m.get("year") or 0),
    ))
    with (corpus_root / "manifest_master.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "doc_id", "year", "genre_track", "type", "lineage", "journal_tier", "journal",
            "professors", "parse_source", "doi", "pmid", "pmcid",
            "n_abstract", "n_intro", "n_results", "n_discussion", "n_conclusion",
            "n_methods", "n_fig_legends", "n_table_captions", "pdf_relpath", "title",
        ])
        for m in master_rows:
            c = m["section_para_counts"]
            w.writerow([
                m["doc_id"], m.get("year", ""), m.get("genre_track", ""), m.get("type", ""),
                m.get("lineage", "core_5prof"), f"Tier{m.get('journal_tier', 2)}", m.get("journal", ""),
                "; ".join(m.get("target_profs", [])), m.get("parse_source", ""),
                m.get("doi", ""), m.get("pmid", ""), m.get("pmcid", ""),
                c["abstract"], c["introduction"], c["results"], c["discussion"],
                c["conclusion"], c["methods"], c["figure_legends"], c["table_captions"],
                m.get("pdf_relpath", ""), m.get("title", ""),
            ])

    stylo: dict[str, Any] = {
        "corpus_totals": {
            "n_papers": len(master_rows),
            "n_core_5prof": sum(1 for m in master_rows if m.get("lineage") == "core_5prof"),
            "n_aligned_tier1": sum(1 for m in master_rows if m.get("lineage") != "core_5prof"),
            "n_research": sum(1 for m in master_rows if m.get("genre_track") != "Review"),
            "n_review": sum(1 for m in master_rows if m.get("genre_track") == "Review"),
        },
        "exemplar_bank_counts": {},
        "by_track": {},
        "overall_research": {},
        "core_5prof_research": {},
    }
    overall_res: dict[str, list[str]] = defaultdict(list)
    core_res: dict[str, list[str]] = defaultdict(list)

    for track in TRACKS_4:
        sec_dict = by_track.get(track, {})
        tdir = exemplar_dir / track
        tdir.mkdir(exist_ok=True)
        n_tr = sum(1 for m in master_rows if m.get("genre_track") == track)
        n_tr_core = sum(1 for m in master_rows if m.get("genre_track") == track and m.get("lineage") == "core_5prof")
        stylo["by_track"][track] = {"n_papers": n_tr, "n_core_5prof": n_tr_core, "sections": {}}
        stylo["exemplar_bank_counts"][track] = {}

        for sk in SECTIONS_8:
            # Strict priority: Core-5-Prof FIRST, lossless XML over MinerU, Tier 1 over Tier 2, newest first
            items = sorted(
                sec_dict.get(sk, []),
                key=lambda pair: (
                    0 if pair[0].get("lineage") == "core_5prof" else 1,
                    0 if pair[0].get("parse_source") == "europepmc_jats_xml" else 1,
                    int(pair[0].get("journal_tier") or 2),
                    -int(pair[0].get("year") or 0),
                ),
            )
            # Multi-pass round-robin per paper so EVERY paper contributes 1 before any paper contributes 2..3!
            clean_by_doc: dict[str, list[tuple[dict[str, Any], str]]] = defaultdict(list)
            doc_order: list[str] = []
            seen_txt: set[str] = set()
            all_clean_paras: list[str] = []

            for m, para in items:
                is_xml = m.get("parse_source") == "europepmc_jats_xml"
                if has_ocr_glitch(para, is_lossless_xml=is_xml):
                    continue
                sig = para[:120].lower()
                if sig in seen_txt:
                    continue
                seen_txt.add(sig)
                all_clean_paras.append(para)
                did = m["doc_id"]
                if did not in clean_by_doc:
                    doc_order.append(did)
                clean_by_doc[did].append((m, para))
                if track != "Review":
                    overall_res[sk].append(para)
                    if m.get("lineage") == "core_5prof":
                        core_res[sk].append(para)

            max_per_paper = 2 if sk in ("abstract", "conclusion", "figure_legends", "table_captions") else 3
            chosen: list[dict[str, Any]] = []
            for rnd in range(max_per_paper):
                for did in doc_order:
                    if len(chosen) >= max_exemplars:
                        break
                    plist = clean_by_doc[did]
                    if rnd < len(plist):
                        m, para = plist[rnd]
                        chosen.append({
                            "doc_id": m["doc_id"],
                            "year": m.get("year", 0),
                            "journal": m.get("journal", ""),
                            "journal_tier": m.get("journal_tier", 2),
                            "lineage": m.get("lineage", "core_5prof"),
                            "professors": m.get("target_profs", []),
                            "doi": m.get("doi", ""),
                            "pmcid": m.get("pmcid", ""),
                            "parse_source": m.get("parse_source", ""),
                            "text": para,
                            "word_count": len(para.split()),
                        })
                if len(chosen) >= max_exemplars:
                    break

            (tdir / f"{sk}.json").write_text(json.dumps(chosen, indent=2, ensure_ascii=False), encoding="utf-8")
            stylo["exemplar_bank_counts"][track][sk] = {
                "total": len(chosen),
                "core_5prof": sum(1 for x in chosen if x["lineage"] == "core_5prof"),
                "unique_papers": len({x["doc_id"] for x in chosen}),
            }
            st = compute_stylometrics(all_clean_paras)
            if st:
                stylo["by_track"][track]["sections"][sk] = st

    for sk in SECTIONS_8:
        st = compute_stylometrics(overall_res[sk])
        if st:
            stylo["overall_research"][sk] = st
        stc = compute_stylometrics(core_res[sk])
        if stc:
            stylo["core_5prof_research"][sk] = stc

    (corpus_root / "corpus_stylometrics_v3.json").write_text(json.dumps(stylo, indent=2, ensure_ascii=False), encoding="utf-8")
    # Also keep v2 filename updated for backward compatibility
    (corpus_root / "corpus_stylometrics_v2.json").write_text(json.dumps(stylo, indent=2, ensure_ascii=False), encoding="utf-8")
    return stylo


def main() -> int:
    ap = argparse.ArgumentParser(description="Expand & rebalance local CSBL reference corpus via Open-Access Europe PMC JATS XML.")
    ap.add_argument("--corpus-dir", default=os.environ.get("CSBL_PAPER_CORPUS_DIR", ""), help="Local reference corpus directory")
    ap.add_argument("--target-per-track", type=int, default=80, help="Target papers per genre track (default: 80)")
    ap.add_argument("--max-exemplars", type=int, default=80, help="Balanced exemplar cap per track x section (default: 80)")
    ap.add_argument("--workers", type=int, default=6, help="Parallel XML download workers")
    ap.add_argument("--rebuild-only", action="store_true", help="Skip network harvest; only reparse existing papers & rebuild bank")
    args = ap.parse_args()

    if not args.corpus_dir:
        print("ERROR: Pass --corpus-dir or set CSBL_PAPER_CORPUS_DIR in .env", file=sys.stderr)
        return 1
    corpus_root = Path(args.corpus_dir).resolve()
    seen_dois, seen_pmcids, seen_titles, track_counts = reparse_existing_papers(corpus_root)
    if not args.rebuild_only:
        added = harvest_oa_papers(
            corpus_root, seen_dois, seen_pmcids, seen_titles, track_counts,
            target_per_track=args.target_per_track, workers=args.workers,
        )
        print(f"[Phase 2] Total new OA JATS XML papers added: {added}")

    stylo = rebuild_balanced_bank(corpus_root, max_exemplars=args.max_exemplars)
    print("\n=== FINAL BALANCED CORPUS SUMMARY ===")
    print(json.dumps(stylo["corpus_totals"], indent=2))
    print("\n=== EXEMPLAR BANK COUNTS (total / core_5prof / unique_papers) ===")
    for tr, secs in stylo["exemplar_bank_counts"].items():
        row = " | ".join(f"{k[:4]}:{v['total']}({v['core_5prof']}c/{v['unique_papers']}p)" for k, v in secs.items())
        print(f"  {tr:22s}: {row}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
