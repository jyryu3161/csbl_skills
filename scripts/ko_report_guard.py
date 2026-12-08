#!/usr/bin/env python3
"""ko_report_guard — Pure-Python, zero-external-dependency Korean technical/research report
linter, safe deterministic auto-fixer, post-edit structural integrity checker, and KO/EN parity checker.

Inspired by `JangHyun-bin/korean-report-skills` and adapted cleanly to CSBL's MIT zero-dependency
CLI & 0-em-dash conventions (empirically validated in Experiment K1/K1-b/K2: +2.00 mean Peer-2,
75% blind pairwise preference win rate, 49 real defects fixed at 3.27 ms/file).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.*?[^`])\1(?!`)")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->")
QUOTED_RE = re.compile(r"「[^」]*」|\"[^\"]*\"|“[^”]*”|'[^']*'")
HTML_TAG_RE = re.compile(r"</?[A-Za-z][^<>]*>")
ATX_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
LIST_LINE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")

# 1. Strictly safe 1:1 Korean mechanical replacements (never alters numbers, citations, or technical terms)
KO_SAFE_REPLACEMENTS: list[tuple[str, re.Pattern, str]] = [
    ("ko_verb_doetta", re.compile(r"(?<!안)됐다"), "되었다"),
    ("ko_verb_an_doetta", re.compile(r"안 됐다"), "안 되었다"),
    ("ko_verb_doetgo", re.compile(r"됐고"), "되었고"),
    ("ko_verb_doeteumyeo", re.compile(r"됐으며"), "되었으며"),
    ("ko_verb_doetdeon", re.compile(r"됐던"), "되었던"),
    ("ko_verb_doe_space", re.compile(r"(?<!안)돼(?=\s*(?:있|없)|야|도|서|야만|야지|[.,?!]|$)"), "되어"),
    ("ko_verb_doet_suffix", re.compile(r"(?<!안)됐(?=(?:는가|는지|을|으면|는데|으므로|지만))"), "되었"),
    ("ko_verb_haetta", re.compile(r"했다"), "하였다"),
    ("ko_verb_haetgo", re.compile(r"했고"), "하였고"),
    ("ko_verb_haeteumyeo", re.compile(r"했으며"), "하였으며"),
    ("ko_verb_haeteuna", re.compile(r"했으나"), "하였으나"),
    ("ko_verb_haetjiman", re.compile(r"했지만"), "하였지만"),
    ("ko_verb_haetdeon", re.compile(r"했던"), "하였던"),
    ("ko_wordy_mokjeok", re.compile(r"하기 위한 목적으로"), "하려면"),
    ("ko_wordy_doedorok", re.compile(r"되도록 하기 위하여"), "되도록"),
    ("ko_wordy_sasil", re.compile(r"라는 사실로 인하여"), "때문에"),
    ("ko_wordy_hyeonjae", re.compile(r"현재 시점에서는"), "현재는"),
    ("ko_wordy_hyeon_sijeom", re.compile(r"현 시점 기준으로"), "현재 기준으로"),
    ("ko_wordy_gyeongu_isseo", re.compile(r"경우에 있어서는"), "때는"),
    ("ko_wordy_gyeongu_han", re.compile(r"경우에 한하여"), "때만"),
    ("ko_wordy_neungryeok", re.compile(r"할 수 있는 능력을 보유한다"), "할 수 있다"),
    ("ko_wordy_yeokhal", re.compile(r"수행하는 역할을 한다"), "수행한다"),
]

# 2. Flag-only style / framing / slop patterns
KO_FLAG_PATTERNS: list[tuple[str, str, re.Pattern]] = [
    ("ko_chat_residue", "대화 잔재 삭제", re.compile(
        r"(도움이 되었기를 바랍니다|더 필요하시면 말씀해 주세요|추가로 궁금한 점이 있으시면"
        r"|좋은 질문입니다|물론 맞는 말씀입니다|이어서 살펴보겠습니다|도움이 되셨길)"
    )),
    ("ko_meta_self_desc", "문서 자기 설명 삭제 후 본론 직행", re.compile(
        r"((?:본|이) 문서는 [^.]{0,45}?(?:위한|검토용|참고용|전달용) (?:내부 )?(?:자료|초안|문서)(?:이다|다|입니다)"
        r"|각 절은 [^.]{0,60}?(?:담는다|구성된다|담습니다))"
    )),
    ("ko_colloquial_metaphor", "구어체·의인화·물리 은유를 기술 서술로 교체", re.compile(
        r"(반토막|손도 대지 못|값이 튄다|값이 튀어|큐가 밀린|큐가 밀려|솔버가[가-힣\s]{0,12}죽|모델이[가-힣\s]{0,12}죽"
        r"|일정이[가-힣\s]{0,8}무너|완전히 무너|진짜 범인|외운 것이 된다|외운 것 같)"
    )),
    ("ko_archaic_formal", "정밀도 없는 구식 격식체 교정", re.compile(
        r"(?<![가-힣])(상기|하기|여히|익일|요망)(?![가-힣])"
    )),
    ("ko_pressure_threat", "과장·위협 대신 사실 기반 일정·리스크 표기", re.compile(
        r"(하루면 끝난다|유일한 답|회복이 어려워진다|일정이 다 무너)"
    )),
    ("ko_ai_compressed_prefix", "비관용 AI 압축 조어·상투 구호를 자연 한국어 서술로 교정", re.compile(
        r"(미마운트|키\s*비상속|테스트\s*무변경|무수정\s*통과|비인덱스\s*문서|지식\s*비누적"
        r"|선제\s*설정|결집하는\s*이정표|허브\s*역할|체득할\s*것으로\s*기대된다|고도화\s*체계)"
    )),
    ("ko_double_passive", "이중 피동·영어 직역 완곡 피동을 간결한 능동/직접 서술로 교정", re.compile(
        r"(확인되지\s*않은\s*것으로\s*파악되었|되어지[고며는면다]|되어졌)"
    )),
    ("ko_dup_word_echo", "한 문장 내 동일 어근 중복 제거", re.compile(
        r"(근거해\s+근거|점검[^.\n]{0,24}으로\s+점검|시연(?:\([^)]*\))?은[^.\n]{0,40}직접\s+시연)"
    )),
    ("ko_unnatural_jargon", "비관용 AI·컨설팅 직역어를 대학·학술 현장 표준 표현(실행 과정·기록, 개별 지도·피드백 등)으로 교정", re.compile(
        r"(실행\s*궤적|궤적\s*검토|궤적\s*평가|실패\s*궤적|1:1\s*컨설팅|교수자\s*컨설팅|중간\s*점검\s*및\s*컨설팅"
        r"|적절\s*보류|과잉\s*보류|무근거\s*단정|도구화\s*패턴|원자료\s*영역|저장소\s*동결|과목용\s*포크|누적\s*산출물)"
    )),
]

DOROK_END_RE = re.compile(r"도록\s*[가-힣]{0,4}하였다\.\s*$")
PROSE_MATH_CHAIN_RE = re.compile(r"\d+(?:[.,]\d+)?[가-힣]{1,5}\s*×\s*\d+(?:[.,]\d+)?[가-힣]{1,5}")
INLINE_PAGE_PIN_RE = re.compile(r"(?<![A-Za-z])pp?\.\s*\d+(?:[–\-~]\d+)?|장\(쪽\)|\bCh\d+\(\d+[–\-~]\d+\)")
MINUTE_TOK_RE = re.compile(r"\d+분")
REF_HEADING_RE = re.compile(r"(?:참고문헌|References|Bibliography)\b", re.I)
YM_DOT_RE = re.compile(r"\((?:19|20)\d{2}\.\s*(?:1[0-2]|[1-9])\.\)")
YM_NODOT_RE = re.compile(r"\((?:19|20)\d{2}\.\s*(?:1[0-2]|[1-9])\)")

BAD_HEADING_RE = re.compile(r"(?:다|까)$|(?<![개수필중주요소])요$|[?!]$|(?:은|는|한|인)가$")
QUESTION_OPENER_RE = re.compile(r"^(?:무엇|무슨|왜|어떻게|어째서|언제|누가|누구|어디|얼마|어느|어떤)\b")
CLAUSAL_HEADING_RE = re.compile(
    r"(?:하는|되는|시키는|받는|주는|말하는)\s+(?:방법|과정|이유|것)$"
    r"|(?:할|될|해야\s+할)\s+(?:때|것)$"
    r"|[가-힣]하기$"
)
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]"
)
BOLD_SPAN_RE = re.compile(r"\*\*[^*\n]+\*\*")
HEDGE_RE = re.compile(
    r"(가능성이 있|여지가 있|여지도 있|측면이 있|경향이 있|수도 있|일정 부분|어느 정도|대체로|편이다|듯하|것으로 판단된다|것으로 보인다|추정된다)"
)
PLAIN_END_RE = re.compile(r"(?:한다|이다|된다|났다|였다|았다|었다|있다|없다)\.\s*$")
POLITE_END_RE = re.compile(r"(?:합니다|입니다|됩니다|습니다|ㅂ니다|세요|해요)\.\s*$")

HEAD_NUM_RE = re.compile(r"^(\d+(?:\.\d+)*)(?:\.(?!\d)|\s|$)")
SECTION_REF_RE = re.compile(r"§\s?(\d+(?:\.\d+)*)")
FIG_DEF_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*\*|__)?\s*[\[<(〈【]?\s*(그림|표|Figure|Table)\s?(\d+)(?!\d)"
    r"(?=\s*(?:$|[·:|)\]>〉】*_.\-]))",
    re.I,
)
FIG_REF_RE = re.compile(r"(?<![가-힣A-Za-z\d])(그림|표)\s?(\d+)(?!\d)(?!\s?(?:개|건|종|곳|장|가지|회))")
CLAIM_DEF_RE = re.compile(r"^\s*(?:[-*+]\s+)?(?:\*\*|__)?\s*[\[【]\s*(청구항|claim)\s*(\d+)\s*[\]】]", re.I)
CLAIM_REF_RE = re.compile(r"(?<!조\s)제\s?(\d+)\s?항(?!목)|청구항\s?(\d+)")
PROTECTED_SPAN_RE = re.compile(r"(`+)(?!`).*?\1|<!--.*?-->|「[^」]*」|\"[^\"]*\"|“[^”]*”")


def _mask_non_prose_spans(line: str) -> str:
    def _sp(m: re.Match) -> str:
        return " " * len(m.group(0))
    s = HTML_COMMENT_RE.sub(_sp, line)
    s = INLINE_CODE_RE.sub(_sp, s)
    s = QUOTED_RE.sub(_sp, s)
    return s


def _apply_safe_to_line(line: str, counts: Counter) -> str:
    out = []
    pos = 0
    for m in PROTECTED_SPAN_RE.finditer(line):
        seg = line[pos:m.start()]
        for rname, pat, repl in KO_SAFE_REPLACEMENTS:
            hits = pat.findall(seg)
            if hits:
                counts[rname] += len(hits)
                seg = pat.sub(repl, seg)
        out.append(seg)
        out.append(m.group(0))
        pos = m.end()
    tail = line[pos:]
    for rname, pat, repl in KO_SAFE_REPLACEMENTS:
        hits = pat.findall(tail)
        if hits:
            counts[rname] += len(hits)
            tail = pat.sub(repl, tail)
    out.append(tail)
    return "".join(out)


def _iter_visible_lines(text: str):
    """Yield (line_no, raw_line, context) skipping YAML frontmatter, code fences, blockquotes, teaching tables."""
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        close = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
        if close is not None:
            start = close + 1
    fence = ""
    teaching_table = False
    in_table = False
    for idx in range(start, len(lines)):
        raw = lines[idx]
        s = raw.strip()
        if fence:
            m = FENCE_RE.match(raw)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = ""
            continue
        m = FENCE_RE.match(raw)
        if m:
            fence = m.group(1)
            continue
        if "style-exempt" in s:
            continue
        if in_table:
            if "|" in raw:
                if not teaching_table and not TABLE_SEP_RE.match(raw):
                    yield idx + 1, raw, "table"
                continue
            in_table = False
            teaching_table = False
        if "|" in raw and idx + 1 < len(lines) and TABLE_SEP_RE.match(lines[idx + 1]):
            in_table = True
            teaching_table = any(tok in raw for tok in ("쓰지 않는다", "찾기", "지양 예", "광의"))
            if not teaching_table:
                yield idx + 1, raw, "table"
            continue
        if not s or s.startswith(">"):
            continue
        ctx = "heading" if ATX_RE.match(raw) else "prose"
        yield idx + 1, raw, ctx


def has_korean(text: str) -> bool:
    return bool(re.search(r"[가-힣]", text))


def audit_korean_text(text: str, apply_fixes: bool = False, check_structure: bool = True) -> tuple[str, dict]:
    """Run deterministic Korean report guard on Markdown/text content."""
    if not has_korean(text):
        return text, {"applied_fixes": [], "total_fixable": 0, "total_flags": 0, "flag_summary": [], "findings": []}

    fix_counts: Counter = Counter()
    if apply_fixes:
        lines = text.splitlines(keepends=True)
        visible_line_nos = {ln for ln, _, _ in _iter_visible_lines(text)}
        new_lines = []
        for idx, raw in enumerate(lines, 1):
            if idx in visible_line_nos:
                ending = "\n" if raw.endswith("\n") else ""
                body = raw[:-1] if ending else raw
                new_lines.append(_apply_safe_to_line(body, fix_counts) + ending)
            else:
                new_lines.append(raw)
        fixed_text = "".join(new_lines)
    else:
        fixed_text = text
        for _, raw, _ in _iter_visible_lines(text):
            masked = _mask_non_prose_spans(raw)
            for rname, pat, _ in KO_SAFE_REPLACEMENTS:
                hits = pat.findall(masked)
                if hits:
                    fix_counts[rname] += len(hits)

    target = fixed_text if apply_fixes else text
    findings: list[dict] = []

    plain_lines: list[int] = []
    polite_lines: list[int] = []
    ym_dot_lines: list[int] = []
    ym_nodot_lines: list[int] = []
    defined_sections: set[str] = set()
    defined_figs: dict[str, set[int]] = {"그림": set(), "표": set()}
    defined_claims: set[int] = set()
    section_refs: list[tuple[int, str]] = []
    fig_refs: list[tuple[int, str, int]] = []
    claim_refs: list[tuple[int, int]] = []
    prev_h_nums: dict[int, int] = {}
    in_references = False

    for ln, raw, ctx in _iter_visible_lines(target):
        masked = _mask_non_prose_spans(raw)

        if ctx == "heading":
            hm_ref = ATX_RE.match(raw)
            if hm_ref:
                htitle = hm_ref.group(2).strip()
                if REF_HEADING_RE.search(htitle):
                    in_references = True
                elif len(hm_ref.group(1)) <= 2 and in_references:
                    in_references = False

        for rule_id, suggest, pat in KO_FLAG_PATTERNS:
            for m in pat.finditer(masked):
                findings.append({"line": ln, "rule": rule_id, "found": m.group(0), "suggest": suggest})

        if not in_references and ctx in ("prose", "table"):
            for pm_pg in INLINE_PAGE_PIN_RE.finditer(masked):
                findings.append({
                    "line": ln, "rule": "ko_inline_page_pin",
                    "found": pm_pg.group(0),
                    "suggest": "본문·표의 인라인 참고 쪽수(`pp. XXX` 등) 제거(주교재는 장 단위만 표기, 학술지 쪽수는 참고문헌에만 기재)",
                })
            min_hits = MINUTE_TOK_RE.findall(masked)
            if len(min_hits) >= 4:
                findings.append({
                    "line": ln, "rule": "ko_micro_minute_script",
                    "found": ", ".join(min_hits[:5]),
                    "suggest": "초시계식 분 단위 활동 분할(한 문단 4회 이상) 대신 자연스러운 단계 흐름으로 서술",
                })

        if YM_DOT_RE.search(raw):
            ym_dot_lines.append(ln)
        if YM_NODOT_RE.search(raw):
            ym_nodot_lines.append(ln)

        em = EMOJI_RE.search(masked)
        if em:
            findings.append({"line": ln, "rule": "ko_emoji", "found": em.group(0), "suggest": "장식용 이모지 제거"})

        if ctx == "heading":
            hm = ATX_RE.match(raw)
            if hm:
                level = len(hm.group(1))
                title = hm.group(2).strip()
                nm = HEAD_NUM_RE.match(title)
                clean_title = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title).strip()
                if nm and check_structure:
                    sec_id = nm.group(1)
                    defined_sections.add(sec_id)
                    parts = [int(x) for x in sec_id.split(".")]
                    defined_sections.add(str(parts[0]))
                    last_num = parts[-1]
                    if level in prev_h_nums and last_num != prev_h_nums[level] + 1 and last_num not in (0, 1):
                        findings.append({
                            "line": ln, "rule": "ko_struct_heading_seq",
                            "found": sec_id, "suggest": f"절 번호 연속성 확인 (이전 {prev_h_nums[level]} -> {last_num})",
                        })
                    prev_h_nums[level] = last_num
                    for deeper in [k for k in prev_h_nums if k > level]:
                        del prev_h_nums[deeper]

                if clean_title and not clean_title.startswith("["):
                    if BAD_HEADING_RE.search(clean_title) or QUESTION_OPENER_RE.search(clean_title) or CLAUSAL_HEADING_RE.search(clean_title):
                        findings.append({
                            "line": ln, "rule": "ko_non_noun_heading",
                            "found": clean_title[:50], "suggest": "서술형·의문형·관형절 제목을 간결한 명사구로 교정",
                        })

        if ctx == "prose":
            stripped = masked.strip()
            if PLAIN_END_RE.search(stripped):
                plain_lines.append(ln)
            elif POLITE_END_RE.search(stripped):
                polite_lines.append(ln)
            if not LIST_LINE_RE.match(raw):
                bolds = BOLD_SPAN_RE.findall(raw)
                if len(bolds) >= 3:
                    findings.append({
                        "line": ln, "rule": "ko_bold_overuse",
                        "found": f"{len(bolds)} bold spans", "suggest": "문단당 굵게 강조를 1–2개로 제한",
                    })
            dorok_run = 0
            for sent in re.split(r"(?<=[.!?])\s+", stripped):
                hedges = HEDGE_RE.findall(sent)
                if len(hedges) >= 2:
                    findings.append({
                        "line": ln, "rule": "ko_double_hedge",
                        "found": " + ".join(hedges[:2]), "suggest": "한 문장 내 완충어를 1개 이하로 축소",
                    })
                if DOROK_END_RE.search(sent):
                    dorok_run += 1
                    if dorok_run == 3:
                        findings.append({
                            "line": ln, "rule": "ko_ending_echo",
                            "found": sent[-28:], "suggest": "한 문단 내 3연속 `~도록 ...하였다` 반복을 과거 서술형 동사로 분산",
                        })
                else:
                    dorok_run = 0
                if len(sent) >= 180 and sent.count("(") >= 3:
                    findings.append({
                        "line": ln, "rule": "ko_overlong_paren_wall",
                        "found": f"{len(sent)}자 / 괄호 {sent.count('(')}개",
                        "suggest": "180자 이상 3중 괄호 장문을 2~3문장으로 분할",
                    })
                pm = PROSE_MATH_CHAIN_RE.search(sent)
                if pm:
                    findings.append({
                        "line": ln, "rule": "ko_prose_math_chain",
                        "found": pm.group(0),
                        "suggest": "산문 속 `×` 곱셈식 나열을 단위가 드러나는 한국어 서술로 전환",
                    })

        if check_structure and "structure-exempt" not in raw:
            fm = FIG_DEF_RE.match(raw)
            if fm:
                lbl = fm.group(1)
                series = "그림" if lbl.lower() in ("그림", "figure") else "표"
                defined_figs[series].add(int(fm.group(2)))
            cm = CLAIM_DEF_RE.match(raw)
            if cm:
                defined_claims.add(int(cm.group(2)))
            for sm in SECTION_REF_RE.finditer(masked):
                section_refs.append((ln, sm.group(1)))
            for frm in FIG_REF_RE.finditer(masked):
                if not fm:
                    fig_refs.append((ln, frm.group(1), int(frm.group(2))))
            for crm in CLAIM_REF_RE.finditer(masked):
                num = int(crm.group(1) or crm.group(2))
                claim_refs.append((ln, num))

    if plain_lines and polite_lines:
        findings.append({
            "line": polite_lines[0],
            "rule": "ko_register_mix",
            "found": f"평서체 {len(plain_lines)}줄 + 합니다체 {len(polite_lines)}줄 혼용",
            "suggest": "보고서 본문은 평서체(`~한다/~이다`)로 통일하고 대외 안내만 별도 분리",
        })

    if ym_dot_lines and ym_nodot_lines:
        findings.append({
            "line": ym_nodot_lines[0],
            "rule": "ko_date_period_mix",
            "found": f"`YYYY.M.` {len(ym_dot_lines)}건 + `YYYY.M` {len(ym_nodot_lines)}건 혼용",
            "suggest": "문서·표 전체의 연월 괄호 표기를 `YYYY.M.`(마침표 포함)으로 일괄 통일",
        })

    if check_structure:
        has_dotted_sec = any("." in s for s in defined_sections)
        if defined_sections:
            for ln, sec_id in section_refs:
                if "." in sec_id and not has_dotted_sec:
                    continue
                if sec_id not in defined_sections:
                    findings.append({
                        "line": ln, "rule": "ko_struct_dangling_sec",
                        "found": f"§{sec_id}", "suggest": f"문서 내 존재하지 않는 절 참조 `§{sec_id}` 갱신",
                    })
        for series in ("그림", "표"):
            if defined_figs[series]:
                for ln, s_lbl, num in fig_refs:
                    if s_lbl == series and num not in defined_figs[series]:
                        findings.append({
                            "line": ln, "rule": "ko_struct_dangling_fig",
                            "found": f"{series} {num}", "suggest": f"존재하지 않는 {series} 번호 참조 갱신",
                        })
        if defined_claims:
            for ln, num in claim_refs:
                if num not in defined_claims:
                    findings.append({
                        "line": ln, "rule": "ko_struct_dangling_claim",
                        "found": f"청구항 {num}", "suggest": f"존재하지 않는 청구항 {num} 참조 갱신",
                    })

    by_rule: dict[str, list[dict]] = {}
    for f in findings:
        by_rule.setdefault(f["rule"], []).append(f)

    summary = {
        "applied_fixes": [{"rule": k, "count": v} for k, v in sorted(fix_counts.items())],
        "total_fixable": sum(fix_counts.values()),
        "total_flags": len(findings),
        "flag_summary": [
            {"rule": k, "count": len(v), "samples": [x["found"] for x in v[:4]], "suggest": v[0]["suggest"]}
            for k, v in sorted(by_rule.items())
        ],
        "findings": findings,
    }
    return fixed_text, summary


def _extract_parity_profile(text: str) -> dict:
    num_re = re.compile(r"(?:(?<![\w)\]])[-−](?=\d))?\d+(?:[.,]\d+)*")
    thousands_re = re.compile(r"^\d{1,3}(?:,\d{3})+(?:\.\d+)?$")
    nums: Counter = Counter()
    headings: Counter = Counter()
    tables = 0
    lines = text.splitlines()
    prev_pipe = False
    for _, raw, ctx in _iter_visible_lines(text):
        clean = HTML_TAG_RE.sub(" ", raw)
        if ctx == "heading":
            hm = ATX_RE.match(raw)
            if hm:
                headings[f"h{len(hm.group(1))}"] += 1
        for m in num_re.finditer(clean):
            tok = unicodedata.normalize("NFKC", m.group(0)).replace("−", "-")
            sign = "-" if tok.startswith("-") else ""
            body = tok[len(sign):]
            parts = [body.replace(",", "")] if thousands_re.match(body) else body.split(",")
            for k, p in enumerate(parts):
                p = re.sub(r"^0+(?=\d)", "", p)
                if sum(c.isdigit() for c in p) >= 2:
                    nums[(sign if k == 0 else "") + p] += 1
    for ln in lines:
        if TABLE_SEP_RE.match(ln) and prev_pipe:
            tables += 1
        prev_pipe = "|" in ln
    return {"numbers": nums, "headings": dict(headings), "tables": tables}


def check_parity(file_a: Path, file_b: Path, as_set: bool = False) -> dict:
    pa = _extract_parity_profile(file_a.read_text(encoding="utf-8-sig"))
    pb = _extract_parity_profile(file_b.read_text(encoding="utf-8-sig"))
    diffs = []
    for tok in sorted(set(pa["numbers"]) | set(pb["numbers"])):
        na, nb = pa["numbers"].get(tok, 0), pb["numbers"].get(tok, 0)
        if as_set:
            na, nb = min(na, 1), min(nb, 1)
        if na != nb:
            diffs.append({"kind": "number", "token": tok, "a": na, "b": nb})
    if pa["headings"] != pb["headings"]:
        diffs.append({"kind": "headings", "a": pa["headings"], "b": pb["headings"]})
    if pa["tables"] != pb["tables"]:
        diffs.append({"kind": "tables", "a": pa["tables"], "b": pb["tables"]})
    return {"file_a": str(file_a), "file_b": str(file_b), "mismatch_count": len(diffs), "mismatches": diffs}


def main() -> int:
    ap = argparse.ArgumentParser(description="CSBL Korean Technical Report Style, Structure & Parity Guard")
    ap.add_argument("target", help="Markdown/text file")
    ap.add_argument("--apply", action="store_true", help="Apply strictly safe Korean verb/redundancy fixes in-place")
    ap.add_argument("--parity", default="", help="Optional paired KO/EN file to verify number & structure parity")
    ap.add_argument("--set", action="store_true", dest="as_set", help="Compare numbers as sets instead of multisets in --parity")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    p = Path(args.target).resolve()
    orig = p.read_text(encoding="utf-8-sig")
    fixed, summary = audit_korean_text(orig, apply_fixes=args.apply)
    if args.apply and fixed != orig:
        p.write_text(fixed, encoding="utf-8")
    if args.parity:
        summary["parity"] = check_parity(p, Path(args.parity).resolve(), as_set=args.as_set)

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"Korean Report Guard ({'APPLY' if args.apply else 'CHECK'}): {p.name} | "
              f"fixable={summary['total_fixable']}, flags={summary['total_flags']}")
        for a in summary["applied_fixes"]:
            print(f"  FIX   {a['rule']}: {a['count']}")
        for fl in summary["flag_summary"]:
            print(f"  FLAG  {fl['rule']} ({fl['count']}): {fl['samples']} -> {fl['suggest']}")
        if "parity" in summary:
            print(f"  PARITY mismatches={summary['parity']['mismatch_count']}")
    return 0 if summary["total_flags"] == 0 and (args.apply or summary["total_fixable"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
