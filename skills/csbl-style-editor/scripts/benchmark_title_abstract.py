#!/usr/bin/env python3
"""benchmark_title_abstract — Live similar-paper Title & Abstract benchmark + deterministic
auditor for `csbl-style-editor` (CSBL style 교정).

Queries OpenAlex and Europe PMC (zero API key required) to gather real, comparable
peer-reviewed papers in the same field (and optionally in the target journal), computes
empirical title/abstract conventions and SEO keywords, audits the draft title & abstract
against 377-paper CSBL corpus + international/Korean title guidelines, and emits a
structured report (`title_abstract_benchmark.md` + `.json`) to ground 3-5 ranked title
proposals and abstract refinements.

Usage:
  python3 benchmark_title_abstract.py --manuscript draft.docx --journal "Briefings in Bioinformatics" --out-dir ./out
  python3 benchmark_title_abstract.py --title "..." --abstract "..." --query "in vivo pharmacokinetics deep learning" --out-dir ./out
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import style_rules  # noqa: E402

USER_AGENT = "CSBL-Style-Editor/3.0 (mailto:csbl-skills@users.noreply.github.com)"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

TITLE_CASE_MINOR_WORDS = frozenset({
    "a", "an", "the", "and", "but", "or", "nor", "for", "yet", "so",
    "in", "on", "of", "to", "by", "at", "as", "up", "via", "per", "with", "from", "into",
})


def _http_get_json(url: str, timeout: int = 12) -> dict[str, Any] | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _reconstruct_openalex_abstract(inv_idx: dict[str, list[int]] | None) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pos_map: dict[int, str] = {}
    for word, positions in inv_idx.items():
        if not isinstance(positions, list):
            continue
        for p in positions:
            pos_map[int(p)] = word
    if not pos_map:
        return ""
    return " ".join(pos_map[i] for i in sorted(pos_map))


def _read_manuscript_title_and_abstract(path: Path) -> tuple[str, str]:
    """Extract the leading title and abstract block from a .docx, .md, or .txt manuscript."""
    paras: list[str] = []
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path, "r") as z:
            root = ET.fromstring(z.read("word/document.xml"))
        for p in root.iter(f"{W}p"):
            txt = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
            if txt:
                paras.append(txt)
    else:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        blocks = re.split(r"\r?\n\s*\r?\n", raw)
        for b in blocks:
            lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
            if not lines:
                continue
            # Keep markdown heading lines separated from following paragraphs
            if lines[0].startswith("#") and len(lines) > 1:
                paras.append(lines[0])
                paras.append(" ".join(lines[1:]))
            else:
                paras.append(" ".join(lines))

    title = ""
    abstract_parts: list[str] = []
    in_abs = False

    def _clean(s: str) -> str:
        s = re.sub(r"^#+\s*", "", s).strip()
        s = re.sub(r"^\*\*(.+)\*\*$", r"\1", s).strip()
        return re.sub(r"\s+", " ", s)

    for p in paras[:40]:
        c = _clean(p)
        low = c.lower()
        # Skip short boilerplate labels like "Original Research" or "Manuscript"
        if not title and not in_abs:
            if re.match(r"^(?:original\s+research|article|review|manuscript|brief\s+communication|problem\s+solving\s+protocol|running\s+title)\b", low):
                continue
            if re.match(r"^(?:abstract|summary)\b", low):
                pass
            elif len(c.split()) >= 4 and len(c) <= 240:
                title = re.sub(r"^(?:title\s*:\s*)", "", c, flags=re.I).strip()
                continue

        if re.match(r"^(?:abstract|summary)\s*[:.]?\s*$", low):
            in_abs = True
            continue
        if re.match(r"^(?:abstract|summary)\s*[:\-–]\s+.+", low):
            in_abs = True
            body = re.sub(r"^(?:abstract|summary)\s*[:\-–]\s+", "", c, flags=re.I).strip()
            if body:
                abstract_parts.append(body)
            continue

        if in_abs:
            if re.match(
                r"^(?:keywords?|key\s+points?|highlights?|1\.?\s*introduction|introduction|background\s+and\s+significance|significance\s+statement)\b",
                low,
            ):
                break
            abstract_parts.append(c)
            if sum(len(x.split()) for x in abstract_parts) >= 350:
                break

    return title, " ".join(abstract_parts).strip()


QUERY_NOISE_WORDS = frozenset({
    "accurate", "accurately", "essential", "important", "significant", "significantly",
    "effective", "effectively", "efficient", "efficiently", "robust", "specific", "general",
    "various", "multiple", "different", "major", "primary", "potential", "promising",
    "recent", "recently", "remains", "remain", "challenge", "challenging", "challenges",
    "baseline", "baselines", "performance", "results", "result", "compared", "existing",
    "current", "currently", "however", "although", "whereas", "using", "based", "vivo",
})


def derive_search_query(title: str, abstract: str, max_terms: int = 8) -> str:
    """Derive a compact, high-signal English search query from Title + Abstract."""
    title_terms = [t for t in style_rules._extract_content_terms(title) if t not in QUERY_NOISE_WORDS]
    abs_terms = [t for t in style_rules._extract_content_terms(abstract) if t not in QUERY_NOISE_WORDS]
    abs_freq = Counter(re.findall(r"[a-z][a-z0-9\-]{2,}", (abstract or "").lower()))

    chosen: list[str] = []
    for t in title_terms:
        if t not in chosen and not re.fullmatch(r"\d+", t):
            chosen.append(t)
        if len(chosen) >= 5:
            break
    for t, _ in sorted(((t, abs_freq[t]) for t in abs_terms), key=lambda x: -x[1]):
        if t not in chosen and not re.fullmatch(r"\d+", t):
            chosen.append(t)
        if len(chosen) >= max_terms:
            break
    return " ".join(chosen)


def _lookup_openalex_source_id(journal: str, timeout: int = 10) -> tuple[str, str]:
    if not journal:
        return "", ""
    q = urllib.parse.quote(journal.strip())
    data = _http_get_json(f"https://api.openalex.org/sources?search={q}&per-page=5", timeout=timeout)
    if not data or not data.get("results"):
        return "", ""
    j_low = journal.strip().lower()
    best = None
    for s in data["results"]:
        dname = (s.get("display_name") or "").strip()
        if dname.lower() == j_low:
            best = s
            break
    if best is None:
        best = data["results"][0]
    sid = (best.get("id") or "").rsplit("/", 1)[-1]
    return sid, (best.get("display_name") or journal)


def search_openalex(
    query: str,
    years: int = 7,
    limit: int = 15,
    source_id: str = "",
    timeout: int = 12,
) -> tuple[list[dict[str, Any]], bool]:
    """Query OpenAlex works sorted by relevance/citations. Returns (records, online_ok)."""
    if not query.strip():
        return [], True
    min_year = dt.date.today().year - max(1, years)
    filters = [f"publication_year:>{min_year - 1}", "type:article|review"]
    if source_id:
        filters.append(f"primary_location.source.id:{source_id}")
    params = urllib.parse.urlencode({
        "search": query,
        "filter": ",".join(filters),
        "per-page": str(min(25, max(5, limit))),
        "sort": "relevance_score:desc",
        "select": "id,doi,title,publication_year,cited_by_count,primary_location,abstract_inverted_index,type",
    })
    url = f"https://api.openalex.org/works?{params}"
    data = _http_get_json(url, timeout=timeout)
    if data is None:
        return [], False
    out: list[dict[str, Any]] = []
    for w in data.get("results") or []:
        t = re.sub(r"<[^>]+>", "", (w.get("title") or "")).strip()
        t = re.sub(r"\s+", " ", t).rstrip(".")
        if not t or len(t.split()) < 3:
            continue
        loc = w.get("primary_location") or {}
        src = loc.get("source") or {}
        venue = (src.get("display_name") or "").strip()
        doi = (w.get("doi") or "").replace("https://doi.org/", "").strip()
        abstract = _reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
        out.append({
            "source_api": "openalex",
            "title": t,
            "journal": venue,
            "year": int(w.get("publication_year") or 0),
            "citations": int(w.get("cited_by_count") or 0),
            "doi": doi,
            "abstract": abstract,
            "journal_match": bool(source_id),
        })
    return out, True


def search_europepmc(
    query: str,
    years: int = 7,
    limit: int = 15,
    journal: str = "",
    timeout: int = 12,
) -> tuple[list[dict[str, Any]], bool]:
    """Query Europe PMC REST API for biomedical/bioinformatics peer-reviewed articles."""
    if not query.strip():
        return [], True
    min_year = dt.date.today().year - max(1, years)
    q_parts = [f"({query})", f"PUB_YEAR:[{min_year} TO {dt.date.today().year + 1}]", "SRC:MED"]
    if journal:
        safe_j = journal.replace('"', "").strip()
        q_parts.append(f'JOURNAL:"{safe_j}"')
    params = urllib.parse.urlencode({
        "query": " AND ".join(q_parts),
        "resultType": "core",
        "pageSize": str(min(25, max(5, limit))),
        "format": "json",
    })
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    data = _http_get_json(url, timeout=timeout)
    if data is None:
        return [], False
    out: list[dict[str, Any]] = []
    for item in (data.get("resultList") or {}).get("result") or []:
        t = re.sub(r"<[^>]+>", "", (item.get("title") or "")).strip()
        t = re.sub(r"\s+", " ", t).rstrip(".")
        if not t or len(t.split()) < 3:
            continue
        venue = (item.get("journalTitle") or "").strip()
        abs_raw = re.sub(r"<[^>]+>", " ", (item.get("abstractText") or "")).strip()
        abs_clean = re.sub(r"\s+", " ", abs_raw)
        out.append({
            "source_api": "europepmc",
            "title": t,
            "journal": venue,
            "year": int(item.get("pubYear") or 0),
            "citations": int(item.get("citedByCount") or 0),
            "doi": (item.get("doi") or "").strip(),
            "abstract": abs_clean,
            "journal_match": bool(journal),
        })
    return out, True


def deduplicate_papers(papers: list[dict[str, Any]], target_journal: str = "") -> list[dict[str, Any]]:
    seen_doi: set[str] = set()
    seen_title: set[str] = set()
    unique: list[dict[str, Any]] = []
    tj_low = target_journal.strip().lower()
    for p in papers:
        if tj_low and tj_low in (p.get("journal") or "").lower():
            p["journal_match"] = True
        doi = (p.get("doi") or "").lower().strip()
        tnorm = re.sub(r"[^a-z0-9]+", "", (p.get("title") or "").lower())
        if doi and doi in seen_doi:
            continue
        if tnorm in seen_title:
            continue
        if doi:
            seen_doi.add(doi)
        seen_title.add(tnorm)
        unique.append(p)
    # Prioritize target-journal matches first, then higher citations + recency
    unique.sort(key=lambda x: (not x.get("journal_match", False), -(x.get("citations") or 0), -(x.get("year") or 0)))
    return unique


def _detect_case_style(titles: list[str]) -> str:
    """Detect whether a set of published titles uses Sentence case or Title Case."""
    if not titles:
        return "unknown"
    tc_votes = 0
    sc_votes = 0
    for t in titles:
        toks = [re.sub(r"^[^A-Za-z]+|[^A-Za-z]+$", "", w) for w in t.split()[1:]]
        content = [w for w in toks if len(w) >= 4 and w.lower() not in TITLE_CASE_MINOR_WORDS and not w.isupper()]
        if len(content) < 3:
            continue
        cap_ratio = sum(1 for w in content if w[0].isupper()) / len(content)
        if cap_ratio >= 0.65:
            tc_votes += 1
        elif cap_ratio <= 0.30:
            sc_votes += 1
    if tc_votes > sc_votes:
        return "Title Case"
    if sc_votes >= tc_votes and (sc_votes + tc_votes) > 0:
        return "Sentence case"
    return "mixed"


def analyze_comparable_papers(
    papers: list[dict[str, Any]],
    draft_title: str = "",
    draft_abstract: str = "",
) -> dict[str, Any]:
    if not papers:
        return {
            "count": 0,
            "journal_match_count": 0,
            "word_median": None,
            "word_mean": None,
            "char_median": None,
            "char_p90": None,
            "colon_pct": None,
            "case_style": "unknown",
            "structure_counts": {},
            "abstract_word_median": None,
            "top_title_terms": [],
            "top_title_bigrams": [],
            "seo_gap_terms": [],
        }

    wc = [len(p["title"].split()) for p in papers]
    cc = [len(p["title"]) for p in papers]
    structs = Counter(style_rules.classify_title_structure(p["title"]) for p in papers)
    colon_pct = round(100.0 * sum(":" in p["title"] for p in papers) / len(papers), 1)
    j_papers = [p for p in papers if p.get("journal_match")]
    case_style = _detect_case_style([p["title"] for p in (j_papers or papers)])

    abs_wcs = [len(p["abstract"].split()) for p in papers if len((p.get("abstract") or "").split()) >= 40]
    abs_med = round(statistics.median(abs_wcs), 1) if abs_wcs else None

    # Extract high-frequency domain unigrams and bigrams from retrieved titles
    uni = Counter()
    bi = Counter()
    for p in papers:
        terms = style_rules._extract_content_terms(p["title"])
        for t in set(terms):
            uni[t] += 1
        raw_words = [
            re.sub(r"^[^a-z0-9\-]+|[^a-z0-9\-]+$", "", w.lower())
            for w in p["title"].split()
        ]
        raw_words = [w for w in raw_words if len(w) >= 3]
        for a, b in zip(raw_words, raw_words[1:]):
            if a in style_rules.TITLE_ABSTRACT_STOPWORDS and b in style_rules.TITLE_ABSTRACT_STOPWORDS:
                continue
            if a in TITLE_CASE_MINOR_WORDS or b in TITLE_CASE_MINOR_WORDS:
                continue
            bi[f"{a} {b}"] += 1

    top_uni = [(k, v) for k, v in uni.most_common(15) if v >= 2]
    top_bi = [(k, v) for k, v in bi.most_common(12) if v >= 2]

    draft_hay = f"{draft_title} {draft_abstract}".lower()
    seo_gaps = [
        {"term": term, "peer_papers": cnt}
        for term, cnt in top_uni
        if cnt >= max(2, len(papers) // 5) and not style_rules._term_matches_text(term, draft_hay)
    ][:8]

    cc_sorted = sorted(cc)
    p90_idx = max(0, int(0.9 * len(cc_sorted)) - 1)
    return {
        "count": len(papers),
        "journal_match_count": len(j_papers),
        "word_median": round(statistics.median(wc), 1),
        "word_mean": round(statistics.mean(wc), 1),
        "char_median": int(round(statistics.median(cc))),
        "char_p90": cc_sorted[p90_idx],
        "colon_pct": colon_pct,
        "case_style": case_style,
        "structure_counts": dict(structs),
        "abstract_word_median": abs_med,
        "top_title_terms": [{"term": k, "count": v} for k, v in top_uni],
        "top_title_bigrams": [{"phrase": k, "count": v} for k, v in top_bi],
        "seo_gap_terms": seo_gaps,
    }


def render_markdown_report(result: dict[str, Any]) -> str:
    lines: list[str] = []
    ta = result["title_audit"]
    al = result.get("alignment_audit")
    stats = result["peer_stats"]
    papers = result["similar_papers"]

    lines.append("# CSBL style 교정 — Similar-Paper Title & Abstract Benchmark Report\n")
    lines.append(f"- **Date**: {result['generated_at']}")
    lines.append(f"- **Genre Track**: `{result['track']}`")
    lines.append(f"- **Target Journal**: `{result['journal'] or 'General High-Impact (unspecified)'}`")
    lines.append(f"- **Search Query**: `{result['query']}`")
    lines.append(f"- **Live Similar-Paper Survey Status**: `{result['live_search_status']}` ({stats['count']} unique peer-reviewed papers; {stats['journal_match_count']} in target journal)\n")

    lines.append("## 1. Draft Title Audit (377-Paper CSBL Corpus + International & Korean Guides)\n")
    lines.append(f"- **Draft Title**: `{ta['title'] or '<not provided>'}`")
    lines.append(f"- **Metrics**: `{ta['words']} words` · `{ta['chars']} chars` · structure=`{ta['structure']}` · audit=`{'PASS' if ta['passed'] else 'FAIL'}`")
    if ta.get("journal_policy"):
        jp = ta["journal_policy"]
        lines.append(
            f"- **Target Journal Policy ({jp['label']})**: max `{jp.get('max_words', '—')} words` / "
            f"`{jp.get('max_chars', '—')} chars`, case=`{jp.get('case', 'sentence')}`, "
            f"colon discouraged=`{jp.get('disallow_colon', False)}`, abstract cap≈`{jp.get('abstract_max_words', 250)} words`"
        )
    if ta["hard_errors"]:
        lines.append("\n**Hard Errors (MUST Fix):**")
        for e in ta["hard_errors"]:
            tok = f" (`{e['token']}`)" if e.get("token") else ""
            lines.append(f"- `[FAIL:{e['rule']}]`{tok} {e['advice']}")
    if ta["warnings"]:
        lines.append("\n**Style & Editorial Warnings:**")
        for w in ta["warnings"]:
            tok = f" (`{w['token']}`)" if w.get("token") else ""
            lines.append(f"- `[WARN:{w['rule']}]`{tok} {w['advice']}")
    if not ta["hard_errors"] and not ta["warnings"]:
        lines.append("\n- Zero deterministic title errors or warnings.")

    if al:
        lines.append("\n## 2. Title–Abstract Alignment & SEO Audit\n")
        lines.append(
            f"- **Abstract Words**: `{al['abstract_word_count']}` (target ≤ `{al['abstract_target_max_words']}`) · "
            f"**Title Term Coverage**: `{int(al['coverage_ratio'] * 100)}%` ({len(al['covered_in_abstract'])}/{len(al['title_key_terms'])}) · "
            f"**First-100w SEO Front-Loading**: `{int(al['frontloaded_in_first_100w_ratio'] * 100)}%` · "
            f"**Explicit Move-3 Pivot**: `{al['has_explicit_pivot']}`"
        )
        if al["issues"]:
            for iss in al["issues"]:
                lines.append(f"- `[{iss['severity']}:{iss['rule']}]` {iss['detail']}")
        else:
            lines.append("- Title–Abstract Promise–Delivery and CSBL Abstract checks passed cleanly.")

    lines.append("\n## 3. Live Comparable Published Papers Statistics\n")
    if stats["count"] > 0:
        lines.append(
            f"- **Peer Title Length**: median **`{stats['word_median']} words`** (mean `{stats['word_mean']} w`), "
            f"median **`{stats['char_median']} chars`** (P90 `{stats['char_p90']} c`)"
        )
        lines.append(f"- **Peer Colon Usage**: `{stats['colon_pct']}%` · **Detected Case Style**: `{stats['case_style']}`")
        lines.append(f"- **Peer Title Structure Mix**: `{stats['structure_counts']}`")
        if stats["abstract_word_median"]:
            lines.append(f"- **Peer Abstract Word Median**: `{stats['abstract_word_median']} words`")
        if stats["top_title_bigrams"]:
            bstr = ", ".join(f"`{b['phrase']}` ({b['count']})" for b in stats["top_title_bigrams"][:8])
            lines.append(f"- **High-Frequency Peer Title Phrases**: {bstr}")
        if stats["seo_gap_terms"]:
            gstr = ", ".join(f"`{g['term']}` ({g['peer_papers']}/{stats['count']} peers)" for g in stats["seo_gap_terms"])
            lines.append(f"- **Candidate Domain SEO Terms Missing from Draft**: {gstr}")

        lines.append("\n### Top Comparable Published Papers (Verified via OpenAlex / Europe PMC)\n")
        lines.append("| # | Journal | Year | Cites | W/C | Type | Published Title | DOI |")
        lines.append("|---|---|---:|---:|---:|---|---|---|")
        for idx, p in enumerate(papers[:15], 1):
            w_cnt = len(p["title"].split())
            c_cnt = len(p["title"])
            st = style_rules.classify_title_structure(p["title"])
            jtag = f"**{p['journal']}**" if p.get("journal_match") else (p["journal"] or "—")
            doi_s = f"`{p['doi']}`" if p.get("doi") else "—"
            safe_t = p["title"].replace("|", "\\|")
            lines.append(f"| {idx} | {jtag} | {p['year'] or '—'} | {p['citations']} | {w_cnt}/{c_cnt} | `{st}` | {safe_t} | {doi_s} |")
    else:
        lines.append(
            "- No live similar papers retrieved (`offline` or empty query). Fall back to `references/title_and_abstract_guide.md` "
            "(377-paper CSBL corpus benchmarks) and explicitly note to the user that live literature benchmarking was offline."
        )

    lines.append("\n## 4. Required Deliverable: 3–5 Ranked Title Proposals & Abstract Refinement\n")
    lines.append("Synthesize the audit and comparable papers above into 3–5 concrete Title proposals:")
    lines.append("1. **Rank 1 (Recommended — Target-Journal Optimal)**: Matches peer length, case style, and target journal limits; 0 deadwood/hype.")
    lines.append("2. **Rank 2 (Tool/Method: Subtitle)** *(if introducing a named tool/framework/database)*: High recall in computational venues.")
    lines.append("3. **Rank 3 (CSBL Core Crisp Descriptive Nominal)**: 10–14 words, zero colon, calm authoritative CSBL voice.")
    lines.append("4. **Rank 4 (Declarative Finding-First)**: Active verb highlighting the primary empirical or mechanistic advance.")
    lines.append("5. **Rank 5 (Ultra-Compact High-Impact, ≤12w / ≤90c)**: Maximum scanability & citation brevity (Letchford et al., 2015).")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Live similar-paper Title & Abstract benchmark + CSBL deterministic auditor.",
    )
    ap.add_argument("--manuscript", default="", help="Path to draft manuscript (.docx, .md, .txt)")
    ap.add_argument("--title", default="", help="Draft manuscript title (overrides extracted title)")
    ap.add_argument("--abstract", default="", help="Draft manuscript abstract text or path to file")
    ap.add_argument("--query", default="", help="Custom literature search query (auto-derived if omitted)")
    ap.add_argument("--journal", default="", help="Optional target journal name (e.g. 'Briefings in Bioinformatics')")
    ap.add_argument(
        "--track",
        default="ML_AI",
        choices=["ML_AI", "Hybrid_ML_GEM", "Metabolic_Modeling", "Metabolic_Engineering", "Review"],
    )
    ap.add_argument("--years", type=int, default=7, help="Recency window in years (default: 7)")
    ap.add_argument("--limit", type=int, default=15, help="Max papers per API query (default: 15)")
    ap.add_argument("--offline", action="store_true", help="Skip live API calls; run deterministic audits only")
    ap.add_argument("--out-dir", default="", help="Optional directory to write .md and .json benchmark reports")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if title or title-abstract alignment has hard errors")
    args = ap.parse_args()

    title = args.title.strip()
    abstract = args.abstract.strip()
    if abstract and len(abstract) < 240 and "\n" not in abstract:
        try:
            ap_path = Path(abstract)
            if ap_path.is_file():
                abstract = ap_path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            pass

    if args.manuscript:
        mp = Path(args.manuscript)
        if not mp.is_file():
            print(f"ERROR: Manuscript not found: {mp}", file=sys.stderr)
            return 2
        ext_t, ext_a = _read_manuscript_title_and_abstract(mp)
        if not title:
            title = ext_t
        if not abstract:
            abstract = ext_a

    query = args.query.strip() or derive_search_query(title, abstract)

    title_audit = style_rules.audit_title(title, journal=args.journal)
    alignment_audit = style_rules.check_title_abstract_alignment(title, abstract, journal=args.journal) if abstract else None

    papers: list[dict[str, Any]] = []
    live_status = "offline_requested"
    if not args.offline and query:
        oa_ok = False
        epmc_ok = False

        def _oa_journal_task() -> tuple[list[dict[str, Any]], bool]:
            sid, _ = _lookup_openalex_source_id(args.journal)
            if not sid:
                return [], True
            return search_openalex(query, years=max(args.years, 8), limit=10, source_id=sid)

        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futs = [
                ("oa", ex.submit(search_openalex, query, args.years, args.limit)),
                ("ep", ex.submit(search_europepmc, query, args.years, args.limit)),
            ]
            if args.journal:
                futs.append(("oa", ex.submit(_oa_journal_task)))
                futs.append(("ep", ex.submit(search_europepmc, query, max(args.years, 8), 10, args.journal)))
            for kind, fut in futs:
                try:
                    recs, ok = fut.result(timeout=20)
                except Exception:
                    recs, ok = [], False
                papers.extend(recs)
                if kind == "oa":
                    oa_ok = oa_ok or ok
                else:
                    epmc_ok = epmc_ok or ok

        papers = deduplicate_papers(papers, target_journal=args.journal)
        if oa_ok or epmc_ok:
            live_status = "ok" if papers else "ok_no_hits"
        else:
            live_status = "offline"

    peer_stats = analyze_comparable_papers(papers, draft_title=title, draft_abstract=abstract)
    result = {
        "generated_at": dt.date.today().isoformat(),
        "track": args.track,
        "journal": args.journal,
        "query": query,
        "live_search_status": live_status,
        "title_audit": title_audit,
        "alignment_audit": alignment_audit,
        "peer_stats": peer_stats,
        "similar_papers": papers[:25],
    }

    md = render_markdown_report(result)
    if args.out_dir:
        od = Path(args.out_dir)
        od.mkdir(parents=True, exist_ok=True)
        (od / "title_abstract_benchmark.md").write_text(md, encoding="utf-8")
        (od / "title_abstract_benchmark.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {od / 'title_abstract_benchmark.md'} and {od / 'title_abstract_benchmark.json'}")
    else:
        print(md)

    if args.strict:
        if not title_audit["passed"] or (alignment_audit and not alignment_audit["passed"]):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
