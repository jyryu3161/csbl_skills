---
description: "Run any csbl-* skill identically across Claude Code, OpenAI Codex, and Antigravity (Gemini), score blindly, and pick the Peer-2 winner"
---

Use `csbl compare` (`scripts/run_3llm_compare.py`) — or `csbl manuscript` (`skills/csbl-academic-paper-style-editor/scripts/run_3llm_manuscript_loop.py`) for papers — to execute `$ARGUMENTS` identically across `claude`, `codex`, and `gemini`:

1. Confirm target `csbl-*` skill, `--kind`, `brief.md`, and verified `facts.md` (run `csbl research` first if facts are missing).
2. Run all 3 LLMs in parallel and evaluate all 3 blindly with 3 judges (`All-3`, `Peer-2`, `Self-Bias Δ`).
3. Present a clear side-by-side scoreboard, highlight each model's strengths/issues, and recommend the **Peer-2 winner** as the base template for optional Round 2–3 refinement (`csbl refine`).
