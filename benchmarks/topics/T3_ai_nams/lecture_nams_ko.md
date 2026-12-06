# T3 강의 원자료 (국문) — AI 기반 동물대체시험법(AI NAMs): 규제 전환, Defined Approaches, QIVIVE-PBPK 및 등각 예측

- 과목 수준: 학부 전공 / 대학원 입문 (전산독성학 · 생물정보학 · AI 기반 신약안전성)
- 분량 기준: 1개 핵심 단원 (4개 절, 검증된 국내외 정책 사실, 정량 수식, 수치 예시, 확인문제 3문항)

## 1. 동물시험의 과학적 한계와 AI NAMs(신규 접근법) 규제 전환
- 임상에서 확인된 인체 독성 221건 중 기존 동물시험이 사전에 포착한 비율(민감도)은 설치류 단독 43%, 비설치류 단독 63%, 병행 71%에 그침 (Olson et al., 2000).
- 임상 진입 신약 후보물질의 약 90%가 실패하며, 이 중 관리할 수 없는 독성이 30%를 차지함 (Sun et al., 2022). 국내 실험동물 사용량은 2025년 4,953,746마리(설치류 83.3%, 고통등급 E 52.7%)임.
- 규제 전환: 미국 FDA 현대화법 2.0(2022.12.29)은 신약 허가 요건에서 동물시험 의무를 삭제(금지는 아님)하였고, FDA 로드맵(2025.4.10)과 EU 화학물질·의약품 로드맵(2026.6.1)은 AI 컴퓨터 모델(in silico)과 세포·오가노이드(in vitro) 기반의 검증된 NAMs(New Approach Methodologies) 전환을 공식화함. 한국은 KoCVAM(2009년 설치)과 관계부처 협의체(2025.10.24)를 가동 중이나 동물대체시험 지원 법률안은 2026년 11월 기준 국회 계류 중임.
- NAMs는 `in vitro`(인체 세포·오가노이드), `in chemico`(화학반응 시험), `in silico`(AI·PBPK 모델)를 통합해 동물시험을 대체·보완하는 신규 접근법임.

## 2. OECD TG 497 Defined Approaches (2o3 및 ITS) 통합 판정
- 단일 대체시험은 생물학적 핵심사건(Key Event, KE) 중 일부만 측정하므로, OECD TG 497은 다중 시험 결과를 고정 규칙으로 통합하는 Defined Approaches(DA)를 국제 표준으로 채택함.
- **2 out of 3 (2o3) 규칙**: KE1(DPRA, 단백질 결합), KE2(KeratinoSens, 각질세포 활성), KE3(h-CLAT, 수지상세포 활성) 중 2개 이상 일치하면 양성/음성을 확정함.
- **통합 시험 전략(ITS) 가중 점수**: KE1 점수 $s_{\text{DPRA}} \in \{0,1,2,3\}$, KE3 점수 $s_{\text{hCLAT}} \in \{0,1,2,3\}$, in silico QSAR 점수 $s_{\text{QSAR}} \in \{0,1\}$를 합산해 총점 $S = s_{\text{DPRA}} + s_{\text{hCLAT}} + s_{\text{QSAR}} \in [0, 7]$로 판정함 ($S \ge 6$: 강감작성 1A, $2 \le S \le 5$: 약감작성 1B, $S \le 1$: 비감작).
- 예시 계산: $s_{\text{DPRA}} = 2$, $s_{\text{hCLAT}} = 2$, $s_{\text{QSAR}} = 1$일 때 총점 $S = 2 + 2 + 1 = 5$ → **약감작성(UN GHS Category 1B)**으로 판정함.

## 3. 정량적 체외-체내 외삽(QIVIVE)과 PBPK 인체 등가용량(AED)
- `in vitro` 시험에서 얻은 전사체 출발점 농도($\text{POD}_{\text{in vitro}}$, 단위 $\mu\text{M}$)를 인체 경구 투여량(Administered Equivalent Dose, $\text{AED}$, 단위 $\text{mg/kg/day}$)으로 환산해야 위해성 평가가 가능함.
- 정상상태 1-구획 QIVIVE 근사식:
  $$\text{AED} = \text{POD}_{\text{in vitro}} \times \frac{\text{MW}}{1000} \times \frac{\text{CL}_{\text{tot}} \times 24}{f_{u,\text{p}} \cdot F}$$
  (여기서 $\text{MW}$: 분자량 [g/mol], $\text{CL}_{\text{tot}}$: 전신 클리어런스 [L/h/kg], $f_{u,\text{p}}$: 혈장 비결합분율, $F$: 경구 생체이용률).
- 안전역(Margin of Safety): $\text{MoS} = \text{AED} / \text{Exposure}$ ($\text{MoS} \ge 100$이면 보수적 안전 여유 확보로 해석).
- 예시 계산: $\text{POD}_{\text{in vitro}} = 10\,\mu\text{M}$, $\text{MW} = 300\,\text{g/mol}$, $\text{CL}_{\text{tot}} = 0.05\,\text{L/h/kg}$, $f_{u,\text{p}} = 0.20$, $F = 0.80$일 때,
  $\text{AED} = 10 \times 0.3 \times \frac{0.05 \times 24}{0.20 \times 0.80} = 3.0 \times \frac{1.2}{0.16} = 22.5\,\text{mg/kg/day}$. 인체 추정 노출량이 $0.15\,\text{mg/kg/day}$이면 $\text{MoS} = 22.5 / 0.15 = 150$임.
- 한계: 난용성·고휘발성 물질의 플라스틱 흡착 및 배지 단백질 결합을 무시하면 자유 농도가 과대 추정됨.

## 4. 등각 예측(Conformal Prediction) 기반 적용범위와 판정보류(Abstain)
- 규제 과학용 AI NAMs는 점 추정 확률 $\hat{p}$만 제시해서는 안 되며, 통계적 신뢰수준 $1 - \alpha$를 보장하는 예측집합 $\Gamma_\alpha(x)$를 제공해야 함.
- 보정 집합($n_{\text{cal}}$)에서 비일치 점수 $s_i = 1 - \hat{p}_{y_i}$의 $(1-\alpha)(1 + 1/n_{\text{cal}})$ 분위수 $\hat{q}_{1-\alpha}$를 산출하고, 새 물질 $x$에 대해 $1 - \hat{p}_y(x) \le \hat{q}_{1-\alpha}$인 클래스 $y$만 집합에 포함함.
- 판정 규칙: $|\Gamma_\alpha(x)| = 1$이면 확정 판정(양성 또는 음성), $|\Gamma_\alpha(x)| = 2$ (양성·음성 모두 포함) 또는 $0$ (공집합)이면 **판정보류(abstain)**로 분류해 추가 시험을 권고함.
- 벤치마크 예시 ($\alpha = 0.10$, 목표 포함률 90%): 외부 평가군 $n=28$에서 `NAMs-AI`는 경험적 포함률 **92.9%** (26/28)와 보류율 **14.3%** (4/28)를 달성했으며, 보류 제외 확정군(24종)의 균형 정확도는 **0.917**로 상승함.

## 확인문제
1. ITS 점수에서 $s_{\text{DPRA}} = 3$, $s_{\text{hCLAT}} = 2$, $s_{\text{QSAR}} = 1$일 때 총점 $S$와 UN GHS 분류 등급을 구하시오. (정답: $S = 6$, 강감작성 Category 1A)
2. QIVIVE 예시 조건에서 혈장 비결합분율 $f_{u,\text{p}}$가 $0.20$에서 $0.40$으로 2배 커지면 $\text{AED}$는 어떻게 변하는지 계산하시오. (정답: $22.5 \rightarrow 11.25\,\text{mg/kg/day}$로 절반 감소)
3. 등각 예측에서 유의수준 $\alpha$를 $0.10$에서 $0.05$로 낮추면(목표 신뢰수준 90%→95%) 판정보류율과 확정 판정 정확도가 어떻게 변하는지 설명하시오.
