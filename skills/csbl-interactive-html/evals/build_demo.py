#!/usr/bin/env python3
"""데모 노트 생성 — 템플릿·테마·헬퍼를 인라인해 단일 HTML 을 만드는 절차의 참조 구현."""
import pathlib, datetime

root = pathlib.Path(__file__).resolve().parent.parent
css = (root / "assets/ssu-theme.css").read_text(encoding="utf-8")
js = (root / "assets/lecnote.js").read_text(encoding="utf-8")
out = pathlib.Path("/mnt/user-data/outputs/demo_ic50_note.html")
out.parent.mkdir(parents=True, exist_ok=True)

BODY = r"""
  <nav class="toc" aria-label="목차"><div class="toc-list">
    <a href="#goals">학습목표</a>
    <a href="#s1">1. 용량-반응 관계와 Hill 식</a>
    <a href="#s2">2. IC50 추정과 실험 설계</a>
    <a href="#summary">요약</a><a href="#glossary">용어</a>
    <a href="#quiz">확인문제</a><a href="#sources">데이터 출처</a>
  </div></nav>

  <main>
    <header class="note-head">
      <div class="kicker">BMS3021 · 07주차</div>
      <h1>용량-반응 곡선과 IC50</h1>
      <div class="meta"><span>대상 학부 전공</span><span>의생명시스템학부</span><span>류재용</span></div>
    </header>

    <section class="goals" id="goals"><h2>학습목표</h2><ul>
      <li>Hill 식의 각 파라미터가 곡선 형태를 어떻게 결정하는지 설명함</li>
      <li>IC50 과 Hill 계수를 곡선으로부터 읽어냄</li>
      <li>농도점 배치와 측정 잡음이 IC50 추정 정밀도에 미치는 영향을 판정함</li>
    </ul></section>

    <section id="s1">
      <h2><span class="num">01</span>용량-반응 관계와 Hill 식</h2>
      <p>저해제 농도에 따른 활성 변화는 대부분 S자 형태를 보임. 이 형태를 기술하는 표준 모형이
         Hill 식이며, 곡선의 위치는 IC50, 가파른 정도는 Hill 계수 <code>h</code>가 결정함.</p>

      <div class="defn"><span class="term">정의</span>
        <p>정규화 활성 <code>y</code>는 저해제 농도 <code>c</code>에 대해 다음과 같이 기술됨.</p>
        <div class="eq" id="eq1"></div>
      </div>

      <figure class="widget" id="w1">
        <div class="widget-controls"></div>
        <div class="widget-view"></div>
        <div class="readout" id="r1"></div>
        <figcaption><b>그림 1.</b> Hill 식의 파라미터와 곡선 형태. 회색 파선은 초기 파라미터 기준선임.
          <span class="observe">h 를 0.5 → 4 로 올리며 곡선의 기울기와 IC50 근방 이외 구간의 평탄함이
          어떻게 바뀌는지 확인할 것. IC50 을 바꿔도 곡선 모양은 변하지 않고 위치만 이동함을 함께 확인할 것.</span>
        </figcaption>
      </figure>

      <p>IC50 은 곡선의 <b>위치</b> 파라미터이므로 로그 농도축에서 좌우 평행이동으로만 나타남.
         반면 h 는 <b>형태</b> 파라미터로 곡선의 기울기를 바꿈. 두 파라미터가 독립적으로 작용한다는 점이
         적합(fitting)에서 두 값을 함께 추정할 수 있는 근거임.</p>

      <p class="simplify">상단·하단 asymptote 를 각각 1 과 0 으로 고정함. 실제 assay 에서는 두 값도
         자유 파라미터이며, 잘못 고정하면 IC50 이 계통적으로 치우침.</p>
    </section>

    <section id="s2">
      <h2><span class="num">02</span>IC50 추정과 실험 설계</h2>
      <p>IC50 은 측정값에서 추정하는 양이므로 농도점의 개수·배치와 측정 잡음에 따라 정밀도가 달라짐.
         아래 위젯은 참값을 알고 있는 가상 실험을 반복해 추정 오차의 분포를 보임.</p>

      <figure class="widget" id="w2">
        <div class="widget-controls"></div>
        <div class="widget-view"></div>
        <div class="readout" id="r2"></div>
        <figcaption><b>그림 2.</b> 농도점 개수와 잡음에 따른 IC50 추정 오차.
          <span class="observe">농도점을 8 → 4 로 줄이며 추정 IC50 의 산포가 얼마나 커지는지 확인할 것.
          이어서 잡음을 고정한 채 농도 범위를 IC50 한쪽으로 치우치게 두면 어떻게 되는지 확인할 것.</span>
        </figcaption>
      </figure>

      <p>농도점이 IC50 을 사이에 두고 양쪽에 배치될 때 추정이 가장 안정적임. 한쪽에만 몰리면
         곡선의 평탄한 구간만 관측하게 되어 위치 파라미터가 사실상 결정되지 않음.</p>
    </section>

    <section id="summary"><h2><span class="num">요약</span>핵심 명제</h2><ul>
      <li>IC50 은 위치, Hill 계수는 형태를 결정함</li>
      <li>x축은 반드시 로그 농도로 그림</li>
      <li>추정 정밀도는 농도점이 IC50 을 감싸는지에 크게 의존함</li>
    </ul></section>

    <section id="glossary"><h2><span class="num">용어</span>용어 정리</h2>
      <table><thead><tr><th>영문</th><th>한글</th><th>정의</th></tr></thead><tbody>
      <tr><td>IC50</td><td>반수저해농도</td><td>활성을 절반으로 낮추는 저해제 농도</td></tr>
      <tr><td>Hill coefficient</td><td>Hill 계수</td><td>용량-반응 곡선의 가파른 정도를 나타내는 무차원 수</td></tr>
      <tr><td>asymptote</td><td>점근값</td><td>농도가 0 또는 무한대로 갈 때 반응이 수렴하는 값</td></tr>
      </tbody></table></section>

    <section id="quiz"><h2><span class="num">확인</span>확인문제</h2>
      <div class="quiz"><p class="q">1. 두 화합물의 곡선이 평행하게 좌우로만 어긋나 있음. 무엇이 다른가.</p>
        <details><summary>정답 및 해설</summary><p>IC50 만 다름. 형태가 같으므로 Hill 계수는 동일함.</p></details></div>
      <div class="quiz"><p class="q">2. 농도점 4개가 모두 IC50 보다 훨씬 낮은 구간에 있음. 추정에서 어떤 문제가 생기는가.</p>
        <details><summary>정답 및 해설</summary><p>평탄한 상단 구간만 관측되어 곡선의 위치가 결정되지 않음.
          IC50 추정치의 신뢰구간이 매우 넓어지고 외삽에 의존하게 됨.</p></details></div>
    </section>

    <section id="sources"><h2><span class="num">출처</span>데이터 출처</h2><ul>
      <li>원자료: 교육용 예시 (원자료 없이 주제만 제시된 경우)</li>
      <li>합성 데이터: Hill 식에 정규분포 잡음을 더해 생성함. 시드 20260902 고정.
          교육용 합성 데이터이며 실측 assay 결과가 아님.</li>
    </ul></section>
  </main>
"""

WIDGETS = r"""
/* ---- W1 Hill 곡선 ---- */
(function () {
  const root = document.getElementById('w1');
  const init = { ic50: 1e-6, h: 1 };
  const state = { ...init };
  const view = root.querySelector('.widget-view');
  const ctl  = root.querySelector('.widget-controls');
  const out  = document.getElementById('r1');
  const plot = new Plot(view, { xlim: [1e-9, 1e-3], xlog: true, ylim: [0, 1.05],
    xlabel: '저해제 농도 (M, log)', ylabel: '정규화 활성', desc: 'Hill 용량-반응 곡선' });
  const hill = (c, ic50, h) => 1 / (1 + Math.pow(c / ic50, h));

  function render() {
    plot.clear();
    plot.line(plot.sample(c => hill(c, init.ic50, init.h), 1e-9, 1e-3, 300, true),
              { color: 'base', width: 1.5 });
    plot.line(plot.sample(c => hill(c, state.ic50, state.h), 1e-9, 1e-3, 300, true),
              { color: 'acc', width: 2.5 });
    plot.vline(state.ic50);
    plot.marker(state.ic50, 0.5, { label: 'IC50' });
    plot.legend([['현재', 'acc'], ['기준', 'base', '4 3']]);
    Tex(document.getElementById('eq1'),
      `y=\\frac{1}{1+\\left(\\dfrac{c}{\\color{#00587C}{${fmtSci(state.ic50,2)}}}\\right)^{\\color{#00587C}{${fmt(state.h,1)}}}}`);
    const slope = -state.h * Math.LN10 / 4;   // log10 축 IC50 에서의 기울기 dy/dlog10(c)
    out.innerHTML = `IC50 <b>${fmtSci(state.ic50, 2)} M</b> · Hill 계수 <b>${fmt(state.h, 1)}</b>` +
      ` · IC50 에서의 기울기 <b>${fmt(slope, 3)}</b> /log 단위` +
      ` · 활성 90%→10% 에 필요한 농도비 <b>${fmt(Math.pow(81, 1 / state.h), 1)}배</b>`;
  }
  Slider(ctl, { key: 'ic50', label: 'IC50 (M)', min: 1e-8, max: 1e-4, value: init.ic50,
    log: true, state, onchange: render });
  Slider(ctl, { key: 'h', label: 'Hill 계수 h', min: 0.5, max: 4, step: 0.1, value: init.h,
    digits: 1, state, onchange: render });
  ResetButton(ctl, root, init, state, render);
  render();
})();

/* ---- W2 추정 오차 ---- */
(function () {
  const root = document.getElementById('w2');
  const init = { n: 8, sd: 0.05, lo: -8.5, span: 5, seed: 20260902 };
  const state = { ...init };
  const view = root.querySelector('.widget-view');
  const ctl  = root.querySelector('.widget-controls');
  const out  = document.getElementById('r2');
  const TRUE_IC50 = 1e-6, TRUE_H = 1.2;
  const plot = new Plot(view, { xlim: [1e-9, 1e-3], xlog: true, ylim: [-0.1, 1.15],
    xlabel: '저해제 농도 (M, log)', ylabel: '측정 활성', desc: 'IC50 추정 시뮬레이션' });
  const hill = (c, ic50, h) => 1 / (1 + Math.pow(c / ic50, h));

  /* 격자 탐색 적합 — 브라우저에서 무거운 최적화를 돌리지 않기 위한 단순화 */
  function fit(pts) {
    let best = { ic50: 1e-6, h: 1, sse: Infinity };
    for (let e = -8.5; e <= -3.5; e += 0.05)
      for (let h = 0.4; h <= 4; h += 0.1) {
        const ic = Math.pow(10, e);
        let sse = 0;
        for (const [c, y] of pts) { const d = y - hill(c, ic, h); sse += d * d; }
        if (sse < best.sse) best = { ic50: ic, h, sse };
      }
    return best;
  }
  function render() {
    const r = rng(state.seed);
    const pts = [];
    for (let i = 0; i < state.n; i++) {
      const e = state.lo + (state.n === 1 ? 0 : state.span * i / (state.n - 1));
      const c = Math.pow(10, e);
      pts.push([c, hill(c, TRUE_IC50, TRUE_H) + r.normal(0, state.sd)]);
    }
    const f = fit(pts);
    plot.clear();
    plot.line(plot.sample(c => hill(c, TRUE_IC50, TRUE_H), 1e-9, 1e-3, 300, true),
              { color: 'base', width: 1.5 });
    plot.line(plot.sample(c => hill(c, f.ic50, f.h), 1e-9, 1e-3, 300, true),
              { color: 'acc', width: 2.5 });
    plot.points(pts, { r: 4 });
    plot.vline(TRUE_IC50, { stroke: 'var(--ssu-faint)' });
    plot.vline(f.ic50);
    plot.legend([['적합', 'acc'], ['참값', 'base', '4 3']]);
    const err = Math.log10(f.ic50 / TRUE_IC50);
    out.innerHTML = `참 IC50 <b>1.00e-6 M</b> · 추정 <b>${fmtSci(f.ic50, 2)} M</b>` +
      ` · 오차 <b>${fmt(err, 2)} log 단위 (${fmt(Math.pow(10, Math.abs(err)), 2)}배)</b>` +
      ` · 추정 h <b>${fmt(f.h, 1)}</b> (참값 1.2)`;
  }
  Slider(ctl, { key: 'n',    label: '농도점 개수', min: 3, max: 12, step: 1, value: init.n,
    digits: 0, state, onchange: render });
  Slider(ctl, { key: 'sd',   label: '측정 잡음 SD', min: 0.01, max: 0.25, step: 0.01,
    value: init.sd, state, onchange: render });
  Slider(ctl, { key: 'lo',   label: '최저 농도 (log M)', min: -9, max: -5, step: 0.1,
    value: init.lo, digits: 1, state, onchange: render });
  Slider(ctl, { key: 'span', label: '농도 범위 폭 (log)', min: 1, max: 6, step: 0.5,
    value: init.span, digits: 1, state, onchange: render });
  Slider(ctl, { key: 'seed', label: '반복 시행 (시드)', min: 1, max: 60, step: 1,
    value: 1, digits: 0, state, onchange: render });
  ResetButton(ctl, root, init, state, render);
  render();
})();
"""

html = f"""<!DOCTYPE html>
<!-- SSU Interactive Lecture Note
     원자료: 없음 (주제 제시형 데모)
     분량 예산: 90분 1강 기준 → section 2 (데모 축약본), 위젯 2
     대상 수준: 학부 전공
     생성일: {datetime.date.today()} -->
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BMS3021 — 용량-반응 곡선과 IC50</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
<style>
{css}
</style>
</head>
<body>
<div class="layout">
{BODY}
</div>
<script>
{js}
</script>
<script>
window.addEventListener('load', function () {{
{WIDGETS}
}});
</script>
</body>
</html>
"""
out.write_text(html, encoding="utf-8")
print(f"wrote {out} ({len(html):,} bytes)")
