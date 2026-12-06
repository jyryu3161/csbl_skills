#!/usr/bin/env python3
"""refine_loop — Commercial-grade multi-round (2-3 rounds) automated checklist refinement loop
with Safe Best-Round Checkpointing & Automatic Rollback (guaranteed monotonic non-regression).

Takes an existing Round 1 artifact + its 3-LLM judge issues (`_eval/judge_*.json`),
hands the concrete defect checklist back to the generator agent (claude / codex / gemini) to patch
in-place WITHOUT rewriting from scratch, re-renders, re-evaluates, and automatically restores the
highest-scoring Peer-2 checkpoint if any later round regresses!

Usage:
  python3 scripts/refine_loop.py --kind deck|report_bundle|proposal_figure|interactive_html|manuscript|pi_document \
      --run-dir <dir> --facts <facts.md> --generator claude|codex|gemini \
      [--max-rounds 3] [--target 95.0] [--timeout 600]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_loader  # noqa: E402

REPO = env_loader.repo_root()
EVAL_SCRIPT = REPO / "scripts" / "eval_benchmark.py"
SKIP_SNAPSHOT_PREFIXES = ("_", ".")


def snapshot_deliverables(run_dir: Path, dst_dir: Path) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    for item in run_dir.iterdir():
        if item.name.startswith(SKIP_SNAPSHOT_PREFIXES) or item.name == "refine_history.json":
            continue
        target = dst_dir / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        elif item.is_file():
            shutil.copy2(item, target)


def restore_deliverables(src_dir: Path, run_dir: Path) -> None:
    if not src_dir.is_dir():
        return
    for item in src_dir.iterdir():
        target = run_dir / item.name
        if item.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(item, target)
        elif item.is_file():
            shutil.copy2(item, target)


def collect_issues(eval_dir: Path) -> list[str]:
    lines = []
    auto_p = eval_dir / "auto.json"
    if auto_p.exists():
        auto = json.loads(auto_p.read_text(encoding="utf-8"))
        for i in auto.get("issues", []):
            lines.append(f"- [AUTO/{i.get('severity', 'Med')}] {i.get('msg')}")
    for j in ("claude", "codex", "gemini"):
        jp = eval_dir / f"judge_{j}.json"
        if not jp.exists():
            continue
        jd = json.loads(jp.read_text(encoding="utf-8"))
        for i in jd.get("issues", []):
            if i.get("severity") in ("High", "Med"):
                lines.append(f"- [{j.upper()}/{i.get('severity')}] ({i.get('where', '')}) {i.get('msg')} -> 수정: {i.get('fix', '')}")
    return lines


def call_refiner(agent: str, kind: str, run_dir: Path, facts: str, issues: list[str], round_idx: int, timeout: int = 600) -> int:
    checklist = "\n".join(issues[:18]) if issues else "- 세부 가독성·정렬·수치 정확도를 최종 95점+ 수준으로 다듬으세요."
    manuscript_guard = (
        "\n3. [논문 원고 절대 가드] 원문에 없는 감사(audit)식 메타 문장('were not documented', 'could not be verified', 'remains to be tested' 등)을 논문 본문에 절대 삽입하지 마십시오. 원문 미기재 항목이나 저자 확인 필요 사항은 오직 `editorial_notes.md`(Translator Verification Table)에만 기록하고, 본문은 원저자의 의미·헤지 강도·자연스러운 저널 문체만 100% 보존하십시오."
        if kind == "manuscript"
        else ""
    )
    prompt = f"""현재 폴더(`{run_dir}`)의 기존 산출물과 빌드 소스를 **처음부터 다시 짜지 말고**, 아래 Round {round_idx - 1} 블라인드 3-LLM 심사 지적 체크리스트를 모두 해결하도록 정밀 수정·재빌드하세요.

[기준 사실표] `{facts}`
[해결할 지적 체크리스트]
{checklist}

[수정 원칙]
1. 기존 파일명과 잘된 구조는 유지하되 지적된 결함(겹침·잘림·작은 글자·모바일 420px 넘침·수치 불일치·문체 지적)을 코드/HTML/SVG/HWPX/PPTX/Markdown에서 직접 수정하세요.
2. 재빌드 후 자동 검증 스크립트를 실행해 결함 0을 확인하십시오(시각 산출물 PPTX/HWPX/SVG/HTML인 경우 `_self_check/` PNG 미리보기를 눈으로 확인; 논문/문서인 경우 `audit_manuscript_style.py --strict` 또는 수치·금지어·구조 감사 통과 확인). 종료 전 임시 테스트 파일이 메인 산출물을 덮어쓰지 않도록 유지하십시오.{manuscript_guard}"""

    try:
        if agent == "claude":
            model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
            cmd = ["claude", "-p", "--model", model, "--dangerously-skip-permissions", "--add-dir", str(REPO), "--output-format", "text"]
            r = subprocess.run(cmd, input=prompt, cwd=str(run_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "codex":
            cmd = ["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", "--ephemeral", "-C", str(run_dir), "-"]
            r = subprocess.run(cmd, input=prompt, cwd=str(run_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "gemini":
            cli = env_loader.find_gemini_cli() or "agy"
            model = os.environ.get("CSBL_GEMINI_GEN_MODEL", "gemini-4-neon-high")
            if os.path.basename(cli) == "agy":
                cmd = [cli, "--model", model, "--dangerously-skip-permissions", "--disable-slash-commands", "--output-format", "text", "--add-dir", str(REPO), "-p", prompt]
            else:
                cmd = [cli, "-p", prompt]
            r = subprocess.run(cmd, cwd=str(run_dir), text=True, capture_output=True, timeout=timeout, check=False)
        else:
            raise ValueError(agent)
        (run_dir / f"_refine_r{round_idx}_{agent}.log").write_text((r.stdout or "") + "\n" + (r.stderr or ""), encoding="utf-8")
        return r.returncode
    except subprocess.TimeoutExpired:
        print(f"  WARN: refiner `{agent}` timed out after {timeout}s; proceeding to evaluate updated files on disk.", file=sys.stderr)
        return 124


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=["report_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--generator", required=True, choices=["claude", "codex", "gemini"])
    ap.add_argument("--max-rounds", type=int, default=3)
    ap.add_argument("--target", type=float, default=95.0)
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    best_ckpt = run_dir / "_best_checkpoint"
    best_eval_ckpt = run_dir / "_best_eval"
    best_key = (-1, -1.0)  # (is_zero_high, total_peer)
    best_round = 0
    history = []

    for rd in range(1, args.max_rounds + 1):
        ev_dir = run_dir / "_eval"
        summary_p = ev_dir / "summary.json"
        if rd == 1 and summary_p.exists():
            s = json.loads(summary_p.read_text(encoding="utf-8"))
        else:
            if rd > 1:
                issues = collect_issues(ev_dir)
                print(f"\n[Round {rd}] Refining with {args.generator} ({len(issues)} checklist items)...", flush=True)
                call_refiner(args.generator, args.kind, run_dir, args.facts, issues, rd, args.timeout)
            subprocess.run([
                sys.executable, str(EVAL_SCRIPT),
                "--kind", args.kind, "--run-dir", str(run_dir),
                "--facts", args.facts, "--generator", args.generator,
                "--candidate-label", f"REFINE-R{rd}", "--judges", "claude,codex,gemini",
            ], check=False)
            s = json.loads(summary_p.read_text(encoding="utf-8"))

        snap = run_dir / f"_round{rd}_eval"
        if snap.exists():
            shutil.rmtree(snap)
        shutil.copytree(ev_dir, snap)

        peer = float(s.get("total_peer") or 0.0)
        highs = int(s.get("auto_high_issues") or 0)
        cand_key = (1 if highs == 0 else 0, peer)
        improved = cand_key >= best_key
        if improved:
            best_key = cand_key
            best_round = rd
            snapshot_deliverables(run_dir, best_ckpt)
            if best_eval_ckpt.exists():
                shutil.rmtree(best_eval_ckpt)
            shutil.copytree(ev_dir, best_eval_ckpt)
        else:
            print(f"  [Rollback Guard] Round {rd} regressed (Peer-2 {peer} < best {best_key[1]} from Round {best_round}); restoring best checkpoint.", flush=True)
            restore_deliverables(best_ckpt, run_dir)
            if ev_dir.exists():
                shutil.rmtree(ev_dir)
            shutil.copytree(best_eval_ckpt, ev_dir)

        history.append({
            "round": rd,
            "auto": s.get("auto_score"),
            "peer_total": peer,
            "all3_total": s.get("total_all3"),
            "judges": s.get("judge_scores"),
            "bias": s.get("self_bias_delta"),
            "kept_as_best": improved,
            "active_best_round": best_round,
            "active_best_peer": best_key[1],
        })
        print(f"[Round {rd}] auto={s.get('auto_score')} peer={peer} all3={s.get('total_all3')} best=R{best_round}({best_key[1]})", flush=True)
        if best_key[0] == 1 and best_key[1] >= args.target:
            print(f"PASS at Round {rd}: Peer-2 {best_key[1]} >= {args.target}", flush=True)
            break

    (run_dir / "refine_history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
