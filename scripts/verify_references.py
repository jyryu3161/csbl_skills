#!/usr/bin/env python3
"""verify_references — Programmatic Reference Existence & Citation Integrity Verifier (`csbl ref-check`).

Extracts references, BibTeX entries, DOIs, PMIDs, PMCIDs, arXiv IDs, and URLs from
Markdown, BibTeX, LaTeX, HTML, DOCX, HWPX, PPTX, or directories, then verifies:
  1. Static / structural integrity (instant, works offline):
     - Placeholder/dummy DOIs & PMIDs (e.g., 10.1000/..., 10.1234/..., PMID 12345678)
     - Duplicate DOI/PMID hijacking across distinct citations
     - Impossible publication years (> current_year + 1 or < 1800)
     - Missing mandatory BibTeX fields
     - Dangling numbered in-text citations ([N] > max ref) & BibTeX key mismatches
     - Unresolved verification placeholders ([DOI 확인 필요], [VERIFY], TBD)
  2. Live authoritative database verification (zero API keys, stdlib urllib):
     - Crossref REST API (DOIs & bibliographic title/author search)
     - NCBI PubMed E-utilities (PMIDs, PubMed search, retraction status)
     - OpenAlex API (DOI fallback, title search, retraction status `is_retracted`)
     - DataCite API (Zenodo, Figshare, Dryad, OECD, dataset/software DOIs)
     - arXiv Atom API (preprints) & NCBI PMC ID Converter (PMCIDs)
     - Anti-DOI-hijacking cross-check: verifies resolved author, year, and title
       against the cited entry so a real DOI attached to a fabricated citation FAILS!
     - Optional HTTP reachability check for non-DOI web URLs (--check-urls).

Exit codes:
  0 = PASS (all checked references verified, 0 HIGH defects)
  1 = FAIL (fabricated/not-found/mismatched/retracted/malformed/dangling defect found)
  2 = INCOMPLETE (network unavailable for live verification; never fakes a PASS!)

Usage:
  python3 scripts/verify_references.py <file_or_dir> [--bib refs.bib] [--check-urls]
      [--strict] [--offline] [--cache .ref_cache.json] [--report-md ref_audit.md] [--json]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import html as html_mod
import json
import os
import re
import socket
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

USER_AGENT = "csbl-ref-check/1.0 (https://github.com/jyryu3161/csbl_skills; mailto:csbl@ssu.ac.kr)"
CURRENT_YEAR = dt.date.today().year
SUPPORTED_EXTS = {".md", ".txt", ".bib", ".tex", ".html", ".htm", ".docx", ".hwpx", ".pptx"}
SKIP_DIR_NAMES = {".git", "__pycache__", "node_modules", "_preview", "_template_qa", "_self_check", ".venv", "venv"}

# Regexes
DOI_RE = re.compile(
    r"(?i)(?:\bdoi\s*[:=]\s*|https?://(?:dx\.)?doi\.org/|\b)(10\.\d{4,9}/[^\s\"'<>|]+)"
)
PMID_RE = re.compile(r"(?i)(?:\bPMID\s*[:=#]?\s*|pubmed\.ncbi\.nlm\.nih\.gov/)(\d{5,9})\b")
PMCID_RE = re.compile(r"(?i)\b(PMC\d{5,9})\b")
ARXIV_RE = re.compile(
    r"(?i)(?:\barXiv\s*[:=#]?\s*|arxiv\.org/(?:abs|pdf)/)"
    r"(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7})"
)
URL_RE = re.compile(r"https?://[^\s<>\"'\)\]}]+")

FAKE_DOI_PREFIXES = ("10.1000/", "10.1234/", "10.0000/", "10.9999/", "10.5555/")
FAKE_ID_TOKENS = ("xxxx", "placeholder", "example", "dummy", "fake", "tbd", "00000", "123456")
PLACEHOLDER_RE = re.compile(
    r"(\[DOI\s*확인\s*필요\]|\[참고문헌\s*확인\s*필요\]|\[확인\s*필요\]|\[VERIFY\]|\[원문\s*미제공\]|\[CITATION\s*NEEDED\]|\bTBD\b)",
    re.I,
)
REF_HEADING_RE = re.compile(
    r"^(?:#{1,4}\s+|(?:\*\*|__)?\s*)(?:\d+(?:\.\d+)?\.?\s+)?"
    r"(References?|Bibliography|Works\s+Cited|Literature\s+Cited|Cited\s+Literature|"
    r"참고\s*문헌|주요\s*참고\s*문헌|주요\s*문헌|인용\s*문헌|선행\s*문헌|출처\s*및\s*참고\s*문헌)"
    r"(?:\s*(?:\*\*|__))?\s*$",
    re.I,
)
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into",
    "is", "it", "of", "on", "or", "that", "the", "their", "this", "to", "using",
    "via", "with", "based", "new", "study", "analysis", "approach", "method",
}
REGULATORY_HINTS_RE = re.compile(
    r"\b(FDA|OECD|MFDS|ICH|EMA|WHO|EPA|NIH|NIST|ISO|ECHA|EFSA|Directive|Regulation|Act\s+\d|"
    r"Guidance|Guideline|TG\s*\d+|식약처|식품의약품안전처|과기정통부|교육부|복지부|산업부|법률|법안|고시)\b",
    re.I,
)
PREPRINT_HINTS_RE = re.compile(r"(biorxiv|medrxiv|arxiv|chemrxiv|ssrn|research\s*square|preprint|10\.1101/)", re.I)


@dataclass
class RefEntry:
    source_file: str
    entry_id: str
    kind: str  # bibtex | ref_list | inline_id | url
    raw_text: str
    ref_num: int | None = None
    bib_key: str = ""
    title: str = ""
    authors: str = ""
    first_author_surname: str = ""
    year: int | None = None
    journal: str = ""
    doi: str = ""
    pmid: str = ""
    pmcid: str = ""
    arxiv: str = ""
    url: str = ""
    has_placeholder: bool = False
    is_regulatory: bool = False
    missing_bib_fields: list[str] = field(default_factory=list)


@dataclass
class VerificationResult:
    entry_id: str
    source_file: str
    kind: str
    status: str  # VERIFIED | NOT_FOUND | METADATA_MISMATCH | RETRACTED | FORMAT_ERROR | NEEDS_VERIFICATION | NETWORK_UNAVAILABLE | ACCESS_RESTRICTED | DEAD_URL | REGULATORY_UNLINKED | SKIPPED_OFFLINE
    severity: str  # OK | INFO | WARN | HIGH | INCOMPLETE
    method: str  # crossref | pubmed | openalex | datacite | arxiv | pmc | http | static
    identifier: str
    cited_summary: str
    canonical_title: str = ""
    canonical_authors: list[str] = field(default_factory=list)
    canonical_year: int | None = None
    canonical_journal: str = ""
    canonical_doi: str = ""
    canonical_pmid: str = ""
    is_preprint: bool = False
    is_retracted: bool = False
    detail: str = ""


# ---------------------------------------------------------------------------
# Text Normalization & Similarity Helpers
# ---------------------------------------------------------------------------

def fold_text(s: str) -> str:
    if not s:
        return ""
    s = html_mod.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = re.sub(r"[^a-z0-9가-힣\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def title_tokens(s: str) -> set[str]:
    toks = [t for t in fold_text(s).split() if len(t) > 1 and t not in STOPWORDS]
    return set(toks)


def title_similarity(cited: str, canonical: str) -> float:
    a, b = title_tokens(cited), title_tokens(canonical)
    if not a or not b:
        return 0.0
    inter = len(a & b)
    jacc = inter / len(a | b)
    contain = inter / min(len(a), len(b))
    # Weighted blend: containment helps when ref_list title includes subtitle or slightly shorter phrasing
    return round(0.55 * jacc + 0.45 * contain, 4)


def clean_doi(raw: str) -> str:
    d = raw.strip()
    d = re.sub(r"(?i)^(?:doi\s*[:=]\s*|https?://(?:dx\.)?doi\.org/)", "", d)
    # Strip trailing punctuation while preserving balanced parentheses inside DOIs
    while d and d[-1] in ".,;:!?'\"`>]}":
        d = d[:-1]
    while d.endswith(")") and d.count(")") > d.count("("):
        d = d[:-1]
    return d.strip()


def clean_url(raw: str) -> str:
    u = raw.strip()
    while u and u[-1] in ".,;:!?'\"`>]}":
        u = u[:-1]
    while u.endswith(")") and u.count(")") > u.count("("):
        u = u[:-1]
    return u


def extract_surname(author_str: str) -> str:
    """Extract likely first-author surname from BibTeX or bibliography text."""
    if not author_str:
        return ""
    s = re.sub(r"[{}]", "", author_str).strip()
    # Split on ` and ` or `;`
    first = re.split(r"\s+and\s+|;|\s+&\s+", s, maxsplit=1)[0].strip()
    first = re.sub(r"\bet\s+al\.?$", "", first, flags=re.I).strip(" ,.")
    if not first:
        return ""
    if "," in first:
        before, _after = first.split(",", 1)
        bparts = before.strip().split()
        # Distinguish Vancouver author list ("Ryu JY, Kim HU") from "Last, First" ("Ryu, Jae Yong")
        if len(bparts) >= 2 and re.fullmatch(r"[A-Z]{1,3}\.?", bparts[-1]):
            cand = " ".join(bparts[:-1])
        else:
            cand = before.strip()
    else:
        parts = first.split()
        if not parts:
            return ""
        # Check Vancouver format: "Ryu JY" or "Jumper J" (last token all-caps initials <=3 chars)
        if len(parts) >= 2 and re.fullmatch(r"[A-Z]{1,3}\.?", parts[-1]):
            cand = parts[0]
        elif len(parts) >= 2 and re.fullmatch(r"[A-Z]\.(?:[A-Z]\.)?", parts[0]):
            cand = parts[-1]
        else:
            cand = parts[-1] if len(parts) >= 2 else parts[0]
    cand = fold_text(cand)
    # Reject obvious non-surnames (numbers, generic words)
    if not cand or cand.isdigit() or len(cand) < 2 or cand in {"figure", "table", "section", "appendix", "supplementary", "et", "al", "doi", "http", "https"}:
        return ""
    return cand


def author_matches(cited_surname: str, canonical_authors: list[str]) -> bool:
    if not cited_surname or not canonical_authors:
        return True  # cannot disprove if missing
    target = fold_text(cited_surname)
    if not target:
        return True
    for ca in canonical_authors:
        cfold = fold_text(ca)
        tokens = cfold.split()
        if target in tokens or target == cfold:
            return True
        # Handle hyphenated surnames e.g. "bar-joseph" vs "bar" / "joseph"
        if any(target == t or (len(target) >= 4 and target in t) for t in tokens):
            return True
    return False


# ---------------------------------------------------------------------------
# Multi-Format Readers
# ---------------------------------------------------------------------------

def read_document_text(path: Path) -> tuple[str, list[str]]:
    """Return (extracted_text, embedded_urls) for supported file formats."""
    ext = path.suffix.lower()
    urls: list[str] = []

    if ext in {".md", ".txt", ".bib", ".tex"}:
        return path.read_text(encoding="utf-8", errors="ignore"), urls

    if ext in {".html", ".htm"}:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        urls.extend(re.findall(r'href=["\'](https?://[^"\']+)["\']', raw, re.I))
        txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", "\n", raw, flags=re.S | re.I)
        # Keep headings & list items separated by newlines
        txt = re.sub(r"</?(?:p|div|li|tr|br|h[1-6]|section|article|blockquote)[^>]*>", "\n", txt, flags=re.I)
        txt = html_mod.unescape(re.sub(r"<[^>]+>", " ", txt))
        return txt, urls

    if ext == ".docx":
        lines: list[str] = []
        with zipfile.ZipFile(path, "r") as zf:
            for name in sorted(zf.namelist()):
                if re.match(r"word/(document|footnotes|endnotes)\.xml$", name):
                    root = ET.fromstring(zf.read(name))
                    for p in root.iter():
                        if p.tag.endswith("}p"):
                            ptxt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                            if ptxt.strip():
                                lines.append(ptxt.strip())
                elif name.endswith(".rels") and name.startswith("word/"):
                    rels_txt = zf.read(name).decode("utf-8", errors="ignore")
                    urls.extend(re.findall(r'Target="(https?://[^"]+)"', rels_txt))
        return "\n".join(lines), urls

    if ext == ".hwpx":
        lines = []
        with zipfile.ZipFile(path, "r") as zf:
            for name in sorted(zf.namelist()):
                if re.match(r"Contents/section\d+\.xml$", name):
                    root = ET.fromstring(zf.read(name))
                    for p in root.iter():
                        if p.tag.endswith("}p"):
                            ptxt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                            if ptxt.strip():
                                lines.append(ptxt.strip())
        return "\n".join(lines), urls

    if ext == ".pptx":
        lines = []
        with zipfile.ZipFile(path, "r") as zf:
            for name in sorted(zf.namelist()):
                if re.match(r"ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml$", name):
                    root = ET.fromstring(zf.read(name))
                    for p in root.iter():
                        if p.tag.endswith("}p"):
                            ptxt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                            if ptxt.strip():
                                lines.append(ptxt.strip())
                elif name.endswith(".rels") and name.startswith("ppt/"):
                    rels_txt = zf.read(name).decode("utf-8", errors="ignore")
                    urls.extend(re.findall(r'Target="(https?://[^"]+)"', rels_txt))
        return "\n".join(lines), urls

    return "", urls


# ---------------------------------------------------------------------------
# BibTeX & Reference Section Extraction
# ---------------------------------------------------------------------------

def parse_bibtex_text(bib_text: str, source_file: str) -> list[RefEntry]:
    """Balanced-brace BibTeX parser (handles nested braces, quotes, multi-line fields)."""
    entries: list[RefEntry] = []
    n = len(bib_text)
    i = 0
    idx = 0
    while i < n:
        m = re.search(r"@([A-Za-z]+)\s*([{(])", bib_text[i:])
        if not m:
            break
        etype = m.group(1).lower()
        open_ch = m.group(2)
        close_ch = "}" if open_ch == "{" else ")"
        start = i + m.start()
        body_start = i + m.end()
        # Scan balanced delimiters
        depth = 1
        j = body_start
        while j < n and depth > 0:
            if bib_text[j] == open_ch:
                depth += 1
            elif bib_text[j] == close_ch:
                depth -= 1
            j += 1
        raw_entry = bib_text[start:j]
        i = j
        if etype in {"comment", "preamble", "string"}:
            continue
        inner = bib_text[body_start:j - 1].strip()
        comma = inner.find(",")
        if comma == -1:
            continue
        bib_key = inner[:comma].strip()
        fields_str = inner[comma + 1:]
        fields: dict[str, str] = {}

        # Parse field = value pairs with balanced braces/quotes
        k = 0
        fn = len(fields_str)
        while k < fn:
            fm = re.search(r"([A-Za-z][A-Za-z0-9_-]*)\s*=\s*", fields_str[k:])
            if not fm:
                break
            fname = fm.group(1).lower()
            vpos = k + fm.end()
            while vpos < fn and fields_str[vpos].isspace():
                vpos += 1
            if vpos >= fn:
                break
            val = ""
            if fields_str[vpos] == "{":
                d = 1
                p = vpos + 1
                while p < fn and d > 0:
                    if fields_str[p] == "{":
                        d += 1
                    elif fields_str[p] == "}":
                        d -= 1
                    p += 1
                val = fields_str[vpos + 1:p - 1].strip()
                k = p
            elif fields_str[vpos] == '"':
                p = vpos + 1
                while p < fn:
                    if fields_str[p] == '"' and fields_str[p - 1] != "\\":
                        break
                    p += 1
                val = fields_str[vpos + 1:p].strip()
                k = p + 1
            else:
                p = vpos
                while p < fn and fields_str[p] not in ",\n}":
                    p += 1
                val = fields_str[vpos:p].strip()
                k = p
            fields[fname] = re.sub(r"\s+", " ", val)

        idx += 1
        title = re.sub(r"[{}]", "", fields.get("title", "")).strip()
        authors = re.sub(r"[{}]", "", fields.get("author", "")).strip()
        year_m = re.search(r"\b(\d{4})\b", fields.get("year", ""))
        year = int(year_m.group(1)) if year_m else None
        journal = re.sub(r"[{}]", "", fields.get("journal", "") or fields.get("booktitle", "") or fields.get("publisher", "")).strip()
        doi = clean_doi(fields.get("doi", "")) if fields.get("doi") else ""
        if not doi and fields.get("url"):
            dm = DOI_RE.search(fields["url"])
            if dm:
                doi = clean_doi(dm.group(1))
        pmid = ""
        if fields.get("pmid"):
            pm = re.search(r"\d{5,9}", fields["pmid"])
            if pm:
                pmid = pm.group(0)
        elif fields.get("note"):
            pm = PMID_RE.search(fields["note"])
            if pm:
                pmid = pm.group(1)
        arxiv = ""
        if fields.get("eprint") and ("arxiv" in fields.get("archiveprefix", "").lower() or re.match(r"^\d{4}\.\d{4,5}", fields["eprint"])):
            arxiv = fields["eprint"].strip()
        elif fields.get("arxiv"):
            arxiv = fields["arxiv"].strip()
        elif fields.get("url"):
            am = ARXIV_RE.search(fields["url"])
            if am:
                arxiv = am.group(1)

        missing = [req for req in ("author", "title", "year") if not fields.get(req)]
        has_ph = bool(PLACEHOLDER_RE.search(raw_entry))
        entries.append(RefEntry(
            source_file=source_file,
            entry_id=f"bib:{bib_key or idx}",
            kind="bibtex",
            raw_text=raw_entry[:500],
            bib_key=bib_key,
            title=title,
            authors=authors,
            first_author_surname=extract_surname(authors),
            year=year,
            journal=journal,
            doi=doi,
            pmid=pmid,
            arxiv=arxiv,
            url=clean_url(fields.get("url", "")),
            has_placeholder=has_ph,
            is_regulatory=bool(REGULATORY_HINTS_RE.search(authors + " " + title)) and not (doi or pmid or arxiv),
            missing_bib_fields=missing,
        ))
    return entries


def parse_ref_line_metadata(line: str) -> dict[str, Any]:
    """Heuristically extract author, year, title, DOI, PMID, PMCID, arXiv, URL from one bibliography line."""
    doi_m = DOI_RE.search(line)
    doi = clean_doi(doi_m.group(1)) if doi_m else ""
    pmid_m = PMID_RE.search(line)
    pmid = pmid_m.group(1) if pmid_m else ""
    pmcid_m = PMCID_RE.search(line)
    pmcid = pmcid_m.group(1).upper() if pmcid_m else ""
    arxiv_m = ARXIV_RE.search(line)
    arxiv = arxiv_m.group(1) if arxiv_m else ""
    urls = [clean_url(u) for u in URL_RE.findall(line)]
    non_id_urls = [u for u in urls if "doi.org/" not in u.lower() and "pubmed.ncbi.nlm.nih.gov/" not in u.lower() and "arxiv.org/" not in u.lower()]
    url = non_id_urls[0] if non_id_urls else ""

    # Clean markdown formatting and trailing IDs/URLs for author/title parsing
    clean = re.sub(r"https?://\S+", "", line)
    clean = re.sub(r"(?i)\b(?:doi|pmid|pmcid|arxiv)\s*[:=#]?\s*\S+", "", clean)
    clean = re.sub(r"[\*_`]", "", clean).strip()
    clean = re.sub(r"^(?:\[\d+\]|\(\d+\)|\d+\.|[-*•])\s*", "", clean).strip()

    # Extract year (prefer parenthesized year or standalone 19xx/20xx)
    year = None
    ym_paren = re.search(r"\((\d{4})[a-z]?\)", clean)
    if ym_paren:
        year = int(ym_paren.group(1))
    else:
        years = [int(y) for y in re.findall(r"\b((?:19|20)\d{2})\b", clean)]
        if years:
            year = years[-1] if len(years) <= 2 else years[0]

    # Author & title extraction
    title = ""
    authors = ""
    # 1) Quoted title
    qm = re.search(r'["“]([^"”]{12,})["”]', clean)
    if qm:
        title = qm.group(1).strip(" .,")
        authors = clean[:qm.start()].strip(" .,;(")
    elif ym_paren and ym_paren.start() > 2:
        # APA/Nature-like: "Author et al. (2021). Title here. Journal..."
        authors = clean[:ym_paren.start()].strip(" .,")
        after = clean[ym_paren.end():].strip(" .,:;")
        segs = [s.strip() for s in re.split(r"\.\s+", after) if s.strip()]
        if segs:
            title = segs[0]
    else:
        # Vancouver-like: "Ryu JY, Kim HU, Lee SY. Deep learning improves... Proc Natl Acad Sci. 2018;..."
        segs = [s.strip() for s in re.split(r"\.\s+", clean) if s.strip()]
        if len(segs) >= 2:
            authors = segs[0]
            # Pick longest plausible title segment among segs[1:3]
            cand_segs = [s for s in segs[1:3] if len(s.split()) >= 3 and not re.match(r"^(?:19|20)\d{2}\b", s)]
            title = cand_segs[0] if cand_segs else segs[1]
        elif segs:
            title = segs[0]

    surname = extract_surname(authors)
    return {
        "doi": doi,
        "pmid": pmid,
        "pmcid": pmcid,
        "arxiv": arxiv,
        "url": url,
        "year": year,
        "authors": authors,
        "first_author_surname": surname,
        "title": title,
        "has_placeholder": bool(PLACEHOLDER_RE.search(line)),
        "is_regulatory": bool(REGULATORY_HINTS_RE.search(line)) and not (doi or pmid or arxiv),
    }


def extract_reference_section_entries(text: str, source_file: str) -> tuple[list[RefEntry], set[int]]:
    """Find dedicated References/참고문헌 sections and parse numbered/bulleted entries."""
    lines = text.splitlines()
    entries: list[RefEntry] = []
    ref_nums: set[int] = set()

    in_ref = False
    ref_heading_level = 0
    in_code_fence = False
    cur_item_lines: list[str] = []
    cur_num: int | None = None

    def flush_item() -> None:
        nonlocal cur_item_lines, cur_num
        if not cur_item_lines:
            return
        raw = " ".join(x.strip() for x in cur_item_lines if x.strip()).strip()
        cur_item_lines = []
        rnum = cur_num
        cur_num = None
        if len(raw) < 12:
            return
        meta = parse_ref_line_metadata(raw)
        if rnum is not None:
            ref_nums.add(rnum)
        eid = f"ref[{rnum}]" if rnum is not None else f"ref#{len(entries) + 1}"
        entries.append(RefEntry(
            source_file=source_file,
            entry_id=eid,
            kind="ref_list",
            raw_text=raw[:500],
            ref_num=rnum,
            title=meta["title"],
            authors=meta["authors"],
            first_author_surname=meta["first_author_surname"],
            year=meta["year"],
            doi=meta["doi"],
            pmid=meta["pmid"],
            pmcid=meta["pmcid"],
            arxiv=meta["arxiv"],
            url=meta["url"],
            has_placeholder=meta["has_placeholder"],
            is_regulatory=meta["is_regulatory"],
        ))

    for ln in lines:
        s = ln.strip()
        if s.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        # Check heading start / end
        hm = re.match(r"^(#{1,6})\s+(.+)$", s)
        if hm:
            lvl = len(hm.group(1))
            if REF_HEADING_RE.match(s):
                flush_item()
                in_ref = True
                ref_heading_level = lvl
                continue
            elif in_ref and lvl <= ref_heading_level:
                flush_item()
                in_ref = False
                continue
        elif REF_HEADING_RE.match(s):
            flush_item()
            in_ref = True
            ref_heading_level = 2
            continue
        elif s.startswith("\\begin{thebibliography}"):
            flush_item()
            in_ref = True
            ref_heading_level = 1
            continue
        elif s.startswith("\\end{thebibliography}"):
            flush_item()
            in_ref = False
            continue

        if not in_ref:
            continue

        if not s:
            flush_item()
            continue

        # Skip markdown table separator or non-ref divider lines
        if re.fullmatch(r"[-=*_]{3,}", s):
            flush_item()
            continue

        # Start of a new numbered or bulleted reference item
        nm = re.match(r"^(?:\[(\d+)\]|(\d+)\.|\((\d+)\)|\\bibitem(?:\[[^\]]*\])?\{([^}]+)\})\s+(.+)$", s)
        bm = re.match(r"^[-*•]\s+(.+)$", s)
        if nm:
            flush_item()
            num_str = nm.group(1) or nm.group(2) or nm.group(3)
            cur_num = int(num_str) if num_str else None
            cur_item_lines = [s]
        elif bm:
            flush_item()
            cur_num = None
            cur_item_lines = [s]
        else:
            # Continuation line or unbulleted standalone reference line (e.g., in DOCX/HWPX)
            if cur_item_lines:
                cur_item_lines.append(s)
            elif re.search(r"\b(?:19|20)\d{2}\b", s) or DOI_RE.search(s) or PMID_RE.search(s):
                cur_num = None
                cur_item_lines = [s]
                flush_item()

    flush_item()
    return entries, ref_nums


def extract_all_references(
    target: Path,
    extra_bib: Path | None = None,
    check_urls: bool = False,
) -> tuple[list[RefEntry], list[dict[str, Any]]]:
    """Extract all RefEntries and static structural issues from file or directory."""
    files: list[Path] = []
    if target.is_file():
        files.append(target)
    elif target.is_dir():
        for p in sorted(target.rglob("*")):
            if not p.is_file():
                continue
            if any(part in SKIP_DIR_NAMES for part in p.parts):
                continue
            if p.suffix.lower() in SUPPORTED_EXTS:
                files.append(p)
    if extra_bib and extra_bib.is_file() and extra_bib not in files:
        files.append(extra_bib)

    all_entries: list[RefEntry] = []
    structural_issues: list[dict[str, Any]] = []
    bib_keys_seen: set[str] = set()
    cite_keys_used: list[tuple[str, str]] = []

    for fpath in files:
        rel = str(fpath)
        text, embedded_urls = read_document_text(fpath)
        if not text:
            continue

        seen_ids: set[str] = set()

        # 1. Pure .bib files OR embedded ```bibtex blocks
        if fpath.suffix.lower() == ".bib":
            b_entries = parse_bibtex_text(text, rel)
            for be in b_entries:
                if be.bib_key:
                    bib_keys_seen.add(be.bib_key)
                for idv in (be.doi.lower(), f"pmid:{be.pmid}" if be.pmid else "", f"arxiv:{be.arxiv.lower()}" if be.arxiv else ""):
                    if idv:
                        seen_ids.add(idv)
            all_entries.extend(b_entries)
            continue

        for m in re.finditer(r"```(?:bibtex|bib)\s*\n([\s\S]*?)```", text, re.I):
            b_entries = parse_bibtex_text(m.group(1), rel)
            for be in b_entries:
                if be.bib_key:
                    bib_keys_seen.add(be.bib_key)
                for idv in (be.doi.lower(), f"pmid:{be.pmid}" if be.pmid else "", f"arxiv:{be.arxiv.lower()}" if be.arxiv else ""):
                    if idv:
                        seen_ids.add(idv)
            all_entries.extend(b_entries)

        # 2. Dedicated References / 참고문헌 section
        ref_entries, ref_nums = extract_reference_section_entries(text, rel)
        for re_item in ref_entries:
            for idv in (re_item.doi.lower(), f"pmid:{re_item.pmid}" if re_item.pmid else "", f"arxiv:{re_item.arxiv.lower()}" if re_item.arxiv else ""):
                if idv:
                    seen_ids.add(idv)
        all_entries.extend(ref_entries)

        # 3. Check in-text numbered citations vs numbered References section
        if ref_nums:
            # Strip fenced code blocks and References section itself before scanning inline [N]
            body_text = re.sub(r"```[\s\S]*?```", "", text)
            ref_split = re.split(r"(?m)^#{1,4}\s+(?:\d+\.?\s+)?(?:References?|Bibliography|참고\s*문헌|주요\s*문헌)\b", body_text, maxsplit=1, flags=re.I)
            body_only = ref_split[0]
            cited_nums: set[int] = set()
            # Exclude markdown links `[1](url)` and footnote definitions `[^1]:`
            for cm in re.finditer(r"(?<!\!)\[(\d+(?:\s*[-–,]\s*\d+)*)\](?!\s*\()", body_only):
                chunk = cm.group(1)
                for part in re.split(r"\s*,\s*", chunk):
                    rm = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", part.strip())
                    if rm:
                        a, b = int(rm.group(1)), int(rm.group(2))
                        if 1 <= a <= b <= 500 and (b - a) <= 50:
                            cited_nums.update(range(a, b + 1))
                    elif part.strip().isdigit():
                        v = int(part.strip())
                        if 1 <= v <= 500:
                            cited_nums.add(v)
            dangling = sorted(cited_nums - ref_nums)
            if dangling:
                structural_issues.append({
                    "code": "DANGLING_CITATION",
                    "severity": "HIGH",
                    "file": rel,
                    "detail": f"In-text citation(s) {dangling} do not exist in References list (found {sorted(ref_nums)}).",
                })
            uncited = sorted(ref_nums - cited_nums)
            if cited_nums and uncited:
                structural_issues.append({
                    "code": "UNCITED_REFERENCE",
                    "severity": "WARN",
                    "file": rel,
                    "detail": f"Reference(s) {uncited} appear in References list but are not cited in body text.",
                })

        # Track LaTeX \cite{...} keys
        for cm in re.finditer(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", text):
            for k in cm.group(1).split(","):
                ks = k.strip()
                if ks:
                    cite_keys_used.append((rel, ks))

        # 4. Global inline DOI / PMID / PMCID / arXiv scanner (outside already-parsed bib/ref entries)
        clean_text_no_code = re.sub(r"```(?:bibtex|bib)[\s\S]*?```", "", text, flags=re.I)
        for dm in DOI_RE.finditer(clean_text_no_code):
            doi = clean_doi(dm.group(1))
            if not doi or doi.lower() in seen_ids:
                continue
            seen_ids.add(doi.lower())
            ctx = clean_text_no_code[max(0, dm.start() - 160):min(len(clean_text_no_code), dm.end() + 80)].replace("\n", " ")
            ym = re.search(r"\b((?:19|20)\d{2})\b", ctx)
            all_entries.append(RefEntry(
                source_file=rel,
                entry_id=f"inline:doi:{doi}",
                kind="inline_id",
                raw_text=ctx.strip()[:300],
                year=int(ym.group(1)) if ym else None,
                doi=doi,
            ))

        for pm in PMID_RE.finditer(clean_text_no_code):
            pmid = pm.group(1)
            if f"pmid:{pmid}" in seen_ids:
                continue
            seen_ids.add(f"pmid:{pmid}")
            ctx = clean_text_no_code[max(0, pm.start() - 140):min(len(clean_text_no_code), pm.end() + 60)].replace("\n", " ")
            all_entries.append(RefEntry(
                source_file=rel,
                entry_id=f"inline:pmid:{pmid}",
                kind="inline_id",
                raw_text=ctx.strip()[:300],
                pmid=pmid,
            ))

        for pmc in PMCID_RE.finditer(clean_text_no_code):
            pmcid = pmc.group(1).upper()
            if f"pmcid:{pmcid}" in seen_ids:
                continue
            seen_ids.add(f"pmcid:{pmcid}")
            ctx = clean_text_no_code[max(0, pmc.start() - 120):min(len(clean_text_no_code), pmc.end() + 60)].replace("\n", " ")
            all_entries.append(RefEntry(
                source_file=rel,
                entry_id=f"inline:pmcid:{pmcid}",
                kind="inline_id",
                raw_text=ctx.strip()[:300],
                pmcid=pmcid,
            ))

        for am in ARXIV_RE.finditer(clean_text_no_code):
            aid = am.group(1)
            if f"arxiv:{aid.lower()}" in seen_ids:
                continue
            seen_ids.add(f"arxiv:{aid.lower()}")
            ctx = clean_text_no_code[max(0, am.start() - 140):min(len(clean_text_no_code), am.end() + 60)].replace("\n", " ")
            all_entries.append(RefEntry(
                source_file=rel,
                entry_id=f"inline:arxiv:{aid}",
                kind="inline_id",
                raw_text=ctx.strip()[:300],
                arxiv=aid,
            ))

        # 5. Optional standalone URL extraction
        if check_urls:
            all_urls = [clean_url(u) for u in URL_RE.findall(clean_text_no_code)] + [clean_url(u) for u in embedded_urls]
            seen_urls = {e.url for e in all_entries if e.url}
            for u in all_urls:
                ul = u.lower()
                if not u or u in seen_urls:
                    continue
                if any(dom in ul for dom in ("doi.org/", "pubmed.ncbi.nlm.nih.gov/", "arxiv.org/", "localhost", "127.0.0.1", "example.com", "w3.org/", "schemas.openxmlformats.org", "hancom.co.kr")):
                    continue
                seen_urls.add(u)
                all_entries.append(RefEntry(
                    source_file=rel,
                    entry_id=f"url:{u[:60]}",
                    kind="url",
                    raw_text=u,
                    url=u,
                ))

    # Cross-file BibTeX \cite{key} check
    if bib_keys_seen and cite_keys_used:
        for rel, k in cite_keys_used:
            if k not in bib_keys_seen:
                structural_issues.append({
                    "code": "DANGLING_BIB_KEY",
                    "severity": "HIGH",
                    "file": rel,
                    "detail": f"Citation key `\\cite{{{k}}}` not found in BibTeX entries.",
                })

    # Duplicate DOI / PMID hijack detection across distinct reference entries
    doi_owners: dict[str, list[RefEntry]] = {}
    pmid_owners: dict[str, list[RefEntry]] = {}
    for e in all_entries:
        if e.doi and e.kind in {"bibtex", "ref_list"}:
            doi_owners.setdefault(e.doi.lower(), []).append(e)
        if e.pmid and e.kind in {"bibtex", "ref_list"}:
            pmid_owners.setdefault(e.pmid, []).append(e)

    for doi_l, group in doi_owners.items():
        if len(group) >= 2:
            # Check if titles genuinely differ (same paper in both md + bib is OK!)
            titles = [fold_text(g.title) for g in group if g.title]
            if len(titles) >= 2 and title_similarity(titles[0], titles[1]) < 0.50:
                structural_issues.append({
                    "code": "DUPLICATE_DOI_HIJACK",
                    "severity": "HIGH",
                    "file": group[0].source_file,
                    "detail": f"Identical DOI `{doi_l}` assigned to distinct papers: `{group[0].title[:60]}` vs `{group[1].title[:60]}`.",
                })

    for pmid_v, group in pmid_owners.items():
        if len(group) >= 2:
            titles = [fold_text(g.title) for g in group if g.title]
            if len(titles) >= 2 and title_similarity(titles[0], titles[1]) < 0.50:
                structural_issues.append({
                    "code": "DUPLICATE_PMID_HIJACK",
                    "severity": "HIGH",
                    "file": group[0].source_file,
                    "detail": f"Identical PMID `{pmid_v}` assigned to distinct papers: `{group[0].title[:60]}` vs `{group[1].title[:60]}`.",
                })

    return all_entries, structural_issues


# ---------------------------------------------------------------------------
# HTTP Client Abstraction (Mockable for Unit Tests + Disk Cache)
# ---------------------------------------------------------------------------

class NetworkUnavailableError(RuntimeError):
    """Raised when live verification fails due to DNS/connection/sandbox network block."""


class HttpClient:
    def __init__(self, timeout: float = 12.0, cache_path: Path | None = None):
        self.timeout = timeout
        self.cache_path = cache_path
        self.cache: dict[str, dict[str, Any]] = {}
        if cache_path and cache_path.is_file():
            try:
                self.cache = json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                self.cache = {}

    def save_cache(self) -> None:
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(self, url: str, method: str = "GET", accept: str = "application/json") -> tuple[int, str]:
        cache_key = f"{method}:{url}"
        if cache_key in self.cache:
            c = self.cache[cache_key]
            return int(c["status"]), str(c["body"])

        req = urllib.request.Request(
            url,
            method=method,
            headers={"User-Agent": USER_AGENT, "Accept": accept},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = resp.getcode() or 200
                body = "" if method == "HEAD" else resp.read(250_000).decode("utf-8", errors="ignore")
                self.cache[cache_key] = {"status": status, "body": body}
                return status, body
        except urllib.error.HTTPError as e:
            status = e.code
            body = ""
            try:
                body = e.read(50_000).decode("utf-8", errors="ignore")
            except Exception:
                pass
            if status in (404, 410):
                self.cache[cache_key] = {"status": status, "body": body}
            return status, body
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as e:
            raise NetworkUnavailableError(str(e)) from e


# ---------------------------------------------------------------------------
# Authoritative Database Adapters (Crossref, PubMed, OpenAlex, DataCite, arXiv)
# ---------------------------------------------------------------------------

def _parse_crossref_item(item: dict[str, Any]) -> dict[str, Any]:
    titles = item.get("title") or []
    title = titles[0] if titles else ""
    authors: list[str] = []
    for a in item.get("author") or []:
        fam = a.get("family", "")
        giv = a.get("given", "")
        name = f"{giv} {fam}".strip() if fam else a.get("name", "")
        if name:
            authors.append(name)
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        dp = (item.get(k) or {}).get("date-parts")
        if dp and dp[0] and dp[0][0]:
            year = int(dp[0][0])
            break
    cont = item.get("container-title") or []
    journal = cont[0] if cont else (item.get("institution", [{}])[0].get("name", "") if isinstance(item.get("institution"), list) and item.get("institution") else "")
    doi = item.get("DOI", "")
    is_preprint = (item.get("type") == "posted-content") or bool(PREPRINT_HINTS_RE.search(doi + " " + journal))
    # Retraction check in Crossref
    is_retracted = bool(re.match(r"(?i)^retract(?:ed|ion)\b", title))
    for upd in item.get("update-to") or []:
        if "retract" in str(upd.get("type", "")).lower():
            is_retracted = True
    rel = item.get("relation") or {}
    if "is-retracted-by" in rel:
        is_retracted = True
    return {
        "title": title,
        "authors": authors,
        "year": year,
        "journal": journal,
        "doi": doi,
        "pmid": "",
        "is_preprint": is_preprint,
        "is_retracted": is_retracted,
    }


def _parse_openalex_item(item: dict[str, Any]) -> dict[str, Any]:
    title = item.get("display_name") or item.get("title") or ""
    authors = [
        (a.get("author") or {}).get("display_name", "")
        for a in (item.get("authorships") or [])
        if (a.get("author") or {}).get("display_name")
    ]
    year = item.get("publication_year")
    loc = item.get("primary_location") or {}
    src = loc.get("source") or {}
    journal = src.get("display_name", "")
    doi_raw = item.get("doi") or ""
    doi = clean_doi(doi_raw) if doi_raw else ""
    ids = item.get("ids") or {}
    pmid_raw = ids.get("pmid") or ""
    pm = re.search(r"(\d{5,9})", pmid_raw)
    pmid = pm.group(1) if pm else ""
    is_preprint = (item.get("type") == "preprint") or bool(PREPRINT_HINTS_RE.search(doi + " " + journal))
    is_retracted = bool(item.get("is_retracted"))
    return {
        "title": title,
        "authors": authors,
        "year": int(year) if year else None,
        "journal": journal,
        "doi": doi,
        "pmid": pmid,
        "is_preprint": is_preprint,
        "is_retracted": is_retracted,
    }


def lookup_doi(doi: str, client: HttpClient) -> tuple[str, dict[str, Any] | None]:
    """Lookup DOI via Crossref -> DataCite -> OpenAlex."""
    enc = urllib.parse.quote(doi, safe="")
    net_errs: list[str] = []

    # 1. Crossref
    try:
        st, body = client.get(f"https://api.crossref.org/works/{enc}")
        if st == 200 and body:
            data = json.loads(body)
            msg = data.get("message")
            if isinstance(msg, dict):
                meta = _parse_crossref_item(msg)
                # Also check OpenAlex retraction flag quickly if possible? Keep fast; Crossref covers update-to/relation
                return "crossref", meta
    except NetworkUnavailableError as e:
        net_errs.append(f"crossref:{e}")
    except Exception:
        pass

    # 2. DataCite (Zenodo, Figshare, Dryad, OECD, software DOIs)
    try:
        st, body = client.get(f"https://api.datacite.org/dois/{enc}")
        if st == 200 and body:
            data = json.loads(body).get("data", {})
            attrs = data.get("attributes", {})
            titles = attrs.get("titles") or []
            title = titles[0].get("title", "") if titles else ""
            authors = [c.get("name", "") for c in (attrs.get("creators") or []) if c.get("name")]
            year = attrs.get("publicationYear")
            journal = attrs.get("publisher", "")
            return "datacite", {
                "title": title,
                "authors": authors,
                "year": int(year) if year else None,
                "journal": journal,
                "doi": attrs.get("doi", doi),
                "pmid": "",
                "is_preprint": "preprint" in str(attrs.get("types", {})).lower(),
                "is_retracted": False,
            }
    except NetworkUnavailableError as e:
        net_errs.append(f"datacite:{e}")
    except Exception:
        pass

    # 3. OpenAlex fallback
    try:
        st, body = client.get(f"https://api.openalex.org/works/https://doi.org/{enc}")
        if st == 200 and body:
            data = json.loads(body)
            if data.get("id"):
                return "openalex", _parse_openalex_item(data)
    except NetworkUnavailableError as e:
        net_errs.append(f"openalex:{e}")
    except Exception:
        pass

    if len(net_errs) == 3:
        raise NetworkUnavailableError("; ".join(net_errs))
    return "crossref", None


def lookup_pmid(pmid: str, client: HttpClient) -> tuple[str, dict[str, Any] | None]:
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={urllib.parse.quote(pmid)}&retmode=json"
    st, body = client.get(url)
    if st != 200 or not body:
        return "pubmed", None
    data = json.loads(body)
    rec = (data.get("result") or {}).get(pmid)
    if not isinstance(rec, dict) or rec.get("error") or not rec.get("title"):
        return "pubmed", None
    authors = [a.get("name", "") for a in (rec.get("authors") or []) if a.get("name")]
    ym = re.search(r"\b((?:19|20)\d{2})\b", str(rec.get("pubdate", "")))
    doi = ""
    for aid in rec.get("articleids") or []:
        if aid.get("idtype") == "doi" and aid.get("value"):
            doi = clean_doi(aid["value"])
            break
    pubtypes = [str(p).lower() for p in (rec.get("pubtype") or [])]
    is_retracted = any("retract" in pt for pt in pubtypes)
    journal = rec.get("fulljournalname") or rec.get("source") or ""
    is_preprint = bool(PREPRINT_HINTS_RE.search(journal + " " + doi))
    return "pubmed", {
        "title": rec.get("title", "").rstrip("."),
        "authors": authors,
        "year": int(ym.group(1)) if ym else None,
        "journal": journal,
        "doi": doi,
        "pmid": pmid,
        "is_preprint": is_preprint,
        "is_retracted": is_retracted,
    }


def lookup_pmcid(pmcid: str, client: HttpClient) -> tuple[str, dict[str, Any] | None]:
    url = f"https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?ids={urllib.parse.quote(pmcid)}&format=json&tool=csbl_ref_check&email=csbl@ssu.ac.kr"
    st, body = client.get(url)
    if st != 200 or not body:
        return "pmc", None
    data = json.loads(body)
    recs = data.get("records") or []
    if not recs or recs[0].get("status") == "error":
        return "pmc", None
    r0 = recs[0]
    if r0.get("pmid"):
        return lookup_pmid(str(r0["pmid"]), client)
    if r0.get("doi"):
        return lookup_doi(clean_doi(str(r0["doi"])), client)
    return "pmc", None


def lookup_arxiv(arxiv_id: str, client: HttpClient) -> tuple[str, dict[str, Any] | None]:
    url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(arxiv_id)}"
    st, body = client.get(url, accept="application/atom+xml")
    if st != 200 or not body:
        return "arxiv", None
    root = ET.fromstring(body)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entries = root.findall("a:entry", ns)
    if not entries:
        return "arxiv", None
    ent = entries[0]
    title_el = ent.find("a:title", ns)
    title = re.sub(r"\s+", " ", (title_el.text or "")).strip() if title_el is not None else ""
    if not title or title.lower() == "error":
        return "arxiv", None
    authors = [
        (a.find("a:name", ns).text or "").strip()
        for a in ent.findall("a:author", ns)
        if a.find("a:name", ns) is not None and (a.find("a:name", ns).text or "").strip()
    ]
    pub_el = ent.find("a:published", ns)
    ym = re.search(r"^(\d{4})", (pub_el.text or "")) if pub_el is not None else None
    base_arxiv = re.sub(r"v\d+$", "", arxiv_id)
    return "arxiv", {
        "title": title,
        "authors": authors,
        "year": int(ym.group(1)) if ym else None,
        "journal": "arXiv",
        "doi": f"10.48550/arXiv.{base_arxiv}",
        "pmid": "",
        "is_preprint": True,
        "is_retracted": False,
    }


def search_freetext(entry: RefEntry, client: HttpClient) -> tuple[str, dict[str, Any] | None, float]:
    """Search Crossref and OpenAlex for a free-text reference lacking DOI/PMID/arXiv."""
    q_parts = [p for p in (entry.title, entry.first_author_surname, str(entry.year) if entry.year else "") if p]
    query = " ".join(q_parts).strip() or entry.raw_text[:180]
    enc_q = urllib.parse.quote(query)
    candidates: list[tuple[str, dict[str, Any]]] = []
    net_errs: list[str] = []

    # 1. Crossref bibliographic search
    try:
        st, body = client.get(f"https://api.crossref.org/works?query.bibliographic={enc_q}&rows=5")
        if st == 200 and body:
            for item in (json.loads(body).get("message") or {}).get("items") or []:
                candidates.append(("crossref", _parse_crossref_item(item)))
    except NetworkUnavailableError as e:
        net_errs.append(f"crossref:{e}")
    except Exception:
        pass

    # 2. OpenAlex search (especially helpful if Crossref missed CS/preprints)
    try:
        search_q = urllib.parse.quote((entry.title or entry.raw_text[:160]).strip())
        st, body = client.get(f"https://api.openalex.org/works?search={search_q}&per-page=5")
        if st == 200 and body:
            for item in json.loads(body).get("results") or []:
                candidates.append(("openalex", _parse_openalex_item(item)))
    except NetworkUnavailableError as e:
        net_errs.append(f"openalex:{e}")
    except Exception:
        pass

    if len(net_errs) == 2:
        raise NetworkUnavailableError("; ".join(net_errs))

    best_src, best_meta, best_score = "crossref", None, -1.0
    cmp_title = entry.title if len(title_tokens(entry.title)) >= 3 else entry.raw_text
    for src, meta in candidates:
        tsim = title_similarity(cmp_title, meta["title"])
        a_ok = author_matches(entry.first_author_surname, meta["authors"])
        y_ok = True if (entry.year is None or meta["year"] is None) else (abs(entry.year - meta["year"]) <= 1)
        score = tsim + (0.15 if (entry.first_author_surname and a_ok) else 0.0) + (0.10 if (entry.year and y_ok) else 0.0)
        if score > best_score:
            best_src, best_meta, best_score = src, meta, score

    if best_meta is None:
        return "crossref", None, 0.0
    tsim_best = title_similarity(cmp_title, best_meta["title"])
    return best_src, best_meta, tsim_best


def check_url_http(url: str, client: HttpClient) -> tuple[str, str, str]:
    """Return (status, severity, detail) for an HTTP(S) URL."""
    try:
        st, _ = client.get(url, method="HEAD", accept="*/*")
        if st in (405, 403, 400):
            # Some servers reject HEAD; retry lightweight GET
            st, _ = client.get(url, method="GET", accept="text/html,*/*")
        if 200 <= st < 400:
            return "VERIFIED", "OK", f"HTTP {st}"
        if st in (401, 403, 429):
            return "ACCESS_RESTRICTED", "WARN", f"HTTP {st} (bot/paywall restriction; verify manually in browser)"
        return "DEAD_URL", "HIGH", f"HTTP {st} (broken or removed URL)"
    except NetworkUnavailableError as e:
        return "NETWORK_UNAVAILABLE", "INCOMPLETE", f"Network unreachable: {e}"


# ---------------------------------------------------------------------------
# Entry-Level Verification + Anti-DOI-Hijacking Cross-Check
# ---------------------------------------------------------------------------

def static_check_entry(entry: RefEntry, strict: bool) -> VerificationResult | None:
    """Return immediate failure/warning if entry fails deterministic offline checks."""
    summary = f"{entry.first_author_surname or '?'} ({entry.year or '?'}) {entry.title[:70] or entry.raw_text[:70]}".strip()

    # 1. Impossible year
    if entry.year is not None and (entry.year > CURRENT_YEAR + 1 or entry.year < 1800):
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="FORMAT_ERROR", severity="HIGH", method="static",
            identifier=entry.doi or entry.pmid or entry.arxiv or entry.entry_id,
            cited_summary=summary,
            detail=f"Impossible publication year `{entry.year}` (valid range: 1800..{CURRENT_YEAR + 1}).",
        )

    # 2. Fake / placeholder DOI
    if entry.doi:
        dl = entry.doi.lower()
        if (
            any(dl.startswith(pref) for pref in FAKE_DOI_PREFIXES)
            or any(tok in dl for tok in FAKE_ID_TOKENS)
            or "/" not in dl
            or len(dl.split("/", 1)[1]) < 2
        ):
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status="FORMAT_ERROR", severity="HIGH", method="static",
                identifier=entry.doi, cited_summary=summary,
                detail=f"Fake or malformed DOI `{entry.doi}`.",
            )

    # 3. Fake placeholder PMID
    if entry.pmid and (entry.pmid in {"123456", "1234567", "12345678", "000000", "00000000", "99999999"}):
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="FORMAT_ERROR", severity="HIGH", method="static",
            identifier=f"PMID:{entry.pmid}", cited_summary=summary,
            detail=f"Placeholder/dummy PMID `{entry.pmid}`.",
        )

    # 4. Missing mandatory BibTeX fields
    if entry.kind == "bibtex" and entry.missing_bib_fields:
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="FORMAT_ERROR", severity="HIGH" if strict else "WARN", method="static",
            identifier=entry.doi or entry.bib_key, cited_summary=summary,
            detail=f"BibTeX entry `@{entry.bib_key}` missing mandatory field(s): {', '.join(entry.missing_bib_fields)}.",
        )

    # 5. Unresolved placeholder marker ([DOI 확인 필요], [VERIFY], TBD)
    if entry.has_placeholder and not (entry.doi or entry.pmid or entry.arxiv):
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="NEEDS_VERIFICATION", severity="HIGH" if strict else "WARN", method="static",
            identifier=entry.entry_id, cited_summary=summary,
            detail="Reference explicitly marked as unverified/placeholder; resolve before final submission.",
        )

    return None


def cross_check_metadata(entry: RefEntry, meta: dict[str, Any], method: str, identifier: str) -> VerificationResult:
    """Verify resolved canonical metadata matches cited author, year, and title (Anti-DOI-Hijack)."""
    summary = f"{entry.first_author_surname or '?'} ({entry.year or '?'}) {entry.title[:70] or entry.raw_text[:70]}".strip()
    mismatches: list[str] = []

    if meta.get("is_retracted"):
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="RETRACTED", severity="HIGH", method=method, identifier=identifier,
            cited_summary=summary,
            canonical_title=meta["title"], canonical_authors=meta["authors"][:5],
            canonical_year=meta["year"], canonical_journal=meta["journal"],
            canonical_doi=meta["doi"], canonical_pmid=meta["pmid"],
            is_preprint=bool(meta.get("is_preprint")), is_retracted=True,
            detail=f"RETRACTED publication! Canonical: `{meta['title'][:80]}` ({meta['year']}).",
        )

    # Check first-author surname mismatch (when explicitly extracted from bibtex or ref_list)
    if entry.kind in {"bibtex", "ref_list"} and entry.first_author_surname and meta["authors"]:
        if not author_matches(entry.first_author_surname, meta["authors"]):
            mismatches.append(f"author mismatch (cited `{entry.first_author_surname}` vs canonical `{meta['authors'][0]}`)")

    # Check publication year mismatch (> 1 year tolerance for ePub/preprint)
    if entry.year and meta["year"] and abs(entry.year - meta["year"]) > 1:
        mismatches.append(f"year mismatch (cited `{entry.year}` vs canonical `{meta['year']}`)")

    # Check title similarity (when entry has a clear title >= 4 informative tokens)
    if entry.kind in {"bibtex", "ref_list"} and len(title_tokens(entry.title)) >= 4 and meta["title"]:
        tsim = title_similarity(entry.title, meta["title"])
        if tsim < 0.45:
            mismatches.append(f"title mismatch (sim={tsim:.2f}; cited `{entry.title[:55]}` vs canonical `{meta['title'][:55]}`)")

    if mismatches:
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="METADATA_MISMATCH", severity="HIGH", method=method, identifier=identifier,
            cited_summary=summary,
            canonical_title=meta["title"], canonical_authors=meta["authors"][:5],
            canonical_year=meta["year"], canonical_journal=meta["journal"],
            canonical_doi=meta["doi"], canonical_pmid=meta["pmid"],
            is_preprint=bool(meta.get("is_preprint")),
            detail="Possible DOI/PMID hijack or citation error: " + "; ".join(mismatches),
        )

    detail = f"Verified via {method}: `{meta['title'][:75]}` ({meta['year'] or '?'}, {meta['journal'][:40] or 'N/A'})"
    if meta.get("is_preprint"):
        detail += " [Preprint]"
    return VerificationResult(
        entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
        status="VERIFIED", severity="OK", method=method, identifier=identifier,
        cited_summary=summary,
        canonical_title=meta["title"], canonical_authors=meta["authors"][:5],
        canonical_year=meta["year"], canonical_journal=meta["journal"],
        canonical_doi=meta["doi"], canonical_pmid=meta["pmid"],
        is_preprint=bool(meta.get("is_preprint")),
        detail=detail,
    )


def verify_single_entry(entry: RefEntry, client: HttpClient, offline: bool, strict: bool) -> VerificationResult:
    summary = f"{entry.first_author_surname or '?'} ({entry.year or '?'}) {entry.title[:70] or entry.raw_text[:70]}".strip()

    # Step 1: Deterministic offline checks always run first
    st_res = static_check_entry(entry, strict=strict)
    if st_res is not None:
        return st_res

    if offline:
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="SKIPPED_OFFLINE", severity="INFO", method="static",
            identifier=entry.doi or entry.pmid or entry.arxiv or entry.url or entry.entry_id,
            cited_summary=summary,
            detail="Static checks passed (live database check skipped via --offline).",
        )

    # Step 2: Live authoritative verification by priority: DOI -> PMID -> PMCID -> arXiv -> Free-Text -> URL
    try:
        if entry.doi:
            src, meta = lookup_doi(entry.doi, client)
            if meta is None:
                return VerificationResult(
                    entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                    status="NOT_FOUND", severity="HIGH", method=src, identifier=entry.doi,
                    cited_summary=summary,
                    detail=f"DOI `{entry.doi}` does NOT exist in Crossref, DataCite, or OpenAlex.",
                )
            return cross_check_metadata(entry, meta, src, entry.doi)

        if entry.pmid:
            src, meta = lookup_pmid(entry.pmid, client)
            if meta is None:
                return VerificationResult(
                    entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                    status="NOT_FOUND", severity="HIGH", method=src, identifier=f"PMID:{entry.pmid}",
                    cited_summary=summary,
                    detail=f"PMID `{entry.pmid}` does NOT exist in NCBI PubMed.",
                )
            return cross_check_metadata(entry, meta, src, f"PMID:{entry.pmid}")

        if entry.pmcid:
            src, meta = lookup_pmcid(entry.pmcid, client)
            if meta is None:
                return VerificationResult(
                    entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                    status="NOT_FOUND", severity="HIGH", method=src, identifier=entry.pmcid,
                    cited_summary=summary,
                    detail=f"PMCID `{entry.pmcid}` does NOT exist in PubMed Central.",
                )
            return cross_check_metadata(entry, meta, src, entry.pmcid)

        if entry.arxiv:
            src, meta = lookup_arxiv(entry.arxiv, client)
            if meta is None:
                return VerificationResult(
                    entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                    status="NOT_FOUND", severity="HIGH", method=src, identifier=f"arXiv:{entry.arxiv}",
                    cited_summary=summary,
                    detail=f"arXiv ID `{entry.arxiv}` does NOT exist in arXiv API.",
                )
            return cross_check_metadata(entry, meta, src, f"arXiv:{entry.arxiv}")

        if entry.kind == "url" and entry.url:
            st, sev, det = check_url_http(entry.url, client)
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status=st, severity=sev, method="http", identifier=entry.url,
                cited_summary=entry.url[:80], detail=det,
            )

        # Regulatory/agency entry without DOI/PMID
        if entry.is_regulatory:
            if entry.url:
                st, sev, det = check_url_http(entry.url, client)
                return VerificationResult(
                    entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                    status=st, severity=sev, method="http", identifier=entry.url,
                    cited_summary=summary, detail=f"Regulatory/agency URL check: {det}",
                )
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status="REGULATORY_UNLINKED", severity="WARN" if strict else "INFO", method="static",
                identifier=entry.entry_id, cited_summary=summary,
                detail="Regulatory/agency reference without DOI or URL; verify official document number/date via primary agency site.",
            )

        # Free-text academic reference without DOI/PMID/arXiv -> title+author+year bibliographic search
        src, meta, tsim = search_freetext(entry, client)
        if meta is None:
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status="NOT_FOUND", severity="HIGH", method=src, identifier=entry.entry_id,
                cited_summary=summary,
                detail="No matching publication found in Crossref or OpenAlex (likely fabricated or severely mistitled).",
            )
        a_ok = author_matches(entry.first_author_surname, meta["authors"])
        y_ok = True if (entry.year is None or meta["year"] is None) else (abs(entry.year - meta["year"]) <= 1)
        if (tsim >= 0.65 and a_ok and y_ok) or (tsim >= 0.82 and (a_ok or y_ok)) or (tsim >= 0.90):
            sug = f" | Suggested DOI: {meta['doi']}" if meta.get("doi") else ""
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status="VERIFIED", severity="OK", method=f"{src}_search",
                identifier=meta.get("doi") or entry.entry_id,
                cited_summary=summary,
                canonical_title=meta["title"], canonical_authors=meta["authors"][:5],
                canonical_year=meta["year"], canonical_journal=meta["journal"],
                canonical_doi=meta["doi"], canonical_pmid=meta["pmid"],
                is_preprint=bool(meta.get("is_preprint")),
                is_retracted=bool(meta.get("is_retracted")),
                detail=f"Matched by bibliographic search (sim={tsim:.2f}){sug}",
            )
        if tsim >= 0.68 and (not a_ok or not y_ok):
            return VerificationResult(
                entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
                status="METADATA_MISMATCH", severity="HIGH", method=f"{src}_search",
                identifier=entry.entry_id, cited_summary=summary,
                canonical_title=meta["title"], canonical_authors=meta["authors"][:5],
                canonical_year=meta["year"], canonical_journal=meta["journal"],
                canonical_doi=meta["doi"],
                detail=f"Closest real paper `{meta['title'][:60]}` ({meta['authors'][0] if meta['authors'] else '?'}, {meta['year']}) disagrees on author/year (sim={tsim:.2f}).",
            )
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="NOT_FOUND", severity="HIGH", method=f"{src}_search", identifier=entry.entry_id,
            cited_summary=summary,
            detail=f"No reliable match in Crossref/OpenAlex (best title sim={tsim:.2f}: `{meta['title'][:60]}`).",
        )
    except NetworkUnavailableError as e:
        return VerificationResult(
            entry_id=entry.entry_id, source_file=entry.source_file, kind=entry.kind,
            status="NETWORK_UNAVAILABLE", severity="INCOMPLETE", method="network",
            identifier=entry.doi or entry.pmid or entry.arxiv or entry.url or entry.entry_id,
            cited_summary=summary,
            detail=f"Live API unreachable (sandbox/offline): {e}. Re-run with network access before finalizing!",
        )


def verify_references(
    target: Path,
    extra_bib: Path | None = None,
    check_urls: bool = False,
    offline: bool = False,
    strict: bool = False,
    client: HttpClient | None = None,
    max_workers: int = 4,
) -> dict[str, Any]:
    entries, structural_issues = extract_all_references(target, extra_bib=extra_bib, check_urls=check_urls)
    http = client or HttpClient()

    results: list[VerificationResult] = []
    if entries:
        if offline or max_workers <= 1:
            results = [verify_single_entry(e, http, offline=offline, strict=strict) for e in entries]
        else:
            with cf.ThreadPoolExecutor(max_workers=min(max_workers, len(entries))) as ex:
                results = list(ex.map(lambda e: verify_single_entry(e, http, offline=offline, strict=strict), entries))

    http.save_cache()

    high_count = sum(1 for r in results if r.severity == "HIGH") + sum(1 for s in structural_issues if s["severity"] == "HIGH")
    warn_count = sum(1 for r in results if r.severity == "WARN") + sum(1 for s in structural_issues if s["severity"] == "WARN")
    incomplete_count = sum(1 for r in results if r.severity == "INCOMPLETE")
    verified_count = sum(1 for r in results if r.status == "VERIFIED")

    if high_count > 0:
        verdict = "FAIL"
        exit_code = 1
    elif incomplete_count > 0:
        verdict = "INCOMPLETE"
        exit_code = 2
    else:
        verdict = "PASS"
        exit_code = 0

    return {
        "target": str(target),
        "mode": "offline" if offline else "live",
        "verdict": verdict,
        "exit_code": exit_code,
        "summary": {
            "total_references": len(entries),
            "verified": verified_count,
            "high_defects": high_count,
            "warnings": warn_count,
            "incomplete_network": incomplete_count,
            "structural_issues": len(structural_issues),
        },
        "structural_issues": structural_issues,
        "results": [asdict(r) for r in results],
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Reference Existence & Citation Integrity Report",
        "",
        f"- **Target**: `{report['target']}`",
        f"- **Mode**: `{report['mode']}` | **Verdict**: **`{report['verdict']}`**",
        f"- **Counts**: Total `{s['total_references']}` · Verified `{s['verified']}` · HIGH Defects `{s['high_defects']}` · Warnings `{s['warnings']}` · Network Incomplete `{s['incomplete_network']}`",
        "",
    ]
    if report["structural_issues"]:
        lines.append("## Structural Citation Issues")
        lines.append("| Severity | Code | File | Detail |")
        lines.append("|---|---|---|---|")
        for si in report["structural_issues"]:
            lines.append(f"| {si['severity']} | `{si['code']}` | `{si['file']}` | {si['detail']} |")
        lines.append("")

    if report["results"]:
        lines.append("## Reference Verification Matrix")
        lines.append("| Entry | Status | Severity | Source | Identifier | Detail |")
        lines.append("|---|---|---|---|---|---|")
        for r in report["results"]:
            det = r["detail"].replace("|", "\\|")
            lines.append(f"| `{r['entry_id']}` | `{r['status']}` | {r['severity']} | {r['method']} | `{r['identifier'][:45]}` | {det} |")
        lines.append("")
    else:
        lines.append("No references, DOIs, PMIDs, arXiv IDs, or BibTeX entries detected in target.\n")

    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify real existence & metadata fidelity of references (Crossref, PubMed, OpenAlex, DataCite, arXiv).")
    ap.add_argument("target", help="Document (.md/.bib/.tex/.html/.docx/.hwpx/.pptx) or directory")
    ap.add_argument("--bib", default="", help="Optional companion .bib file")
    ap.add_argument("--check-urls", action="store_true", help="Also verify HTTP reachability of non-DOI URLs")
    ap.add_argument("--offline", action="store_true", help="Run static/format/placeholder/citation-orphan checks only (skip network APIs)")
    ap.add_argument("--strict", action="store_true", help="Treat unresolved placeholders & unlinked regulatory refs as errors/warnings")
    ap.add_argument("--cache", default="", help="Optional JSON cache path for API responses")
    ap.add_argument("--report-md", default="", help="Write Markdown verification report to this path")
    ap.add_argument("--workers", type=int, default=4, help="Parallel lookup workers (default: 4)")
    ap.add_argument("--timeout", type=float, default=12.0, help="HTTP timeout seconds (default: 12)")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"ERROR: Target not found: {target}", file=sys.stderr)
        return 1
    extra_bib = Path(args.bib) if args.bib else None
    cache_p = Path(args.cache) if args.cache else None
    client = HttpClient(timeout=args.timeout, cache_path=cache_p)

    report = verify_references(
        target,
        extra_bib=extra_bib,
        check_urls=args.check_urls,
        offline=args.offline,
        strict=args.strict,
        client=client,
        max_workers=args.workers,
    )

    if args.report_md:
        rp = Path(args.report_md)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(render_markdown_report(report), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        print(f"=== CSBL Reference Existence Verifier ({report['mode']}) ===")
        print(f"  Target     : {report['target']}")
        print(f"  References : {s['total_references']} total | {s['verified']} verified | {s['high_defects']} HIGH | {s['warnings']} WARN | {s['incomplete_network']} network-incomplete")
        print(f"  Verdict    : {report['verdict']}")
        for si in report["structural_issues"]:
            print(f"  [{si['severity']:4s}] {si['code']}: {si['detail']}")
        for r in report["results"]:
            if r["severity"] != "OK":
                print(f"  [{r['severity']:10s}] {r['entry_id']} ({r['status']}): {r['detail']}")
        if args.report_md:
            print(f"  Report MD  : {args.report_md}")

    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
