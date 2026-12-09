#!/usr/bin/env python3
"""
Single Source of Truth (SSOT) for deterministic academic-English style rules
shared by `audit_manuscript_style.py`, `adversarial_95_workflow.py`,
`scripts/mechanical_guard.py`, and `test_style_guards.py`.

Every rule returns an actionable error message that names the exact fix.
"""
from __future__ import annotations

import difflib
import re

# ---------------------------------------------------------------------------
# 1. Anti-AI & Informal/Sports Diction (111-paper empirical corpus)
#    Fixed trailing-boundary regex bug for comma-terminated openers
#    (`Critically,`, `Nevertheless,`) so they ALWAYS match!
# ---------------------------------------------------------------------------
AI_WORD_REPLACEMENTS: list[tuple[str, str, str, bool]] = [
    # (name, pattern, actionable_advice, is_hard_error)
    ("em_dash", r"—", "Replace em-dash (—) with commas, parentheses, relative clause, or split sentence.", True),
    ("micro_U00B5", "\u00b5", "Normalize U+00B5 micro sign to U+03BC Greek mu (μ).", True),
    ("versus_prose", r"(?<!-)\bversus\b(?!-)", "Replace prose 'versus' with 'compared with' or 'and ..., respectively' (keep hyphenated 'observed-versus-predicted').", False),
    ("Critically,", r"\bCritically,", "Replace 'Critically,' with 'Notably,'.", True),
    ("Nevertheless,", r"\bNevertheless,", "Replace 'Nevertheless,' with 'However,'.", True),
    ("attained", r"\battained\b", "Replace 'attained' with 'achieved', 'reached', or 'showed'.", False),
    ("surpassed", r"\bsurpassed\b", "Replace 'surpassed' with 'exceeded' or 'outperformed'.", False),
    ("lowered", r"\blowered\b", "Replace 'lowered' with 'reduced' or 'decreased'.", False),
    ("benchmarked", r"\bbenchmarked\b", "Replace 'benchmarked' with 'compared' or 'evaluated'.", False),
    ("conferred", r"\bconferred\b", "Replace 'conferred' with 'provided' or 'yielded'.", False),
    ("underscored", r"\bunderscored\b", "Replace 'underscored' with 'revealed', 'highlighted', or 'indicated'.", False),
    ("precluded", r"\bprecluded\b", "Replace 'precluded' with 'prevented' or 'was not possible'.", False),
    ("amortizing", r"\bamortiz\w*\b", "Replace 'amortizing' with 'reducing the need to repeat'.", False),
    ("indispensable", r"\bindispensable\b", "Replace 'indispensable' with 'necessary' or 'essential'.", False),
    ("albeit", r"\balbeit\b", "Replace 'albeit' with 'although'.", False),
    ("merit_consideration", r"\bmerit(?:s)?\s+consideration\b", "Replace 'merit(s) consideration' with 'of this study should be noted'.", False),
    ("delve", r"\bdelve[sd]?\b", "Replace 'delve' with 'examine' or 'investigate'.", False),
    ("tapestry", r"\btapestry\b", "Replace 'tapestry' with a concrete scientific noun.", False),
    ("paramount", r"\bparamount\b", "Replace 'paramount' with 'important' or 'key'.", False),
    ("holistic", r"\bholistic\b", "Replace 'holistic' with 'comprehensive' or 'integrated'.", False),
    ("multifaceted", r"\bmultifaceted\b", "Replace 'multifaceted' with 'diverse' or 'multiple'.", False),
    ("leveraging", r"\bleverag(?:e[sd]?|ing)\b", "Replace 'leveraging/leveraged' with 'using' or 'applying'.", False),
    # Informal / sports / compression-drift verbs caught in real audits
    ("trailed", r"\btrail(?:ed|ing|s)?\b", "Replace informal 'trailed/trailing' with 'was lower than' or 'fell below'.", True),
    ("pinpoint", r"\bpinpoint(?:ed|ing|s)?\b", "Replace informal 'pinpoint' with 'identify' or 'determine'.", True),
    ("roughly", r"\broughly\b", "Replace colloquial 'roughly' with 'approximately'.", True),
    ("outpaced", r"\boutpac(?:e[sd]?|ing)\b", "Replace informal 'outpaced' with 'outperformed' or 'exceeded'.", True),
    ("bolstered", r"\bbolster(?:ed|ing|s)?\b", "Replace informal 'bolstered' with 'improved' or 'supported'.", True),
    ("showcased", r"\bshowcas(?:e[sd]?|ing)\b", "Replace promotional 'showcased' with 'demonstrated' or 'illustrated'.", True),
]

BANNED_AI_RE = re.compile(
    r"\b(?:attained|surpassed|lowered|benchmarked|conferred|underscored|precluded|"
    r"amortiz\w*|indispensable|albeit|delve[sd]?|tapestry|paramount|holistic|"
    r"multifaceted|leverag(?:e[sd]?|ing)|merit(?:s)?\s+consideration|depressed|"
    r"pinpoint(?:ed|ing|s)?|trail(?:ed|ing|s)?|roughly|outpac(?:e[sd]?|ing)|"
    r"bolster(?:ed|ing|s)?|showcas(?:e[sd]?|ing))\b"
    r"|\b(?:Critically|Nevertheless),",
    re.I,
)

PROSE_VERSUS_RE = re.compile(r"(?<!-)\bversus\b(?!-)", re.I)

SEMICOLON_CLAUSE_RE = re.compile(
    r";\s+(?:however|therefore|thus|whereas|although|while|nevertheless|furthermore|"
    r"moreover|consequently|in contrast|as a result)\b",
    re.I,
)

# ---------------------------------------------------------------------------
# 2. Inanimate Possessives ('s / ’s) — Empirical Corpus Rate: 0.20 / 1k words
#    (almost exclusively named eponyms such as Student's, Young's, Dulbecco's
#    and vendor/human possessives such as manufacturer's).
# ---------------------------------------------------------------------------
EPONYM_OR_ANIMATE_STEMS = frozenset({
    # Statistical, mathematical, physical, chemical & biomedical eponyms
    "student", "young", "pearson", "spearman", "kendall", "wilcoxon", "fisher",
    "tukey", "bayes", "gauss", "shannon", "boltzmann", "michaelis", "hill",
    "parzen", "sanger", "dulbecco", "parkinson", "alzheimer", "huntington",
    "crohn", "hodgkin", "huxley", "kaplan", "meier", "cox", "bonferroni",
    "kolmogorov", "smirnov", "mann", "whitney", "kruskal", "wallis", "friedman",
    "dunn", "shapiro", "wilk", "levene", "welch", "cohen", "fleiss", "cronbach",
    "bland", "altman", "youden", "matthews", "jaccard", "tanimoto", "murcko",
    "lipinski", "veber", "pauling", "avogadro", "arrhenius", "henderson",
    "hasselbalch", "langmuir", "freundlich", "bragg", "planck", "einstein",
    "newton", "laplace", "fourier", "euler", "lagrange", "hamilton", "markov",
    "bellman", "voronoi", "delaunay", "kullback", "leibler", "jensen",
    "bhattacharyya", "wasserstein", "mahalanobis", "chebyshev", "minkowski",
    "hilbert", "banach", "dirichlet", "poisson", "bernoulli", "weibull",
    "pareto", "fick", "stokes", "reynolds", "darcy", "helmholtz", "gibbs",
    "crick", "watson", "mendel", "darwin", "gram", "schmidt", "cholesky",
    "householder", "arnoldi", "lanczos", "nelder", "mead", "levenberg",
    "marquardt", "kuhn", "tucker", "karush", "akaike", "gini", "huber",
    "cramer", "cramér", "ringer", "tyrode", "krebs", "hanks", "earle",
    "boyle", "charles", "ohm", "faraday", "maxwell", "helmholtz", "beer",
    "lambert", "snell", "doppler", "curie", "coulomb", "hooke", "pascal",
    "poiseuille", "bernoulli", "feynman", "turing", "shannon", "viterbi",
    # Animate / human / vendor nouns where 's is standard scientific English
    "manufacturer", "supplier", "vendor", "author", "editor", "reviewer",
    "patient", "subject", "participant", "donor", "clinician", "physician",
    "investigator", "researcher", "practitioner", "user", "operator",
    "women", "men", "children", "people", "person", "individual",
})

EPONYM_HEAD_NOUNS = frozenset({
    "test", "t-test", "law", "equation", "formula", "theorem", "lemma",
    "inequality", "divergence", "criterion", "medium", "buffer", "solution",
    "reagent", "disease", "syndrome", "constant", "principle", "transform",
    "paradox", "razor", "coefficient", "index", "rule", "v",
})

POSSESSIVE_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9\-]*)['’]s\b(?:\s+([A-Za-z][A-Za-z0-9\-]*))?")


def find_inanimate_possessives(text: str) -> list[dict]:
    """Return all disallowed inanimate possessives ('s / ’s) with actionable fix guidance."""
    hits = []
    for m in POSSESSIVE_RE.finditer(text):
        stem = m.group(1)
        next_word = (m.group(2) or "").lower()
        stem_l = stem.lower()
        if stem_l in EPONYM_OR_ANIMATE_STEMS:
            continue
        # Allow unlisted TitleCase surname immediately before a narrow eponymous noun (e.g., "Gini's coefficient")
        if re.fullmatch(r"[A-Z][a-z]+", stem) and next_word in EPONYM_HEAD_NOUNS:
            continue
        token = f"{stem}'s"
        ctx = text[max(0, m.start() - 25) : min(len(text), m.end() + 25)]
        hits.append({
            "rule": "inanimate_possessive",
            "token": token,
            "context": ctx,
            "advice": f"Rewrite inanimate possessive '{token} Y' using 'of' (e.g., 'the Y of {stem}').",
        })
    return hits


# ---------------------------------------------------------------------------
# 3. Telegraphic / Clipped Compression Prose Checks
# ---------------------------------------------------------------------------
TELEGRAPHIC_RULES: list[tuple[str, re.Pattern, str, bool]] = [
    (
        "tilde_approx",
        re.compile(r"~\s*\d"),
        "Replace telegraphic '~N' with 'approximately N' in manuscript prose.",
        True,
    ),
    (
        "prose_gt_number",
        re.compile(
            r"\b(?:across|with|over|for|of|than|containing|comprising|spanning|"
            r"covering|exceeding|included|includes|including|in|from|on)\s+>\s*\d[\d,]*(?:\.\d+)?\b",
            re.I,
        ),
        "Replace telegraphic prose '>N' with 'more than N' (e.g., 'across more than 3,000 compounds').",
        True,
    ),
    (
        "telegraphic_metric_paren",
        re.compile(r"\(\s*\d+(?:\.\d+)?\s+[a-z]{3,12}\s*;\s*\d+(?:\.\d+)?\s+[a-z]{3,12}"),
        "Expand telegraphic parenthetical metrics (e.g., '(0.3671 rat; 0.3850 mouse)' -> '(0.3671 in rats and 0.3850 in mice)').",
        True,
    ),
    (
        "bracket_abbr_in_parens",
        re.compile(r"\([^()]*\[[A-Za-z][A-Za-z0-9\-]{1,10}\][^()]*\)"),
        "Avoid nested '[ACR]' inside parentheses (collides with numbered citations); restructure the clause to use standard '(ACR)'.",
        True,
    ),
    (
        "bare_from_scratch",
        re.compile(
            r"(?<!\ba\s)(?<!\ban\s)(?<!\bthe\s)(?<!\bour\s)(?<!\btheir\s)(?<!\bits\s)"
            r"(?<!\bthis\s)(?<!\bthat\s)(?<!\beach\s)(?<!\bevery\s)(?<!\bone\s)(?<!\banother\s)"
            r"(?<!\bno\s)(?<!\bsingle\s)(?<!\bstandard\s)(?<!\bconventional\s)"
            r"\bfrom-scratch\s+(?:[A-Z][A-Za-z0-9\-]*(?<!s)|model|network|baseline|encoder|classifier|predictor)\b"
        ),
        "Restore missing determiner before singular 'from-scratch ...' (e.g., 'a/the from-scratch D-MPNN').",
        False,
    ),
    (
        "casual_comma_so",
        re.compile(r",\s+so\s+(?!that\b|far\b|long\b|much\b|many\b|few\b|little\b)", re.I),
        "Replace casual ', so ' splice with a new sentence ('Therefore,' / 'Consequently,') or restructure with 'Because ...,'.",
        False,
    ),
]


def find_telegraphic_slips(text: str, hard_only: bool = False) -> list[dict]:
    """Return telegraphic/clipped compression slips with actionable fix guidance."""
    hits = []
    for name, pat, advice, is_hard in TELEGRAPHIC_RULES:
        if hard_only and not is_hard:
            continue
        for m in pat.finditer(text):
            ctx = text[max(0, m.start() - 20) : min(len(text), m.end() + 25)]
            hits.append({
                "rule": name,
                "token": m.group(0),
                "context": ctx,
                "advice": advice,
                "hard": is_hard,
            })
    return hits


# ---------------------------------------------------------------------------
# 4. Leaked Inline Markdown Markup in Rendered DOCX Body Prose
# ---------------------------------------------------------------------------
DOCX_STRAY_MARKUP_RE = re.compile(
    r"(?:\*\*|[_^]\{[^}]+\}|(?<!\*)\*[A-Za-z]{2,}|[A-Za-z]{2,}\*\s+[A-Za-z])"
)


def find_docx_stray_markup(text: str) -> list[dict]:
    """Detect leaked markdown markup ('*in', 'vivo* PK', '**', '_{sub}', '^{sup}') in DOCX prose."""
    hits = []
    for m in DOCX_STRAY_MARKUP_RE.finditer(text):
        ctx = text[max(0, m.start() - 20) : min(len(text), m.end() + 20)]
        hits.append({
            "rule": "docx_stray_markup",
            "token": m.group(0),
            "context": ctx,
            "advice": "Fix inline-markup parser in DOCX builder (ensure closing '*' closes italics even when followed by a space).",
        })
    return hits


# ---------------------------------------------------------------------------
# 5. Accurate Data-Number Extraction (Does NOT Wipe Data Counts Sharing Parens With Years)
# ---------------------------------------------------------------------------
# Strip ONLY author-year citation parentheticals like (Smith et al., 2020) or (2020)
# and standalone 4-digit years (1900-2099), NEVER deleting '(3,299 records, priority dates 1975–2022)'.
AUTHOR_YEAR_CITE_RE = re.compile(
    r"\((?:[A-Z][A-Za-z\-]+(?:\s+(?:et\s+al\.|and\s+[A-Z][A-Za-z\-]+))?,?\s*)?(?:19|20)\d\d[a-z]?(?:\s*;\s*[A-Z][^)]*(?:19|20)\d\d[a-z]?)*\)"
)


def extract_data_numbers(text: str) -> set[str]:
    """Extract numeric tokens while excluding bracket citations and publication years only."""
    s = re.sub(r"\[[\d,\s–\-]+\]", "", text)
    s = AUTHOR_YEAR_CITE_RE.sub("", s)
    s = re.sub(r"\b(?:19|20)\d\d[a-z]?\b", "", s)
    return set(re.findall(r"\b\d+(?:,\d+)*(?:\.\d+)?%?\b", s))


# ---------------------------------------------------------------------------
# 6. Canonical Track Changes Author Identity (R15)
#    All English manuscript revisions produced by csbl-style-editor (CSBL style 교정)
#    MUST attribute Word Track Changes to CANONICAL_TRACKED_AUTHOR.
# ---------------------------------------------------------------------------
CANONICAL_TRACKED_AUTHOR = "CSBL Style Editor"

DISALLOWED_AD_HOC_EDITOR_AUTHORS = frozenset({
    "academic paper style editor",
    "csbl editorial review",
    "style editor",
    "3-axis style editor",
    "ml95 style editor",
    "adversarial style editor",
    "english proofreading",
    "ai editor",
    "claude",
    "codex",
    "gemini",
    "antigravity",
})


def validate_tracked_authors(authors: set[str] | list[str]) -> list[str]:
    """Validate Track Changes w:author labels against CANONICAL_TRACKED_AUTHOR (R15)."""
    issues: list[str] = []
    cleaned = sorted({a.strip() for a in authors if a and a.strip()})
    disallowed = [a for a in cleaned if a.lower() in DISALLOWED_AD_HOC_EDITOR_AUTHORS]
    if disallowed:
        issues.append(
            f"Disallowed ad-hoc Track Changes author label(s) {disallowed}. "
            f'Set w:author="{CANONICAL_TRACKED_AUTHOR}" (style_rules.CANONICAL_TRACKED_AUTHOR) in your DOCX builder.'
        )
    if CANONICAL_TRACKED_AUTHOR not in cleaned:
        issues.append(
            f'Tracked DOCX is missing canonical revision author w:author="{CANONICAL_TRACKED_AUTHOR}" '
            f"(found: {cleaned or ['<none>']}). Always run csbl-style-editor (CSBL style 교정) and emit "
            f'Track Changes with w:author="{CANONICAL_TRACKED_AUTHOR}".'
        )
    return issues


# ---------------------------------------------------------------------------
# 7. Non-Corpus Journalistic / Essayistic Cliché Guard (R16)
#    Detects op-ed / British-essayistic phrasing left untouched by timid
#    surface copyedits so manuscripts genuinely adopt crisp KAIST/Nature prose.
# ---------------------------------------------------------------------------
ESSAYISTIC_CLICHE_RULES: list[tuple[str, re.Pattern, str]] = [
    (
        "proving_ground",
        re.compile(r"\bproving\s+ground\b", re.I),
        "Replace journalistic 'proving ground' with formal academic phrasing (e.g., 'the most extensively investigated application area').",
    ),
    (
        "right_for_right_reasons",
        re.compile(r"\bright\s+for\s+the\s+right\s+reasons\b", re.I),
        "Replace colloquial 'right for the right reasons' with 'reflects the underlying biochemical mechanism'.",
    ),
    (
        "occupy_different_scale",
        re.compile(r"\boccup(?:y|ies|ied)\s+a\s+different\s+scale\b", re.I),
        "Replace essayistic 'occupy a different scale' with 'operate at a systemic/whole-body scale'.",
    ),
    (
        "cross_cutting_lessons",
        re.compile(r"\bcross-cutting\s+lessons?\s+emerge\b", re.I),
        "Replace essayistic 'cross-cutting lessons emerge' with 'these studies highlight key considerations'.",
    ),
    (
        "scientific_curiosities",
        re.compile(r"\bscientific\s+curiosities\b", re.I),
        "Replace op-ed 'scientific curiosities' with 'proof-of-concept demonstrations'.",
    ),
    (
        "optional_add_ons",
        re.compile(r"\boptional\s+add-ons?\b", re.I),
        "Replace informal 'optional add-ons' with 'secondary considerations' or state the requirement directly.",
    ),
    (
        "background_to_foreground",
        re.compile(r"\bfrom\s+background\s+to\s+foreground\b", re.I),
        "Replace figurative 'from background to foreground' with 'has become a primary priority'.",
    ),
    (
        "a_handful_of",
        re.compile(r"\ba\s+handful\s+of\b", re.I),
        "Replace colloquial 'a handful of' with 'a small number of' or 'a limited panel of'.",
    ),
    (
        "head_on",
        re.compile(r"\bhead-on\b", re.I),
        "Replace informal 'head-on' with 'directly'.",
    ),
    (
        "first_class_citizens",
        re.compile(r"\bfirst-class\s+citizens?\b", re.I),
        "Replace informal software jargon 'first-class citizens' with 'core components'.",
    ),
    (
        "plausible_roadmap_unfolds",
        re.compile(r"\bplausible\s+roadmap\b|\bunfolds?\s+over\s+(?:three|several)\s+horizons?\b", re.I),
        "Replace essayistic 'plausible roadmap unfolds' with 'a three-horizon roadmap can be outlined'.",
    ),
    (
        "structural_tension",
        re.compile(r"\bstructural\s+tension\s+underlies\b", re.I),
        "Replace essayistic 'structural tension underlies' with 'a fundamental limitation of ... is that'.",
    ),
]


def find_essayistic_cliches(text: str) -> list[dict]:
    """Return journalistic / essayistic clichés that violate high-impact scientific review prose (R16)."""
    hits = []
    for name, pat, advice in ESSAYISTIC_CLICHE_RULES:
        for m in pat.finditer(text):
            ctx = text[max(0, m.start() - 25) : min(len(text), m.end() + 25)]
            hits.append({
                "rule": f"essayistic_cliche:{name}",
                "token": m.group(0),
                "context": ctx,
                "advice": advice,
            })
    return hits


# ---------------------------------------------------------------------------
# 8. Domain-Alien NLP Jargon & Pedantic Intro Meta-Definitions (R18)
#    Catches NLP-borrowed "auxiliary corpora" in molecular/biomedical ML
#    manuscripts (while allowing legitimate text/literature corpora) and
#    pedantic 'Throughout this study, "X" denotes ...' definitions in Intro.
# ---------------------------------------------------------------------------
DOMAIN_ALIEN_CORPORA_RE = re.compile(
    r"\b(?:"
    r"(?:auxiliary|molecular|pre-training|pretraining|bioassay|chemical|compound|"
    r"metabolism-focused|multi-modality|multimodal|experimental|structure-derived|"
    r"distinct\s+(?:biological\s+or\s+structure-derived|auxiliary)|"
    r"(?:two|three|four|five|six|large|larger|smaller|remaining)(?:\s+(?:auxiliary|pre-training))?)"
    r"\s+corpora"
    r"|(?:auxiliary|molecular|pre-training|pretraining|bioassay|chemical|compound)\s+corpus"
    r"|corpus-specific|corpus\s+size|corpus\s+construction"
    r")\b",
    re.I,
)

INTRO_META_DEFINITION_RE = re.compile(
    r"\bThroughout\s+this\s+(?:study|paper|work|article|manuscript),\s+"
    r"(?:the\s+term\s+)?[\"\u201c']?[A-Za-z][A-Za-z0-9\-\s]{0,24}[\"\u201d']?\s+"
    r"(?:denotes|refers\s+to)\b",
    re.I,
)


def find_domain_alien_corpora(text: str) -> list[dict]:
    """Detect NLP-borrowed 'auxiliary/molecular corpora' in biomedical/cheminformatics prose (R18)."""
    hits = []
    for m in DOMAIN_ALIEN_CORPORA_RE.finditer(text):
        token = m.group(0)
        ctx = text[max(0, m.start() - 25) : min(len(text), m.end() + 25)]
        # Never flag genuine NLP/text/literature corpus discussions
        if re.search(r"\b(?:text|literature|pubmed|clinical\s+notes?|biomedical\s+text|document|paper)\s+corpor", ctx, re.I):
            continue
        repl = "datasets" if "corpora" in token.lower() else "dataset"
        hits.append({
            "rule": "domain_alien_corpora",
            "token": token,
            "context": ctx,
            "advice": f"Replace NLP-borrowed '{token}' with domain-standard '{repl}' (or 'data sources') in molecular/biomedical ML prose.",
        })
    return hits


def find_intro_meta_definitions(text: str) -> list[dict]:
    """Detect pedantic 'Throughout this study, \"X\" denotes ...' sentences in Introduction (R18)."""
    hits = []
    for m in INTRO_META_DEFINITION_RE.finditer(text):
        token = m.group(0)
        ctx = text[max(0, m.start() - 15) : min(len(text), m.end() + 35)]
        hits.append({
            "rule": "intro_meta_definition",
            "token": token,
            "context": ctx,
            "advice": (
                "Remove pedantic meta-definition ('Throughout this study, \"X\" denotes ...') from Introduction; "
                "fold the distinction naturally into the pipeline description or move formal notation to Materials and Methods."
            ),
        })
    return hits


# ---------------------------------------------------------------------------
# 9. Author-Voice Word Retention & Pre-Edit Baseline Triage (R17)
#    Prevents over-editing already well-written English manuscripts by
#    computing token-level retention vs. original and routing clean drafts
#    into LIGHT_TOUCH (surgical copyedit, >=85% retention) mode.
# ---------------------------------------------------------------------------
def compute_word_retention(orig_text: str, rev_text: str) -> float:
    """Return word-level SequenceMatcher similarity in [0.0, 1.0] between original and revised prose."""
    orig_toks = orig_text.split()
    rev_toks = rev_text.split()
    if not orig_toks and not rev_toks:
        return 1.0
    if not orig_toks or not rev_toks:
        return 0.0
    return difflib.SequenceMatcher(None, orig_toks, rev_toks).ratio()


def triage_edit_mode(text: str, intro_text: str = "") -> dict:
    """Assess baseline English cleanliness to recommend 'light_touch' vs 'full_align' (R17)."""
    words = len(text.split())
    if words == 0:
        return {"recommended_mode": "light_touch", "defect_count": 0, "defects_per_1k": 0.0}
    hard_defects = (
        text.count("—")
        + len(find_inanimate_possessives(text))
        + len(find_telegraphic_slips(text, hard_only=True))
        + len(find_essayistic_cliches(text))
        + len(SEMICOLON_CLAUSE_RE.findall(text))
        + len(BANNED_AI_RE.findall(text))
        + len(find_domain_alien_corpora(text))
        + len(find_intro_meta_definitions(intro_text or text))
    )
    cliche_count = len(find_essayistic_cliches(text))
    rate = round(1000.0 * hard_defects / max(1, words), 2)
    # Clean, well-written English drafts (<=4.0 defects/1k words and 0 essayistic clichés) -> light_touch!
    mode = "light_touch" if (rate <= 4.0 and cliche_count == 0) else "full_align"
    return {
        "recommended_mode": mode,
        "words": words,
        "defect_count": hard_defects,
        "essayistic_cliches": cliche_count,
        "defects_per_1k": rate,
        "suggested_min_retention": 0.85 if mode == "light_touch" else 0.0,
    }
