---
name: csbl-gem-omics-pipeline
version: "1.0"
updated_at: "2026-12-07"
description: >-
  GEM 대사모델 큐레이션·검증(COBRApy HiGHS, 이중 EGC 스캔, memote, KO 검증),
  Bulk RNA-seq 이소폼 스위치(DTE/DTU, DRIMSeq+stageR, 인과유전자),
  TF 드라이버 발굴(decoupleR ULM+발현 교차검증) 표준 SOP.
  Use for GEM 큐레이션, FBA 디버깅, DTU 분석, TF 드라이버.
---

# CSBL GEM & Multi-Omics Analysis Pipeline (`csbl-gem-omics-pipeline` v1.0)

CSBL 신입 대학원생과 연구원이 **게놈 수준 대사모델(GEM) 큐레이션**, **Bulk RNA-seq 이소폼 스위치(DTE/DTU) 및 표적·인과유전자 발굴**, **전사인자(TF) 드라이버 추론**을 수행할 때 반복되는 치명적 오류를 원천 차단하고 출판급 재현성을 확보하기 위한 **생물종-독립적(organism-agnostic) 표준 운영 절차(SOP)**다.

> **핵심 원칙**: *"오류가 없는(clean) 모델이나 유의한 P값 목록이 곧 생물학적으로 올바른(correct) 결과는 아니다."* 모든 트랙은 **독립적 정량 검증 게이트**를 통과해야 결과를 채택한다.

---

## Track A — 게놈 수준 대사모델(GEM) 큐레이션 & 검증 SOP

CarveMe / ModelSEED / gapseq 초안 또는 기존 SBML 모델(BiGG 포함)을 출판급으로 고도화할 때 적용한다.

### A1. 환경 설정 3대 치명적 함정 (최초 `import cobra` 이전 필수)
1. **캐시 권한 오류**: `cobra`는 import 시점에 `$HOME` 하위 캐시에 쓰기를 시도하므로 샌드박스/제한 환경에서는 `import cobra` **이전에** `HOME`과 `XDG_CACHE_HOME`을 작업 폴더 내부로 지정한다.
2. **솔버 지정 순서**: 상용 Gurobi 크기 제한 라이선스 오류를 피하려면 모델 로드 **이전에** `cobra.Configuration().solver = "hybrid"`(HiGHS) 또는 `glpk`를 지정한다(모델 로드 후 `M.solver = "hybrid"` 변경은 optlang 오류 유발).
3. **memote 버전 고정**: `memote`는 `pytest 8.x`에서 `CollectReport.duration` 오류로 실패하므로 전용 환경에 `pytest==7.4.4`를 고정한다.

### A2. 4대 필수 검증 게이트 (매 버전마다 전체 실행)
> EGC(에너지 생성 순환) 제거만 반복하면 생리적 경로까지 과도하게 막혀 **memote 점수는 높은데 성장률이 기준 모델의 1/7로 무너진 '깨끗하지만 죽은 모델'**이 만들어진다. 반드시 아래 4개 게이트를 매 버전 함께 실행한다.

1. **Gate 1 — 화학양론 일관성 & 이중 EGC 스캔 (Dual EGC Check)**:
   - **순서 엄수**: 질량/전하 불균형(`mass_imbalanced`, `charge_imbalanced`)을 먼저 해결한다. 화학양론 불일치 상태에서는 `memote`가 EGC 테스트를 조용히 **건너뛰어(skip)** 통과처럼 오인하게 된다.
   - **Method A (직접 플럭스 스캔)**: 모든 외부 흡수(exchange uptake)를 닫고 ATPM 하한을 `0`으로 완화(`relax_atpm=True`)한 뒤 ATP/GTP/NADH/NADPH/FADH2/AcCoA/H_ext 소산 반응을 최대화해 0 초과 순환 탐지.
   - **Method B (`memote` MetaNetX 13-커플 EGC 탐지)**: `memote`는 내부적으로 모든 반응 경계를 `(-1, 1)` 또는 `(0, 1)`로 재설정한다. 따라서 경계를 `(0, 0)`으로 막아둔 반응은 다시 열리므로 **잘못된 반응 제거는 반드시 `model.remove_reactions()`로 실제 삭제**해야 한다.
2. **Gate 2 — 검증된 근연 기준 모델(Reference BiGG Model) 성장률·수율 비교**:
   - 동일 배지·동일 탄소원/전자수용체 조건에서 근연 검증 모델(예: `iJO1366`, `iHN637` 등 동일 속/과) 대비 성장률 및 열역학적 수율(예: ATP/산출물 비)을 비교해 과도 제약(over-constraint)을 즉시 탐지한다. 기준 모델이 영양요구성(auxotrophy)으로 성장률 0이 되지 않도록 필수 비타민/아미노산을 양쪽에 동일 공급한다.
3. **Gate 3 — 실험 유전자 결실(KO) 표현형 · 필수유전자 검증**:
   - NaN-safe 단일 유전자 결실 스윕(`single_gene_deletion`)을 수행해 실험 필수성(essentiality) 또는 돌연변이 성장 데이터 대비 Accuracy/MCC/F1을 산출한다.
4. **Gate 4 — 회귀 감사 추적 (Audit Trail & Regression Harness)**:
   - 모든 수동 경계 변경(`0` 또는 `±1000` 이외의 `odd_bounds`), 방향성 수정, 반응 삭제마다 `reaction_id | change | biochemical evidence (EC/KEGG/BiGG/literature) | gate impact` 로그를 남긴다.

### A3. 대표 EGC/왜곡 근본 원인 점검표
- **가짜 화폐 대사체 중복**: 화학식 없는 의사 대사체(예: `pmf_c`)가 실제 양성자(`h_e`)와 공존해 기울기를 이중 계산 → 의사 대사체 제거.
- **미닫힌 에너지 싱크**: `DM_atp_c`, `DM_nadh_c` 등 양의 상한이 열려 있으면 EGC가 가려짐 → 스캔 전 폐쇄.
- **무차별 가역성 상속**: 초안 모델에서 가역 반응 비율이 ~50% 초과 시 공짜 transhydrogenase·양성자 펌프 생성 → 열역학(ΔG'°) 근거로 방향성 교정.
- **무근거(No-GPR) 채우기 반응**: KO 표현형이 실험과 불일치할 때 최우선 의심 대상.

---

## Track B — Bulk RNA-seq 이소폼 스위치(DTE vs DTU) & 인과 표적 발굴 SOP

2개 이상 조건/질병 그룹(예: 정상 / 비활성 / 활성)의 paired-end Bulk RNA-seq에서 전사체 발현량 변화(DTE)와 비율 전환(DTU), 기능적 결과, 약물성 및 유전적 인과성을 일관되게 분석한다.

1. **참조 유전체 & Salmon 스트리밍 정량**:
   - GENCODE 전사체 + 전체 게놈 decoy 인덱스(`salmon index --gencode -k 31 -d decoys.txt`).
   - `salmon quant -l A --gcBias --seqBias --numBootstraps 30` 실행 및 GTF 기반 `tx2gene.tsv`(tx_id, gene_id, gene_name, tx_biotype, gene_biotype) 생성.
   - 샘플별 mapping rate 및 PCA QC를 먼저 확인하고 `tximport(type="salmon", txOut=TRUE)` 결과(`txi_tx.rds`)를 체크포인트로 저장.
2. **DTE와 DTU의 엄격한 분리 (가장 흔한 혼동 방지)**:
   - **DTE (Differential Transcript Expression, 절대 발현량)**: DESeq2 + `ashr` LFC 축소(`padj < 0.05 & |log2FC| > 1`). 한 그룹이 0에 가까워 과장된 LFC가 나온 저발현 전사체는 별도 플래그.
   - **DTU (Differential Transcript Usage, 이소폼 사용 비율)**: R 커널 메모리 크래시 방지를 위해 **독립 `Rscript` 프로세스**로 `DRIMSeq`(filter → `dmPrecision` → `dmFit` → `dmTest`) + `stageR` 2단계 검정(`OFDR < 0.05`) 수행. `scaledTPM` 기반 그룹별 사용 비율(`delta_usage`) 보고.
   - **규칙**: DTE로 증가한 유전자가 반드시 DTU 스위치를 일으키는 것은 아니므로 결과표에 `DTE_only / DTU_only / Both`를 명확히 구분한다.
3. **스위치의 기능적 결과 판정 (Functional Consequence)**:
   - 증가·감소 이소폼의 biotype, CDS/단백질 길이, InterPro/Pfam 도메인 손실 여부를 대조해 `NMD / Intron Retention / Domain Loss (High)` vs `Truncation / Subtype Shift (Medium)`로 분류한다. 기능 단백질이 **감소**하는 스위치라면 단순 저해제(inhibitor)가 아니라 스플라이싱 교정(ASO 등) 전략이 적합함을 명시한다.
4. **약물성(Druggability) & 억제 방향성 검증**:
   - Open Targets GraphQL API로 tractability, 임상 후보, 안전성 부작용(safety liabilities)을 조회한다.
   - **억제 방향성 함정 방지**: 질병군에서 상향 발현되었다고 무조건 억제 표적으로 삼지 않는다. 보호적·보상적 유전자(예: 항염증/항산화 조절인자)는 억제 시 질병을 악화시키므로 생물학적 방향성을 문헌으로 교차검증한다.
5. **유전적 인과성 우선순위화 (Correlation ≠ Causation)**:
   - 발현 상관성만으로 드라이버를 단정하지 말고 Open Targets `genetic_association` (`gwas_credible_sets`), GWAS Catalog, eQTL/sQTL Catalogue를 결합해 `위험 변이 → 발현/스플라이싱 변화 → 표현형` 경로가 연결되는 후보를 최상위로 분류한다.

---

## Track C — 전사인자(TF) 드라이버 발굴 SOP (scRNA-seq / Bulk 공통)

두 세포 상태(예: 대식세포 M1/M2, T세포 분화, EMT, 약물 반응 전후) 전환을 유도하는 전사인자(TF) 후보를 추론·검증한다.

1. **입력 정규화 & 상태 검증**:
   - 로그 정규화 발현행렬(`CP10k/CPM + log1p`, AnnData `.X`; Bulk도 `samples × genes` AnnData로 통일).
   - TF 추론 전에 표준 마커 유전자로 두 상태의 정체성(state identity)을 먼저 확인한다.
2. **TF 활성 추론 & 효과크기 순위화**:
   - 사전 조절 네트워크(예: CollecTRI `source, target, weight`)와 `decoupleR` ULM(`tmin=5`)으로 세포/샘플별 부호 있는 활성 점수(signed activity) 산출.
   - 상태 간 `Cohen's d`, Mann-Whitney 검정 + BH-FDR, 하위군 일관성(`concordant`: 모든 하위군에서 동일 부호), **`min_regulon >= 10`** 필터를 적용한다.
   - **함정 방지**: 표적 유전자 10개 미만의 소규모 레귤론(small regulon)은 극단적 효과크기의 위양성(false positive)을 유발하므로 반드시 제거한다.
3. **필수 발현 교차검증 (Expression Cross-Check — 최중요 규칙)**:
   - 부호 있는 레귤론 활성(signed activity)은 **억제자(repressor) TF**나 반대 상태의 붕괴되는 프로그램과 표적이 겹치는 TF의 방향을 **정반대로 오판**한다.
   - 따라서 모든 상위 후보 TF에 대해 **TF 자체의 발현 log2FC**를 교차검증해 `Activity + Expression 일치(Robust)` vs `불일치(Repressor/Confound 검토 필요)` 플래그를 반드시 병기한다.
4. **독립 코호트 & 직교 방법 교차검증**:
   - 독립 데이터셋 간 TF 효과크기의 Spearman `rho`, `P`-value, 강신호 TF의 방향 일치율을 보고한다.
   - 가능하면 동일 데이터에 모티프 기반 직교 방법(`pySCENIC`: GRNBoost2 → cisTarget → AUCell)을 병행해 소규모 레귤론 아티팩트를 독립 제거한다.
   - 결과 보고 시 *"인과 입증"* 대신 *"교란(perturbation) 실험 검증 후보"*로 서술하고, 교과서적 마스터 조절인자와 신규 후보를 구분한다.

---

## 산출물·시각화·재현성 연계

- 모든 분석·디버깅 보고서에는 **트랙별 검증 게이트 요약표(Markdown 표: `항목 | 오류/증상 | 근본 원인 | 수정 조치 | 통과 기준`)**와 **실행 완료 체크리스트(`- [ ]`)**를 반드시 포함한다.
- 모든 수치 그림은 **`csbl-nature-plots`** 규격(300–600 dpi PNG + 편집 가능 SVG, 영문 출판 라벨)으로 제작한다.
- 분석 보고서는 **`csbl-analysis-report`**(Base64 내장 자립형 HTML) 또는 **`csbl-research-report`**(HWPX+PPTX)로 패키징한다.
- ML 모델이 결합된 경우 종료 전 **`csbl-ml-reproducibility-audit`**로 시드 고정·데이터 누수·환경 고정(`requirements.txt`/`environment.yml`)을 감사한다.
- 생화학 근거·표적/TF 방향성 검증을 위해 인용한 모든 논문·DOI·PMID·데이터베이스 출처는 **`csbl ref-check <보고서> [--check-urls]`**로 실제 존재 및 서지 일치(`verdict == PASS`, `HIGH = 0`)를 반드시 확인한다.
