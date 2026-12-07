# GEMINI.md — CSBL Skills Navigation (Antigravity / Gemini)

30 cross-LLM `csbl-*` skills (`skills/`), Antigravity plugin support, and unified `csbl` CLI (`bin/csbl`).

- **Install**: `agy plugin install https://github.com/jyryu3161/csbl_skills` (or `bash install.sh --antigravity`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Self-Bias & Review Guard**: Gemini self-judging averages `+4.25` to `+6.85 pts` above Peer-2. Always run `csbl guard <dir> --apply` (EN+KO), `csbl ref-check <target>` whenever references/citations/BibTeX appear (live Crossref/PubMed/OpenAlex/arXiv existence + metadata check), `csbl template-check` whenever a reference form/template is given, and Peer-2 blind judging (`csbl run --mode compare` / `csbl refine`).
- **Model Defaults & Sync**: Keep `CSBL_GEMINI_GEN_MODEL=gemini-4-neon-medium` in `.env`; sync cross-project skill updates safely via `csbl sync --push` (`csbl sync --pull` on other PCs).
