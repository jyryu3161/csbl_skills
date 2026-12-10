# CSBL Negative-Rule Ledger (Do Not Flag / Do Not Inject)

Used by `scripts/refine_loop.py` (**EGM Stateless Goldfish Triage**), `csbl-goldfish-review`, and blind 3-LLM judges to prevent false-positive nitpicks and over-correction regressions.

## 1. Manuscript Revision & KO→EN Translation Rules
1. **No Meta-Audit Injection Into Manuscript Prose**: NEVER insert audit disclaimers (`"were not documented"`, `"could not be verified"`, `"independence was not established"`, `"on an unspecified scale"`) into `revised_manuscript.md`. Missing metadata in the author's original draft belongs strictly in `editorial_notes.md` (`Translator Verification Table`).
2. **No Hedge Distortion**: NEVER artificially weaken or strengthen the original author's scientific claims beyond faithful high-impact journal English equivalence.
3. **Preserve Paired Anti-AI Copyedit Rules**: Empirically verified (`Exp 2`, `+0.83 pts` Peer-2): keep explicit `banned → replacement` pairs (`attained → achieved`, `surpassed → exceeded`, etc.) in `csbl-style-editor` rather than removing banned lists.
4. **No Fabricated Data or Unverified References**: NEVER invent missing *p*-values, units, sample sizes, baselines, DOIs, PMIDs, arXiv IDs, or literature citations to satisfy a reviewer comment. Every added or modified reference MUST pass live existence + author/year/title verification via `csbl ref-check` (Crossref/PubMed/OpenAlex/DataCite/arXiv), or be marked `[참고문헌 확인 필요]` in notes only.
5. **Preserve Eponymous `'s` While Banning Inanimate `'s`**: Do NOT flag named scientific eponyms (`Student's t-test`, `Dulbecco's`, `Akaike's criterion`) or `manufacturer's`; DO flag inanimate possessives (`compound's`, `model's`, `endpoint's`) as hard errors requiring `of`-phrase rewrites (`scripts/style_rules.py`).
6. **No Over-Editing Already-Clean English Drafts (`R17`)**: When `--triage` recommends `LIGHT_TOUCH` (`<=4.0` defects/1k words and `0` essayistic clichés), NEVER paraphrase already-idiomatic author sentences just to chase minor stylometric variations. Enforce `--min-retention 0.85` (and `light_touch: true` if running the loop) so author voice stays intact (`~88–97%` verbatim retention) and Tracked Changes remain concise for co-author review.
7. **No NLP-Alien `corpora` or Pedantic Intro Meta-Definitions (`R18`)**: In molecular/biomedical ML papers, flag `auxiliary/molecular/pre-training corpora` → `datasets` (never flag genuine NLP `text corpus` / `literature corpus`), and flag `Throughout this study, "X" denotes ...` in Introduction prose.
8. **No Cross-Section Copy-Paste While Preserving Shared Facts (`R19`)**: Flag verbatim/near-verbatim sentence copy-paste (`sim >= 0.78` or `>= 14` contiguous identical words) between Abstract and Body sections, Abstract citations/Fig callouts, multiple Intro pivots, and uncited current-study result leaks in Intro; do NOT flag two sections merely reporting the same quantitative metric when re-synthesized at distinct IMRaD altitudes, and do NOT flag cited prior-work metrics (`[12]`) in Introduction.

## 2. Figures, Reports & Decks Rules
5. **16:9 Widescreen Default (`csbl-proposal-figures`)**: `2240 × 1260 px` (379 dpi @ 150 mm) is intentional for dual reuse in A4 proposals and 16:9 selection decks. Do not flag as non-A4.
6. **Zero-API Vector Default & Nano Banana 3 Hybrid**: Pure Python SVG/matplotlib figures without raster AI images are intentional and preferred unless the user requests a hybrid biomedical illustration; when AI illustrations are used, default to **Gemini Nano Banana 3** (`gemini-nano-banana-3` via built-in `image-generator` or `csbl image` / `image_asset_gen.py`, with OpenAI GPT Image 2.6+ as secondary fallback) and keep all text strictly in editable SVG `<text>` nodes.
7. **Media-Split Korean Tone**: HWPX research reports use narrative academic prose (`~이다/~한다`); PPTX decks and government proposal bullets use concise nominal endings (`~임/~함`). Do not flag this intentional separation.
8. **Pending Legislation Accuracy**: Never request changing `"국회 계류 중"` (pending bill) into `"시행 완료"` or mandatory regulation.

## 3. Repository & Packaging Rules
9. **Antigravity Top-Level `await` in `adversarial_95_workflow.py`**: Top-level `await parallel(...)` is valid inside Antigravity's `run_workflow` runtime; do not flag as a standard Python syntax error.
10. **Manual-Only Utility Skills (`disable-model-invocation: true`)**: Utility skills (`csbl-skill-eval`, `csbl-goldfish-review`, `csbl-handoff`, `csbl-drift-check`) intentionally omit automatic model invocation to cut permanent context-window load by >50%.
11. **Public Privacy Boundary**: Personal university admin/expense skills and copyrighted full-text reference PDFs are intentionally excluded from this public repository.
