# CLAUDE.md — CSBL Skills Navigation (Claude Code)

30 cross-LLM `csbl-*` skills (`skills/`), 5 plugin slash commands (`commands/`), and unified `csbl` CLI (`bin/csbl`).

- **Install**: `claude plugin marketplace add jyryu3161/csbl_skills && claude plugin install csbl-skills@csbl-skills` (or `bash install.sh --claude`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Review & Guardrails**: Run `csbl guard <dir> --apply` (EN+KO) before judging; for ANY deliverable with references/citations/BibTeX, MUST verify real reference existence via `csbl ref-check <target>` (Crossref/PubMed/OpenAlex/DataCite/arXiv — never rely on memory or fake a pass when offline); when a reference template file is supplied, MUST run `csbl template-check` and visually inspect side-by-side rendered PNGs; respect `docs/NEGATIVE_RULE_LEDGER.md`.
- **Claude Defaults**: Keep `CSBL_CLAUDE_MODEL=sonnet` and `CSBL_CLAUDE_EFFORT=medium` in `.env` (avoids Opus `[bio]` blocks & `xhigh` timeouts).
- **Cross-Project Sync**: From any project session, patch generalized skill rules and push safely via `csbl sync` / `/csbl-sync` (never leak private data or copy skills locally).
