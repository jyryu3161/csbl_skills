---
description: "Sync skill bugfixes or generalized lessons from any project session back to csbl_skills (+ leak guard, verify, optional GitHub push)"
---

Synchronize cross-session `csbl-*` skill updates for `$ARGUMENTS`:

1. NEVER leak project-specific confidential data (private strain/grant names, PII, `/Users/...` paths, API keys) into `csbl_skills`. Generalize the pitfall/fix first.
2. Either record a concise generalized rule via:
   `csbl sync --skill <csbl-*> --lesson "<generalized issue>" --fix "<prevention rule>"`
   or edit the canonical skill file inside the central `csbl_skills/skills/<csbl-*>/` repo (never a detached local copy).
3. Run `csbl sync` (dry-run) to audit 3-tool symlinks, scan for leaks/PII, and run `csbl verify --strict`.
4. After user confirmation (or if explicitly requested), push safely with:
   `csbl sync --push -m "fix(<csbl-*>): <summary>"`
