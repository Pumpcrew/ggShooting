# 캐릭터 & 무기 원형 (Character & Weapon Archetypes)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어 (사용자 요청 2026-11-12)
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos)

## Summary (요약)

캐릭터는 **기체 등급 + 무기 원형 + 무기 3종(주무기·보조무기·필살기)** 의 데이터
조합이다. 무기의 "날아가는 방식"은 **원형 12종**으로 코드에 구현하고(사용자 결정
2026-11-12), 40명의 차이는 원형 안의 수치와 발사 패턴으로 만든다. 기체는 경량·표준·중량
3등급이며, **체력이 많을수록 이동량이 적고 이동 속도도 느리다**(사용자 결정 2026-11-12).

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Ballistics, Damage, Health & Elimination, Turn Delay Economy`

## Overview (개요)

40명을 1인 개발로 만들려면 캐릭터를 코드가 아니라 데이터로 찍어낼 수 있어야 한다(컨셉
문서의 가장 큰 범위 위험). 그래서 시뮬레이션 코드는 **원형(Archetype)** 12개의 비행·착탄
행동만 안다. 각 무기는 원형 하나를 고르고 피해·폭발 반경·크레이터·탄속·중력·발사 패턴·
딜레이 비용을 데이터로 채운다. 캐릭터는 그런 무기 세 개와 기체 등급 하나를 묶은 것이다.
MVP는 원형 4종(강타·다연발·위성 레이저·화살)과 캐릭터 4명, Vertical Slice 6명, Alpha 16명,
출시 40명으로 늘린다(컨셉 Scope Tiers).

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구성**

1. **캐릭터 = 데이터.** 캐릭터 정의는 `characterId`, 이름, 기체 등급, 무기 3종(주·보조·필살),
   외형(모델·파일럿) 참조로 이루어진다. 시뮬레이션은 이 데이터와 원형 코드만으로 모든 사격을
   계산한다.
2. **슬롯 규칙.** 주무기는 기본 사격, 보조무기는 주무기보다 강하고 딜레이가 더 크며,
   필살기는 게이지 100에서만 쓸 수 있고 가장 강하며 가장 무겁다(프로토타입 결정 유지).
   세 무기는 같은 원형일 필요가 없다(예: 강타형 캐릭터의 필살기가 분열형).
3. **무기 데이터 항목** (모든 원형 공통):

   | 항목 | 설명 | 기본/범위 |
   |---|---|---|
   | `archetype` | 원형 12종 중 하나(Rule 6) | — |
   | `B` | 탄 1발당 기본 피해(정수) | 5–60 |
   | `R` | 폭발 반경(m) | 3–12 |
   | `craterR` | 크레이터 반경(m), 0이면 지형 안 팜 | 0–12, 기본 = R |
   | `speedMul` | 파워 → 탄속 배율(Ballistics F2) | 0.7–1.5, 기본 1 |
   | `gMul` | 중력 배율 | 0.5–1.5, 기본 1 |
   | `windMul` | 바람 영향 배율(Ballistics F3 `a_wind × windMul`) | 0.5–1.5, 기본 1 |
   | `pattern` | 탄별 (Δ방위, Δ각도, Δ파워 — 0.1 단위 정수, 발사 지연 tick `spawnDelayTicks` 0–120) 목록(Ballistics Rule 3). 선두 탄(가이드·카메라·CPU 시험 사격)은 Ballistics Rule 17로 정한다 | 1–12발 |
   | `delayCost` | 이 무기로 턴을 끝낼 때의 행동 비용(Turn Delay Rule 3) | 슬롯 기본값 ±15 |
   | `params` | 원형 전용 값(Rule 6) | 원형별 |

4. **기체 등급** (사용자 결정: 체력 ↑ = 이동량 ↓, 이동 속도 ↓):

   | 등급 | 체력 배율 `hpBp` | 턴당 이동량 | 이동 속도 |
   |---|---|---|---|
   | 경량 | 8,500 (×0.85) | 24 m | 10 m/s |
   | 표준 | 10,000 (×1.00) | 20 m | 8 m/s |
   | 중량 | 11,500 (×1.15) | 16 m | 6 m/s |

   최대 체력 = `floor(5000 × hpBp / (N × 10000))`(F1, Match Setup 공식 개정). 이동량·속도는
   Tank Movement가 사용한다. 피해 배율(×20/N)은 등급과 무관하다.
5. **등급 분포.** 40명 중 경량·표준·중량을 대략 12·16·12명으로 둔다. 원형과 등급은 자유
   조합이지만, 원형마다 최소 두 등급이 있게 한다.

**원형 12종**

6. 각 원형의 비행·착탄 행동(코드). 모든 원형은 Ballistics의 공통 적분·충돌·바람·필드를
   그대로 쓰고, 아래 차이만 추가한다.

   | # | 원형 | 행동 | 전용 `params` | 단계 |
   |---|---|---|---|---|
   | 1 | **강타** | 한 발, 착탄 즉시 폭발 | — | MVP |
   | 2 | **다연발** | 여러 발을 부채꼴(Δ방위·Δ파워)로 동시 발사 | — | MVP |
   | 3 | **위성 레이저** | 표식탄 착탄 → `SAT_ARRIVE_S` 후 위성 도착(연출) → 착탄 `SAT_BEAM_S` 후 수직 레이저(F3) | `beamHitRadius` | MVP |
   | 4 | **화살** | 빠르고 낮은 궤적(높은 `speedMul`, 낮은 `gMul`), 좁은 R | — | MVP |
   | 5 | **연사** | 같은 조준으로 여러 발을 `burstGapTicks` 간격으로 차례로 발사(바람 변화 없이 같은 궤적, 지형이 파이면 뒤 탄이 더 깊이 들어감은 없음 — 지형은 비행 중 고정) | `burstGapTicks` | VS |
   | 6 | **분열** | 최고점(vy ≤ 0이 되는 첫 tick)에서 `splitCount`발로 갈라짐, 각 자탄은 정해진 Δ속도로 퍼짐 | `splitCount`, `splitSpread` | Alpha |
   | 7 | **바운스** | 지형에 닿으면 `bounces`회까지 튀고(수직 속도 반전 × `restitution`), 마지막 접지나 탱크 충돌 시 폭발 | `bounces`, `restitution` | Alpha |
   | 8 | **굴착** | 지형 착탄 후 진행 방향으로 지하 `drillM` m를 더 파고 들어가 폭발(크레이터 중심이 지하) — 숨은 적 밑을 판다 | `drillM` | Alpha |
   | 9 | **구르기** | 지형 착탄 후 표면을 따라 수평 진행 방향으로 `rollM` m 굴러가다 폭발(탱크에 닿으면 즉시) | `rollM` | Alpha |
   | 10 | **공중 폭발** | 발사 후 `fuseTicks`가 지나거나 탱크 `proximityM` 안에 들면 공중에서 폭발(넓은 R, 낮은 B, 크레이터 작음) | `fuseTicks`, `proximityM` | Alpha |
   | 11 | **충격파** | 폭발 시 R 안의 탱크를 폭발 중심에서 바깥으로 `pushM` m 수평 이동(밀린 뒤 낙하 판정 — 구덩이·절벽 활용) | `pushM` | Full |
   | 12 | **지형 성형** | 착탄 지점에 흙을 쌓아 올림(반경 `moundR`, 높이 `moundH`) — 엄폐물 만들기, 낮은 피해 | `moundR`, `moundH` | Full |

   - 원형 11·12는 **포트리스와 같은 규칙**을 따른다(사용자 결정 2026-11-12): 11 충격파는
     Finalize에서 크레이터 다음에 탱크를 밀고, 밀린 탱크는 일반 낙하 규칙으로 떨어진다
     (Damage 단계 8 (c)); 12 지형 성형은 흙을 쌓아 지형을 올린다(Destructible Terrain Rule 4
     예외, 반영 완료). 스테이지 끝 밖으로 밀리면 즉시 탈락(Rule 아래 예외 상황).
   - 원형 5–12의 정확한 수식(상태 전이, tick 단위 판정)은 각 원형 구현 착수 전에 이 문서에
     원형별 하위 절로 추가한다(단계: VS·Alpha·Full).
7. **원형별 인원 계획**(40명): 원형 1–4는 4명씩(16명), 원형 5–12는 3명씩(24명).
8. **MVP 캐릭터 4명** (프로토타입 값, 60 Hz에서 재검증 필요):

   | 캐릭터 | 등급 | 주무기 | 보조무기 | 필살기 |
   |---|---|---|---|---|
   | 노바 NOVA (다연발) | 경량 | 스캐터 미사일 — 5발, B 8, R 5, Δ방위 ±3°, Δ파워 ±1.5 | 트윈 헤비 미사일 — 2발, B 16, R 5 | 메테오 레인 — 12발, B 7, R 6, Δ방위 ±6°, Δ파워 ±3 |
   | 타이탄 TITAN (강타) | 중량 | 헤비 셸 — B 28, R 7 | 피어서 셸 — B 36, R 5 | 기가 임팩트 — B 55, R 12 |
   | 루멘 LUMEN (위성 레이저) | 표준 | 포톤 빔 — B 20, 빔 R 3 | 하이퍼 빔 — B 28, 빔 R 3.5 | 프리즘 버스트 — 표식 3발(Δ방위 ±2°), 각 B 20, R 3 |
   | 실바 SYLVA (화살) | 경량 | 볼트 애로우 — B 18, R 3.5, speedMul 1.35, gMul 0.7 | 헤비 볼트 — B 26, R 4 | 트리플 애로우 — 3발, Δ파워 −2/0/+2, B 18, R 3.5 |

   모든 MVP 무기의 `delayCost`는 슬롯 기본값(60/80/110), `craterR = R`, `windMul = 1`.
   (등급은 이번 결정으로 새로 붙였다: 다연발·화살은 위치 잡기가 중요해 경량, 강타는 중량.)

**밸런스 규칙**

9. **턴당 기대 피해 예산.** 무기마다 `power = B × count × (1 + R / 10)`를 계산하고,
   `power / delayCost`가 슬롯별 목표 범위 안에 있어야 한다(F2). 범위를 벗어나는 무기는 특별한
   단점(좁은 범위, 긴 지연, 자폭 위험)을 문서에 적어야만 허용한다. 최종 확인은 CPU 대 CPU 자동
   대전 통계(Alpha)로 한다.
10. **실루엣 규칙.** 원형마다 무기 실루엣이 달라야 한다(컨셉 Visual Anchor 3): 같은 원형 안의
    캐릭터는 색·파일럿·장식으로 구분한다.

**정보**

11. 캐릭터·기체 등급·무기 이름은 Public, 무기의 수치 데이터는 내부 데이터로 화면에 숫자를
    표시하지 않는다(Turn Delay Rule 12와 같은 방침). `delayCost`는 Self(본인 캐릭터만).

### States and Transitions (상태와 전이)

캐릭터·무기 데이터는 매치 중 바뀌지 않는다. 원형 3(위성 레이저)만 비행 후 `위성 대기 →
레이저` 단계가 있다(Rule 6, F3). 원형 5–12의 단계는 해당 하위 절에서 정한다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Ballistics | `speedMul`·`gMul`·`windMul`·`pattern`; 원형 행동 훅(분열·바운스·굴착·구르기·공중 폭발) |
| Damage, Health & Elimination | `B`·`R`, 위성 레이저 지면 지점, 충격파 밀기 순서 |
| Destructible Terrain | `craterR`; 지형 성형(원형 12)은 Rule 4 예외 |
| Turn Delay Economy | `delayCost` |
| Match Setup & Roster | 기체 등급 `hpBp` → 최대 체력 |
| Tank Movement | 등급별 이동량·이동 속도 |
| Special Gauge | 필살기 사용 조건 |
| CPU AI | 원형별 조준 전략 |
| Art Bible / 캐릭터 아트 | 원형별 실루엣, 공통 기체 + 파일럿·무기 모듈 |

## Formulas (공식)

The max_hp_by_frame formula is defined as:

`maxHp = floor(5000 × hpBp / (N × 10000))`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hpBp | int32 | 8,500 / 10,000 / 11,500 | data file (기체 등급) | 체력 배율 |
| N | int32 | 2–8 | calculated (Match Setup) | 참가 인원 |
| maxHp | int32 | 531–2,875 | calculated | 최대 체력 |

**Output Range:** 1:1 경량 2,125 · 표준 2,500 · 중량 2,875; 4:4 경량 531 · 표준 625 · 중량 718.
**Example:** N = 4, 중량 → floor(5000 × 11500 / 40000) = 1,437.

The weapon_power_budget formula is defined as:

`power = B × count × (1 + R / 10)`; `efficiency = power / delayCost`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| B | int32 | 5–60 | data file | 탄당 기본 피해 |
| count | int32 | 1–12 | data file | 탄 수 |
| R | float32 (m) | 3–12 | data file | 폭발 반경 |
| delayCost | int32 | 45–125 | data file | 행동 비용 |
| efficiency | float32 | 목표: 주 0.6–1.0 · 보조 0.7–1.2 · 필살 0.9–1.6 | calculated | 딜레이 1당 기대 피해 지수 |

**Output Range:** 목표 범위는 MVP 4명의 값에서 잡았다(아래 예시). 설계 도구용이며 게임 중 계산하지 않는다.
**Example:** 타이탄 헤비 셸 28 × 1 × 1.7 / 60 = 0.79; 노바 스캐터 8 × 5 × 1.5 / 60 = 1.0; 노바 메테오 7 × 12 × 1.6 / 110 = 1.22.

The satellite_strike formula is defined as:

`strikeTick = impactTick + round(SAT_BEAM_S × 60)`; 레이저 지점 `(x, H(x, z), z)`; 직격 = 수평 거리 `< beamHitRadius`인 탱크(kind `Beam`, 감쇠 없음; 정수 판정 — 축별 mm 양자화 뒤 `hMm² < 2,600²`, int64). 그 밖의 탱크는 레이저 피해 없음 — 빔 R은 크레이터 반경일 뿐(Damage, Health & Elimination Rule 2, 2026-11-18)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| impactTick | int32 | 0–1,650 | calculated (Ballistics) | 표식탄 착탄 tick(발사 지연 120 + 듀얼 샷 30 + 비행 한계 1,500) |
| SAT_ARRIVE_S | float32 (s) | 0.6 | data file | 위성 도착 연출 시점(판정에 영향 없음) |
| SAT_BEAM_S | float32 (s) | 1.0 | data file | 착탄부터 레이저까지(방어 판정 여유) |
| beamHitRadius | float32 (m) | 2.6 | data file (무기) | 직격 수평 반경 |
| H(x, z) | float32 (m) | — | Destructible Terrain | 지면 높이(비행 중 고정) |

**Output Range:** 착탄 후 60 tick(1.0초)에 레이저(프로토타입과 같음). 위성 이벤트는 표식 기록당 최대 2개(위성 도착·빔)다. 레이저는 그 무기의 빔 R(`craterR`)로 크레이터를 만들고(Destructible Terrain Rule 5), 그 `Fire`의 `lastEventTick`은 레이저 tick이다(Ballistics Rule 14). 표식탄이 경계 밖으로 나가면 레이저 없음. 레이저는 바람·필드의 영향을 받지 않고, 증폭 여부는 표식탄을 따른다(Field Effects Rule 14).
**Example:** 착탄 tick 140 → 레이저 tick 200.

## Edge Cases (예외 상황)

- **필살기 슬롯을 게이지 100 미만에서 선택**: Special Gauge가 거부, 주무기로 되돌린다(프로토타입).
- **다연발 탄 중 일부만 경계 밖**: 나간 탄만 피해 없음; 나머지는 정상.
- **위성 레이저 표식탄이 탱크에 직접 맞음**: 표식탄 자체는 피해 없음(착탄 기록 `explodes = false`, Ballistics Rule 10 — B는 레이저에만), 레이저는 그 탱크 중심 아래 지면 `(x, H(x, z), z)`에(2026-11-16 Ballistics 설계 리뷰).
- **메테오 레인을 파워 100으로**: 패턴의 +Δ파워는 100에서 잘려(Ballistics Rule 3) 위쪽 퍼짐이 없어진다 — 그대로 둔다.
- **분열 원형이 최고점 전에 착탄**: 분열하지 않고 원탄이 폭발(정의: 분열은 비행 중에만).
- **바운스 탄이 경계 밖으로 튐**: 경계 밖 처리(피해 없음).
- **굴착 탄이 기반암에 닿음**: 기반암 위에서 폭발.
- **충격파로 밀린 탱크가 스테이지 끝 밖으로**: 떨어져 **즉시 탈락**(체력과 무관, 사용자 결정 2026-11-12). 민 사격자에게 귀속(Damage 단계 8 (d), `RingOut`).
- **같은 캐릭터를 여러 명이 선택**: 허용(Match Setup — 중복 허용 결정).
- **2:2(N = 4) 중량 기체 1,437 HP**: 등급 배율은 인원과 무관하게 같은 비율로 적용.

## Dependencies (의존성)

**상위 (Upstream):**
- Ballistics — 비행 적분, 패턴, 원형 훅 지점.
- Damage, Health & Elimination — 폭발 피해식.
- Turn Delay Economy — 행동 비용 사용처.

**하위 (Downstream):**
- Match Setup & Roster(최대 체력), Tank Movement(이동량·속도), Special Gauge, CPU AI, Aiming(궤적 가이드), Hit Feel & VFX, 캐릭터 아트.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-12 반영):**
- Match Setup & Roster: `maxHp = floor(5000 / N)` → `floor(5000 × hpBp / (N × 10000))`. 팀 최대 체력 합이 더 이상 같지 않다.
- Damage, Health & Elimination Rule 12: 턴 제한 승부를 팀 체력 **합**에서 팀 체력 **비율**(합 / 최대 합) 비교로 변경.
- Ballistics: 원형 훅(분열·바운스·굴착·구르기·공중 폭발)은 해당 원형 단계 착수 시 개정(Open Question 기록).

## Visual/Audio Requirements (시각/청각 요구사항)

- 원형마다 발사음·탄 실루엣·폭발 형태가 달라야 한다(멀리서 보고 원형을 알 수 있게).
- 기체 등급은 차체 크기·두께로 구분(경량 = 날렵, 중량 = 두꺼운 장갑).

## UI Requirements (UI 요구사항)

- 캐릭터 선택: 이름, 기체 등급(아이콘), 원형, 무기 3종 이름과 한 줄 설명. 수치 없음(Rule 11).

## Game Feel (게임 감각)

- 같은 원형 안에서도 캐릭터를 바꾸면 손맛이 달라야 한다: 탄속·중력·패턴이 주는 궤적 차이가 핵심.

## Cross-References (상호 참조)

- `design/gdd/ballistics.md` — Rules 2–3, F1
- `design/gdd/damage-health-elimination.md` — Rules 1–2, 12
- `design/gdd/turn-delay-economy.md` — Rules 3, 12
- `design/gdd/match-setup-roster.md` — max_hp
- `design/gdd/game-concept.md` — Scope Tiers, Visual Anchor

## Acceptance Criteria (인수 기준)

**Rules 1–3 — 데이터 구동**
- **GIVEN** 새 캐릭터 데이터 파일 하나(원형 1–4 중), **WHEN** 빌드, **THEN** 코드 변경 없이 선택·사용 가능하고 시뮬레이션 결과가 데이터대로 나온다.
- **GIVEN** 무기 데이터에 범위를 벗어난 값(B 0, count 13 등), **WHEN** 데이터 검증, **THEN** 빌드가 실패한다.

**Rule 4 / max_hp_by_frame**
- **GIVEN** N = 2, **THEN** 경량 2,125 · 표준 2,500 · 중량 2,875; **GIVEN** N = 8, **THEN** 531 · 625 · 718.
- **GIVEN** 중량 기체, **WHEN** 이동, **THEN** 턴당 16 m까지, 6 m/s로 움직인다.

**Rule 6 / satellite_strike**
- **GIVEN** 표식탄이 tick 140에 착탄, **THEN** 레이저는 tick 200에 착탄 지점의 지면에 꽂히고, 수평 2.6 m 안의 탱크는 직격 피해를 받는다.
- **GIVEN** 증폭된 표식탄, **THEN** 레이저 피해 ×1.5.

**Rule 8 — MVP 캐릭터**
- **GIVEN** MVP 4명의 데이터, **WHEN** 60 Hz 시뮬레이션에서 프로토타입 기준 사격 20종을 재현, **THEN** 착탄 지점이 프로토타입(120 Hz) 결과와 1 m 이내로 같다(차이가 크면 수치 재조정 기록).

**Rule 9 / weapon_power_budget**
- **GIVEN** 등록된 모든 무기, **WHEN** 밸런스 검사 도구 실행, **THEN** 목표 효율 범위를 벗어난 무기는 문서화된 단점이 없으면 경고로 표시된다.

## Open Questions (미해결 질문)

- **원형 5–12 상세 수식** — 각 단계 착수 전에 하위 절 작성.
- ~~충격파로 경기장 밖 낙사 허용 여부~~ → 결정(2026-11-12): 스테이지 끝·경기장 밖으로 떨어지면 무조건 탈락.
- 원형 5–12 상세 수식은 각 단계 착수 전에 추가(사용자 확인 2026-11-12).
- **기체 등급 수치**(±15%, 24/20/16 m, 10/8/6 m/s) — 첫 제안값, VS 플레이테스트에서 조정.
- **`windMul`** — 화살형을 바람에 덜 밀리게 할지(현재 1).
- **40명 이름·설정** — 캐릭터 아트 작업(Craft 도구) 시 원형별로 정리.
