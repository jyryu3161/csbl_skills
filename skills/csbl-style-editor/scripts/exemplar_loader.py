#!/usr/bin/env python3
"""
Single Source of Truth (SSOT) exemplar loader for `csbl-style-editor` (CSBL style 교정; R16 + Balanced Corpus v3).

Features:
  1. Lineage-Priority & Paper-Diversity Sampling:
     - Prioritizes Core 5-Professor Lineage (`core_5prof`: Sang Yup Lee, Hyun Uk Kim, Jae Yong Ryu,
       Dongsoo Yang, Kyeong Rok Choi) first, then aligned Tier-1 venues (`aligned_tier1`) to guarantee
       balanced coverage across all 4 genre tracks (`ML_AI`, `Metabolic_Modeling`,
       `Metabolic_Engineering`, `Review`) and all 8 granular sections (`abstract`, `introduction`,
       `results`, `discussion`, `conclusion`, `methods`, `figure_legends`, `table_captions`).
     - Enforces multi-paper diversity (pass 1 picks at most 1 exemplar per `doc_id`) so prompts
       never over-fit to a single paper.
  2. Review-Track Full-Body JATS XML Fallback (R16):
     - Whenever `genre_track == "Review"` has fewer than `k` section exemplars in JSON, mines
       full-body thematic `<sec>` paragraphs from `<corpus_dir>/xml_pmc/` (indexed via
       `manifest_master.csv`, prioritizing senior-author Review papers).
  3. Automatic `.env` / Bundled Fallback:
     - Falls back to `$CSBL_PAPER_CORPUS_DIR/exemplar_bank` when `exemplar_dir` is empty, and to
       bundled `references/*.md` profiles when no local full-text corpus is installed.
"""
from __future__ import annotations

import csv
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent.parent
SECTIONS_8 = (
    "abstract", "introduction", "results", "discussion",
    "conclusion", "methods", "figure_legends", "table_captions",
)


def _mine_review_xml_paragraphs(corpus_root: Path, section: str, limit: int = 8) -> list[str]:
    """Extract full-body thematic paragraphs from Review JATS XML files in <corpus_root>/xml_pmc/."""
    xml_dir = corpus_root / "xml_pmc"
    if not xml_dir.is_dir():
        return []

    review_docs: list[tuple[int, str, str]] = []
    manifest = corpus_root / "manifest_master.csv"
    if manifest.is_file():
        try:
            with manifest.open(encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    gtrack = (row.get("genre_track") or row.get("type") or "").strip().lower()
                    if "review" not in gtrack:
                        continue
                    doc_id = (row.get("doc_id") or "").strip()
                    if not doc_id:
                        continue
                    profs = (row.get("professors") or "").strip()
                    journal = (row.get("journal") or "").strip()
                    year = (row.get("year") or "").strip()
                    tier = (row.get("journal_tier") or "").strip()
                    prio = 0 if ("Tier1" in tier and any(p in profs for p in ("SangYupLee", "HyunUkKim", "JaeYongRyu", "DongsooYang", "KyeongRokChoi"))) else 1
                    review_docs.append((prio, doc_id, f"Review/XML | {journal} {year}".strip()))
        except Exception:
            review_docs = []

    xml_files: list[tuple[Path, str]] = []
    if review_docs:
        review_docs.sort(key=lambda x: x[0])
        for _, doc_id, label in review_docs:
            for m in sorted(xml_dir.glob(f"{doc_id}*.xml")):
                xml_files.append((m, label))
    else:
        for m in sorted(xml_dir.glob("*.xml")):
            xml_files.append((m, f"Review/XML | {m.stem}"))

    sec_l = section.lower()
    out: list[str] = []
    seen: set[str] = set()
    for xp, label in xml_files:
        if len(out) >= limit:
            break
        try:
            root = ET.parse(xp).getroot()
        except Exception:
            continue
        if sec_l == "abstract":
            nodes = root.findall(".//front//abstract//p")
        else:
            nodes = []
            for sec in root.findall(".//body//sec"):
                title_el = sec.find("title")
                heading = "".join(title_el.itertext()).strip().lower() if title_el is not None else ""
                if sec_l == "introduction" and not any(w in heading for w in ("intro", "background")):
                    continue
                if sec_l == "conclusion" and not any(w in heading for w in ("conclu", "outlook", "perspect", "future", "challeng")):
                    continue
                if sec_l in ("discussion", "results", "body") and any(w in heading for w in ("additional file", "supplementary", "acknowledg", "funding")):
                    continue
                nodes.extend(sec.findall("p"))
            if not nodes:
                nodes = root.findall(".//body//p")

        added_from_doc = 0
        for p in nodes:
            txt = re.sub(r"\s+", " ", "".join(p.itertext())).strip()
            wc = len(txt.split())
            if not (65 <= wc <= 240) or txt in seen:
                continue
            seen.add(txt)
            out.append(f"[{label}] {txt[:900]}")
            added_from_doc += 1
            if len(out) >= limit or added_from_doc >= 2:
                break
    return out


def _rank_exemplar_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order exemplars with Core-5-Prof lineage first, then Tier 1, lossless XML, and newest year."""
    def sort_key(it: dict[str, Any]) -> tuple[int, int, int, int]:
        lin = (it.get("lineage") or "").lower()
        profs = it.get("professors") or []
        is_core = 0 if (lin == "core_5prof" or any(p in ("SangYupLee", "HyunUkKim", "JaeYongRyu", "DongsooYang", "KyeongRokChoi") for p in profs)) else 1
        jtier = int(it.get("journal_tier") or 2)
        is_xml = 0 if it.get("parse_source") == "europepmc_jats_xml" else 1
        year = -int(it.get("year") or 0)
        return (is_core, is_xml, jtier, year)

    return sorted(items, key=sort_key)


def _select_diverse(
    items: list[dict[str, Any]],
    track_label: str,
    limit: int,
    seen_txt: set[str],
    seen_docs: set[str],
) -> list[str]:
    """Pick up to `limit` exemplars favoring unique papers (1 per doc_id on pass 1)."""
    ranked = _rank_exemplar_items(items)
    out: list[str] = []

    # Pass 1: strictly 1 exemplar per distinct paper (doc_id)
    for item in ranked:
        if len(out) >= limit:
            return out
        txt = (item.get("text") or "").strip()
        if not txt or txt in seen_txt:
            continue
        did = str(item.get("doc_id") or "")
        if did and did in seen_docs:
            continue
        seen_txt.add(txt)
        if did:
            seen_docs.add(did)
        lin_tag = "Core" if (item.get("lineage") == "core_5prof" or item.get("professors")) else "Tier1"
        out.append(f"[{track_label}/{lin_tag} | {item.get('journal', '')} {item.get('year', '')}] {txt}")

    # Pass 2: allow additional paragraphs from same papers only if distinct-paper pool < limit
    for item in ranked:
        if len(out) >= limit:
            return out
        txt = (item.get("text") or "").strip()
        if not txt or txt in seen_txt:
            continue
        seen_txt.add(txt)
        lin_tag = "Core" if (item.get("lineage") == "core_5prof" or item.get("professors")) else "Tier1"
        out.append(f"[{track_label}/{lin_tag} | {item.get('journal', '')} {item.get('year', '')}] {txt}")

    return out


def load_exemplars(exemplar_dir: str | Path | None, genre_track: str, section: str, k: int = 8) -> list[str]:
    """Load k balanced, lineage-prioritized, multi-paper-diverse exemplars for (genre_track, section)."""
    if exemplar_dir:
        ebank = Path(exemplar_dir)
    else:
        env_dir = os.environ.get("CSBL_PAPER_CORPUS_DIR", "").strip()
        ebank = (Path(env_dir) / "exemplar_bank") if env_dir else Path("__none__")

    if genre_track == "Hybrid_ML_GEM":
        tracks = ["ML_AI", "Metabolic_Modeling", "Metabolic_Engineering"]
    elif genre_track == "Review":
        tracks = ["Review"]
    else:
        tracks = [genre_track, "Metabolic_Modeling", "Metabolic_Engineering"]

    chosen: list[str] = []
    seen_txt: set[str] = set()
    seen_docs: set[str] = set()

    if ebank.is_dir():
        if genre_track == "Hybrid_ML_GEM":
            quotas = {"ML_AI": max(2, k // 2), "Metabolic_Modeling": max(2, k // 3), "Metabolic_Engineering": max(1, k - max(2, k // 2) - max(2, k // 3))}
        else:
            quotas = {}

        for tr in tracks:
            p = ebank / tr / f"{section}.json"
            if not p.exists():
                continue
            try:
                raw_items = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            lim = min(quotas.get(tr, k), k - len(chosen))
            if lim <= 0:
                break
            picked = _select_diverse(raw_items, tr, lim, seen_txt, seen_docs)
            chosen.extend(picked)
            if len(chosen) >= k:
                return chosen[:k]

        # R16 Architectural Fix: For Review track, mine full-body thematic sections from sibling xml_pmc/
        # whenever IMRaD-sliced Review/<section>.json has fewer than k items!
        if genre_track == "Review" and len(chosen) < k:
            corpus_root = ebank.parent
            for xml_ex in _mine_review_xml_paragraphs(corpus_root, section, limit=k):
                if xml_ex not in seen_txt:
                    seen_txt.add(xml_ex)
                    chosen.append(xml_ex)
                    if len(chosen) >= k:
                        return chosen[:k]
            for fallback_sec in ("discussion", "introduction", "conclusion", "abstract"):
                if fallback_sec == section:
                    continue
                fp = ebank / "Review" / f"{fallback_sec}.json"
                if not fp.exists():
                    continue
                try:
                    raw_items = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    continue
                picked = _select_diverse(raw_items, f"Review/{fallback_sec}", k - len(chosen), seen_txt, seen_docs)
                chosen.extend(picked)
                if len(chosen) >= k:
                    return chosen[:k]

        # Final top-up across fallback tracks if still < k
        if len(chosen) < k:
            for tr in tracks:
                p = ebank / tr / f"{section}.json"
                if not p.exists():
                    continue
                try:
                    raw_items = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                picked = _select_diverse(raw_items, tr, k - len(chosen), seen_txt, seen_docs)
                chosen.extend(picked)
                if len(chosen) >= k:
                    return chosen[:k]

    if not chosen:
        ref_files = [
            SKILL_DIR / "references" / "corpus_style_profile.md",
            SKILL_DIR / "references" / "section_patterns_and_moves.md",
            SKILL_DIR / "references" / "verb_and_syntax_lexicon.md",
        ]
        for rf in ref_files:
            if rf.is_file():
                chosen.append(f"[BUNDLED {rf.name}]\n" + rf.read_text(encoding="utf-8")[:2400])
    return chosen[:k]


def summarize_corpus_balance(corpus_dir: str | Path) -> dict[str, Any]:
    """Return per-track x per-section exemplar counts and balance metrics."""
    ebank = Path(corpus_dir) / "exemplar_bank"
    if not ebank.is_dir():
        return {"ok": False, "error": f"exemplar_bank not found in {corpus_dir}"}
    out: dict[str, dict[str, int]] = {}
    for tr_dir in sorted(p for p in ebank.iterdir() if p.is_dir()):
        out[tr_dir.name] = {}
        for sk in SECTIONS_8:
            fp = tr_dir / f"{sk}.json"
            out[tr_dir.name][sk] = len(json.loads(fp.read_text(encoding="utf-8"))) if fp.is_file() else 0
    return {"ok": True, "tracks": out}
