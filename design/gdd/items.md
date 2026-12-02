# 아이템 (Items)

> **상태 (Status)**: Approved (2026-12-02 — first review NEEDS REVISION; reduced-scope rounds 1 PASS ×3 / FAIL ×1, 2 PASS — all four PASS)
> **작성 (Author)**: user + Claude (systems-designer, economy-designer, game-designer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-12-02
> **최종 검증 (Last Verified)**: 2026-12-02
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 5 (Comeback Window), Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn)

## Summary (요약)

포트리스처럼 매치 전에 아이템을 챙겨 가서 내 턴에 쓰는 시스템이다(사용자 결정 2026-11-12). 아이템은
**공격형·방어형·이동형** 세 종류이고, 쓰면 그 턴 비용에 **공격형 +10%, 방어형 +5%, 이동형 +15%** 의 추가
딜레이가 붙는다. 한 매치에 **최대 5칸**, **같은 아이템은 2칸까지** 가져간다. 아이템은 게임으로 버는 재화(골드)로 상점에서 매치 전에
사며, 골드는 **사람 참가자가 많은 매치일수록 많이** 준다. **초기 버전에는 유료 구매가 없다.** 랭크는
**아이템전 / 노아이템전**으로 나뉘고, 로컬 AI 대전·사격장은 아이템을 재화 없이 자유롭게 고른다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: 효과 `MVP`(로컬 무료 선택) / 재화·상점 `Alpha` · 핵심 의존: `Turn Delay Economy, Damage, Health & Elimination, Character & Weapon Archetypes, Tank Movement, Destructible Terrain`

## Overview (개요)

포트리스의 아이템은 "한 번의 역전 카드"다. 정확히 맞혔을 때 두 배로 몰아치거나, 위험할 때 버티거나, 불리한
자리에서 빠져나간다. VECTOR DUEL에서는 아이템이 턴 딜레이를 더 쓰게 만들어(Pillar 2 — 공짜 이득 없음), 언제
쓰느냐가 판단이 된다. 컨셉의 "페이 투 윈 없음" 원칙 때문에 골드는 플레이로만 얻고 현금 구매가 없다(사용자 결정 2026-11-12).
이 GDD는 아이템 목록과 효과, 사용 규칙, 딜레이 추가, 장착(로드아웃), 골드와 상점, 모드별 적용, 공개 범위를 정한다.

## Player Fantasy (플레이어 판타지)

"마지막 한 장을 아껴 뒀다." 지고 있을 때 파워 업 한 방, 몰릴 때 흙벽 하나, 끝에 몰린 자리에서 텔레포트 — 카드를 언제 내느냐가
실력이고, 카드가 정답을 대신 쳐 주지는 않는다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**아이템 목록 (포트리스 아이템 구성을 3D 규칙에 맞게 옮김 — 이름은 가제)**

0. **아이템 ID 표 (정본 — 코어 F6 `item_id u8`, `effect_id u8`, registry `items`).**

   | ID | 아이템 | 종류 | `itemBp` | 쓰는 명령 | 지속 효과 `effect_id` | 가격(Alpha) |
   |---|---|---|---|---|---|---|
   | 0 | 듀얼 샷 | 공격 | 1,000 | `Fire.itemSlot` | — | 150 |
   | 1 | 파워 업 | 공격 | 1,000 | `Fire.itemSlot` | — | 120 |
   | 2 | 빅 붐 | 공격 | 1,000 | `Fire.itemSlot` | — | 120 |
   | 3 | 관통탄 | 공격 | 1,000 | `Fire.itemSlot` | — | 120 |
   | 4 | 윈드 브레이커 | 공격 | 1,000 | `Fire.itemSlot` | — | 100 |
   | 5 | 정밀 조준 | 공격 | 1,000 | `UseItem`(즉시 소모 — Aiming Rule 3a) | — | 80 |
   | 6 | 실드 | 방어 | 500 | `UseItem` | 1 | 80 |
   | 7 | 수리 키트 | 방어 | 500 | `UseItem` | — | 80 |
   | 8 | 앵커 | 방어 | 500 | `UseItem` | 2 | 80 |
   | 9 | 흙벽 | 방어 | 500 | `UseItem` | — | 80 |
   | 10 | 팀 수리 | 방어 | 500 | `UseItem` | — | 120 |
   | 11 | 텔레포트 | 이동 | 1,500 | `Fire.itemSlot`(텔레포트 탄) | — | 100 |
   | 12 | 부스터 | 이동 | 1,500 | `UseItem` | — | 100 |
   | 13 | 점프 팩 | 이동 | 1,500 | `UseItem` | — | 100 |
   | 14 | 위치 교환 | 이동 | 1,500 | `UseItem`(대상 `targetIndex`) | — | 100 |

   새 아이템은 다음 ID를 받고 이 세 종류 중 하나로 분류해 **같은 딜레이 규칙**(Rule 7)을 따른다. ID는 바꾸지 않는다(리플레이·저장).

1. **공격형 (추가 딜레이 +10%)** — 이번 턴 사격에만 적용:

   | 아이템 | 효과 |
   |---|---|
   | **듀얼 샷** | 같은 조준으로 한 번 더 쏜다(첫 발 발사 `DUAL_SHOT_DELAY_TICKS` 30 tick = 0.5초 뒤 두 번째 발, 같은 비행 — 판정은 대상당 하나, 코어 Rule 7; 한 사격 피해 상한 Damage Rule 7a). **필살기와 함께 쓸 수 없다**(Rule 6) |
   | **파워 업** | 이번 사격 피해 ×1.3(`itemAtkBp` 13,000 — Damage F2) |
   | **빅 붐** | 이번 사격의 폭발 반경 `R`·크레이터 반경 `craterR`·위성 레이저 `beamHitRadius` ×1.5, 정수 `(값Mm × 3 + 1) / 2`(Destructible Terrain Rule 5; 18 m 이하 — Archetypes 검증) |
   | **관통탄** | 이번 사격의 탄이 처음 닿는 지형을 지형 속 **경로 12 m**까지 뚫고 지나간다(Ballistics Rule 12). 지형 속에서도 탱크에 닿으면 정상 폭발. 12 m를 넘으면 들어간 지점에서 폭발. 살짝 스쳐도 관통을 쓴 것으로 친다 |
   | **윈드 브레이커** | 이번 사격은 바람 영향 0(토네이도·증폭은 그대로 — Ballistics Rule 12) |
   | **정밀 조준** | 이번 턴 궤적 가이드를 안내형으로 **150 tick(2.5초)까지만** 그린다(바람·필드 반영). **착탄 표식은 탄이 그 150 tick 안에 떨어질 때만** 보인다(사용자 결정 2026-12-02 — 먼 사격은 여전히 실력, Pillar 1; Aiming Rules 11–12). 가이드 끔 모드에서도 이번 턴만 켜짐. 누르는 즉시 소모 |

2. **방어형 (추가 딜레이 +5%)** — 실드·앵커는 쓴 뒤 **내 다음 턴이 시작될 때까지** 유지(인원이 많을수록 더 많은 적 사격을 견딘다 — 의도된 설계,
   4:4의 아이템은 팀 전체 HP 풀 기준 가치가 같다). 만료는 코어의 턴 시작 처리가 한다(코어 F6 `ends` 0). 연습 모드 예외: 그 다음 턴의 표적 사격이 끝날 때 또는
   그 턴의 첫 행동 명령 적용 전까지(`ends` 1 — Practice Mode Rule 13). 쓴 사람이 탈락하면 효과도 사라진다:

   | 아이템 | 효과 |
   |---|---|
   | **실드** | 받는 모든 피해 ×0.7(`itemDefBp` 7,000, 방어 판정 뒤에 곱함 — Damage F2; 낙하·장외 제외) |
   | **수리 키트** | 즉시 최대체력의 15% 회복(Damage Rule 10a — 내림, 최대체력 초과 없음, `UseItem` 수락 즉시, `Heal` 이벤트) |
   | **앵커** | 충격파에 밀리지 않고, 낙하 피해 0(장외는 막지 못함 — 밀리지 않으므로 충격파 장외는 없음; Damage 8(c)(e)) |
   | **흙벽** | `UseItem` 수락 즉시 내 포신 방위(`UseItem.azimuthTenths`) 쪽 8 m 앞에 흙벽(폭 12 m, 두께 2 m, 각 지점의 지면 + 8 m — 사용자 결정 2026-12-02)을 쌓는다(Destructible Terrain Rule 4·F4; 지형이므로 파괴 가능; 같은 턴의 내 사격도 막을 수 있음). **다른 탱크가 서 있는 칸은 올리지 않는다**(사용자 결정 2026-12-02 — 적을 들어 올려 떨어뜨리는 공격 사용 방지). 유지 시간 없이 지형으로 남음 |
   | **팀 수리** | 즉시 나와, 내 탱크 중심에서 **3D 중심 간 거리 30 m 이하**인 살아 있는 아군 모두 각자 최대체력의 8% 회복(registry `team_repair_radius_m`, Damage Rule 10a) |

3. **이동형 (추가 딜레이 +15%)** — 이번 턴에 적용:

   | 아이템 | 효과 |
   |---|---|
   | **텔레포트** | 이번 턴의 사격 대신 **텔레포트 탄** 1발을 쏜다(주무기의 탄속·중력·바람 배율, 패턴·무기 효과 없음 — Ballistics Rule 12). 탄이 지형에 떨어진 곳으로 탱크가 옮겨간다(F4). 피해 없음 |
   | **부스터** | 이번 턴 이동량 ×2(기체 등급 이동량의 두 배 — Tank Movement) |
   | **점프 팩** | 이번 턴 경사 검사 건너뜀(가파른 오르막도 배율 1, 85° 넘는 벽도 오름 — Tank Movement Rule 5(d)), 절벽 낙하 피해 0 |
   | **위치 교환** | `UseItem.targetIndex`로 고른 **살아 있는 아군**(나 아님)과 위치를 맞바꾼다(Rule 5a). 1:1에서는 쓸 수 없다(칸 비활성). 바꾼 뒤 이번 턴 이동은 남은 이동량만큼 가능 |

**사용 규칙**

4. **한 턴에 하나.** 내 턴에 아이템을 하나만 쓸 수 있다. 공격형(정밀 조준 제외)과 텔레포트는 발사 전에 골라 그 `Fire`의 `itemSlot`으로 싣는다 — 고르기만 하고
   턴을 넘기면 쓰이지 않는다(소모·딜레이 없음). 마감 자동 발사(Aiming Rule 8)는 그때 골라 둔 `itemSlot`을 그대로 싣는다. 방어형·이동형과 정밀 조준은 `UseItem`으로
   이동 전후, 발사 전에 쓴다(`Fire` 뒤에는 쓸 수 없다, 코어 상태 머신). 쓴 아이템은 소모된다 — **연습 매치는 예외로 줄지 않는다**(코어 Rule 6(h), Practice Mode Rule 13).
5. **사용 명령.** `UseItem {participant, turnTick, slot, azimuthTenths, targetIndex}`(코어 Rule 4): `azimuthTenths`는 흙벽만 읽고(클라이언트는 항상 현재 포신 방위를 보냄 —
   Destructible Terrain F4), `targetIndex`는 위치 교환만 읽는다(다른 아이템은 −1). 공격형·텔레포트는 `Fire`의 `itemSlot`. 코어가 검증한다(내 턴, 남은 아이템, 이번 턴 아직 안 씀,
   대상 — Rule 5a).
5a. **위치 교환 검증과 처리.** `targetIndex`가 0–(참가자 수 − 1)이 아니면 `ValueOutOfRange`; 대상이 나 자신·적·탈락자이거나 팀 인원이 1이면 `ItemUnavailable`.
    수락되면 두 탱크의 (x, z)를 맞바꾸고 각자 `y = H(x, z)`(지면에 놓음, 낙하 판정 없음 — 두 자리 모두 무대 위였으므로 `OffStage`가 되지 않는다; 그래도 Destructible Terrain Rule 4a 검사는 한다).
    효과(실드·앵커)와 체력은 탱크를 따라간다. 내 `moveMm`과 남은 이동량은 그대로(Tank Movement Rule 7·Turn Delay Rule 3 — 교환 거리는 이동에 들어가지 않음), 진행 중인 가파른 구간은
    교환에서 끝난다(Tank Movement Rule 7). 대상 아군의 상태는 바뀌지 않는다.
6. **필살기와 함께.** 공격형 아이템은 필살기에도 쓸 수 있다 — **듀얼 샷은 예외로 필살기와 함께 쓸 수 없다**(`Fire(special)` + 듀얼 샷 → `ItemUnavailable`; 연출·게이지가 과해짐).
   예: 파워 업 필살기 = 큰 역전 카드, 대신 그 턴 딜레이 `(이동 + 110) × 1.1`(F1; 한 사격 폭발 피해 상한 — Damage Rule 7a — 에 걸릴 수 있다).
   빅 붐은 위성 레이저의 `beamHitRadius`에도 적용된다.
7. **추가 딜레이 (사용자 결정: 그 턴 비용의 %).** 아이템을 쓴 턴은
   `turnCost = 이동 비용 + 행동 비용`, `itemExtra = roundHalfUp(max(turnCost, COST_MAIN) × itemBp / 10000)`(기준 최소 60 — 넘기기 + 아이템 퇴화 방지, 사용자 결정 2026-11-19),
   `total = turnCost + itemExtra`이고, **명중 할인은 total에 적용**한다(F1, Turn Delay Rule 5). 정밀 조준을 쓰고 넘기면 20 + 6 = 26.

**장착 (로드아웃)**

8. **최대 5칸, 같은 아이템 최대 2칸 (사용자 결정 2026-11-12, 2026-12-02).** 매치 전에 아이템을 최대 5칸에 넣어 간다. 같은 아이템은 **2칸까지**
   (수리 키트 5칸 같은 버티기 독주 방지 — Pillar 2·5). 매치 설정 검증: 6칸 이상, 모르는 ID, 같은 ID 3칸 이상, `itemsEnabled` 끔인데 비어 있지 않음 → `LoadoutInvalid`(Match Setup 코드 11).
9. **언제 정하나.**
   - 온라인: 매칭 대기열에 들어가기 전(또는 친선전 방에서 Ready 전)에 로드아웃을 정하고, 밴픽 단계(Ban/Pick)에서는 바꿀 수 없다.
   - **랭크 아이템전 (Alpha, 사용자 결정 2026-12-02):** 로드아웃 가격 합계 ≤ `LOADOUT_PRICE_CAP` 450(Rule 0 가격; 예: 파워 업 120 + 실드 80 + 수리 키트 80 + 텔레포트 100 = 380). 보유함에서 소모한다.
   - 로컬 AI 대전·사격장(무료 선택): 로비에서 15종 중 자유롭게 5칸(같은 아이템 2칸까지, 재화·보유 수 없음). CPU 슬롯은
     로비에서 "CPU 아이템: 없음 / 무작위 / 티어에 따라"(기본 무작위; 정밀 조준과 위치 교환은 CPU 로드아웃에서 뺀다 — CPU AI Rule 12k).
10. **반환.** 매치에서 쓰지 않은 아이템은 보유함으로 돌아간다(온라인). 쓴 것만 사라진다.

**모드별 적용**

11. | 모드 | 아이템 |
    |---|---|
    | 로컬 AI 대전, 사격장 | 사용, 무료 선택 |
    | 일반 매칭, 친선전 | 사용(보유한 것), 친선전은 방장이 "아이템 없음"으로 끌 수 있음 |
    | **랭크 — 아이템전** | 사용(보유한 것, 로드아웃 가격 상한 450 — Rule 9) |
    | **랭크 — 노아이템전** | 사용 불가 |

    랭크 아이템전과 노아이템전은 **대기열과 랭크 점수를 따로** 둔다(점수 분리는 Ranking GDD에서 확정).

**골드와 상점 (Alpha — 온라인·계정 필요)**

12. **골드 획득.** 온라인 매치가 끝나면 사람 참가자마다 골드를 받는다(F2). **사람 참가자가 많을수록 많이**(사용자 결정; 채움 CPU는 인원에 세지 않음),
    결과(승·무·패)와 활약에 따라 더한다. 노아이템 랭크에서도 받는다. 받지 못하는 경우: 중도 이탈, 그 매치에서 `Fire`를 한 번도 하지 않음, 또는 내 턴의 50% 이상이 시간초과·턴 넘기기(잠수).
    **그 밖의 획득처:** 튜토리얼 완주 보상(계정당 한 번, 기본 300 + 강좌 A–F 각 50, 최대 600 — Tutorial Rule 13).
13. **상점.** 메인 메뉴 → 상점(매치 밖에서만). Rule 0의 가격으로 골드를 써서 사면 보유함에 쌓인다. 보유 상한 아이템당 99개. 골드·아이템은 양도·거래할 수 없다.
14. **골드·아이템은 유료로 팔지 않는다 (사용자 결정 2026-11-12).** 인앱 결제·외부 PG 연동은 **스킨·시즌 패스(게임에 영향 없는 것)만**(Season Pass, Skins & Payments).
15. **악용 방지.** 친선전 골드는 절반(F2), 같은 상대 계정 집합과 하루(UTC 날짜) 5판 넘게 친선전을 하면 0, 계정당 하루 친선전 골드 상한 `FRIENDLY_GOLD_DAILY_CAP` 200.
    "같은 상대 계정 집합" = 그 매치의 상대 팀 사람 계정 집합이 같음.

**공개 범위**

16. 로드아웃(무엇을 몇 개 가져왔나)은 **Team**(적은 모름). 사용한 순간 아이템 이름과 효과는 **Public**(연출로 보임). 남은
    아이템 수도 Team. 방어형 효과가 걸린 탱크는 모두에게 표시(실드 막 등 — 상대가 알아야 공정).

### States and Transitions (상태와 전이)

| 아이템 칸 | 조건 | 다음 |
|---|---|---|
| `Ready` | 매치 시작 | `Selected`(공격형·텔레포트를 이번 사격에 고름), `Used`(`UseItem` 수락) |
| `Selected` | 고름 | `Ready`(해제·턴 넘기기), `Used`(그 `Fire` 수락) |
| `Used` | 소모(연습 매치는 `Ready`로 돌아감) | — |

| 지속 효과(실드·앵커) | 조건 | 다음 |
|---|---|---|
| `Active` | `UseItem` 수락 | `Expired`: 일반 — 내 다음 턴 시작(코어 턴 시작 처리); 연습 — Practice Mode Rule 13; 쓴 사람 탈락 |

수리 키트·팀 수리·흙벽은 즉시 효과라 지속 상태가 없다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `UseItem`(`azimuthTenths`, `targetIndex`), `Fire.itemSlot`, ID 표, 로드아웃·효과를 `MatchState`에 |
| Turn Delay Economy | 추가 딜레이(F1), 할인 순서, 텔레포트 턴 비용 |
| Damage, Health & Elimination | 파워 업·빅 붐·실드 배율, 회복(10a), 앵커, 텔레포트 착지 단계(8(a0)) |
| Ballistics / Character & Weapon Archetypes | 듀얼 샷 패턴, 관통·윈드 브레이커·텔레포트 탄, 빅 붐 반경 |
| Tank Movement | 부스터·점프 팩, 텔레포트·교환은 이동량에 안 들어감 |
| Destructible Terrain | 흙벽(F4, 다른 탱크 칸 제외), 빅 붐 크레이터, `OffStage`, 낙하 면제 |
| Aiming | 아이템 선택(3a), 정밀 조준 가이드(11–12), 자동 발사 |
| Information Visibility | 로드아웃 Team, 사용 Public |
| Match Setup & Roster | 슬롯별 로드아웃, `LoadoutInvalid` |
| Ban/Pick Phase | 로드아웃은 그 전에 확정 |
| Menus & Local Match Lobby / Contextual HUD / Input | 로드아웃 선택, 아이템 칸(HUD Rule 11, 휴대폰 펼침 1d), 키 `Item1`–`Item5`(Input Rule 4) |
| CPU AI | 아이템 사용 판단(12h–12k), CPU 로드아웃 |
| Practice Mode / Tutorial | 연습에서 줄지 않음, 강좌 D, 튜토리얼 골드 |
| Ranking / Account (Alpha) | 아이템전/노아이템전 분리, 골드·보유함 저장 |

## Formulas (공식)

### F1 — item_delay

`itemExtra = roundHalfUp(max(turnCost, COST_MAIN) × itemBp / 10000)`; `total = turnCost + itemExtra`; `실제 증가 = total − roundHalfUp(total × discountBp / 10000)` (정수 식과 반올림은 Turn Delay F1이 정본)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| turnCost | int32 | 0–173(부스터 경량 48 m + `delayCost` 125) | Turn Delay F1 | 이동 + 행동 비용 |
| itemBp | int32 | 1,000 / 500 / 1,500 | Rule 0 | 공격·방어·이동형 |
| discountBp | int32 | 0 / 2,000 | Turn Delay F1 | 적 명중 할인(아군 할인 0) |

**Output Range:** 추가분 3–26(최대 26 = 경량 부스터 48 m + `delayCost` 125 × 15%). 합계 예: 넘기기 + 방어형 = 20 + 3 = 23, 넘기기 + 정밀 조준 = 20 + 6 = 26.
**Example:** 12 m 이동 + 주무기 = 72, 파워 업 → +7 → 79, 적 명중 −16 → 실제 +63.

### F2 — gold_reward (Alpha, 정수)

```
humans = 그 매치의 사람 참가자 수(CPU 제외)
perfPct = min(999, Σ(내가 적에게 준 피해 dealt, 낙하·장외 포함, 아군·자기 제외) × 100 / Σ(적 팀 maxHp))   // 정수 내림
gold = (GOLD_BASE + GOLD_PER_PLAYER × humans) × resultBp / 10000 + min(GOLD_PERF_CAP, perfPct / 2)   // 각 나눗셈 정수 내림
친선전: gold = gold / 2 (내림), 그 뒤 하루 상한(Rule 15)
```

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| humans | int32 | 1–8 | 매치 기록 | 사람 참가자 수 |
| GOLD_BASE | int32 | 20 | registry | 기본 |
| GOLD_PER_PLAYER | int32 | 15 | registry | 사람 1명당 |
| resultBp | int32 | 승 10,000 · 무 7,000 · 패 5,000 | registry | 결과 |
| perfPct | int32 | 0–999 | Damage 이벤트 | 적 팀 HP 풀 대비 준 피해 % |
| GOLD_PERF_CAP | int32 | 30 | registry | 활약 상한 |

**Output Range:** 1:1(사람 2) 패·활약 0 → 25; 사람 8명 4:4 승·활약 상한 → 140 + 30 = 170; 혼자 + CPU 7 → (20 + 15) × 1 + 30 = 65.
**Example:** 사람 4명 2:2 승, 적 팀 풀 대비 80% → (20 + 60) + min(30, 40) = 110.

### F3 — item_price

Rule 0 표의 아이템별 가격(종류 기본 공격 120 · 방어 80 · 이동 100, 듀얼 샷 150 · 팀 수리 120 · 윈드 브레이커 100 · 정밀 조준 80로 조정). 아이템전 통계로 조정.

**Output Range:** 사람 8명 4:4 승리 한 판 ≈ 아이템 1–2개. 1:1 패배 ≈ 0.2–0.3개. 튜토리얼 600 ≈ 5–7개.

### F4 — teleport_landing (정수, Finalize 단계 8(a0))

```
P = 텔레포트 탄의 Terrain 착탄 지점 (x, z), mm로 한 번 양자화(roundHalfUp, DetMath)
실패 조건(이동 없음, 아이템 소모, 딜레이 적용 — 2026-11-17 사용자 결정): 탄이 Terrain이 아님(경계 밖·탱크 직격·TickLimit) 또는 포신 막힘(atLaunch), 또는 아래 탐색이 모두 실패
others = 나를 뺀 살아 있는 모든 탱크(연습 표적 포함)
ok(Q) = not OffStage(Q) and 모든 others와 수평 거리 ≥ TP_CLEAR_MM(10,000)      // int64 d² ≥ 10,000²
if ok(P): 착지 = P
else:
    OffStage(P)이면 실패(구멍 경사면 등 — 밀기로 구제하지 않음)
    N = P에서 수평 거리가 가장 가까운 others(동률이면 index 작은 쪽)
    u = normalize(P − N) → (ux, uz) 1/10000 정수(DetMath, 한 번); P == N이면 u = (10000, 0)
    for k = 1 … TP_PUSH_STEPS(10):  Q_k = P + floorDiv(u × TP_PUSH_STEP_MM(500) × k, 10000)   // int64
        if ok(Q_k): 착지 = Q_k; break   // 대각선은 u 양자화로 한 단계 늦을 수 있다
착지하면 (x, z) = 착지, y = H(x, z)(낙하 판정 없음)
```

**Output Range:** 성공 시 착탄 지점에서 0–5 m(0.5 m 단계).
**Example:** 착탄이 적 탱크에서 +x로 7 m(축 방향, u = (10000, 0)) → 3.0 m(k = 6) 밀어 10 m 지점에 착지. 탄이 구멍에 떨어지면 기록이 `Terrain`이 아니어서 실패; 구멍 가장자리 경사면에 맞아 `OffStage(P)`이면 역시 실패.

## Edge Cases (예외 상황)

- **듀얼 샷 두 번째 탄이 첫 탄 크레이터로**: 지형은 비행 중 고정(Ballistics Rule 14) — 두 탄 모두 처음 지형 기준, 크레이터는 정산에서 둘 다 적용(Destructible Terrain F2).
- **실드 + PERFECT**: 피해 × 0.5 × 0.7 = 0.35.
- **수리 키트를 체력 가득일 때**: 클라이언트가 "회복 0" 확인 창을 한 번 띄운다(HUD 아이템 칸); 확인하면 `UseItem`을 보내고 코어는 수락(`heals` 빈 배열, 소모·딜레이 적용).
- **텔레포트로 구멍·경계 밖 착지**: 실패(F4) — 장외로 옮겨지지 않는다(Destructible Terrain Rule 4a의 착지 검사는 실패로 처리).
- **부스터 + 장외**: 장외 규칙 그대로(탈락).
- **앵커 상태에서 장외로 직접 이동**: 장외는 막지 못함.
- **공격형을 골랐는데 턴 넘기기**: 아이템은 쓰이지 않음(소모·딜레이 없음). **정밀 조준은 이미 소모되어** 넘기기 비용 26.
- **흙벽 자리에 적이 서 있음**: 그 탱크가 있는 칸의 꼭짓점은 올리지 않아 벽에 홈이 생긴다(F4 — Destructible Terrain).
- **같은 자리에 흙벽을 거듭 쌓음**: 높이 상한 6,000 cm까지(Destructible Terrain F4).
- **위치 교환 대상이 그 사이 탈락**: 명령 시점에 검사 — `ItemUnavailable`.
- **노아이템 랭크**: 아이템 UI 자체가 없음.

## Dependencies (의존성)

**상위 (Upstream):** Turn Delay Economy, Damage, Health & Elimination, Character & Weapon Archetypes, Tank Movement, Destructible Terrain, Deterministic Simulation Core.

**하위 (Downstream):** CPU AI, Menus & Local Match Lobby, Contextual HUD(아이템 칸), Ranking, Account, 상점 UI.

**이 GDD가 요구하는 다른 문서 변경 (2026-12-02 반영):**
- 코어 Rule 4 — `UseItem`에 `targetIndex`; 위치 교환 검증 코드.
- Destructible Terrain Rule 4·F4 — 다른 탱크가 서 있는 칸의 꼭짓점은 올리지 않음(사용자 결정 2026-12-02); Rule 4a — 텔레포트 착지는 `OffStage`면 실패.
- Damage Rule 8 — (a0) 텔레포트 착지(F4)를 (a) 앞에.
- Aiming Rule 12 — 안내형 착탄 표식은 `ticks` 안에 착탄할 때만(정밀 조준 150).
- Match Setup 코드 11 — 같은 ID 3칸 이상.
- CPU AI Rule 12k — 위치 교환은 대상 지정이 생겼지만 CPU 로드아웃에서는 계속 뺌; 로드아웃 무작위는 같은 아이템 2칸까지.
- Registry — `items`(ID 표), 가격, `item_bp_*`, 골드 상수, `loadout_price_cap`, `loadout_same_item_max`, 텔레포트 상수, `friendly_gold_daily_cap`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `itemBp` 공격 / 방어 / 이동 | 1,000 / 500 / 1,500 | 500–2,000 | economy | 아이템 사용 비용 |
| 같은 아이템 최대 칸 | 2 | 1–3 | gate | 독주 조합 방지 |
| 파워 업 / 실드 | ×1.3 / ×0.7 | 1.1–1.5 / 0.5–0.9 | feel | 역전·버티기 크기 |
| 수리 키트 / 팀 수리 | 15% / 8% | 8–20 / 4–12 | economy | 회복량 |
| 팀 수리 반경 | 30 m | 15–40 | feel | 뭉치기 보상 |
| 관통 경로 | 12 m | 6–20 | feel | 엄폐 무력화 |
| 정밀 조준 가이드 | 150 tick | Aiming Tuning(`GUIDE_TICKS_PRECISION`)이 정본 | gate | 근거리 보조 |
| 텔레포트 비움 거리 / 밀기 | 10 m / 0.5 m × 10 | 6–15 / — | feel | 착지 공정성 |
| `LOADOUT_PRICE_CAP` | 450 | 400–600(400 미만이면 가장 싼 5칸 80 × 5도 못 채움) | economy | 랭크 아이템전 시간 투 윈 억제 — Alpha 지표: 랭크 아이템전 로드아웃 가격 합계 분포(신규 vs 고참) |
| 골드 상수 | F2 | — | economy | 획득 속도 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 사용 시 아이템 아이콘이 탱크 위에 크게 뜨고 Neutral Light 아이콘 + 종류별 **테두리 모양**(공격 각진 조준 표적·방어 방패·이동 화살촉 — Art Bible §4·§7.5) — 종류를 색으로 구분하지 않는다(색약 대응 — Settings Rules 6–7) + 효과음.
- 실드: 반투명 막, 앵커: 바닥 고정 고리, 텔레포트: 사라짐·나타남 섬광, 흙벽: 흙이 솟는 연출(Destructible Terrain Rule 11).
- 흙벽은 쓰기 전 설치 범위 미리보기(바닥 사각형).

## UI Requirements (UI 요구사항)

- HUD BR 구역에 아이템 칸 5개(남은 것만 활성 — HUD Rule 11). 기본 키 **4·5·6·7·8**(`Item1`–`Item5` — Input Rule 4, 재배치 가능). 휴대폰은 "아이템" 펼침 버튼(HUD Rule 1d).
- 위치 교환: 칸을 누르면 아군 초상화 선택(키보드: Tab/방향키 + Enter), 1:1이면 칸 비활성.
- 상점·보유함·로드아웃 화면(Alpha, 랭크 아이템전은 가격 합계 표시), 로컬 로비 로드아웃 선택(MVP).

## Game Feel (게임 감각)

- 아이템은 "카드를 내는" 느낌 — 사용 순간 짧은 연출(0.3초)과 큰 아이콘. 딜레이가 붙는 것이 예상 딜레이 숫자에 바로 보여야 선택이 된다.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 6(h), 7, F6
- `design/gdd/turn-delay-economy.md` — Rules 3, 4a, 5, F1; `design/gdd/damage-health-elimination.md` — Rules 7a, 8, 10a, F2
- `design/gdd/ballistics.md` — Rules 12, 14; `design/gdd/character-weapon-archetypes.md` — validation
- `design/gdd/destructible-terrain.md` — Rules 4, 4a, 5, F4; `design/gdd/tank-movement.md` — Rules 5, 7
- `design/gdd/aiming.md` — Rules 3a, 8, 11, 12; `design/gdd/cpu-ai.md` — Rules 12h–12k
- `design/gdd/practice-mode.md` — Rule 13; `design/gdd/tutorial.md` — Rule 13, 강좌 D
- `design/gdd/match-setup-roster.md` — Rule 1, 코드 11; `design/gdd/menus-local-lobby.md` — Rules 4, 9b
- `design/gdd/contextual-hud.md` — Rules 1d, 11; `design/gdd/input.md` — Rule 4; `design/gdd/ban-pick-phase.md`; `design/gdd/game-concept.md` — Business Model

## Acceptance Criteria (인수 기준)

수치 AC는 1:1(`scalingN` 2, 피해 배율 ×10, 표준 기체 maxHp 2,500) 기준.

**Rules 0–3 — 효과**
- **GIVEN** 파워 업 + 직격(B 28 → 280, MISS), **THEN** 피해 280 × 1.3 = 364.
- **GIVEN** 실드 상태에서 GREAT로 원본 280, **THEN** 280 × 0.75 × 0.7 = 147.
- **GIVEN** 듀얼 샷, **THEN** 두 번째 탄이 첫 탄 30 tick 뒤 같은 조준으로 발사되고, 한 비행으로 판정 1회·한 사격 피해 상한 적용. **GIVEN** `Fire(special)` + 듀얼 샷, **THEN** `ItemUnavailable`.
- **GIVEN** 빅 붐 + `craterR` 7,000 mm, **THEN** 10,500 mm; 위성 레이저 `beamHitRadius` 3,000 → 4,500.
- **GIVEN** 윈드 브레이커, 바람 8, 토네이도 진입, **THEN** 바람 가속 0, 토네이도 효과는 그대로.
- **GIVEN** 정밀 조준, 150 tick 안에 착탄하는 사격 / 220 tick에 착탄하는 사격, **THEN** 착탄 표식 있음 / 150 tick까지 선만, 표식 없음; 가이드 끔 매치에서도 그 턴 선이 그려진다.
- **GIVEN** 앵커 상태, 충격파 직격과 10 m 낙하, **THEN** 밀리지 않고 낙하 피해 0; 구멍 위로 직접 이동하면 탈락.
- **GIVEN** 실드·앵커를 쓴 뒤, **THEN** 내 다음 턴 시작에서 효과가 끝난다(코어 `ends` 0); 연습에서는 Practice Rule 13 시점.
- **GIVEN** 팀 수리, 아군 A 30.000 m / B 30.001 m(3D 중심 간), **THEN** A만 8% 회복.
- **GIVEN** 흙벽, 벽 사각형 안에 적 탱크, **THEN** 그 탱크 칸의 꼭짓점 4개는 그대로이고 탱크 높이도 그대로; 나머지 꼭짓점은 +800 cm; 벽 두께(2 m, 꼭짓점 3줄)가 탱크 칸(1 m)보다 한 줄만 넓어, 그 탱크는 벽 두께 방향 한쪽으로 언제나 평지로 나갈 수 있다(갇힘 없음).
- **GIVEN** 부스터, **THEN** 이번 턴 이동량이 기체 이동량의 2배. **GIVEN** 점프 팩, **THEN** 85° 넘는 벽을 오르고 절벽 낙하 피해 0.

**Rules 4–7 / F1**
- **GIVEN** 72 비용 턴에 파워 업, 적 명중, **THEN** 딜레이 +63.
- **GIVEN** 정밀 조준 사용 후 턴 넘기기, **THEN** 딜레이 26, 아이템 소모. **GIVEN** 파워 업만 고르고 넘기기, **THEN** 20, 소모 없음.
- **GIVEN** 한 턴에 아이템 두 번 사용 시도, **THEN** 두 번째는 `ItemUnavailable`.
- **GIVEN** 연습 매치에서 수리 키트 사용, **THEN** 남은 수가 줄지 않는다.
- **GIVEN** 파워 업을 고른 채 마감 자동 발사, **THEN** 그 `Fire`에 파워 업이 실린다.

**Rule 5a — 위치 교환**
- **GIVEN** 2:2, 살아 있는 아군 지정, **THEN** 두 탱크의 (x, z)가 바뀌고 y = H, 내 남은 이동량 그대로, 대상 아군의 효과·체력 그대로.
- **GIVEN** 대상이 나 자신 / 적 / 탈락 아군 / `targetIndex` 9, **THEN** `ItemUnavailable` ×3 / `ValueOutOfRange`. **GIVEN** 1:1, **THEN** 칸 비활성, 명령은 `ItemUnavailable`.

**Rules 8–11 — 로드아웃**
- **GIVEN** 로드아웃 6칸 / 같은 ID 3칸 / 모르는 ID 15, **THEN** `LoadoutInvalid`(Match Setup 코드 11). **GIVEN** 같은 ID 2칸, **THEN** 받아들여짐.
- **GIVEN** 노아이템 랭크, **THEN** 아이템 칸이 없고 비어 있지 않은 로드아웃은 `LoadoutInvalid`.
- **GIVEN** 로컬 로비, **THEN** 재화 없이 15종 중 5칸 자유 선택(같은 아이템 2칸까지); CPU "무작위" 로드아웃에 정밀 조준·위치 교환·같은 아이템 3칸이 없다.
- **GIVEN** 랭크 아이템전, 가격 합계 450 / 460, **THEN** 대기열 진입 가능 / 불가.
- **GIVEN** 관통탄, 지형 속 경로 약 10 m인 벽(Ballistics AC Rule 12의 시험 벽), **THEN** 벽을 지나 반대편에 착탄; 경로가 12 m를 넘으면 들어간 지점에서 폭발.

**F4 — 텔레포트**
- **GIVEN** 텔레포트 탄이 경계 밖 / 포신 막힘, **THEN** 이동 없음, 아이템 소모, 딜레이 적용.
- **GIVEN** 착탄이 적 탱크에서 +x 방향 7 m(축 정렬), **THEN** +x로 3.0 m 밀어 10 m 지점에 착지, y = H.
- **GIVEN** 탄이 구멍으로 떨어짐(기록 `OutOfBounds`) / 구멍 가장자리 경사면에 맞아 `OffStage(P)`(10 m 안 탱크가 있어도), **THEN** 실패 / 실패.
- **GIVEN** 착탄 주위 5 m 안에 탱크 둘이 겹쳐 10번 탐색이 모두 실패, **THEN** 실패.

**Rules 12–15 / F2 (Alpha)**
- **GIVEN** 사람 8명 4:4 승리, 활약 상한, **THEN** 170골드; 사람 2명 1:1 승리·활약 상한 → (20 + 30) + 30 = 80; 혼자 + CPU 7 승리·활약 상한 → 65.
- **GIVEN** 1:1 패배, 활약 0, **THEN** 25; 친선전이면 12.
- **GIVEN** 같은 상대 계정 집합과 그날 6번째 친선전, **THEN** 0. **GIVEN** 중도 이탈, `Fire` 0회, 또는 시간초과·넘기기 턴 50% 이상, **THEN** 0.
- **GIVEN** 골드 현금 구매 시도(API), **THEN** 존재하지 않음.

**Rule 16**
- **GIVEN** 적 클라이언트, **THEN** 내 로드아웃 정보가 없고, 내가 실드를 쓰면 실드 표시는 보인다.

## Open Questions (미해결 질문)

- ~~유료 구매 연동~~ → 결정(2026-11-12): 유료는 스킨·패스만.
- ~~수리 키트 독주~~ → 결정(2026-12-02): 같은 아이템 2칸까지.
- ~~랭크 아이템전 시간 투 윈~~ → 결정(2026-12-02): 로드아웃 가격 상한(450, Alpha 통계로 조정).
- ~~정밀 조준 범위~~ → 결정(2026-12-02): 150 tick, 그 안 착탄만 표식.
- ~~흙벽 공격 악용~~ → 결정(2026-12-02): 다른 탱크 칸은 올리지 않음.
- **아이템 15종의 수치** — 파워 업 1.3, 실드 0.7, 수리 15% 등은 첫 제안. 아이템전 자동 대전 통계로 조정.
- **아이템전/노아이템전 랭크 점수** — 분리(제안) vs 공유. Ranking GDD.
- **포트리스 원본과의 대응** — 사용자가 원하는 포트리스 아이템 목록이 따로 있으면 이 표를 그에 맞춰 교체.
