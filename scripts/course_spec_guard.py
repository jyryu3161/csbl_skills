#!/usr/bin/env python3
"""course_spec_guard — Pre-flight schema validator & post-draft consistency guard
for university course development proposals, result reports, and syllabi.

Enforces Rule R13 (`docs/RULE_ENFORCEMENT_TABLE.md`):
  1. Required human-decided intake fields (opening semester, target grade/semester,
     credits/hours, grading criteria & percentages summing to exactly 100%,
     formative assessment policy, AI policy) MUST be settled before drafting.
  2. Generated course drafts MUST match the locked opening semester and grading
     percentages with zero conflicting semester/legacy grading leftovers.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_STR_FIELDS = [
    ("opening_semester", "개설 예정 학년도·학기(예: 2027학년도 2학기)"),
    ("target_grade_semester", "대상 학년·학기(예: 3학년 2학기)"),
    ("credits_hours", "학점·시수(예: 3학점 3시간)"),
    ("formative_policy", "형성평가·중간점검 운영 방식"),
    ("ai_policy", "생성형 AI 활용·금지 규정"),
]

PLACEHOLDER_RE = re.compile(r"^(?:tbd|todo|n/?a|none|미정|확인\s*필요|추후\s*결정|\?+|○+|x+)$", re.I)
REF_SPLIT_RE = re.compile(r"^\s*#{1,3}\s*(?:[ⅠⅡⅢⅣ]+\.\s*)?(?:참고문헌|References)\b", re.M | re.I)


def validate_course_spec(spec: dict) -> list[dict]:
    """Validate that mandatory pre-flight course intake survey fields are settled."""
    issues: list[dict] = []
    if not isinstance(spec, dict):
        return [{"rule": "course_spec_invalid", "msg": "course_spec must be a JSON object"}]

    for key, label in REQUIRED_STR_FIELDS:
        val = str(spec.get(key, "") or "").strip()
        if not val or PLACEHOLDER_RE.match(val) or "○○" in val:
            issues.append({
                "rule": "course_intake_unsettled",
                "field": key,
                "msg": f"필수 사전 설문 항목 미확정: {key} ({label}) — 집필 전 사용자에게 확인 필요",
            })

    opening = str(spec.get("opening_semester", "") or "")
    if opening and not re.search(r"[12]학기|계절학기", opening):
        issues.append({
            "rule": "course_semester_ambiguous",
            "field": "opening_semester",
            "msg": f"개설 학기 명시 불분명: '{opening}' (1학기/2학기/계절학기 중 명시 필요)",
        })

    weights = spec.get("grading_weights")
    if not isinstance(weights, dict) or not weights:
        issues.append({
            "rule": "course_grading_missing",
            "field": "grading_weights",
            "msg": "평가 항목 및 반영 비율(%) 미확정 — 집필 전 사용자 설문으로 확정 필요",
        })
    else:
        total = 0.0
        for item, pct in weights.items():
            if not str(item).strip():
                issues.append({"rule": "course_grading_invalid", "field": "grading_weights", "msg": "빈 평가 항목명"})
                continue
            try:
                num = float(pct)
            except (TypeError, ValueError):
                issues.append({
                    "rule": "course_grading_invalid",
                    "field": "grading_weights",
                    "msg": f"평가 비율 숫자 오류: {item}={pct}",
                })
                continue
            if num <= 0 or num > 100:
                issues.append({
                    "rule": "course_grading_invalid",
                    "field": "grading_weights",
                    "msg": f"평가 비율 범위 오류(0<p<=100): {item}={num}%",
                })
            total += num
        if abs(total - 100.0) > 1e-6:
            issues.append({
                "rule": "course_grading_sum_not_100",
                "field": "grading_weights",
                "msg": f"평가 비율 합계가 100%가 아님: 합계 {total:g}% ({weights})",
            })

    return issues


def _strip_references(text: str) -> str:
    m = REF_SPLIT_RE.search(text)
    return text[:m.start()] if m else text


def audit_draft_against_spec(spec: dict, draft_text: str) -> list[dict]:
    """Verify a course proposal/report/syllabus draft matches the locked course_spec."""
    issues = validate_course_spec(spec)
    if issues:
        return issues

    body = _strip_references(draft_text)
    opening = str(spec["opening_semester"]).strip()
    if opening not in body:
        issues.append({
            "rule": "course_draft_missing_semester",
            "field": "opening_semester",
            "msg": f"본문에 확정 개설 시기 '{opening}' 누락",
        })

    # Detect opposite semester conflict for the same opening year/grade
    yr_m = re.search(r"(20\d{2})학년도\s*([12])학기", opening)
    if yr_m:
        yr, sem = yr_m.group(1), yr_m.group(2)
        opp_sem = "1" if sem == "2" else "2"
        # Allow unselected Form 2 checkbox `□ YYYY학년도 N학기`, block selected `■` or body prose
        body_no_unselected = re.sub(rf"□\s*{yr}학년도\s*{opp_sem}학기", "", body)
        if re.search(rf"{yr}학년도\s*{opp_sem}학기|{yr}-{opp_sem}\b|매년\s*{opp_sem}학기", body_no_unselected):
            issues.append({
                "rule": "course_draft_semester_conflict",
                "field": "opening_semester",
                "msg": f"확정 학기({yr}학년도 {sem}학기)와 충돌하는 반대 학기({opp_sem}학기) 표기 잔존",
            })

    grade_m = re.search(r"([1-4])학년\s*([12])학기", str(spec["target_grade_semester"]))
    if grade_m:
        gr, sem = grade_m.group(1), grade_m.group(2)
        opp_sem = "1" if sem == "2" else "2"
        if re.search(rf"{gr}학년\s*{opp_sem}학기", body):
            issues.append({
                "rule": "course_draft_grade_semester_conflict",
                "field": "target_grade_semester",
                "msg": f"확정 대상({gr}학년 {sem}학기)과 충돌하는 '{gr}학년 {opp_sem}학기' 표기 잔존",
            })

    for item, pct in spec["grading_weights"].items():
        pct_str = f"{int(pct)}%" if float(pct).is_integer() else f"{pct:g}%"
        if item not in body:
            issues.append({
                "rule": "course_draft_missing_grading_item",
                "field": "grading_weights",
                "msg": f"본문에 확정 평가 항목 '{item}' 누락",
            })
        if pct_str not in body:
            issues.append({
                "rule": "course_draft_missing_grading_pct",
                "field": "grading_weights",
                "msg": f"본문에 확정 평가 비율 '{item} {pct_str}' 누락",
            })

    for legacy in spec.get("forbidden_legacy_terms") or []:
        tok = str(legacy).strip()
        if tok and tok in body:
            issues.append({
                "rule": "course_draft_legacy_conflict",
                "field": "forbidden_legacy_terms",
                "msg": f"금지된 구 평가/명세 잔재 발견: '{tok}'",
            })

    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description="CSBL Course Intake Spec & Draft Consistency Guard (R13)")
    ap.add_argument("--spec", required=True, help="Path to locked course_spec.json")
    ap.add_argument("--draft", default="", help="Optional path to course proposal/report/syllabus Markdown")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
    if args.draft:
        draft_text = Path(args.draft).read_text(encoding="utf-8-sig")
        issues = audit_draft_against_spec(spec, draft_text)
    else:
        issues = validate_course_spec(spec)

    if args.json:
        print(json.dumps({"ok": not issues, "issue_count": len(issues), "issues": issues}, ensure_ascii=False, indent=2))
    else:
        mode = "SPEC+DRAFT" if args.draft else "SPEC"
        print(f"Course Spec Guard ({mode}): {'PASS' if not issues else f'FAIL ({len(issues)} issues)'}")
        for it in issues:
            print(f"  FAIL  [{it['rule']}] {it['msg']}")
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
