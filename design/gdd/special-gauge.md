# 필살기 게이지 (Special Gauge)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 5 (Comeback Window), Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard)

## Summary (요약)

필살기 게이지는 0–100이며 100이 되면 필살기를 한 번 쏠 수 있고, 쏘면 0이 된다. 게이지는
**적에게 준 피해**(상대 최대체력 1%당 1.2)와 **적 탄에 대한 방어 성공**(PERFECT +8%, GREAT +4%)으로 찬다.
역전을 위해 **내 체력이 30% 이하이면 모든 게이지 획득이 ×1.5**가 된다(사용자 결정
2026-11-12). 값은 정수(0.01 단위)로 저장한다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Damage, Health & Elimination, Defense Timing Judgement, Information Visibility`

## Overview (개요)

필살기는 매치의 큰 사건이다: 가장 강하고 가장 무겁다(딜레이 110). 게이지가 "잘 맞히는 사람"
에게만 차면 이기는 쪽이 더 이기게 된다. 그래서 두 가지 길을 더한다. 방어를 잘하는 사람(상대
턴의 실력, Pillar 2)에게도 차고, 몰리는 사람(체력 30% 이하)은 더 빨리 찬다(Pillar 5). 받은
피해 자체로는 차지 않는다 — 맞기만 해서는 필살기가 오지 않고, 몰린 상태에서도 맞히거나
막아야 빨리 찬다. 이 GDD는 게이지 값, 획득 규칙, 사용 규칙, 공개 범위를 정한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**값**

1. **저장.** 참가자마다 `gauge`(정수, 0–10,000, **0.01 단위** — 화면 100.00 = 10,000).
   `MatchState`에 있고 해시된다. 매치 시작 시 0. 턴이 지나도 줄지 않는다.
2. **상한.** 10,000을 넘는 획득은 버린다.

**획득 (Finalize의 gauge 단계, 코어 Rule 8)**

3. **적 피해.** 그 턴의 피해 이벤트(Damage Rule 9) 중 `relation = Enemy`인 것마다, 귀속된
   참가자(`creditTo`)가 `dealt × 12,000 / 대상 maxHp`(내림)를 얻는다(F1) — 상대 최대체력 1%당
   1.20. 직격·스플래시·레이저·낙하·장외(`RingOut`) 모두 포함한다. 아군·자신에게 준 피해는 0.
4. **방어 성공.** 그 턴에 **적의 탄**에 대해 판정한 참가자가 PERFECT면 +800, GREAT면 +400(사람·CPU 같은 규칙,
   Defense Timing Judgement Rule 5). 아군 탄에 대한 판정은 0(사용자 결정 2026-11-23 — 아군 스플래시로 게이지를 모으는 악용 방지). MISS는 0. 판정이 있었지만 그 비행에서 실제 피해를 받지 않았으면
   (대상이 이미 탈락 등) 0.
5. **위기 가속 (사용자 결정).** 게이지를 얻는 순간 그 참가자의 체력이 최대체력의 30% 이하이면
   그 획득량에 ×1.5(`LOW_HP_GAUGE_BP` 15,000)를 곱한다(F2). 판단 시점의 체력은 **그 턴 피해 단계가
   끝난 뒤**의 값이다(이번 턴에 맞아서 30% 이하가 됐어도 적용).
6. **탈락자.** 그 턴의 피해 단계에서 탈락한 참가자는 게이지를 얻지 않는다.
7. **순서.** gauge 단계 안에서: (a) 이번 턴 행동자가 필살기를 썼으면 그 게이지를 0으로; (b) 피해
   이벤트 순서대로 적 피해 획득; (c) 참가자 index 순으로 방어 성공 획득. 각 획득에 Rule 5 적용,
   그때마다 상한 적용.

**사용**

8. **조건.** `gauge = 10,000`일 때만 필살기 슬롯을 고를 수 있고(Aiming Rule 3), `Fire`의 필살기
   명령도 이때만 유효하다(코어 검증). 미리 준비 중에 게이지가 차면 다음 턴에 고를 수 있다.
9. **소비.** 필살기로 쏜 턴의 gauge 단계에서 0이 된다(Rule 7 a). 그 필살기가 준 피해로 바로
   다시 차기 시작한다.

**공개**

10. 게이지 값은 **Team**(Information Visibility). 적은 보지 못한다. 필살기를 쏘는 순간 "게이지가
    가득 찼었다"는 사실은 드러난다(Information Visibility Rule 8). 게이지가 가득 찼다는 표시도 적에게는
    보이지 않는다.

### States and Transitions (상태와 전이)

| 상태 | 조건 | 나가는 곳 |
|---|---|---|
| `Charging` | gauge < 10,000 | `Ready`(10,000 도달) |
| `Ready` | gauge = 10,000 | `Charging`(필살기 사용 → 0) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `gauge`를 `MatchState`에, Finalize gauge 단계, 필살기 명령 검증 |
| Damage, Health & Elimination | 피해 이벤트(relation, dealt, creditTo), 피해 단계 후 체력 |
| Defense Timing Judgement | 등급 → 보너스 |
| Aiming | 필살기 선택 가능 여부 |
| Character & Weapon Archetypes | 필살기 무기 |
| Information Visibility | Team 등급 |
| Contextual HUD | 내·아군 게이지 바, Ready 연출, 위기 가속 표시 |
| CPU AI | 필살기 사용 판단(자기 게이지·아군 게이지만 앎) |

## Formulas (공식)

The gauge_from_damage formula is defined as:

`gain = floor(dealt × GAUGE_PER_HP_RATIO / targetMaxHp)`, `GAUGE_PER_HP_RATIO = 12,000`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| dealt | int32 | 0–2,875 | calculated (Damage 이벤트) | 실제로 깎인 체력(상한에 걸리면 0일 수 있음 — gain 0) |
| targetMaxHp | int32 | 531–2,875 | calculated (Match Setup) | 맞은 적의 최대체력 |
| GAUGE_PER_HP_RATIO | int32 | 12,000 | data file | 최대체력 100%당 120.00 |
| gain | int32 | 0–12,000 | calculated | 0.01 단위 획득량(상한 전) |

**Output Range:** 최대체력 1%를 깎으면 120(=1.20). 인원 수·기체 등급과 무관하게 "상대 체력 비율"로 같다.
**Example:** 1:1 B 28 직격 280 → 표준 적(2,500) → 280 × 12,000 / 2,500 = 1,344(13.44). 약 7.5방에 가득. (MVP 타이탄 헤비 셸 B 20 직격 200 → 960, 약 10.4방.)

The low_hp_boost formula is defined as:

`if hp × 10 ≤ maxHp × 3: gain ← floor(gain × LOW_HP_GAUGE_BP / 10,000)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hp, maxHp | int32 | — | state | 획득자의 현재·최대 체력(피해 단계 후) |
| LOW_HP_THRESHOLD | — | 30% | data file | 위기 기준(정수 비교 hp×10 ≤ maxHp×3) |
| LOW_HP_GAUGE_BP | int32 | 15,000 | data file | ×1.5 |

**Output Range:** 위기 상태에서 적 피해 1%당 1.80, PERFECT +12, GREAT +6.
**Example:** 위 1,344 획득자가 체력 700/2,500(28%) → 2,016(20.16).

The defense_bonus formula is defined as:

`bonus = 800 (PERFECT) / 400 (GREAT) / 0 (MISS)`, 이후 low_hp_boost 적용

**Output Range:** 0–1,200.
**Example:** 체력 40%에서 PERFECT → 800; 체력 25%에서 PERFECT → 1,200.

## Edge Cases (예외 상황)

- **한 발이 적 둘을 맞힘**: 각 이벤트마다 따로 계산해 더한다.
- **스플래시로 적과 아군을 동시에 맞힘**: 적 몫만 획득. 아군 피해는 0이고 감점도 없다.
- **과잉 피해**: `dealt`는 실제로 깎인 양이라 남은 체력 이상은 세지 않는다.
- **장외 탈락시킴**: `RingOut`의 `dealt` = 남은 체력 전부 → 그만큼 획득.
- **이번 턴에 맞아 30% 이하가 됨 + 반격 없음**: 그 턴에 얻을 게이지(방어 성공 등)에 바로 ×1.5.
- **게이지 9,990에서 필살기 선택 시도**: 불가. 10,000 정확히 필요.
- **필살기로 적을 맞혀 게이지가 다시 참**: 0으로 만든 뒤 획득하므로 정상(Rule 7).
- **CPU의 방어 성공**: 사람과 같이 보너스.
- **자기 탄의 낙하·장외로 적이 탈락**: 크레이터를 판 사격자에게 귀속되므로 정상 획득(Destructible Terrain Rule 8).

## Dependencies (의존성)

**상위 (Upstream):**
- Damage, Health & Elimination — 피해 이벤트.
- Defense Timing Judgement — 등급.
- Information Visibility — 공개 등급.

**하위 (Downstream):**
- Aiming(필살기 선택), CPU AI(사용 판단), Contextual HUD, Hit Feel & VFX(Ready·필살기 연출).

**이 GDD가 요구하는 다른 문서 변경:** 없음(코어 Rule 8의 gauge 단계, Damage Rule 9 이벤트와 일치). 컨셉의 "1%당 1.2" 유지.

## Visual/Audio Requirements (시각/청각 요구사항)

- 게이지가 가득 차면 내 탱크에 발광(아군 화면에서만), Ready 효과음(나만).
- 위기 가속 중에는 게이지 바가 붉게 맥동.
- 필살기 발사: 전용 컷인 연출(짧게, 0.6초 이하 — 턴 템포 유지).

## UI Requirements (UI 요구사항)

- 내 게이지 바(소수점 없이 정수 %), 아군 게이지 바. 적 게이지는 표시 없음.
- 위기 가속 상태 아이콘("×1.5").

## Game Feel (게임 감각)

- 몰린 상태에서 게이지가 눈에 띄게 빨리 차는 것이 "아직 끝나지 않았다"는 느낌을 줘야 한다(Pillar 5).

## Cross-References (상호 참조)

- `design/gdd/damage-health-elimination.md` — Rules 8–9
- `design/gdd/defense-timing-judgement.md` — Rule 5
- `design/gdd/deterministic-simulation-core.md` — Rules 8, 14
- `design/gdd/information-visibility.md` — Rules 3, 8

## Acceptance Criteria (인수 기준)

**Rule 3 / gauge_from_damage**
- **GIVEN** 1:1, 표준 적에게 280 피해, **THEN** 공격자 게이지 +1,344.
- **GIVEN** 4:4 경량 적(531)에게 53 피해, **THEN** +1,197(내림). 아군에게 준 피해는 0.

**Rule 4–5 / defense_bonus, low_hp_boost**
- **GIVEN** 체력 40%, PERFECT, **THEN** +800; **GIVEN** 체력 30% 정확히, PERFECT, **THEN** +1,200.
- **GIVEN** 이번 턴 피해로 체력이 50% → 25%가 되고 GREAT, **THEN** +600.

**Rules 7–9**
- **GIVEN** 게이지 10,000에서 필살기로 적에게 최대체력 20% 피해, **THEN** 턴 후 게이지 2,400.
- **GIVEN** 게이지 9,999, **WHEN** 필살기 `Fire`, **THEN** 코어가 명령을 거부한다.
- **GIVEN** 게이지 9,500에서 1,344 획득, **THEN** 10,000(넘친 844는 버림).

**Rule 10**
- **GIVEN** 2:2 온라인, **THEN** 적 클라이언트 메시지에 게이지 값·Ready 여부가 없다; 아군 클라이언트에는 있다.

**결정론**
- **GIVEN** 같은 매치를 서버·웹·에디터에서 재현, **THEN** 매 턴 모든 게이지 값이 같다(정수 연산).

## Open Questions (미해결 질문)

- **위기 기준 30%와 ×1.5** — 첫 값. 역전이 너무 잦으면(자동 대전 통계) 25%·×1.3 등으로.
- **필살기 컷인 길이** — 4:4에서 필살기가 잦으면 템포가 느려질 수 있음. 설정에서 짧게/끄기.
