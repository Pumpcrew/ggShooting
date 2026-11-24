# 필살기 게이지 (Special Gauge)

> **상태 (Status)**: Approved (first review 2026-11-23: NEEDS REVISION → revised; reduced-scope check 2026-11-24 → fixes applied)
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-24
> **최종 검증 (Last Verified)**: 2026-11-24
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 5 (Comeback Window), Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard)

## Summary (요약)

필살기 게이지는 화면에서 0–100%(저장 0–10,000, 0.01 단위 정수)이며 가득 차면 필살기를 한 번 쏠 수 있고,
쏘면 0이 된다. 게이지는 **적에게 준 피해**(상대 최대체력 1%당 1.20, 한 사격에서 적 한 명당 최대 60.00)와
**적 탄에 대한 방어 성공**(PERFECT +8.00, GREAT +4.00)으로 찬다. 역전을 위해 **내 체력이 30% 이하이고
우리 팀이 체력 비율로 뒤지거나 같으면 모든 게이지 획득이 ×1.5**가 된다(사용자 결정 2026-11-12, 2026-11-23).
게이지 값은 **Team** 정보다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Damage, Health & Elimination, Defense Timing Judgement, Information Visibility`

## Overview (개요)

필살기는 매치의 큰 사건이다: 가장 강하고 가장 무겁다(딜레이 110). 게이지가 "잘 맞히는 사람"
에게만 차면 이기는 쪽이 더 이기게 된다. 그래서 두 가지 길을 더한다. 방어를 잘하는 사람(상대
턴의 실력, Pillar 2)에게도 차고, 뒤지는 쪽의 몰린 사람(체력 30% 이하)은 더 빨리 찬다(Pillar 5). 받은
피해 자체로는 차지 않는다 — 맞기만 해서는 필살기가 오지 않고, 몰린 상태에서도 맞히거나
막아야 빨리 찬다. 한 사격으로 얻는 양에는 적 한 명당 상한이 있어, 장외 한 번으로 필살기가 바로 차지는 않는다.
이 GDD는 게이지 값, 획득 규칙, 사용 규칙, 공개 범위를 정한다.

## Player Fantasy (플레이어 판타지)

"막고, 버티고, 한 방에 뒤집는다." 몰린 플레이어는 적의 포격을 PERFECT로 막을 때마다 게이지가 크게 오르는 것을
보고(위기 PERFECT +12.00, 피해 −50%), 버틴 시간이 곧 반격의 연료라는 것을 느낀다. 앞서는 쪽은 상대 게이지를
화면에서 볼 수 없으므로 "지금 차 있을까?"를 피해·판정 기록으로 읽어야 한다(Pillar 4 — 읽는 것은 실력).

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**값**

1. **저장.** 참가자마다 `gauge`(정수, 0–`GAUGE_MAX` 10,000, **0.01 단위** — 화면 100% = 10,000).
   `MatchState`에 있고 해시된다. 매치 시작 값은 Match Setup Rule 11을 따른다: 0, 또는 Local 매치의
   `initialGaugeOverride`(0–10,000 — 튜토리얼·연습 강좌 C 9,000). 턴이 지나도 줄지 않는다(감쇠 없음 — 의도).
2. **상한.** 10,000을 넘는 획득은 버린다. Ready를 쥐고 있는 동안 넘치는 획득이 버려지는 것이 보유의 비용이다.
3. **획득자.** `Human`·`Cpu` 참가자만 게이지를 얻는다. 연습 표적(`Target`, Practice Mode)은 얻지 않는다(값이 바뀌지 않음).

**획득 (Finalize의 gauge 단계, 코어 Rule 8)**

획득은 이번 Finalize의 피해 이벤트(Damage Rule 9: `target`, `creditTo`, `relation`, `grade`, `dealt`)만 읽는다.
"이번 Finalize"는 일반 턴의 Finalize와 연습 표적 사격의 Finalize(Practice Mode Rule 15) 모두를 말한다.

4. **적 피해 (F1).** 이번 Finalize의 이벤트 중 `relation = Enemy`인 것을 (`creditTo`, `target`) 쌍으로 묶어 `dealt`를
   더한다. 쌍마다 `creditTo`는 `min(floor(Σdealt × GAUGE_PER_HP_RATIO / maxHp_t), floor(GAUGE_PER_HP_RATIO × CREDIT_CAP_BP / 10,000))`를
   얻는다 — 상대 최대체력 1%당 1.20, **한 사격에서 적 한 명당 최대체력 50%까지**(최대 6,000 — 사용자 결정 2026-11-23,
   장외 한 번으로 즉시 Ready 방지). 직격·스플래시·레이저·낙하·장외(`RingOut`) 모두 포함하며, 낙하·장외의 귀속은 Damage
   Rule 9와 Destructible Terrain Rule 8을 따른다. `relation`이 `Ally`·`Self`인 이벤트는 0이고 감점도 없다.
5. **방어 성공 (F3).** 참가자 t마다, 이번 Finalize의 이벤트 중 `target = t`, `relation = Enemy`, `grade ∈ {Perfect, Great}`,
   `dealt > 0`인 것이 하나라도 있으면 t는 그 등급의 보너스를 **한 번** 얻는다: PERFECT `DEFENSE_GAUGE_PERFECT` +800,
   GREAT `DEFENSE_GAUGE_GREAT` +400(사람·CPU 같은 규칙, Defense Timing Judgement Rule 5). 한 비행의 판정은 하나이므로
   (Defense Timing Judgement Rule 2) 다연발로 여러 번 맞아도 한 번이다. 아군 탄(`relation = Ally`)·자기 탄·`grade = None`
   (낙하 등 판정 없는 피해)·MISS는 0(사용자 결정 2026-11-23 — 아군 스플래시로 게이지를 모으는 악용 방지). 연습 표적의
   사격은 표적이 팀 B이므로 Enemy다.
6. **위기 가속 (F2, 사용자 결정 2026-11-12, 2026-11-23).** 게이지를 얻는 순간 그 참가자가 **위기**이면 그 획득량에
   ×1.5(`LOW_HP_GAUGE_BP` 15,000)를 곱한다. 위기 = (a) 자기 체력이 최대체력의 30% 이하 **그리고** (b) 자기 팀의 체력
   비율이 상대 팀 이하(Damage F3의 `teamHp`/`teamMax` 비교, int64). (a)·(b) 모두 **그 Finalize의 피해 단계가 끝난
   뒤**의 값으로 판단한다(이번에 맞아서 30% 이하가 됐어도 적용). 탈락한 팀원은 hp 0으로 `teamHp`에 더해지고 maxHp는
   `teamMax`에 남는다(Damage F3). 상대 팀이 이번 Finalize에서 전멸하면 (b)는 거짓이다(곧 승리 단계라 결과는 같다). 1:1에서
   (b)는 "내 체력 비율 ≤ 상대 비율"이므로 둘 다 몰렸을 때는 더 몰린 쪽만 가속된다(의도 — 뒤진 쪽의 기회). 연습 매치에서는 `hp`가 줄지 않으므로(Practice Mode Rule 9)
   위기가 되지 않는다 — 사실상 꺼진다.
7. **탈락자.** 그 Finalize의 피해 단계에서 탈락한 참가자는 게이지를 얻지 않는다(자기 탄에 탈락한 공격자 포함).
8. **순서와 내림.** gauge 단계 안에서: (a) Finalize하는 `Fire`의 무기가 필살기면 그 `Fire`의 공격자 게이지를 0으로(공격자가 이번에 탈락했어도 적용 — Rule 7은 획득만 막는다);
   (b) 적 피해 획득 — (`creditTo`, `target`) 쌍을 각 쌍의 첫 이벤트 순서대로; (c) 참가자 index 순으로 방어 성공 획득.
   획득마다 F1(또는 F3) → F2(×1.5, 내림) → 상한 순으로 적용한다. 획득은 모두 0 이상이라 (b)·(c)의 순서는 결과에 영향이
   없고 트레이스용이다.

**사용**

9. **조건.** 필살기 슬롯은 **내 `ViewFor`의 `gauge = 10,000`인 동안 언제든**(미리 준비 중 포함) 고를 수 있다(Aiming Rule 3).
   `Fire`의 필살기 명령은 이때만 유효하다(코어 Rule 4 검증, `WeaponUnavailable`). 게이지는 내 필살기로만 줄어들므로,
   미리 준비 중 고른 필살기가 내 턴에 무효가 되는 일은 정상 흐름에서는 없다(Aiming의 되돌림은 방어 코드).
10. **소비.** 필살기로 쏜 `Fire`의 Finalize gauge 단계에서 0이 된다(Rule 8 a). 그 필살기가 준 피해로 바로
    다시 차기 시작한다(적 한 명당 상한은 같다).

**공개**

11. **Team (사용자 결정 2026-11-23 — 심리의 여지를 위해).** 게이지 값과 Ready 여부는 **Team**(Information Visibility
    Rule 3)이다. 적에게 전송하지 않고 표시하지 않는다. 필살기를 쏘는 순간 "게이지가 가득 찼었다"는 사실은
    드러난다(Information Visibility Rule 8). **알려진 한계:** 피해량·귀속·판정 등급·최대체력이 Public이므로 적의 게이지는
    공개 정보만으로 계산할 수 있다. 숨기는 것은 표시이고, 그것을 읽어 내는 것은 플레이어의 실력이다(Pillar 4). CPU는
    자기 `ViewFor`의 공개 정보로만 적 게이지를 추정한다(CPU AI Rules 1, 9).

### States and Transitions (상태와 전이)

| 상태 | 조건 | 나가는 곳 |
|---|---|---|
| `Charging` | gauge < 10,000 | `Ready`(10,000 도달) |
| `Ready` | gauge = 10,000 | `Charging`(필살기 `Fire`의 Finalize → 0) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `gauge`를 `MatchState`에, Finalize gauge 단계(Rule 8), 필살기 명령 검증 |
| Damage, Health & Elimination | 피해 이벤트(target, creditTo, relation, grade, dealt), 피해 단계 후 체력, F3 team_hp |
| Defense Timing Judgement | 등급(이벤트의 grade) → 보너스; 필살기 컷인과 마감(Rules 9, 13) |
| Match Setup & Roster | 시작 값, `initialGaugeOverride`(Rule 11) |
| Practice Mode | 표적 사격 Finalize, hp 불변으로 위기 꺼짐, 표적은 게이지 없음 |
| Aiming | 필살기 선택 가능 여부 |
| Character & Weapon Archetypes | 필살기 무기, 기체 등급(hpBp)에 따른 충전 속도 |
| Turn Delay Economy | 필살기 딜레이 110 |
| Items | 공격형 아이템 + 필살기(Items Rule 6, 한 사격 상한) |
| Information Visibility | Team 등급 |
| Contextual HUD | 내·아군 게이지 바(내림 %), Ready 연출, 위기 가속 표시 |
| Hit Feel & VFX | Ready 발광, 필살기 컷인(Rule 14) |
| CPU AI | 필살기 사용 판단(자기·아군 게이지, 적 게이지는 공개 정보로 추정) |

## Formulas (공식)

### F1 — gauge_from_damage

The gauge_from_damage formula is defined as:

`gain = min(floor(Σdealt(c, t) × GAUGE_PER_HP_RATIO / maxHp_t), GAIN_CAP)`, `GAIN_CAP = floor(GAUGE_PER_HP_RATIO × CREDIT_CAP_BP / 10,000)` = 6,000

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| Σdealt(c, t) | int32 | 0–2,875 | calculated (Damage 이벤트) | 이번 Finalize에서 c가 적 t에게 실제로 깎은 체력 합 |
| maxHp_t | int32 | 531–2,875 | calculated (Match Setup) | 맞은 적의 최대체력 |
| CREDIT_CAP_BP | int32 | 5,000 | data file | 한 사격·적 한 명당 인정 상한(최대체력 50% — 상한을 획득량에 걸어 모든 maxHp에서 정확히 6,000) |
| GAUGE_PER_HP_RATIO | int32 | 12,000 | data file | 최대체력 100%당 120.00 |
| gain | int32 | 0–6,000 | calculated | 0.01 단위 획득량(F2·게이지 상한 전) |

**Output Range:** 최대체력 1%를 깎으면 120(=1.20), 한 사격에서 적 한 명당 최대 6,000. 인원 수와 무관하게 "상대 체력 비율"로 같다
(곱 최대 2,875 × 12,000 = 34.5M, int32 안).
**Example (MVP, 1:1, 전탄 직격·판정 MISS·단일 대상):**

| 무기 (주무기) | 표준 적(2,500) 1회 → 가득까지 | 중량 적(2,875) 1회 → 가득까지 |
|---|---|---|
| 노바 | 1,920 → 6회 | 1,669 → 6회 |
| 타이탄 (B 20, 직격 200) | 960 → 11회 | 834 → 12회 |
| 루멘 | 2,208 → 5회 | 1,920 → 6회 |
| 실바 | 1,680 → 6회 | 1,460 → 7회 |

실전에서는 판정이 피해를 줄인다(타이탄 직격에 PERFECT → 100 → 480). 평균 사격(σ 4 m)으로는 노바·실바 약 10회, 타이탄 13회,
루멘 14회. 체력이 가득한 표준 적을 장외로 보내면 Σdealt 2,500 → 12,000 → 상한 6,000(4:4 경량 적 531도 정확히 6,000).

### F2 — low_hp_boost

The low_hp_boost formula is defined as:

`crisis = (hp × 10 ≤ maxHp × 3) ∧ (teamHp(own) × teamMax(opp) ≤ teamHp(opp) × teamMax(own))`; `if crisis: gain ← floor(gain × LOW_HP_GAUGE_BP / 10,000)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hp, maxHp | int32 | 0–2,875 | state | 획득자의 현재·최대 체력(피해 단계 후) |
| teamHp, teamMax | int32 | 0–2,875 / 2,124–2,875 | Damage F3 | 팀 현재·최대 체력 합(곱은 int64) |
| LOW_HP_THRESHOLD | — | 30% | data file | 위기 기준(정수 비교 hp×10 ≤ maxHp×3) |
| LOW_HP_GAUGE_BP | int32 | 15,000 | data file | ×1.5 |
| gain (결과) | int32 | 0–9,000 | calculated | 상한 전 |

**Output Range:** 위기에서 적 피해 1%당 1.80(한 명당 최대 9,000), PERFECT 1,200, GREAT 600.
**Example:** 1:1, 타이탄 직격 960 획득자가 체력 700/2,500(28%)이고 상대 비율이 더 높음 → 1,440. 2:2에서 체력 350/1,250(28%)이지만 우리 팀 비율이 앞섬 → 960.

### F3 — defense_bonus

`bonus = DEFENSE_GAUGE_PERFECT 800 (PERFECT) / DEFENSE_GAUGE_GREAT 400 (GREAT) / 0`, 참가자당 Finalize당 한 번, 이후 F2 적용

**Output Range:** 0–1,200.
**Example:** 체력 1,000/2,500에서 PERFECT → 800; 750/2,500(팀 뒤짐)에서 PERFECT → 1,200.

## Edge Cases (예외 상황)

- **한 발이 적 둘을 맞힘**: 쌍마다 따로 계산해 더한다(각각 상한 6,000). 필살기로 적 둘을 크게 맞히면 바로 다시 찰 수 있다 — 딜레이 110이 대가(의도).
- **다연발 여러 발이 같은 적에게**: `dealt`를 합친 뒤 한 번 내림하고 상한을 적용한다.
- **스플래시로 적과 아군을 동시에 맞힘**: 적 몫만 획득. 아군 피해는 0이고 감점도 없다.
- **과잉 피해**: `dealt`는 실제로 깎인 양이라 남은 체력 이상은 세지 않는다(마무리 사격은 적게 참 — 킬 스틸 동기 없음).
- **장외 탈락시킴**: `RingOut`의 `dealt` = 남은 체력 전부, 단 인정은 그 적 최대체력 50%까지(Rule 4).
- **이번 턴에 맞아 30% 이하가 됨 + 반격 없음**: 팀이 뒤지거나 같으면 그 Finalize의 방어 보너스에 바로 ×1.5.
- **수리 키트로 30% 위로 회복**: 다음 획득부터 가속이 꺼진다 — 회복할지 가속을 유지할지는 플레이어의 선택.
- **게이지 9,990에서 필살기 선택 시도**: 불가. 10,000 정확히 필요. 화면은 99%(내림).
- **필살기로 적을 맞혀 게이지가 다시 참**: 0으로 만든 뒤 획득하므로 정상(Rule 8).
- **필살기 사용자가 같은 Finalize에서 방어 보너스도 받음**: 없다 — 자기 `Fire`에는 적 탄 판정이 없다. 연습 표적 사격 Finalize는 필살기가 아니다(표적은 주무기).
- **CPU의 방어 성공**: 사람과 같이 보너스.
- **자기 탄의 낙하·장외로 적이 탈락**: 크레이터를 판 사격자에게 귀속되므로 정상 획득(Destructible Terrain Rule 8).
- **자기 탄에 공격자가 탈락**: 그 Finalize의 획득 없음(Rule 7).
- **공격형 아이템 + 필살기**: 한 사격 상한(Damage Rule 7a)에 걸린 피해만큼만 찬다.
- **연습 매치**: 위기 가속 없음, 표적 사격에 대한 내 PERFECT는 +800, 표적은 게이지 없음. 표적 사격은 주무기라 `cutInMs` 0.
- **기체 등급**: 무기 예산이 피해를 `hpBp`로 정규화하므로 딜레이 1당 게이지는 경량이 중량보다 약 1.33배 빠르다(Archetypes의 딜레이 1당 기대 피해 efficiency 노바 4.05, 타이탄 3.07 — 표준 적 기준 게이지 약 19.4 / 14.7) — 의도된 개성(사용자 결정 2026-11-23), 자동 대전으로 감시.

## Dependencies (의존성)

**상위 (Upstream):**
- Damage, Health & Elimination — 피해 이벤트, F3 team_hp.
- Defense Timing Judgement — 등급.
- Match Setup & Roster — 시작 값.
- Information Visibility — 공개 등급.

**하위 (Downstream):**
- Aiming(필살기 선택), CPU AI(사용 판단), Contextual HUD, Hit Feel & VFX(Ready·필살기 연출), Practice Mode, Tutorial(강좌 C).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-23 반영):**
- Defense Timing Judgement Rules 9, 13 / F2 — 필살기 컷인 시간 `SPECIAL_CUTIN_MS`를 마감에 더함.
- Hit Feel & VFX Rule 14 — 컷인 시점(재생 tick 0 전, 모든 기기), 스킵 설정.
- Aiming Rule 3 / AC — 미리 준비 중 선택 조건, 되돌림은 방어 코드.
- CPU AI Rule 11 — "게이지 100" → `gauge = 10,000`.
- Contextual HUD Rule 11 — 게이지 % 내림.
- Practice Mode Rule 9 — 표적은 게이지 없음.
- Registry — `defense_gauge_bonus`, `gauge_max`, `gauge_credit_cap_bp`, `special_cutin_ms`, `low_hp_gauge_boost` 갱신.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `GAUGE_PER_HP_RATIO` | 12,000 | 9,000–15,000 | curve | 피해로 차는 속도(최대체력 100%당) |
| `CREDIT_CAP_BP` | 5,000 | 3,000–7,000 | gate | 한 사격·적 한 명당 인정 상한 |
| `DEFENSE_GAUGE_PERFECT` / `GREAT` | 800 / 400 | 500–1,200 / 200–600 | feel | 방어로 차는 속도 |
| `LOW_HP_THRESHOLD` | 30% | 20–40% | gate | 위기 기준 |
| `LOW_HP_GAUGE_BP` | 15,000 | 12,000–20,000 | curve | 위기 가속 |
| `GAUGE_MAX` | 10,000 | 고정 | — | 저장 단위(바꾸지 않음) |
| `SPECIAL_CUTIN_MS` | 600 | 0–600 | feel | 필살기 컷인 길이(마감에 더해짐 — 바꾸면 Defense Timing Judgement F2의 숫자도 갱신; 600 초과는 DTJ 재검토). 설정 "짧게"는 300 ms로 재생하지만 마감에는 항상 이 값을 더한다 |

**지표 (자동 대전·플레이테스트):** 첫 Ready 시점 vs 승리 시점, 위기에 들어간 쪽이 그 뒤 Ready에 닿는 비율, Ready 보유 턴 수,
역전 비율(위기 진입 후 승리), 기체 등급별 매치당 필살기 횟수.

## Visual/Audio Requirements (시각/청각 요구사항)

- 게이지가 가득 차면 내 탱크에 발광 — 나와 아군 화면에서만(적 화면에는 렌더하지 않음). Ready 효과음은 내 기기에서만.
- 위기 가속 중에는 게이지 바가 붉게 맥동(나와 아군 화면).
- 필살기 발사: 전용 컷인(`SPECIAL_CUTIN_MS` 600 이하, **모든 기기에서 재생 tick 0 전에** 재생 — Defense Timing Judgement Rule 9,
  Hit Feel & VFX Rule 14). 컷인은 Public 연출이다: 적은 "버텨라"는 신호로 본다. 설정에서 짧게·끄기를 고를 수 있다(스킵 가능,
  Anti-Pillar "스킵 불가 장연출 금지"). 끄면 그 기기는 바로 재생하고, 마감은 그대로다.

## UI Requirements (UI 요구사항)

- 내 게이지 바와 아군 게이지 바, 숫자는 **내림 정수 %** `floor(gauge / 100)` — 100%는 `gauge = 10,000`(Ready)일 때만. 적 게이지는 표시 없음("?" 자리 — Information Visibility).
- 위기 가속 상태 아이콘("×1.5") — 위기 조건(F2) 전체가 참일 때만.

## Game Feel (게임 감각)

- 몰린 상태에서 막을 때마다 게이지가 눈에 띄게 오르는 것이 "아직 끝나지 않았다"는 느낌을 줘야 한다(Pillar 5).
- 필살기 Ready는 조용한 무게여야 한다 — 우리 팀만 아는 장전, 쏘는 순간 모두가 안다.

## Cross-References (상호 참조)

- `design/gdd/damage-health-elimination.md` — Rules 7a, 8–10, F3
- `design/gdd/defense-timing-judgement.md` — Rules 2, 5, 9, 13
- `design/gdd/deterministic-simulation-core.md` — Rules 4, 8, 10, 14, 15
- `design/gdd/information-visibility.md` — Rules 3, 8
- `design/gdd/match-setup-roster.md` — Rule 11
- `design/gdd/practice-mode.md` — Rules 2, 9, 15
- `design/gdd/aiming.md` — Rule 3
- `design/gdd/character-weapon-archetypes.md` — 필살기 무기, 무기 예산
- `design/gdd/turn-delay-economy.md` — 필살기 딜레이
- `design/gdd/items.md` — Rule 6
- `design/gdd/destructible-terrain.md` — Rule 8
- `design/gdd/contextual-hud.md` — Rules 9, 11
- `design/gdd/hit-feel-vfx.md` — Rule 14
- `design/gdd/cpu-ai.md` — Rules 1, 9, 11, 12a, 12c

## Acceptance Criteria (인수 기준)

테스트는 코어 테스트 하니스로 한다(이벤트 목록을 직접 넣은 Finalize 포함). 별도 표시가 없으면 1:1, 획득자는 위기 아님.

**Rules 1–3**
- **GIVEN** 새 매치(override 없음), **THEN** 모든 참가자 gauge 0이고 canonical bytes에 들어간다. **GIVEN** Local `initialGaugeOverride` 9,000, **THEN** 시작 9,000.
- **GIVEN** 연습 표적이 나를 맞힘, **THEN** 표적의 gauge는 변하지 않는다.

**Rule 4 / F1**
- **GIVEN** 표준 적에게 직격 200, **THEN** +960. **GIVEN** 4:4 경량 적(531)에게 53, **THEN** +1,197.
- **GIVEN** Splash·Beam·Fall·RingOut 이벤트 각 1건(Enemy, dealt 100, maxHp 2,500), **THEN** 각각 +480. **GIVEN** 같은 이벤트가 Ally 또는 Self, **THEN** 0.
- **GIVEN** 체력이 가득한 표준 적을 장외로 보냄(dealt 2,500), **THEN** +6,000. **GIVEN** 2:2에서 한 `Fire`로 체력이 가득한 적 둘(1,250)을 장외로 보냄(각 dealt 1,250), **THEN** 6,000 + 6,000 → 상한 10,000. **GIVEN** 한 쌍에 Splash 300 + RingOut 2,200(maxHp 2,500), **THEN** Σ 2,500 → 12,000 → +6,000(종류가 섞여도 합친 뒤 상한 한 번).
- **GIVEN** 다연발 5발이 같은 적(2,500)에게 dealt 53씩, **THEN** Σ 265 → +1,272(합친 뒤 한 번 내림).
- **GIVEN** 내 크레이터 때문에 적이 낙하(Destructible Terrain Rule 8 귀속), **THEN** 나에게 F1 획득.

**Rule 5 / F3**
- **GIVEN** 다연발 3발 모두 나에게 맞고 PERFECT(적 탄), **THEN** +800 한 번. **GIVEN** 아군 탄에 PERFECT, **THEN** 0. **GIVEN** MISS, **THEN** 0.
- **GIVEN** CPU가 적 탄에 GREAT, **THEN** +400.
- **GIVEN** 연습 표적 사격에 내가 PERFECT, **THEN** +800.

**Rule 6 / F2**
- **GIVEN** hp 1,000/2,500, PERFECT, **THEN** +800. **GIVEN** 750/2,500, 상대 비율이 더 높음, PERFECT, **THEN** +1,200. **GIVEN** 751/2,500, **THEN** +800.
- **GIVEN** maxHp 531, 팀 조건 참, hp 159 → 가속; hp 160 → 없음.
- **GIVEN** 2:2(표준 4명, maxHp 1,250), 내 hp 350, 팀원 1,250(우리 1,600/2,500), 상대 800 + 900(1,700/2,500), PERFECT, **THEN** +800(가속 없음). **GIVEN** 상대 1,000 + 600(1,600/2,500 — 비율 같음), **THEN** +1,200. **GIVEN** 내 hp 350, 팀원 탈락(hp 0, `teamMax` 2,500 유지), 상대 700 + 700, **THEN** 350×2,500 ≤ 1,400×2,500 → +1,200.
- **GIVEN** 1:1, 내 hp 700/2,500, 상대 600/2,500, PERFECT, **THEN** +800(상대가 더 몰림 — 가속 없음).
- **GIVEN** 이번 Finalize 피해로 hp 1,250 → 625/2,500(팀 뒤짐)이 되고 GREAT, **THEN** +600.
- **GIVEN** 위기 상태(2:2, 내 hp 350/1,250, 팀 뒤짐)에서 같은 Finalize에 두 적(maxHp 1,250)에게 dealt 51, 49, **THEN** 489 → 733, 470 → 705, 합 1,438(획득마다 내림).
- **GIVEN** 연습에서 내 탄이 내 탱크를 맞힘(30% 상당), **THEN** hp 그대로, 다음 획득에 ×1.5 없음.

**Rules 7–10**
- **GIVEN** 공격자가 자기 탄에 탈락하고 같은 비행이 적에게 dealt 500, **THEN** 공격자 획득 0. **GIVEN** 적 탄에 PERFECT로 막았지만 그 Finalize에서 탈락, **THEN** 방어 보너스 0. **GIVEN** 필살기 공격자가 자기 탄에 탈락, **THEN** 그 게이지는 0.
- **GIVEN** 게이지 10,000, 필살기로 적(2,500)에게 dealt 500, **THEN** Finalize 후 게이지 2,400.
- **GIVEN** 게이지 9,999, **WHEN** 필살기 `Fire`, **THEN** `WeaponUnavailable`, canonical bytes 불변.
- **GIVEN** 게이지 9,500에서 1,344 획득, **THEN** 10,000(넘친 844는 버림).
- **GIVEN** 남의 턴 Finalize에서 내 게이지가 10,000이 됨, **THEN** 미리 준비 중 필살기 슬롯을 고를 수 있다.

**Rule 11 / 공개**
- **GIVEN** 2:2 온라인, **THEN** 적 클라이언트 메시지에 게이지 값·Ready 여부가 없고, 아군 클라이언트에는 있다. 적 클라이언트의 렌더에 Ready 발광·효과음이 없다.
- **GIVEN** 오프라인 매치, **THEN** HUD의 적 게이지 자리는 "?"(Information Visibility AC).
- **GIVEN** 적이 필살기 `Fire`를 냄, **THEN** 컷인은 모든 기기에서 재생 tick 0 전에 끝나고, 판정 마감은 600 ms 늦다: `refTick` 180이면 일반 사격 마감 `fireProcessedAt` + 5,220 ms, 필살기 + 5,820 ms(Defense Timing Judgement F2). 컷인을 끈 기기가 판정 대상이어도 마감은 + 5,820 ms.

**UI**
- **GIVEN** gauge 9,999, **THEN** "99%"이고 필살기 슬롯 비활성. **GIVEN** 10,000, **THEN** "100%"이고 발광.

**결정론**
- **GIVEN** 같은 런타임·빌드에서 명령 로그로 매치를 재현, **THEN** 매 턴 모든 게이지 값이 같다. F1–F3은 정수 연산만 쓰는 순수 함수로 단위 테스트한다(코어 Rule 10).

## Open Questions (미해결 질문)

- **위기 기준 30%와 ×1.5, 상한 50%** — 첫 값. 지표(Tuning Knobs)로 역전이 너무 잦거나 드물면 조정.
- **기체 등급별 충전 차이** — 경량이 빨리 차는 것이 과하면 공격자 `hpBp` 정규화를 검토.
