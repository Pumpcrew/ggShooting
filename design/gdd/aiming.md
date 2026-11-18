# 조준 (Aiming)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 4 (Readable Chaos)

## Summary (요약)

조준은 각도·방위·무기를 맞추고, **발사 키를 누르고 있는 동안 파워가 차오르다가 떼는 순간
발사**되는 포트리스식 입력이다(사용자 결정 2026-11-12). 궤적 가이드는 **모드별로 다르다**:
연습·AI 대전은 길고 바람·필드를 반영하고, 온라인 대전은 짧고 중력만 반영한다(사용자 결정
2026-11-12). 상대 턴에는 각도·방위·무기를 미리 준비할 수 있다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Ballistics, Input, Character & Weapon Archetypes, Information Visibility`

## Overview (개요)

조준은 플레이어 실력이 가장 직접적으로 드러나는 시스템이다(Pillar 1). 3D이므로 2D
포트리스의 "각도 + 파워"에 **방위(좌우 회전)** 가 더해지고, 다중 카메라(Camera System)로
X/Y/Z 축과 전체 시점을 오가며 확인한다. 파워는 포트리스처럼 **충전식**이라 "얼마나 오래
누를지"의 손감각이 실력이 된다. 이 GDD는 조준 값의 범위와 해상도, 입력 방식, 충전 규칙,
궤적 가이드, 미리 준비(pre-aim), 그리고 시뮬레이션에 넘기는 `Fire` 명령의 형식을 정한다.
카메라 조작과 기기별 키 배치는 Camera System과 Input이 정한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**조준 값**

1. **값과 범위.** 각도 0.0–89.0°, 방위 0.0–359.9°(X–Z 평면, 0 = +X, 위에서 볼 때 반시계),
   파워 5.0–100.0. 세 값 모두 **0.1 단위**로 양자화해 `Fire` 명령에 정수(×10)로 담는다
   — 결정론과 네트워크 크기를 위해서다.
2. **각도·방위 조작.** 키보드 한 번 누름 = 1°, Shift와 함께 = 0.1°, 누르고 있으면 반복
   (Input이 반복 속도 정의). 모바일은 드래그(조준 패드)와 ±0.1° 미세 버튼. 방위는 0°/360°에서
   이어진다. 조작은 포신에 즉시 반영된다(Information Visibility Rule 4 — 포신은 모두에게 공개).
3. **무기 선택.** 1 주무기 · 2 보조무기 · 3 필살기(게이지 100일 때만, Special Gauge). 선택은
   Team 정보다.

**파워 충전 (사용자 결정)**

4. **누르면 충전, 떼면 발사.** 내 턴에 발사 키(키보드 Space, 모바일 발사 버튼)를 누르는 순간
   파워가 5.0에서 시작해 `CHARGE_RATE`(초당 40)로 오른다. 키를 떼는 순간의 파워로 즉시
   발사한다(F1). 100에 닿으면 100에 머문다.
5. **충전 중 조작 잠금.** 충전 중에는 **각도·방위·무기를 바꿀 수 없다**(사용자 결정 2026-11-12 —
   포트리스처럼 조준을 먼저 끝내고 충전한다). 충전 중 각도·방위 입력은 무시된다. 이동 중에는
   충전을 시작할 수 없다(Tank Movement와 상호 배타).
6. **충전 취소.** 충전 중 취소 키(Esc / 모바일 취소 버튼)를 누르면 발사하지 않고 파워가
   초기화된다. 턴 비용은 생기지 않는다.
7. **시간초과.** 충전 중 턴 시간이 끝나면 그 순간의 파워로 발사한다(시간초과 처리가 아니라
   발사로 친다). 충전하지 않고 끝나면 Turn Delay의 시간초과.
8. **지난 파워 표시.** 파워 게이지에 **내가 직전 사격에 쓴 파워**를 눈금으로 표시한다
   (포트리스 방식, 같은 캐릭터·매치 안에서). Self 정보.
9. **충전 시간 측정.** 충전은 클라이언트에서 실제 시간으로 측정하고, 떼는 순간의 값(0.1 단위)이
   `Fire` 명령에 담긴다. 서버는 범위(5.0–100.0)만 검증한다(각도·방위와 같은 수준의 신뢰 —
   부정 입력 매크로 탐지는 Network Turn Sync의 이상 탐지 몫).

**궤적 가이드 (사용자 결정: 모드별)**

10. **두 가지 가이드.**

    | 가이드 | 적용 모드 | 길이 | 반영 요소 |
    |---|---|---|---|
    | **안내형** | 튜토리얼, 연습, AI 대전(로컬) | 발사 후 `GUIDE_TICKS_ASSIST` = 90 tick(1.5초) | 중력 + 바람 + 토네이도 + 증폭 표시 + 지형 착탄 표시 |
    | **경쟁형** | 온라인 일반·랭크 | 발사 후 `GUIDE_TICKS_COMPETITIVE` = 36 tick(0.6초) | 중력만(바람·필드 미반영), 착탄 표시 없음 |
    | **방장 설정** | 친선전(사설 방) | 방장이 시작 전에 선택: 안내형 / 경쟁형 / 끔(가이드 없음) — 기본 경쟁형 | 선택한 종류를 따름 |

    모든 모드에서 필드 휨은 가이드 외에도 규칙·경계 링·**내 직전 탄 궤적 잔상**(서서히 사라짐, Self 정보, 로컬 표시)으로 읽는다 — 쏘고, 휨을 보고, 고치는 포트리스식 학습. 안내형 가이드(90 tick)가 닿지 않는 먼 필드도 잔상으로 비교한다. 경쟁형·끔에서는 이것이 유일한 수단이다(Field Effects Game Feel; 2026-11-18 사용자 결정 — 잔상은 MVP 전 모드).

    친선전 방 설정 화면에 **가이드 노출 설정 UI**를 둔다(사용자 결정 2026-11-12). 설정은 매치
    시작 전에 정해지고 매치 중 바뀌지 않으며, 모든 참가자에게 같다(Public, 대기실에 표시).
    매치 설정에는 `guideMode`(Assist / Competitive / Off)로 담긴다(Match Setup & Roster).

11. **가이드는 현재 파워 기준.** 충전 전에는 "지난 파워"(Rule 8, 없으면 50)로, 충전 중에는 차오르는
    파워로 실시간 갱신한다. 다연발 등 여러 발 무기는 패턴의 선두 탄(Ballistics Rule 17) 하나만 그린다. 패턴의 탄 중 하나라도 발사 점검에서 막히면(Ballistics Rule 5, `PredictPath`가 막힌 탄 수를 알려 줌) "포신 막힘" 경고를 표시한다. 경고는 내 포신에 대한 Self 정보라 가이드 모드와 상관없이(꺼짐 포함) 항상 보인다.
12. **계산.** 가이드는 Ballistics `PredictPath(shot, ticks, includeFields, buffer)`(Rule 16 — 호출자 버퍼, 할당 0)로 그린다 — 안내형은
    `includeFields = true`, 경쟁형은 `false` 그리고 바람 0으로 계산한다. 이번 사격에 쓸 아이템(관통탄·윈드 브레이커·텔레포트)도 반영한다(Ballistics Rule 16). 실제 비행과 같은 코드라
    안내형 가이드는 같은 빌드(로컬·오프라인)에서 실제 궤적과 정확히 겹친다. 온라인에서는 서버와 클라이언트 런타임이 다를 수 있어(코어 Rule 10) 착탄점이 미세하게 다를 수 있고, 재생은 서버 착탄 기록에 맞춘다(Ballistics Rule 11).
13. **가이드 공개 범위.** 가이드 선은 Team 정보(Information Visibility): 아군은 보고 적은 보지
    못한다. CPU의 내부 시험 사격은 가이드와 무관하다(CPU AI).

**미리 준비 (Pre-aim)**

14. 다른 참가자의 턴에는 각도·방위·무기를 미리 바꿔 둘 수 있다(컨셉 결정). 파워는 충전식이라
    미리 준비하지 않는다. 미리 준비한 포신 방향은 실시간으로 모두에게 보인다(Information
    Visibility Rule 4). 방어 판정 창이 열리면 방어 입력이 우선이고, 같은 키(Space)는 그동안 방어로만
    쓰인다(Defense Timing Judgement).

**발사 명령**

15. **`Fire` 명령 형식:** `{participant, angleTenths (0–890), azimuthTenths (0–3599), powerTenths
    (50–1000), weaponSlot (Main/Sub/Special)}`. 시뮬레이션 코어가 검증한다: 현재 행동자인지,
    범위, 필살기 게이지. 이동 후에도 발사할 수 있다(이동과 발사는 같은 턴, Tank Movement).

### States and Transitions (상태와 전이)

| 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `PreAim` | 다른 참가자의 턴 | `Aiming`(내 턴 시작) |
| `Aiming` | 내 턴 시작 | `Moving`(이동 입력), `Charging`(발사 키 누름), `턴 종료`(턴 넘기기·시간초과) |
| `Moving` | 이동 입력 | `Aiming`(이동 멈춤) |
| `Charging` | 발사 키 누름(조준 값 잠금) | `Fired`(떼기·시간초과), `Aiming`(취소) |
| `Fired` | `Fire` 명령 전송 | — (턴의 비행·정산 단계로) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Ballistics | `PredictPath`로 가이드; `Fire` 값이 발사 입력 |
| Deterministic Simulation Core | `Fire` 명령 검증 |
| Input | 키·터치 배치, 반복 속도, Space 공용(발사/방어) |
| Camera System | 조준 확인용 다중 시점(조준 자체는 카메라와 독립) |
| Character & Weapon Archetypes | 무기 패턴(가이드는 중앙 탄) |
| Special Gauge | 필살기 선택 가능 여부 |
| Tank Movement | 이동 중 충전 불가 |
| Defense Timing Judgement | 상대 턴의 Space 우선권 |
| Information Visibility | 포신 공개, 가이드·선택·각도 숫자는 Team, 지난 파워는 Self |
| Contextual HUD | 각도·방위·파워 표시, 파워 게이지와 지난 파워 눈금 |
| Match Setup & Roster | 모드 → 가이드 종류 |

## Formulas (공식)

The power_charge formula is defined as:

`power = min(100.0, 5.0 + CHARGE_RATE × heldSeconds)`, 발사 값 `powerTenths = round(power × 10)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| CHARGE_RATE | float32 | 40 /s | data file | 초당 파워 증가 |
| heldSeconds | float32 (s) | 0– | calculated (client) | 누른 시간 |
| power | float32 | 5.0–100.0 | calculated | 현재 파워 |

**Output Range:** 5.0(살짝 누름)–100.0(2.375초 이상). 1 프레임(60 fps) = 파워 약 0.67 차이 — 0.1 단위 정밀 조절은 어렵고, 손감각이 실력이 된다.
**Example:** 1.375초 누름 → 5 + 55 = 60.0 → 600.

The guide_length formula is defined as:

`ticks = GUIDE_TICKS_ASSIST (90)` (안내형) / `GUIDE_TICKS_COMPETITIVE (36)` (경쟁형)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| ticks | int32 | 36 / 90 | data file | 가이드에 그릴 tick 수 |

**Output Range:** 파워 60·45°(36 m/s)에서 경쟁형 36 tick ≈ 수평 15 m, 안내형 90 tick ≈ 수평 38 m(비행 153 tick 중 59%).
**Example:** 파워 60, 각도 45°, 안내형 → 90개 점, 바람에 휘는 궤적.

## Edge Cases (예외 상황)

- **충전 시작 직후 떼기**: 파워 5.0으로 발사(거의 제자리).
- **100 도달 후 계속 누름**: 100에서 머문다. 턴 시간이 끝나면 100으로 발사.
- **충전 중 방어 판정 창**: 내 턴에는 나를 향한 탄이 없으므로 발생하지 않는다.
- **연결이 충전 중 끊김**: 서버는 `Fire`를 받지 못했으므로 시간초과 처리(Turn Delay).
- **방위가 359.9°에서 +0.1**: 0.0°로 넘어간다.
- **필살기 선택 후 게이지가 0이 되는 일**: 내 턴 중에는 게이지가 줄지 않으므로 없음.
- **가이드가 탱크·지형을 관통해 보임**: 안내형은 첫 충돌 지점에서 선을 멈추고 표시. 예외로 관통탄은 `endPoint`까지 그리고 지형 속 구간은 점선, `pierceEntry`에 "관통 소진" 표식을 단다(Ballistics Rule 16). 경쟁형은 충돌 표시 없이 길이만큼 그린다.
- **포신이 막힌 채 텔레포트**: 경고 문구를 "텔레포트 실패"로 바꾼다(아이템이 소모됨 — Items F4).
- **친구끼리 안내형을 원함**: 친선전 방에서 방장이 안내형을 고른다(Rule 10). 랭크·일반 매칭은 항상 경쟁형.
- **충전 중 각도 키를 누름**: 무시. 떼서 발사하거나 취소한 뒤에 바꿀 수 있다.

## Dependencies (의존성)

**상위 (Upstream):**
- Ballistics — `PredictPath`, 발사 공식.
- Input — 키·터치 입력.
- Character & Weapon Archetypes — 무기·패턴.
- Information Visibility — 공개 등급.

**하위 (Downstream):**
- Contextual HUD, CPU AI(같은 `Fire` 형식), Tutorial(안내형 가이드), Defense Timing Judgement(Space 공용), Network Turn Sync.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-12 반영):**
- Information Visibility: 미리 준비 항목에서 파워 제거(충전식). 지난 파워는 Self.

## Visual/Audio Requirements (시각/청각 요구사항)

- 충전음: 파워에 따라 음높이가 오르는 소리, 100 도달 시 다른 음.
- 가이드 선: 고채도 발광(컨셉 Visual Anchor 1). 안내형의 바람 영향 구간은 색을 달리한다.

## UI Requirements (UI 요구사항)

- 각도·방위·파워 숫자(0.1 단위)와 파워 게이지, 지난 파워 눈금.
- 모바일: 조준 패드, 미세 버튼, 큰 발사(충전) 버튼, 취소 버튼 — 가로 화면 고정.

## Game Feel (게임 감각)

- 충전 게이지는 부드럽게 오르고, 떼는 순간 발사가 0프레임 지연 없이 느껴져야 한다(입력 → 포신 반동 → 발사음이 같은 프레임).

## Cross-References (상호 참조)

- `design/gdd/ballistics.md` — Rules 2, 11
- `design/gdd/information-visibility.md` — Rules 3, 4
- `design/gdd/turn-delay-economy.md` — 시간초과
- `design/gdd/character-weapon-archetypes.md` — 패턴

## Acceptance Criteria (인수 기준)

**Rules 1–3**
- **GIVEN** 각도 45.0°에서 Shift+↑, **THEN** 45.1°; ↑만 누르면 46.0°; 89.0°에서 ↑는 89.0° 유지.
- **GIVEN** 방위 359.9°에서 +0.1°, **THEN** 0.0°.

**Rules 4–7 / power_charge**
- **GIVEN** 발사 키를 1.375초 누르고 뗌, **THEN** `Fire.powerTenths` = 600(±7, 프레임 오차 1프레임 이내).
- **GIVEN** 3초 누름, **THEN** 1000.
- **GIVEN** 충전 중 취소, **THEN** `Fire`가 전송되지 않고 턴이 계속되며 딜레이 변화 없음.
- **GIVEN** 충전 중 턴 시간 종료, **THEN** 그 순간 파워로 `Fire`가 전송된다.

**Rules 10–12 / guide**
- **GIVEN** AI 대전, 바람 5, **WHEN** 조준, **THEN** 가이드 90개 점이 실제 비행의 처음 90 tick 위치와 일치한다.
- **GIVEN** 랭크 대전, 바람 5, **THEN** 가이드는 36개 점이고 바람 0 기준 궤적이다.
- **GIVEN** 충전 중, **THEN** 가이드가 매 프레임 현재 파워로 갱신된다.
- **GIVEN** 충전 중 각도·방위 키 입력, **THEN** 포신과 값이 바뀌지 않는다.
- **GIVEN** 친선전에서 방장이 "끔"을 선택, **THEN** 매치 내내 모든 참가자에게 가이드가 그려지지 않고 대기실·매치 정보에 설정이 표시된다.

**Rules 13–14**
- **GIVEN** 2:2 온라인, **WHEN** 내가 조준 중, **THEN** 아군 클라이언트에는 내 가이드 선·숫자가 보이고 적 클라이언트에는 포신 방향만 보인다.
- **GIVEN** 상대 턴, **WHEN** 각도·방위·무기를 바꿈, **THEN** 내 턴 시작 시 그 값이 유지되고 파워는 지난 파워 눈금만 남는다.

## Open Questions (미해결 질문)

- ~~온라인 일반 대전의 가이드~~ → 결정(2026-11-12): 매칭은 경쟁형, 친선전은 방장이 안내형/경쟁형/끔을 선택.
- **`CHARGE_RATE` 40/s** — 포트리스 체감과 비교해 플레이테스트로 조정. 모바일은 더 느리게 할지.
- ~~충전 중 각도·방위 변경 허용~~ → 결정(2026-11-12): 충전 중 변경 불가.
