# AGENTS.md — CSBL Skills Navigation (OpenAI Codex)

25 cross-LLM `csbl-*` skills (`skills/`), native Codex plugin (`.codex-plugin/plugin.json`), and unified `csbl` CLI (`bin/csbl`).

- **Install**: `codex plugin marketplace add jyryu3161/csbl_skills && codex plugin add csbl-skills@csbl-skills` (or `bash install.sh --codex`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Review & Guardrails**: Run `csbl guard <dir> --apply` before judging; respect `docs/NEGATIVE_RULE_LEDGER.md`; use `csbl refine` (Goldfish Triage + monotonic rollback).
- **Evolution**: Distill 95+ winners via `csbl distill`, promote via `csbl evolve --apply --push`, and validate via `csbl verify --strict`.
