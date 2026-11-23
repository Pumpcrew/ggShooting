# Turn Delay Economy (턴 딜레이 경제)

> **Status**: Approved (first review 2026-11-19 NEEDS REVISION; revised; reduced-scope check passed 2026-11-19)
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-19
> **Last Verified**: 2026-11-19
> **Language**: 한국어 (사용자 요청 2026-11-12)
> **Implements Pillar**: Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides). 역전(Pillar 5)은 이 시스템이 아니라 Special Gauge가 맡는다(사용자 결정 2026-11-19 — 명중 할인은 앞선 쪽에 보상을 준다).
> **⚠ 내부 문서**: 이 문서의 비용 수치와 계산식은 개발팀 내부 전용이다(사용자 결정 2026-11-12). 플레이어 화면·튜토리얼·공개 자료에 싣지 않는다. 저장소는 비공개(사용자 확인 2026-11-12).

## Summary (요약)

포트리스식 턴 순서 시스템이다. 매 턴 행동한 참가자에게 그 행동의 무게만큼 **딜레이**가
쌓이고, 딜레이가 가장 낮은 참가자가 다음 턴을 잡는다. 가벼운 행동(이동·턴 넘기기)은 다음
차례를 빨리 돌려주고, 무거운 행동(보조무기·필살기)은 늦게 돌려준다. 적을 맞히면 그 턴의
딜레이가 깎인다. 계산식과 상수는 내부 비공개이며, 플레이어는 **자기 UI에서 자기 결과값과
예상 순위만** 본다.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Damage, Health & Elimination, Information Visibility, Items`

## Overview (개요)

VECTOR DUEL은 팀이 번갈아 쏘는 게임이 아니다. 누가 다음에 쏠지는 지금까지 쌓인 딜레이가
정한다. 그래서 "약하게 빨리 쏠까, 세게 늦게 쏠까", "이동해서 각을 잡을까, 그냥 쏠까",
"맞히면 다음 차례가 빨라진다"가 매 턴의 선택이 된다(Pillar 2). 플레이어는 지금 고른 행동이
턴 순서의 어디에 자기를 놓을지(예상 순위, Rule 13)를 보고 연속 턴을 노린다(Pillar 1). 이 GDD는
딜레이 값, 행동별 비용, 아이템 추가분, 명중 할인, 다음 행동자 선택, 정규화, 그리고 딜레이
정보를 누구에게 얼마나 보여줄지를 정한다.

사용자 결정(2026-11-12, 2026-11-19 보완): **딜레이 계산식과 상수는 내부 직원 외에는 비공개이고,
결과값은 내 UI에만 나타난다.** 적은 물론 아군도 내 딜레이 숫자를 보지 않는다. 모두가 보는 것은
턴 순서(누가 몇 번째인지)뿐이다(Information Visibility Rule 5). 다만 결과값과 순서에서 다른
참가자의 값을 역산할 수 있다는 한계는 받아들인다(Rule 15).

## Player Fantasy (플레이어 판타지)

"판을 읽고 한 수 빨리 움직이는 운영자." 무거운 한 방 대신 가벼운 두 번을, 이동 대신 제자리
사격을 골라 상대보다 한 번 더 쏘는 순간 — 턴 순서 바에서 내 초상화가 맨 앞에 끼어드는 것이
그 보상이다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**상태**

1. 참가자마다 `delay`(정수, ≥ 0)와 `lastActedTurn`(정수)을 가진다. 둘 다 `MatchState`에
   있고 해시된다(코어 F6).
2. **초기값.** `delay = 0`(로컬 매치의 `initialDelayOverride`가 있으면 그 값, 0–200 — Match Setup Rules 1, 6), `lastActedTurn = −1`. 모두 같으므로 Rule 7의 동률 처리(낮은 index 먼저)에 따라 첫 라운드는 index 순서, 곧 팀 교대가 된다(사용자 결정 2026-11-13: 이전의 `delay = index`는 정규화 뒤에도 차이가 남아 뒤 순번이 매치 내내 손해를 봤다).

**턴 비용**

3. 한 턴의 비용 = **이동 비용 + 행동 비용**(F1의 `turnCost`).
   - **이동 비용:** 이번 턴에 `MoveInput`으로 직접 움직인 소비량(Tank Movement Rule 6이 mm 정수
     `moveMm`으로 보고 — 40–85° 오르막은 거리의 3배, 2026-11-23)에서 F1로 구한다. 텔레포트 착지, 위치 교환, 충격파·폭발 밀림, 텔레포트
     착지 보정, 낙하는 `moveMm`에 들어가지 않는다(2026-11-19).
   - **행동 비용:** 그 턴을 끝낸 명령 하나 — 무기 `Fire`는 발사한 무기의 `delayCost`(Character &
     Weapon Archetypes가 무기 데이터에 둔다; 없으면 슬롯 기본값 `COST_MAIN` 60 · `COST_SUB` 80 ·
     `COST_SPECIAL` 110), 턴 넘기기 `COST_SKIP` 20, 시간초과 `COST_TIMEOUT` 50.
   - **텔레포트 탄**(`Fire`의 `itemSlot`이 텔레포트, Items Rule 3)으로 끝난 턴의 행동 비용은
     **본인 주무기의 `delayCost`**다(텔레포트 탄은 주무기의 탄도를 쓴다 — Ballistics Rule 12; 실패해도 같다 — Items F). 텔레포트의 대가는 이동형 아이템 추가분(Rule 4a)이 맡는다.
   - **이동 중 장외**로 끝난 턴(Tank Movement Rule 8, 발사 없음)의 행동 비용은 0이다(코어 AC:
     "turn cost is the move cost only"). 그 행동자는 탈락하므로 값은 해시 결정성을 위해서만 정한다.
4. **시간초과·턴 넘기기.** 시간초과도 그때까지 이동한 거리 비용을 더한다. 턴 넘기기는 이동 후에도 쓸 수 있다. 턴 넘기기를 반복해도 라운드는 생존자 전원이 행동해야 끝나므로(코어 Rule 8 라운드 제한, 사용자 결정 2026-11-13) 상대의 행동 기회를 줄여 시간을 끌 수 없다. 넘기기도 턴 종료이므로 바람 굴림과 필드 수명이 진행된다. **넘기기로 바람·필드를 돌리는 것은 허용된 전술**이며, 이동 후 넘기기로 거리를 벌리는 운영과 함께 자동 대전 통계로 지켜본다(Tuning Knobs).
4a. **아이템 추가 딜레이 (Items Rule 7, 2026-11-19 개정).** 이번 턴에 아이템을 썼으면(한 턴 하나 — Items Rule 4) 그 종류의 `itemBp`로 추가분을 더한다: 공격형 1,000 · 방어형 500 · 이동형 1,500(+10% · +5% · +15%). **추가분의 기준은 `max(turnCost, COST_MAIN)`이다**(F1, 사용자 결정 2026-11-19 — 넘기기 턴(20)에서 추가분이 +1로 줄어드는 것을 막는다; 이제 넘기기 + 방어형은 20 + 3 = 23. 방어형 아이템의 딜레이당 효율(수리 키트 + 넘기기 약 16 HP/딜레이, 주무기 명중의 약 2.8배)은 여전히 높으므로 Items `itemBp`·회복량과 프로토타입 지표로 본다). 명중 할인은 추가분을 더한 `total` 전체에 적용한다.
5. **명중 할인.** 이번 턴에 행동자에게 귀속된 피해 이벤트(Damage Rule 9, 낙하 피해 포함) 중
   **relation `Enemy`이고 `dealt > 0`인 것이 하나라도 있으면** `total`에서 `HIT_DISCOUNT_ENEMY_BP`
   (2,000 = 20%)만큼 깎는다(F1). 그 밖에는 할인이 없다:
   - 아군만 맞힘(relation `Ally`): `HIT_DISCOUNT_ALLY_BP` = **0**(사용자 결정 2026-11-19 — "적을 못
     맞힐 바엔 아군 근처를 쏜다"는 유인을 없앤다; 이전 10%);
   - 자기 피해(relation `Self` — 자폭·이동 중 절벽 낙하·스스로 장외): 할인 없음(2026-11-18 사용자 결정, Damage Rule 9);
   - 한 사격 상한에 걸려 `dealt` 0인 적 이벤트(Damage Rule 7a)와 이미 탈락한 대상에 대한 무효 피격(이벤트 없음)은 세지 않는다;
   - 회복(`ItemUsed`의 `Heal`, Damage Rule 10a)은 할인에 영향이 없다.
6. **적용 시점.** 비용과 할인은 `Finalize`의 "hit-discount on turn delay" 단계에서 한 번에
   `delay += net`(F1)으로 반영된다(코어 Rule 8). `Fire` 직후·방어 판정 전에는 딜레이가
   바뀌지 않는다(코어 AC). 같은 단계에서 행동자의 `lastActedTurn = turn_counter`(그 Finalize의
   turn+1 단계 **전** 값)로 쓴다.
   - **행동자가 이번 턴에 탈락해도**(자기 폭발, 자기 크레이터 낙하, 이동 중 장외·절벽 낙하) 이 단계는 그대로 실행한다(코어 Edge "finalize completes normally"): `delay += net`, `lastActedTurn` 갱신. 탈락자의 값은 이후 Rule 7·8에서 쓰지 않는다.
   - **매치가 끝나는 턴**(승리·라운드 제한)에도 이 단계는 실행되고, 다음 행동자 선택과 정규화는 건너뛴다(코어 Rule 8). 따라서 `Ended` 상태의 `delay`는 그 턴의 증가분이 반영된, 정규화 전 값이다.
   - **Finalize가 없는 종료**(`Surrender`, `ScriptEnd`)에서는 그 턴의 비용이 적용되지 않는다.
   - **연습 매치**(코어 Rule 15(a), Practice Mode Rule 7)는 이 단계와 Rule 7–10을 모두 건너뛴다: `delay = 0`, `lastActedTurn = −1`이 매치 내내 유지된다.

**다음 행동자**

7. **선택.** 살아 있는 참가자 중 `delay`가 가장 낮은 참가자. 동률이면 `lastActedTurn`이
   더 이른(더 오래 전에 행동한) 참가자, 그래도 동률이면 index가 낮은 참가자(F2).
8. **정규화.** 다음 행동자를 고른 뒤, 살아 있는 모든 참가자의 `delay`에서 그중 최솟값을
   뺀다(F3). 따라서 다음 행동자의 딜레이는 항상 0이고 값이 무한히 커지지 않는다. 탈락한
   참가자의 값은 더 이상 바뀌지 않고 쓰이지도 않는다.
9. **연속 턴.** 다음 행동자가 방금 행동한 참가자와 같으면 `TurnResolved`에 Public 이벤트
   `ConsecutiveTurn{participant}`를 넣는다. 방금 행동한 참가자의 `lastActedTurn`이 가장 최근이므로,
   연속 턴은 그 `delay`가 다른 모든 생존자보다 **엄격히 낮을 때만** 생긴다. 매치가 끝나는 턴이나
   행동자가 탈락한 턴에는 생기지 않는다.
10. **턴 순서 공개.** 정규화 후, 살아 있는 참가자를 Rule 7의 기준으로 정렬한 목록을 모두에게
    공개한다(Information Visibility Rule 5). 정규화는 대소 관계를 바꾸지 않고 행동자 외의 값은
    이번 턴에 바뀌지 않으므로, **한 턴에 순서가 바뀌는 사람은 방금 행동한 참가자 한 명뿐**이다
    (그 참가자가 새 자리로 끼어든다; 탈락자는 빠진다). 순서 바 연출은 이 성질을 쓴다(Contextual HUD Rule 5).

**정보 공개 (사용자 결정)**

11. **Self 전용.** `delay` 값, 이번 턴 비용·할인 결과, 예상값과 예상 순위(Rules 12–13)는 **그
    참가자 본인만** 본다(등급 `Self`, Information Visibility Rule 3). 아군도 보지 않는다. 같은 팀
    CPU도 자기 값만 쓴다.
12. **결과값만 표시.** 내 HUD에는 계산 과정이나 항목별 비용을 표시하지 않고 결과 숫자만
    표시한다(Contextual HUD Rule 9):
    - **내 턴:** 지금 고른 무기로 쏘면 이번 턴에 쌓일 **예상 증가분** 두 가지 — 빗나감(자기 피해만인
      경우 포함) / 적 명중. F1의 `net`이며 이동 거리, 고른 무기, 이번 턴에 쓴 아이템 또는 `Fire`에 실을 아이템(공격형·텔레포트)이
      바뀌면 즉시 갱신한다. 텔레포트를 고르면 행동 비용은 Rule 3(주무기 `delayCost`)이고, 피해가 없으므로 "적 명중" 값은
      빗나감 값과 같다. 연습 매치에서는 F1을 계산하지 않고 딜레이 영역을 숨긴다(연습의 이동량은 제한이 없어 F1 범위 밖이다). 내 턴의 현재 딜레이는 항상 0이므로(Rule 8) 표시하지 않는다.
    - **남의 턴:** 내 현재(정규화된) 딜레이 숫자 하나 — "내 차례까지 남은 양"으로 읽힌다.
    - 공개 턴 순서(전원 동일)와 내 예상 순위(Rule 13).
    "이동 1m당 몇", "주무기 60" 같은 상수·항목 분해·할인율은 어떤 화면에도 나오지 않는다.
    프로토타입의 항목별 분해 패널("이동 3.2m +3 · 주무기 +60")은 폐기한다.
13. **예상 순위 (사용자 결정 2026-11-19).** 내 턴 동안 권위(온라인은 서버, 오프라인은 로컬 코어)는
    Rule 12의 두 예상 증가분 각각에 대해, 그 값을 적용했을 때 내가 공개 턴 순서의 몇 번째가 될지를
    계산해(F4) **내게만** 보낸다(Self). HUD는 턴 순서 바에 반투명 "고스트" 초상화 두 개(빗나감 /
    명중)로 그 자리를 보여 준다; 맨 앞이면 "연속 턴" 표시가 함께 뜬다. 권위는 `moveMm`이 바뀌어
    이동 비용이 달라질 때, 고른 무기나 아이템이 바뀔 때 다시 계산한다. 다른 참가자의 딜레이 값은
    보내지 않는다. 예상 순위는 표시용이며 `MatchState`에 들어가지 않는다. 권위는 예상값과 예상 순위를 Self 메시지
    `DelayPreview{participant, missNet, hitNet, missRank, hitRank}`로 내고(오프라인은 로컬 코어가 같은 메시지를 낸다),
    HUD는 `ViewFor`와 함께 이를 읽는다.
14. **설명 방식.** 튜토리얼·도움말은 정성적으로만 설명한다: "이동은 가볍고, 필살기는 가장
    무겁다", "적을 맞히면 다음 차례가 빨라진다", "고스트 초상화가 이 행동 뒤의 내 자리다".
15. **비공개의 한계 (명시).** 계산식과 상수는 문서·화면에서 감출 수 있어도 결과값까지 완전히
    숨길 수는 없다:
    - 본인 예상 증가분이 표시되므로, 1m 움직여 보거나 무기를 바꿔 보면 상수를 역산할 수 있다.
    - 남의 턴에 보이는 내 딜레이는 매 Finalize마다 다음 행동자의 정규화 전 값만큼 줄어든다(Rule 8).
      그래서 1:1에서는 상대의 딜레이를 정확히 역산할 수 있고, 공개 정보(무기·이동·아이템·피해 이벤트)와
      역산한 상수로 모든 참가자의 값을 재구성할 수 있다. 예상 순위(Rule 13)도 같은 정보를 준다.
      이 한계는 받아들인다(사용자 결정 2026-11-19: 계획 가능성을 비공개보다 우선).
    - 웹 클라이언트에 실린 데이터는 추출될 수 있다.
    - 대응: 온라인에서는 비용 계산을 서버에서만 한다. 클라이언트가 예상 증가분을 스스로 계산할 수
      있도록 매치 시작 때 **본인 몫 데이터만** 보낸다: 본인 캐릭터 무기들의 `delayCost`(데이터에 없으면 슬롯 기본값을 대입한 값), 그리고 전역
      상수 `MOVE_COST_PER_KM`, `COST_MAIN`, `COST_SKIP`, `COST_TIMEOUT`, `HIT_DISCOUNT_ENEMY_BP`,
      `HIT_DISCOUNT_ALLY_BP`, 아이템 `itemBp` 3종. 다른 캐릭터의 `delayCost`는 보내지 않는다.
      예상 순위는 서버가 계산해 보낸다(Rule 13).
    - 오프라인(AI 대전): 데이터가 기기에 있으므로 비공개 수준은 "표시하지 않음"이다.
    - 이 문서와 비용 데이터 파일은 공개 저장소·공개 패치노트에 올리지 않는다.

### States and Transitions (상태와 전이)

딜레이에는 별도 상태가 없다. 매 턴 `Finalize`의 할인 단계에서 갱신되고(Rule 6), 다음 행동자
선택 직후 정규화된다(Rule 8). 연습 매치에서는 바뀌지 않는다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| System | Interaction |
|---|---|
| Deterministic Simulation Core | `delay`·`lastActedTurn`을 `MatchState`에 보관(F6); Finalize 순서(할인 → … → 다음 행동자 → 정규화); `ConsecutiveTurn` 이벤트 |
| Match Setup & Roster | 초기 딜레이 0(또는 로컬 `initialDelayOverride` 0–200), 첫 행동자는 Rule 7 선택 + Rule 8 정규화 |
| Damage, Health & Elimination | 피해 이벤트(relation, dealt)로 할인 판정; Enemy만 할인 |
| Destructible Terrain | 낙하 피해도 이벤트로 들어와 할인에 포함(Enemy일 때) |
| Tank Movement | 이번 턴 `MoveInput` 이동 소비량(`moveMm`, 경사 배율 포함), 이동 중 장외 종료 |
| Items | 아이템 종류별 `itemBp`(Rule 4a), 텔레포트 턴 비용(Rule 3), 부스터(이동량 ×2) |
| Character & Weapon Archetypes | 무기별 `delayCost`(45–125) |
| Practice Mode | Rule 7: 비용·할인·선택·정규화 생략, `delay` 0 유지 |
| Special Gauge | 역전 장치(Pillar 5)는 게이지 몫 |
| Information Visibility | `Self` 등급, 턴 순서 Public, 예상 순위 Self |
| Contextual HUD | 예상 증가분 2값(내 턴), 남은 딜레이(남의 턴), 공개 턴 순서, 고스트 초상화, 연속 턴 알림 |
| CPU AI | 자기 딜레이와 F1만 사용(적·아군 딜레이 모름) |
| Network Turn Sync | 서버 계산, 본인에게만 값·예상 순위 전송 |

## Formulas (공식)

모든 반올림은 정수 `rhu(n, d) = (2n + d) div (2d)`(n ≥ 0, d > 0 — 0.5는 올림)이다.

The turn_delay formula is defined as:

```
moveCost  = rhu(moveMm × MOVE_COST_PER_KM, 1,000,000)
turnCost  = moveCost + actionCost
itemExtra = (itemBp = 0) ? 0 : rhu(max(turnCost, COST_MAIN) × itemBp, 10000)
total     = turnCost + itemExtra
discount  = rhu(total × discBp, 10000)
net       = total − discount
```

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| moveMm | int32 (mm) | 0–48,000 | calculated (Tank Movement Rule 6) | 이번 턴 `MoveInput` 이동 소비량(경사 배율 포함; 최대 = 경량 24 m × 부스터 ×2) |
| MOVE_COST_PER_KM | int32 | 1,000 | data file (내부) | 1 km당 비용(= 1 m당 1) |
| actionCost | int32 | 0, 20–125 | data file (내부, 무기별) | Rule 3: 무기 `delayCost` 45–125(기본 60 · 80 · 110), 넘기기 20, 시간초과 50, 이동 중 장외 0 |
| COST_MAIN | int32 | 60 | data file (내부) | 아이템 추가분의 최소 기준 |
| itemBp | int32 | 0 / 1,000 / 500 / 1,500 | Items | 없음 / 공격 / 방어 / 이동형 |
| discBp | int32 | 0 / 2,000 | data file (내부) | Enemy `dealt > 0` 이벤트가 있으면 `HIT_DISCOUNT_ENEMY_BP` 2,000, 아니면 `HIT_DISCOUNT_ALLY_BP` 0 |
| turnCost | int32 | 0–173 | calculated | 이동 + 행동(생존한 행동자는 20–173) |
| itemExtra | int32 | 0, 3–26 | calculated | 아이템 추가분 |
| total | int32 | 0–199 | calculated | |
| discount | int32 | 0–40 | calculated | |
| net | int32 | 0–199 | calculated | `delay`에 더해지는 값(생존한 행동자는 20–199) |

**Output Range:** (기본값 기준) 생존한 행동자의 `net`은 최소 20(제자리 넘기기), 무기 최소 36(`delayCost` 45 명중), 최대 199(경량 48 m 부스터 이동 + `delayCost` 125: 173 + 26). 할인 최대 40. 중간 값은 모두 int32 안(최대 `moveMm × MOVE_COST_PER_KM` = 4.8 × 10⁷).
**Examples:**
- 12.4 m 이동 후 주무기 적 명중: 12 + 60 = 72, 할인 14 → +58.
- 12 m 이동 + 주무기 + 파워 업(공격형) 적 명중: 72 + 7 = 79, 할인 16 → +63(Items F 예시와 같다).
- 제자리 넘기기 + 수리 키트(방어형): 20 + rhu(60 × 500, 10000) = 20 + 3 = 23.
- 7.3 m 이동 후 시간초과: 7 + 50 = 57.
- 반올림 경계: `moveMm` 12,500 → 이동 비용 13, 12,499 → 12.

The next_actor formula is defined as:

`next = argmin over alive i of (delay(i), lastActedTurn(i), index(i))` (사전식 비교)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| delay(i) | int32 | 0–200 | state | 딜레이(정규화 전 값으로 비교) |
| lastActedTurn(i) | int32 | −1– | state | 마지막 행동 턴(`turn_counter`) |
| index(i) | int32 | 0–7 | state | 참가자 번호 |

**Output Range:** 살아 있는 참가자 중 정확히 한 명.
**Example:** A 0(마지막 3턴), B 0(마지막 1턴) → B.

The normalization formula is defined as:

`m = min over alive i of delay(i)`; `delay(i) ← delay(i) − m` for every alive i

**Output Range:** (기본값 기준) 정규화 후 최솟값 0, 최댓값 200(노브를 바꾸면 max(F1 최대, 200); 턴 시작 때 행동자는 항상 0이므로 어떤 값도 max(`net` 최대 199, `initialDelayOverride` 최대 200)를 넘지 않는다).
**Example:** 1:1, A 72 · B 30 → B 다음 행동, 정규화 후 A 42 · B 0.

The expected_rank formula is defined as:

`rank(v) = 1 + |{ j alive, j ≠ me : (delay(j), lastActedTurn(j), index(j)) < (v, turn_counter, index(me)) }|`

여기서 `v`는 내 턴 시작 때의 내 딜레이(0) + 예상 증가분(Rule 12의 빗나감 또는 적 명중 `net`), 다른 참가자의 값은 현재 값이다(내 턴 동안 바뀌지 않는다). 비교는 사전식이다.

**Output Range:** 1 … 살아 있는 인원. 1이면 연속 턴(Rule 9).
**Example:** 1:1, B 딜레이 50(정규화 후), 내 예상 빗나감 60 → rank 2, 적 명중 48 → rank 1(연속 턴 고스트).

## Edge Cases (예외 상황)

- **행동자가 자기 턴에 탈락**(자기 폭발, 자기 크레이터 낙하, 이동 중 절벽 낙하·장외): 할인 단계는 그대로 실행되어 `delay`와 `lastActedTurn`이 갱신되고(Rule 6), 다음 행동자 선택·정규화에서 빠진다. `ConsecutiveTurn`은 없다.
- **이동 중 장외로 턴이 끝남**: 행동 비용 0, 이동 비용과(썼다면) 아이템 추가분만(Rule 3).
- **딜레이 동률이 셋 이상**: Rule 7의 사전식 비교로 항상 한 명으로 정해진다.
- **행동자 결과 딜레이가 다른 생존자와 같음**: 행동자의 `lastActedTurn`이 가장 최근이므로 상대가 먼저 행동한다(연속 턴 아님).
- **승리·라운드 제한으로 매치 종료**: 증가분은 적용, 정규화·다음 행동자·`ConsecutiveTurn`은 없음(Rule 6).
- **`Surrender`·`ScriptEnd`**: Finalize가 없으므로 그 턴 비용은 적용되지 않는다.
- **연습 매치**: 딜레이 단계 전체 생략, `delay` 0·`lastActedTurn` −1 유지, `Timeout`은 거부(Practice Mode Rule 7).
- **연결 끊김**: 해당 참가자 턴마다 시간초과로 처리(비용 50, Network Turn Sync가 판정).
- **필살기를 게이지 부족 상태로 사용 시도**: Special Gauge가 명령을 거부하므로 비용 없음.
- **할인 대상 피해가 낙하 피해뿐**: 적의 낙하 피해도 귀속 피해이므로 할인된다(Destructible Terrain Rule 8, Damage Rule 8(e) — 정착 낙하는 그 `Fire`의 행동자에게 귀속).
- **적을 맞혔지만 한 사격 상한으로 `dealt` 0뿐**: 할인 없음(Rule 5).
- **위성 레이저처럼 착탄이 늦은 무기**: 모든 피해는 같은 Finalize에서 정산되므로 할인도 같은 턴에 적용.
- **텔레포트 실패**(경계 밖·탱크 직격·포신 막힘): 이동 없음, 아이템 소모, 비용은 주무기 `delayCost` + 이동형 추가분(Rule 3, Items F).
- **넘기기 + 방어형 아이템**: 추가분 기준이 `COST_MAIN`이므로 23(Rule 4a).
- **이동 후 넘기기로 거리 벌리기**(표준 20 m + 20 = 40 < 주무기 60): 허용. 퇴화 여부는 프로토타입 지표로 본다(Tuning Knobs).
- **아군 화면에서 내 딜레이**: 숫자는 없고 공개 턴 순서만 보인다(Rule 11).

## Dependencies (의존성)

**Upstream:**
- Deterministic Simulation Core — 상태, Finalize 순서, 이벤트.
- Damage, Health & Elimination — 피해 이벤트(relation, dealt).
- Information Visibility — 공개 등급.
- Items — `itemBp`, 텔레포트·부스터.
- Character & Weapon Archetypes — `delayCost`.
- Tank Movement — `moveMm`, 이동 중 장외.

**Downstream:**
- Contextual HUD, CPU AI, Network Turn Sync, Tutorial, Practice Mode(생략 규칙의 대상), Match Setup(첫 행동자).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-19 반영):**
- Information Visibility Rule 3 표·Rule 5: 예상 순위 Self, "크기는 추론 불가" 문구 정정(Rule 15).
- Contextual HUD Rules 5·9와 AC: 예상 증가분 2값, 남의 턴 남은 딜레이, 고스트 초상화.
- Items Rule 7·F: 추가분 기준 `max(turnCost, COST_MAIN)`, 범위.
- Match Setup Rule 6: "할인 후 ≥ 16" → 생존한 행동자 ≥ 20.
- CPU AI Rule 11: "이동 1 m = 딜레이 1" → F1의 이동 비용.
- Game Concept 명중 할인 행, Damage Interactions 표: 아군 할인 없음.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `MOVE_COST_PER_KM` | 1,000 | 500–2,000 | 이동의 대가; 이동 후 넘기기 운영의 손잡이 |
| `COST_MAIN` / `COST_SUB` / `COST_SPECIAL` | 60 / 80 / 110 | 무기별 ±15(Archetypes) | 무기 무게 |
| `COST_SKIP` | 20 | 15–30 | 넘기기 가치(낮출수록 넘기기와 이동 후 넘기기 운영이 싸진다; 아이템 추가분은 `COST_MAIN` 기준이라 3 이상 유지) |
| `COST_TIMEOUT` | 50 | 40–60 | 시간초과 벌칙(넘기기보다 무겁게) |
| `HIT_DISCOUNT_ENEMY_BP` | 2,000 | 1,000–3,000 | 명중 보상(앞선 쪽 턴 점유율에 직접 영향) |
| `HIT_DISCOUNT_ALLY_BP` | 0 | 0 고정 권장 | 0이 아니면 아군 사격 유인과 HUD 3번째 값이 돌아온다 |
| `itemBp` 공격 / 방어 / 이동 | 1,000 / 500 / 1,500 | 500–2,000 | 아이템 대가(Items) |

노브를 안전 범위 위쪽으로 바꾸면 F1 최대가 200을 넘을 수 있다(예: `MOVE_COST_PER_KM` 2,000 + 이동형 → 254); 그때는 F1·F3 범위와 AC 상한을 max(F1 최대, 200)로 다시 계산한다.

**프로토타입 지표(자동 대전 통계):** HP가 앞선 팀의 매치 턴 점유율 ≤ 55%(사용자 결정 2026-11-19), 넘기기 비율과 넘기기 + 아이템 비율, 이동 후 넘기기 연속 횟수, 넘기기로 생긴 바람 변경 횟수. 수리 키트 + 넘기기(23 딜레이에 HP 15%)의 효율은 Items에서 다시 점검한다.

## Visual/Audio Requirements (시각/청각 요구사항)

- 연속 턴: 화면 중앙 큰 알림 + 효과음(프로토타입 "연속 턴!").
- 턴 순서 바: 초상화 순서로, 다음 행동자 강조. 턴이 끝나면 방금 행동한 초상화가 새 자리로 끼어드는 연출 하나(Rule 10).
- 적 명중으로 할인받은 턴: 내 초상화가 앞으로 당겨지는 정성적 연출(숫자 없음, 내 화면만).
- 팀 모드: 같은 팀이 연달아 행동하면 "우리 팀 연속" 표시(Public 순서에서 계산).

## UI Requirements (UI 요구사항)

- 내 턴: 예상 증가분 숫자 2개(빗나감 / 적 명중)와 턴 순서 바의 고스트 초상화 2개. 현재 딜레이(0)는 없음. 항목 분해 없음.
- 남의 턴: 내 남은 딜레이 숫자 1개.
- 공개 턴 순서 바(전원 동일, 숫자 없음).
- 적·아군 초상화에는 딜레이 숫자를 표시하지 않는다.

## Game Feel (게임 감각)

- 이동할 때 예상 증가분이 실시간으로 올라가고 고스트가 뒤로 밀리는 것이 보여야 "움직임에도 대가가 있다"가 체감된다.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 6, 8, 15(a), F6
- `design/gdd/damage-health-elimination.md` — Rules 7a, 8(e), 9, 10a
- `design/gdd/information-visibility.md` — Rules 3, 5
- `design/gdd/match-setup-roster.md` — 초기 딜레이, 첫 행동자
- `design/gdd/items.md` — Rules 3, 4, 7, F
- `design/gdd/practice-mode.md` — Rule 7
- `design/gdd/character-weapon-archetypes.md` — `delayCost`
- `design/gdd/tank-movement.md` — Rules 6, 8
- `design/gdd/contextual-hud.md` — Rules 5, 9

## Acceptance Criteria (인수 기준)

테스트는 코어 테스트 하니스(`TestState`, 코어 Test fixtures)로 상태를 만들고 F1·F4를 순수 함수로도 시험한다.

**Rules 3–6 / turn_delay**
- **GIVEN** 12.4 m 이동 후 주무기(`delayCost` 60) 사격이 적을 맞힘(`dealt` > 0), **WHEN** Finalize, **THEN** 행동자 딜레이는 +58(72 − 14).
- **GIVEN** 자기 자신만 맞힘(relation `Self`), 비용 80, **THEN** +80(할인 없음).
- **GIVEN** 아군만 맞힘(relation `Ally`, `dealt` > 0), 비용 80, **THEN** +80(`HIT_DISCOUNT_ALLY_BP` 0).
- **GIVEN** 적과 아군을 동시에 맞힘, **THEN** 20% 할인 한 번만 적용.
- **GIVEN** 적 이벤트가 모두 한 사격 상한으로 `dealt` 0, **THEN** 할인 없음.
- **GIVEN** 12 m 이동 + 주무기 + 파워 업, 적 명중, **THEN** +63(72 + 7 = 79, − 16).
- **GIVEN** 제자리 턴 넘기기 + 수리 키트, **THEN** +23.
- **GIVEN** 7,300 mm 이동 후 시간초과, **THEN** +57. **GIVEN** 12,500 mm 이동 후 넘기기, **THEN** +33; 12,499 mm 후 넘기기 +32.
- **GIVEN** (시험용 무기 데이터 또는 F1 순수 함수) 경량 기체가 부스터로 48,000 mm 이동 후 `delayCost` 125 무기를 쏴 빗나감, **THEN** +199; 적 명중이면 +159.
- **GIVEN** 텔레포트 탄으로 끝난 턴(주무기 `delayCost` 60, 이동 0, 성공 또는 실패), **THEN** +69(60 + 9).
- **GIVEN** 텔레포트로 30 m 옮겨지거나 폭발로 밀린 턴, **THEN** 그 거리는 `moveMm`에 들어가지 않는다.
- **GIVEN** `Fire` 직후 방어 판정 전, **THEN** 모든 딜레이는 `Fire` 전과 같다.
- **GIVEN** turn_counter 7인 턴의 Finalize, **THEN** 행동자 `lastActedTurn` = 7.

**Rule 6 / 탈락·종료·연습**
- **GIVEN** 행동자가 자기 폭발로 탈락(비용 80, 빗나감), **WHEN** Finalize, **THEN** 그 행동자의 `delay`는 +80, `lastActedTurn` 갱신, 다음 행동자 후보·정규화·공개 순서에서 빠지고 `ConsecutiveTurn` 없음.
- **GIVEN** 이동 7 m 뒤 장외로 턴 종료, **THEN** 행동자 `delay` +7(행동 비용 0).
- **GIVEN** 적의 마지막 탱크를 탈락시키는 턴, **WHEN** Finalize, **THEN** 행동자 `delay`에 증가분이 반영되고 정규화는 되지 않은 채 `Ended` 해시에 들어간다.
- **GIVEN** `Surrender`로 끝난 턴, **THEN** 어떤 `delay`도 바뀌지 않는다.
- **GIVEN** 연습 매치에서 5턴 진행, **THEN** 내 `delay` 0, `lastActedTurn` −1.

**Rules 7–10 / next_actor, normalization**
- **GIVEN** A 0(마지막 3턴), B 0(마지막 1턴), **THEN** B가 다음 행동자.
- **GIVEN** A 0 · B 0 · C 0이고 `lastActedTurn` 모두 −1, **THEN** index가 가장 낮은 A.
- **GIVEN** 1:1 A 72 · B 30, **THEN** 다음 행동자 B, 정규화 후 A 42 · B 0, 공개 순서 [B, A].
- **GIVEN** 행동자의 결과 딜레이가 다른 모든 생존자보다 엄격히 낮음, **THEN** 같은 참가자가 다시 행동하고 `ConsecutiveTurn{participant}`가 Public으로 발생.
- **GIVEN** 행동자의 결과 딜레이가 다른 생존자와 같음, **THEN** 그 다른 생존자가 행동하고 `ConsecutiveTurn`은 없다.
- **GIVEN** 4:4 임의 턴, **WHEN** Finalize 전후 공개 순서 비교, **THEN** 방금 행동한 참가자(와 탈락자)를 빼면 나머지의 상대 순서는 같다.
- **GIVEN** 기본값으로 임의 매치 10,000턴 자동 진행, **THEN** 모든 `delay`는 0–200.

**Rules 11–15 / 정보 공개, 예상 순위**
- **GIVEN** 2:2 온라인, **WHEN** 아군·적 클라이언트가 받는 모든 메시지를 검사, **THEN** 다른 참가자의 `delay`, 비용, 할인 값, 예상 순위는 한 번도 없다; 공개 턴 순서는 모두 동일.
- **GIVEN** 내 턴에 이동 중, **THEN** HUD 딜레이 영역에는 숫자 2개(예상 증가분 빗나감 / 적 명중)만 있고 이동 거리에 따라 갱신된다; "+60", "/m", "%" 같은 항목 문자열은 없다.
- **GIVEN** 남의 턴, **THEN** 딜레이 영역에는 내 현재 딜레이 숫자 1개만 있다.
- **GIVEN** 12 m 이동 후 주무기를 고른 내 턴(예상 72 / 58), **WHEN** 파워 업을 고름, **THEN** 같은 tick의 `DelayPreview`가 79 / 63. **WHEN** 대신 텔레포트를 고름, **THEN** 83 / 83(72 + rhu(72 × 1,500, 10000) = 72 + 11; 피해 없음).
- **GIVEN** 연습 매치, **THEN** 딜레이 영역과 `DelayPreview`가 없다.
- **GIVEN** 1:1, B 딜레이 50, 내 예상 빗나감 60 · 적 명중 48, **THEN** 고스트는 빗나감 2번째, 명중 1번째(연속 턴 표시).
- **GIVEN** 온라인 매치 시작, **THEN** 클라이언트가 받는 비용 데이터에는 본인 캐릭터 무기의 `delayCost`와 Rule 15의 전역 상수만 있고, 다른 캐릭터의 `delayCost`는 없다.

## Open Questions (미해결 질문)

- **기본 비용 수치** — 프로토타입 값 그대로. 40캐릭터 무기별 `delayCost`는 Archetypes에서 조정.
- **턴 순서 바의 길이** — 전원 표시(현재) vs 다음 3명만.
- **턴 시간** — 30초 제한이 준비 시간만큼 짧아져도 되는가(Game Concept에서 넘어온 질문) → Turn Timer/Input에서 결정.
- **리플레이와 Self 딜레이** — Information Visibility Open Question과 같다(Rule 15의 한계를 받아들였으므로 리플레이 공개도 검토 가능).
