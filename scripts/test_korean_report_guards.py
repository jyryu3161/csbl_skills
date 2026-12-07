#!/usr/bin/env python3
"""Behavioral proof tests for Korean Report Guard (`ko_report_guard.py`) and
Template Fidelity Placeholder Detector (`template_fidelity.py`).
Executed automatically inside `csbl verify --strict`.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import ko_report_guard as krg  # noqa: E402
import template_fidelity as tf  # noqa: E402


class KoreanReportGuardTests(unittest.TestCase):
    def test_safe_verb_and_redundancy_autofix_preserves_code_and_quotes(self):
        src = (
            "# 1. 결과 요약\n\n"
            "모델 학습이 완료됐고 정확도가 향상됐다.\n"
            "성능을 개선하기 위한 목적으로 검증을 했다.\n"
            '인용문 "모델이 완료됐다"와 코드 `x = "했다"`는 변경하지 않는다.\n'
        )
        fixed, rep = krg.audit_korean_text(src, apply_fixes=True)
        self.assertIn("완료되었고 정확도가 향상되었다.", fixed)
        self.assertIn("개선하려면 검증을 하였다.", fixed)
        self.assertIn('"모델이 완료됐다"', fixed)
        self.assertIn('`x = "했다"`', fixed)
        self.assertGreaterEqual(rep["total_fixable"], 4)

    def test_catches_register_mix_colloquial_headings_chat_and_dangling_refs(self):
        src = (
            "## 1. 왜 점수가 떨어졌는가\n\n"
            "본 문서는 내부 검토용 자료이다.\n"
            "솔버가 자주 죽고 값이 튄다.\n"
            "전체적으로 확인을 마쳤습니다.\n"
            "결과는 §3과 표 2에 정리하였다.\n"
            "도움이 되었기를 바랍니다.\n\n"
            "표 1. 검증 결과.\n"
        )
        _, rep = krg.audit_korean_text(src, apply_fixes=False)
        rules = {f["rule"] for f in rep["findings"]}
        self.assertIn("ko_non_noun_heading", rules)
        self.assertIn("ko_meta_self_desc", rules)
        self.assertIn("ko_colloquial_metaphor", rules)
        self.assertIn("ko_register_mix", rules)
        self.assertIn("ko_chat_residue", rules)
        self.assertIn("ko_struct_dangling_sec", rules)
        self.assertIn("ko_struct_dangling_fig", rules)

    def test_clean_formal_korean_report_passes_with_zero_findings(self):
        src = (
            "## 1. 검증 결과 및 기준 변경\n\n"
            "2분기 내부 교차검증 R²는 0.812(실측)로 기준 모델(0.748, 실측)보다 0.064 높았다.\n"
            "세부 수치는 §1 및 표 1에 정리하였다.\n\n"
            "표 1. 내부 검증 성능 요약.\n"
        )
        _, rep = krg.audit_korean_text(src, apply_fixes=False)
        self.assertEqual(rep["total_fixable"], 0)
        self.assertEqual(rep["total_flags"], 0)

    def test_template_placeholder_detector_flags_leftover_guidance(self):
        hits = tf.find_leftover_placeholders("과제명: ○○○ (작성요령: 파란색 글씨 삭제 후 입력)")
        rules = {h["rule"] for h in hits}
        self.assertIn("template_guidance_ko", rules)
        self.assertIn("blank_circles", rules)
        self.assertEqual(tf.find_leftover_placeholders("CSBL 2차년도 연구과제 결과보고서 (2026년 12월)"), [])

    def test_catches_ai_slop_echoes_compressed_coinages_and_date_mix(self):
        src = (
            "## 1. 운영 설계\n\n"
            "실제 키와 홈을 미마운트하고 실행하도록 하였다. "
            "오류 로그는 별도 파일에 기록하도록 정하였다. "
            "최종 산출물은 자동 테스트로 검증하도록 구성하였다.\n"
            "조사 범위에서 정규 교과는 확인되지 않은 것으로 파악되었다.\n"
            "선행 연구에 근거해 근거 부재 시 보류하며, 2건 × 2조건 × 5회를 실행하였다.\n"
            "연구 에이전트는 딥리서치(Grootendorst & Alammar, 2026)를 단순화해 오케스트레이터가 "
            "위키 목차를 우선 조회하고 부족한 근거만 도구화 패턴(단계 제한 적용; pp.299–300)의 "
            "PubMed와 경로(Reactome과 g:Profiler 우선, KEGG 학술·초당 3회 이하·캐시) "
            "서브에이전트에 위임한 뒤 검증된 응답을 종합 문서로 위키에 다시 반영하였다.\n\n"
            "| 정책 | 시기 |\n| --- | --- |\n"
            "| 국가전략(2025.11.) | 시행 |\n"
            "| 인력조사(2024.12) | 참고 |\n"
        )
        _, rep = krg.audit_korean_text(src, apply_fixes=False)
        rules = {f["rule"] for f in rep["findings"]}
        self.assertIn("ko_ai_compressed_prefix", rules)
        self.assertIn("ko_ending_echo", rules)
        self.assertIn("ko_double_passive", rules)
        self.assertIn("ko_dup_word_echo", rules)
        self.assertIn("ko_prose_math_chain", rules)
        self.assertIn("ko_overlong_paren_wall", rules)
        self.assertIn("ko_date_period_mix", rules)


if __name__ == "__main__":
    unittest.main()
