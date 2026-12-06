# GEMINI.md — CSBL Skills Navigation (Antigravity / Gemini)

25 cross-LLM `csbl-*` skills (`skills/`), Antigravity plugin support, and unified `csbl` CLI (`bin/csbl`).

- **Install**: `agy plugin install https://github.com/jyryu3161/csbl_skills` (or `bash install.sh --antigravity`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Self-Bias & Review Guard**: Gemini self-judging averages `+5.0` to `+8.75 pts` above Peer-2. Always verify with `csbl guard <dir> --apply`, `docs/NEGATIVE_RULE_LEDGER.md`, and Peer-2 blind judging (`csbl run --mode compare` / `csbl refine`).
- **Model Defaults**: `CSBL_GEMINI_GEN_MODEL=gemini-4-neon-high`, `CSBL_GEMINI_JUDGE_MODEL=gemini-4-neon-medium` in `.env`.
