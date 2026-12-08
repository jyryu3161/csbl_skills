#!/usr/bin/env python3
"""
Single Source of Truth (SSOT) exemplar loader for `csbl-academic-paper-style-editor` (R16).

Fixes the Review-track exemplar starvation defect:
Review articles use thematic body headings (e.g., "Applications of GEMs",
"Understanding human diseases") rather than literal IMRaD "Discussion"/"Results"
headings, leaving `exemplar_bank/Review/discussion.json` sparse. When `genre_track == "Review"`
has fewer than `k` section exemplars, this loader automatically mines full-body thematic
`<sec>` paragraphs from Review JATS XML files in `<corpus_dir>/xml_pmc/` (indexed via
`manifest_master.csv`, prioritizing senior-author Review papers) before falling back to
cross-section Review exemplars and bundled references.
"""
from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def _mine_review_xml_paragraphs(corpus_root: Path, section: str, limit: int = 8) -> list[str]:
    """Extract full-body thematic paragraphs from Review JATS XML files in <corpus_root>/xml_pmc/."""
    xml_dir = corpus_root / "xml_pmc"
    if not xml_dir.is_dir():
        return []

    # Identify Review doc_ids from manifest_master.csv if available; otherwise scan xml_pmc directly.
    review_docs: list[tuple[int, str, str]] = []  # (priority, doc_id, label)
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
                    # Prioritize Tier1 & primary-lineage Review papers
                    prio = 0 if ("Tier1" in tier and any(p in profs for p in ("SangYupLee", "HyunUkKim"))) else 1
                    review_docs.append((prio, doc_id, f"Review/XML | {journal} {year}".strip()))
        except Exception:
            review_docs = []

    xml_files: list[tuple[Path, str]] = []
    if review_docs:
        review_docs.sort(key=lambda x: x[0])
        for _, doc_id, label in review_docs:
            matches = sorted(xml_dir.glob(f"{doc_id}*.xml"))
            for m in matches:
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


def load_exemplars(exemplar_dir: str | Path, genre_track: str, section: str, k: int = 6) -> list[str]:
    """Load k genre- and section-matched exemplars, mining full-body Review XMLs when Review JSON is sparse."""
    ebank = Path(exemplar_dir) if exemplar_dir else Path("__none__")
    if genre_track == "Hybrid_ML_GEM":
        tracks = ["ML_AI", "Metabolic_Modeling", "Metabolic_Engineering"]
    elif genre_track == "Review":
        tracks = ["Review"]
    else:
        tracks = [genre_track, "Metabolic_Modeling", "Metabolic_Engineering"]

    chosen: list[str] = []
    seen: set[str] = set()

    if ebank.is_dir():
        quotas = {"ML_AI": 4, "Metabolic_Modeling": 2, "Metabolic_Engineering": 2} if genre_track == "Hybrid_ML_GEM" else {}
        for tr in tracks:
            p = ebank / tr / f"{section}.json"
            if not p.exists():
                continue
            lim = quotas.get(tr, k)
            cnt = 0
            for item in json.loads(p.read_text(encoding="utf-8")):
                txt = item.get("text", "").strip()
                if not txt or txt in seen:
                    continue
                seen.add(txt)
                chosen.append(f"[{tr} | {item.get('journal', '')} {item.get('year', '')}] {txt}")
                cnt += 1
                if len(chosen) >= k:
                    return chosen
                if cnt >= lim and len(tracks) > 1:
                    break

        # R16 Architectural Fix: For Review track, mine full-body thematic sections from sibling xml_pmc/
        # whenever IMRaD-sliced Review/<section>.json has fewer than k items!
        if genre_track == "Review" and len(chosen) < k:
            corpus_root = ebank.parent
            for xml_ex in _mine_review_xml_paragraphs(corpus_root, section, limit=k):
                if xml_ex not in seen:
                    seen.add(xml_ex)
                    chosen.append(xml_ex)
                    if len(chosen) >= k:
                        return chosen
            # Cross-section Review JSON fallback (introduction/conclusion/abstract) before leaving Review track
            for fallback_sec in ("introduction", "conclusion", "abstract"):
                if fallback_sec == section:
                    continue
                fp = ebank / "Review" / f"{fallback_sec}.json"
                if not fp.exists():
                    continue
                for item in json.loads(fp.read_text(encoding="utf-8")):
                    txt = item.get("text", "").strip()
                    if txt and txt not in seen:
                        seen.add(txt)
                        chosen.append(f"[Review/{fallback_sec} | {item.get('journal', '')} {item.get('year', '')}] {txt}")
                        if len(chosen) >= k:
                            return chosen

        if len(chosen) < k:
            for tr in tracks:
                p = ebank / tr / f"{section}.json"
                if not p.exists():
                    continue
                for item in json.loads(p.read_text(encoding="utf-8")):
                    txt = item.get("text", "").strip()
                    if txt and txt not in seen:
                        seen.add(txt)
                        chosen.append(f"[{tr} | {item.get('journal', '')} {item.get('year', '')}] {txt}")
                        if len(chosen) >= k:
                            return chosen

    if not chosen:
        ref_files = [
            SKILL_DIR / "references" / "corpus_style_profile.md",
            SKILL_DIR / "references" / "section_patterns_and_moves.md",
            SKILL_DIR / "references" / "verb_and_syntax_lexicon.md",
        ]
        for rf in ref_files:
            if rf.is_file():
                chosen.append(f"[BUNDLED {rf.name}]\n" + rf.read_text(encoding="utf-8")[:2400])
    return chosen
