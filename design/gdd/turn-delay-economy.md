# Turn Delay Economy (턴 딜레이 경제)

> **Status**: In Review
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Language**: 한국어 (사용자 요청 2026-11-12)
> **Implements Pillar**: Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)
> **⚠ 내부 문서**: 이 문서의 비용 수치와 계산식은 개발팀 내부 전용이다(사용자 결정 2026-11-12). 플레이어 화면·튜토리얼·공개 자료에 싣지 않는다. 저장소는 비공개(사용자 확인 2026-11-12).

## Summary (요약)

포트리스식 턴 순서 시스템이다. 매 턴 행동한 참가자에게 그 행동의 무게만큼 **딜레이**가
쌓이고, 딜레이가 가장 낮은 참가자가 다음 턴을 잡는다. 가벼운 행동(이동·턴 넘기기)은 다음
차례를 빨리 돌려주고, 무거운 행동(보조무기·필살기)은 늦게 돌려준다. 명중하면 그 턴의
딜레이가 깎인다. 계산식은 내부 비공개이며, 플레이어는 **자기 UI에서 자기 결과값만** 본다.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Damage, Health & Elimination, Information Visibility`

## Overview (개요)

VECTOR DUEL은 팀이 번갈아 쏘는 게임이 아니다. 누가 다음에 쏠지는 지금까지 쌓인 딜레이가
정한다. 그래서 "약하게 빨리 쏠까, 세게 늦게 쏠까", "이동해서 각을 잡을까, 그냥 쏠까",
"맞히면 다음 차례가 빨라진다"가 매 턴의 선택이 되고(Pillar 2), 연속 턴이라는 역전 순간이
생긴다(Pillar 5). 이 GDD는 딜레이 값, 행동별 비용, 명중 할인, 다음 행동자 선택, 정규화,
그리고 딜레이 정보를 누구에게 얼마나 보여줄지를 정한다.

사용자 결정(2026-11-12): **딜레이 계산식은 내부 직원 외에는 비공개이며, 계산 결과값만 내
UI에서만 나타난다.** 따라서 적은 물론 아군도 내 딜레이 숫자를 보지 않는다. 모두가 보는 것은
턴 순서(누가 몇 번째인지)뿐이다(Information Visibility Rule 5).

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**상태**

1. 참가자마다 `delay`(정수, ≥ 0)와 `lastActedTurn`(정수)을 가진다. 둘 다 `MatchState`에
   있고 해시된다.
2. **초기값.** `delay = 0`(로컬 매치의 `initialDelayOverride`가 있으면 그 값 — Match Setup Rules 1, 6), `lastActedTurn = −1`. 모두 같으므로 Rule 7의 동률 처리(낮은 index 먼저)에 따라 첫 라운드는 index 순서, 곧 팀 교대가 된다(사용자 결정 2026-11-13: 이전의 `delay = index`는 정규화 뒤에도 차이가 남아 뒤 순번이 매치 내내 손해를 봤다).

**턴 비용**

3. 한 턴의 비용 = **이동 비용 + 행동 비용**(F1).
   - 이동 비용: 이번 턴에 실제로 움직인 거리(Tank Movement가 mm 정수로 보고)에
     `MOVE_COST_PER_M`을 곱해 반올림한다.
   - 행동 비용: 그 턴을 끝낸 행동 하나 — 주무기 `COST_MAIN`, 보조무기 `COST_SUB`,
     필살기 `COST_SPECIAL`, 턴 넘기기 `COST_SKIP`, 시간초과 `COST_TIMEOUT`.
   - 캐릭터·무기별로 행동 비용을 다르게 줄 수 있다(Character & Weapon Archetypes가 무기
     데이터에 `delayCost`를 둔다; 없으면 위 기본값).
4. **시간초과·턴 넘기기.** 시간초과도 그때까지 이동한 거리 비용을 더한다. 턴 넘기기는 이동 후에도 쓸 수 있다. 턴 넘기기를 반복해도 라운드는 생존자 전원이 행동해야 끝나므로(코어 Rule 8 라운드 제한, 사용자 결정 2026-11-13) 상대의 행동 기회를 줄여 시간을 끌 수 없다.
4a. **아이템 추가 딜레이 (2026-11-12, Items Rule 7).** 이번 턴에 아이템을 썼으면 이번 턴 비용에 그 %를 더한다:
   공격형 +10%, 방어형 +5%, 이동형 +15%(반올림). 명중 할인은 이 더한 값 전체에 적용한다.
5. **명중 할인.** 이번 턴에 행동자에게 귀속된 피해 이벤트(Damage Rule 9, 낙하 피해 포함)
   중 `dealt > 0`인 것이 있으면 이번 턴 비용 전체(이동·아이템 추가분 포함)에서 깎는다:
   - 적 피해가 하나라도 있으면 `HIT_DISCOUNT_ENEMY_BP`(20%);
   - 적 피해는 없고 아군 피해만 있으면 `HIT_DISCOUNT_FRIENDLY_BP`(10%); 자기 피해(relation Self — 자폭·이동 중 절벽 낙하·스스로 장외)는 비용일 뿐 할인이 없다(2026-11-18 사용자 결정, Damage Rule 9);
   - 둘은 겹치지 않는다(높은 쪽 하나). 이미 탈락한 대상에 대한 무효 피격은 세지 않는다.
6. **적용 시점.** 비용과 할인은 `Finalize`의 "hit-discount on turn delay" 단계에서 한 번에
   `delay += cost − discount`로 반영된다(코어 Rule 8). `Fire` 직후·방어 판정 전에는 딜레이가
   바뀌지 않는다(코어 AC). 같은 단계에서 행동자의 `lastActedTurn = 현재 턴 번호`.

**다음 행동자**

7. **선택.** 살아 있는 참가자 중 `delay`가 가장 낮은 참가자. 동률이면 `lastActedTurn`이
   더 이른(더 오래 전에 행동한) 참가자, 그래도 동률이면 index가 낮은 참가자(F3).
8. **정규화.** 다음 행동자를 고른 뒤, 살아 있는 모든 참가자의 `delay`에서 그중 최솟값을
   뺀다(F4). 따라서 다음 행동자의 딜레이는 항상 0이고 값이 무한히 커지지 않는다. 탈락한
   참가자의 값은 더 이상 쓰이지 않는다.
9. **연속 턴.** 다음 행동자가 방금 행동한 참가자와 같으면 "연속 턴"을 모두에게 알린다
   (Public).
10. **턴 순서 공개.** 정규화 후, 살아 있는 참가자를 Rule 7의 기준으로 정렬한 목록을 모두에게
    공개한다(Information Visibility Rule 5). 이는 "현재 값 기준" 순서이며 이후 행동에 따라
    바뀐다.

**정보 공개 (사용자 결정)**

11. **Self 전용.** `delay` 값, 이번 턴 비용, 할인 결과는 **그 참가자 본인만** 본다(새 등급
    `Self`, Information Visibility 개정). 아군도 보지 않는다. 같은 팀 CPU도 자기 값만 쓴다.
12. **결과값만 표시.** 내 HUD에는 계산 과정이나 항목별 비용을 표시하지 않고 결과 숫자만
    표시한다:
    - 현재 내 딜레이;
    - 지금 고른 행동을 하면 될 **예상 딜레이** 세 가지(빗나감 / 적 명중 / 자신·아군만 명중) —
      이동 중에는 실시간 갱신;
    - 공개 턴 순서(전원 동일).
    "이동 1m당 몇", "주무기 60" 같은 상수·항목 분해·할인율은 어떤 화면에도 나오지 않는다.
    프로토타입의 항목별 분해 패널("이동 3.2m +3 · 주무기 +60")은 폐기한다.
13. **예상 순위 표시 없음.** 적 딜레이를 모르므로 "이 행동이면 연속 턴" 같은 예상 순위는
    표시하지 않는다(그 계산에는 비공개 값이 필요하다).
14. **설명 방식.** 튜토리얼·도움말은 정성적으로만 설명한다: "이동은 가볍고, 필살기는 가장
    무겁다", "맞히면 다음 차례가 빨라진다".
15. **비공개의 한계 (명시).** 계산식을 문서·화면에서 감출 수는 있어도 완전히 숨길 수는 없다.
    본인 예상 딜레이가 표시되므로, 1m 움직여 보거나 무기를 바꿔 보면 상수를 역산할 수 있고,
    웹 클라이언트에 실린 데이터는 추출될 수 있다. 대응:
    - 온라인: 비용 계산은 서버에서만 한다. 클라이언트는 예상 딜레이 세 값을 서버 정의 데이터로
      계산하되, 비용 표는 **본인 캐릭터 몫만**, 매치 시작 시 받는다(다른 캐릭터 비용은 받지
      않음).
    - 오프라인(AI 대전): 데이터가 기기에 있으므로 비공개 수준은 "표시하지 않음"이다.
    - 이 문서와 비용 데이터 파일은 공개 저장소·공개 패치노트에 올리지 않는다.

### States and Transitions (상태와 전이)

딜레이에는 별도 상태가 없다. 매 턴 `Finalize`의 할인 단계에서 갱신되고(Rule 6), 다음 행동자
선택 직후 정규화된다(Rule 8).

### Interactions with Other Systems (다른 시스템과의 상호작용)

| System | Interaction |
|---|---|
| Deterministic Simulation Core | `delay`·`lastActedTurn`을 `MatchState`에 보관; Finalize 순서(할인 → … → 다음 행동자 → 정규화) |
| Match Setup & Roster | 초기 딜레이 0(또는 로컬 `initialDelayOverride`), 첫 행동자는 Rule 7 선택 + Rule 8 정규화 |
| Damage, Health & Elimination | 피해 이벤트(relation, dealt)로 할인 판정 |
| Destructible Terrain | 낙하 피해도 이벤트로 들어와 할인에 포함 |
| Tank Movement | 이번 턴 이동 거리(mm) |
| Character & Weapon Archetypes | 무기별 `delayCost` |
| Information Visibility | `Self` 등급 신설, 턴 순서 Public |
| Contextual HUD | 내 딜레이·예상 딜레이 3값·공개 턴 순서·연속 턴 알림 |
| CPU AI | 자기 딜레이만 사용(적·아군 딜레이 모름) |
| Network Turn Sync | 서버 계산, 본인에게만 값 전송 |

## Formulas (공식)

The turn_cost formula is defined as:

`cost = roundHalfUp(moveMm × MOVE_COST_PER_M / 1000) + actionCost`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| moveMm | int32 (mm) | 0–20,000 | calculated (Tank Movement) | 이번 턴 이동 거리 |
| MOVE_COST_PER_M | int32 | 1 | data file (내부) | 1m당 비용 |
| actionCost | int32 | 20–110 | data file (내부, 무기별 가능) | 주 60 · 보조 80 · 필살 110 · 넘기기 20 · 시간초과 50 |
| cost | int32 | 20–130 | calculated | 이번 턴 비용 |

**Output Range:** 최소 20(제자리 턴 넘기기), 최대 130(20m 이동 + 필살기).
**Example:** 12.4m 이동 후 주무기 → 12 + 60 = 72.

The hit_discount formula is defined as:

`discount = roundHalfUp(cost × bp / 10000)`, `bp = 2000`(적 명중) / `1000`(자신·아군만 명중) / `0`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| cost | int32 | 20–130 | calculated (F1) | 이번 턴 비용 |
| bp | int32 | 0 / 1,000 / 2,000 | data file (내부) | 할인율 |
| discount | int32 | 0–26 | calculated | 깎이는 값 |

**Output Range:** 0–26.
**Example:** 비용 72, 적 명중 → 14 할인 → 실제 +58.

The next_actor formula is defined as:

`next = argmin over alive i of (delay(i), lastActedTurn(i), index(i))` (사전식 비교)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| delay(i) | int32 | 0– | state | 정규화된 딜레이 |
| lastActedTurn(i) | int32 | −1– | state | 마지막 행동 턴 |
| index(i) | int32 | 0–7 | state | 참가자 번호 |

**Output Range:** 살아 있는 참가자 중 정확히 한 명.
**Example:** A 0(마지막 3턴), B 0(마지막 1턴) → B.

The normalization formula is defined as:

`m = min over alive i of delay(i)`; `delay(i) ← delay(i) − m` for every alive i

**Output Range:** 정규화 후 최솟값 0, 최댓값은 대개 130 이하(최대 = 한 턴 비용 + 직전 격차).
**Example:** 1:1, A 72 · B 30 → B 다음 행동, 정규화 후 A 42 · B 0.

## Edge Cases (예외 상황)

- **행동자가 자기 사격으로 탈락**: 비용 적용은 의미 없으므로 건너뛰고, 다음 행동자 선택에서 제외.
- **딜레이 동률이 셋 이상**: Rule 7의 사전식 비교로 항상 한 명으로 정해진다.
- **연결 끊김**: 해당 참가자 턴마다 시간초과로 처리(비용 50, Network Turn Sync가 판정).
- **필살기를 게이지 부족 상태로 사용 시도**: Special Gauge가 명령을 거부하므로 비용 없음.
- **할인 대상 피해가 낙하 피해뿐**: 낙하 피해도 귀속 피해이므로 할인된다(Destructible Terrain Rule 8).
- **위성 레이저처럼 착탄이 늦은 무기**: 모든 피해는 같은 Finalize에서 정산되므로 할인도 같은 턴에 적용.
- **이동만 하고 시간초과**: 이동 비용 + 50.
- **아군 화면에서 내 딜레이**: 숫자는 없고 공개 턴 순서만 보인다(Rule 11).

## Dependencies (의존성)

**Upstream:**
- Deterministic Simulation Core — 상태, Finalize 순서.
- Damage, Health & Elimination — 피해 이벤트.
- Information Visibility — 공개 등급.

**Downstream:**
- Tank Movement(이동 거리 보고), Character & Weapon Archetypes(`delayCost`), Contextual HUD, CPU AI, Network Turn Sync, Tutorial.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-12 반영):**
- Information Visibility: 등급 `Self` 추가(본인만), 딜레이 값·비용·할인 결과를 Team → Self로 이동.

## Visual/Audio Requirements (시각/청각 요구사항)

- 연속 턴: 화면 중앙 큰 알림 + 효과음(프로토타입 "연속 턴!").
- 턴 순서 바: 초상화 순서로, 다음 행동자 강조.

## UI Requirements (UI 요구사항)

- 내 딜레이 숫자 1개 + 예상 딜레이 3개(빗나감 / 적 명중 / 아군·자신만 명중). 항목 분해 없음.
- 공개 턴 순서 바(전원 동일, 숫자 없음).
- 적·아군 초상화에는 딜레이 숫자를 표시하지 않는다.

## Game Feel (게임 감각)

- 이동할 때 예상 딜레이가 실시간으로 올라가는 것이 보여야 "움직임에도 대가가 있다"가 체감된다.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 6, 8
- `design/gdd/damage-health-elimination.md` — Rule 9
- `design/gdd/information-visibility.md` — Rules 3, 5
- `design/gdd/match-setup-roster.md` — 초기 딜레이

## Acceptance Criteria (인수 기준)

**Rules 3–6 / turn_cost, hit_discount**
- **GIVEN** 12.4m 이동 후 주무기 사격이 적을 맞힘, **WHEN** Finalize, **THEN** 행동자 딜레이는 +58(72 − 14).
- **GIVEN** 자기 자신만 맞힘, 비용 80, **THEN** +72(80 − 8).
- **GIVEN** 적과 아군을 동시에 맞힘, **THEN** 20% 할인 한 번만 적용.
- **GIVEN** `Fire` 직후 방어 판정 전, **THEN** 모든 딜레이는 `Fire` 전과 같다.

**Rules 7–9 / next_actor, normalization**
- **GIVEN** A 0(마지막 3턴), B 0(마지막 1턴), **THEN** B가 다음 행동자.
- **GIVEN** 1:1 A 72 · B 30, **THEN** 다음 행동자 B, 정규화 후 A 42 · B 0.
- **GIVEN** 행동자의 결과 딜레이가 여전히 최저, **THEN** 같은 참가자가 다시 행동하고 "연속 턴" 이벤트가 Public으로 발생.

**Rules 11–13 / 정보 공개**
- **GIVEN** 2:2 온라인, **WHEN** 아군·적 클라이언트가 받는 모든 메시지를 검사, **THEN** 다른 참가자의 `delay`, 비용, 할인 값은 한 번도 없다; 공개 턴 순서는 모두 동일.
- **GIVEN** 내 턴에 이동 중, **THEN** HUD의 예상 딜레이 3값이 이동 거리에 따라 갱신되고, 화면 어디에도 1m당 비용·무기별 비용·할인율 문자열이 없다.
- **GIVEN** 온라인 매치 시작, **THEN** 클라이언트가 받는 비용 표에는 본인 캐릭터 무기만 있다.

## Open Questions (미해결 질문)

- **비공개 수준** — Rule 15의 한계를 받아들일지, 예상 딜레이도 대략값(예: 5 단위)으로만 보여 역산을 어렵게 할지.
- **기본 비용 수치** — 프로토타입 값 그대로. 40캐릭터 무기별 `delayCost`는 Archetypes에서 조정.
- **턴 순서 바의 길이** — 전원 표시(현재) vs 다음 3명만.
