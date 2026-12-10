---
name: csbl-explainer-video
version: "2.0"
updated_at: "2026-12-06"
description: >-
  논문(PDF·DOI), 강의 슬라이드(PPTX), 또는 과학 개념(FBA, QIVIVE, GEM, docking 등)을
  1920×1080 60fps 논문 그림 톤 모션그래픽 + 오프라인 한국어 TTS 내레이션 + 자막(burn-in & SRT) +
  합성 BGM/SFX + 편집용 소스 ZIP으로 제작하는 CSBL 통합 개념 설명 영상 스킬.
  Use for 강의 설명 영상, 과학 개념 애니메이션, 모션그래픽 MP4, or $csbl-explainer-video.
---

# CSBL Science & Lecture Explainer Video (`csbl-explainer-video` v2.0)

기존 2종 영상 스킬(`lecture-explainer-video`, `narrated-science-explainer-video`)을 하나로 통합한 결정적(deterministic) 모션그래픽 제작 파이프라인이다. Claude Code · OpenAI Codex · Antigravity(Gemini)에서 동일하게 실행한다.

## 1. 표준 출력 규격 (CSBL Video Spec)

- **해상도·코덱**: `1920×1080` · `60 fps` · `H.264 (crf 18, yuv420p)` · `AAC 192k` · 최종 믹스 **`-18 LUFS`**, peak **`<= -1.5 dBFS`**
- **언어 분리**: 화면 텍스트·헤더·축 라벨 = **영어** (개념 명사구, 질문/구어체 금지), 내레이션·자막 = **한국어** (`~합니다`체, burn-in 자막 + 녹음용 `.srt` 별도)
- **비주얼 톤**: 논문 그림 톤 (배경 `#FAFAF8`, 잉크 `#1F2A33`, 네온/과한 AI 광원 효과 금지). 유기적 바이오 일러스트 스프라이트를 SVG 장면에 결합할 때는 **Gemini Nano Banana 3 기본**(내장 `image-generator` 또는 `csbl image` `GEMINI_IMAGE_MODEL=auto` + `nb3_figure_tools.py matte` 무텍스트 투명 PNG)을 사용한다.
- **색각이상 안전 팔레트 (개념별 색 고정)**:
  - Blue `#0072B2` (입력/탄소흐름/방법 A)
  - Green `#009E73` (목표/결과/후보)
  - Orange `#E69F00` (경쟁경로/질병/문제)
  - Purple `#6A51A3` (내부상태/바이오매스/프로파일)
  - Pink `#CC79A7` (조작/knock-out/방법 B)
- **타이밍 규칙**: 장면 전환 `1.0 s` 순차 페이드(퇴장 `0.45 s` → 진입 `0.55 s`, 텍스트 겹침 방지), 핵심 화면 완성 후 `1.5–2.0 s` 정지, 마지막 장면 `2.5–3.0 s` 정지.
- **개인정보 금지**: 강의자 이름·소속·과목명을 영상 화면에 노출하지 않는다.
- **납품 번들**: 완성 `MP4` + `SRT` + 편집용 소스 `ZIP`(`README.md`, `src/`, `audio/`, `srt/` 포함; TTS 모델 가중치는 제외하고 다운로드 URL만 기재).

## 2. 8단계 제작 파이프라인

1. **자료 분석 & 개념 선정**: 영상 1편 = 핵심 개념 1개 + 1문장 학습목표. 논문형(`Title → Problem → Key idea → Method → Result → Takeaway`), 강의형(`Title → Components → Principle → Animation → Perturbation/Comparison → Summary`), 비교 리뷰형(2–3분, 10–12장면) 중 선택.
2. **수치·토이모델 실계산**: 화면에 등장하는 모든 수치는 원자료 출처 표기(`Data: Author et al., YYYY`) 또는 Python(`scipy.optimize.linprog` / ODE / 고정 시드) 실계산 후 하단에 `Illustrative toy model` 명시.
3. **대본 작성 (`src/script.json`)**:
   - 각 장면: `id`, `title`(영문 헤더), `sub`(자막: 영어 전문용어 유지), `tts`(발음용: 영문·수식·숫자 한글 음역 — 예: `FBA→에프비에이`, `S·v=0→에스 곱하기 브이는 영`), 선택 `hold`, `split`, `sfx`.
   - 문장당 25–45자, 장면당 1–2문장(장면 총 길이 ≈ 내레이션 + `2.1 s`).
4. **오프라인 한국어 TTS + ASR 단어 타이밍**:
   - `sherpa-onnx==1.12.40` + Supertonic 2 (`sherpa-onnx-supertonic-tts-int8`)로 장면별 WAV 생성 후 무음 트림(앞 30ms/뒤 80ms).
   - Zipformer Korean ASR로 전사·단어 타임스탬프를 확인해 발음 오류를 수정하고 시각 애니메이션 동기화 시점(`N(sid, offset)`) 확보.
5. **타임라인 생성 (`timeline.json`)**: 장면 시작 `T`, 내레이션 `T+0.6s`, 다음 장면 `내레이션 끝 + hold`. HTML·오디오·SRT가 단일 `timeline.json` 공유.
6. **결정적 SVG 타임라인 (`render(t)`)**: `<svg id="V" width="1920" height="1080">`에서 `render(t)`가 모든 요소 속성을 `t`의 순수 함수로 계산. 공유 도식(대사 네트워크 등)은 `persist` 레이어로 장면 간 부드럽게 축소·이동.
7. **핵심 프레임 사전 육안 검수 (필수)**: 전체 렌더 전, 각 장면 완성 직전 + 전환 중간 시점을 Playwright로 캡처해 2×2 그리드 PNG를 생성하고 겹침·잘림·자막 충돌 0건을 눈으로 확인한다.
8. **전체 렌더 · 음향 믹스 · 최종 검수**:
   - Playwright 프레임 캡처 → `ffmpeg` 60fps H.264 인코딩
   - `numpy`/`scipy` 저작권 무료 BGM + SFX(`pop`, `tick`, `bell`, `chime`, `thump`, `riser`, 전환 `whoosh`) 합성 후 `pyloudnorm`으로 `-18 LUFS` 정규화
   - `ffprobe`로 해상도·60fps·오디오 규격 확인 + 완성 MP4 중간 프레임 추출 육안 검수.

## 3. 종료 전 필수 자가 검수 체크리스트

- [ ] `ffprobe` 확인: `1920×1080`, `60 fps`, `yuv420p`, 오디오 `AAC 192k`, 라우드니스 `-18.0 ± 0.5 LUFS`
- [ ] 핵심 프레임 그리드 PNG 육안 확인: 텍스트 겹침·자막 잘림·빈 화면 0건
- [ ] 모든 실측 수치 출처 표기 및 인용 논문/DOI(`Data: Author et al., YYYY`)가 `csbl ref-check`로 실존 확인되었으며, 가상 예제는 `Illustrative toy model` 표기 완료
- [ ] 화면 내 개인정보 0건, 편집용 소스 ZIP + SRT 동봉 완료

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-explainer-video --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
