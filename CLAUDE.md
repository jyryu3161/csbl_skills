# CLAUDE.md — CSBL Skills Navigation (Claude Code)

31 cross-LLM `csbl-*` skills (`skills/`), 6 plugin slash commands (`commands/`), and unified `csbl` CLI (`bin/csbl`).

- **Install**: `claude plugin marketplace add jyryu3161/csbl_skills && claude plugin install csbl-skills@csbl-skills` (or `bash install.sh --claude`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Review & Guardrails**: Run `csbl guard <dir> --apply` (EN+KO) before judging; for ANY deliverable with references/citations/BibTeX, MUST verify real reference existence via `csbl ref-check <target>` (Crossref/PubMed/OpenAlex/DataCite/arXiv — never rely on memory or fake a pass when offline); when a reference template file is supplied, MUST run `csbl template-check` and visually inspect side-by-side rendered PNGs; respect `docs/NEGATIVE_RULE_LEDGER.md`.
- **Claude Defaults**: Keep `CSBL_CLAUDE_MODEL=sonnet` and `CSBL_CLAUDE_EFFORT=medium` in `.env` (avoids Opus `[bio]` blocks & `xhigh` timeouts).
- **Cross-Project Sync & `pstack /correct`**: Encode recurring mistakes at the highest structural tier (Architecture → Schema → Lint → Proof Test, never docs-only for 2+ repeats) via `csbl-correct` / `/csbl-correct` (`csbl correct audit|mine|record`, tracked in `docs/RULE_ENFORCEMENT_TABLE.md`), then sync safely via `csbl sync` / `/csbl-sync`.
