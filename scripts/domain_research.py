#!/usr/bin/env python3
"""domain_research — Pre-flight domain knowledge & evidence fact-sheet generator (`facts.md`).

Compiles a verified, citation-anchored `facts.md` before drafting any proposal, report, lecture,
or manuscript so every deliverable starts from accurate quantitative metrics and regulatory status.

Usage:
  python3 scripts/domain_research.py --topic "AI NAMs hepatotoxicity & OECD QAF" \
      --out ./work/facts.md [--agent gemini|claude|codex] [--context extra_notes.md]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402


def build_research_prompt(topic: str, out_path: Path, context_txt: str) -> str:
    ctx_block = f"\n## 사용자 제공 기존 자료 (최우선 기준)\n{context_txt[:6000]}\n" if context_txt else ""
    return f"""당신은 계산시스템생물학·AI/바이오 도메인 전문 리서처입니다.
아래 주제에 대해 제안서·보고서·논문·강의 자료의 **유일한 사실 기준표(`facts.md`)**를 작성하여 `{out_path}` 파일에 저장하십시오.

## 조사 주제
{topic}
{ctx_block}
## 작성 규칙 (Zero-Hallucination Fact-Sheet)
1. **출처·연도 필수 병기**: 모든 핵심 수치·벤치마크·가이드라인 번호·법령명 옆에 출처와 연도(예: `FDA Modernization Act 2.0, 2022`, `OECD TG 497, 2021`)를 명시하십시오.
2. **법령·정책 상태 엄격 구분**: 시행 완료된 법령과 국회 계류 중·초안 단계 제도를 명확히 분리하고, 미시행 법안을 시행된 것처럼 쓰지 마십시오.
3. **참고문헌 실존 검증 및 미확인 수치 창작 절대 금지**: 기재하는 모든 논문·DOI·PMID·arXiv·URL은 실제 존재를 반드시 확인(Crossref/PubMed/OpenAlex/arXiv 또는 `csbl ref-check`)한 것만 수록하십시오. 확실하지 않거나 기억에 의존한 서지 정보·수치는 절대 추측하지 말고 `[확인 필요]`로 표시하십시오.
4. **필수 섹션 구성**:
   - `# Verified Domain Fact-Sheet: <주제>` (작성일 포함)
   - `## 1. 핵심 개념 및 용어 표준 (한/영 용어집 표)`
   - `## 2. 글로벌 및 국내 규제·정책 현황 (시행 vs 계류 구분 표)`
   - `## 3. 정량 벤치마크 및 기술 현황 (수치·단위·표본 수·출처)`
   - `## 4. 주요 방법론적 한계·교란 변수·평가위원 예상 질문`
   - `## 5. 미확인 항목 및 추가 확인 필요 리스트 ([확인 필요])`
5. AI 상투어(`혁신적·획기적·극대화`) 및 em-dash(`—`)를 사용하지 마십시오.
"""


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True, help="Research topic or domain query")
    ap.add_argument("--out", required=True, help="Output facts.md path")
    ap.add_argument("--agent", default="claude", choices=["claude", "codex", "gemini"])
    ap.add_argument("--context", default=None, help="Optional user context/notes file")
    ap.add_argument("--timeout", type=int, default=300)
    args = ap.parse_args()

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ctx_txt = Path(args.context).read_text(encoding="utf-8") if (args.context and Path(args.context).is_file()) else ""
    prompt = build_research_prompt(args.topic, out_path, ctx_txt)

    if args.agent == "claude":
        model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
        cmd = ["claude", "-p", "--model", model, "--dangerously-skip-permissions",
               "--add-dir", str(out_path.parent), "--output-format", "text"]
        r = subprocess.run(cmd, input=prompt, cwd=str(out_path.parent), text=True, capture_output=True, timeout=args.timeout, check=False)
    elif args.agent == "codex":
        cmd = ["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox",
               "--ephemeral", "-C", str(out_path.parent), "-"]
        r = subprocess.run(cmd, input=prompt, cwd=str(out_path.parent), text=True, capture_output=True, timeout=args.timeout, check=False)
    else:
        cli = env_loader.find_gemini_cli() or "agy"
        model = os.environ.get("CSBL_GEMINI_GEN_MODEL", "gemini-4-neon-high")
        if os.path.basename(cli) == "agy":
            cmd = [cli, "--model", model, "--dangerously-skip-permissions", "--disable-slash-commands",
                   "--output-format", "text", "--add-dir", str(out_path.parent), "-p", prompt]
        else:
            cmd = [cli, "-p", prompt]
        r = subprocess.run(cmd, cwd=str(out_path.parent), text=True, capture_output=True, timeout=args.timeout, check=False)

    if not out_path.is_file() and r.stdout.strip():
        out_path.write_text(r.stdout.strip() + "\n", encoding="utf-8")

    if out_path.is_file():
        print(f"Domain fact-sheet saved: {out_path} ({out_path.stat().st_size} bytes)")
        return 0
    print(f"Failed to generate facts.md (rc={r.returncode}): {r.stderr[-400:]}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
