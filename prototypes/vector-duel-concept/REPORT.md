# Concept Prototype Report: VECTOR DUEL

> **Date**: 2026-11-11 (built 2026-10-29 ~ 2026-11-11, v1 → v7)
> **Prototype Path**: HTML (three.js r128, single file)
> **Concept File**: design/gdd/game-concept.md

---

## Hypothesis

"플레이어가 다중 시점(탱크·전체·X/Y/Z·자유)으로 조준해 포격하고 상대 턴에 타이밍 방어를 하면,
턴제인데도 쉴 틈 없는 긴장감과 한 방의 쾌감을 느낀다 — 첫 3판 안에 ① 3번째 턴 이전 첫 명중,
② 매 턴 방어 시도, ③ 자발적 재대전이 나오면 참이다."

---

## Riskiest Assumption Tested

1. 상대 턴 방어 입력(리듬게임식 판정)이 템포를 해치지 않고 재미를 더한다.
2. 3D 다중 시점 조준이 피곤하지 않다.

→ 두 가정 모두 플레이어 평가에서 문제로 지적되지 않았다(가설 CONFIRMED). 단, 3D 조준의 학습 곡선은
첫 명중 3~4턴으로 기준선(3턴 이전)의 경계에 있다.

---

## Approach

웹이 1차 출시 플랫폼이고 엔진이 미정이라 브라우저 3D(HTML + three.js) 단일 파일로 제작했다.
사용자 요청에 따라 7차례 확장했다(원래 범위 "메커닉 1개"를 넘어섰음 — 아래 Lessons 참조).

| 버전 | 추가 내용 |
|---|---|
| v1 | 3D 탄도(결정론적), 6가지 시점, 줌/회전(마우스·터치), 방어 판정 Perfect/Great/Miss(50/25/0% 감소), 회오리·증폭 영역, 캐릭터 4종(다연발·강타·레이저·화살) + 필살기 게이지, AI 대전, 타격감(히트스톱·흔들림·슬로모션) |
| v2 | 내 턴 30초 제한 + 타이머 UI, 방향키 이동(시점 기준, 턴당 20m) + 모바일 D-pad, 50턴 종료 시 체력 판정 |
| v3 | 보조무기(주무기보다 강함), 포트리스식 턴 딜레이(이동 1/m < 주무기 60 < 보조 80 < 필살기 110), 연속 턴, 딜레이 UI |
| v4 | 명중 시 딜레이 할인: 상대 −20%, 자신·아군 −10%, 팀 필드 |
| v5 | 레이저 → 위성 레이저(표식탄 착탄 지점 상공 위성이 1초 후 수직 레이저), 턴 넘기기(D20) |
| v6 | 체력 = 5000 ÷ 참가 인원, 피해 ×10, 랜덤 바람(0~10단계, 턴 종료 시 45% 확률 변경), 아군 CPU 0~3 / 적군 CPU 1~4, 팀 승패, 로스터·이름표, N인 구조 재작성 |
| v7 | 방어 판정 주체: 내 캐릭터 = 직접 입력, CPU = 랜덤, 다른 사용자 = 본인 기기(구조만), 내 판정 창은 나에게 피해가 올 때만 |

**Path chosen:** HTML
**Reason for path:** 웹이 실제 1차 출시 플랫폼이라 브라우저 지연이 오히려 실제 환경과 같고, 엔진 미정 상태에서 가장 빠름.

**Shortcuts taken (intentional):**
- 색 도형 그래픽, 사운드·음악 없음, 메뉴는 캐릭터/인원 선택뿐
- 모든 수치 하드코딩, 밸런스 미조정
- CPU는 이동하지 않음, CPU 방어 판정은 고정 확률
- 지형 평면(파괴 없음), 저장·계정·네트워크 없음

---

## Result

- 가설: **CONFIRMED** (플레이어 평가).
- 첫 명중: **3~4번째 턴** — 기준선(3턴 이전) 경계.
- 가장 좋았던 순간: "맞출 수 있을 것 같다 싶을 때와 데미지가 추가로 들어갈 것 같다 싶을 때가 제일 좋았다."
  → 착탄 직전의 **예측·기대감**(궤적 추적, 증폭 영역 통과)이 핵심 재미.
- 문제점 1: "미사일이 회오리를 타면 너무 멀리 간다." — 원인 추정: 탈출 높이 55m에서 진입 수평속도를 그대로 유지해 긴 포물선을 다시 그림.
- 문제점 2: "모바일 환경에서는 무조건 가로모드로 해야 했다. UI가 너무 복잡하다."
- 예상 밖의 일: 없음.

---

## Metrics

| Metric | Value |
|--------|-------|
| Path used | HTML |
| Iterations to playable | N/A (v1부터 플레이 가능, 기능 확장 7회) |
| Prototype duration | 약 2주(2026-10-29 ~ 11-11), 제작 세션 기준 수 시간 |
| Playtesters | 1 internal (개발자 본인) / 0 external |
| Feel assessment | 예측·기대감 구간(탄 비행 중)이 가장 강함. 회오리 탈출 거리 과다. 모바일 세로 화면에서 UI 과밀 |
| Hypothesis verdict | CONFIRMED |

---

## Recommendation: PROCEED

플레이어 평가에서 가설이 확인됐고, 가장 좋았던 순간("맞을 것 같다", "추가 피해가 들어가겠다")이 컨셉의
핵심 판타지(필드를 읽고 한 방을 꽂는 쾌감)와 정확히 일치한다. 드러난 문제(회오리 탈출 거리, 모바일 UI
과밀)는 컨셉을 부정하는 문제가 아니라 튜닝과 UX 설계로 해결 가능한 문제다. 단, 테스터가 개발자 본인
1명뿐이므로 Vertical Slice 단계에서 외부 플레이테스트로 재검증이 필요하다.

---

## If Proceeding

- **Core tuning values discovered:**
  - 방어 판정 창 Perfect ±70ms / Great ±160ms, 피해 감소 50% / 25% — 문제 지적 없음(유지 후보)
  - 턴 딜레이: 이동 1/m, 주무기 60, 보조 80, 필살기 110, 턴 넘기기 20, 시간초과 50, 명중 할인 −20% / 자신·아군 −10%
  - 내 턴 30초, 턴당 이동 20m, 총 50턴
  - 체력 5000 ÷ 인원, 피해 배율 ×10 (1:1 기준 강타형 약 9발 KO)
  - 바람 0~10단계 × 0.6 m/s², 턴 종료 시 45% 확률 변경
  - **회오리: 너무 멀리 보냄 → 조정 필요**(탈출 높이·탈출 속도·회오리 높이를 Tuning Knobs로)
- **Assumptions confirmed:**
  - 상대 턴 방어 판정이 템포를 해치지 않는다
  - 3D 다중 시점 조준이 플레이 가능하다(학습 곡선은 경계선)
  - 필드 효과(증폭)가 기대감을 만든다
- **Assumptions disproved / revised:**
  - 컨셉 문서의 "MVP = 1:1 AI 대전"은 팀전(최대 4 대 4) 구조로 확장됨
  - "레이저형 = 직선 빔"은 반복 명중 밸런스 문제로 위성 레이저로 변경
  - 컨셉 문서의 "캐릭터 6~8명"은 사용자 구상 40명과 차이 → 재조정 필요
  - 모바일 = 세로 지원 불가, 가로 고정 + 상황별 UI 필요
- **Emergent mechanics (formalize in GDDs):**
  - 포트리스식 턴 딜레이 + 연속 턴 + 명중 할인 → 무기 선택이 "피해 vs 턴 순서"의 거래가 됨
  - 턴 넘기기(D20) + 이동 → 위치만 잡고 턴을 아끼는 운영
  - 방어 판정 주체 분리(로컬/CPU/원격) → 온라인 판정 권한·치트 방지 설계 필요

> Note: HTML 경로였지만 웹이 실제 출시 플랫폼이므로 손맛 결과를 그대로 신뢰할 수 있다.
> 별도 엔진 프로토타입은 `/setup-engine` 결정 후 기술 스파이크로만 고려.

**Next steps:**
1. 컨셉 문서 갱신 (프로토타입에서 생긴 규칙·범위 반영)
2. `/setup-engine`
3. `/design-review design/gdd/game-concept.md`
4. `/gate-check`
5. `/art-bible`
6. `/map-systems`
7. `/design-system [mechanic]` (위 튜닝 값을 Tuning Knobs·Formulas에)

---

## If Pivoting

N/A — PROCEED.

---

## If Killing

N/A — PROCEED.

---

## Lessons Learned

- **What assumptions were broken by actually building this?**
  1:1 대전 전제가 팀전으로, 직선 레이저가 위성 레이저로 바뀌었다. 모바일 세로 화면은 이 장르의 정보량을
  감당하지 못한다.

- **What surprised us that didn't show up in the brainstorm?**
  턴 딜레이·연속 턴·명중 할인이 무기 선택을 피해량이 아닌 턴 경제의 문제로 만들었다. 브레인스톰에서는
  없던 축이다.

- **What would we test differently next time?**
  프로토타입이 "메커닉 1개"에서 거의 전체 전투 루프(7회 확장)로 커졌다 — 다음에는 기능 요청마다 별도
  스파이크(`/prototype --spike`)로 분리해 무엇이 재미를 만들었는지 따로 측정한다. 또 외부 테스터를
  최소 1명은 확보해 개발자 본인 편향을 줄인다.

---

> *Prototype code location: `prototypes/vector-duel-concept/`*
> *This code is throwaway. Never refactor into production.*
