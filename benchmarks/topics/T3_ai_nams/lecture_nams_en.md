# T3 Lecture Source (English EMI) — AI-Driven New Approach Methodologies (AI NAMs): Regulatory Shift, Defined Approaches, QIVIVE-PBPK, and Conformal Prediction

- Course Level: Upper-division Undergraduate / Introductory Graduate (Computational Toxicology & AI Safety Assessment)
- Scope: 1 Core Module (4 sections with verified regulatory milestones, quantitative equations, worked numerical examples, and 3 review questions)

## 1. Limitations of Animal Testing and the Global AI NAMs Regulatory Shift
- Among 221 confirmed human clinical toxicities, rodent assays alone detected 43%, non-rodents alone 63%, and combined testing 71% (Olson et al., *Regul Toxicol Pharmacol* 2000).
- Roughly 90% of clinical drug candidates fail, with unmanageable toxicity accounting for 30% (Sun et al., *Acta Pharm Sin B* 2022). In Korea, 4,953,746 laboratory animals were used in 2025 (83.3% rodents, 52.7% severity category E).
- Regulatory transition: The US FDA Modernization Act 2.0 (signed Dec 29, 2022; P.L. 117-328 §3209) removed the statutory requirement for animal testing (without banning it). The FDA Roadmap (Apr 10, 2025) and EU Roadmap (adopted Jun 1, 2026; C(2026) 3497) establish phased transitions toward validated NAMs combining `in silico` AI/PBPK models, `in vitro` human cells/organoids, and `in chemico` assays. In Korea, KoCVAM (established 2009) and an inter-ministerial council (Oct 2025) are active, while supporting legislation remains pending in the National Assembly as of Nov 2026.

## 2. OECD TG 497 Defined Approaches (2o3 and ITS)
- Because single non-animal assays cover only one Key Event (KE) in an Adverse Outcome Pathway (AOP), OECD TG 497 standardizes fixed data-integration procedures called Defined Approaches (DA).
- **2 out of 3 (2o3)**: Combines KE1 (DPRA), KE2 (KeratinoSens), and KE3 (h-CLAT); concordance of at least 2 assays yields a conclusive hazard call.
- **Integrated Testing Strategy (ITS)**: Sums $s_{\text{DPRA}} \in \{0,1,2,3\}$, $s_{\text{hCLAT}} \in \{0,1,2,3\}$, and in silico QSAR score $s_{\text{QSAR}} \in \{0,1\}$ into $S \in [0, 7]$ ($S \ge 6$: Strong Sensitizer 1A; $2 \le S \le 5$: Weak Sensitizer 1B; $S \le 1$: Non-sensitizer).
- Worked example: $s_{\text{DPRA}} = 2$, $s_{\text{hCLAT}} = 2$, $s_{\text{QSAR}} = 1 \Rightarrow S = 5$ (**UN GHS Category 1B**).

## 3. Quantitative In Vitro-to-In Vivo Extrapolation (QIVIVE) via PBPK
- Risk assessment requires converting an `in vitro` transcriptomic Point of Departure ($\text{POD}_{\text{in vitro}}$, $\mu\text{M}$) into a human oral Administered Equivalent Dose ($\text{AED}$, $\text{mg/kg/day}$).
- Steady-state QIVIVE equation:
  $$\text{AED} = \text{POD}_{\text{in vitro}} \times \frac{\text{MW}}{1000} \times \frac{\text{CL}_{\text{tot}} \times 24}{f_{u,\text{p}} \cdot F}$$
  and Margin of Safety $\text{MoS} = \text{AED} / \text{Exposure}$ ($\text{MoS} \ge 100$ indicates a conservative safety margin).
- Worked example: For $\text{POD}_{\text{in vitro}} = 10\,\mu\text{M}$, $\text{MW} = 300\,\text{g/mol}$, $\text{CL}_{\text{tot}} = 0.05\,\text{L/h/kg}$, $f_{u,\text{p}} = 0.20$, and $F = 0.80$:
  $\text{AED} = 10 \times 0.3 \times \frac{1.2}{0.16} = 22.5\,\text{mg/kg/day}$. At human exposure $0.15\,\text{mg/kg/day}$, $\text{MoS} = 22.5 / 0.15 = 150$.
- Caveat: Ignoring plastic binding or medium protein binding for hydrophobic or volatile chemicals overestimates nominal free concentration.

## 4. Conformal Prediction for Applicability Domain and Abstention
- Regulatory AI NAMs must quantify predictive uncertainty rather than outputting uncalibrated probabilities $\hat{p}$.
- Using calibration nonconformity scores $s_i = 1 - \hat{p}_{y_i}$, compute the empirical quantile $\hat{q}_{1-\alpha}$ and form prediction set $\Gamma_\alpha(x) = \{y : 1 - \hat{p}_y(x) \le \hat{q}_{1-\alpha}\}$.
- Decision rule: Singleton sets ($|\Gamma_\alpha(x)| = 1$) produce conclusive calls; multi-label ($|\Gamma_\alpha| = 2$) or empty ($|\Gamma_\alpha| = 0$) sets trigger **abstention**, flagging compounds outside the applicability domain for follow-up assays.
- Benchmark result ($\alpha = 0.10$, 90% target coverage): Across external scaffold-disjoint compounds ($n = 28$), `NAMs-AI` achieved **92.9%** empirical coverage (26/28) with **14.3%** abstention (4/28), lifting conclusive-set balanced accuracy from **0.869** to **0.917** (external AUROC **0.906**, QIVIVE *r* = **0.858**, *P* = $5.4 \times 10^{-9}$).

## Review Questions
1. Compute the ITS score $S$ and GHS category when $s_{\text{DPRA}} = 3$, $s_{\text{hCLAT}} = 2$, and $s_{\text{QSAR}} = 1$. (Answer: $S = 6$, Strong Sensitizer Category 1A)
2. In the QIVIVE worked example, how does $\text{AED}$ change if unbound plasma fraction $f_{u,\text{p}}$ doubles from $0.20$ to $0.40$? (Answer: halves from $22.5$ to $11.25\,\text{mg/kg/day}$)
3. Explain how decreasing conformal significance level $\alpha$ from $0.10$ to $0.05$ affects abstention rate and conclusive accuracy.
