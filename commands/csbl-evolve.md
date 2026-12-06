---
description: "Distill a 95+ winning deliverable into a reusable Golden Template and evolve csbl_skills (+ optional GitHub push)"
---

Run `csbl distill` followed by `csbl evolve` for `$ARGUMENTS`:

1. Run `csbl distill --run-dir <winner_dir> --skill <csbl-*> --out-dir <template_dir>` to extract `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and reusable template assets.
2. Preview the repository evolution first with `csbl evolve --skill <csbl-*> --from-template <template_dir> --name <template_name>` (dry-run — verifies zero secrets, zero PII, zero hardcoded paths, and valid Python syntax).
3. After user confirmation, apply and push with `--apply --push` so `https://github.com/jyryu3161/csbl_skills` continuously adapts to the lab's highest-performing patterns.
