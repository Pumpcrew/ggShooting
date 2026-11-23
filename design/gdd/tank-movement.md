# 탱크 이동 (Tank Movement)

> **상태 (Status)**: Approved (first review 2026-11-23 NEEDS REVISION; revised; reduced-scope check fixes applied 2026-11-23)
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-23
> **최종 검증 (Last Verified)**: 2026-11-23
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 4 (Readable Chaos)

## Summary (요약)

내 턴에 탱크를 지형 위로 몰아 위치를 바꾸는 시스템이다. 턴당 이동량과 속도는 기체 등급이
정하고(경량 24 m·10 m/s, 표준 20 m·8 m/s, 중량 16 m·6 m/s), 움직인 만큼 턴 딜레이가 붙는다.
**가파른 오르막은 이동량을 세 배로 먹고**(40–85°), 거의 수직인 벽(85° 초과)만 막는다
(사용자 결정 2026-11-23). 60°보다 가파른 내리막을 몰고 내려가면 낙하 피해를 받으며,
**스테이지 밖으로 나가면 즉시 탈락**한다(사용자 결정 2026-11-12). 이동량과 거리는 mm 정수로 센다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Deterministic Simulation Core, Input, Match Setup & Roster, Turn Delay Economy, Destructible Terrain`

## Overview (개요)

포트리스에서 이동은 "각을 만들기 위해 연료를 쓰는" 선택이다. VECTOR DUEL에서는 연료 대신
턴당 이동량과 턴 딜레이가 그 대가다. 이동은 시뮬레이션 코어 안에서 60 Hz tick 단위로 계산되고,
같은 런타임·같은 빌드라면 같은 명령에서 같은 위치가 나온다(코어 Rule 10). 런타임이 다른 온라인
클라이언트는 서버 값을 따른다. 이 GDD는 이동 입력과 방향, tick당 이동 규칙(이동량·최소 간격·장외·
경사·낙하), 이동 소비량 보고, 아이템·연습 연동, 그리고 이동 중 공개되는 정보를 정한다.

## Player Fantasy (플레이어 판타지)

"무거운 쇳덩이를 몰아 각을 만든다." 크레이터 벽을 기어오를지(이동량 세 배), 돌아갈지, 그냥 그
자리에서 쏠지를 정하는 맛. 절벽에서 몸을 던지면 아프고, 가장자리에서 한 발 더 가면 끝이다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**입력과 명령**

1. **언제 움직일 수 있나.** 내 턴의 `Aiming` 상태에서만(Aiming 상태표의 `Moving`). 상대 턴, 충전 중,
   발사 후에는 움직일 수 없다. 이동과 발사는 한 턴에 둘 다 할 수 있고, 이동을 여러 번 끊어 해도 된다
   (이동량 합계 안에서). 충전은 `MoveInput(Stop)` 뒤에만 시작한다(Aiming Rule 6).
2. **방향 (사용자 결정 2026-11-23: 키를 누를 때 고정).** 방향키(모바일 D-pad)의 위·아래·좌·우는 **키 조합이
   바뀐 순간의** 카메라 기준 앞·뒤·왼쪽·오른쪽이다. 키를 누르고 있는 동안 카메라를 돌리거나 시점을 바꿔도
   방향은 바뀌지 않는다(가장자리에서 시점을 바꾸다 스스로 떨어지는 사고 방지). 계산(클라이언트, 코어 밖):
   - `yaw` = 카메라 앞 방향을 X–Z 평면에 투영한 방위(0° = +X, 90° = +Z). 투영 길이가 0.001보다 작으면(위에서
     내려다보는 Y 시점) 화면 위쪽 방향을 투영해 쓰고, 그것도 0이면 마지막 유효 `yaw`를 쓴다.
   - `dirDeg = (roundHalfUp(yaw) + keyOffset) mod 360` — ↑ 0, ← +90, ↓ 180, → 270, 대각선은 두 방향의 가운데(±45).
     359.5° 이상은 0으로 감긴다.
   - ←와 →(또는 ↑와 ↓)를 함께 누르면 그 축은 상쇄된다; 남는 방향이 없으면 `Stop`.
3. **이동 명령.** 클라이언트는 키 조합이 바뀔 때 `MoveInput(participant, turnTick, dirDeg (0–359) | Stop)`을
   보낸다(코어 Rule 4 그대로; 360 이상은 `ValueOutOfRange`, tick 규칙은 코어 Rule 4a). 시뮬레이션은 `turnTick`부터
   다음 `MoveInput`까지 매 tick Rule 5로 탱크를 움직인다. 서버가 권위를 가진다. 클라이언트는 같은 계산으로
   즉시 예측해 보여 주지만, 장외·낙하·턴 종료 연출은 권위 이벤트를 받은 뒤에만 보여 준다. 턴 도중 보정 주기와
   보간은 Network Turn Sync가 정한다(PROVISIONAL).
4. **조준과 독립.** 이동해도 포신의 방위·각도(월드 기준)는 그대로다. 차체는 이동 방향을 향해 돈다(연출).

**이동 규칙 (매 tick)**

5. **한 tick의 이동.** 이동 중인 탱크는 매 tick 입력 방향으로 나아가려 한다. 판정 순서(2026-11-23 축소 확인으로 고정):
   ① **한 걸음:** `pending = rem + speedMmPerS`, `stepMm = floor(pending / 60)`(F1). `target = pos + (cos dir, 0, sin dir) × stepMm / 1000`(`DetMath`).
   ② **장외 (c)**: `target`이 `OffStage`(높이맵 영역 밖 또는 구멍 위 — Destructible Terrain Rule 4a)이면 탱크를 `target`(x, z,
      높이는 유지)으로 옮기고 `usedMm += stepMm`(배율 1, 남은 이동량보다 크면 남은 양만큼), 이동이 즉시 끝나며 탱크는
      **떨어져 탈락**한다. 체력 손실과 탈락은 Finalize의 Damage Rule 8(d)에서만 처리한다(Rule 8).
   ③ **경사 (d) (사용자 결정 2026-11-23: 비용 단계제)**: 오르막 기울기 `s = (H(target) − H(pos)) / (stepMm / 1000)`로 배율을
      정한다 — `s ≤ tan(CLIMB_EASY_DEG 40°)`이면 `mult` = 1; `tan 40° < s ≤ tan(CLIMB_MAX_DEG 85°)`이면 `mult = CLIMB_STEEP_MULT`(3)
      (이동량과 딜레이 모두 세 배); `s > tan 85°`이면 그 tick은 움직이지 않는다(`rem` 그대로). 내리막과 평지는 1. 점프 팩(Items)을
      쓴 턴에는 이 검사를 건너뛴다(`mult` = 1, 막힘 없음). **배율은 이 한 걸음 전체로 한 번만 정하고, ④에서 줄여도 다시 정하지 않는다.**
   ④ **이동량 (a)**: `budgetLeftMm = moveBudgetMm − usedMm`. `stepMm × mult`가 남은 양보다 크면 `stepMm = floor(budgetLeftMm / mult)`로
      줄이고 `target`을 다시 계산한다; 0이면 이동이 끝난다. `moveBudgetMm`은 기체 등급 값(F1), 부스터를 쓴 뒤에는 그 두 배(Items —
      쓴 tick부터, 이미 쓴 양은 그대로). 연습의 이동 무제한(Practice Mode Rule 12(f))이면 이 검사를 건너뛴다(턴 tick 상한은 유지).
   ⑤ **최소 간격 (b)**: `target`과 살아 있는 다른 탱크(연습의 `Inactive` 표적 제외 — Practice Mode Rule 10)의 수평 거리 제곱이
      `MIN_TANK_GAP`(10 m)²보다 작고 **지금 거리 제곱보다도 작으면** 그 tick은 움직이지 않는다(`rem` 그대로; double 제곱 거리,
      Match Setup Rule 8과 같은 방식). 이미 10 m 안에 있어도 멀어지는 이동은 항상 된다.
   ⑥ **실행 (e)**: x, z를 `target`으로 옮기고 y를 지면 `H(x, z)`에 맞춘다. `usedMm += stepMm × mult`, `rem = pending − stepMm × 60`.
      내리막 기울기가 `tan(CLIFF_SLOPE_DEG 60°)`를 넘으면 그 tick은 **가파른 하강**이다(Rule 7).
   `rem`·`usedMm`·낙하 구간은 턴 시작과 연습의 `TurnRestart`(Practice Mode Rule 7)에서 0·비움으로 되돌린다.
6. **이동 소비량.** 이번 턴 `MoveInput` 이동의 소비량 `usedMm`(경사 배율 포함)을 `moveMm`으로 Turn Delay Economy에
   보고한다(이동 비용은 Turn Delay F1). 막혀서 못 움직인 tick은 0이다. 텔레포트·위치 교환·밀림·낙하는 들어가지
   않는다(Turn Delay Rule 3); 위치 교환(`UseItem`) 뒤에도 남은 이동량은 그대로 쓸 수 있다(텔레포트는 `Fire`라 그 뒤에는 이동하지 않는다). `moveMm`은 코어 F6의
   "distance moved this turn" 상태 값이다.
7. **낙하 구간 (사용자 결정 2026-11-23).** 가파른 하강 tick이 이어지는 동안을 **낙하 구간** 하나로 본다. 구간은 첫
   가파른 하강 tick에서 시작하고(시작 높이 = 그 tick 전의 지면 높이), **실제로 움직인 가파르지 않은 tick**, 장외, 턴 끝,
   위치 교환 `UseItem`에서만 끝난다(끝 높이 = 마지막 가파른 tick 뒤의 지면 높이). `Stop`·막힌 tick·이동량 소진은 구간을
   잠시 멈출 뿐 닫지 않는다 — 명령을 잘게 끊어 낙하를 쪼개는 회피를 막는다. 구간이 끝날 때 `dropMm = roundHalfUp((시작 높이 −
   끝 높이) × 1000)`으로 낙하 기록 하나를 남긴다(F3). 피해는 Destructible Terrain F3(2 m 이하 무피해)으로 계산하고
   그 턴 `Finalize`의 낙하 단계에서 `Fall`(귀속: 본인, Self)로 적용된다(Damage Rule 8(e)). 기록의 tick은 **구간 시작 tick**이고, 그 tick의
   앵커·점프 팩 효과를 저장한다(둘 다 낙하 피해 0 — Items; 나중에 쓴 아이템은 소급하지 않음 — Damage Rule 8(e)). 낙하 뒤에도 이동량이
   남으면 계속 움직일 수 있다. 구간 판정은 기울기만 보므로 절벽 낙하는 기체 속도와 거의 무관하다(출발 위치에 따라 경계 tick이 일부만 가파르면 몇 % 적게 잡힐 수 있다 — 크레이터 벽에서는 방향·기체에 따라 차이가 더 크다).
8. **장외 탈락.** Rule 5(c)가 일어나면 탱크는 떨어지는 연출 후 즉시 턴이 끝나고(발사 없음), 비용은 이동 비용과
   (썼다면) 아이템 추가분만 붙는다(행동 비용 0 — Turn Delay Rule 3). `Finalize`에서 `RingOut`(귀속: 본인)으로 탈락
   처리한다(Damage 8(d)). 남은 체력과 무관하다. 연습 매치에서는 연습 규칙대로 돌아온다(Practice Mode).
9. **구덩이.** 크레이터 벽은 대부분 40–85°라 이동량 세 배로 기어 나올 수 있다(영구히 갇히지 않는다). 85°를 넘는
   벽만 막히므로, 깊은 구덩이는 "빠져나오느라 한 턴을 쓰는" 대가가 된다 — 구덩이에 빠뜨리기는 여전히 전략이다
   (예: 직진 탈출 소비량은 R 7 약 11–13 m(모든 등급 한 턴), R 12 약 20–22 m(경량 한 턴, 표준은 방향에 따라 한두 턴, 중량 두 턴)).
10. **필드와 무관.** 토네이도·증폭 영역은 탱크에 영향을 주지 않는다(Field Effects). 바람도 탱크를 밀지 않는다.
11. **가장자리 계약.** 스테이지 가장자리의 턱(예: MVP 경기장 서쪽 끝 4 m의 1 m 턱 — Arena & Level Rule 10)은
    속도 둔턱이지 벽이 아니다: 85°를 넘지 않게 만들고(경기장 검증), 주행으로 장외에 나가는 것은 어디서나 가능하다.

**기체 등급별 값** (Character & Weapon Archetypes Rule 4)

| 등급 | `moveBudgetMm` | `speedMmPerS` | 다 쓰는 데 (평지) |
|---|---|---|---|
| 경량 | 24,000 | 10,000 | 144 tick |
| 표준 | 20,000 | 8,000 | 150 tick |
| 중량 | 16,000 | 6,000 | 160 tick |

속도는 체감과 턴 시간 소모만 다르다(판정은 속도와 무관 — Rule 7).

**정보 공개**

12. 이동 중 위치는 실시간으로 모두에게 보인다(위치 = Public, Information Visibility). 남은 이동량은 Team,
    이동 비용·예상 증가분은 Self(Turn Delay Rules 11–12).
13. **경고.** 다음을 내 화면에 띄운다. 경고만 하고 막지는 않는다(사용자 결정: 떨어지면 무조건 탈락).
    - **장외:** 탱크 중심에서 `OffStage`(경계 `min(128 − |x|, 128 − |z|)`, 그리고 구멍 칸)까지 수평 거리가
      `EDGE_WARN_M`(5 m) 이하이면 가장자리 붉은 표시와 진동.
    - **낙하 예상:** 이동 방향의 다음 tick이 가파른 하강이면 낙하 아이콘.
    - **가파른 오르막:** `mult` = 3인 tick에는 이동량 바가 빠르게 줄고 경사 아이콘; 85° 초과로 막히면 짧은 진동.

### States and Transitions (상태와 전이)

시뮬레이션이 들고 있는 이동 상태는 `{활성 입력(dirDeg | Stop), usedMm, 나머지 rem, 낙하 구간(시작 높이·시작 tick·그 tick의 효과)}`
뿐이다. `usedMm`은 코어 F6의 "distance moved this turn" 칸이고, 나머지는 턴 중에만 있는 값이라 턴 경계의 정규 바이트에는 들어가지 않는다(코어 Rule 3). 아래 상태는 그 값에서 파생된다. `Blocked`는 연출 상태이며 매 tick 다시 판정한다.

| 상태 | 들어오는 조건 | 나가는 곳 | Aiming 상태 |
|---|---|---|---|
| `Idle` | 턴 시작, `Stop`, 이동량 소진 | `Driving`(MoveInput 방향), 턴 종료(발사·턴 넘기기·`Timeout`) | `Aiming` |
| `Driving` | MoveInput 방향 | `Idle`(`Stop`·이동량 소진), `Falling`(가파른 하강 tick), 턴 종료(장외·`Timeout`) | `Moving` |
| `Falling` | 낙하 구간 진행 중 | `Driving`(구간 끝 — 기록), `Idle`(`Stop`·이동량 소진 — 기록), 턴 종료(장외·`Timeout` — 기록) | `Moving` |
| (`Blocked`, 연출) | 간격·85° 초과로 그 tick 0 이동 | 다음 tick 다시 판정 | `Moving` |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `MoveInput`(Rule 4), 이동 진행과 턴 종료(Rule 4a), 결정성 단위(Rule 10), 위치 양자화(F5), 이동 상태 `MatchState`(F6) |
| Input | 방향키·D-pad, 키 조합 변경 시 전송 |
| Camera System | 방향 기준(키를 누른 순간의 카메라 yaw, 탑뷰는 화면 위쪽) |
| Destructible Terrain | `H(x, z)`, 장외(Rule 4a), 낙하 피해 공식(F3) |
| Damage, Health & Elimination | `Fall`·`RingOut` 이벤트, Finalize 단계 8(d)·(e), 낙하 기록의 앵커·점프 팩 효과 |
| Turn Delay Economy | `moveMm`(경사 배율 포함 소비량) 보고 |
| Character & Weapon Archetypes | 기체 등급 → 이동량·속도 |
| Items | 부스터(이동량 ×2), 점프 팩(경사 검사 건너뜀, 낙하 피해 0), 앵커(낙하 피해 0), 텔레포트·위치 교환(이동량에 안 들어감) |
| Practice Mode | 이동 무제한(Rule 12(f)), `Inactive` 표적은 간격 검사 제외, 장외 시 복귀 |
| Aiming | 이동 중 충전 불가, `Stop` 먼저, 포신 방향 유지 |
| Information Visibility | 위치 Public, 남은 이동량 Team |
| Contextual HUD | 남은 이동량 바, 장외·낙하·경사 경고 |
| Arena & Level | 가장자리 턱 ≤ 85°(Rule 11) |
| CPU AI | 같은 `MoveInput`으로 이동, 경사 비용으로 탈출 경로 |

## Formulas (공식)

The move_step formula is defined as:

`pending = rem + speedMmPerS`, `stepMm = floor(pending / 60)`; 움직인 tick에 `rem = pending − stepMm × 60`(0–59), 막힌 tick에는 `rem` 그대로; Rule 5 ④로 남은 이동량에 맞춰 자른다. `target = pos + (cos dir, 0, sin dir) × stepMm / 1000`(`DetMath`).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| speedMmPerS | int32 | 6,000 / 8,000 / 10,000 | data file (기체 등급) | 이동 속도 |
| rem | int32 | 0–59 | state | 1/60 mm 나머지(턴 시작·`TurnRestart`에 0) |
| stepMm | int32 | 0–167 | calculated | tick당 수평 이동(표준 133·134 반복, 중량 100, 경량 166·167) |
| dir | int32 (°) | 0–359 | MoveInput | 이동 방향 |
| moveBudgetMm | int32 | 16,000–48,000 | data file (등급, 부스터 ×2) | 이동량 |
| usedMm | int32 | 0–48,000(연습 무제한 제외 — 그때도 `TurnRestart`마다 0으로 되돌아가 최대 36,000 tick × 167 × 3 ≈ 1.8 × 10⁷) | state | 소비량(경사 배율 포함) = `moveMm` |

위치는 해시 시 1 mm로 양자화(코어 F5).
**Output Range:** 평지에서 표준 20,000 mm를 정확히 150 tick(2.5초)에, 중량 16,000 mm를 160 tick(2.67초)에, 경량 24,000 mm를 144 tick(2.4초)에 다 쓴다. `rem`은 0–59라 넘치지 않는다.
**Example:** 표준, dir 90°, (0, 5, 0) → 한 tick 뒤 (0, H, 0.133), `usedMm` 133.

The climb_cost formula is defined as:

`s = (H(target) − H(pos)) / (stepMm / 1000)`; `mult = 1 (s ≤ tan 40° = 0.839) / 3 (s ≤ tan 85° = 11.43) / 막힘`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| CLIMB_EASY_DEG | float32 (°) | 40 | data file | 이 기울기까지 배율 1 |
| CLIMB_MAX_DEG | float32 (°) | 85 | data file | 이 기울기를 넘으면 막힘 |
| CLIMB_STEEP_MULT | int32 | 3 | data file | 가파른 오르막의 이동량·딜레이 배율 |

**Output Range:** 평지·완만한 오르막은 이동 1 m = 소비 1 m, 40–85° 오르막은 1 m = 3 m, 85° 초과(셀당 11.43 m 넘게 오르는 벽)는 못 오른다.
**Example:** 셀당 70 cm 오르막(35°) 10 m → 10,000 mm 소비; 셀당 100 cm(45°) 3 m → 9,000 mm 소비; 셀당 12 m 벽 → 막힘.

The cliff_fall formula is defined as:

가파른 하강 tick: `(H(pos) − H(target)) / (stepMm / 1000) > tan(CLIFF_SLOPE_DEG 60°) = 1.732`. 낙하 구간이 끝나면 `dropMm = roundHalfUp((시작 높이 − 끝 높이) × 1000)`, 피해 = Destructible Terrain F3(정수 mm 식). 기록은 구간 시작 tick의 앵커·점프 팩 효과를 함께 저장한다(Damage Rule 8(e)).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| CLIFF_SLOPE_DEG | float32 (°) | 60 | data file | 이보다 가파른 내리막이 낙하 |
| dropMm | int32 (mm) | 0– | calculated | 구간 전체 낙하 높이 |

**Output Range:** 2 m 이하 구간은 무피해. 1:1에서 7 m 절벽 구간 → 250 피해. 크레이터 안으로 몰고 들어가면 벽의 60° 넘는 부분만큼 떨어진다(1:1 R 7은 방향·기체에 따라 약 20–115).
**Example:** 1:1, 한 셀에서 7 m 내려가는 절벽 → 7.000 m 한 구간 → (7 − 2) × 50 = 250, Finalize에서 `Fall`(Self).

## Edge Cases (예외 상황)

- **이동 중 턴 시간 종료**: 그 tick에서 멈추고 시간초과 처리(이동 비용 + 50, Turn Delay). 진행 중이던 낙하 구간은 그 자리에서 기록된다.
- **다른 탱크 10 m 안으로 가는 방향**: 그 방향으로는 막히고, 옆이나 뒤로 멀어지는 입력은 된다. 충격파 등으로 이미 10 m 안에 있으면 멀어지는 쪽으로만 움직인다.
- **절벽 낙하로 체력 0이 될 피해**: Finalize에서 적용되어 탈락. 그 턴의 사격은 정상 처리된다(사격이 먼저 정산되고 낙하 피해가 뒤 — Damage 단계 8 (a) 다음 (e)).
- **장외로 떨어진 탱크가 그 턴의 마지막 아군**: Finalize의 승리 판정에서 상대 팀 승리(또는 동시 전멸이면 무승부).
- **크레이터 안에서 출발**: 40–85° 벽은 이동량 세 배로 오른다; 85° 넘는 벽만 돌아가야 한다.
- **가파른 오르막에서 이동량이 거의 다 됨**: 남은 이동량을 3으로 나눈 만큼만 나아가고 멈춘다(Rule 5(a)).
- **장외 경계 정확히 위**: `|x|` 또는 `|z|`가 128 m 이상이면 `OffStage`(Destructible Terrain Rule 4a) — 경계 위는 장외다.
- **서버와 클라이언트 위치가 다름**(다른 런타임): 서버 값으로 보정(부드럽게 보간하는 것은 연출).
- **이동만 하고 발사 안 함**: 턴 넘기기 또는 시간초과로 끝낸다.
- **키를 누른 채 카메라 회전**: 방향은 그대로다(Rule 2). 손을 뗐다 다시 누르면 새 카메라 기준.
- **부스터를 이동량 소진 뒤에 씀**: 이동량이 두 배로 늘어 남은 만큼 다시 움직일 수 있다.
- **점프 팩 + 85° 넘는 벽**: 오른다(경사 검사 건너뜀). 그 턴의 낙하 구간은 피해 0.

## Dependencies (의존성)

**상위 (Upstream):**
- Deterministic Simulation Core, Input, Camera System, Match Setup & Roster, Turn Delay Economy, Destructible Terrain, Items.

**하위 (Downstream):**
- CPU AI(이동 계획), Contextual HUD, Camera System(탱크 시점 추적), Network Turn Sync(`MoveInput` 전송, 턴 중 보정), Hit Feel & VFX(낙하·장외 연출).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-23 반영):**
- Turn Delay Economy Rule 3·F1: `moveMm`은 경사 배율을 포함한 소비량(범위 그대로).
- Items 점프 팩: "경사 검사 건너뜀(배율 1, 막힘 없음)".
- CPU AI Rule 10: 구덩이 탈출은 경사 비용으로 계산(갇힘은 85° 초과 벽만).
- Arena & Level: 가장자리 턱 ≤ 85°.
- Registry: `climb_easy_deg` 40(이전 `max_climb_deg`), `climb_max_deg` 85, `climb_steep_mult` 3, `cliff_slope_deg` 60(이전 `cliff_drop_m`), `edge_warn_m` 5.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `CLIMB_EASY_DEG` | 40° | 30–45 | 비용 없이 오르는 경사 |
| `CLIMB_STEEP_MULT` | 3 | 2–4 | 크레이터 탈출의 대가 |
| `CLIMB_MAX_DEG` | 85° | 75–89 | 못 오르는 벽 |
| `CLIFF_SLOPE_DEG` | 60° | 55–75 | 몰고 내려갈 때 낙하로 보는 경사(낮을수록 크레이터 진입이 아프다) |
| `MIN_TANK_GAP` | 10 m | 6–12 | 탱크끼리 붙을 수 있는 거리 |
| `EDGE_WARN_M` | 5 m | 3–8 | 장외 경고 거리 |

**지표:** 등급별 평균 이동 m/턴, 크레이터 탈출에 쓴 턴 수, 스스로 장외 비율.

## Visual/Audio Requirements (시각/청각 요구사항)

- 무한궤도 먼지·엔진음, 등급별로 다른 소리(경량 고음, 중량 저음). 가파른 오르막에서는 엔진이 힘겨운 소리.
- 낙하: 착지 충격·먼지. 장외: 떨어지는 탱크를 카메라가 잠깐 따라간다.

## UI Requirements (UI 요구사항)

- 남은 이동량 바(m), 이동 중 실시간 감소(가파른 오르막에서는 세 배 속도로).
- 장외 경고(가장자리·구멍 5 m), 낙하 예상 아이콘, 경사 아이콘, 막힘 진동.

## Game Feel (게임 감각)

- 탱크는 묵직해야 한다(Hit Feel 컨셉과 같은 결): 출발·정지에 짧은 가감속 연출. 시뮬레이션 속도는 일정, 연출만 부드럽게.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 4a, 10, F5, F6
- `design/gdd/destructible-terrain.md` — Rules 3, 4a, F3
- `design/gdd/damage-health-elimination.md` — Rule 8
- `design/gdd/turn-delay-economy.md` — Rule 3, F1
- `design/gdd/character-weapon-archetypes.md` — Rule 4
- `design/gdd/aiming.md` — Rule 6, 상태표
- `design/gdd/items.md` — 부스터·점프 팩·앵커·텔레포트·위치 교환
- `design/gdd/practice-mode.md` — Rules 10, 12
- `design/gdd/information-visibility.md` — 위치·이동량 공개
- `design/gdd/input.md`, `design/gdd/camera.md` — 방향 입력
- `design/gdd/field-effects.md` — 탱크 무관
- `design/gdd/arena-level.md` — Rule 10

## Acceptance Criteria (인수 기준)

테스트는 코어 Test fixtures(평지 테스트 아레나, `TestState`)로 한다.

**Rules 1–4**
- **GIVEN** 카메라 yaw 90°(+Z), **WHEN** ↑ 입력, **THEN** `MoveInput.dirDeg` 90; yaw 89.5° → 90; yaw 359.6°에서 ↑ → 0. **GIVEN** 탑뷰(Y 시점), **THEN** 화면 위쪽 방향 기준.
- **GIVEN** ↑를 누른 채 카메라를 90° 돌림, **THEN** 새 `MoveInput`이 보내지지 않고 방향이 그대로다; ↑를 뗐다 누르면 새 방향.
- **GIVEN** ← 와 → 를 함께 누름, **THEN** `Stop`.
- **GIVEN** 같은 `MoveInput` 열, **WHEN** 같은 빌드에서 100번 실행·같은 로그 재생, **THEN** `moveMm`과 1 mm 양자화 위치가 같다; 하나의 Web 빌드는 Chrome·Firefox에서 같다.
- **GIVEN** 이동 후, **THEN** 포신 방위·각도가 이동 전과 같다.

**Rules 5–6 / move_step**
- **GIVEN** 표준 기체 평지, **WHEN** 한 방향 입력을 계속, **THEN** tick 150에서 멈추고 `moveMm` = 20,000, 이동 거리 20.000 m(±1 mm). 중량은 tick 160에서 16,000, 경량은 tick 144에서 24,000.
- **GIVEN** 표준 기체가 5 m, 7 m, 8 m로 세 번 끊어 이동, **THEN** 합 20,000에서 멈춘다(마지막 구간은 8 m가 다 안 됨).
- **GIVEN** 경량 기체가 부스터를 쓰고 평지 이동, **THEN** `moveMm` = 48,000에서 멈춘다; 부스터를 이동량 소진 뒤에 쓰면 24,000을 더 움직인다.
- **GIVEN** 다른 탱크까지 10.5 m, 표준, 그쪽으로 이동, **THEN** 3 tick 뒤 10.100 m에서 멈추고(`moveMm` 400) 다음 tick은 0 mm. **GIVEN** 8 m에서 반대 방향, **THEN** 움직인다.
- **GIVEN** 연습 `Inactive` 표적이 5 m 앞, **THEN** 간격 검사에 걸리지 않는다.
- **GIVEN** 연습 이동 무제한, **THEN** 20 m 뒤에도 계속 움직이고 `TurnRestart`를 넘어서도 움직인다(`rem`·`usedMm`은 그때 0).
- **GIVEN** 7 m 절벽 위에서 2 tick마다 `Stop`과 `MoveInput`을 번갈아 보냄, **THEN** 낙하 구간은 하나로 이어져 피해 250이다.
- **GIVEN** 남은 이동량 100 mm, 한 걸음 133 mm로는 배율 1인 경사 끝, **THEN** 100 mm만 움직이고 `usedMm` += 100(배율을 다시 정하지 않음).

**Rule 5(d) / climb_cost**
- **GIVEN** +X 방향 오르막 fixture(셀당 70 cm = 35°), dir 0°로 10 m, **THEN** `moveMm` 10,000. **GIVEN** 중량 기체, 셀당 100 cm(45°), 3 m, **THEN** 9,000. **GIVEN** 벽 밑 꼭짓점에서 출발, 셀당 12 m 벽, **THEN** 막힘(0 mm). **GIVEN** 점프 팩, 셀당 12 m 벽, **THEN** 오르고 배율 1.
- **GIVEN** 1:1, 평지 22 m에 R 7 크레이터(Destructible Terrain F2) 중심의 표준 탱크, **WHEN** 한 방향으로 직진, **THEN** 한 턴 안에 크레이터 밖으로 나온다.

**Rule 7 / cliff_fall**
- **GIVEN** 1:1, 한 꼭짓점 줄에서 7 m 내려가는 절벽 fixture, dir 0°, 절벽 위 꼭짓점에서 정수 5.000 m 뒤에서 출발, **WHEN** 표준·중량·경량 각각 몰고 내려감, **THEN** 모두 낙하 구간 하나(`dropMm` 7,000)와 그 턴 Finalize의 본인 귀속 `Fall` 250이 나온다; 1.5 m 턱은 피해 0.
- **GIVEN** 점프 팩을 쓴 뒤 7 m 절벽, **THEN** 낙하 기록의 점프 팩 효과가 켜져 피해 0; 절벽을 내려간 뒤 점프 팩을 쓰면 피해 250 그대로.

**Rule 8**
- **GIVEN** 체력 2,500인 탱크, **WHEN** 스테이지 밖으로 이동, **THEN** 즉시 턴이 끝나고 Finalize에서 `RingOut`으로 탈락, 딜레이는 이동 비용만(아이템 추가분 별도).
- **GIVEN** 이동 7 m 뒤 tick 1,800, **THEN** `Timeout`, 비용 7 + 50.

**Rule 13**
- **GIVEN** 가장자리 4 m(또는 구멍 칸까지 4 m), **THEN** 경고가 보이고 이동은 막히지 않는다; 5.0 m이면 경고, 5.1 m이면 없음.

## Open Questions (미해결 질문)

- **경사 배율 3과 85° 상한** — 첫 제안값. 크레이터 탈출 턴 수 지표로 조정(Arena & Level과 함께).
- ~~오르막 속도 감소~~ → 결정(2026-11-23): 속도는 그대로, 가파른 오르막은 이동량 배율로 대가를 낸다.
- **장외 실수 방지 옵션**(설정에서 "가장자리 정지") — 사용자 결정은 "무조건 탈락"이므로 MVP에는 없음.
- **미끄러짐(벽을 따라 비껴 가기)** — MVP에는 없음(막힌 tick은 0 이동). 막히는 경우가 85° 초과와 최소 간격뿐이라 필요성이 낮다.
