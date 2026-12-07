# AGENTS.md — CSBL Skills Navigation (OpenAI Codex)

30 cross-LLM `csbl-*` skills (`skills/`), native Codex plugin (`.codex-plugin/plugin.json`), and unified `csbl` CLI (`bin/csbl`).

- **Install**: `codex plugin marketplace add jyryu3161/csbl_skills && codex plugin add csbl-skills@csbl-skills` (or `bash install.sh --codex`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Review & Guardrails**: Run `csbl guard <dir> --apply` (EN+KO) before judging; for ANY deliverable with references/citations/BibTeX, MUST verify real reference existence via `csbl ref-check <target>` (Crossref/PubMed/OpenAlex/DataCite/arXiv — never rely on memory or fake a pass when offline); when a reference template file is supplied, MUST run `csbl template-check` and visually inspect side-by-side rendered PNGs; respect `docs/NEGATIVE_RULE_LEDGER.md`.
- **Cross-Project Sync & Evolution**: From any project, sync generalized skill fixes via `csbl sync --push` (`csbl sync --pull` on other PCs); distill 95+ winners via `csbl distill` + `csbl evolve --apply --push`.
