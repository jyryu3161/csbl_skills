# Domain-Agnostic Verb Repertoire, Syntactic Templates & Anti-AI Lexicon

All frequencies below are empirically measured across **187,584 words** of cleaned section text from 65 published high-impact papers (`./papers/`).

---

## 1. High-Frequency Verb Repertoire by Rhetorical Function

| Rhetorical Function | Preferred Reference-Corpus Verbs (Count / 187k w) | Usage Notes |
|---|---|---|
| **Study Announcement** | `report` (69+ in `we report`), `developed` (35), `present`, `investigated` (21), `examined` (109), `evaluated` (21) | Pair with `In this study, we...` (56×) or `Here, we...` (36×). |
| **Method Execution** | `performed` (231), `used` (high), `selected` (119), `conducted` (68), `determined` (62), `calculated` (50), `constructed` (24), `employed` (14), `excluded`, `combined`, `divided` | Use **past passive** in Methods (`was performed`, `were calculated`, `were excluded`). |
| **Reporting Outcomes** | `showed` (166), `found` (124), `observed` (77), `achieved` (76), `exhibited` (33), `demonstrated` (36), `revealed` (22), `yielded`, `reached` | Prefer `achieved`/`showed`/`yielded` over ornate synonyms (`attained`, `garnered`, `furnished`). |
| **Reporting Gains / Drops** | `increased` (213), `enhanced` (195), `reduced` (80), `improved` (74), `decreased` (60), `resulted in`, `dropped` | Prefer `reduced`/`decreased` over `lowered` (4×) or `depressed`. |
| **Comparing Conditions** | `compared with` (87), `compared to` (43), `higher than`, `lower than`, `similar to`, `consistent with` (11), `outperformed` (5), `exceeded` (4) | **14.4× preference** for `compared with/to` over `versus` (9×). Pair multi-item comparisons with `respectively` (**336×**). |
| **Interpreting & Hedging** | `suggested` (54), `indicated` (45), `confirmed`, `highlighted`, `may/could/can be attributed to` (11), `reasoned`, `hypothesized`, `remains to be investigated` | Standard hedging anchors: `These results suggest that...` (50×), `This result indicates that...` (9×). |

---

## 2. Transition Inventory

| Logical Relation | Preferred Transitions (Corpus Count) | Avoid / Minimize |
|---|---|---|
| **Contrast / Pivot** | Sentence-initial `However,` (**177×**), `Although` (**77×**), `In contrast,` (**38×**), `While`, `Despite` | `Nevertheless,` (1×), mid-sentence `, however,` (rare), front-loaded `Whereas [45-word clause], ...` |
| **Addition** | `also`, `Furthermore,` (**50×**), `In addition,` (**41×**), `Moreover,` (**25×**), `Additionally,` | `Likewise,` stacked repeatedly |
| **Causation / Result** | `because`, `due to`, `owing to`, `Therefore,` (**51×**), `Consequently,` (**15×**), `Thus,` | `Accordingly,` (rare), semicolon-spliced `; thus,` |
| **Sequence / Purpose** | `First, ... Second, ... Third, ... Finally,`, `Next, we...`, `Subsequently,`, `To this end,` (**17×**), `To [verb]..., we...` (**219×**), `Based on these results,` (**33×**) | Abrupt unmotivated jumps into numbers |
| **Emphasis / Highlight** | `Notably,` (**31×**) | `Critically,` (**0×**), `Crucially,` / `Importantly,` overused |
| **Synthesis / Close** | `Taken together,` (**19×**), `Collectively,`, `Overall,` (**5×**), `In summary,` | Repetitive mini-summaries inside Results or before Conclusion |

---

## 3. Anti-AI / Non-Corpus Diction Replacement Table

Replace these high-register LLM/AI-default tokens (0–4 occurrences per 187,584 corpus words) with plain, precise scientific equivalents:

| Avoid (AI / Non-Corpus Habit) | Corpus Count (/187k w) | Replace With (Reference-Corpus Equivalent) |
|---|---:|---|
| Paired em-dashes `— ... —` | ~0 (0.04/1k) | Commas `, ... ,`, parentheses `(...)`, relative clauses, or two sentences |
| Clause-splicing colon `A: because B` | <0.4/1k | Two sentences: `A. Because B` |
| Clause-splicing semicolon `A; however, B` | rare | Two sentences: `A. However, B` |
| `versus` *(in prose comparisons)* | 9 (vs 130 `compared with/to`) | `compared with` or `and ..., respectively` *(keep hyphenated `observed-versus-predicted`)* |
| `attained` | 2 | `achieved`, `reached`, `showed` |
| `surpassed` | 1 | `exceeded`, `outperformed`, `showed higher [metric] than` |
| `lowered` | 4 (vs 140 `reduced`/`decreased`) | `reduced`, `decreased` |
| `benchmarked` | **0** | `compared`, `evaluated` |
| `conferred` | 2 | `provided`, `yielded`, `produced` |
| `underscored` | **0** | `revealed`, `highlighted`, `indicated`, `demonstrated` |
| `Critically,` | **0** | `Notably,` |
| `Nevertheless,` | 1 (vs 177 `However,`) | `However,` |
| `albeit` | **0** | `although` |
| `precluded` | **0** | `prevented`, `was not possible` |
| `amortizing [cost]` | **0** | `reducing the need to repeat [expensive step]` |
| `indispensable` *(in caveats)* | 1 | `necessary`, `essential` |
| `merit consideration` | **0** | `of this study should be noted` |
| `paradigm` *(generic)* | 1 | `strategy`, `approach`, `framework` |
| `leveraging` / `delve` / `tapestry` / `paramount` / `holistic` / `multifaceted` | **0–1** | `using`, `examine`/`investigate`, `important`/`key`, `comprehensive`, `diverse` |
| Inanimate possessive `'s` (`compound's`, `model's`, `endpoint's`, `subset's`) | **0.20/1k** *(eponyms only)* | Prepositional `of`-phrase (`the PK profile of a compound`, `the mean weight of Mol-Desc`, `the transformed space of each endpoint`) |
| Telegraphic compression (`~15%`, prose `>3,000`, `(0.37 rat; 0.39 mouse)`, `[ACR]` in parens, `, so `) | **~0** | Full formal English (`approximately 15%`, `more than 3,000`, `(0.37 in rats and 0.39 in mice)`, `(ACR)`, `Therefore,`) |
| Informal/sports verbs (`trailed`, `trailing`, `pinpoint`, `roughly`, `outpaced`, `bolstered`, `showcased`) | **0–1** | `was lower than`/`fell below`, `identify`/`determine`, `approximately`, `exceeded`/`outperformed`, `improved`, `demonstrated` |

---

## 4. Six Core Syntactic Rewrite Patterns (Before → After)

1. **Break Em-Dash Parentheticals into Clean Clauses or Two Sentences**
   - *Before*: `Two selected representations—learned from predicted ADMET properties and computed descriptors—were integrated via attention fusion.`
   - *After*: `Subsequently, two selected representations learned from predicted ADMET properties and computed molecular descriptors were integrated via attention fusion.`

2. **Convert Front-Loaded `Whereas` Megaclause into Two-Sentence `In contrast,` Antithesis**
   - *Before*: `Whereas mechanistic models predict [X] from experimental parameters [3], structure-based machine learning aims to predict [X] directly from structure without requiring new assays.`
   - *After*: `Mechanistic models predict [X] from experimental parameters [3]. In contrast, structure-based machine learning aims to predict [X] directly from structure without requiring new assays.`

3. **Replace Dangling `-ing` Result Tails with Declarative Sentences**
   - *Before*: `Prior frameworks fuse modalities during joint training, leaving decoupled two-stage integration largely unexplored.`
   - *After*: `Prior frameworks typically fuse modalities during joint training. As a result, decoupled two-stage integration remains largely unexplored.`

4. **Replace `Table/Figure X shows...` with Finding-First + Parenthetical Citation**
   - *Before*: `Table 4 shows that stratifying compounds at T_c = 0.4 gave a lower GMFE of 2.88 versus 4.15 in rats.`
   - *After*: `To examine how structural proximity affected accuracy, we stratified the external compounds at T_c = 0.4 (Table 4). In rats, compounds with T_c ≥ 0.4 showed a substantially lower GMFE (2.88 ± 0.06 compared with 4.15 ± 0.06).`

5. **Eliminate Colon/Semicolon Stacking in Quantitative Reporting**
   - *Before*: `Attention led both species internally: 0.3789 versus 0.3470 for gated and 0.3656 for Concat-MLP in rats, and 0.4063 versus 0.3793 and 0.3958 in mice; however, on external data it achieved 0.1728 and 0.1126, indistinguishable from gated (0.1727, 0.1127).`
   - *After*: `On the internal test set, attention fusion achieved the highest R² in both species, reaching 0.3789 in rats (compared with 0.3470 for gated fusion and 0.3656 for Concat-MLP) and 0.4063 in mice (compared with 0.3793 and 0.3958, respectively). However, this internal advantage did not persist on the external validation set. Evaluated on the same modality pair, attention fusion yielded mean R² values of 0.1728 in rats and 0.1126 in mice, which were virtually indistinguishable from those of gated fusion (0.1727 and 0.1127).`

6. **Frame Limitations Constructively Without Apologetic Filler**
   - *Before*: `Several limitations merit consideration; reusing the same checkpoint precluded isolating capacity from diversity—effects that remain an important avenue for future study.`
   - *After*: `Several methodological limitations of this study should be noted. Reusing the same frozen checkpoint prevented us from isolating added capacity from representational diversity. These factors could be separated in future work by independently pre-training multiple encoders from distinct random initializations.`
