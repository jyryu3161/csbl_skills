# 범용 위젯 카탈로그

목차

1. 공통 구조 — 위젯 스캐폴드
2. W1 수식 라이브 렌더
3. W2 함수 플롯
4. W3 확률분포
5. W4 산점도 + 적합선
6. W5 행렬·히트맵
7. W6 알고리즘 단계 실행기
8. W7 A/B 비교 슬라이더
9. W8 몬테카를로 시뮬레이터
10. W9 3D 회전 투영
11. 자주 나오는 실패

모든 예제는 `assets/lecnote.js`의 헬퍼(`el`, `Slider`, `Plot`, `rng`, `fmt`)를 전제함. 헬퍼 없이 쓰려면 해당 파일을 먼저 읽을 것.

---

## 1. 공통 구조 — 위젯 스캐폴드

모든 위젯은 동일한 뼈대를 가짐. 이 구조를 벗어나지 않아야 노트 전체가 일관됨.

```html
<figure class="widget" id="w-logistic">
  <div class="widget-controls">
    <!-- Slider(...) 가 여기에 주입됨 -->
    <button class="reset" type="button">초기값</button>
  </div>
  <div class="widget-view">
    <!-- SVG 또는 canvas -->
  </div>
  <figcaption>
    <b>그림 3.</b> 로지스틱 함수의 기울기 파라미터.
    <span class="observe">k 를 0.5 → 5 로 올리며 x=0 부근의 기울기와 포화 구간의 폭을 확인할 것.</span>
  </figcaption>
</figure>
```

`.observe` 문장은 필수임. 무엇을 조작해 무엇을 볼지 지정하지 않으면 학생은 슬라이더를 한 번 움직이고 지나감.

JS 측 표준 형태 — **상태 객체 → render() 단방향**. 이벤트 핸들러에서 그림을 직접 고치지 않음.

```js
(function () {
  const root = document.getElementById('w-logistic');
  const init = { k: 1, x0: 0 };
  const state = { ...init };
  const plot = new Plot(root.querySelector('.widget-view'), {
    xlim: [-6, 6], ylim: [0, 1], xlabel: 'x', ylabel: 'σ(x)'
  });

  function render() {
    const f = x => 1 / (1 + Math.exp(-state.k * (x - state.x0)));
    plot.clear();
    plot.line(plot.sample(f, -6, 6, 200), { color: 'acc', width: 2 });
    plot.marker(state.x0, f(state.x0), { label: `x₀=${fmt(state.x0, 2)}` });
  }

  const ctl = root.querySelector('.widget-controls');
  Slider(ctl, { key: 'k',  label: 'k (기울기)', min: 0.2, max: 5, step: 0.1,
                value: init.k,  state, onchange: render });
  Slider(ctl, { key: 'x0', label: 'x₀ (중점)',  min: -3, max: 3, step: 0.1,
                value: init.x0, state, onchange: render });
  root.querySelector('.reset').onclick = () => { Object.assign(state, init); syncSliders(root, state); render(); };
  render();
})();
```

축 범위(`xlim`/`ylim`)를 상태와 무관하게 고정한 점이 중요함. 축이 파라미터를 따라 자동 조정되면 곡선 모양이 그대로 보여 변화가 사라짐.

---

## 2. W1 수식 라이브 렌더

수식 안의 계수가 슬라이더 값에 따라 바뀌어 보이게 함. 개념과 그림 사이의 다리 역할을 하므로 플롯 위젯에는 가급적 함께 붙임.

```js
function renderEq() {
  const tex = `\\hat{y} = \\frac{1}{1+e^{-${fmt(state.k,1)}(x - ${fmt(state.x0,1)})}}`;
  Tex(root.querySelector('.eq'), tex);   // lecnote.js — KaTeX 있으면 렌더, 없으면 monospace fallback
}
```

- 변하는 수치는 `\color{#00587C}{...}` 로 강조해 어디가 슬라이더에 연동되는지 즉시 보이게 함.
- 유도 과정은 `<details>`로 접어 둠. 학부 저학년 노트에서는 접힌 상태가 기본, 대학원 노트에서는 펼친 상태가 기본임.

---

## 3. W2 함수 플롯

파라미터 → 곡선. 가장 많이 쓰는 위젯임.

핵심 규칙:

- 곡선을 갱신할 때 **기준선(baseline)** 을 회색으로 남겨 초기 파라미터 대비 변화를 보이게 함.
- 200–400 표본이면 충분함. 그 이상은 체감 이득 없이 느려짐.
- 발산하는 함수(예: 1/x, log)는 정의역을 잘라내고 절단 지점을 점선으로 표시함.
- 두 개 이상 곡선이면 범례를 두되, 선 종류(실선/파선/점선)로도 구분함.

미분·적분 개념에는 곡선 위 한 점을 드래그해 접선 기울기 또는 누적 면적을 동시에 보이는 형태가 효과적임.

---

## 4. W3 확률분포

`분포 파라미터 → PDF/CDF`, 그리고 `표본 크기 n → 히스토그램`을 한 위젯에 함께 둠. 모집단과 표본의 구분이 학부 수준에서 가장 자주 무너지는 지점이기 때문임.

구성:

- 상단: 이론 PDF(실선) + 표본 히스토그램(막대). 축 고정.
- 컨트롤: 분포 파라미터 2개 이내 + `n` (로그 스케일 슬라이더 10 → 10,000) + `재추출` 버튼.
- 하단: 표본평균·표본표준편차를 숫자로 표시하고 이론값을 괄호로 병기함.

시드는 고정하되 `재추출` 버튼이 시드를 1씩 올리게 함. 강의 중 재현이 가능하면서도 표본 변동을 보일 수 있음.

중심극한정리·검정력·다중검정 보정처럼 "n 이 커지면"이 핵심인 개념은 이 위젯 하나로 대부분 설명됨.

---

## 5. W4 산점도 + 적합선

회귀·상관·과적합 설명용.

- 컨트롤: 잡음 수준 σ, 표본 수 n, 다항식 차수 d, (필요시) 정규화 강도 λ.
- 화면: 산점도 + 적합 곡선 + 진짜 함수(회색 파선). 진짜 함수를 반드시 같이 그림. 이것이 없으면 과적합이 "잘 맞는 것"으로 보임.
- 지표: 훈련 RMSE 와 검증 RMSE 를 **동시에** 숫자로 표시함. d 를 올릴 때 하나는 내려가고 하나는 올라가는 것이 이 위젯의 목적임.

---

## 6. W5 행렬·히트맵

거리행렬, 유사도행렬, 혼동행렬, DP 표, stoichiometric matrix 에 사용함.

- 셀 hover 시 해당 셀의 **계산식과 피연산자**를 툴팁으로 보임. 값만 보이면 학습 효과가 없음.
- 색 스케일은 단색 계열(`--ssu-acc` 명도 단계). 발산 스케일이 필요하면 acc(음) ↔ acc3(양)으로 하고 0을 흰색에 고정함.
- 셀 위에 숫자를 겹쳐 씀(행렬이 12×12 이하일 때). 그 이상이면 hover 전용.
- 행·열 라벨을 생략하지 않음.

---

## 7. W6 알고리즘 단계 실행기

Needleman-Wunsch, k-means, gradient descent, MCTS, Dijkstra 등 반복 알고리즘용.

컨트롤: `◀ 이전 / 다음 ▶ / 자동재생 / 속도 / 처음으로`. 현재 단계 번호와 총 단계 수를 표시함.

구현 원칙 — **전체 단계를 미리 계산해 배열로 저장하고, 렌더는 인덱스만 참조**함. 이렇게 해야 뒤로 가기가 가능하고, 자동재생 중 상태가 어긋나지 않음.

```js
const trace = [];                       // 각 원소 = 그 시점의 완전한 상태 스냅샷
for (let i = 0; i < maxIter; i++) { step(); trace.push(snapshot()); }
function render(i) { draw(trace[i]); }
```

각 단계마다 **무엇이 방금 바뀌었는지**를 강조색으로 표시하고, 한 줄 설명을 함께 출력함("중심을 소속 점들의 평균으로 이동함").

---

## 8. W7 A/B 비교 슬라이더

두 조건(정규화 유무, 전처리 전후, 야생형/변이체)을 같은 축에서 겹쳐 보임.

- 방식 1: 불투명도 슬라이더로 A↔B 교차.
- 방식 2: 좌우 분할 커튼(clip-path).
- 어느 쪽이든 **차이(B−A)를 숫자로 한 줄 표시**함.

---

## 9. W8 몬테카를로 시뮬레이터

확률적 과정(무작위 스크리닝 히트율, 유전 알고리즘, 무작위 대조군)용.

- 시행 횟수를 늘리며 추정치가 수렴하는 궤적을 그림. 신뢰구간을 밴드로 함께 표시함.
- `1회 / 100회 / 10,000회` 버튼을 두어 수렴 속도를 체감하게 함.
- 계산이 무거우면 `requestAnimationFrame` 으로 나눠 돌리고 진행률을 표시함. UI를 멈추게 하지 않음.

---

## 9. W9 3D 회전 투영

3D 산점도(PCA 3성분), 손실 지형(loss landscape) 곡면, 궤적(최적화 경로), 격자 구조처럼
"돌려 보면 이해가 쉬운" 데이터에 씀. `Scene3D` 클래스가 라이브러리에 포함되어 있으며
WebGL이나 Three.js 없이 순수 3D→2D 투영 수학(회전행렬 + 원근 축소)과 깊이순 그리기
(painter's algorithm)만으로 동작함.

```js
const scene = new Scene3D(root.querySelector('.widget-view'), { desc: '3차원 산점도' });
function render() {
  scene.clear();
  scene.axes(2.5);                                  // 좌표축 — 회전 중 방향 감각 유지에 필수
  scene.points(dataPoints.map(p => ({ p: p.xyz, fill: p.cls === 0 ? 'var(--ssu-acc)' : 'var(--ssu-acc2)' })));
}
scene.onRotate = render;   // 드래그마다 다시 그림 — 이것이 3D 위젯의 "즉시 갱신"에 해당함
render();
```

핵심 규칙:

- **드래그가 파라미터임.** 2D 위젯의 슬라이더에 해당하는 조작이 마우스/터치 드래그임.
  `scene.onRotate = render`를 반드시 연결해야 회전 중 다시 그려짐. 슬라이더를 추가로 둘
  수도 있지만(예: 특정 축 값 스캔), 회전 자체는 항상 드래그로 함.
- **축을 항상 그림.** `scene.axes()`가 없으면 회전할수록 방향 감각을 잃음. 좌표축은 예외적으로
  항상 켜 둘 것.
- **깊이 정렬은 라이브러리가 처리함.** `points()`/`lines()`/`surface()`는 내부적으로 깊이순
  정렬 후 그리므로, 호출부에서 별도로 정렬할 필요 없음.
- **실제 분자 3D 구조를 정밀 렌더링하는 용도가 아님.** 원자 좌표·결합 각도를 정확히 표현해야
  하면 이 투영기로는 부족함 — 그 경우 도메인 전용 뷰어(예: 3Dmol.js)를 예외적으로 검토하되,
  이때는 CDN 의존성이 생긴다는 점을 데이터 출처에 명시할 것(Step 6의 단일 파일 원칙에서
  벗어나는 유일한 예외로 취급함).
- **표면(surface)은 격자를 12~20 정도로.** 그 이상은 사각형 수가 급증해 드래그 중 버벅임.
- 점이 아주 많으면(수백 개 이상) 매 프레임 전체 재정렬이 느려질 수 있음 — 이 경우 표본을
  줄이거나 정적 스냅샷 여러 개를 버튼으로 전환하는 방식(W7 A/B 비교 패턴)을 대신 검토할 것.

## 10. 자주 나오는 실패

| 증상 | 원인 | 조치 |
|---|---|---|
| 슬라이더를 움직여도 그림이 그대로임 | 축 자동 스케일 | `xlim`/`ylim` 고정 |
| 값이 확 튀며 그림이 사라짐 | 정의역 밖 계산(log 0, 0 나눗셈) | 슬라이더 min 을 0 초과로, 결과에 `isFinite` 가드 |
| 매번 그림이 달라 강의 중 지목 불가 | `Math.random()` | `rng(seed)` 로 교체 |
| 느려짐 | 매 프레임 DOM 재생성 | SVG path 의 `d` 속성만 갱신 |
| 학생이 조작 안 함 | `.observe` 지시문 없음 | 구체적 조작·관찰 대상 명시 |
| 인쇄 시 빈 칸 | canvas 인쇄 누락 | SVG 사용 또는 `@media print`에서 대체 이미지 |
