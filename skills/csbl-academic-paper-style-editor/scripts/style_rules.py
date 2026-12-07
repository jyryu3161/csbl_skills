#!/usr/bin/env python3
"""
Single Source of Truth (SSOT) for deterministic academic-English style rules
shared by `audit_manuscript_style.py`, `adversarial_95_workflow.py`,
`scripts/mechanical_guard.py`, and `test_style_guards.py`.

Every rule returns an actionable error message that names the exact fix.
"""
from __future__ import annotations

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
