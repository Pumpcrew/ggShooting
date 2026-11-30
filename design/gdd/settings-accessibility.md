# 설정 & 접근성 (Settings & Accessibility)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (ux-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides)

## Summary (요약)

지금까지 각 GDD에 흩어져 있던 설정을 **한 설정 화면(탭 7개)** 으로 모으고, 저장 방식·적용 시점·"게임 밖에서만" 규칙을
통일한다. 접근성(색약, 글자 크기, 움직임 줄이기, 자막)을 더해, 색이나 소리만으로 전달되는 정보가 없게 한다. 설정
화면은 오른쪽 위 톱니바퀴(Input Rule 6)로 어디서나 열린다.

> **빠른 참조** — 계층: `Meta` · 우선순위: `Vertical Slice` · 핵심 의존: `Input, Contextual HUD`

## Overview (개요)

이 GDD는 새 기능을 거의 만들지 않는다. 대신 각 시스템이 소유한 설정 항목(의미와 값)을 **어디에, 어떤 순서로, 언제 바꿀
수 있게 보여 줄지** 정한다. 원칙: (1) 바꾸면 **즉시 적용·미리보기**, (2) 매치 중에도 대부분 바꿀 수 있되 **HUD 편집과 맵별
BGM은 게임 밖에서만**(사용자 결정), (3) 저장 실패가 게임을 막지 않음, (4) 공정성에 영향을 주는 항목(판정 창 등)은 설정에
없다(사용자 결정: 판정 창 고정).

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구조: 탭 7개**

1. | 탭 | 항목 | 소유 GDD |
   |---|---|---|
   | **조작** | 키 변경(PC·웹, 충돌 맞바꾸기·기본값), 조준 패드 감도(2–10), 회전 감도, 키 안내 표시, 토글 충전(기본 끔 — Aiming Rule 4) | Input Rules 3, 6–6a, 8 |
   | **진동**(모바일만) | 진동 On/Off, On일 때 내 캐릭터 피격 / 적 피격 / 아군 피격 | Input Rule 10 |
   | **판정** | 판정 보정(−100–+100 ms, 5 ms), 보정 연습 트랙 | Defense Rule 11 |
   | **카메라** | 카메라 자동 시점(S0 내 턴 시작, S1–S5 상황별 동작), 모두 기본값 | Camera Rules 6–11 |
   | **화면** | HUD 배율(80–120%), HUD 판 불투명도(50–100%, 기본 70%), 알림 표시 시간(1–3초), **HUD 편집**(게임 밖에서만), 피해 숫자, 바람 변경 알림, 화면 효과(흔들림 0–100%, 섬광 줄이기, 슬로 모션, 필살기 컷인), 그래픽 품질(자동(기본)·낮음·보통·높음 — Hit Feel Rule 17b), 언어 | HUD Rules 17–19, Hit Feel Rule 18 |
   | **소리** | 마스터·음악·효과음·UI·음성 볼륨, 음성 끄기, 위기 음악 끄기, **맵별 BGM**(Alpha부터, 게임 밖에서만) | Audio Rules 1, 11a, 13b |
   | **접근성** | 색약 모드, 글자 크기, 움직임 줄이기, 자막, 궤적 고대비(Rules 6–10) | 이 GDD |

2. **탭 순서는 위 표 순서**, 진동 탭은 진동을 지원하는 모바일 기기에서만 보인다(지원 안 하면 안내 문구만 — Input Rule 10).
3. **검색.** PC·웹은 설정 맨 위에 검색 칸(항목 이름으로 찾기).

**적용·저장**

4. **즉시 적용.** 값을 바꾸는 즉시 적용하고 미리보기한다(소리는 짧은 예시음, 화면 효과는 작은 미리보기 창). "확인" 버튼 없음.
   예외: 카메라 자동 시점은 즉시 저장되지만 다음 상황 결정(다음 비행·다음 내 턴)부터 쓰인다(Camera Rule 9).
   키 변경만 충돌이 있으면 저장 불가(Input Rule 6a).
5. **게임 밖에서만 바꿀 수 있는 항목:** HUD 편집, 맵별 BGM(사용자 결정 2026-11-12). 매치 중에는 회색 + "게임 밖에서 수정".
   그 외 항목은 매치 중에도 바뀐다(온라인은 매치가 멈추지 않음, 로컬은 일시정지 — Menus Rule 8).
5a. **저장.** 모든 설정은 로그인 전에는 기기(브라우저 저장소), 로그인 후에는 계정(Profile & Save, Alpha)에 저장하고 기기를
    바꿔도 따라온다. 단 **HUD 편집과 판정 보정은 기기 종류별**(PC·웹 / 모바일)로 따로 저장(화면·입력 지연이 기기마다 다르므로).
    저장소가 막혀 있으면 기본값으로 동작하고 경고 한 줄만 띄운다.
5b. **초기화.** 탭마다 "이 탭 기본값", 맨 아래 "모든 설정 기본값"(확인 한 번).

**접근성**

6. **색약 모드.** 끔 / 적색맹 / 녹색맹 / 청색맹. 팀색·판정색·필드색과 HUD 색(타이머, 피해 숫자, 장외, 위기 — Contextual HUD Rule 17b)을 그 모드에 맞는 팔레트로 바꾼다. **모든 모드에서**
   팀은 색 외에 모양으로도 구분한다: 우리 팀 이름표·궤적 끝 표식 = 원, 상대 팀 = 삼각형(기본으로 항상 켜짐).
7. **색만으로 전달하지 않기.** 판정 등급은 글자(PERFECT/GREAT/MISS)와 아이콘으로, 위기 가속은 "×1.5" 아이콘으로, 아이템
   종류는 아이콘 모양으로도 표시(Contextual HUD·Items의 색 규칙에 모양 규칙을 더함).
8. **글자 크기.** 80–150%(HUD·메뉴·튜토리얼 안내). HUD 배율과 따로.
9. **움직임 줄이기.** 켜면: 화면 흔들림 0, 슬로 모션 끔, 필살기 컷인 끔, PERFECT 패리의 고정 정지 끔(Hit Feel Rule 4a — 보통 히트 스톱은 남음), 카메라 자동 전환 보간을 짧은 페이드(150 ms — 판정 창 안에서는 즉시 전환, Camera Rule 15a)로,
   UI 미끄러짐 연출 끔(HUD 요소별 대응은 Contextual HUD Rule 17a). (화면 효과 개별 설정을 한 번에 바꾸는 단축 — 개별 값은 그대로 남아 있다가 끄면 돌아옴.)
10. **자막.** 파일럿 대사(Audio Rule 14)와 그 밖의 효과음 설명을 자막으로 표시한다. 중요 소리 신호(내 턴 시작, 연속 턴, 시간 5초, 장외 경고)는 자막 설정과
    무관하게 HUD 알림 글자로 항상 나온다(Contextual HUD Rule 14 — 소리 없이도 모든 정보 전달, Audio Edge Case).
11. **궤적 고대비.** 켜면 탄 궤적·가이드 선을 더 굵고 밝게, 배경 채도를 더 낮춘다(Visual Anchor 1 강화).

**설정에 없는 것 (공정성)**

12. 판정 창 크기, 턴 시간, 딜레이 수치, 무기 수치, 조준 보조(자동 조준) — 바꿀 수 없다. 가이드 종류는 모드·방장 설정이 정한다
    (Aiming Rule 11), 개인 설정이 아니다.

### States and Transitions (상태와 전이)

설정 화면: `Closed` ⇄ `Open(tab)`. 매치 중 열면 `Open(InMatch)` — Rule 5 항목 잠금.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Input | 조작·진동 탭, 설정 버튼 |
| Defense Timing Judgement | 판정 탭 |
| Camera System | 카메라 탭 |
| Contextual HUD | 화면 탭, HUD 편집 |
| Hit Feel & VFX | 화면 효과, 움직임 줄이기 |
| Audio | 소리 탭, 맵별 BGM, 자막 신호 |
| Menus & Local Match Lobby | 설정 진입점, 로컬 일시정지 |
| Profile & Save (Alpha) | 계정 저장 |
| Tutorial | 글자 크기 |

## Formulas (공식)

The setting_storage_key formula is defined as:

`key = 설정 이름 + (HUD 편집 또는 판정 보정 ? "@" + 기기 종류 : "")`, 기기 종류 = `desktop` | `mobile`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| 기기 종류 | enum | desktop / mobile | 입력 장치 감지(터치 우선이면 mobile) | 저장 구분 |

**Output Range:** 공통 설정 1벌 + 기기 종류별 설정 2벌.
**Example:** `hudLayout@mobile`, `judgeOffset@desktop`, `bgm.arena07`(공통).

The reduce_motion_override formula is defined as:

`effective(x) = reduceMotion ? 0(또는 끔) : userValue(x)`, x ∈ {흔들림, 슬로 모션, 컷인, UI 연출} — "UI 연출"의 요소별 대응은 Contextual HUD Rule 17a 표(페이드는 유지, 미끄러짐·맥동·깜박임은 정지 표현)

**Output Range:** 움직임 줄이기를 끄면 사용자가 정해 둔 개별 값으로 돌아간다.
**Example:** 흔들림 70% 설정 → 움직임 줄이기 켬 → 0% → 끔 → 70%.

## Edge Cases (예외 상황)

- **계정 설정과 기기 설정이 다름(첫 로그인)**: "이 기기의 설정을 계정에 저장할까요, 계정 설정을 불러올까요?" 한 번 묻는다.
- **키 변경이 충돌인 채로 설정을 닫음**: 충돌 항목만 이전 값으로 되돌리고 알림.
- **모바일에 키보드 연결**: 조작 탭에 키 변경도 보인다.
- **색약 모드 + 팀색 커스텀**: 팀색 커스텀은 없다(혼란 방지).
- **판정 보정 극단값(±100)**: 허용, 연습 트랙으로 확인 유도.

## Dependencies (의존성)

**상위 (Upstream):** Input, Contextual HUD (+ 각 설정 소유 GDD).

**하위 (Downstream):** Profile & Save(Alpha 계정 저장).

**이 GDD가 요구하는 다른 문서 변경:** Contextual HUD·Items·Defense의 색 표시에 모양·글자 병행 규칙(Rule 7)을 따른다 — 각 GDD 개정 시 반영.

## Visual/Audio Requirements (시각/청각 요구사항)

- 색약 팔레트 3종은 Art Bible에서 확정(대비 검증 도구로 확인).

## UI Requirements (UI 요구사항)

- 상세 배치는 `/ux-design`에서 `design/ux/settings.md`로. 모바일은 탭을 왼쪽 세로 목록으로.

## Game Feel (게임 감각)

- 설정이 "즉시 바뀌는" 느낌 — 흔들림 슬라이더를 움직이면 미리보기 창이 그만큼 흔들린다.

## Cross-References (상호 참조)

- `design/gdd/input.md`, `design/gdd/camera.md`, `design/gdd/contextual-hud.md`, `design/gdd/hit-feel-vfx.md`, `design/gdd/audio.md`, `design/gdd/defense-timing-judgement.md`

## Acceptance Criteria (인수 기준)

**Rules 1–5b**
- **GIVEN** 각 GDD에 있는 설정 항목 목록, **WHEN** 설정 화면 검사, **THEN** 빠짐없이 Rule 1의 탭에 있다.
- **GIVEN** 매치 중, **THEN** HUD 편집·맵별 BGM만 잠기고 나머지는 바뀐다.
- **GIVEN** 로그인 후 PC에서 음악 볼륨 40%, **WHEN** 모바일에서 로그인, **THEN** 음악 40%; HUD 편집은 모바일 값 그대로.
- **GIVEN** 브라우저 저장소 차단, **THEN** 기본값으로 동작하고 경고 한 줄.

**Rules 6–11**
- **GIVEN** 녹색맹 모드, **THEN** PERFECT/GREAT 색이 바뀌고 글자·아이콘으로도 구분된다; 상대 팀 이름표에 삼각형.
- **GIVEN** 움직임 줄이기 켬, **THEN** 흔들림 0, 슬로 모션·컷인 없음; 끄면 이전 개별 값 복원.
- **GIVEN** 소리 끔 + 자막 켬, **THEN** 내 턴 시작·연속 턴·시간 5초·장외 경고가 모두 글자로 표시된다.

**Rule 12**
- **GIVEN** 설정 화면 전체, **THEN** 판정 창·턴 시간·딜레이·무기 수치·자동 조준 항목이 없다.

## Open Questions (미해결 질문)

- **지원 언어** — 한국어 기본, 출시 언어 목록은 출시 계획에서.
- **한 손 조작 모드**(모바일) — 버튼을 한쪽에 모으는 배치를 접근성 옵션으로 넣을지.
