# CPU AI

> **상태 (Status)**: In Review (first review 2026-11-25: NEEDS REVISION — revised 2026-11-25, reduced-scope check pending)
> **작성 (Author)**: user + Claude (ai-programmer review)
> **최종 수정 (Last Updated)**: 2026-11-25
> **최종 검증 (Last Verified)**: 2026-11-25
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 4 (Readable Chaos), Pillar 5 (Comeback Window)

## Summary (요약)

CPU는 사람과 같은 규칙으로 움직이고, 쏘고, 막는다. **난이도는 랭크 티어와 1:1**(사용자 결정
2026-11-12)이며, 티어가 오를수록 **착탄 오차(m)** 가 줄고(최저 9 m → 최고 2 m, 사용자 결정 2026-11-25),
바람·필드를 더 정확히 읽고, 직전 빗나감을 더 잘 고치고, 방어 판정 확률이 오른다. **탐색량은 모든 티어가 같다**
(사용자 결정 2026-11-25) — 실수는 "덜 읽어서"이지 "덜 찾아서"가 아니다. **모든 티어의 CPU가 이동한다**(2026-11-12).
CPU는 자기 `ViewFor`(공개 정보 + 자기 팀 정보)만 보고 판단하며, 모든 무작위는 CPU 전용 비공개 난수 스트림에서
나온다. 판단은 (`ViewFor`, 스트림 상태, 티어 데이터)의 순수 함수라 같은 시드면 같은 런타임·빌드에서 기기 속도와 상관없이 같은 명령이 나온다(코어 Rule 10).

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Deterministic Simulation Core, Ballistics, Field Effects, Turn Delay Economy, Character & Weapon Archetypes, Information Visibility, Tank Movement, Aiming`

## Overview (개요)

MVP는 AI 대전이 먼저다(컨셉 결정). 그래서 CPU가 "사람처럼 실수하지만 공정한 상대"여야 한다.
CPU는 시뮬레이션 코어의 **시험 사격(trial mode)** 과 **이동 예측**으로 후보를 실제와 같은 코드로 굴려 보고
가장 좋은 조준을 고른 뒤, 티어만큼 착탄 오차를 섞어 쏜다. 온라인에서는 빈자리를 매치의 랭크 티어에 맞는 CPU로
채우므로(Matchmaking), CPU 티어 목록은 랭크 티어 목록을 그대로 따른다. 랭크 티어 수와 이름은 Ranking GDD(Alpha)가
정하므로, 이 GDD는 **티어 수 T에 대해 보간되는 매개변수**로 CPU를 정의하고, MVP에서는 임시로 T = 8을 쓴다.
CPU의 착탄 오차 척도는 Character & Weapon Archetypes의 무기 예산 도구(σ 2 / 4 / 7 m)와 같다 — CPU 티어가 곧 무기
밸런스의 기준 사수다.

## Player Fantasy (플레이어 판타지)

"읽히는 상대, 넘을 수 있는 벽." 낮은 티어 CPU는 바람에 흘린 탄을 다음 턴에 조금 고쳐 오는 초보처럼, 높은 티어는
바람까지 읽고 두 발 안에 맞춰 오는 고수처럼 보인다. 그래도 최고 티어도 숙련된 사람 수준(착탄 σ 2 m)이라, 잘 막고
잘 읽는 사람은 이길 수 있다. 숨거나 바짝 붙는 꼼수로는 이길 수 없다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**공정성**

1. **보는 것.** CPU는 자기 `ViewFor`만 쓴다(Information Visibility Rule 7). 적의 파워·딜레이·미리 준비 값은 모른다.
   적 게이지는 공개 이벤트로 계산한 값만 쓴다(Special Gauge Rule 11 — F3의 `gaugeEst`). CPU AI 어셈블리는 `MatchState`를
   참조할 수 없다(코어 AC, 컴파일 검사). 시험 사격·이동 예측용 상태는 자기 뷰에서 다시 만들고, 모르는 적 값은 중립
   기본값(게이지 0, 딜레이 0)으로 채운다(코어 Rule 11).
2. **같은 명령.** CPU는 사람과 같은 명령(`MoveInput`, `Fire`(`itemSlot` 포함), `UseItem`, `SkipTurn`)만 낸다(코어 Rule 4).
   특혜 없음: 같은 이동량·비용·턴 시간·파워 범위(사람도 누른 시간으로 0.1 단위 모든 파워에 닿는다 — Aiming F1).
3. **무작위.** 모든 무작위는 그 CPU의 비공개 스트림(코어 Rule 9 — `MatchState` 밖, CPU 컨트롤러가 보유)에서만 뽑는다.
   매치 스트림은 건드리지 않는다. **뽑기는 턴 시작에 고정 개수를 고정 순서로 미리 한다**(쓰지 않아도 뽑는다 — 넘기기·아이템 없음 포함):

   | 순서 | 용도 | 개수 |
   |---|---|---|
   | (1) | 생각 시간 `thinkTicks = 60 + rand_range(91)` | 1 |
   | (2) | 대상 점수 무작위(F3) — 살아 있는 적 index 순 | 살아 있는 적 수 |
   | (3) | 이동 점수 무작위(F4) — 후보 순서대로(제외된 후보·점프 팩 후보 포함, 없는 후보 자리도 뽑음) | 41 |
   | (4) | 필드 지식 — 필드 슬롯 index 순 | 필드 슬롯 수 |
   | (5) | 무기 무작위 | 1 |
   | (6) | 아이템 무작위: 발동(`rand_range(10,000) < itemRandomBp`), 고르기(`rand_range(max(n, 1))`, n = 지금 쓸 수 있는 보유 아이템 수) | 2 |
   | (7) | 착탄 오차(F2b) | 2 |

   방어 등급은 `AwaitingDefense` 진입 때(Defense Timing Judgement Rule 7 — 비행당 1회, 대상 index 순). 같은 스트림이므로
   남의 턴에 뽑은 방어 등급이 다음 내 턴 값을 바꾼다(정상 — 결정적).
4. **어디서 계산하나.** 로컬 AI 대전은 그 기기, 온라인은 서버가 계산한다. 계산 결과는 명령으로 전달된다.
4a. **순수 함수와 시간.** 한 턴의 판단은 (`ViewFor`, 스트림 상태, 티어 데이터, 설정)만의 함수다(결정론 단위는 같은 런타임·빌드 — 코어 Rule 10;
   F2b의 ln·cos·sin과 atan2는 `DetMath`로 계산한다). 탐색은 **정해진 시험 수를
   항상 끝까지 돈다**(Rule 13) — 실제 시간·프레임률·기기 속도는 결과를 바꾸지 않는다. 계산은 프레임당 8 ms 이하로 나눠 하고
   (코어 F7), 계산이 끝날 때까지 명령을 보내지 않는다.
4b. **턴 tick 찍기 (코어 Rule 4a).** CPU 컨트롤러는 권위 루프 안에서 그 프레임의 `AdvanceTo`보다 먼저 실행된다. 계획은 턴 시작
   tick 기준 상대 tick으로 정한다: `moveStart = thinkTicks`, `moveStop = moveStart + 예측 이동 tick`(Rule 13a), `fireTick = 마지막 명령
   tick(앞선 명령이 없으면 `thinkTicks`) + AIM_TURN_TICKS(30) + chargeTicks`(`chargeTicks = ceil(heldMs × 60 / 1000)`, `heldMs` = Aiming F1의
   역산, 최대 143). `UseItem`은 그 단계의 tick에, `SkipTurn`은 `thinkTicks`에 찍는다. 모든 tick은 `W ≤ t ≤ CPU_FIRE_DEADLINE`(1,740 < 1,770)을
   지킨다 — 데이터 검증 `THINK_MAX_TICKS + 최대 이동 tick(부스터 포함) + AIM_TURN_TICKS + 143 ≤ 1,740`(기본 150 + 320 + 30 + 143 = 643)으로
   보장하고, 실행에서도 이동 예측을 `MOVE_TICK_MAX`(320)에서 끊는다(Rule 13a). **권위는 CPU 턴에서 다음 계획 tick을 그 명령이 제출되기 전에 지나치지 않는다**(계산이 늦으면 턴 시계가 그 tick에서 기다린다 —
   연출만 늦어지고 결과는 같다). 그래서 CPU는 `Timeout`·`TickBackwards`·`TickAboveMax`를 내지 않는다.
4c. **지속 상태 없음.** CPU 컨트롤러가 턴을 넘어 들고 있는 것은 스트림 상태뿐이다. 직전 빗나감(Rule 15a)·팀 목표(12b)·게이지
   추정은 매 턴 `ViewFor`와 공개 이벤트 기록에서 다시 계산한다(재동기화·연결 끊김 뒤 CPU 전환에도 같다).

**티어 (사용자 결정: 랭크 티어와 1:1)**

5. **티어 = 랭크 티어.** CPU 티어 `t`는 1…T(랭크 티어 수)이다. 로컬 AI 대전에서는 플레이어가 슬롯마다
   티어를 고르고(Match Setup Rule 13), 온라인은 매치의 랭크 티어가 그대로 CPU 티어가 된다.
6. **매개변수 보간 (F1).** `f = (t − 1)/(T − 1)`. 착탄 오차는 감마 곡선(위쪽 티어 차이를 줄이고 아래쪽을 벌림), 나머지는 선형.
   T가 바뀌어도 최저·최고 티어의 능력은 같고 사이만 촘촘해진다. 정수형은 round-half-up, 실수형은 0.01 단위.

   | 매개변수 | 타입 | 최저 티어 | 최고 티어 | 보간 | 뜻 |
   |---|---|---|---|---|---|
   | `σLand` | float (m) | 9.0 | 2.0 | 감마 `AIM_GAMMA` 1.5 | 착탄 오차 표준편차(사거리·좌우 각 축) |
   | `windKnowledge` | float | 0.20 | 1.00 | 선형 | 시험 사격에 넣는 바람 비율 |
   | `fieldKnowledgeBp` | int (bp) | 0 | 10,000 | 선형 | 이 확률로 토네이도·증폭을 시험 사격에 포함(슬롯마다) |
   | `correction` | float | 0.30 | 0.90 | 선형 | 직전 빗나감 보정 비율(Rule 15a) |
   | `pPerfect` | int (bp) | 500 | 4,500 | 선형 | 방어 PERFECT 확률 |
   | `pGreat` | int (bp) | 2,000 | 4,000 | 선형 | 방어 GREAT 확률 |
   | `tactics` | float | 0.00 | 1.00 | 선형 | 대상·무기·이동·아이템 판단의 영리함 |
   | `itemRandomBp` | int (bp) | 1,500 | 0 | 선형 | 조건 대신 아무 아이템이나 쓰는 확률(Rule 12h) |

   `coop = 0.3 + 0.7 × tactics`(Rule 12a). **최저 티어는 무기 예산 도구의 초보(σ 7 m)보다 약하다(의도 — 처음 하는 사람이 이길 수 있게).**

   **임시 T = 8 표**(Ranking 결정 전, 티어 1 = 최저; 3 m 안 착탄은 바람 0에서 `1 − exp(−4.5 / σLand²)`):

   | 티어 | σLand | 3 m 안 | windKnowledge | fieldKnowledgeBp | correction | pPerfect | pGreat | tactics | coop | itemRandomBp |
   |---|---|---|---|---|---|---|---|---|---|---|
   | 1 | 9.00 | 5% | 0.20 | 0 | 0.30 | 500 | 2,000 | 0.00 | 0.30 | 1,500 |
   | 2 | 7.55 | 8% | 0.31 | 1,429 | 0.39 | 1,071 | 2,286 | 0.14 | 0.40 | 1,286 |
   | 3 | 6.23 | 11% | 0.43 | 2,857 | 0.47 | 1,643 | 2,571 | 0.29 | 0.50 | 1,071 |
   | 4 | 5.02 | 16% | 0.54 | 4,286 | 0.56 | 2,214 | 2,857 | 0.43 | 0.60 | 857 |
   | 5 | 3.96 | 25% | 0.66 | 5,714 | 0.64 | 2,786 | 3,143 | 0.57 | 0.70 | 643 |
   | 6 | 3.07 | 38% | 0.77 | 7,143 | 0.73 | 3,357 | 3,429 | 0.71 | 0.80 | 429 |
   | 7 | 2.38 | 55% | 0.89 | 8,571 | 0.81 | 3,929 | 3,714 | 0.86 | 0.90 | 214 |
   | 8 | 2.00 | 68% | 1.00 | 10,000 | 0.90 | 4,500 | 4,000 | 1.00 | 1.00 | 0 |

   `tactics` 문턱 0.4 / 0.5 / 0.6은 T = 8에서 티어 4 / 5 / 6부터 적용된다.

**한 턴의 흐름**

7. **생각 시간(연출).** 생각 시간 `thinkTicks` = `THINK_MIN_TICKS + rand_range(THINK_MAX_TICKS − THINK_MIN_TICKS + 1)` = `60 + rand_range(91)`(1.0–2.5초) 동안 "조준 중"을 보여
   준다. 계산은 그 사이 프레임을 나눠 한다. 생각 시간은 **연출 하한**이다: 첫 명령 tick은 `thinkTicks`이고, 계산이 그보다 오래 걸리면
   Rule 4b에 따라 턴 시계가 기다린다.
8. **순서.** (a) 대상 고르기(F3) → (b) 이동형 아이템 판단(점프 팩·부스터 — Rule 12h) → (c) 이동 후보 평가와 선택(Rule 10, 이동 예측) →
   (d) 무기 고르기(Rule 11) → (e) 직전 빗나감 보정으로 목표점 정함(Rule 15a) → (f) 도착 위치에서 조준 탐색(Rule 13) → (g) 공격형 아이템·
   텔레포트 후보(Rule 12h) → (h) 착탄 오차 적용(Rule 16) → (i) 방어형 아이템 판단. **아이템은 턴당 하나**(Items Rule 4): (b)에서 골랐으면
   (g)·(i)는 건너뛴다. 명령: `UseItem`(b 또는 i) → `MoveInput`/Stop(c) → 포신 회전·충전 연출 → `Fire`(itemSlot = g의 선택). 넘기기(Rule 12)면 `SkipTurn`. 이동 실행 전에 도착점을 예측하므로
   조준은 이동 후 다시 계산하지 않는다(예측 = 실제, 코어 결정론).

**판단 (tactics로 영리해짐)**

9. **대상 (F3).** 살아 있는 적 중 F3 점수가 가장 높은 대상. 항목: 거리 가까움, 체력 낮음, 이번 사격으로 탈락 가능(주무기 직격 피해를
   한 사격 상한으로 자른 값 ≥ 체력), 맞히기 쉬움(사선이 트였는지), 위협(공개 이벤트로 계산한 게이지), 팀 목표(12b), 무작위.
   `tactics`가 낮으면 무작위·거리 비중이 크고, 높으면 마무리·위협 비중이 크다. 우선순위 조정은 Rule 12g.
10. **이동 (사용자 결정: 모든 티어 이동).** 매 턴 이동 후보: 제자리 + 8방향 × 남은 이동량(`usedMm` 기준)의 25 / 50 / 100% = 25개, 부스터를
    가졌으면 8방향 × 부스터 이동량 100% 8개를 더한다(33개, 부스터 판단 — Rule 12i). 점수가 같으면 후보 순서가 앞선 것(제자리가 처음).
    각 후보의 도착점·`usedMm`·낙하·장외를 **코어 이동 예측**(Rule 13a)으로 구하고, F4로 점수를 매긴 뒤 상위 `MOVE_TOP`(2)개를 거친 조준
    확인(Rule 13)으로 비교한다. 점수 항목은 F4에 모두 있다:
    - **안전(모든 티어 강제):** 스테이지 끝 `CPU_EDGE_MARGIN`(10 m) 안 도착, 예측에 낙하 피해·장외가 있는 후보는 제외.
    - **탈출:** 구덩이 안이면 예측 `usedMm`이 적은 쪽 가산(경사 ×3·85° 초과 막힘은 예측이 반영).
    - **각:** 대상과의 사선이 지형에 막혀 있으면 트이는 쪽 가산.
    - **간격:** 아군과 `max(15 m, 아군 무기 최대 폭발 반경 × 2)`보다 가까우면 감점(12d).
    - **비용:** 이동 비용(Turn Delay F1 `moveCost = rhu(usedMm × MOVE_COST_PER_KM, 10⁶)`) 감점(`tactics`가 높을수록 크게).
    - **살아 있는 느낌:** 낮은 티어는 제자리 아닌 후보에 `IDLE_MOVE_BONUS × (1 − tactics)` 가산 — 비용을 치르고 조금 움직인다.
11. **무기.** `gauge = 10,000`(Special Gauge Rule 9)이면 필살기("다른 무기 비교" 격자로 필살기를 확인; 그 최선 조준의 F2 벌점 몫이 `PEN_M × 0.5`를 넘으면 보류). 그 외에는 주·보조 중
    기대 점수(예상 피해 / 딜레이 비용, 조준 확인으로 계산)가 높은 쪽; `tactics`가 낮으면 무작위 비중(티어 1: 보조 35%, 선형으로 0%).
12. **넘기기와 사선 파기 (사용자 결정 2026-11-25).** 조준 탐색에서 선택한 대상에게 피해를 줄 조준이 없으면:
    (a) **사선 파기** 후보를 평가한다(선택한 대상 기준) — 내 포구와 대상 중심을 잇는 선 위 지형 표본 `LOS_SAMPLES`(16개) 중 가장 높이
    솟은 장애 지점을 착탄 목표로, 본 탐색 결과를 그 지점 기준 `miss`로 다시 매긴다. 최선 조준의 다시 매긴 `miss` ≤ `craterR / 2`이고, 그
    착탄으로 생길 크레이터(Destructible Terrain Rule 5의 바닥 깊이)를 적용하면 16개 표본이 모두 트이면 그 조준으로 쏜다.
    (b) 파기도 안 되면 `tactics` ≥ 0.5인 CPU는 `SkipTurn`(딜레이 20). 낮은 티어는 가장 가까운 조준으로 쏜다.
    (c) **연속 넘기기 상한** `SKIP_MAX`(2): 직전 두 내 턴이 모두 넘기기였으면 넘기지 않고 (a)의 최선 또는 가장 가까운 조준으로 쏜다.

**팀 협동 (사용자 결정 2026-11-12: 팀 대 팀이면 CPU도 협동)**

12a. **팀 정보로만 협동.** 같은 팀 CPU는 팀 뷰(아군의 게이지·미리 준비 조준 등 Team 정보 — 딜레이는 Self라 제외, Turn Delay Rule 11)를 공유하므로
     이것으로 협동한다. 적 정보는 여전히 공개 정보뿐이다. 협동 강도 `coop = 0.3 + 0.7 × tactics`.
12b. **집중 공격.** **팀 목표** = 직전 아군 사격(사람 포함)이 피해를 준 적 중 체력 비율이 가장 낮은 적(공개 이벤트 기록으로 계산). 대상 점수(F3)에
     `w_f × coop`(팀 목표면 1)를 더한다.
12c. **연계 마무리.** 다음 공개 턴 순서에서 곧 행동할 아군의 게이지가 가득 찼으면(Team 정보) 팀 목표를 먼저 깎아 둔다; 내가 그 적을 탈락시킬 수
     없으면 그 적 밑을 파는 조준(적 탱크 아래 지형 착탄)에 F2의 `DIG_BONUS`를 준다.
12d. **간격 유지.** F4의 간격 감점.
12e. **오폭 회피.** F2의 아군·자신 피해 교환 벌점에 `(1 + coop)`가 들어간다(별도 배율 없음).
12f. **역할 분담(2:2 이상).** 팀 CPU가 둘 이상이면 index 순으로: 첫 CPU는 팀 목표 공격, 다음 CPU는 팀 목표의 사선이 막혀 있으면 다른 적이나 사선 파기
     (Rule 12a)를 맡는다.
12g. **우선순위와 사람 아군 존중.** `tactics` ≥ 0.5에서 대상 결정의 우선순위: **확정 처치**(Rule 9의 탈락 가능 대상) > 사람 존중 > 팀 목표(그 아래 티어는 F3 점수만). 사람 존중(`tactics` ≥ 0.5):
     사람 아군이 미리 준비 중인 조준 방향(Team 정보)에 있는 적은, **그 사람이 다음 공개 턴 순서에서 이 CPU보다 먼저 행동할 때만** 그 사람에게 맡기고
     같은 점수대(차이 < 0.2)면 다른 적을 고른다.

**아이템 사용 (Items GDD)**

12h. **판단 시점과 비용.** 한 턴에 하나(Items Rule 4). 이동형(점프 팩·부스터)은 이동 전(Rule 8 b) — 12i 표의 이동형 행이 맞으면 그것을 쓰고 그
     턴의 다른 아이템은 없다. 아니면 조준 탐색 뒤 12i 표의 나머지 행을 위에서부터 보고 하나를 고른다: 공격형은 후보마다 정밀 재탐색(Rule 8 g —
     코어 trial이 그 아이템을 포함해 계산), **텔레포트는 사격 대신 쏘는 탄**(Items Rule 5, 주무기 탄도 — Ballistics Rule 12)이라 주무기 탐색 결과(본 탐색이
     주무기면 그것, 아니면 "다른 무기 비교" 격자)를 착지점 점수(구덩이 밖 가장 가까운 안전 지점까지 거리)로 다시 매겨 사격 가치와 비교, 방어형은 마지막(Rule 8 i). 아이템을 쓰면 턴 비용이 늘어나므로(Turn Delay Rule 4a: `itemExtra = rhu(max(turnCost, COST_MAIN)
     × itemBp)`) 기대 이득이 그 비용보다 클 때만 쓴다. 조건 판단 전에 `itemRandomBp` 확률(스트림 순서 6)로 **지금 쓸 수 있는** 보유 아이템 중 무작위
     하나를 쓴다(초보처럼; 쓸 수 없는 아이템은 후보에서 뺀다 — 1:1의 팀 수리 등).
12i. **조건 표** (`tactics` ≥ 0.4, 위에서부터 먼저 맞는 것 하나; 예상 피해는 한 사격 상한 `capEff` 적용 — Damage Rule 7a):

     | 상황 | 아이템 |
     |---|---|
     | `min(raw × 1.3, capEff) ≥ 대상 체력 > min(raw, capEff)`(마무리 가능) | 파워 업 |
     | 최선 조준 점수 ≤ 2 m(거의 직격) | 듀얼 샷 |
     | 폭발 반경 × 1.5 안에 적 둘 이상이 들어오는 조준 | 빅 붐 |
     | 대상과의 사선이 지형 속 경로 12 m 이하인 지형에 막혀 다른 조준이 나쁨 | 관통탄 |
     | 바람 ≥ 7이고 `windKnowledge` < 0.8 | 윈드 브레이커 |
     | 내 체력 ≤ 40%이고 다음 공개 턴 순서에 적이 먼저 | 실드(체력 ≤ 25%면 수리 키트 우선) |
     | 팀 체력 비율이 상대보다 15%p 이상 낮고 30 m 안 아군 ≥ 1 | 팀 수리 |
     | 가장자리 15 m 안 또는 충격파 원형 적이 있음 | 앵커 |
     | 적 사선이 열려 있고 내 앞이 평지(다음 적 사격 각을 막을 수 있음) | 흙벽 — `UseItem.azimuthTenths` = 가장 가까운 적을 향한 방위(벽이 그 사선을 가림); 그 턴의 조준 탐색은 벽이 쌓인 뒤의 지형으로 한다(흙벽은 `UseItem` 즉시 — Destructible Terrain Rule 4, 2026-12-02) |
     | (이동형) 구덩이 탈출에 한 턴 넘게 걸림(예측상 85° 넘는 벽 또는 이동량 부족) | 점프 팩(이동 전) |
     | (이동형) 부스터 후보(Rule 10)의 F4 점수가 일반 후보 최고보다 1 이상 높음 | 부스터(이동 전) |
     | 구덩이 탈출이 필요하고 점프 팩이 없음, 이번 사격 가치가 낮음(최선 `miss` > 15 m) | 텔레포트(사격 대신) |

     정밀 조준은 CPU에게 효과가 없다. 위치 교환은 `UseItem.targetIndex`가 생겼지만(Items Rule 5a, 2026-12-02) MVP CPU는 쓰지 않는다.
12j. **아끼기.** 남은 아이템이 하나뿐이면 마무리(파워 업)·생존(실드·수리 키트) 조건에서만 쓴다(`tactics` ≥ 0.6).
12k. **CPU 로드아웃.** 로컬 로비 설정(없음 / 무작위 / 티어에 따라). "티어에 따라"는 `tactics`가 높을수록 마무리·생존 아이템 비중을 높여 5칸을 채운다.
     어느 방식이든 **정밀 조준과 위치 교환은 CPU 로드아웃에서 빼고** 그 칸은 남은 아이템 중 무작위로 다시 뽑는다(Items Rule 8의 "무작위" 포함; 같은 아이템은 2칸까지 — Items Rule 8). 온라인 매칭 채움 CPU는
     아이템전이면 "티어에 따라", 노아이템전은 없음.

**조준 탐색 (사용자 결정 2026-11-25: 모든 티어 같은 탐색량)**

13. **고정 격자.** 한 턴의 시험 예산 `CPU_TRIALS_TURN` = 2,292(코어 F7 상한 2,800 안), 모든 티어 같다(값은 tenths). **방위 창의 중심**은 대상 방위가 아니라
    각도 행마다 `대상 방위 + δ(θ)`, `δ(θ) = −atan(a_lat × tanθ / (g × gMul))`(`a_lat` = 시험에 넣는 바람(`windKnowledge` 적용) × `windMul`의 대상 방향 수직 성분,
    `DetMath`) — 아는 바람을 거슬러 겨누는 해석적 추정이라 강한 옆바람·높은 각(레벨 10 × windMul 1.5: 45° 24°, 75° 59°)에서도 창 안에 해가 있다(시험 비용
    없음). 정밀 격자는 거친 최선의 방위를 중심으로 한다. **아래 세 격자(이동 후보 확인·본 탐색·다른 무기 비교) 모두 적용**:

    | 단계 | 격자 | 시험 수 |
    |---|---|---|
    | 이동 예측(Rule 13a) | 후보 33개 × 1, 점프 팩 보유 시 점프 팩 효과 후보 8개 추가 | 33–41 |
    | 이동 후보 확인(상위 2) | 방위 대상 ±150 tenths(50 간격) 7 × 각도 150–750(100 간격) 7 × 파워 200–1,000(200 간격) 5 = 245, × 2 | 490 |
    | 본 탐색(도착 위치, 선택 대상·무기, 보정된 목표점) | 거친: 방위 ±150(50) 7 × 각도 150–750(100) 7 × 파워 200–1,000(50) 17 = 833; 정밀(최선 주변): 방위 ±24(12) 5 × 각도 ±50(25) 5 × 파워 ±48(12) 9 = 225 | 1,058 |
    | 다른 무기 비교 | 이동 후보 확인과 같은 격자 245 | 245 |
    | 공격형 아이템 후보(최대 2) | 정밀 225 × 2 | 450 |
    | 전 탄 확인(최종 후보 상위 3) | 전 탄 모드 3 | 3 |
    | 오차 변환 민감도(Rule 16) | 파워 ±10, 각도 ±10 tenths | 4 |
    | 직전 사격 재생(Rule 15a, 발사 위치·평면 종료 덮어쓰기) | 1 | 1 |

    사선 파기(Rule 12a)·텔레포트 착지점은 본 탐색 결과를 다른 점수로 다시 평가하므로 추가 시험이 없다. 시험은 코어 trial mode로, 격자 탐색은 **선두 탄 모드**
    (선두 탄만, 조기 종료), 최종 후보 상위 3개와 14a·14b는 **전 탄 모드**(모든 탄, F2 벌점·명중 판정용)로 돌린다. 결과는 코어 `TrialOutcome`(코어 Rule 13 —
    탄별 끝 기록(종류·지점·직격 참가자) 최대 `P_max`(24, 코어 F7)개, `enteredTornado`·`amplified` 플래그, 관통 경로 길이)이고, 피해는 CPU가 이 기록과 자기 `ViewFor`의
    탱크 위치로 Damage F1(MISS 등급)·Rule 7a를 계산한다.
    **동률 처리:** 점수 → 각도 → 방위 → 파워 오름차순(정수 tenths). 격자 값은 정수 tenths로 정한다(각도 0–890, 방위 mod 3600, 파워 50–1,000).
13a. **이동 예측.** 코어 trial API의 이동 예측(코어 Rule 13 확장 — 상태 사본에서 `MoveInput(dir)` tick 진행, 할당 0)으로 도착점·`usedMm`·낙하·장외·
     필요 tick을 얻는다. 이동형 아이템 효과(부스터 이동량 배율, 점프 팩 경사 무시)를 입력으로 덮어쓸 수 있다. 예측은 목표 `usedMm`에 닿거나, 이동량이 바닥나거나,
     연속 `BLOCK_STOP_TICKS`(6) tick 동안 막히거나, 이동 tick이 `MOVE_TICK_MAX`(320)에 닿으면 멈추고, 그 tick이 `Stop` tick이다. Tank Movement의 정수 진행·경사 단계·틈 규칙·걸린 방향·낙하 구간이 그대로 반영된다. 시험 1회로 센다.
14. **평가 (F2).** 대상 중심까지 착탄 거리(직격도 거리로 잼 — 직격 동률로 오차 중심이 탱크 가장자리로 치우치지 않게) + 아군·자신 피해 교환 벌점 − 연계 가산;
    경계 밖 착탄은 제외.
14a. **조건부 풀이 (튜토리얼 강좌 B 힌트 3).** Rule 14b의 솔버 모드로 돌리되, 전 탄 모드 `TrialOutcome`의 `enteredTornado`(토네이도 과제) 또는 `amplified`(증폭 과제)가
     있으면서 표적에 명중하는 후보만 남긴다. 결과는 `{조준, conditionMet}`. 그런 후보가 없으면 조건 없는 풀이와 `conditionMet = false`를 돌려주고 튜토리얼이
     "건너뛰기"를 강조한다.
14b. **솔버 모드 (연습 사수·튜토리얼).** Practice Mode Rule 15의 표적 사격과 14a가 쓴다: 바람·필드 지식 1, 착탄 오차 0, 보정 없음, 이동 없음, 아이템 없음,
     주무기만, 본 탐색 격자(1,058회), 동률 처리 Rule 13, 스트림 미사용. **명중** = 전 탄 모드 `TrialOutcome`으로 계산한 대상 탱크 피해 > 0(Rule 13). 명중 후보가 없으면
     `CannotShoot`을 돌려준다(Practice Mode가 "사격 불가"를 표시). 계산은 앞 비행 재생 동안 프레임당 8 ms로 나눠 한다(Camera Rule 11c).
     **매개변수 (Tutorial 힌트 3, 2026-12-01):** 사수 index(기본 = 표적 사수, 튜토리얼 힌트는 0), 무기 슬롯(기본 주무기, 강좌 E는 원형 슬롯), 성공 판정(기본 피해 > 0; 튜토리얼은 단계 성공 조건 — 단계 1 수평 3.0 m 이내 또는 피해 > 0, 강좌 A `Fall` 피해). 해가 없으면 `CannotShoot`; 튜토리얼은 14a의 `conditionMet = false` 결과를 표시하지 않는다.
15. **지식 제한.** 시험 사격 상태의 바람 세기를 `windKnowledge`로 줄이고(코어 trial context의 `windScaleBp = rhu(windKnowledge × 10,000)`), 필드 슬롯마다
     스트림 순서 (4)에서 `fieldKnowledgeBp` 확률로 포함 여부를 정해 비활성 슬롯 마스크로 넘긴다(코어 Rule 13 확장). 그래서 낮은 티어는 바람·필드를 "덜 읽는"
     사람처럼 빗나간다 — 바람이 셀수록 더 틀린다.
15a. **직전 빗나감 보정 (사용자 결정 2026-11-25).** 조건: 같은 대상에 대한 내 직전 사격이 있고, 그 뒤 바람 레벨·방향과 필드 슬롯 상태가 같고, 대상 기준 좌표의
     변화가 작다(내 탱크→대상 거리 변화 ≤ 10%, 방위 변화 ≤ 5°). **모델 잔차** `missSys` = 직전 실제 착탄점(공개 이벤트) − 직전 `Fire`의 값을 **직전 발사 위치**
     (공개 이벤트)에서 이번 턴의 지식(바람 비율·필드 마스크)으로 다시 시험한 예측 착탄점. 재시험은 현재 지형을 쓰되 **실제 착탄 높이의 수평면을 지날 때 끝낸다**
     (코어 trial 평면 종료 옵션, **하강 중(vy < 0) 교차** — 직전 탄이 판 크레이터로 더 날아가지 않게; 직전 착탄이 상승 구간이었으면 보정하지 않는다), 수평 성분만 쓴다(시험 1회). 무작위 착탄 오차와 이전 보정은 예측과 실제에 똑같이
     들어가므로 빠지고, 바람·필드를 덜 읽은 몫만 남는다. **보정은 쌓인다:** `k` = 이번 사격 **앞의** 연속된 보정 사격 수(공개 기록으로 다시 셈; 두 번째 사격은 k = 0)라 하면
     이번 목표점 = `대상 − (1 − (1 − correction)^(k+1)) × missSys`(Rule 8 e — 본 탐색 전에 정함). 바람이 그대로면 편향은 `(1 − correction)^(k+1)`배로 줄어든다
     (티어 1, 바람 8: 13.4 → 9.4 → 6.6 → 4.6 m). 조건이 깨지면 k = 0. 공개·자기 팀 정보만 쓴다.
16. **착탄 오차 (F2b).** 오차의 중심은 최선 조준의 예측 착탄점(목표점 근처)이다. 최선 조준에 착탄 공간 오차를 더한다: 사거리 축·좌우 축 오차 `(eR, eL) ~ N(0, σLand)`(Box–Muller, `rand_unit` 2회). 좌우 오차는 방위 변화
     `Δaz = atan2(eL, 사거리)`로, 사거리 오차는 파워 변화 `Δp = eR / (dR/dp)`(민감도 = 파워 ±10 tenths 시험 2회의 사거리 차 / 20(한쪽 차분이면 / 10))로 바꾼다. 각도는 그대로다.
     정수화: tenths로 round-half-away-from-zero, 방위 mod 3600, 파워 50–1,000으로 자름. 민감도 |dR/dp|가 0.01 m/tenth 미만이면(최고점 근처) 파워 대신 각도를
     같은 방식으로 바꾼다. 민감도는 범위 끝에서 한쪽 차분(파워 991 이상이면 −10만, 59 이하면 +10만)으로 잰다. 파워가 50–1,000에서 잘리면 남은
     사거리 오차를 각도 민감도로 각도에 옮긴다.

**방어**

17. CPU가 방어 대상이면 Defense Timing Judgement Rule 7과 F3를 따라, 티어의 `pPerfect`·`pGreat`로 비행당 한 번 등급을 뽑는다(`AwaitingDefense` 진입 때,
    대상 index 순, 같은 비행에서 탈락할 대상도 뽑음).

### States and Transitions (상태와 전이)

| 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Waiting` | 다른 참가자 턴 | `Planning`(내 턴 시작), 방어 뽑기(`AwaitingDefense`, 상태 변화 없음) |
| `Planning` | 턴 시작 — 프레임을 나눠 Rule 8 (a)–(i) 계산 | `Executing`(계산 완료; 턴 시계는 첫 계획 tick에서 기다림) |
| `Executing` | 계획한 tick마다 명령 제출(`UseItem`(있으면 하나) → `MoveInput`/Stop → `Fire`, 또는 `SkipTurn`) | `Waiting`(`Fire`/`SkipTurn` 제출) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | trial mode, 이동 예측·`windScaleBp`·필드 마스크(Rule 13 확장), 스트림(Rule 9), 명령·턴 tick(Rules 4, 4a), 예산(F7) |
| Information Visibility | `ViewFor`만 사용 |
| Ballistics | 시험 사격 탄도, 선두 탄 |
| Field Effects | 바람·토네이도·증폭(지식 제한) |
| Turn Delay Economy | 자기 딜레이·이동 비용(F1)·아이템 비용(Rule 4a)(적 딜레이 모름) |
| Character & Weapon Archetypes | 무기 데이터, 원형별 탐색(위성 레이저 = 표식탄 착탄 지점 평가), 착탄 σ 척도(예산 도구) |
| Tank Movement | 이동 예측, 안전 여유 |
| Aiming | 파워 ↔ 누른 시간(F1 역산 — 충전 tick), 자동 발사 1,770(CPU는 1,740 전에 쏨) |
| Destructible Terrain | 사선·구덩이·사선 파기 |
| Damage, Health & Elimination | 예상 피해(F1 감쇠, 한 사격 상한 Rule 7a), 교환 벌점 |
| Defense Timing Judgement | 등급 확률(Rule 7, F3) |
| Special Gauge | 필살기 사용 판단, 적 게이지 계산(Rule 11) |
| Items | 아이템 명령·조건·로드아웃 |
| Practice Mode / Tutorial | 솔버 모드(14b), 조건부 풀이(14a), 6단계 쉬운 CPU |
| Match Setup & Roster / Matchmaking / Ranking | 티어 값, T, 로드아웃 설정 |

## Formulas (공식)

### F1 — tier_param

`f = (t − 1) / (T − 1)`(T = 1이면 f = 1); 선형 `param = low + (high − low) × f`; 착탄 오차 `σLand = high + (low − high) × (1 − f)^AIM_GAMMA`.
정수형 round-half-up, 실수형 0.01 단위.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| t | int32 | 1–T | Match Setup (`cpuTier`) | CPU 티어 |
| T | int32 | 임시 8 | Ranking | 랭크 티어 수 |
| low / high | — | Rule 6 표 | data file | 최저·최고 티어 값 |
| AIM_GAMMA | float | 1.5 | data file | 착탄 오차 곡선 |

**Output Range:** 각 매개변수가 최저–최고 사이.
**Example:** T = 8, t = 5 → f = 0.571 → σLand = 2 + 7 × 0.429^1.5 = 3.96 m; `pPerfect` = rhu(500 + 4,000 × 0.571) = 2,786 bp.

### F2 — aim_score

`score = miss + PEN_M × (1 + coop) × Σ_i∈아군·자신 (expDmg_i / maxHp_i) − DIG_BONUS × dig`, 경계 밖 착탄 = 제외.
`miss` = |착탄 − 목표점|_수평(직격도 거리로 잼; 목표점 = 대상 중심, 보정 시 Rule 15a, 사선 파기 시 장애 지점, 텔레포트 시 착지 목표). `expDmg_i` = 그 탱크 피해(전 탄 모드
`TrialOutcome`과 Damage F1, MISS 등급, 한 사격 상한 적용; 선두 탄 모드 격자에서는 선두 탄 끝 기록만으로 근사). **교환 허용:** 이 조준으로 적이 탈락하고(예상 피해 ≥ 적 체력) 자신은 살아남고(`expDmg_self < hp_self`) 아군이 탈락하지 않으면 벌점 × `EXCHANGE_BP` 0.25.
교환은 **처치할 때만** 적용한다(적 피해 자체는 점수에 넣지 않는다).
`dig` = 12c의 적 밑 착탄이면 1.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| PEN_M | float (m) | 40 | data file | 최대체력 100% 피해당 벌점 m |
| coop | float | 0.3–1.0 | Rule 12a | 협동 강도(1:1에서도 값은 있음 — 자신만 해당) |
| DIG_BONUS | float (m) | 5 | data file | 연계 파기 가산 |

**Output Range:** 0 이상, 작을수록 좋음(탱크 중심 직격이 0).
**Example:** 대상까지 3.2 m, 아군 없음 → 3.2. 같은 착탄에 자신이 최대체력 10% 피해, tactics 1(coop 1) → 3.2 + 40 × 2 × 0.1 = 11.2. 그 사격으로 적이 탈락하고 내가 살면 → 3.2 + 2.0 = 5.2.

### F2b — landing_error

`u1 = max(rand_unit, 2⁻²⁴)`, `u2 = rand_unit`, `r = σLand × sqrt(−2 ln u1)`, `eR = r cos(2πu2)`, `eL = r sin(2πu2)`; Rule 16의 변환.

**Output Range:** 각 축 평균 0, 표준편차 `σLand`.
**Example:** σLand 2.0, u1 0.5, u2 0.25 → r 2.35, eR 0, eL 2.35 m → 70 m 사격에서 Δaz = 1.9°.

### F3 — target_score

`score = w_d × clamp01(1 − dist/150) + w_h × (1 − hp/maxHp) + w_k × kill + w_e × ease + w_g × gaugeEst + w_f × coop × teamTarget + w_r × rand_unit`
`kill` = 주무기 직격 피해 `min(직격, capEff) ≥ hp` ? 1 : 0; `ease` = 사선(내 포구 → 대상 중심 직선의 지형 표본 16개)이 트였으면 1, 아니면 0.5; `gaugeEst` = 그 적의
게이지(공개 이벤트로 Special Gauge F1–F3 재계산) / 10,000; 가중치 `(w_d, w_h, w_k, w_e, w_g, w_f, w_r) = lerp((1, 0.2, 0.2, 0.2, 0, 0.4, 1), (0.3, 0.6, 1.2, 0.4, 0.5, 0.8, 0.1), tactics)`.

**Output Range:** 높을수록 우선.
**Example:** tactics 1, 체력 10% 적(탈락 가능, 80 m, 사선 트임, 게이지 0, 팀 목표 아님) → 0.3 × 0.467 + 0.6 × 0.9 + 1.2 + 0.4 + 0 + 0 + 0.1 × rand ≈ 2.28 + 0.1 × rand.

### F4 — move_score

`score = 3 × escape + 2 × los + 1 × range + IDLE_MOVE_BONUS × (1 − tactics) × moved − 2 × crowd − tactics × moveCost / MOVE_COST_SCALE + (1 − tactics) × rand_unit`(`MOVE_COST_SCALE` 20); 안전 조건(Rule 10) 위반 = 제외.
`escape` = 구덩이 안이고 이 후보의 예측 `usedMm`이 탈출 후보 중 최소면 1; `los` = 도착점에서 대상 사선이 트이면 1(제자리가 이미 트였으면 0); `range` = 대상 거리 40–90 m면 1;
`moved` = 제자리가 아니면 1; `crowd` = 아군과 간격 기준보다 가까우면 1; `moveCost` = Turn Delay F1(1 m = 1).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| IDLE_MOVE_BONUS | float | 1.0 | data file | 낮은 티어 "살아 있는 느낌" 이동 |
| moveCost | int32 | 0–100 | Turn Delay F1 | 이동 비용 |

**Output Range:** 후보별 점수, 상위 2개만 조준 확인.
**Example:** 평지, 사선 트임, 거리 60 m: 티어 1 → 제자리 1 + rand, 25% 이동(5 m, 비용 5) 1 + 1 + rand → 이동이 이기기 쉽다; 티어 8 → 제자리 1, 이동 1 − 0.25 → 제자리.

## Edge Cases (예외 상황)

- **적이 전부 사선 밖(지형 뒤)**: 높은 사격각 탐색으로 넘겨 쏘기 → 안 되면 사선 파기 → 그래도 안 되면 넘기기(연속 2턴까지, Rule 12).
- **사람이 CPU 옆에 바짝 붙음**(최소 간격 10 m — Tank Movement): F2 벌점은 예상 자기 피해에 비례하므로, 자기 피해가 작은 조준이나 처치 교환이면 쏜다. 낮은 티어는 오차로 오폭할 수 있다(의도).
- **계산이 생각 시간보다 오래 걸림(느린 기기)**: 턴 시계가 다음 계획 tick에서 기다린다(Rule 4b) — 명령은 같다.
- **계획 길이**: 데이터 검증으로 1,740 tick을 넘지 않는다(Rule 4b).
- **무작위 아이템이 지금 쓸 수 없음**: 후보에서 뺀다(Rule 12h). 쓸 수 있는 아이템이 없으면 그 턴 무작위 사용 없음(뽑기는 함).
- **CPU 차례에 연결된 사람이 없음(전원 CPU 남음)**: 정상 진행(관전).
- **T = 1(티어 하나)**: 최고 티어 값 사용.
- **위성 레이저 원형**: 평가 지점은 표식탄 착탄 지점; 레이저는 바람 영향이 없으므로 표식탄만 탐색.
- **원형 5–12**: 각 원형 하위 절이 생길 때 평가 규칙 추가(분열·바운스는 첫 착탄 대신 최종 폭발 지점).
- **보정 조건 중 바람이 바뀜**: 보정 없음(Rule 15a). 대상이 바뀌어도 없음.
- **사선 파기로 적이 낙하**: 정상(Destructible Terrain Rule 8 귀속).

## Dependencies (의존성)

**상위 (Upstream):** Deterministic Simulation Core, Ballistics, Field Effects, Turn Delay Economy, Character & Weapon Archetypes, Information Visibility, Tank Movement, Aiming, Damage, Special Gauge, Items, Defense Timing Judgement.

**하위 (Downstream):** Match Setup & Roster(티어 값), Matchmaking Queue(티어 채움), Ranking(T), Menus & Local Match Lobby(티어 선택), Practice Mode(솔버 모드), Tutorial(6단계 쉬운 CPU 1:1, 강좌 B 힌트 3).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-25 반영):**
- Deterministic Simulation Core Rule 13 — trial API에 이동 예측, `windScaleBp`, 필드 슬롯 마스크 입력 추가; Rule 4a — CPU 턴에서 권위가 다음 계획 tick 앞에서 기다림.
- Practice Mode Rule 15 — 사수는 CPU AI Rule 14b(명중 정의, `CannotShoot`).
- Defense Timing Judgement — Rule 17이 Rule 7을 참조(값 변화 없음).
- Deterministic Simulation Core Rule 13 — `TrialOutcome`(탄별 끝 기록, 플래그, 관통 경로 길이), 선두 탄/전 탄 모드; F7 `N_trials` 2,292 고정; Rule 4a 로컬 턴 시계의 CPU 대기; Rule 9 CPU 스트림 용도.
- Registry — 티어 매개변수 양끝값, `CPU_TRIALS_TURN`, `CPU_FIRE_DEADLINE`.
- Ranking(Alpha): T 확정 시 임시 표를 다시 계산.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `σLand` 최저 / 최고 | 9.0 / 2.0 m | 7–12 / 1.5–3 | curve | 티어별 정확도 |
| `AIM_GAMMA` | 1.5 | 1.0–2.5 | curve | 중간 티어 분포 |
| `windKnowledge` 최저 | 0.20 | 0–0.5 | curve | 낮은 티어 바람 무지 |
| `correction` 최저 / 최고 | 0.30 / 0.90 | 0–0.6 / 0.6–1.0 | feel | 빗나감 보정 |
| `pPerfect` / `pGreat` 양끝 | 500–4,500 / 2,000–4,000 bp | DTJ와 함께 | curve | 방어 |
| `itemRandomBp` 최저 티어 | 1,500 | 0–3,000 | feel | 초보 아이템 남발 |
| `THINK_MIN_TICKS` / `THINK_MAX_TICKS` | 60 / 150 | 30–120 / 90–240 | feel | 생각 연출 |
| `AIM_TURN_TICKS` | 30 | 15–60 | feel | 포신 회전 연출 |
| `CPU_FIRE_DEADLINE` | 1,740 tick | 1,700–1,760 | gate | 마감 여유 |
| `CPU_TRIALS_TURN` | 2,292 | ≤ 2,800 | gate | 탐색 예산(코어 F7) |
| `MOVE_TICK_MAX` | 320 | 288–400 | gate | 이동 예측·실행 상한(검증식) |
| `BLOCK_STOP_TICKS` | 6 | 3–15 | gate | 이동 예측 막힘 정지 |
| `LOS_SAMPLES` | 16 | 8–32 | gate | 사선 표본 |
| 보정 조건 | 거리 변화 ≤ 10%, 방위 ≤ 5° | 5–20% / 2–10° | gate | 보정 적용 범위 |
| `EXCHANGE_BP` | 0.25 | 0–0.5 | curve | 처치 교환 벌점 배율 |
| `MOVE_COST_SCALE` | 20 | 10–40 | curve | F4 이동 비용 무게 |
| 12i 문턱 | 1.3 / 2 m / ×1.5 / 12 m / 바람 7 / 40·25% / 15%p·30 m / 15 m / 1 | — | gate | 아이템 조건 |
| `MOVE_TOP` | 2 | 1–4 | gate | 이동 후보 확인 수 |
| `CPU_EDGE_MARGIN` | 10 m | 5–20 | gate | 장외 방지 |
| `IDLE_MOVE_BONUS` | 1.0 | 0–2 | feel | 낮은 티어 이동 빈도 |
| `PEN_M` / `DIG_BONUS` | 40 / 5 m | 20–80 / 0–10 | curve | 오폭 회피·연계 |
| `SKIP_MAX` | 2 | 1–3 | gate | 연속 넘기기 상한 |
| F3·F4 가중치 | 위 공식 | — | curve | 대상·이동 성향 |
| 간격 기준 | max(15 m, 반경 × 2) | 10–25 m | gate | 아군 간격 |

## Visual/Audio Requirements (시각/청각 요구사항)

- CPU 조준 중: 포신이 목표 쪽으로 부드럽게 도는 연출(공개 포신 동기화와 같음), 충전 연출(실제 충전 시간 = 파워에 맞춘 길이 — `chargeTicks`).

## UI Requirements (UI 요구사항)

- 이름표에 "CPU"와 (자기 팀에게만) 티어 표시(Match Setup Rule 12).
- 로컬 로비: 슬롯마다 티어 선택(1…T).

## Game Feel (게임 감각)

- 낮은 티어는 "바람을 덜 읽고 조금씩 고쳐 오는 초보", 높은 티어는 "바람까지 읽는 고수"처럼 느껴져야 한다 — 무작위 난사가 아니라 이해할 수 있는 실수.
- 같은 곳에 계속 빗나가지 않는다(Rule 15a) — 안전지대가 생기지 않는다.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 4a, 9, 10, 11, 13, F7
- `design/gdd/information-visibility.md` — Rules 3, 7
- `design/gdd/defense-timing-judgement.md` — Rule 7, F3
- `design/gdd/tank-movement.md` — Rules 5, 7, 11, 13
- `design/gdd/turn-delay-economy.md` — F1, Rules 4a, 11
- `design/gdd/aiming.md` — F1, Rule 8
- `design/gdd/character-weapon-archetypes.md` — 무기 데이터, 예산 도구 σ, 위성
- `design/gdd/damage-health-elimination.md` — F1, Rules 7a, 9
- `design/gdd/special-gauge.md` — Rules 9, 11
- `design/gdd/items.md` — Rules 4, 6, 8
- `design/gdd/field-effects.md` — 바람·토네이도·증폭
- `design/gdd/destructible-terrain.md` — Rule 8
- `design/gdd/practice-mode.md` — Rule 15
- `design/gdd/tutorial.md` — 6단계, 강좌 B

## Acceptance Criteria (인수 기준)

테스트는 .NET 서버 빌드(헤드리스)의 코어 테스트 하니스로 한다. 고정 시드 목록 `S = 1…N`; 고정 시드 AC는 커밋된 기준 벡터와 **정확히** 같아야 하고, 무작위 시드 통계 AC는
±3.5σ(이항)로 본다. 픽스처: `Flat70`(평지, 대상 70 m, 바람 0), `Flat70Cross8`(같음, 옆바람 90° 레벨 8), `Ridge`(MVP 잔해 분지의 중앙 능선 — 마루 46 m, Arena Rule 10), `Pit40`(40° 이상 벽 구덩이), `Hug`(사람이 CPU 10 m 옆 — 최소 간격).
아이템 AC 외에는 아이템 없음, 각 발은 서로 다른 턴의 첫 사격(보정 조건이 꺼지도록 사이에 대상이 10% 넘게 움직임 — `Flat70` σ AC).
"사람" 대역 = 사람 컨트롤러 표시가 된 고정 스크립트 사수. "3 m 안" = 수평 거리.

**Rules 1–4b — 공정성·결정론**
- **GIVEN** 적 CPU, **WHEN** 상대 팀의 게이지(Team)·딜레이(Self)·미리 준비 값·로드아웃·`cpuTier` 표시만 다르고 공개 정보가 같음, **THEN** 100개 시드 모두 같은 명령.
- **GIVEN** 같은 시드, **WHEN** 계산 조각을 프레임당 1 / 8 / 64 시험으로 바꿔 재현(느린 기기 흉내), **THEN** CPU의 모든 명령이 바이트 단위로 같고 매치 스트림 사용량은 CPU 계산과 무관하다.
- **GIVEN** 1,000턴 자동 대전(모든 티어), **THEN** CPU 명령의 거부(`TickBackwards`·`TickAboveMax`·`ValueOutOfRange`·`ItemUnavailable`·`WeaponUnavailable`·두 번째 아이템) 0회, CPU `Timeout` 0회, 모든 `Fire.turnTick` ≤ 1,740.
- **GIVEN** 계산이 생각 시간보다 3초 더 걸리게 인위 지연, **THEN** 턴 시계가 첫 계획 tick에서 기다리고 명령 tick은 지연 없을 때와 같다.
- **GIVEN** 같은 턴을 재동기화 직후 다른 컨트롤러 인스턴스로 계산, **THEN** 같은 명령(지속 상태 없음, Rule 4c).

**Rules 5–6 / F1**
- **GIVEN** T = 8, **THEN** 티어별 값이 표와 같다(정수형 정확히, 실수형 ±0.005). **GIVEN** T = 12, **THEN** 티어 1·12의 값은 표의 1·8과 같다. **GIVEN** T = 1, **THEN** 최고 티어 값.

**Rule 10 — 이동**
- **GIVEN** 1,000 매치 자동 대전(모든 티어), **THEN** CPU가 이동으로 장외 탈락 0, 이동으로 인한 낙하 피해 0, 예측 도착점과 실제 도착점이 모두 같다.
- **GIVEN** `Pit40`(탈출 가능한 쪽이 있음), **THEN** 3턴 안에 탈출을 시도한다.
- **(ADVISORY)** **GIVEN** 티어 1–4, `Flat70` 자동 대전, **THEN** 턴의 60% 이상에서 0 m 초과 이동; 티어 8은 이유(탈출·사선·거리) 없는 이동이 턴의 20% 이하.

**Rules 9, 11, 12 — 판단**
- **GIVEN** 적 둘(80 m 체력 10% 탈락 가능, 40 m 체력 100%, 둘 다 사선 트임, 게이지 0), tactics 1, **THEN** 대상은 80 m 적; tactics 0 시드 1,000개에서 40 m 적 비율 ≥ 30%(계산 39%).
- **GIVEN** 게이지 9,999, **THEN** 필살기를 고르지 않는다; 10,000이면 고른다(벌점 조건 없을 때).
- **GIVEN** `Ridge`, 1:1, 티어 8, 사선 파기 가능, **THEN** 넘기지 않고 능선 꼭대기에 쏜다. **GIVEN** 파기 불가, **THEN** `SkipTurn`은 연속 2턴까지, 3번째 턴에는 쏜다.
- **GIVEN** `Hug`, 티어 8, 그 사격으로 사람이 탈락하고 CPU는 생존, **THEN** 쏜다; 탈락하지 않고 CPU 자기 피해가 최대체력 20%면 F2 점수 3.2 + 40 × 2 × 0.2 = 19.2 기준으로 다른 조준과 비교한다(단위 테스트).

**Rules 12a–12g — 협동**
- **GIVEN** 2:2(CPU 둘 대 사람 대역 둘), **WHEN** 아군 CPU A가 적 X에게 피해, **THEN** 다음 아군 CPU B의 대상이 X인 비율이 `coop` 0 오버라이드 기준선보다 높다(1,000턴, 티어 8 ≥ 70%, 티어 1 ≥ 40%).
- **GIVEN** 사람 아군이 X를 미리 준비 중이고 다음 공개 턴 순서에서 CPU보다 먼저, 점수 차 < 0.2, **THEN** CPU는 다른 적; 사람이 나중이면 X. **GIVEN** CPU가 X를 확정 처치 가능, **THEN** X.
- **GIVEN** 아군 CPU끼리 이동, **THEN** 이동 후 아군 간 거리 15 m 미만인 턴 비율 ≤ 10%.
- **GIVEN** 2:2, CPU 둘, 팀 목표 사선이 막힘, **THEN** index가 큰 CPU가 다른 적 또는 사선 파기를 고른다(index 순 결정적).
- **GIVEN** 적 CPU, **THEN** 협동 판단에 상대 팀의 Team 정보를 쓰지 않는다(공정성 AC와 같은 검사).

**Rules 12h–12k — 아이템**
- **GIVEN** 티어 8, 대상 체력이 예상 피해의 1.2배이고 `raw × 1.3`이 `capEff` 안, 파워 업 보유, **THEN** 파워 업. **GIVEN** `raw`가 이미 `capEff`에 걸림, **THEN** 파워 업을 쓰지 않는다.
- **GIVEN** 티어 8, 체력 20%, 다음 턴 순서에 적이 먼저, 수리 키트 보유, **THEN** 수리 키트(`UseItem`, `Fire` 전).
- **GIVEN** 관통탄 보유, 사선이 지형 10 m에 막힘, **THEN** 관통탄 후보 재탐색 결과로 `Fire.itemSlot` = 관통탄.
- **GIVEN** 구덩이 탈출에 85° 벽, 점프 팩 보유, **THEN** `UseItem`(점프 팩)이 `MoveInput`보다 앞 tick이고 그 턴의 `Fire.itemSlot`은 비어 있다(턴당 하나). **GIVEN** 같은 구덩이, 점프 팩 없음·텔레포트 보유·최선 `miss` > 15 m, **THEN** `Fire.itemSlot` = 텔레포트(`UseItem` 없음).
- **GIVEN** 듀얼 샷 보유, 최선 `miss` ≤ 2 m, **THEN** `Fire.itemSlot` = 듀얼 샷. **GIVEN** 빅 붐 보유, 반경 × 1.5 안에 적 둘, **THEN** 빅 붐. **GIVEN** 바람 8, 티어 4(`windKnowledge` 0.54), 윈드 브레이커 보유, **THEN** 윈드 브레이커.
- **GIVEN** 티어 1, 아이템전에서 쓸 수 있는 아이템이 1개 이상 있는 턴 10,000개(시드 고정), **THEN** 무작위 사용 비율 15% ± 1.3. **GIVEN** 1:1에서 팀 수리만 보유, **THEN** 무작위 사용 없음(거부 0).
- **GIVEN** 남은 아이템 하나(빅 붐), 티어 8, **THEN** 마무리·생존 조건이 아니면 쓰지 않는다.
- **GIVEN** 로드아웃 "무작위"·"티어에 따라" 각 1,000번, **THEN** 정밀 조준 0회. **GIVEN** 노아이템전, **THEN** 아이템 명령 0.

**Rules 13–16 — 조준**
- **GIVEN** 모든 티어, **THEN** 한 턴의 시험 수 ≤ 2,292(이동 예측 포함), 웹 프레임 조각 ≤ 8 ms, 할당 0(코어 AC).
- **GIVEN** `Flat70`, 티어 1…8 각각 2,000발(시드 고정), **THEN** 착탄 오차의 축별 표준편차가 `σLand` ± 10%이고, 3 m 안 비율이 표의 값 ± 5%p(탐색 잔차 포함).
- **GIVEN** `Flat70Cross8`, 첫 발(보정 없음), 시드 1,000개, **THEN** 옆바람 축의 부호 있는 평균 편향이 티어 1은 ≥ 0.6 × 미계산 휨(미계산 휨 = 픽스처에서 측정한 전체 휨 × 0.8; 단순 모형 16.8 m면 13.4 m → ≥ 8.0 m), 티어 8은 |편향| ≤ 1.0 m.
- **GIVEN** `Flat70Cross8`, 티어 1이 같은 대상에 두 번째로 쏨(이동 없음, 바람 같음), 시드 1,000개, **THEN** 옆바람 축 평균 편향 ≤ (1 − 0.30) × 첫 발 평균 편향 + 1.0 m. **GIVEN** `Flat70`(바람 0)에서 같은 조건, **THEN** `missSys` 평균 ≤ 0.5 m(보정이 무작위 오차를 쫓지 않음).
- **GIVEN** 바람이 바뀐 다음 턴, **THEN** 보정 없음.
- **GIVEN** 방위 3,595 근처 최선 조준 + 오차 +1.0°, **THEN** 방위 5(mod 3600). **GIVEN** 1만 발, **THEN** `ValueOutOfRange` 0.
- **GIVEN** 옆바람 레벨 10, windMul 1.5 무기, 70 m, 티어 8, **THEN** 첫 발 옆바람 축 |평균 편향| ≤ 1.5 m(방위 창 중심 이동). **GIVEN** 같은 바람, 능선 너머라 각도 ≥ 65° 해만 있음, **THEN** 같은 기준(각도 행별 δ(θ)).
- **GIVEN** `Flat70`, 같은 대상에 두 번째 사격(크레이터가 첫 착탄점에 있음), **THEN** `missSys` 평균 ≤ 0.5 m(평면 종료).
- **GIVEN** 점프 팩을 고른 턴, **THEN** 예측 도착점 = 실제 도착점(아이템 효과 덮어쓰기). **GIVEN** 막힘과 진행이 번갈아 나오는 지형, **THEN** 이동 tick ≤ 320.
- **GIVEN** 같은 점수 후보 둘, **THEN** 각도·방위·파워가 작은 쪽(동률 처리). **GIVEN** 대상 중심 직격과 가장자리 직격 후보, **THEN** 중심 쪽(miss가 더 작음).
- **GIVEN** 파워 1,000에서 잘리는 먼 사격 2,000발, **THEN** 사거리 축 오차의 표준편차가 `σLand` ± 10%(각도로 옮김).
- **GIVEN** 12c 조건(다음 아군 게이지 가득, 내가 처치 불가), **THEN** 적 밑 착탄 후보가 `DIG_BONUS`만큼 앞선다(단위 테스트).

**Rules 14a–14b — 솔버 모드**
- **GIVEN** 연습 표적 사격 픽스처(사수 위치 고정), **THEN** 같은 입력 100회 같은 해, 스트림 상태 불변, 전 탄 모드 `TrialOutcome`으로 계산한 내 탱크 피해 > 0. **GIVEN** 명중 해가 없는 배치, **THEN** `CannotShoot`.
- **GIVEN** 토네이도 과제 픽스처, **THEN** 반환 해의 `TrialOutcome`에 `enteredTornado`가 있고 명중, `conditionMet = true`. **GIVEN** 조건 해가 없는 픽스처, **THEN** 조건 없는 해와 `conditionMet = false`.

**Rule 17**
- **GIVEN** 티어 1과 티어 8, 각각 10,000번 방어, **THEN** 고정 시드면 기준 벡터와 정확히 같고, 무작위 시드면 티어 1 PERFECT 5% ± 0.8, GREAT 20% ± 1.4, 티어 8 PERFECT 45% ± 1.8, GREAT 40% ± 1.8(Defense Timing Judgement AC와 같음). 기준 벡터는 시드 `S`와 .NET 서버 빌드로 만든 커밋 파일이다.

## Open Questions (미해결 질문)

- **랭크 티어 수 T와 이름** — Ranking GDD(Alpha)에서. MVP는 임시 8.
- ~~CPU 협동~~ → 결정(2026-11-12): 팀 대 팀이면 협동(Rules 12a–12g). 1:1에서는 해당 없음.
- ~~티어 간 체감 차이~~ → 결정(2026-11-25): 착탄 오차 감마 곡선.
- ~~시험 사격 수와 격자~~ → 결정(2026-11-25): 모든 티어 고정 2,292(Rule 13).
- ~~연습 사수 모드~~ → Rule 14b.
- **원형 5–12 탐색 규칙** — 원형 하위 절과 함께.
- **상위 티어의 증폭기 선호** — 같은 착탄이면 amplified 후보 우선(검토).
- **필드 안의 탱크** — 필드에 선 탱크를 노릴 때 탄은 필드 안을 지나는 수평 거리만큼만 휜다(Field Effects Rule 12). 낮은 탄이 기둥을 12 m 이상 가로지르면 약 3–4.5 m 빗나갈 수 있어, `fieldKnowledgeBp`가 낮은 하위 티어는 빗나갈 수 있다(의도 — 티어 차이).
- **팀 목표 HUD 표시** — 사람 아군에게 CPU의 팀 목표를 Team 마커로 보여 줄지(Contextual HUD 리뷰에서).
- **온라인 CPU 계산 대기** — 서버에서 계산이 늦어 턴 시계가 기다리는 상한(Network Turn Sync, Alpha).
