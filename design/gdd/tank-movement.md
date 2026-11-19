# 탱크 이동 (Tank Movement)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 5 (Comeback Window)

## Summary (요약)

내 턴에 탱크를 지형 위로 몰아 위치를 바꾸는 시스템이다. 턴당 이동량과 속도는 기체 등급이
정하고(경량 24 m·10 m/s, 표준 20 m·8 m/s, 중량 16 m·6 m/s), 움직인 거리만큼 턴 딜레이가
붙는다. 너무 가파른 오르막은 오르지 못하고, 절벽에서 떨어지면 낙하 피해를 받으며,
**스테이지 끝 밖으로 나가면 즉시 탈락**한다(사용자 결정 2026-11-12).

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Input, Match Setup & Roster, Turn Delay Economy, Destructible Terrain`

## Overview (개요)

포트리스에서 이동은 "각을 만들기 위해 연료를 쓰는" 선택이다. VECTOR DUEL에서는 연료 대신
턴당 이동량(m)과 턴 딜레이(1 m당 비용)가 그 대가다. 이동은 시뮬레이션 코어 안에서 60 Hz
tick 단위로 결정론적으로 계산되므로, 서버와 모든 클라이언트가 같은 위치를 얻는다. 이 GDD는
이동 입력, 이동 규칙(속도·이동량·경사·최소 간격), 낙하와 장외 탈락, 이동 거리 보고, 그리고
이동 중 공개되는 정보를 정한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**입력과 명령**

1. **언제 움직일 수 있나.** 내 턴의 `Aiming` 상태에서만(Aiming 상태표). 상대 턴, 충전 중,
   발사 후에는 움직일 수 없다. 이동과 발사는 한 턴에 둘 다 할 수 있고, 이동을 여러 번 끊어
   해도 된다(이동량 합계 안에서).
2. **방향은 시점 기준.** 방향키(모바일 D-pad)의 위·아래·좌·우는 현재 카메라의 앞·뒤·왼쪽·
   오른쪽을 X–Z 평면에 투영한 방향이다(컨셉 결정). 대각 입력은 두 방향의 합. 방향은 1° 단위로
   양자화해 명령에 담는다.
3. **이동 명령.** 클라이언트는 입력이 바뀔 때마다 `MoveInput {participant, turnTick, dirDeg
   (0–359) | Stop}`을 보낸다. 시뮬레이션은 `turnTick`부터 다음 `MoveInput`까지 매 tick
   Rule 5로 탱크를 움직인다. 서버가 권위를 가지며, 클라이언트는 같은 계산으로 즉시 예측해
   보여 준 뒤 서버 결과와 다르면 서버 값을 따른다(코어 Rule 10).
4. **조준과 독립.** 이동해도 포신의 방위·각도(월드 기준)는 그대로다. 차체는 이동 방향을 향해
   돈다(연출).

**이동 규칙 (매 tick)**

5. **한 tick의 이동.** 이동 중인 탱크는 매 tick 수평으로 `step = speed / 60` m를 입력 방향으로
   나아가려 한다(F1). 다음 순서로 판정한다:
   (a) **이동량**: 이번 턴 이동 합계가 `moveBudget`에 닿으면 멈춘다(남은 양만큼만 이동);
   (b) **최소 간격**: 목표 지점이 살아 있는 다른 탱크(연습의 `Inactive` 표적 제외 — Practice Mode Rule 10)와 수평 `MIN_TANK_GAP`(10 m, 컨셉 결정)
       미만이면 그 tick은 움직이지 않는다;
   (c) **장외**: 목표 지점이 `OffStage`(높이맵 영역 밖 또는 구멍 위 — Destructible Terrain Rule 4a)이면 탱크를 그 목표 지점(x, z, 높이는 유지)으로 옮긴 뒤 이동이 즉시 끝나고 탱크는 **떨어져 탈락**한다.
       체력 손실과 탈락은 Finalize의 Damage Rule 8(d)에서만 처리한다(Rule 8);
   (d) **경사**: 목표 지점 지면이 현재보다 높고 오르막 기울기가 `MAX_CLIMB_DEG`(40°)를 넘으면
       그 tick은 움직이지 않는다(F2). 내리막에는 제한이 없다;
   (e) **이동 실행**: x, z를 목표로 옮기고 y를 그 지점 지면 `H(x, z)`에 맞춘다. 단, 지면이
       현재보다 `CLIFF_DROP_M`(1.0 m)보다 더 낮으면 **절벽 낙하**로 처리한다(Rule 7).
6. **이동 거리.** 실제로 옮겨진 수평 거리를 mm 정수로 누적해 `moveMm`으로 Turn Delay Economy에
   보고한다(이동 비용은 Turn Delay F1 — `MoveInput` 이동만 센다). 막혀서 못 움직인 tick은 거리 0, 비용 0이다.
7. **절벽 낙하.** Rule 5(e)에서 한 tick에 지면이 1.0 m보다 더 낮아지면 탱크는 그 지점에 떨어진다.
   낙하 높이는 Destructible Terrain의 fall_damage 공식(F3, 2 m 이하 무피해)으로 피해를 계산하고,
   이 피해는 그 턴 `Finalize`의 낙하 단계에서 `Fall`(귀속: 본인, Self)로 적용된다. 낙하 후에도
   이동량이 남으면 계속 움직일 수 있다.
8. **장외 탈락.** Rule 5(c)가 일어나면 탱크는 떨어지는 연출 후 즉시 턴이 끝나고(발사 없음),
   행동 비용은 이동 비용만 붙는다. `Finalize`에서 `RingOut`(귀속: 본인)으로 탈락 처리한다
   (Damage 단계 8 (d)). 남은 체력과 무관하다.
9. **경사·구덩이 갇힘.** 사방이 40°를 넘는 벽인 구덩이에서는 나올 수 없다. 이것은 의도된
   결과다(구덩이에 빠뜨리기는 전략 — 컨셉의 포트리스 재미). 이 경우에도 사격·턴 넘기기는 가능하다.
10. **필드와 무관.** 토네이도·증폭 영역은 탱크에 영향을 주지 않는다(Field Effects). 바람도 탱크를
    밀지 않는다.

**기체 등급별 값** (Character & Weapon Archetypes Rule 4)

| 등급 | `moveBudget` | `speed` |
|---|---|---|
| 경량 | 24 m | 10 m/s |
| 표준 | 20 m | 8 m/s |
| 중량 | 16 m | 6 m/s |

**정보 공개**

11. 이동 중 위치는 실시간으로 모두에게 보인다(위치 = Public, Information Visibility). 남은
    이동량은 Team, 이동 비용·예상 증가분은 Self(Turn Delay Rule 11–12).
12. **장외 경고.** 스테이지 끝 `EDGE_WARN_M`(5 m) 안에 들어오면 내 화면에 경고(가장자리 붉은
    표시, 진동)를 띄운다. 경고만 하고 막지는 않는다(사용자 결정: 떨어지면 무조건 탈락).

### States and Transitions (상태와 전이)

| 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Idle` | 턴 시작, 이동 멈춤 | `Driving`(MoveInput 방향) |
| `Driving` | MoveInput 방향 | `Idle`(Stop, 이동량 소진, 턴 시간 종료), `Blocked`(5 b/d), `Falling`(절벽), `RingOut`(장외) |
| `Blocked` | 간격·경사에 막힘 | `Driving`(다른 방향 입력), `Idle`(Stop) |
| `Falling` | 절벽 낙하(연출 1 tick 처리) | `Driving` 또는 `Idle` |
| `RingOut` | 스테이지 밖 | 턴 종료 → Finalize에서 탈락 |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `MoveInput` 명령, tick 단위 이동, 위치를 `MatchState`에 |
| Input | 방향키·D-pad, 시점 기준 방향 |
| Camera System | 방향 기준이 되는 카메라 앞 방향 |
| Destructible Terrain | `H(x, z)`, 장외 규칙(Rule 4a), 낙하 피해 공식 |
| Damage, Health & Elimination | `Fall`·`RingOut` 이벤트, Finalize 단계 |
| Turn Delay Economy | `moveMm` 보고 |
| Character & Weapon Archetypes | 기체 등급 → 이동량·속도 |
| Aiming | 이동 중 충전 불가, 포신 방향 유지 |
| Information Visibility | 위치 Public, 남은 이동량 Team |
| Contextual HUD | 남은 이동량 바, 장외 경고 |
| CPU AI | 같은 `MoveInput`으로 이동 |

## Formulas (공식)

The move_step formula is defined as:

`step = speed / 60`; `target = pos + (cos dir, 0, sin dir) × min(step, budgetLeft)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| speed | float32 (m/s) | 6 / 8 / 10 | data file (기체 등급) | 이동 속도 |
| dir | int32 (°) | 0–359 | calculated (MoveInput) | 이동 방향 |
| budgetLeft | float32 (m) | 0–24 | calculated | 남은 이동량 |
| step | float32 (m) | 0.1–0.167 | calculated | tick당 이동 |

cos/sin은 `DetMath`. 위치는 해시 시 1 mm로 양자화(코어 F5).
**Output Range:** 표준 20 m를 2.5초(150 tick)에 다 쓴다. 중량 16 m는 2.67초, 경량 24 m는 2.4초.
**Example:** 표준, dir 90°, (0, 5, 0) → 한 tick 뒤 (0, H, 0.1333).

The climb_check formula is defined as:

`blocked = (H(target) − H(pos)) / step > tan(MAX_CLIMB_DEG)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| MAX_CLIMB_DEG | float32 (°) | 40 | data file | 오를 수 있는 최대 경사 |
| tan(40°) | float32 | 0.839 | 상수 | 미리 계산 |

**Output Range:** tick당 오르막 높이가 표준 기준 0.112 m를 넘으면 막힌다.
**Example:** 표준(step 0.1333), 높이 차 0.10 → 0.75 < 0.839 → 이동; 0.12 → 0.90 → 막힘.

The cliff_fall formula is defined as:

`if H(pos) − H(target) > CLIFF_DROP_M: fall = H(pos) − H(target)`, `dropMm = roundHalfUp(fall × 1000)`, 피해 = Destructible Terrain F3(정수 mm 식 — 2026-11-18 Damage 리뷰). 기록에는 그 tick의 앵커·점프 팩 효과 여부를 함께 저장한다(Damage Rule 8(e))

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| CLIFF_DROP_M | float32 (m) | 1.0 | data file | 한 tick에 이보다 더 내려가면 낙하로 판정 |
| fall | float32 (m) | 1.0– | calculated | 낙하 높이 |

**Output Range:** 1–2 m 낙하는 무피해. 1:1에서 7 m 절벽 → 250 피해.
**Example:** 1:1, 7 m 절벽에서 몰고 내려감 → (7 − 2) × 5 × 10 = 250, Finalize에서 `Fall`(Self).

## Edge Cases (예외 상황)

- **이동 중 턴 시간 종료**: 그 tick에서 멈추고 시간초과 처리(이동 비용 + 50, Turn Delay).
- **이동 중 다른 탱크 10 m 안으로**: 그 방향으로는 막히고, 옆으로 비켜 가는 입력은 가능.
- **절벽 낙하로 체력 0이 될 피해**: Finalize에서 적용되어 탈락. 그 턴의 사격은 정상 처리된다(사격이 먼저 정산되고 낙하 피해가 뒤 — Damage 단계 8 (a) 다음 (e)).
- **장외로 떨어진 탱크가 그 턴의 마지막 아군**: Finalize의 승리 판정에서 상대 팀 승리(또는 동시 전멸이면 무승부).
- **크레이터 안에서 출발**: 경사 규칙대로 — 완만하면 나오고, 40°를 넘는 벽이면 갇힌다.
- **장외 경계 정확히 위**: `|x|` 또는 `|z|`가 128 m 이상이면 `OffStage`(Destructible Terrain Rule 4a) — 경계 위는 장외다.
- **서버와 클라이언트 위치가 다름**: 서버 값으로 보정(부드럽게 보간하는 것은 연출).
- **이동만 하고 발사 안 함**: 턴 넘기기 또는 시간초과로 끝낸다.

## Dependencies (의존성)

**상위 (Upstream):**
- Input, Match Setup & Roster, Turn Delay Economy, Destructible Terrain.

**하위 (Downstream):**
- CPU AI(이동 계획), Contextual HUD, Camera System(탱크 시점 추적), Network Turn Sync(`MoveInput` 전송), Hit Feel & VFX(낙하·장외 연출).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-12 반영):**
- Damage, Health & Elimination 단계 8 (e): 이동 중 절벽 낙하 피해(본인 귀속)도 이 단계에서 함께 적용.

## Visual/Audio Requirements (시각/청각 요구사항)

- 무한궤도 먼지·엔진음, 등급별로 다른 소리(경량 고음, 중량 저음).
- 절벽 낙하: 착지 충격·먼지. 장외: 떨어지는 탱크를 카메라가 잠깐 따라간다.

## UI Requirements (UI 요구사항)

- 남은 이동량 바(m), 이동 중 실시간 감소.
- 장외 경고(가장자리 5 m), 경사 막힘 표시(짧은 진동 + 아이콘).

## Game Feel (게임 감각)

- 탱크는 묵직해야 한다(Hit Feel 컨셉과 같은 결): 출발·정지에 짧은 가감속 연출. 시뮬레이션 속도는 일정, 연출만 부드럽게.

## Cross-References (상호 참조)

- `design/gdd/destructible-terrain.md` — Rules 3, 4a, F3
- `design/gdd/damage-health-elimination.md` — Rule 8
- `design/gdd/turn-delay-economy.md` — Rule 3
- `design/gdd/character-weapon-archetypes.md` — Rule 4
- `design/gdd/aiming.md` — 상태표

## Acceptance Criteria (인수 기준)

**Rules 1–3**
- **GIVEN** 카메라가 +Z를 보고 있음, **WHEN** ↑ 입력, **THEN** 탱크가 +Z(방위 90°)로 움직인다; 카메라를 X축 시점으로 바꾸면 ↑ 방향도 바뀐다.
- **GIVEN** 같은 `MoveInput` 열, **WHEN** 서버·Web·에디터에서 실행, **THEN** 최종 위치(1 mm 양자화)가 같다.

**Rules 5–6 / move_step**
- **GIVEN** 표준 기체 평지, **WHEN** 3초 동안 한 방향 입력, **THEN** 정확히 20.000 m 이동 후 멈추고 `moveMm` = 20,000.
- **GIVEN** 중량 기체, **THEN** 16 m에서 멈추고 2.67초 걸린다.
- **GIVEN** 다른 탱크까지 10.5 m, **WHEN** 그쪽으로 이동, **THEN** 10.0 m 지점에서 막히고 막힌 tick의 거리는 0.

**Rule 5(d) / climb_check**
- **GIVEN** 35° 오르막, **THEN** 오른다; **GIVEN** 45° 오르막, **THEN** 막힌다.

**Rule 7 / cliff_fall**
- **GIVEN** 1:1, 7 m 절벽, **WHEN** 몰고 내려감, **THEN** 그 턴 Finalize에서 본인 귀속 `Fall` 250이 적용된다; 1.5 m 턱은 피해 0.

**Rule 8**
- **GIVEN** 체력 2,500인 탱크, **WHEN** 스테이지 밖으로 이동, **THEN** 즉시 턴이 끝나고 Finalize에서 `RingOut`으로 탈락, 딜레이는 이동 비용만.

**Rule 12**
- **GIVEN** 가장자리 4 m, **THEN** 경고가 보이고 이동은 막히지 않는다.

## Open Questions (미해결 질문)

- **`MAX_CLIMB_DEG` 40°, `CLIFF_DROP_M` 1.0 m** — 첫 제안값. 지형 생성(Arena & Level)과 함께 조정.
- **오르막 속도 감소** — 현재 경사와 무관하게 일정. 포트리스처럼 오르막에서 느려지게 할지.
- **장외 실수 방지 옵션**(설정에서 "가장자리 정지") — 사용자 결정은 "무조건 탈락"이므로 MVP에는 없음.
