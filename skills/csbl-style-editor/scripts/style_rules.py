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


# ---------------------------------------------------------------------------
# 10. Scientific Title & Title-Abstract Alignment Rules (CSBL style 교정)
#     Grounded in 377-paper CSBL corpus title metrics + International journal
#     guidelines (Nature, Science, Cell, PNAS, NAR, BiB) + Domestic Korean
#     academic writing standards (KCSE, KAMJE, Wordvice/Editage Korea).
# ---------------------------------------------------------------------------
JOURNAL_TITLE_LIMITS: dict[str, dict] = {
    "nature": {"label": "Nature", "max_chars": 75, "max_words": 15, "disallow_colon": True, "case": "sentence", "abstract_max_words": 200},
    "nature communications": {"label": "Nature Communications", "max_words": 15, "max_chars": 135, "disallow_colon": True, "case": "sentence", "abstract_max_words": 150},
    "nature biotechnology": {"label": "Nature Biotechnology", "max_chars": 90, "max_words": 15, "disallow_colon": False, "case": "sentence", "abstract_max_words": 150},
    "nature methods": {"label": "Nature Methods", "max_chars": 90, "max_words": 15, "disallow_colon": False, "case": "sentence", "abstract_max_words": 150},
    "nature machine intelligence": {"label": "Nature Machine Intelligence", "max_chars": 90, "max_words": 15, "disallow_colon": False, "case": "sentence", "abstract_max_words": 150},
    "nature chemical biology": {"label": "Nature Chemical Biology", "max_chars": 90, "max_words": 15, "disallow_colon": False, "case": "sentence", "abstract_max_words": 150},
    "science": {"label": "Science", "max_chars": 96, "max_words": 16, "disallow_colon": False, "case": "sentence", "abstract_max_words": 125},
    "pnas": {"label": "PNAS", "max_chars": 135, "max_words": 20, "disallow_colon": True, "case": "sentence", "abstract_max_words": 250},
    "proceedings of the national academy of sciences": {"label": "PNAS", "max_chars": 135, "max_words": 20, "disallow_colon": True, "case": "sentence", "abstract_max_words": 250},
    "cell": {"label": "Cell", "max_chars": 145, "max_words": 15, "disallow_colon": False, "case": "title", "abstract_max_words": 150},
    "cell systems": {"label": "Cell Systems", "max_chars": 145, "max_words": 15, "disallow_colon": False, "case": "title", "abstract_max_words": 150},
    "briefings in bioinformatics": {"label": "Briefings in Bioinformatics", "max_chars": 150, "max_words": 18, "disallow_colon": False, "case": "sentence", "abstract_max_words": 265},
    "nucleic acids research": {"label": "Nucleic Acids Research", "max_chars": 150, "max_words": 18, "disallow_colon": False, "case": "sentence", "abstract_max_words": 200},
    "metabolic engineering": {"label": "Metabolic Engineering", "max_chars": 150, "max_words": 18, "disallow_colon": False, "case": "sentence", "abstract_max_words": 250},
    "genome biology": {"label": "Genome Biology", "max_chars": 150, "max_words": 18, "disallow_colon": False, "case": "sentence", "abstract_max_words": 350},
    "bioinformatics": {"label": "Bioinformatics", "max_chars": 150, "max_words": 18, "disallow_colon": False, "case": "sentence", "abstract_max_words": 250},
}

TITLE_DEADWOOD_OPENER_RE = re.compile(
    r"^(?:a\s+|an\s+|the\s+)?(?:study|research|investigation|report)\s+(?:on|of|into|about)\b",
    re.I,
)
TITLE_WEAK_OPENER_RE = re.compile(
    r"^(?:a\s+|an\s+|the\s+)?(?:development|application)\s+of\b",
    re.I,
)
TITLE_HYPE_HARD_RE = re.compile(
    r"\b(?:revolutioniz\w*|unleash\w*|game[- ]changing|paradigm[- ]shifting|"
    r"groundbreaking|cutting[- ]edge|pioneering|transformative|breakthrough|supercharg\w*)\b",
    re.I,
)
TITLE_NOVEL_RE = re.compile(r"\bnovel\b", re.I)

TITLE_BREAK_WORDS = frozenset({
    "a", "an", "the", "of", "for", "in", "on", "by", "with", "via", "using", "from",
    "to", "into", "across", "between", "through", "under", "over", "at", "as",
    "against", "toward", "towards", "without", "within", "during", "among", "upon",
    "and", "or", "nor", "but", "versus", "vs",
    "enables", "enable", "reveals", "reveal", "predicts", "predict", "improves", "improve",
    "identifies", "identify", "uncovers", "uncover", "accelerates", "accelerate",
    "drives", "drive", "enhances", "enhance", "yields", "yield", "achieves", "achieve",
    "demonstrates", "demonstrate", "mediates", "mediate", "regulates", "regulate",
    "facilitates", "facilitate", "facilitating", "is", "are", "can", "induces", "induce",
    "promotes", "promote", "suppresses", "suppress", "prevents", "prevent",
})
NOUN_STACK_HEAD_WORDS = frozenset({
    "method", "methods", "model", "models", "system", "systems", "framework", "frameworks",
    "approach", "approaches", "development", "evaluation", "prediction", "analysis",
    "platform", "tool", "pipeline", "algorithm", "network", "networks", "study", "strategy",
})
UNIVERSAL_TITLE_ACRONYMS = frozenset({
    "DNA", "RNA", "CRISPR", "COVID", "SARS", "AI", "ML", "LLM", "LLMS", "2D", "3D", "4D",
    "NMR", "MRI", "CT", "PET", "ATP", "NADH", "NADPH", "HIV", "HPV", "HBV", "HCV",
    "FDA", "OECD", "WHO", "UK", "US", "USA", "EU", "UV", "IR", "MS", "HPLC", "PCR",
    "ELISA", "FACS", "GWAS", "TCGA", "PDB", "ESM", "GPT", "BERT", "CNN", "GNN", "GCN",
    "GAT", "VAE", "GAN", "MLP", "SVM", "ROC", "AUC", "AUROC", "PK", "PD", "ADME",
    "ADMET", "DDI", "DDIS", "DILI", "GEM", "GEMS", "FBA", "AAV", "EC", "TF", "TFS",
    "BGC", "BGCS", "PHB", "PHA", "PLA", "BTEX", "STAGE", "MEMOTE", "MIBIG", "BL21", "DE3",
})

TITLE_ABSTRACT_STOPWORDS = frozenset({
    "the", "and", "for", "with", "from", "that", "this", "these", "those", "into", "over",
    "under", "across", "between", "through", "within", "without", "during", "using", "used",
    "based", "driven", "study", "paper", "work", "method", "methods", "approach", "approaches",
    "analysis", "analyses", "model", "models", "modeling", "modelling", "system", "systems",
    "framework", "tool", "tools", "pipeline", "data", "dataset", "datasets", "high", "low",
    "new", "novel", "comprehensive", "systematic", "large", "scale", "small", "multi",
    "prediction", "predicting", "predict", "predicts", "evaluation", "evaluating", "benchmark",
    "benchmarking", "review", "challenges", "opportunities", "perspectives", "current", "status",
    "applications", "application", "development", "design", "towards", "toward", "beyond",
    "via", "its", "our", "their", "are", "was", "were", "been", "have", "has", "can", "may",
    "also", "such", "both", "more", "most", "than", "only", "each", "many", "other", "first",
    "second", "well", "however", "notably", "therefore", "thus", "here", "show", "shows",
    "showed", "demonstrate", "demonstrated", "reveal", "reveals", "revealed", "enable",
    "enables", "enabled", "improve", "improves", "improved", "achieve", "achieves", "achieved",
})


def classify_title_structure(title: str) -> str:
    """Classify a scientific paper title into CSBL empirical taxonomy."""
    t = re.sub(r"\s+", " ", (title or "").strip()).rstrip(".")
    if not t:
        return "empty"
    if "?" in t:
        return "interrogative"
    if ":" in t:
        left = t.split(":", 1)[0].strip()
        if len(left.split()) <= 3:
            return "tool_or_short_colon"
        return "compound_colon"
    if re.search(
        r"\b(?:enables?|reveals?|predicts?|identifies?|improves?|uncovers?|accelerates?|"
        r"drives?|enhances?|yields?|achieves?|demonstrates?|mediates?|regulates?|"
        r"induces?|promotes?|suppresses?|prevents?|is|are|can)\b",
        t,
    ):
        return "declarative"
    if re.match(r"^[A-Z][a-z]+ing\b", t):
        return "gerund_nominal"
    return "descriptive_nominal"


def resolve_journal_title_policy(journal: str) -> dict | None:
    """Match a target journal name against known international title/abstract caps."""
    if not journal:
        return None
    j = re.sub(r"\s+", " ", journal.strip().lower())
    if j in JOURNAL_TITLE_LIMITS:
        return JOURNAL_TITLE_LIMITS[j]
    # Exact-substring preference (longest key first so 'nature communications' beats 'nature')
    for key in sorted(JOURNAL_TITLE_LIMITS, key=len, reverse=True):
        if key == j or (len(key) >= 5 and key in j):
            return JOURNAL_TITLE_LIMITS[key]
    return None


def _find_noun_stacks(title: str) -> list[str]:
    """Detect Korean-style unhyphenated consecutive noun stacks (>=5-6 bare nouns)."""
    stacks: list[str] = []
    # Split on punctuation (: ; , — – / ())
    for seg in re.split(r"[:;,—–/()]", title):
        run: list[str] = []
        for raw_tok in seg.split():
            tok = re.sub(r"^[^A-Za-z0-9-]+|[^A-Za-z0-9-]+$", "", raw_tok)
            if not tok:
                continue
            low = tok.lower()
            if low in TITLE_BREAK_WORDS or "-" in tok or re.fullmatch(r"\d+(?:\.\d+)?", tok):
                if len(run) >= 6 or (len(run) >= 5 and run[-1].lower() in NOUN_STACK_HEAD_WORDS):
                    stacks.append(" ".join(run))
                run = []
            else:
                run.append(tok)
        if len(run) >= 6 or (len(run) >= 5 and run[-1].lower() in NOUN_STACK_HEAD_WORDS):
            stacks.append(" ".join(run))
    return stacks


def audit_title(title: str, journal: str = "") -> dict:
    """Deterministic CSBL title auditor (377-paper corpus + international + Korean guides)."""
    raw = (title or "").strip()
    norm = re.sub(r"\s+", " ", raw)
    words = len(norm.split()) if norm else 0
    chars = len(norm)
    structure = classify_title_structure(norm)
    policy = resolve_journal_title_policy(journal)

    hard_errors: list[dict] = []
    warnings: list[dict] = []

    if words < 3:
        hard_errors.append({
            "rule": "empty_or_trivial_title",
            "advice": "Provide a complete scientific title encoding target, method/system, and scope.",
        })
        return {
            "title": norm, "words": words, "chars": chars, "structure": structure,
            "journal_policy": policy, "hard_errors": hard_errors, "warnings": warnings,
            "passed": False,
        }

    letters = [c for c in norm if c.isalpha()]
    if len(letters) >= 12 and all(c.isupper() for c in letters):
        hard_errors.append({
            "rule": "all_caps_title",
            "advice": "Convert ALL-CAPS title to journal-compliant Sentence case or Title Case.",
        })

    if norm.endswith("."):
        hard_errors.append({
            "rule": "trailing_period",
            "advice": "Remove the trailing period (.) from the manuscript title.",
        })

    if "—" in norm:
        hard_errors.append({
            "rule": "em_dash_in_title",
            "advice": "Replace em-dash (—) in the title with a colon (:) or restructure cleanly without dashes.",
        })

    for hit in find_inanimate_possessives(norm):
        hard_errors.append({
            "rule": "inanimate_possessive_in_title",
            "token": hit["token"],
            "advice": hit["advice"],
        })

    m_dead = TITLE_DEADWOOD_OPENER_RE.search(norm)
    if m_dead:
        hard_errors.append({
            "rule": "deadwood_opener",
            "token": m_dead.group(0),
            "advice": f"Delete Korean-style literal filler opener '{m_dead.group(0)}' and front-load the core topic/finding.",
        })

    for m_hype in TITLE_HYPE_HARD_RE.finditer(norm):
        hard_errors.append({
            "rule": "hype_or_ai_slop_title",
            "token": m_hype.group(0),
            "advice": f"Remove promotional/AI-slop word '{m_hype.group(0)}' from the title; state the concrete scientific advance.",
        })

    if policy:
        jlabel = policy["label"]
        if policy.get("max_chars") and chars > policy["max_chars"]:
            hard_errors.append({
                "rule": "journal_char_limit_exceeded",
                "advice": f"{jlabel} title cap is <= {policy['max_chars']} characters (current: {chars} chars). Compress to fit.",
            })
        if policy.get("max_words") and words > policy["max_words"]:
            hard_errors.append({
                "rule": "journal_word_limit_exceeded",
                "advice": f"{jlabel} title cap is <= {policy['max_words']} words (current: {words} words). Trim non-essential modifiers.",
            })
        if policy.get("disallow_colon") and ":" in norm:
            warnings.append({
                "rule": "journal_colon_discouraged",
                "advice": f"{jlabel} guidelines discourage colons/punctuation in titles; consider a single-clause nominal or declarative title.",
            })
    else:
        if words > 16 or chars > 135:
            warnings.append({
                "rule": "title_length_above_sweet_spot",
                "advice": f"Title is {words} words / {chars} chars (CSBL 377-paper median: 12w / 92c; sweet spot: 10–15 words, <=120 chars).",
            })

    if TITLE_NOVEL_RE.search(norm):
        warnings.append({
            "rule": "novel_filler",
            "token": "novel",
            "advice": "Avoid 'novel' in titles (0.8% in CSBL 377-paper corpus; 0.0% in ML_AI & Review); specify what is technically new instead.",
        })

    m_weak = TITLE_WEAK_OPENER_RE.search(norm)
    if m_weak:
        warnings.append({
            "rule": "weak_generic_opener",
            "token": m_weak.group(0),
            "advice": f"Consider replacing generic opener '{m_weak.group(0)}' with a sharper topic-first or ToolName: Subtitle phrasing.",
        })

    if "?" in norm:
        warnings.append({
            "rule": "interrogative_title",
            "advice": "Avoid question-mark (?) titles for original research (0.5% in CSBL corpus; lower citation rate); prefer descriptive or declarative phrasing.",
        })

    for st in _find_noun_stacks(norm):
        warnings.append({
            "rule": "korean_noun_stack",
            "token": st,
            "advice": f"Unpack long consecutive noun stack '{st}' using prepositions ('of', 'for', 'using') and hyphenated compound modifiers.",
        })

    # Flag unexplained niche ALL-CAPS acronyms outside ToolName: prefix and universal whitelist
    tool_prefix = norm.split(":", 1)[0].strip() if ":" in norm else ""
    for m_acr in re.finditer(r"\b([A-Z]{3,8})\b", norm):
        tok = m_acr.group(1)
        if tok in UNIVERSAL_TITLE_ACRONYMS:
            continue
        if tool_prefix and m_acr.start() < len(tool_prefix):
            continue
        warnings.append({
            "rule": "unexplained_acronym_in_title",
            "token": tok,
            "advice": f"Verify whether acronym '{tok}' is universally understood by {policy['label'] if policy else 'target journal'} readers; spell it out if niche.",
        })

    return {
        "title": norm,
        "words": words,
        "chars": chars,
        "structure": structure,
        "journal_policy": policy,
        "hard_errors": hard_errors,
        "warnings": warnings,
        "passed": len(hard_errors) == 0,
    }


def _extract_content_terms(text: str) -> list[str]:
    toks = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text or "")
    out: list[str] = []
    seen: set[str] = set()
    for t in toks:
        low = t.lower().strip("-")
        if len(low) < 3 or low in TITLE_ABSTRACT_STOPWORDS:
            continue
        if low not in seen:
            seen.add(low)
            out.append(low)
    return out


def _term_matches_text(term: str, haystack_lower: str) -> bool:
    if re.search(rf"\b{re.escape(term)}\b", haystack_lower):
        return True
    # Stem/prefix match for inflections (e.g., pharmacokinetic/pharmacokinetics, enzyme/enzymes)
    stem = term[:-1] if term.endswith("s") and len(term) > 4 else term
    if len(stem) >= 5 and re.search(rf"\b{re.escape(stem[:max(5, len(stem) - 2)])}[a-z0-9\-]*", haystack_lower):
        return True
    # Hyphenated compound split match (e.g., "drug-drug" or "genome-scale")
    if "-" in term:
        parts = [p for p in term.split("-") if len(p) >= 3 and p not in TITLE_ABSTRACT_STOPWORDS]
        if parts and all(_term_matches_text(p, haystack_lower) for p in parts):
            return True
    return False


def check_title_abstract_alignment(title: str, abstract: str, journal: str = "") -> dict:
    """Verify Promise-Delivery alignment, SEO front-loading, and CSBL Abstract gates."""
    abs_clean = re.sub(r"\s+", " ", (abstract or "").strip())
    abs_low = abs_clean.lower()
    abs_words = abs_clean.split()
    first_100 = " ".join(abs_words[:100]).lower()

    key_terms = _extract_content_terms(title)
    covered = [t for t in key_terms if _term_matches_text(t, abs_low)]
    missing = [t for t in key_terms if t not in covered]
    frontloaded = [t for t in key_terms if _term_matches_text(t, first_100)]

    cov_ratio = round(len(covered) / max(1, len(key_terms)), 3) if key_terms else 1.0
    front_ratio = round(len(frontloaded) / max(1, len(key_terms)), 3) if key_terms else 1.0

    issues: list[dict] = []
    if missing:
        issues.append({
            "severity": "HIGH" if cov_ratio < 0.6 else "MED",
            "rule": "title_abstract_promise_gap",
            "detail": f"Title key term(s) absent from Abstract: {missing}. Align Title scope with Abstract claims.",
        })
    if key_terms and front_ratio < 0.5:
        issues.append({
            "severity": "LOW",
            "rule": "abstract_seo_frontloading",
            "detail": f"Only {int(front_ratio * 100)}% of Title key terms appear in the first 100 words of the Abstract (target >= 60% for PubMed/Scholar discoverability).",
        })

    # Abstract structural/style checks
    policy = resolve_journal_title_policy(journal)
    max_w = (policy or {}).get("abstract_max_words", 265)
    if len(abs_words) > max_w + 35:
        issues.append({
            "severity": "MED",
            "rule": "abstract_word_count_over",
            "detail": f"Abstract has {len(abs_words)} words (target <= {max_w} words for {(policy or {}).get('label', 'CSBL standard')}).",
        })
    if re.search(r"\[\d+(?:[,\s–\-]+\d+)*\]", abs_clean) or AUTHOR_YEAR_CITE_RE.search(abs_clean):
        issues.append({
            "severity": "MED",
            "rule": "citation_in_abstract",
            "detail": "Avoid numbered or author-year citations inside the Abstract unless explicitly permitted by the journal.",
        })
    if "—" in abs_clean:
        issues.append({
            "severity": "HIGH",
            "rule": "em_dash_in_abstract",
            "detail": "Remove em-dash (—) from the Abstract (CSBL zero em-dash invariant).",
        })
    ai_hits = sorted(set(BANNED_AI_RE.findall(abs_clean)))
    if ai_hits:
        issues.append({
            "severity": "MED",
            "rule": "ai_diction_in_abstract",
            "detail": f"Replace non-corpus AI diction in Abstract: {ai_hits}.",
        })
    has_pivot = bool(re.search(
        r"\b(?:here,\s*we|in\s+this\s+study,\s*we|we\s+(?:present|report|develop(?:ed)?|"
        r"propose(?:d)?|introduce(?:d)?|investigate(?:d)?|evaluate(?:d)?|construct(?:ed)?|"
        r"engineer(?:ed)?|describe|show|demonstrate))\b",
        abs_clean,
        re.I,
    ))
    if len(abs_words) >= 80 and not has_pivot:
        issues.append({
            "severity": "LOW",
            "rule": "abstract_missing_explicit_pivot",
            "detail": "Consider an explicit CSBL Move-3 pivot ('Here, we...' or 'In this study, we...') to separate background from your contribution.",
        })

    return {
        "title_key_terms": key_terms,
        "covered_in_abstract": covered,
        "missing_from_abstract": missing,
        "coverage_ratio": cov_ratio,
        "frontloaded_in_first_100w_ratio": front_ratio,
        "abstract_word_count": len(abs_words),
        "abstract_target_max_words": max_w,
        "has_explicit_pivot": has_pivot,
        "issues": issues,
        "passed": not any(i["severity"] == "HIGH" for i in issues),
    }


# ---------------------------------------------------------------------------
# 11. Cross-Section Anti-Copy-Paste & Full 8-Section IMRaD Role Guards (R19)
#     Empirically calibrated on 267 published Research papers in the 377-paper
#     CSBL corpus (Abstract<->Methods 0.0%, Results 0.8%, Discussion 1.9%,
#     Conclusion 2.7%, Intro 5.2%; Discussion<->Conclusion 3.6%;
#     Results<->Conclusion 4.5%; Figure Legends<->Discussion 1.9%;
#     Table Captions we/our 0.0%). Enforces strict per-section roles across
#     ALL 8 sections: Abstract, Introduction, Methods, Results, Discussion,
#     Conclusion, Figure Legends, and Table Captions.
# ---------------------------------------------------------------------------
_ABBREV_DOT_RE = re.compile(r"\b(et\s+al|Fig|Figs|Eq|Eqs|Ref|Refs|Tab|Dr|Prof|No|nos|vs|e\.g|i\.e|etc|Vol|v\d)\.", re.I)
_INLINE_MARKUP_RE = re.compile(r"\*\*\*([^*]+)\*\*\*|\*\*([^*]+)\*\*|\*([^*]+)\*|\^\{([^}]+)\}|_\{([^}]+)\}")
_CALLOUT_PAREN_RE = re.compile(r"\((?:Supplementary\s+)?(?:Figs?\.?|Figures?|Tables?|Methods?|Text|Data)[^)]*\)", re.I)
_BRACKET_CITE_RE = re.compile(r"\[\d+(?:[,\s–\-]+\d+)*\]")
_ABSTRACT_FIG_CALLOUT_RE = re.compile(r"\((?:Supplementary\s+)?(?:Fig(?:ure)?s?\.?|Tables?)\s*S?\d+[A-Za-z]?(?:[,\s–\-]+[^)]*)?\)", re.I)
_PROCEDURAL_MINUTIAE_RE = re.compile(
    r"\b(?:AdamW?\s+optimizer|learning\s+rate\s+of\s+[\de.\-]+|batch\s+size\s+of\s+\d+|"
    r"dropout\s+rate\s+of\s+0?\.\d+|weight\s+decay\s+of\s+[\de.\-]+|"
    r"random\s+seed\s+\d+|PyTorch\s+\d|TensorFlow\s+\d|Python\s+3\.\d+|"
    r"hyperparameter\s+grid)\b",
    re.I,
)
_INTRO_PIVOT_OPENER_RE = re.compile(
    r"^(?:Here,\s+we|In\s+this\s+(?:study|work|paper|article),\s+we)\b",
    re.I,
)
_INTRO_OVERVIEW_CUE_RE = re.compile(
    r"\b(?:here,\s*(?:we|a|an|the)|in\s+this\s+(?:study|work|paper|article),\s*(?:we|a|an|the|[A-Z])|"
    r"this\s+(?:study|work|paper)\s+(?:presents?|reports?|develops?|proposes?|introduces?|investigates?|evaluates?|addresses?|describes?|examines?|compares?|aims?)|"
    r"we\s+(?:present|report|develop(?:ed)?|propose(?:d)?|introduce(?:d)?|"
    r"investigate(?:d)?|evaluate(?:d)?|systematically|construct(?:ed)?|engineer(?:ed)?|aim|design(?:ed)?|"
    r"show(?:ed)?|demonstrat(?:e[sd]?|ing)|find|found|identif(?:y|ied)|analy[sz](?:e[sd]?)|"
    r"examin(?:e[sd]?)|compar(?:e[sd]?)|characteriz(?:e[sd]?)|us(?:e[sd]?)|appl(?:y|ied)|"
    r"buil[dt]|creat(?:e[sd]?)|generat(?:e[sd]?)|perform(?:ed)?|conduct(?:ed)?|"
    r"elucidat(?:e[sd]?)|reveal(?:ed)?|establish(?:ed)?|explor(?:e[sd]?)))\b",
    re.I,
)
_INTRO_OWN_STUDY_RE = re.compile(
    r"\b(?:we|our|this\s+(?:study|work|paper|framework|model|method|pipeline|approach)|"
    r"the\s+(?:proposed|developed)\s+(?:model|method|framework|pipeline|approach|tool))\b",
    re.I,
)
_INTRO_RESULT_LEAK_RE = re.compile(
    r"(?:\b(?:achieved\s+(?:an?\s+|the\s+)?(?:highest|best|superior|state-of-the-art|accuracy|AUROC|AUC|AUPRC|R[²2]|F1|\d+(?:\.\d+)?%?)|"
    r"outperformed|exceeded|surpassed|selected\s+by\s+ablation|"
    r"reduced\s+\w+(?:\s+\w+)?\s+from\s+\d+(?:\.\d+)?%?\s+to\s+\d+(?:\.\d+)?%?|"
    r"improved\s+\w+(?:\s+\w+)?\s+(?:by|from)\s+\d+(?:\.\d+)?%?)\b"
    r"|(?:R[²2]|AUROC|AUC|AUPRC|RMSE|MAE|F1)\s*(?:=|of)\s*0?\.\d+"
    r"|\b[pP]\s*[<≤=]\s*0\.\d+)",
)
_METHODS_RESULT_LEAK_RE = re.compile(
    r"(?:\b(?:achieved\s+(?:an?|the)\s+(?:highest|best|R[²2]|AUROC|AUC|accuracy|F1)|"
    r"outperformed|exceeded\s+(?:all|the)\s+baselines?|selected\s+by\s+ablation|"
    r"significantly\s+(?:improved|outperformed|exceeded)|"
    r"showed\s+the\s+(?:highest|lowest|best)\s+(?:R[²2]|AUROC|AUC|RMSE|error|accuracy))\b"
    r"|(?:R[²2]|AUROC|AUC|AUPRC|RMSE|MAE|F1)\s*(?:=|of)\s*0?\.\d+)",
    re.I,
)
_METHODS_STAT_THRESHOLD_RE = re.compile(
    r"\b(?:threshold|cutoff|cut-off|significance\s+level|considered\s+(?:statistically\s+)?significant|alpha\s*=)\b",
    re.I,
)
_INTERPRETIVE_SPECULATION_RE = re.compile(
    r"\b(?:one\s+possible\s+explanation|taken\s+together,|these\s+findings\s+(?:suggest|highlight|demonstrate|indicate)|"
    r"limitations?\s+of\s+this\s+study|future\s+(?:work|studies)\s+(?:should|could|will|may))\b",
    re.I,
)
_SUBJECT_FIG_TABLE_RE = re.compile(
    r"(?:^|\.\s+)(?:Fig\.|Figure|Table)\s+S?\d+[A-Za-z]?\s+(?:shows|showed|demonstrates|demonstrated|illustrates|illustrated|presents|presented|summarizes|summarized|depicts|depicted)\b",
)
_FIRST_PERSON_RE = re.compile(r"\b(?:[Ww]e|[Oo]ur|(?<!\d\s)(?<!\d)us)\b")
_SUMMARY_OPENER_RE = re.compile(
    r"^(?:In\s+(?:conclusion|summary),|To\s+(?:conclude|summarize),|Taken\s+together,|Overall,\s+(?:our|these)\s+(?:results|findings))\b",
    re.I,
)
_LIMITATION_CUE_RE = re.compile(
    r"\b(?:limitations?|caveats?|future\s+(?:work|studies)|remain(?:s)?\s+to\s+be|should\s+be\s+noted|constrained\s+by|drawbacks?)\b",
    re.I,
)
_DECIMAL_METRIC_RE = re.compile(r"\b(?:\d+\.\d+%?|\d{1,3}(?:,\d{3})*%)\b")


def split_clean_sentences(text: str, min_words: int = 5) -> list[str]:
    """Split prose into clean sentences while protecting common scientific abbreviations."""
    s = re.sub(r"\s+", " ", (text or "").strip())
    if not s:
        return []
    safe = _ABBREV_DOT_RE.sub(lambda m: m.group(0)[:-1] + "<DOT>", s)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", safe)
    return [r.replace("<DOT>", ".").strip() for r in raw if len(r.split()) >= min_words]


def _normalize_sentence_tokens(sent: str) -> list[str]:
    s = _INLINE_MARKUP_RE.sub(lambda m: next(g for g in m.groups() if g is not None), sent)
    s = _BRACKET_CITE_RE.sub(" ", s)
    s = AUTHOR_YEAR_CITE_RE.sub(" ", s)
    s = _CALLOUT_PAREN_RE.sub(" ", s)
    return re.findall(r"[a-z0-9]+", s.lower())


def _canonical_section_map(sections: dict[str, list[str]]) -> dict[str, list[str]]:
    alias_map = {
        "introduction": "intro",
        "materials and methods": "methods",
        "materials_and_methods": "methods",
        "conclusions": "conclusion",
        "figure legends": "figure_legends",
        "table captions": "table_captions",
    }
    norm_sec: dict[str, list[str]] = {}
    for raw_k, plist in (sections or {}).items():
        k = alias_map.get(raw_k.lower().strip(), raw_k.lower().strip())
        norm_sec.setdefault(k, []).extend([p for p in (plist or []) if p and p.strip()])
    return norm_sec


def find_cross_section_verbatim_overlap(
    sections: dict[str, list[str]],
    high_sim_threshold: float = 0.78,
    warn_sim_threshold: float = 0.68,
    min_words: int = 10,
) -> list[dict]:
    """Detect verbatim or near-verbatim sentence copy-paste across ALL 8 IMRaD sections (R19)."""
    canon = _canonical_section_map(sections)
    norm_sec: dict[str, list[tuple[int, str, list[str]]]] = {}
    for k, plist in canon.items():
        entries = norm_sec.setdefault(k, [])
        for pi, para in enumerate(plist, 1):
            for s in split_clean_sentences(para, min_words=min_words):
                toks = _normalize_sentence_tokens(s)
                if len(toks) >= min_words:
                    entries.append((pi, s, toks))

    hits: list[dict] = []
    # (sec_a, sec_b, high_sim, high_contig, high_jacc, warn_sim)
    pair_specs = [
        ("abstract", "intro", high_sim_threshold, 14, 0.55, warn_sim_threshold),
        ("abstract", "methods", high_sim_threshold, 14, 0.55, warn_sim_threshold),
        ("abstract", "results", high_sim_threshold, 14, 0.55, warn_sim_threshold),
        ("abstract", "discussion", high_sim_threshold, 14, 0.55, warn_sim_threshold),
        ("abstract", "conclusion", high_sim_threshold, 14, 0.55, warn_sim_threshold),
        ("conclusion", "intro", 0.82, 16, 0.60, 0.72),
        ("conclusion", "results", 0.82, 16, 0.60, 0.72),
        ("conclusion", "discussion", 0.82, 16, 0.60, 0.72),
        ("discussion", "intro", 0.85, 16, 0.60, 0.74),
        ("discussion", "results", 0.85, 16, 0.60, 0.74),
        ("methods", "results", 0.85, 16, 0.60, 0.74),
        ("figure_legends", "discussion", 0.80, 14, 0.55, 0.70),
        ("figure_legends", "results", 1.01, 999, 1.0, 0.85),  # MED-only: legends occasionally echo concise condition clauses
        ("table_captions", "results", 0.82, 14, 0.55, 0.72),
        ("table_captions", "discussion", 0.82, 14, 0.55, 0.72),
    ]

    for sec_a, sec_b, hi_sim, hi_contig, hi_jacc, w_sim in pair_specs:
        list_a = norm_sec.get(sec_a, [])
        list_b = norm_sec.get(sec_b, [])
        if not list_a or not list_b:
            continue
        for pa_idx, sa, ta in list_a:
            set_a = set(ta)
            best_hit = None
            for pb_idx, sb, tb in list_b:
                set_b = set(tb)
                inter = len(set_a & set_b)
                if inter < 6:
                    continue
                jacc = inter / max(1, len(set_a | set_b))
                if jacc < 0.42:
                    continue
                sm = difflib.SequenceMatcher(None, ta, tb)
                sim = sm.ratio()
                longest = sm.find_longest_match(0, len(ta), 0, len(tb)).size

                sev = ""
                if sim >= hi_sim or (longest >= hi_contig and jacc >= hi_jacc):
                    sev = "HIGH"
                elif sim >= w_sim:
                    sev = "MED"

                if sev and (best_hit is None or sim > best_hit["similarity"]):
                    best_hit = {
                        "rule": "cross_section_verbatim_overlap",
                        "severity": sev,
                        "source_section": sec_a,
                        "source_para": pa_idx,
                        "target_section": sec_b,
                        "target_para": pb_idx,
                        "similarity": round(sim, 3),
                        "contiguous_words": longest,
                        "source_excerpt": sa[:150],
                        "target_excerpt": sb[:150],
                        "advice": (
                            f"Rewrite {sec_a} P{pa_idx} at {sec_a}-appropriate functional altitude instead of "
                            f"copying {sec_b} P{pb_idx} verbatim (sim={sim:.2f}, contiguous={longest}w; R19)."
                        ),
                    }
            if best_hit:
                hits.append(best_hit)

    hits.sort(key=lambda h: (0 if h["severity"] == "HIGH" else 1, -h["similarity"]))
    return hits


def audit_section_roles(sections: dict[str, list[str]]) -> list[dict]:
    """Audit section-specific IMRaD functional boundaries across ALL 8 manuscript sections (R19)."""
    norm_sec = _canonical_section_map(sections)
    issues: list[dict] = []

    # 1. Abstract Role Boundaries
    abs_paras = norm_sec.get("abstract", [])
    if abs_paras:
        abs_text = " ".join(abs_paras)
        abs_words = len(abs_text.split())
        if _BRACKET_CITE_RE.search(abs_text) or AUTHOR_YEAR_CITE_RE.search(abs_text):
            issues.append({
                "rule": "abstract_citation_leak",
                "severity": "HIGH",
                "section": "abstract",
                "advice": "Remove references/citations from the Abstract; an Abstract must stand alone without bibliography entries (R19).",
            })
        m_fig = _ABSTRACT_FIG_CALLOUT_RE.search(abs_text)
        if m_fig:
            issues.append({
                "rule": "abstract_fig_table_callout",
                "severity": "HIGH",
                "section": "abstract",
                "token": m_fig.group(0),
                "advice": f"Remove figure/table callout '{m_fig.group(0)}' from the Abstract; Abstracts must be self-contained (R19).",
            })
        m_proc = _PROCEDURAL_MINUTIAE_RE.search(abs_text)
        if m_proc:
            issues.append({
                "rule": "abstract_procedural_minutiae",
                "severity": "MED",
                "section": "abstract",
                "token": m_proc.group(0),
                "advice": f"Move granular implementation detail '{m_proc.group(0)}' out of the Abstract into Materials and Methods (R19).",
            })
        if abs_words >= 90 and not _INTRO_OVERVIEW_CUE_RE.search(abs_text):
            issues.append({
                "rule": "abstract_missing_study_pivot",
                "severity": "MED",
                "section": "abstract",
                "advice": "Add an explicit Move-3 study pivot ('Here, we...' / 'In this study, we...' / 'We developed...') around sentence 3 of the Abstract (R19).",
            })

    # 2. Introduction Role Boundaries (Funnel + Strictly ONE Closing Overview + Zero Result/Methods Leaks)
    intro_paras = norm_sec.get("intro", [])
    if intro_paras:
        pivot_indices = [
            i + 1 for i, p in enumerate(intro_paras) if _INTRO_PIVOT_OPENER_RE.match(p.strip())
        ]
        if len(pivot_indices) > 1:
            issues.append({
                "rule": "intro_multiple_pivot_paragraphs",
                "severity": "HIGH",
                "section": "intro",
                "advice": (
                    f"Introduction has {len(pivot_indices)} study-overview/summary paragraphs (P{pivot_indices}); "
                    "collapse into STRICTLY ONE final paragraph ('Here, we...' / 'In this study, we...') with zero results (R19)."
                ),
            })
        elif len(pivot_indices) == 1 and pivot_indices[0] != len(intro_paras):
            issues.append({
                "rule": "intro_misplaced_pivot_paragraph",
                "severity": "HIGH",
                "section": "intro",
                "advice": (
                    f"Introduction study-overview paragraph appears at P{pivot_indices[0]} of {len(intro_paras)}; "
                    "keep background/gaps in P1..P(N-1) and place the single 'Here, we...' overview strictly as the final paragraph (R19)."
                ),
            })
        elif len(intro_paras) >= 3 and not _INTRO_OVERVIEW_CUE_RE.search(intro_paras[-1]):
            issues.append({
                "rule": "intro_missing_final_overview",
                "severity": "MED",
                "section": "intro",
                "advice": "Close Introduction with a dedicated final study-overview paragraph ('Here, we...' / 'In this study, we...') stating aims and design stages (R19).",
            })

        m_iproc = _PROCEDURAL_MINUTIAE_RE.search(" ".join(intro_paras))
        if m_iproc:
            issues.append({
                "rule": "intro_methods_procedural_leak",
                "severity": "MED",
                "section": "intro",
                "token": m_iproc.group(0),
                "advice": f"Move granular parameter/implementation detail '{m_iproc.group(0)}' from Introduction to Materials and Methods (R19).",
            })

        for pi, para in enumerate(intro_paras, 1):
            is_final = (pi == len(intro_paras))
            for s in split_clean_sentences(para, min_words=6):
                if not _INTRO_RESULT_LEAK_RE.search(s):
                    continue
                has_citation = bool(_BRACKET_CITE_RE.search(s) or AUTHOR_YEAR_CITE_RE.search(s))
                has_own = bool(_INTRO_OWN_STUDY_RE.search(s))
                if (is_final or has_own) and not has_citation:
                    issues.append({
                        "rule": "intro_result_leak",
                        "severity": "HIGH",
                        "section": "intro",
                        "paragraph": pi,
                        "excerpt": s[:140],
                        "advice": (
                            f"Introduction P{pi} leaks current-study results/metrics ('{s[:90]}...'). "
                            "Keep Introduction strictly to background, gap, and study design; move outcomes to Results (R19)."
                        ),
                    })
                elif not has_citation:
                    issues.append({
                        "rule": "intro_possible_result_leak",
                        "severity": "MED",
                        "section": "intro",
                        "paragraph": pi,
                        "excerpt": s[:140],
                        "advice": f"Verify Intro P{pi} sentence is cited prior work, not an uncited leak of current-study results: '{s[:90]}...'",
                    })

    # 3. Materials & Methods Role Boundaries (Past Passive Protocol; Zero Result Leaks or Speculation)
    meth_paras = norm_sec.get("methods", [])
    if meth_paras:
        meth_sents = [s for p in meth_paras for s in split_clean_sentences(p, min_words=5)]
        if meth_sents:
            we_cnt = sum(1 for s in meth_sents if _FIRST_PERSON_RE.search(s))
            we_pct = 100.0 * we_cnt / len(meth_sents)
            if we_pct > 15.0 and we_cnt >= 2:
                issues.append({
                    "rule": "methods_first_person_bloat",
                    "severity": "HIGH",
                    "section": "methods",
                    "advice": (
                        f"Materials and Methods uses first-person we/our in {we_pct:.1f}% of sentences ({we_cnt}/{len(meth_sents)}; "
                        "CSBL Core benchmark <2%). Convert procedural steps to impersonal past passive voice (R19)."
                    ),
                })
            elif we_pct > 5.0 and we_cnt >= 2:
                issues.append({
                    "rule": "methods_first_person_elevated",
                    "severity": "MED",
                    "section": "methods",
                    "advice": f"Materials and Methods uses we/our in {we_pct:.1f}% of sentences (target <2% past passive; R19).",
                })
        for pi, para in enumerate(meth_paras, 1):
            for s in split_clean_sentences(para, min_words=6):
                if _METHODS_RESULT_LEAK_RE.search(s) and not _METHODS_STAT_THRESHOLD_RE.search(s) and not _BRACKET_CITE_RE.search(s):
                    issues.append({
                        "rule": "methods_result_or_ablation_leak",
                        "severity": "HIGH",
                        "section": "methods",
                        "paragraph": pi,
                        "excerpt": s[:140],
                        "advice": (
                            f"Materials and Methods P{pi} leaks benchmark outcomes or ablation winners ('{s[:90]}...'). "
                            "Keep Methods strictly procedural and move performance outcomes to Results (R19)."
                        ),
                    })
                m_spec = _INTERPRETIVE_SPECULATION_RE.search(s)
                if m_spec:
                    issues.append({
                        "rule": "methods_interpretive_speculation",
                        "severity": "HIGH",
                        "section": "methods",
                        "paragraph": pi,
                        "token": m_spec.group(0),
                        "advice": (
                            f"Materials and Methods P{pi} contains interpretive Discussion prose ('{m_spec.group(0)}'). "
                            "Relocate interpretation/future work to Discussion (R19)."
                        ),
                    })

    # 4. Results Role Boundaries (Evidence-First Quantitative Report; Parenthetical Callouts; Zero Methods/Discussion Overflow)
    res_paras = norm_sec.get("results", [])
    if res_paras:
        for pi, para in enumerate(res_paras, 1):
            m_subj = _SUBJECT_FIG_TABLE_RE.search(para)
            if m_subj:
                issues.append({
                    "rule": "results_subject_figure_callout",
                    "severity": "HIGH",
                    "section": "results",
                    "paragraph": pi,
                    "token": m_subj.group(0).strip(),
                    "advice": (
                        f"Results P{pi} uses figure/table as grammatical subject ('{m_subj.group(0).strip()}'). "
                        "Lead with the scientific finding and anchor visually in parentheses '(Fig. X)' / '(Table X)' (99.7% CSBL Core; R19)."
                    ),
                })
            m_rproc = _PROCEDURAL_MINUTIAE_RE.search(para)
            if m_rproc:
                issues.append({
                    "rule": "results_methods_procedural_dump",
                    "severity": "HIGH",
                    "section": "results",
                    "paragraph": pi,
                    "token": m_rproc.group(0),
                    "advice": (
                        f"Results P{pi} contains granular Methods setup detail ('{m_rproc.group(0)}'). "
                        "Move hyperparameters, software versions, and training recipes to Materials and Methods (R19)."
                    ),
                })
            m_rspec = _INTERPRETIVE_SPECULATION_RE.search(para)
            if m_rspec:
                issues.append({
                    "rule": "results_discussion_speculation_leak",
                    "severity": "MED",
                    "section": "results",
                    "paragraph": pi,
                    "token": m_rspec.group(0),
                    "advice": (
                        f"Results P{pi} contains broad Discussion/Limitations framing ('{m_rspec.group(0)}'). "
                        "Keep Results takeaways narrowly in-scope and move explanations/limitations/future work to Discussion (R19)."
                    ),
                })
        if norm_sec.get("discussion") and len(res_paras) >= 2 and _SUMMARY_OPENER_RE.match(res_paras[-1].strip()):
            issues.append({
                "rule": "results_redundant_summary_para",
                "severity": "MED",
                "section": "results",
                "advice": "Delete or trim redundant end-of-Results mini-summary paragraph immediately preceding Discussion (R19).",
            })

    # 5. Discussion Role Boundaries (Causal Interpretation, Literature Context, Limitations; Zero Methods Dumps / Redundant Closers)
    disc_paras = norm_sec.get("discussion", [])
    if disc_paras:
        disc_text = " ".join(disc_paras)
        m_dproc = _PROCEDURAL_MINUTIAE_RE.search(disc_text)
        if m_dproc:
            issues.append({
                "rule": "discussion_methods_procedural_dump",
                "severity": "HIGH",
                "section": "discussion",
                "token": m_dproc.group(0),
                "advice": f"Move granular implementation detail '{m_dproc.group(0)}' from Discussion to Materials and Methods (R19).",
            })
        pm_count = disc_text.count("±")
        if pm_count >= 6:
            issues.append({
                "rule": "discussion_raw_metric_table_dump",
                "severity": "MED",
                "section": "discussion",
                "advice": (
                    f"Discussion repeats {pm_count} '±' mean/SD values. Keep raw metric tabulations in Results "
                    "and synthesize qualitative patterns and mechanisms in Discussion (R19)."
                ),
            })
        if norm_sec.get("conclusion") and len(disc_paras) >= 2 and _SUMMARY_OPENER_RE.match(disc_paras[-1].strip()):
            issues.append({
                "rule": "discussion_pre_conclusion_mini_summary",
                "severity": "MED",
                "section": "discussion",
                "advice": "Remove redundant concluding mini-summary at the end of Discussion when a separate Conclusion section follows (R19).",
            })
        if len(disc_paras) >= 3 and not norm_sec.get("limitations") and not _LIMITATION_CUE_RE.search(disc_text):
            issues.append({
                "rule": "discussion_missing_limitations",
                "severity": "MED",
                "section": "discussion",
                "advice": "Discussion lacks explicit methodological limitations paired with concrete future steps (Move 4 of CSBL Discussion arc; R19).",
            })

    # 6. Conclusion Role Boundaries (Conceptual Synthesis ~95–150w; Zero Metric Laundry List / Fig Pointers)
    conc_paras = norm_sec.get("conclusion", [])
    if conc_paras:
        conc_text = " ".join(conc_paras)
        conc_words = len(conc_text.split())
        dec_metrics = _DECIMAL_METRIC_RE.findall(conc_text)
        if len(dec_metrics) >= 8:
            issues.append({
                "rule": "conclusion_metric_laundry_list",
                "severity": "HIGH",
                "section": "conclusion",
                "advice": (
                    f"Conclusion lists {len(dec_metrics)} decimal/percentage metrics ({dec_metrics[:6]}). "
                    "Synthesize qualitative advances and principles (~95–150w) without re-tabulating Results decimals (R19)."
                ),
            })
        elif len(dec_metrics) >= 5:
            issues.append({
                "rule": "conclusion_metric_laundry_list",
                "severity": "MED",
                "section": "conclusion",
                "advice": (
                    f"Conclusion lists {len(dec_metrics)} decimal/percentage metrics ({dec_metrics[:6]}); "
                    "keep Conclusion at qualitative synthesis altitude (~95–150w) without re-tabulating Results decimals (R19)."
                ),
            })
        m_cfig = _ABSTRACT_FIG_CALLOUT_RE.search(conc_text)
        if m_cfig:
            issues.append({
                "rule": "conclusion_fig_table_callout",
                "severity": "HIGH",
                "section": "conclusion",
                "token": m_cfig.group(0),
                "advice": f"Remove figure/table pointer '{m_cfig.group(0)}' from Conclusion; anchor visual panels strictly in Results/Methods (R19).",
            })
        if _BRACKET_CITE_RE.search(conc_text) or AUTHOR_YEAR_CITE_RE.search(conc_text):
            issues.append({
                "rule": "conclusion_new_citation",
                "severity": "MED",
                "section": "conclusion",
                "advice": "Avoid introducing citations in Conclusion; place literature comparisons in Introduction or Discussion (R19).",
            })
        if conc_words > 260:
            issues.append({
                "rule": "conclusion_word_bloat",
                "severity": "MED",
                "section": "conclusion",
                "advice": f"Conclusion is {conc_words} words (CSBL target: concise ~95–150w conceptual synthesis; R19).",
            })

    # 7. Figure Legends Role Boundaries (Self-Contained Panel & Stat Key; 0% we/our; Zero Discussion Overflow)
    fig_paras = norm_sec.get("figure_legends", [])
    if fig_paras:
        for pi, para in enumerate(fig_paras, 1):
            m_fp = _FIRST_PERSON_RE.search(para)
            if m_fp:
                issues.append({
                    "rule": "figure_legend_first_person",
                    "severity": "HIGH",
                    "section": "figure_legends",
                    "paragraph": pi,
                    "token": m_fp.group(0),
                    "advice": (
                        f"Figure Legend P{pi} uses first-person '{m_fp.group(0)}' (CSBL target: 0%). "
                        "Describe panels objectively without 'we/our/us' (R19)."
                    ),
                })
            m_fdisc = _INTERPRETIVE_SPECULATION_RE.search(para)
            if m_fdisc:
                issues.append({
                    "rule": "figure_legend_discussion_overflow",
                    "severity": "HIGH",
                    "section": "figure_legends",
                    "paragraph": pi,
                    "token": m_fdisc.group(0),
                    "advice": (
                        f"Figure Legend P{pi} contains Discussion interpretation ('{m_fdisc.group(0)}'). "
                        "Restrict legends to title, panel encodings, abbreviations, n, error bars, and statistical tests (R19)."
                    ),
                })
            m_fproc = _PROCEDURAL_MINUTIAE_RE.search(para)
            if m_fproc:
                issues.append({
                    "rule": "figure_legend_methods_dump",
                    "severity": "MED",
                    "section": "figure_legends",
                    "paragraph": pi,
                    "token": m_fproc.group(0),
                    "advice": f"Move training/software minutiae '{m_fproc.group(0)}' from Figure Legend P{pi} to Materials and Methods (R19).",
                })

    # 8. Table Captions Role Boundaries (Terse Nominal Title + Footnotes; 0% we/our; Zero Discussion Overflow)
    tbl_paras = norm_sec.get("table_captions", [])
    if tbl_paras:
        for pi, para in enumerate(tbl_paras, 1):
            m_tp = _FIRST_PERSON_RE.search(para)
            if m_tp:
                issues.append({
                    "rule": "table_caption_first_person",
                    "severity": "HIGH",
                    "section": "table_captions",
                    "paragraph": pi,
                    "token": m_tp.group(0),
                    "advice": (
                        f"Table Caption P{pi} uses first-person '{m_tp.group(0)}' (corpus rate: 0.0%). "
                        "Write terse nominal titles and concise footnotes only (R19)."
                    ),
                })
            m_tdisc = _INTERPRETIVE_SPECULATION_RE.search(para)
            if m_tdisc:
                issues.append({
                    "rule": "table_caption_discussion_overflow",
                    "severity": "HIGH",
                    "section": "table_captions",
                    "paragraph": pi,
                    "token": m_tdisc.group(0),
                    "advice": (
                        f"Table Caption P{pi} contains Discussion/interpretive prose ('{m_tdisc.group(0)}'). "
                        "Relocate interpretive text to Results/Discussion and keep captions self-contained (R19)."
                    ),
                })
            if len(para.split()) > 110:
                issues.append({
                    "rule": "table_caption_word_bloat",
                    "severity": "MED",
                    "section": "table_captions",
                    "paragraph": pi,
                    "advice": (
                        f"Table Caption P{pi} is {len(para.split())} words (target: 9–16w title + compact footnote definitions). "
                        "Relocate extended commentary to Discussion (R19)."
                    ),
                })

    return issues
