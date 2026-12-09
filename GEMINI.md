# GEMINI.md — CSBL Skills Navigation (Antigravity / Gemini)

33 cross-LLM `csbl-*` skills (`skills/`), Antigravity plugin support, and unified `csbl` CLI (`bin/csbl`).

- **Install**: `agy plugin install https://github.com/jyryu3161/csbl_skills` (or `bash install.sh --antigravity`).
- **Workflow & Scoping**: Follow `docs/PREFLIGHT_PROTOCOL.md` (Frontier Grilling `Q1/Q2 + ➡️`, domain research into `facts.md`, `GLOSSARY.md`).
- **Self-Bias & Review Guard**: Gemini self-judging averages `+4.25` to `+6.85 pts` above Peer-2. Always run `csbl guard <dir> --apply` (EN+KO), `csbl ref-check <target>` whenever references/citations/BibTeX appear (live Crossref/PubMed/OpenAlex/arXiv existence + metadata check), `csbl template-check` whenever a reference form/template is given, and Peer-2 blind judging (`csbl run --mode compare` / `csbl refine`).
- **CSBL style 교정 (`csbl-style-editor`, `R15`–`R18`)**: For ALL English scientific manuscript editing, KO→EN translation, or `"CSBL style 교정"` / `"CSBL 스타일 교정"` (legacy: 이상엽 교수님 스타일) requests, MUST invoke `csbl-style-editor`: run `audit_manuscript_style.py --triage` first (`LIGHT_TOUCH` `--min-retention 0.85` for already-clean drafts vs. `FULL_ALIGN` `adversarial_95_workflow.py` with `exemplar_loader.py` full-body Review/Research exemplars), enforce `audit_manuscript_style.py --strict` (zero NLP-alien `corpora`, zero Intro meta-definitions, zero essayistic clichés), and attribute Track Changes strictly to `w:author="CSBL Style Editor"`.
- **Model Defaults, `pstack /correct` & Sync**: Keep `CSBL_GEMINI_GEN_MODEL=gemini-4-neon-medium` in `.env`; eliminate recurring mistakes structurally via `csbl-correct` (`csbl correct audit|mine|record`, `docs/RULE_ENFORCEMENT_TABLE.md`) and sync cross-project updates via `csbl sync --push`.
