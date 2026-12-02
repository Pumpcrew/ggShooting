# 캐릭터 & 무기 원형 (Character & Weapon Archetypes)

> **상태 (Status)**: Approved (first review 2026-11-19 NEEDS REVISION; revised; reduced-scope check fixes applied 2026-11-19)
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-19
> **최종 검증 (Last Verified)**: 2026-11-19
> **언어**: 한국어 (사용자 요청 2026-11-12)
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos)

## Summary (요약)

캐릭터는 **기체 등급 + 무기 3종(주무기·보조무기·필살기)** 의 데이터 조합이다. 무기의 "날아가는
방식"은 **원형 12종**으로 코드에 구현하고(사용자 결정 2026-11-12), 40명의 차이는 원형 안의
수치와 발사 패턴으로 만든다. 기체는 경량·표준·중량 3등급이며, **체력이 많을수록 이동량이 적고
이동 속도도 느리며 무기 효율 목표도 낮다**(사용자 결정 2026-11-12, 2026-11-19). 무기 밸런스는
실제 피해 규칙으로 돌리는 **정수 몬테카를로 예산 도구**(F2)로 맞춘다(사용자 결정 2026-11-19).

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Ballistics, Damage, Health & Elimination, Turn Delay Economy`

## Overview (개요)

40명을 1인 개발로 만들려면 캐릭터를 코드가 아니라 데이터로 찍어낼 수 있어야 한다(컨셉
문서의 가장 큰 범위 위험). 그래서 시뮬레이션 코드는 **원형(Archetype)** 12개의 비행·착탄
행동만 안다. 각 무기는 원형 하나를 고르고 피해·폭발 반경·크레이터·탄속·중력·발사 패턴·
딜레이 비용을 데이터로 채운다. 캐릭터는 그런 무기 세 개와 기체 등급 하나를 묶은 것이다.
MVP는 원형 4종(강타·다연발·위성 레이저·화살)과 캐릭터 4명, Vertical Slice 6명, Alpha 16명,
출시 40명으로 늘린다(컨셉 Scope Tiers, Rule 7 표).

## Player Fantasy (플레이어 판타지)

"내 캐릭터의 버튼 세 개를 다 쓸 줄 아는 사수." 주무기로 연속 턴을 노릴지, 보조무기로 한 방을
더 크게 넣을지, 게이지를 모아 필살기로 판을 뒤집을지가 매 턴 다르다. 같은 원형이라도 캐릭터를
바꾸면 탄도와 패턴이 달라 손이 먼저 안다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구성**

1. **캐릭터 = 데이터.** 캐릭터 정의는 `characterId`, 이름, 기체 등급, 무기 3종(주·보조·필살),
   외형(모델·파일럿) 참조로 이루어진다. 시뮬레이션은 이 데이터와 원형 코드만으로 모든 사격을
   계산한다. **캐릭터의 원형**은 주무기의 원형이다(로비·밴픽 필터, Rule 7 집계).
2. **슬롯 규칙 (사용자 결정 2026-11-19, 측정 가능하게).** 주무기는 기본 사격, 보조무기는 한 방이
   더 크고 딜레이가 더 크며, 필살기는 게이지가 가득(`gauge = 10,000`, Special Gauge)일 때만 쓸 수
   있고 한 방이 가장 크며 가장 무겁다. 예산 도구(F2)의 기준 조건에서:
   - **한 방:** 보조무기의 사격당 기대 피해 ≥ 주무기 × 1.3, 필살기 ≥ 주무기 × 2.0;
   - **효율:** 딜레이 1당 기대 피해가 보조무기는 주무기 × 0.85–1.15, 필살기는 × 0.85–1.25(게이지라는
     비용을 따로 낸다) — "연속 턴이냐 한 방이냐"가 진짜 선택이 되게 한다.
   세 무기는 같은 원형일 필요가 없다(예: 강타형 캐릭터의 필살기가 분열형).
3. **무기 데이터 항목** (모든 원형 공통):

   | 항목 | 설명 | 기본/범위 |
   |---|---|---|
   | `archetype` | 원형 12종 중 하나(Rule 6) | — |
   | `B` | 탄 1발당 기본 피해(정수) | 5–60 |
   | `R` | 폭발 반경(m, 로드 시 mm 정수 `RMm`) | 3–12 (위성 레이저는 쓰지 않음 — `beamHitRadius`) |
   | `craterR` | 크레이터 반경(m), 0이면 지형 안 팜 | 0–12, 기본 = R (위성 레이저는 = `beamHitRadius`) |
   | `speedMul` | 파워 → 탄속 배율(Ballistics F2) | 0.7–1.5, 기본 1 |
   | `gMul` | 중력 배율 | 0.5–1.5, 기본 1 |
   | `windMul` | 바람 영향 배율(Ballistics F3 `a_wind × windMul`) | 0.5–1.5, 기본 1 |
   | `pattern` | 탄별 `(Δaz, Δang, Δpow, spawnDelayTicks)` 정수 목록(Ballistics Rule 3). Δaz·Δang는 0.1° 단위(\|Δaz\| ≤ 300, \|Δang\| ≤ 100), Δpow는 0.1 단위(\|Δpow\| ≤ 50), `spawnDelayTicks` 0–120. **탄 수 = 목록 길이**(별도 `count` 항목 없음). 선두 탄은 Ballistics Rule 17로 정한다 | 1–12발 |
   | `delayCost` | 이 무기로 턴을 끝낼 때의 행동 비용(Turn Delay Rule 3) | 슬롯 기본값 ±15: 주 45–75 · 보조 65–95 · 필살 95–125 |
   | `params` | 원형 전용 값(Rule 6) | 원형별 |
   | `budgetException` | 예산(F2) 목표를 벗어나도 되는 이유 `{reason, metric}` — 도구가 읽는다 | 없음(기본) |

3a. **데이터 검증 (빌드 실패).** 다음을 어기면 데이터 빌드가 실패한다(코어 F2의 "경고 후 clamp"는
   튜닝 상수에만 쓰고, 무기 데이터는 실패시킨다 — 2026-11-19):
   - Rule 3 표의 모든 범위, 위성 레이저의 `beamHitRadius` 2.6–5.0 m와 `craterR = beamHitRadius`;
   - (분열 등 원형 6–12용, MVP 데이터로는 걸리지 않는다) 빅 붐(× 1.5, Items)을 붙인 `R`·`craterR`·`beamHitRadius`가 18 m 이하;
   - 무기별 `t_max < flight_tick_limit`(Ballistics F3, 코어 F2);
   - 주무기의 무풍 최대 사거리(파워 100, 그 무기의 `speedMul`·`gMul`) ≥ 사용 가능한 모든 경기장의 최대 교차 거리(Arena & Level F5 `max_cross_distance` — MVP 175.3 m);
   - 한 `Fire`의 탄 수(듀얼 샷 × 2, 분열 자탄 포함) ≤ `MAX_PROJECTILES`(24, 코어);
   - Rule 2와 F2 목표: 데이터 빌드는 도구를 직접 돌리지 않고, CI가 만든 골든 CSV(Rule 9)를 읽어 검사한다; 벗어난 무기는 `budgetException`이 없으면 실패. `budgetException.metric`은 `efficiency`·`shot`·`slotRatio` 중 하나이고, 허용 폭 `tolerance`(%)를 함께 적는다;
   - Rule 5의 **두 축 규칙**(같은 원형의 두 캐릭터): 축은 등급, 탄속·중력 대역(`speedMul`·`gMul`을 0.1 단위로 반올림한 쌍), 패턴 모양(탄 수 + Δ 튜플 집합), 보조·필살 원형. 등급 분포(12·16·12)와 "원형마다 두 등급"은 출시 로스터 lint(경고)로만 검사한다(MVP는 원형당 1명).
   - 각 검사는 따로 오류 코드를 가진다(테스트 로더 오버라이드로 하나씩 시험한다).
4. **기체 등급** (사용자 결정: 체력 ↑ = 이동량 ↓, 이동 속도 ↓, 무기 효율 목표 ↓):

   | 등급 | 체력 배율 `hpBp` | 턴당 이동량 | 이동 속도 | 무기 효율 목표 배율(F2) |
   |---|---|---|---|---|
   | 경량 | 8,500 (×0.85) | 24 m | 10 m/s | × 10,000 / 8,500 ≈ 1.176 |
   | 표준 | 10,000 (×1.00) | 20 m | 8 m/s | × 1.000 |
   | 중량 | 11,500 (×1.15) | 16 m | 6 m/s | × 10,000 / 11,500 ≈ 0.870 |

   최대 체력 = `floor(5000 × hpBp / (scalingN × 10000))`(F1, Match Setup 공식). 이동량·속도는
   Tank Movement가 사용한다. 피해 배율(×20/N)은 등급과 무관하다. 등급별 무기 효율 목표는 "체력이
   많으면 덜 아프게 때린다"를 데이터로 강제한다(2026-11-19 — 이전에는 중량 타이탄이 체력도 딜레이당
   피해도 가장 커서 지배적이었다). 등급별 승률은 Practice·CPU 대전 지표로 잰다(Tuning Knobs).
5. **등급 분포.** 40명 중 경량·표준·중량을 대략 12·16·12명으로 둔다. 원형과 등급은 자유
   조합이지만, 원형마다 최소 두 등급이 있게 한다. 같은 원형의 두 캐릭터는 {등급, 탄속·중력 대역,
   패턴 모양, 보조·필살 원형} 중 **최소 두 축**이 달라야 한다.

**원형 12종**

6. 각 원형의 비행·착탄 행동(코드). 모든 원형은 Ballistics의 공통 적분·충돌·바람·필드를
   그대로 쓰고, 아래 차이만 추가한다.

   | # | 원형 | 행동 | 전용 `params` | 단계 |
   |---|---|---|---|---|
   | 1 | **강타** | 한 발, 착탄 즉시 폭발 | — | MVP |
   | 2 | **다연발** | 여러 발을 패턴대로 발사 | — | MVP |
   | 3 | **위성 레이저** | 표식탄 착탄 → `SAT_ARRIVE_TICKS` 후 위성 도착(연출) → 착탄 `SAT_BEAM_DELAY_TICKS` 후 수직 레이저(F3). **보이는 빔 반경 = 직격 반경 = 크레이터 반경**(사용자 결정 2026-11-19) | `beamHitRadius`(m, 로드 시 mm 정수) | MVP |
   | 4 | **화살** | 빠르고 낮은 궤적(높은 `speedMul`, 낮은 `gMul`), 좁은 R | — | MVP |
   | 5 | **연사** | 같은 조준으로 여러 발을 `burstGapTicks` 간격으로 차례로 발사(지형은 비행 중 고정). 구현은 패턴의 `spawnDelayTicks`와 같으며, 원형으로 둔 것은 실루엣·발사음·CPU 전략 구분 때문이다 | `burstGapTicks` | VS |
   | 6 | **분열** | 최고점(vy ≤ 0이 되는 첫 tick)에서 `splitCount`발로 갈라짐, 각 자탄은 정해진 Δ속도로 퍼짐 | `splitCount`, `splitSpread` | Alpha |
   | 7 | **바운스** | 지형에 닿으면 `bounces`회까지 튀고(수직 속도 반전 × `restitution`), 마지막 접지나 탱크 충돌 시 폭발 | `bounces`, `restitution` | Alpha |
   | 8 | **굴착** | 지형 착탄 후 진행 방향으로 지하 `drillM` m를 더 파고 들어가 폭발(크레이터 중심이 지하) | `drillM` | Alpha |
   | 9 | **구르기** | 지형 착탄 후 표면을 따라 수평 진행 방향으로 `rollM` m 굴러가다 폭발(탱크에 닿으면 즉시) | `rollM` | Alpha |
   | 10 | **공중 폭발** | 발사 후 `fuseTicks`가 지나거나 탱크 `proximityM` 안에 들면 공중에서 폭발(넓은 R, 낮은 B, 크레이터 작음) | `fuseTicks`, `proximityM` | Alpha |
   | 11 | **충격파** | 폭발 시 R 안의 탱크를 폭발 중심에서 바깥으로 `pushM` m 수평 이동(밀린 뒤 낙하 판정) | `pushM` 2–6 m | Full |
   | 12 | **지형 성형** | 착탄 지점에 흙을 쌓아 올림(반경 `moundR`, 높이 `moundH`) — 엄폐물 만들기, 낮은 피해 | `moundR`, `moundH` | Full |

   - 원형 11·12는 **포트리스와 같은 규칙**을 따른다(사용자 결정 2026-11-12): 11 충격파는
     Finalize에서 크레이터 다음에 탱크를 민다(Damage 8(c)); 밀려 스테이지 밖이면 장외 탈락(8(d)),
     아니면 일반 낙하 규칙(8(e)). 앵커(Items)를 쓴 탱크는 밀리지 않는다. 12 지형 성형은 흙을 쌓아
     지형을 올린다(Destructible Terrain Rule 4 예외).
   - **충격파 제약 (2026-11-19):** 보조무기·필살기 슬롯에만 둔다, `pushM` 2–6 m, 등급별 밀림 배율을 둘
     자리(`pushBp`, MVP 미사용)를 남긴다. 장외 탈락은 한 사격 피해 상한(Damage Rule 7a)의 예외다 —
     Open Questions.
   - **모든 원형이 지킬 불변식 (원형 5–12 하위 절이 따라야 함):** 새로 생긴 탄(분열 자탄 등)의 index는
     부모 뒤에 이어 붙는다(코어 정렬 키); 한 `Fire`의 총 탄 수 ≤ 24; 자탄의 비행 tick 한도는 **부모의
     발사 시점부터** 센다(`lastEventTick` ≤ 1,710 유지 — Ballistics Rule 14); 모든 종료는 Ballistics의
     착탄 기록(kind, `explodes`)을 낸다.
   - 원형 5–12의 정확한 수식(상태 전이, tick 단위 판정)은 각 원형 구현 착수 전에 이 문서에
     원형별 하위 절로 추가한다(단계: VS·Alpha·Full).
7. **원형별 인원 계획**(40명) — 단계 × 원형 × 인원(2026-11-19):

   | 단계 | 새 원형 | 누적 인원 | 구성 |
   |---|---|---|---|
   | MVP | 1–4 | 4 | 원형 1–4 각 1명(Rule 8) |
   | VS | 5 | 6 | + 원형 5 1명, 원형 1–4 중 1명 |
   | Alpha | 6–7 | 16 | 원형 1–4 각 3명, 5–7 각 1–2명(원형은 1–7까지만) |
   | Full(출시) | 8–12 | 40 | 원형 1–4 각 4명(16), 5–12 각 3명(24) |

   일정이 부족하면 출시 인원을 줄이고 나머지는 시즌 추가로 돌린다(컨셉 Scope Tiers). 캐릭터 1명
   제작 체크리스트: 데이터 파일, 예산 도구 통과(F2), 실루엣·색 구분(Rule 10), 발사음, CPU 전략(원형별),
   튜토리얼·도움말 한 줄, 정성 지표(Rule 11).
8. **MVP 캐릭터 4명** (사용자 결정 2026-11-19로 다시 맞춤 — F2 도구 기준; 모든 MVP 무기는
   `windMul = 1`, `delayCost` = 슬롯 기본값 60/80/110, `craterR = R`(따로 적지 않은 경우)).
   패턴은 `(Δaz, Δang, Δpow, spawnDelayTicks)`, 0.1 단위; 첫 항목이 index 0.

   | 캐릭터 · 등급 | 슬롯 | 무기 | 원형 | B | R / 빔 반경 | 기타 | 패턴 |
   |---|---|---|---|---|---|---|---|
   | 노바 NOVA · 경량 | 주 | 스캐터 미사일 | 다연발 | 8 | R 5 | — | (0,0,0,0) (−30,0,−15,0) (30,0,15,0) (−15,0,8,0) (15,0,−8,0) |
   | | 보조 | 트윈 헤비 미사일 | 다연발 | 23 | R 5 | — | (−15,0,0,0) (15,0,0,6) |
   | | 필살 | 메테오 레인 | 다연발 | 17 | R 6 | — | Δpow −20의 Δaz −40/−13/13/40, 이어서 Δpow +20의 같은 Δaz; `spawnDelayTicks` 0, 3, 6, …, 21 (8발) |
   | 타이탄 TITAN · 중량 | 주 | 헤비 셸 | 강타 | 20 | R 7 | — | (0,0,0,0) |
   | | 보조 | 피어서 셸 | 강타 | 32 | R 5 | `craterR` 2 — 직격 피해가 크고 지형은 적게 판다(관통하지 않음) | (0,0,0,0) |
   | | 필살 | 기가 임팩트 | 강타 | 37 | R 12 | — | (0,0,0,0) |
   | 루멘 LUMEN · 표준 | 주 | 포톤 빔 | 위성 레이저 | 46 | 빔 3.5 m | `craterR` 3.5 | (0,0,0,0) |
   | | 보조 | 하이퍼 빔 | 위성 레이저 | 56 | 빔 4.0 m | `craterR` 4.0 | (0,0,0,0) |
   | | 필살 | 프리즘 버스트 | 위성 레이저 | 44 | 빔 3.5 m | 표식 3발, `craterR` 3.5 | (0,0,0,0) (−20,0,0,0) (20,0,0,0) |
   | 실바 SYLVA · 경량 | 주 | 볼트 애로우 | 화살 | 35 | R 3.5 | `speedMul` 1.35, `gMul` 0.7 | (0,0,0,0) |
   | | 보조 | 헤비 볼트 | 화살 | 47 | R 4 | `speedMul` 1.35, `gMul` 0.7 | (0,0,0,0) |
   | | 필살 | 트리플 애로우 | 화살 | 42 | R 3.5 | `speedMul` 1.35, `gMul` 0.7 | (0,0,−20,0) (0,0,0,0) (0,0,20,0) — 선두 탄 index 1(Ballistics Rule 17) |

   (등급: 다연발·화살은 위치 잡기가 중요해 경량, 강타는 중량. 이전 값은 빔이 직격 전용이 되기 전 —
   Damage 2026-11-18 — 의 것이라 루멘이 다른 캐릭터의 약 1/6 효율이었다.)

**밸런스 규칙**

9. **딜레이당 기대 피해 예산.** 모든 무기는 예산 도구(F2)의 결과가 등급별 목표와 Rule 2를 만족해야
   한다. 벗어나는 무기는 `budgetException`으로 이유와 지표를 적어야만 허용된다(Rule 3a). 도구 결과는
   골든 CSV로 저장하고 CI에서 검사한다. 최종 확인은 CPU 대 CPU 자동 대전 통계(Alpha)로 한다.
10. **실루엣 규칙.** 원형마다 무기 실루엣이 달라야 한다(컨셉 Visual Anchor 3): 같은 원형 안의
    캐릭터는 색·파일럿·장식으로 구분한다.

**정보**

11. 캐릭터·기체 등급·무기 이름은 Public, 무기의 수치 데이터는 내부 데이터로 화면에 숫자를
    표시하지 않는다(Turn Delay Rule 12와 같은 방침). `delayCost`는 Self(본인 캐릭터만, Turn Delay
    Rule 15). 숫자 대신 캐릭터 선택 화면에 **정성 지표** 세 가지 — 사거리·폭발 범위·난이도(각 별 1–3,
    데이터 파일의 표시 전용 값) — 를 보여 준다.

### States and Transitions (상태와 전이)

캐릭터·무기 데이터는 매치 중 바뀌지 않는다. 원형 3(위성 레이저)만 비행 후 `위성 대기 →
레이저` 단계가 있다(Rule 6, F3). 원형 5–12의 단계는 해당 하위 절에서 정한다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Ballistics | `speedMul`·`gMul`·`windMul`·`pattern`; 원형 행동 훅(분열·바운스·굴착·구르기·공중 폭발); 위성 이벤트 상한(F3) |
| Damage, Health & Elimination | `B`·`R`, 위성 레이저 지점과 `beamHitRadius`, 충격파 밀기 순서(8(c)–(e)) |
| Destructible Terrain | `craterR`; 지형 성형(원형 12)은 Rule 4 예외 |
| Turn Delay Economy | `delayCost`(Self), 텔레포트 턴은 주무기 `delayCost` |
| Match Setup & Roster | 기체 등급 `hpBp` → 최대 체력 |
| Tank Movement | 등급별 이동량·이동 속도 |
| Items | 빅 붐(빔은 직격 반경·크레이터 모두 × 1.5), 듀얼 샷(패턴 두 번; 필살기와는 함께 쓸 수 없음 — Items Rule 6, 2026-12-02), 파워 업, 텔레포트(주무기 탄도), 앵커(충격파 면제) |
| Field Effects | 증폭(위성 레이저는 표식탄을 따른다 — Rule 14) |
| Defense Timing Judgement | 위성 레이저의 판정 tick = 레이저 tick |
| Special Gauge | 필살기 사용 조건(가득 = 10,000) |
| Aiming | 필살기 슬롯 선택 가능 여부(Rule 3), 궤적 가이드 |
| Practice Mode | `scalingN` = 2로 최대 체력·피해 계산 |
| Information Visibility | 무기 이름 Public, `delayCost` Self |
| CPU AI | 원형별 조준 전략 |
| Art Bible / 캐릭터 아트 | 원형별 실루엣, 공통 기체 + 파일럿·무기 모듈 |

## Formulas (공식)

The max_hp_by_frame formula is defined as:

`maxHp = floor(5000 × hpBp / (scalingN × 10000))`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hpBp | int32 | 8,500 / 10,000 / 11,500 | data file (기체 등급) | 체력 배율 |
| scalingN | int32 | 2–8 | calculated (Match Setup; 연습 모드 2) | 인원 배율용 참가 인원 |
| maxHp | int32 | 531–2,875 | calculated | 최대 체력 |

**Output Range:** 1:1 경량 2,125 · 표준 2,500 · 중량 2,875; 4:4 경량 531 · 표준 625 · 중량 718.
**Example:** N = 4, 중량 → floor(5000 × 11500 / 40000) = 1,437.

The weapon_budget formula is defined as (예산 도구 — 게임 중 계산하지 않는다):

```
for σ in {2, 4, 7} m, seed 고정, trials T:
  각 시행: 조준 오차 (ox, oz) ~ N(0, σ²) 수평 2D; 패턴의 각 탄 착탄점 = 대상 + (ox, oz)
           + (RANGE × tan(Δaz/10 °), RANGE × 2 × (Δpow/10) / POWER)   — Δang는 이 근사에서 무시
  피해 = min( Σ_탄 Damage F2(B, falloffBp), capEff )   — falloffBp는 Damage F1(정수, 직격 구 3 m,
         중심 높이 1.5 m), 위성 레이저는 수평 거리 < beamHitRadius일 때만 10,000(그 밖 0)
  딜레이 = delayCost × (피해 > 0 ? 0.8 : 1)               — Turn Delay F1(정수 rhu)
  eff(σ) = Σ 피해 / Σ 딜레이
efficiency = (eff(2) + eff(4) + eff(7)) / 3
shot = σ 4에서의 사격당 평균 피해
```

**기준 조건:** 1:1(N = 2, ×10), 평지, 무풍, 사거리 `RANGE` 100 m, 기준 파워 `POWER` 60, 대상은 표준 기체
(maxHp 2,500, MISS, `capEff` 1,250), 아이템·증폭 없음, 이동 0. 시행 수 20,000, 시드 7. 출시 도구는 실제
코어의 Ballistics·Damage 코드를 평지 테스트 아레나에서 돌린다(위의 착탄점 근사 대신).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| σ | — | 2 / 4 / 7 m | 도구 상수 | 조준 오차(숙련 / 보통 / 초보) |
| efficiency | float64 | — | 도구 출력 | 딜레이 1당 기대 피해(세 σ 평균) |
| shot | float64 | — | 도구 출력 | σ 4의 사격당 기대 피해 |
| E_TARGET | — | 3.6 | 도구 상수 | 표준 기체 주무기의 efficiency 목표 |

**목표:** 주무기 efficiency = `E_TARGET × 10,000 / hpBp` ± 10%(경량 4.24 · 표준 3.60 · 중량 3.13);
보조·필살의 efficiency와 shot은 Rule 2의 배율. 도구는 float64를 쓰지만 피해와 딜레이 계산은 게임과
같은 정수 식이고, 시드가 고정이라 결과는 재현된다.

**Output Range (MVP, 참조 구현 2026-11-19, 시드 7, 20,000 시행):**

| 무기 | B | efficiency (σ2 / σ4 / σ7) | 주무기 대비 효율 | shot | 주무기 대비 한 방 |
|---|---|---|---|---|---|
| 노바 스캐터 | 8 | 4.05 (5.56 / 4.23 / 2.37) | 1.00 | 203 | 1.00 |
| 노바 트윈 헤비 | 23 | 4.39 (6.38 / 4.57 / 2.23) | 1.08 | 297 | 1.46 |
| 노바 메테오 레인 | 17 | 4.87 (5.59 / 5.11 / 3.91) | 1.20 | 449 | 2.21 |
| 타이탄 헤비 셸 | 20 | 3.07 (4.04 / 3.33 / 1.86) | 1.00 | 161 | 1.00 |
| 타이탄 피어서 셸 | 32 | 3.26 (4.78 / 3.42 / 1.60) | 1.06 | 226 | 1.40 |
| 타이탄 기가 임팩트 | 37 | 3.60 (4.13 / 3.78 / 2.91) | 1.17 | 332 | 2.06 |
| 루멘 포톤 빔 | 46 | 3.54 (7.11 / 2.60 / 0.92) | 1.00 | 146 | 1.00 |
| 루멘 하이퍼 빔 | 56 | 3.80 (7.31 / 3.00 / 1.09) | 1.07 | 220 | 1.51 |
| 루멘 프리즘 버스트 | 44 | 4.14 (7.54 / 3.51 / 1.36) | 1.17 | 345 | 2.36 |
| 실바 볼트 애로우 | 35 | 4.15 (6.80 / 4.02 / 1.65) | 1.00 | 206 | 1.00 |
| 실바 헤비 볼트 | 47 | 4.40 (6.93 / 4.40 / 1.88) | 1.06 | 297 | 1.44 |
| 실바 트리플 애로우 | 42 | 4.88 (6.86 / 5.10 / 2.69) | 1.18 | 463 | 2.25 |

모든 MVP 무기가 등급 목표 ±10%와 Rule 2 안에 든다. 루멘은 직격 전용이라 σ에 따른 폭이 가장 크다
(숙련자에게 가장 강하고 초보에게 가장 약하다 — 의도, Pillar 1). 1:1 전탄 직격 합은 메테오 레인
8 × 170 = 1,360, 프리즘 3 × 440 = 1,320, 트리플 3 × 420 = 1,260으로 표준 대상 상한(1,250)을 넘을 수 있다 —
도구는 상한을 넣어 계산했다(Damage Rule 7a).

The satellite_strike formula is defined as:

```
arriveTick = impactTick + SAT_ARRIVE_TICKS            (연출 이벤트, 판정 없음)
strikeTick = impactTick + SAT_BEAM_DELAY_TICKS
레이저 지점 = (x, H(x, z), z)  — 표식탄 기록의 point(탱크 직격이면 그 탱크 중심) 아래 지면
직격 = 수평 거리² < rMm²인 탱크 (축별 mm 양자화, int64; rMm = roundHalfUp(beamHitRadius × 1000),
       빅 붐이면 (rMm × 15000 + 5000) / 10000)  → kind `Beam`, 감쇠 없음(10,000)
그 밖의 탱크는 레이저 피해 없음; 레이저 크레이터 반경 = craterR(= beamHitRadius, 빅 붐이면 × 1.5)
```

**발동 조건:** 표식탄 기록의 kind가 `Terrain` 또는 `Tank`일 때만(`OutOfBounds`·`TickLimit`이면 레이저
없음). `atLaunch` 기록(포신이 막혀 발사 점검에서 끝남, Ballistics Rule 5)도 `Terrain`/`Tank`이면 그 접점
아래로 레이저가 떨어진다 — 쏜 탱크가 맞으면 일반 자기 피해다(Damage Rule 9).

**레이저 기록** `SatBeamStrike{attacker, weaponSlot, markerProjectile, tick = strikeTick, point, rMm, craterRMm, amplified}`
— 아이템 효과(파워 업 `itemAtkBp`, 빅 붐)는 그 `Fire`의 아이템에서 가져온다. Damage Rule 4의 pending hit 출처이고 코어 Test fixtures의 `InjectImpact`가 받는다. `amplified`는 표식탄을
따른다(Field Effects Rule 14).

**이벤트 상한:** 표식 기록당 위성 이벤트 2개(`satelliteArrived`, `beamStruck`). 한 `Fire`의 표식은 탄 수 상한
(24)을 넘지 않으므로 위성 이벤트는 `Fire`당 최대 48개다(Ballistics Rule 11의 "capped by Archetypes"). MVP 최대는
(필살기 + 듀얼 샷은 거부되므로 — Items Rule 6, 2026-12-02 — 필살기 한 사격의 위성 이벤트는 듀얼 샷으로 두 배가 되지 않는다.)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| impactTick | int32 | 0–1,650 | calculated (Ballistics) | 표식탄 착탄 tick(발사 지연 120 + 듀얼 샷 30 + 비행 한계 1,500) |
| SAT_ARRIVE_TICKS | int32 | 36 | data file | 위성 도착 연출(0.6초) |
| SAT_BEAM_DELAY_TICKS | int32 | 60 | data file | 착탄부터 레이저까지(1.0초, 방어 판정 여유) |
| beamHitRadius | float32 (m) → rMm int32 | 2.6–5.0 (MVP 3.5 / 4.0 / 3.5) | data file (무기) | 직격 수평 반경 = 보이는 빔 = 크레이터 |
| H(x, z) | float32 (m) | — | Destructible Terrain | 지면 높이(비행 중 고정) |

**Output Range:** 착탄 후 60 tick(1.0초)에 레이저. `strikeTick` ≤ 1,650 + 60 = 1,710 = Ballistics Rule 14의
`lastEventTick` 상한. 그 `Fire`의 `lastEventTick`은 max(마지막 종료 기록 tick, 마지막 레이저 tick)이다(Ballistics Rule 14). 레이저는 바람·필드의 영향을 받지
않는다.
**Example:** 착탄 tick 140 → 위성 도착 176, 레이저 200.

## Edge Cases (예외 상황)

- **게이지가 가득 차지 않았을 때 필살기**: Aiming이 필살기 슬롯을 고를 수 없게 막는다(Aiming Rule 3). 그래도 `Fire(special)`이 오면 코어가 `WeaponUnavailable`로 거부하고 상태는 그대로다(코어 Rule 5).
- **다연발 탄 중 일부만 경계 밖**: 나간 탄만 피해 없음; 나머지는 정상.
- **위성 레이저 표식탄이 탱크에 직접 맞음**: 표식탄 자체는 피해 없음(착탄 기록 `explodes = false`, Ballistics Rule 10 — B는 레이저에만), 레이저는 그 탱크 중심 아래 지면에.
- **표식탄이 경계 밖이거나 비행 한계(`TickLimit`)**: 레이저 없음.
- **표식탄이 포신 앞에서 막힘(`atLaunch`)**: 지형에 막히면 그 접점 아래, 탱크에 막히면 그 탱크 중심 아래로 레이저 — 자기 피해 가능(F3).
- **빅 붐 + 위성 레이저**: 직격 반경과 크레이터 모두 × 1.5(포톤 3.5 → 5.25 m).
- **프리즘(필살기) + 듀얼 샷**: 함께 쓸 수 없다 — `ItemUnavailable`(Items Rule 6, 2026-12-02).
- **텔레포트 + 루멘**: 텔레포트 탄은 주무기 탄도만 쓰고 원형 효과가 없으므로 레이저 없음(Ballistics Rule 12).
- **메테오 레인을 파워 100으로**: 패턴의 +Δpow는 100에서 잘려(Ballistics Rule 3) 위쪽 퍼짐이 없어진다 — 그대로 둔다.
- **분열 원형이 최고점 전에 착탄**: 분열하지 않고 원탄이 폭발(정의: 분열은 비행 중에만).
- **바운스 탄이 경계 밖으로 튐**: 경계 밖 처리(피해 없음).
- **굴착 탄이 기반암에 닿음**: 기반암 위에서 폭발.
- **충격파로 밀린 탱크가 스테이지 끝 밖으로**: 떨어져 **즉시 탈락**(체력과 무관, 사용자 결정 2026-11-12). 민 사격자에게 귀속(Damage 8(d), `RingOut`).
- **같은 캐릭터를 여러 명이 선택**: 허용(Match Setup — 중복 허용 결정).
- **2:2(N = 4) 중량 기체 1,437 HP**: 등급 배율은 인원과 무관하게 같은 비율로 적용.

## Dependencies (의존성)

**상위 (Upstream):**
- Ballistics — 비행 적분, 패턴, 원형 훅 지점, 착탄 기록.
- Damage, Health & Elimination — 폭발·빔 피해식(F1, F2), 한 사격 상한(예산 도구가 사용).
- Turn Delay Economy — 행동 비용 사용처, F1(예산 도구가 사용).

**하위 (Downstream):**
- Match Setup & Roster(최대 체력), Tank Movement(이동량·속도), Special Gauge, CPU AI, Aiming(궤적 가이드·슬롯), Hit Feel & VFX(빔 반경 = 보이는 빔), Items, Practice Mode, 캐릭터 아트.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-19 반영):**
- Damage, Health & Elimination Rule 2: 빔 직격 반경은 무기 데이터 `beamHitRadius`(2.6 m 고정값 → 무기별, MVP 3.5–4.0 m), 빅 붐 × 1.5; 이름 붙은 MVP 무기 예시는 시험용 수치로.
- Practice Mode·Field Effects·Special Gauge·Items·Hit Feel·Ballistics의 MVP 무기 예시 수치 갱신.
- Registry: `sat_arrive_ticks`, `sat_beam_delay_ticks`(이전 `sat_beam_delay_s`), `beam_hit_radius`(무기별), `frame_move_speed`, `frame_move_m` 참조.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `hpBp` 경량 / 표준 / 중량 | 8,500 / 10,000 / 11,500 | ±1,000 | 등급 체력; 무기 효율 목표도 따라 바뀐다 |
| 이동량 경량 / 표준 / 중량 | 24 / 20 / 16 m | 12–28 | 위치 잡기의 가치 |
| 이동 속도 | 10 / 8 / 6 m/s | 5–12 | 이동 연출 시간 |
| `E_TARGET` | 3.6 | 3.0–4.5 | 전체 피해 템포(매치 길이) |
| 슬롯 배율(Rule 2) | 한 방 × 1.3 / × 2.0, 효율 ±15% / +25% | — | 연속 턴 vs 한 방의 선택 |
| `SAT_BEAM_DELAY_TICKS` | 60 | 45–90 | 위성 방어 판정 여유(하한은 `EARLY_LOCK_MS` 상한 600 ms보다 길어야 함 — Defense Timing Judgement) |
| `beamHitRadius` | 3.5–4.0 m | 2.6–5.0 | 루멘의 관대함 |

**지표:** 등급별 승률(Practice CPU 대전·Alpha 자동 대전), 캐릭터 × CPU 티어 명중률, 캐릭터별 슬롯 사용 비율.

## Visual/Audio Requirements (시각/청각 요구사항)

- 원형마다 발사음·탄 실루엣·폭발 형태가 달라야 한다(멀리서 보고 원형을 알 수 있게).
- 기체 등급은 차체 크기·두께로 구분(경량 = 날렵, 중량 = 두꺼운 장갑). 판정 구는 등급과 무관하게 3 m이므로 차체 차이는 그 안에서만 보인다.
- 위성 레이저 빔의 시각 반경 = `beamHitRadius`(Hit Feel Rule 9: 보이는 폭발 = 피해 범위).

## UI Requirements (UI 요구사항)

- 캐릭터 선택: 이름, 기체 등급(아이콘), 원형, 무기 3종 이름과 한 줄 설명, 정성 지표(사거리·폭발 범위·난이도 별 1–3). 수치 없음(Rule 11).

## Game Feel (게임 감각)

- 같은 원형 안에서도 캐릭터를 바꾸면 손맛이 달라야 한다: 탄속·중력·패턴이 주는 궤적 차이가 핵심(Rule 5의 두 축 규칙).

## Cross-References (상호 참조)

- `design/gdd/ballistics.md` — Rules 3, 5, 10, 11, 12, 14, 17, F2, F3
- `design/gdd/damage-health-elimination.md` — Rules 2, 4, 7a, 8, 9, F1, F2
- `design/gdd/turn-delay-economy.md` — Rules 3, 12, 15, F1
- `design/gdd/match-setup-roster.md` — max_hp
- `design/gdd/items.md` — 빅 붐·듀얼 샷·파워 업·텔레포트·앵커
- `design/gdd/field-effects.md` — Rule 14
- `design/gdd/defense-timing-judgement.md` — 판정 tick
- `design/gdd/aiming.md` — Rule 3
- `design/gdd/special-gauge.md`, `design/gdd/tank-movement.md`, `design/gdd/destructible-terrain.md`, `design/gdd/practice-mode.md`, `design/gdd/information-visibility.md`
- `design/gdd/game-concept.md` — Scope Tiers, Visual Anchor

## Acceptance Criteria (인수 기준)

**Rules 1–3a — 데이터 구동·검증**
- **GIVEN** 새 캐릭터 데이터 파일 하나(원형 1–4 중), **WHEN** 빌드, **THEN** 코드 변경 없이 선택·사용 가능하고 시뮬레이션 결과가 데이터대로 나온다.
- **GIVEN** 무기 데이터에 범위를 벗어난 값(B 0, 패턴 13발, `spawnDelayTicks` 121, 주무기 `delayCost` 80, `beamHitRadius` 5.1, 빔 무기의 `craterR` ≠ `beamHitRadius`), **WHEN** 데이터 검증, **THEN** 각각 빌드가 실패하고 그 검사의 오류 코드가 나온다. **GIVEN** 테스트 로더 오버라이드로 탄 수 상한만 13발로 푼 패턴 + 듀얼 샷(26발), **THEN** 총 탄 수 검사(≤ 24)가 실패한다.
- **GIVEN** 같은 원형의 두 캐릭터가 등급·`speedMul`/`gMul` 대역·패턴 모양·보조·필살 원형 중 한 축만 다름, **THEN** 두 축 규칙으로 빌드가 실패한다; 두 축이 다르면 통과한다. MVP 4명(원형당 1명)은 통과한다.
- **GIVEN** 보조무기의 shot이 주무기의 1.2배인 데이터, **WHEN** 예산 검사, **THEN** Rule 2 위반으로 실패한다; `budgetException`이 있으면 경고만 남긴다.

**Rule 4 / max_hp_by_frame**
- **GIVEN** N = 2, **THEN** 경량 2,125 · 표준 2,500 · 중량 2,875; **GIVEN** N = 8, **THEN** 531 · 625 · 718; **GIVEN** 연습 매치, **THEN** `scalingN` 2로 1:1과 같다.
- 이동량·속도는 Tank Movement AC가 검증한다(중량 16 m, 6 m/s).

**Rule 8–9 / weapon_budget**
- **GIVEN** MVP 12개 무기와 참조 구현(시드 7, 20,000 시행), **WHEN** 예산 도구 실행, **THEN** 출력이 F2 Output Range 표와 소수 둘째 자리까지 같고, 모든 무기가 등급 목표 ±10%와 Rule 2를 만족하며 경고 0개다.
- **GIVEN** 출시 도구(실제 코어 코드, 평지 테스트 아레나), **WHEN** 처음 실행, **THEN** 결과를 골든 CSV로 저장하고 이후 CI는 같은 시드에서 CSV와 정확히 같은지 검사한다(도구는 정수 RNG를 쓰거나 언어 버전을 고정한다); 어떤 무기든 참조 구현과 10% 넘게 다르면 **수치를 재조정하고 이 문서를 고칠 때까지 실패**다.
- **GIVEN** MVP 무기 12종 × 선두 탄 × {(45°, 파워 60), (30°, 파워 90)} = 24발(평지 테스트 아레나, 무풍, 방위 0), **WHEN** 60 Hz 코어로 실행, **THEN** 착탄 지점이 골든 CSV와 ±0.01 m 안이다. 골든 CSV는 코어와 독립된 float32 semi-implicit Euler 참조 스크립트(Ballistics F1·F2, `prototypes/weapon-budget/`)로 한 번 만들어 고정한다. 프로토타입 120 Hz 비교는 튜닝 작업으로 별도(차이를 기록).
- **GIVEN** 실바의 세 무기, **THEN** 모두 `speedMul` 1.35, `gMul` 0.7로 로드된다.

**Rule 6 / F3 satellite_strike**
- **GIVEN** 표식탄이 tick 140에 착탄, **THEN** 위성 도착 이벤트 tick 176, 레이저 tick 200이고 그 `Fire`의 `lastEventTick`은 200이다.
- **GIVEN** 포톤 빔(B 46, 반경 3.5 m) 1:1, MISS, 증폭·아이템 없음, **WHEN** 탱크가 레이저 지점에서 수평 3.499 m, **THEN** `Beam` 이벤트 `dealt` 460; 3.500 m면 피해 없음(`hMm² < 3,500²`).
- **GIVEN** 증폭된 표식탄의 포톤 빔 직격, **THEN** `dealt` 690(460 × 1.5).
- **GIVEN** 빅 붐 포톤 빔, **THEN** `rMm` 5,250, 크레이터 반경 5.25 m.
- **GIVEN** 표식탄이 `OutOfBounds` 또는 `TickLimit`, **THEN** 레이저도 위성 이벤트도 없다.
- **GIVEN** 프리즘 + 듀얼 샷, **THEN** 표식 6발, `SatBeamStrike` 6개, 위성 이벤트 12개.
- **GIVEN** 텔레포트 + 루멘 주무기, **THEN** 레이저 없음.

**Rule 11 — 정보**
- **GIVEN** 캐릭터 선택 화면, **THEN** 무기 수치(B, R, `delayCost`)는 없고 정성 지표 별 3개가 있다; 상대 캐릭터의 `delayCost`는 어떤 메시지에도 없다.

## Open Questions (미해결 질문)

- **원형 5–12 상세 수식** — 각 단계 착수 전에 하위 절 작성(Rule 6 불변식을 따른다).
- ~~충격파로 경기장 밖 낙사 허용 여부~~ → 결정(2026-11-12): 스테이지 끝·경기장 밖으로 떨어지면 무조건 탈락.
- **충격파 장외와 한 사격 상한** — 장외는 상한 예외라 4:4 한 방 즉사 방지(Pillar 5)를 우회한다. Full 단계 전에 `pushBp`(등급별 밀림)나 장외 횟수 제한을 정한다.
- **기체 등급 수치**(±15%, 24/20/16 m, 10/8/6 m/s) — 첫 제안값, VS 플레이테스트에서 등급별 승률로 조정.
- **`windMul`** — 화살형을 바람에 덜 밀리게 할지(현재 1).
- **예산 도구의 사거리·지형** — 기준 100 m 평지 하나로는 화살(평탄 궤적)·강타(큰 R)의 지형 이점이 안 잡힌다. 출시 도구에 사거리 60 / 100 / 150 m와 경사 아레나를 추가할지.
- **40명 이름·설정** — 캐릭터 아트 작업(Craft 도구) 시 원형별로 정리.
