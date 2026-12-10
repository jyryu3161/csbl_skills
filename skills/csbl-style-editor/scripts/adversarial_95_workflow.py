#!/usr/bin/env python3
"""
Reusable >=95-Score Granular Adversarial Style-Alignment Workflow (v2.2)
(Production `run_workflow` async script with 3-Axis Paragraph-Aware Scoring!)

Covers ALL 8 granular manuscript sections:
  abstract, introduction, results, discussion, conclusion,
  methods, figure_legends, table_captions

v2.2 Key Upgrades (3-Axis Multi-Granular Scoring & In-Loop Meaning Anchor):
  1. THREE SEPARATE SCORES AT BOTH UNIT LEVEL AND EVERY INDIVIDUAL PARAGRAPH (P1..Pk):
       - sentence_style_score       (0-100): sentence-level cadence, voice, verbs, anti-AI diction
       - paragraph_cohesion_score   (0-100): intra-paragraph sentence-to-sentence flow, logical arc,
                                             anaphora/antecedent clarity, transition coherence
       - meaning_preservation_score (0-100): exact scientific meaning, scope, hedging, caveats, and
                                             intra-paragraph logical relations vs ORIGINAL anchor
                                             (and vs SOURCE_KOREAN when translating KO->EN!)
       - composite_score = min(sentence_style_score, paragraph_cohesion_score, meaning_preservation_score)
  2. IN-LOOP ORIGINAL ANCHOR PINNING:
       Both Judge and Reviser ALWAYS receive the immutable ORIGINAL paragraphs alongside CURRENT
       paragraphs (plus optional SOURCE_KOREAN) so multi-round revisions NEVER suffer telephone-game drift.
  3. WEAKEST-LINK >=95 PASS GATE & SAFE BEST-ROUND CHECKPOINTING:
       PASS requires ALL THREE axes >= target_score (95) AND 0 flagged sentences AND 0 cohesion/meaning issues.
       Checkpointing ranks strictly by composite_score and refuses any edit with meaning_preservation < 92.
  4. Genre-Track Routing from optional `$CSBL_PAPER_CORPUS_DIR/exemplar_bank/` (or bundled `references/*.md` profile out-of-the-box).
  5. Optional `audit_only: true` mode to run a fast 1-pass 3-axis score & meaning/cohesion check without editing.
"""

import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_CORPUS = os.environ.get("CSBL_PAPER_CORPUS_DIR", "")
sys.path.insert(0, str(SCRIPT_DIR))
import exemplar_loader  # noqa: E402
import style_rules  # noqa: E402

BANNED_AI_RE = style_rules.BANNED_AI_RE
WE_RE = style_rules._FIRST_PERSON_RE
NUM_RE = re.compile(r"(?<![A-Za-z_])(?:\d+(?:[.,]\d+)?%?(?:\s*[–-]\s*\d+(?:[.,]\d+)?%?)?)(?![A-Za-z_])")
CITE_RE = re.compile(r"(\^\{[0-9,\-–]+\}|\[\d+(?:[,\s–\-]+\d+)*\])")
CALLOUT_RE = re.compile(r"\b((?:Supplementary\s+)?(?:Figs?\.|Figures?|Tables?|Methods|Text|Data)\s*S?\d+[a-z]?)\b")

SECTION_ROLE_CONTRACTS = {
    "abstract": (
        "ABSTRACT SENTENCE-ROLE CONTRACT (R19, median 8 sents / 5-move executive synthesis): "
        "S1 broad stakes -> S2 specific bottleneck -> S3 explicit study pivot ('Here, we...' / 'In this study, we...') -> "
        "S4 conceptual design (NO optimizer/LR/seed/software minutiae) -> S5-S6 synthesized headline metrics & key ablation -> "
        "S7 validation/caveat -> S8 field takeaway. ZERO citations, ZERO (Fig./Table) callouts, and ZERO verbatim/near-verbatim "
        "sentences copied from Introduction, Methods, Results, Discussion, or Conclusion."
    ),
    "introduction": (
        "INTRODUCTION PARAGRAPH & SENTENCE-ROLE CONTRACT (R19, 4-6 para funnel): "
        "Each P1..P(N-1) follows Topic Sentence -> Cited Evidence/Contrast -> Gap/Bridge. "
        "STRICTLY ONE closing paragraph ('Here, we...' / 'In this study, we...', ~5 sents: Aim+(Fig. 1) -> Positioning -> Linear stages -> Validation question). "
        "ZERO leaked current-study results/metrics/ablation winners, ZERO Methods parameter minutiae, and ZERO sentences copied verbatim from Abstract."
    ),
    "intro": (
        "INTRODUCTION PARAGRAPH & SENTENCE-ROLE CONTRACT (R19, 4-6 para funnel): "
        "Each P1..P(N-1) follows Topic Sentence -> Cited Evidence/Contrast -> Gap/Bridge. "
        "STRICTLY ONE closing paragraph ('Here, we...' / 'In this study, we...', ~5 sents: Aim+(Fig. 1) -> Positioning -> Linear stages -> Validation question). "
        "ZERO leaked current-study results/metrics/ablation winners, ZERO Methods parameter minutiae, and ZERO sentences copied verbatim from Abstract."
    ),
    "methods": (
        "MATERIALS & METHODS ROLE CONTRACT (R19, M1-M5 reproducible protocol): "
        "M1 Data/Materials acquisition -> M2 Preprocessing/deduplication/splits -> M3 Architecture/assay protocol (present tense for equations only) -> "
        "M4 Baselines/ablation design -> M5 Evaluation metrics & statistics. STRICT impersonal past passive (0% we/our/us); "
        "ZERO leaked benchmark/ablation winners, ZERO Discussion speculation, and ZERO verbatim copy-paste from Results."
    ),
    "results": (
        "RESULTS ROLE CONTRACT (R19, 4-move quantitative report): "
        "S1 purpose/experiment opener ('To [verb]..., we...') -> S2-S4 exact metrics +/- SD using 'compared with'/'respectively' and parenthetical (Fig. X)/(Table X) -> "
        "S5 transparent negative/control contrast -> S6 narrow in-scope takeaway/bridge. ZERO grammatical-subject callouts ('Figure 1 shows...'), "
        "ZERO granular Methods dumps (Adam/LR/batch size/PyTorch/seed), ZERO broad Discussion/Limitations speculation, and ZERO redundant end-of-Results summary."
    ),
    "discussion": (
        "DISCUSSION ROLE CONTRACT (R19, 5-move causal interpretation & context): "
        "D1 opening qualitative synthesis (distinct wording from Abstract/Results) -> D2-D3 mechanistic explanations of surprises/negatives -> "
        "D4 non-combative literature comparison with comparability caveats -> D5 explicit limitations paired with concrete remedies. "
        "ZERO raw +/- metric table dumps, ZERO Methods parameter dumps, ZERO pre-Conclusion mini-summaries, and ZERO copy-paste from Abstract/Results."
    ),
    "conclusion": (
        "CONCLUSION ROLE CONTRACT (R19, C1-C5 conceptual takeaway, ~95-150w): "
        "C1 high-level contribution -> C2 qualitative advance -> C3 generalizable principle -> C4 governing boundary condition -> C5 grounded field utility ('Taken together, ...'). "
        "ZERO (Fig. X)/(Table X) callouts, ZERO decimal metric laundry lists, ZERO new citations, and ZERO verbatim copy-paste from Abstract, Results, or Discussion."
    ),
    "figure_legends": (
        "FIGURE LEGENDS ROLE CONTRACT (R19, F1-F4 self-contained visual & stat key): "
        "F1 concise bold nominal title -> F2 sequential panel keys (present tense for encodings; past only for sampling) -> "
        "F3 exact sample size n, boxplot/error-bar definitions, statistical test & P-value convention -> F4 abbreviations & Source Data note. "
        "ZERO first-person we/our/us, ZERO Discussion interpretation overflow, ZERO Methods hyperparameter dumps, and ZERO copy-paste from Discussion."
    ),
    "table_captions": (
        "TABLE CAPTIONS ROLE CONTRACT (R19, T1-T3 terse title + compact footnotes): "
        "T1 terse nominal title (8-16w) -> T2 concise column/highlighting key & exact n -> T3 compact symbol/abbreviation footnotes (<110w total). "
        "ZERO first-person we/our/us, ZERO Discussion/interpretive overflow, and ZERO copy-paste from Results or Discussion."
    ),
}

JUDGE_3AXIS_SCHEMA = {
    "type": "object",
    "properties": {
        "sentence_style_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "paragraph_cohesion_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "meaning_preservation_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "paragraph_scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "paragraph": {"type": "integer"},
                    "sentence_style": {"type": "integer", "minimum": 0, "maximum": 100},
                    "paragraph_cohesion": {"type": "integer", "minimum": 0, "maximum": 100},
                    "meaning_preservation": {"type": "integer", "minimum": 0, "maximum": 100},
                    "notes": {"type": "string"},
                },
                "required": ["paragraph", "sentence_style", "paragraph_cohesion", "meaning_preservation", "notes"],
            },
        },
        "flagged_sentences": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "paragraph": {"type": "integer"},
                    "sentence": {"type": "string"},
                    "diagnosis": {"type": "string"},
                    "fix_direction": {"type": "string"},
                },
                "required": ["paragraph", "sentence", "diagnosis", "fix_direction"],
            },
        },
        "paragraph_cohesion_issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "paragraph": {"type": "integer"},
                    "issue": {"type": "string"},
                    "fix_direction": {"type": "string"},
                },
                "required": ["paragraph", "issue", "fix_direction"],
            },
        },
        "meaning_drift_issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "paragraph": {"type": "integer"},
                    "severity": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
                    "original_excerpt": {"type": "string"},
                    "current_excerpt": {"type": "string"},
                    "explanation": {"type": "string"},
                },
                "required": ["paragraph", "severity", "original_excerpt", "current_excerpt", "explanation"],
            },
        },
        "overall_diagnosis": {"type": "string"},
    },
    "required": [
        "sentence_style_score",
        "paragraph_cohesion_score",
        "meaning_preservation_score",
        "paragraph_scores",
        "flagged_sentences",
        "paragraph_cohesion_issues",
        "meaning_drift_issues",
        "overall_diagnosis",
    ],
}

REVISER_SCHEMA = {
    "type": "object",
    "properties": {
        "paragraphs": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["paragraphs"],
}

DRIFT_SCHEMA = {
    "type": "object",
    "properties": {
        "drift_free": {"type": "boolean"},
        "meaning_preservation_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "paragraph_cohesion_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "paragraph": {"type": "integer"},
                    "severity": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
                    "before_excerpt": {"type": "string"},
                    "after_excerpt": {"type": "string"},
                    "explanation": {"type": "string"},
                },
                "required": ["paragraph", "severity", "before_excerpt", "after_excerpt", "explanation"],
            },
        },
    },
    "required": ["drift_free", "meaning_preservation_score", "paragraph_cohesion_score", "issues"],
}

def strip_markup(text):
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    t = re.sub(r"\*([^*]+)\*", r"\1", t)
    t = re.sub(r"\^\{([^}]+)\}", r"\1", t)
    t = re.sub(r"_\{([^}]+)\}", r"\1", t)
    return t

def load_exemplars(exemplar_dir, genre_track, section, k=8):
    return exemplar_loader.load_exemplars(exemplar_dir, genre_track, section, k=k)

def check_fidelity(orig_paras, new_paras, section, abs_min, abs_max, max_exp_pct, min_retention=0.0):
    errors = []
    if len(new_paras) != len(orig_paras):
        return [f"Paragraph count changed: {len(orig_paras)} -> {len(new_paras)}"]

    orig_all = "\n".join(orig_paras)
    new_all = "\n".join(new_paras)
    orig_plain = strip_markup(orig_all)
    new_plain = strip_markup(new_all)

    if "—" in new_plain:
        errors.append("Contains forbidden em-dash (—).")
    banned = sorted({m.lower() for m in BANNED_AI_RE.findall(new_plain)})
    if banned:
        errors.append(f"Contains disallowed AI/informal diction: {banned}")
    poss_hits = style_rules.find_inanimate_possessives(new_plain)
    if poss_hits:
        errors.append(
            "Contains forbidden inanimate possessive(s): "
            + "; ".join(f"{h['token']} ({h['advice']})" for h in poss_hits)
        )
    tele_hits = style_rules.find_telegraphic_slips(new_plain)
    if tele_hits:
        errors.append(
            "Contains telegraphic/clipped phrasing: "
            + "; ".join(f"{h['rule']}: {h['advice']}" for h in tele_hits)
        )
    cliche_hits = style_rules.find_essayistic_cliches(new_plain)
    if cliche_hits:
        errors.append(
            "Contains non-corpus journalistic/essayistic cliché(s) (rewrite into calm KAIST/Nature academic prose): "
            + "; ".join(f"{h['token']} ({h['advice']})" for h in cliche_hits)
        )
    corpora_hits = style_rules.find_domain_alien_corpora(new_plain)
    if corpora_hits:
        errors.append(
            "Contains domain-alien NLP jargon ('corpora/corpus' for molecular/ML datasets, R18): "
            + "; ".join(f"{h['token']} ({h['advice']})" for h in corpora_hits)
        )
    if section in ("intro", "introduction"):
        meta_def_hits = style_rules.find_intro_meta_definitions(new_plain)
        if meta_def_hits:
            errors.append(
                "Contains pedantic meta-definition in Introduction (R18): "
                + "; ".join(f"{h['token']} ({h['advice']})" for h in meta_def_hits)
            )
    if min_retention and min_retention > 0.0:
        ret = style_rules.compute_word_retention(orig_plain, new_plain)
        floor = max(0.0, min_retention - (0.05 if section == "abstract" else 0.0))
        if ret < floor:
            errors.append(
                f"Over-editing violation (R17 light_touch mode): word retention {ret * 100:.1f}% < floor {floor * 100:.1f}%. "
                "Keep already-idiomatic author sentences verbatim and fix ONLY genuine defects or word-limit overages."
            )
    if style_rules.PROSE_VERSUS_RE.search(new_plain):
        errors.append("Contains prose 'versus' (use 'compared with' or keep hyphenated 'observed-versus-predicted').")
    if style_rules.SEMICOLON_CLAUSE_RE.search(new_plain):
        errors.append("Contains clause-splicing semicolon before conjunctive adverb (split into two sentences).")
    if section in ("methods", "figure_legends", "table_captions"):
        we_hits = WE_RE.findall(new_plain)
        if we_hits:
            errors.append(f"First-person pronoun(s) forbidden in {section}: {we_hits}")

    # R19 Section-role boundary gates across ALL 8 manuscript sections
    if section in ("abstract", "intro", "introduction", "methods", "results", "discussion", "conclusion", "figure_legends", "table_captions"):
        for ri in style_rules.audit_section_roles({section: [strip_markup(p) for p in new_paras]}):
            if ri["severity"] == "HIGH":
                errors.append(f"R19 section-role violation ({ri['rule']}): {ri['advice']}")

    orig_cites = sorted(CITE_RE.findall(orig_all))
    new_cites = sorted(CITE_RE.findall(new_all))
    if orig_cites != new_cites:
        errors.append(f"Citations mismatch: orig={orig_cites} vs new={new_cites}")

    missing_calls = set(CALLOUT_RE.findall(orig_plain)) - set(CALLOUT_RE.findall(new_plain))
    if missing_calls:
        errors.append(f"Missing callouts: {sorted(missing_calls)}")

    missing_nums = set(NUM_RE.findall(orig_plain)) - set(NUM_RE.findall(new_plain))
    if missing_nums:
        errors.append(f"Missing numbers: {sorted(missing_nums)}")

    ow = len(orig_plain.split())
    nw = len(new_plain.split())
    if section == "abstract":
        if not (abs_min <= nw <= abs_max):
            errors.append(f"Abstract word count {nw} outside [{abs_min}, {abs_max}]")
    elif section in ("introduction", "methods", "results", "discussion", "conclusion"):
        cap = int(ow * (1.0 + max_exp_pct / 100.0)) + 8
        if nw > cap:
            errors.append(f"Unit expanded too much: {ow}w -> {nw}w (cap {cap}w to protect journal Main Text limit)")

    return errors

def format_side_by_side(orig_paras, cur_paras, src_kr):
    blocks = []
    for i, (o, c) in enumerate(zip(orig_paras, cur_paras), 1):
        kr_line = f"\n  SOURCE_KOREAN : {src_kr[i-1]}" if i - 1 < len(src_kr) and src_kr[i-1] else ""
        if o == c:
            blocks.append(f"[P{i}]{kr_line}\n  ORIGINAL (=CURRENT): {c}")
        else:
            blocks.append(f"[P{i}]{kr_line}\n  ORIGINAL: {o}\n  CURRENT : {c}")
    return "\n\n".join(blocks)

async def run_unit_loop(unit, exemplars, cfg):
    uid = unit["id"]
    section = unit["section"]
    orig_paras = list(unit.get("orig_paragraphs") or unit["paragraphs"])
    cur_paras = list(unit["paragraphs"])
    src_kr = unit.get("source_korean") or []

    best_composite = -1
    best_style = -1
    best_cohesion = -1
    best_meaning = -1
    best_issues = 999
    best_paras = list(cur_paras)
    best_para_scores = []
    history = []

    ex_block = "\n\n".join(exemplars)
    orig_w = sum(len(strip_markup(p).split()) for p in orig_paras)
    max_rounds = 1 if cfg.get("audit_only") else cfg["max_rounds"]

    for rnd in range(1, max_rounds + 1):
        sbs = format_side_by_side(orig_paras, cur_paras, src_kr)
        light_touch_judge_note = (
            "\n   - LIGHT-TOUCH SURGICAL MODE (R17): The source manuscript is ALREADY well-written English. "
            "Do NOT flag already-idiomatic author sentences for minor stylistic paraphrasing! Flag ONLY genuine defects "
            "(word-limit overage, inanimate 's, telegraphic slips, domain-alien 'corpora', pedantic Intro '\"X\" denotes', "
            "factual/cohesion breaks, or genuinely unwieldy >45w sentences)."
            if cfg.get("light_touch")
            else ""
        )
        role_contract = SECTION_ROLE_CONTRACTS.get(section, "")
        role_block = f"\nSECTION FUNCTIONAL ROLE CONTRACT:\n{role_contract}\n" if role_contract else ""
        judge_prompt = f"""Perform a strict 3-AXIS evaluation of `{uid}` (`{section}`) at BOTH the unit level AND every individual paragraph (P1..P{len(cur_paras)}).
{role_block}
REFERENCE STYLE EXEMPLARS ({cfg['genre_track']} track, 377-paper CSBL style corpus):
{ex_block}

PASSAGE TO EVALUATE (ORIGINAL immutable scientific anchor vs. CURRENT text):
{sbs}

SCORE ALL 3 AXES INDEPENDENTLY (0-100) FOR THE UNIT AND FOR EACH PARAGRAPH P1..P{len(cur_paras)}:
1. `sentence_style_score` (0-100): Sentence-level alignment with CSBL style reference exemplars (crisp high-impact scientific journal cadence, calm authoritative objective register, verb repertoire, punctuation, anti-AI diction, parenthetical figure anchoring, panel/stat conventions for legends).
   - ACTIVE VOICE ALIGNMENT (NO TIMID SURFACE COPYEDITING): Flag ANY lingering journalistic metaphors, op-ed rhetoric, or British-essayistic flourishes (`proving ground`, `right for the right reasons`, `occupy a different scale`, `cross-cutting lessons emerge`, `scientific curiosities`, `optional add-ons`, `from background to foreground`, `a handful of`, `head-on`, `first-class citizens`, `plausible roadmap unfolds`, `structural tension underlies`) and require genuine re-expression into crisp, objective top-journal scientific English.
   - STRICT FORMAL ACADEMIC ENGLISH: Flag ANY inanimate possessive (`'s`/`’s` such as `compound's`, `model's`, `endpoint's`; require `the X of Y`, eponyms like `Student's` only), ANY telegraphic/clipped compression shorthand (`~15%`, prose `>3,000`, `(0.3671 rat; 0.3850 mouse)`, `[MLP]` inside parentheses, bare `from-scratch` missing a determiner, casual `, so ` splices), ANY informal/sports verbs (`trailed`, `trailing`, `pinpoint`, `roughly`, `outpaced`, `bolstered`, `showcased`), ANY domain-alien NLP jargon (`auxiliary corpora` -> `auxiliary datasets`), and ANY pedantic Introduction meta-definition (`Throughout this study, "X" denotes ...`).{light_touch_judge_note}
   - CLEAN-ENGLISH GUARD: NEVER penalize clean native grammar and NEVER request L2 article drops or typos.
2. `paragraph_cohesion_score` (0-100): INTRA-PARAGRAPH sentence-to-sentence flow, logical progression (opener -> evidence -> contrast -> takeaway), transition naturalness, and pronoun/antecedent clarity (e.g., ensure modifying one sentence does not break flow with its neighbors or create ambiguous antecedents like 'the classifier' right after 'classifier guidance').
3. `meaning_preservation_score` (0-100): Exact scientific meaning & intra-paragraph logical-scope fidelity of CURRENT compared with ORIGINAL (and SOURCE_KOREAN if provided). Penalize ANY factual drift, scope narrowing/widening, lost methodological qualifier (e.g., 'frozen', 'Without distance control', 'point estimates'), altered hedge strength, shifted Fig./Table/citation scope, or conflated models/classifiers. (If CURRENT == ORIGINAL and no Korean source differs, meaning_preservation_score = 100.)

PASS THRESHOLD: ALL THREE axes >= {cfg['target_score']} AND 0 flagged_sentences AND 0 paragraph_cohesion_issues AND 0 HIGH/MEDIUM meaning_drift_issues."""

        j_res = await agent(judge_prompt, schema=JUDGE_3AXIS_SCHEMA, role=f"3-Axis Judge {uid} R{rnd}")
        s_style = int(j_res["sentence_style_score"])
        s_coh = int(j_res["paragraph_cohesion_score"])
        s_mean = int(j_res["meaning_preservation_score"])
        comp = min(s_style, s_coh, s_mean)

        flags = j_res["flagged_sentences"]
        coh_iss = j_res["paragraph_cohesion_issues"]
        mean_iss = [m for m in j_res["meaning_drift_issues"] if m["severity"] in ("HIGH", "MEDIUM")]
        n_issues = len(flags) + len(coh_iss) + len(mean_iss)

        history.append({
            "round": rnd,
            "sentence_style_score": s_style,
            "paragraph_cohesion_score": s_coh,
            "meaning_preservation_score": s_mean,
            "composite_score": comp,
            "paragraph_scores": j_res["paragraph_scores"],
            "n_flagged_sentences": len(flags),
            "n_cohesion_issues": len(coh_iss),
            "n_meaning_issues_hm": len(mean_iss),
            "flagged_sentences": flags,
            "paragraph_cohesion_issues": coh_iss,
            "meaning_drift_issues": j_res["meaning_drift_issues"],
            "overall_diagnosis": j_res["overall_diagnosis"],
        })

        # Safe Best-Round Checkpointing: never accept a checkpoint that drops meaning below 92 (unless it's R1)
        meaning_safe = (s_mean >= 92) or (best_composite < 0)
        if meaning_safe and ((comp > best_composite) or (comp == best_composite and n_issues < best_issues)):
            best_composite = comp
            best_style = s_style
            best_cohesion = s_coh
            best_meaning = s_mean
            best_issues = n_issues
            best_paras = list(cur_paras)
            best_para_scores = j_res["paragraph_scores"]

        log(f"[{uid}] R{rnd}: style={s_style} coh={s_coh} mean={s_mean} -> comp={comp} (issues={n_issues}, best_comp={best_composite})")

        if comp >= cfg["target_score"] and n_issues == 0:
            break
        if rnd == max_rounds or cfg.get("audit_only"):
            break

        feedback_payload = json.dumps({
            "flagged_sentences": flags,
            "paragraph_cohesion_issues": coh_iss,
            "meaning_drift_issues": j_res["meaning_drift_issues"],
            "paragraph_scores": j_res["paragraph_scores"],
        }, indent=2, ensure_ascii=False)
        word_rule = (
            f"Abstract MUST stay strictly between {cfg['abstract_min_words']} and {cfg['abstract_max_words']} words."
            if section == "abstract"
            else f"Keep total words <= {int(orig_w * (1.0 + cfg['max_unit_expansion_pct'] / 100.0)) + 8} words (baseline: {orig_w}w)."
        )
        fidelity_feedback = ""
        for attempt in range(3):
            light_touch_rev_note = (
                f"\n8. LIGHT-TOUCH RETENTION LOCK (R17): Preserve at least {int(cfg['min_retention'] * 100)}% of ORIGINAL wording verbatim. "
                "Do NOT paraphrase already-clean sentences; edit ONLY the exact flagged defects or word-limit overages."
                if cfg.get("light_touch")
                else ""
            )
            rev_prompt = f"""Revise `{uid}` (`{section}`) holistically—balancing sentence style, intra-paragraph logical flow/cohesion, section functional role, and 100% meaning fidelity against the ORIGINAL anchor.
{role_block}
REFERENCE STYLE EXEMPLARS ({cfg['genre_track']} track):
{ex_block}

IMMUTABLE ORIGINAL ANCHOR vs. CURRENT TEXT (keep EXACT paragraph count = {len(cur_paras)}):
{sbs}

3-AXIS JUDGE FEEDBACK TO RESOLVE (Current style={s_style}, cohesion={s_coh}, meaning={s_mean} -> target ALL THREE >= {cfg['target_score']}):
{feedback_payload}
{fidelity_feedback}

HARD CONSTRAINTS (NON-NEGOTIABLE):
1. PRIORITY ORDER: Meaning Preservation (100% vs ORIGINAL & SOURCE_KOREAN) > Intra-Paragraph Cohesion & Logical Flow > Sentence Style.
2. PARAGRAPH-SCOPE LOCK (CRITICAL): NEVER edit a sentence in isolation AND NEVER shuffle propositions across paragraph boundaries—each paragraph P_i MUST preserve the exact thematic scope and role of ORIGINAL P_i while ensuring smooth inter-sentence transitions and unambiguous pronouns/antecedents within P_i.
3. Fix ALL `meaning_drift_issues` first by restoring exact ORIGINAL qualifiers, caveats, comparison scopes, and Fig./Table/citation anchors.
4. Preserve every number, citation markup (`^{{...}}` / `[...]`), inline `*italic*`/`**bold**`/`_{{sub}}`, and Fig./Table/Supplementary callout.
5. CLEAN-ENGLISH GUARD: Write flawless formal academic English—never imitate L2 article drops or typos. ZERO em-dashes (`—`), ZERO inanimate possessives (`'s`/`’s` -> `the X of Y`; eponyms only), ZERO telegraphic compression shorthands (`~N`, prose `>N`, `(0.xx rat; ...)`, `[ACR]` in parens, casual `, so `), ZERO clause-splicing semicolons, ZERO prose `versus`, ZERO domain-alien NLP jargon (`auxiliary corpora` -> `auxiliary datasets`), ZERO pedantic Introduction meta-definitions (`Throughout this study, "X" denotes ...`), and ZERO banned AI/informal diction (`Critically,`, `Nevertheless,`, `trailed`, `trailing`, `pinpoint`, `roughly`, etc.).
6. For `methods`, `figure_legends`, and `table_captions`: ZERO first-person pronouns (`we`, `our`, `us`).
7. {word_rule}{light_touch_rev_note}"""
            r_res = await agent(rev_prompt, schema=REVISER_SCHEMA, role=f"3-Axis Reviser {uid} R{rnd}.{attempt+1}")
            cand_paras = r_res["paragraphs"]
            errs = check_fidelity(
                orig_paras, cand_paras, section,
                cfg["abstract_min_words"], cfg["abstract_max_words"], cfg["max_unit_expansion_pct"],
                min_retention=cfg.get("min_retention", 0.0),
            )
            if not errs:
                cur_paras = cand_paras
                break
            fidelity_feedback = "\nPREVIOUS ATTEMPT FAILED FIDELITY GATE — FIX ALL:\n- " + "\n- ".join(errs)

    return {
        "id": uid,
        "section": section,
        "title": unit.get("title", uid),
        "item_indices": unit.get("item_indices", []),
        "source_korean": src_kr,
        "passed": best_composite >= cfg["target_score"] and best_issues == 0,
        "initial_scores": {
            "sentence_style": history[0]["sentence_style_score"],
            "paragraph_cohesion": history[0]["paragraph_cohesion_score"],
            "meaning_preservation": history[0]["meaning_preservation_score"],
            "composite": history[0]["composite_score"],
        } if history else {},
        "best_scores": {
            "sentence_style": best_style,
            "paragraph_cohesion": best_cohesion,
            "meaning_preservation": best_meaning,
            "composite": best_composite,
        },
        "best_paragraph_scores": best_para_scores,
        "best_total_issues": best_issues,
        "orig_paragraphs": orig_paras,
        "final_paragraphs": best_paras,
        "history": history,
    }

async def audit_semantic_drift(ur):
    uid = ur["id"]
    src_kr = ur.get("source_korean") or []
    sbs = format_side_by_side(ur["orig_paragraphs"], ur["final_paragraphs"], src_kr)
    prompt = f"""Perform a final zero-memory factual, intra-paragraph cohesion, and semantic-drift audit comparing ORIGINAL vs CURRENT for `{uid}`.

Check BOTH sentence-level facts AND full-paragraph logical flow/antecedent clarity:
- Model/baseline grouping accuracy & classifier-guidance vs post-hoc evaluator distinction
- Condition qualifiers ('Without distance control', 'frozen', 'point estimates', max-normalized profiles)
- Intra-paragraph scope, antecedent ambiguity, transition logic, and Figure/Table/citation attachment
- If SOURCE_KOREAN is present, exact Korean-to-English hedge strength and nuance preservation

{sbs}"""
    return await agent(prompt, schema=DRIFT_SCHEMA, role=f"Final Drift Auditor {uid}")

# ===========================================================================
# Workflow Entrypoint
# ===========================================================================
cfg = {
    "units_json": args["units_json"],
    "output_json": args["output_json"],
    "exemplar_dir": args.get("exemplar_dir", str(Path(args.get("corpus_dir", DEFAULT_CORPUS)) / "exemplar_bank")),
    "genre_track": args.get("genre_track", "Hybrid_ML_GEM"),
    "target_score": int(args.get("target_score", 95)),
    "max_rounds": int(args.get("max_rounds", 5)),
    "abstract_min_words": int(args.get("abstract_min_words", 100)),
    "abstract_max_words": int(args.get("abstract_max_words", 150)),
    "max_main_text_words": int(args.get("max_main_text_words", 3500)),
    "max_unit_expansion_pct": float(args.get("max_unit_expansion_pct", 6.0)),
    "audit_only": bool(args.get("audit_only", False)),
    "light_touch": bool(args.get("light_touch", False)),
    "min_retention": float(args.get("min_retention", 0.85 if args.get("light_touch", False) else 0.0)),
}

units = json.loads(Path(cfg["units_json"]).read_text(encoding="utf-8"))
mode_label = "AUDIT-ONLY 3-Axis Evaluation" if cfg["audit_only"] else f"3-Axis >= {cfg['target_score']} Alignment"
log(f"Loaded {len(units)} units | mode={mode_label} | track={cfg['genre_track']}")

phase(f"Phase 1: Parallel {mode_label} (Sentence Style x Paragraph Cohesion x Meaning Preservation)")
exemplars_by_id = {u["id"]: load_exemplars(cfg["exemplar_dir"], cfg["genre_track"], u["section"], k=8) for u in units}
aligned_units = await parallel(units, lambda u: run_unit_loop(u, exemplars_by_id[u["id"]], cfg))

if not cfg["audit_only"]:
    # Phase 1.5: Symmetric Cross-Section Anti-Copy-Paste De-Duplication Pass across ALL 8 sections (R19)
    sec_map_pre = {}
    unit_spans = {}  # unit_id -> (canonical_sec, start_1idx, end_1idx)
    sec_alias = {"introduction": "intro"}
    for ur in aligned_units:
        csec = sec_alias.get(ur["section"], ur["section"])
        cur_list = sec_map_pre.setdefault(csec, [])
        s_idx = len(cur_list) + 1
        cur_list.extend([strip_markup(p) for p in ur["final_paragraphs"]])
        unit_spans[ur["id"]] = (csec, s_idx, len(cur_list))

    pre_overlaps = [h for h in style_rules.find_cross_section_verbatim_overlap(sec_map_pre) if h["severity"] == "HIGH"]
    if pre_overlaps:
        phase("Phase 1.5: Cross-Section Anti-Copy-Paste Re-Synthesis Across Colliding Sections (R19)")
        for ur in aligned_units:
            csec, s_idx, e_idx = unit_spans[ur["id"]]
            u_colls = [
                h for h in pre_overlaps
                if h["source_section"] == csec and s_idx <= h["source_para"] <= e_idx
            ]
            if not u_colls:
                continue
            coll_lines = "\n".join(
                f"- {csec} local P{h['source_para'] - s_idx + 1} copies {h['target_section']} P{h['target_para']} "
                f"(sim={h['similarity']:.2f}, {h['contiguous_words']}w): "
                f"SOURCE='{h['source_excerpt']}' vs TARGET='{h['target_excerpt']}'"
                for h in u_colls
            )
            word_budget = (
                f"word budget {cfg['abstract_min_words']}-{cfg['abstract_max_words']}w"
                if csec == "abstract"
                else "preserve concise word budget within section limit"
            )
            dedup_prompt = f"""Rewrite ONLY the colliding sentence(s) in `{ur['id']}` (`{ur['section']}`) so they express the exact same scientific facts at `{ur['section']}`-appropriate functional altitude with ZERO verbatim/near-verbatim copy-paste against other sections (R19).

COLLIDING SENTENCES TO RE-SYNTHESIZE:
{coll_lines}

CURRENT PARAGRAPHS (keep EXACT paragraph count = {len(ur['final_paragraphs'])}, {word_budget}, preserve EVERY number, citation, callout, and scientific fact):
{json.dumps(ur['final_paragraphs'], indent=2, ensure_ascii=False)}

{SECTION_ROLE_CONTRACTS.get(ur['section'], SECTION_ROLE_CONTRACTS.get(csec, ''))}"""
            d_res = await agent(dedup_prompt, schema=REVISER_SCHEMA, role=f"R19 De-Dup {ur['id']}")
            cand = d_res["paragraphs"]
            errs = check_fidelity(
                ur["orig_paragraphs"], cand, ur["section"],
                cfg["abstract_min_words"], cfg["abstract_max_words"], cfg["max_unit_expansion_pct"],
                min_retention=0.0,
            )
            if errs:
                continue
            test_map = {k: list(v) for k, v in sec_map_pre.items()}
            test_map[csec][s_idx - 1:e_idx] = [strip_markup(p) for p in cand]
            rem_u = [
                h for h in style_rules.find_cross_section_verbatim_overlap(test_map)
                if h["severity"] == "HIGH" and h["source_section"] == csec and s_idx <= h["source_para"] <= e_idx
            ]
            if len(rem_u) < len(u_colls):
                ur["final_paragraphs"] = cand
                ur["r19_dedup_applied"] = True
                sec_map_pre = test_map
                log(f"[{ur['id']}] R19 {csec} de-duplication reduced HIGH overlaps: {len(u_colls)} -> {len(rem_u)}")

    phase("Phase 2: Final Zero-Memory Semantic-Drift & Cohesion Audit")
    drift_reports = await parallel(aligned_units, audit_semantic_drift)
    for ur, dr in zip(aligned_units, drift_reports):
        ur["semantic_drift_audit"] = dr

sec_map_final = {}
for ur in aligned_units:
    sec_map_final.setdefault(ur["section"], []).extend([strip_markup(p) for p in ur["final_paragraphs"]])
final_overlaps = style_rules.find_cross_section_verbatim_overlap(sec_map_final)
final_role_issues = style_rules.audit_section_roles(sec_map_final)
r19_overlap_high = [h for h in final_overlaps if h["severity"] == "HIGH"]
r19_role_high = [r for r in final_role_issues if r["severity"] == "HIGH"]

main_words = sum(
    len(strip_markup(p).split())
    for ur in aligned_units
    if ur["section"] in ("introduction", "results", "discussion", "conclusion")
    for p in ur["final_paragraphs"]
)
n_u = max(1, len(aligned_units))
summary = {
    "mode": mode_label,
    "genre_track": cfg["genre_track"],
    "target_score": cfg["target_score"],
    "n_units": len(aligned_units),
    "n_passed": sum(1 for u in aligned_units if u["passed"]),
    "mean_sentence_style": round(sum(u["best_scores"]["sentence_style"] for u in aligned_units) / n_u, 1),
    "mean_paragraph_cohesion": round(sum(u["best_scores"]["paragraph_cohesion"] for u in aligned_units) / n_u, 1),
    "mean_meaning_preservation": round(sum(u["best_scores"]["meaning_preservation"] for u in aligned_units) / n_u, 1),
    "mean_composite_score": round(sum(u["best_scores"]["composite"] for u in aligned_units) / n_u, 1),
    "main_text_body_words": main_words,
    "within_main_text_limit": main_words <= cfg["max_main_text_words"],
    "r19_cross_section_overlap_high": len(r19_overlap_high),
    "r19_section_role_high": len(r19_role_high),
    "r19_passed": (len(r19_overlap_high) == 0 and len(r19_role_high) == 0),
    "r19_overlap_details": final_overlaps,
    "r19_section_role_details": final_role_issues,
}

Path(cfg["output_json"]).write_text(json.dumps({"summary": summary, "units": aligned_units}, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, indent=2, ensure_ascii=False))
