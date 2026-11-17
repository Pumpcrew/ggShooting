# 방어 타이밍 판정 (Defense Timing Judgement)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard)

## Summary (요약)

내게 피해를 줄 탄이 날아오면 화면에 타이밍 트랙이 열리고, 착탄 순간에 맞춰 방어 키를 한 번
누른다. 착탄과의 차이가 **±70 ms 안이면 PERFECT(피해 −50%), ±160 ms 안이면 GREAT(−25%)**,
그 밖이거나 누르지 않으면 MISS(감소 없음)다. 판정은 맞는 사람의 기기에서 하고, CPU는 자기
비공개 난수로 판정한다. 리듬 게임(DJMAX)처럼 기기별 판정 보정을 둔다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Input, Ballistics, Damage, Health & Elimination, Deterministic Simulation Core`

## Overview (개요)

컨셉의 "상대 턴에도 할 일이 있다"(Pillar 2)와 격투 게임 같은 손맛(Pillar 3)을 만드는
시스템이다. 사격이 일어나면 비행 타임라인이 미리 계산되어 모든 기기에 전달되므로(코어 Rule 6),
착탄 tick은 발사 순간 이미 정해져 있다. 맞을 사람의 기기는 그 타임라인을 재생하면서 착탄
순간과 입력 순간의 차이를 재고, 결과를 권위(서버 또는 로컬 기기)에 보낸다. 권위는 모든 판정이
들어오거나 마감이 지나면 피해를 정산한다(코어 Rule 7–8). 판정 창은 네트워크 왕복 시간보다
좁지만, **판정이 각자 기기의 재생 시계로 이루어지므로 지연과 무관하다** — 지연은 결과가
늦게 도착하는 문제일 뿐이고, 이것은 마감 시간으로 처리한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**언제 판정하나**

1. **대상.** 한 번의 `Fire`에서 다른 참가자가 쏜 탄의 대기 피격(pending hit)이 하나라도 있는
   참가자마다 판정 하나를 연다(코어 Rule 7). 적의 탄과 아군의 탄 모두 판정하고, 자기 탄에 맞는
   경우는 판정하지 않는다.
2. **기준 착탄.** 그 참가자의 대기 피격 중 **가장 이른 tick**이 기준이다. 위성 레이저는 표식탄
   착탄이 아니라 레이저가 꽂히는 tick이 기준이다. 판정 결과 하나가 그 비행의 그 참가자 피격
   모두에 적용된다(다연발 여러 발도 하나의 판정).
2a. **트랙 열림.** 판정 트랙은 기준 착탄 `CUE_LEAD_MS` = **1,200 ms 전**에 열린다(사용자 확정
   2026-11-12). 비행이 1,200 ms보다 짧으면 비행 시작과 함께 열린다.
2b. **판정 창은 모든 플랫폼에서 고정.** PERFECT ±70 ms, GREAT ±160 ms는 PC·웹·모바일 모두 같다
   (사용자 결정 2026-11-12 — 기기별 차등 없음). 기기 지연은 판정 보정(Rule 11)으로만 맞춘다.
3. **한 번만 누른다.** 판정 창이 열린 뒤 첫 입력 하나만 센다. 너무 일찍 누르면(GREAT 창 밖)
   그 자리에서 MISS로 확정된다. 판정 후 추가 입력은 무시된다.

**등급과 효과**

4. **등급.** 오차 `Δ = 입력 시각 − 기준 착탄 시각`(F1):
   - `|Δ| ≤ 70 ms` → **PERFECT**: 피해 배율 5,000 bp(−50%)
   - `|Δ| ≤ 160 ms` → **GREAT**: 7,500 bp(−25%)
   - 그 밖, 또는 누르지 않음 → **MISS**: 10,000 bp
   피해 배율은 Damage, Health & Elimination F2의 `defenseBp`로 들어간다.
5. **게이지 보너스.** PERFECT·GREAT 성공 시 판정한 사람의 필살기 게이지가 오른다(프로토타입
   +8 / +4, 값은 Special Gauge가 소유).

**누가 판정하나**

6. **사람.** 맞는 사람이 **자기 기기**에서 직접 누른다. 로컬 AI 대전에서는 기기의 주인
   한 명만 사람이다(한 기기 한 사람, Information Visibility Rule 10).
7. **CPU.** CPU는 입력 없이 자기 **비공개 난수 스트림**(코어 Rule 9)으로 등급을 뽑는다(F3). 등급별
   확률은 CPU 티어마다 CPU AI가 정한다. MVP 기본값(프로토타입): PERFECT 20% · GREAT 35% · MISS 45%.
   아군 CPU·적 CPU 같은 규칙.
8. **원격 사람.** 온라인에서 다른 사람은 그 사람 기기에서 판정해 결과를 보낸다. 연결이 끊겼거나
   마감까지 결과가 없으면 MISS(Rule 11).

**시간 측정**

9. **재생 시계 기준.** 기기는 받은 비행 타임라인을 재생하면서, 기준 착탄 tick이 화면에 나오는
   순간(`impactShownAt`)과 방어 입력 이벤트의 타임스탬프(`pressAt`, 입력 이벤트 자체의 고해상도
   시각)를 같은 로컬 시계로 잰다. 네트워크 지연은 Δ에 들어가지 않는다.
10. **기준 착탄 전까지 연출 속도 1.0×.** 슬로 모션·히트 스톱 같은 시간 조작 연출은 그 기기의 판정
    기준 착탄 **이후**에만 쓴다(Hit Feel & VFX). 그래야 화면의 착탄과 판정 시각이 일치한다.
11. **판정 보정.** 설정에 **판정 보정**(−100 ~ +100 ms, 5 ms 단위, 기본 0)을 둔다. 화면·입력 장치의
    지연을 사용자가 맞춘다. `Δ`에 보정을 더해 등급을 정한다(F1). 설정 화면에 보정용 연습 트랙을 둔다.
12. **결과 전송.** 기기는 `DefenseResult {target, flightId, deltaMs (보정 후, 정수), pressed}`를
    권위에 보낸다. 권위는 `deltaMs`로 등급을 **다시 계산**한다(기기가 보낸 등급을 믿지 않음 — 등급
    경계 변경도 서버에서만 하면 됨).
13. **마감.** 권위는 `Fire` 처리 후 `비행 재생 길이 + DEF_GRACE_MS`(2,000 ms)까지 결과를 기다린다(F2).
    그 안에 오지 않은 대상은 MISS로 대체한다. 대체 후 늦게 온 결과는 거부한다(코어 Rule 7).
    로컬(오프라인)에서는 재생이 끝나면 바로 정산한다.

**공개 범위**

14. 판정 트랙은 맞는 사람 화면에만 열린다. 등급 결과는 정산 후 Public(Information Visibility Rule 3).
    입력 오차(ms)는 본인에게만(Self) 표시한다("PERFECT −12 ms").

### States and Transitions (상태와 전이)

| 상태(대상별) | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Closed` | 대기 피격 없음 | `Open`(대기 피격 생김, 기준 착탄 `CUE_LEAD_MS` 전) |
| `Open` | 트랙 표시 시작 | `Judged`(입력), `Missed`(GREAT 창이 지남·너무 이른 입력) |
| `Judged` / `Missed` | 등급 확정 | `Sent`(결과 전송) |
| `Sent` | 권위가 받음 | — (정산) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | 방어 단계, `DefenseResults` 수락·거부, 스트림 시드 파생(CPU 스트림은 CPU 컨트롤러가 보유) |
| Ballistics / Character & Weapon Archetypes | 기준 착탄 tick(위성 레이저는 레이저 tick) |
| Damage, Health & Elimination | `defenseBp` |
| Special Gauge | 성공 보너스 |
| Input | 방어 키(Space, 모바일 방어 버튼), 입력 타임스탬프 |
| Aiming | 판정 창이 열리면 Space는 방어 전용 |
| CPU AI | 티어별 등급 확률 |
| Hit Feel & VFX | 판정 연출, 기준 착탄 전 시간 조작 금지 |
| Network Turn Sync | 결과 전송·마감, 이상 탐지 |
| Settings | 판정 보정 |
| Contextual HUD | 타이밍 트랙, 등급 표시 |

## Formulas (공식)

The judgement_grade formula is defined as:

`Δ = round(pressAt − impactShownAt) + calibrationMs`; `|Δ| ≤ 70 → PERFECT`, `|Δ| ≤ 160 → GREAT`, otherwise `MISS`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| pressAt | double (ms) | — | calculated (입력 이벤트) | 입력 시각 |
| impactShownAt | double (ms) | — | calculated (재생) | 기준 착탄이 화면에 나온 시각 |
| calibrationMs | int32 (ms) | −100 – +100 | 설정 | 판정 보정 |
| WIN_PERFECT_MS | int32 | 70 | data file | PERFECT 창 |
| WIN_GREAT_MS | int32 | 160 | data file | GREAT 창 |
| Δ | int32 (ms) | — | calculated | 보정 후 오차 |

**Output Range:** PERFECT 창 141 ms, GREAT 창 321 ms(양쪽 합). 60 fps에서 PERFECT 창은 약 8.5 프레임.
**Example:** 착탄 12 ms 뒤 입력, 보정 0 → Δ = +12 → PERFECT.

The defense_deadline formula is defined as:

`deadline = fireProcessedAt + playbackMs + DEF_GRACE_MS`, `playbackMs = lastEventTick × 1000 / 60`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| lastEventTick | int32 | 0–1,710 | calculated (타임라인) | 마지막 이벤트 tick(레이저 지연 포함). 상한 = 발사 지연 120 + 듀얼 샷 30 + 비행 한계 1,500 + 레이저 60(Ballistics Rule 14) |
| DEF_GRACE_MS | int32 (ms) | 2,000 | data file | 지연 여유 |
| deadline | int64 (ms) | — | calculated (권위) | 이후는 MISS 대체 |

**Output Range:** 보통 비행 2.5–4 s → 마감 4.5–6 s.
**Example:** 마지막 이벤트 tick 180 → 3,000 + 2,000 = 5,000 ms 뒤 마감.

The cpu_grade formula is defined as:

`r = rand_range(10000)` (CPU 비공개 스트림); `r < pPerfect → PERFECT`, `r < pPerfect + pGreat → GREAT`, otherwise `MISS`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| pPerfect | int32 (bp) | 0–10,000 | data file (CPU 티어) | CPU AI 티어 표(티어 1: 500 … 티어 8: 4,500); 2,000은 티어 4–5 근사 |
| pGreat | int32 (bp) | 0–10,000 | data file (CPU 티어) | CPU AI 티어 표(티어 1: 2,000 … 티어 8: 4,000) |

**Output Range:** 대상 CPU 판정 하나당 1회 뽑기. 기대 피해 배율(기본값) = 0.2 × 0.5 + 0.35 × 0.75 + 0.45 × 1 = 0.8125.
**Example:** r = 4,100 → GREAT.

## Edge Cases (예외 상황)

- **같은 비행에서 여러 발이 시간차로 맞음**: 가장 이른 착탄 기준 판정 하나가 모두에 적용(Rule 2). 다연발 마지막 탄에 맞춰 눌러도 기준은 첫 탄.
- **아군 탄에 맞음**: 판정한다(Rule 1). 아군의 오폭도 막을 수 있다.
- **내 탄이 나에게 튐**: 판정 없음, 10,000 bp.
- **착탄 직전 탭(+0 ms 전)과 보정**: 보정 후 값으로만 판정.
- **기기가 느려 프레임이 끊김**: 입력 이벤트 타임스탬프와 재생 시계로 재므로 프레임 수와 무관; 재생 자체가 크게 밀리면(> 100 ms) 재생 시계를 기준 착탄에 맞춰 다시 동기화한 뒤 판정.
- **판정 창이 열린 채 연결 끊김**: 마감 후 MISS.
- **결과가 정해진 범위 밖의 값(Δ ±10,000 ms 등)**: 권위가 MISS로 처리하고 이상 기록.
- **방어 대상이 이미 앞선 피격으로 탈락**: 정산에서 남은 피격이 버려지므로 판정 결과도 의미 없음(코어 Rule 8).
- **위성 레이저**: 표식탄이 떨어질 때가 아니라 레이저가 꽂힐 때 누른다.

## Dependencies (의존성)

**상위 (Upstream):**
- Input, Ballistics, Damage, Health & Elimination, Deterministic Simulation Core.

**하위 (Downstream):**
- Special Gauge(성공 보너스), CPU AI(티어 확률), Hit Feel & VFX(연출 시간 규칙), Network Turn Sync(마감·이상 탐지), Contextual HUD, Tutorial(4단계 방어 타이밍), Settings(판정 보정).

**이 GDD가 요구하는 다른 문서 변경:** 없음. (Hit Feel & VFX GDD 작성 시 Rule 10을 반영해야 함 — 시스템 인덱스 메모.)

## Visual/Audio Requirements (시각/청각 요구사항)

- 타이밍 트랙: 착탄 선을 향해 표식이 다가오고, PERFECT·GREAT 구간이 색으로 보인다(프로토타입).
- 등급 표시: PERFECT 금색, GREAT 녹색, MISS 붉은색 큰 글자 + 등급별 효과음과 방패 이펙트.
- 판정 순간 진동(모바일).

## UI Requirements (UI 요구사항)

- **다른 UI와 간섭 금지(사용자 결정 2026-11-12).** 타이밍 트랙과 방어 버튼은 모든 플랫폼에서 화면
  중앙(착탄이 보이는 영역)·조준 패드·턴 순서 바·체력 바를 가리지 않는 크기와 위치로 둔다:
  - 트랙: 화면 높이의 6% 이하, 하단 중앙 HUD 안전 영역 안, 반투명;
  - 모바일 방어 버튼: 최소 터치 영역 48 × 48 dp(권장 72 dp), 오른쪽 엄지 영역, 발사 버튼과 같은 자리를
    공유(상대 턴에는 발사가 없으므로 겹치지 않음), 기기 안전 영역(노치·홈 바) 밖;
  - PC·웹: 같은 배치, 키보드 Space 안내만 추가.
  판정 창이 열릴 때만 활성.
- 결과 화면에 내 판정 통계(PERFECT/GREAT/MISS 비율, 평균 오차).

## Game Feel (게임 감각)

- PERFECT는 격투 게임의 저스트 가드처럼 느껴져야 한다: 짧은 정지(착탄 후), 금속 반향음, 피해 숫자가 반으로 깎이는 연출.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 6–9
- `design/gdd/damage-health-elimination.md` — Rule 5, F2
- `design/gdd/character-weapon-archetypes.md` — satellite_strike
- `design/gdd/information-visibility.md` — Rules 3, 10

## Acceptance Criteria (인수 기준)

**Rules 1–3**
- **GIVEN** 다연발 5발 중 3발이 나에게 맞는 비행, **THEN** 판정 창은 하나이고 첫 착탄 tick 기준이며, 등급이 세 피격 모두에 적용된다.
- **GIVEN** 내 탄이 나에게 맞음, **THEN** 판정 창이 열리지 않는다.
- **GIVEN** 판정 창에서 기준 착탄 300 ms 전에 누름, **THEN** 즉시 MISS 확정, 이후 입력 무시.

**Rule 4 / judgement_grade**
- **GIVEN** Δ = +12, −70, −71, +160, +161 ms, **THEN** PERFECT, PERFECT, GREAT, GREAT, MISS.
- **GIVEN** 보정 +20 ms, 실제 오차 −85 ms, **THEN** Δ = −65 → PERFECT.

**Rules 9–10**
- **GIVEN** 왕복 지연 200 ms의 온라인 매치, **WHEN** 착탄 순간 정확히 누름, **THEN** PERFECT(지연과 무관).
- **GIVEN** 기준 착탄 전, **THEN** 재생 속도는 1.0×이고 슬로 모션·히트 스톱이 없다.

**Rules 12–13 / defense_deadline**
- **GIVEN** 기기가 등급 "PERFECT"와 deltaMs = 150을 보냄, **THEN** 권위는 GREAT로 정산한다.
- **GIVEN** 마감까지 결과가 없음, **THEN** MISS로 정산되고 늦게 온 결과는 거부된다.

**Rule 7 / cpu_grade**
- **GIVEN** 같은 시드, **WHEN** 같은 매치 재현, **THEN** CPU 판정 등급이 같다; **GIVEN** 10,000번 뽑기, **THEN** PERFECT 20% ± 1.5, GREAT 35% ± 1.5.

## Open Questions (미해결 질문)

- ~~`CUE_LEAD_MS`~~ → 결정(2026-11-12): 1,200 ms 유지.
- ~~봇·매크로 입력 방지~~ → 결정(2026-11-12): 아래 "제안 조합" 채택.

## 부정 입력 대응 (Anti-Macro — 2026-11-12 사용자 승인)

전제: 비행 타임라인은 화면을 그리기 위해 클라이언트에 있어야 하므로 착탄 시각을 숨길 수 없다.
따라서 "입력 자체를 막는" 방법은 없고, **잡아내고 불이익을 주는** 방법을 조합한다.

| # | 대안 | 방법 | 장점 | 단점 |
|---|---|---|---|---|
| A | **오차 분포 통계 탐지** (권장, 핵심) | 서버가 계정별 최근 N(예: 200)회 `deltaMs`를 모은다. 사람은 평균 오차가 0 근처라도 표준편차가 대개 25–60 ms다. 표준편차가 비정상적으로 작거나(예: < 8 ms), PERFECT 비율이 상위 0.1%를 꾸준히 넘거나, 오차가 프레임 단위로 고르게 떨어지면 의심 점수를 올린다. | 클라이언트 변경 없음, 모든 플랫폼 공통 | 숙련자 오탐 가능 → 자동 제재 금지, 점수만 |
| B | **그림자 매칭** | 의심 점수가 높은 계정은 의심 계정끼리 매칭(랭크만). 공개 제재 없음. | 오탐 피해가 작음, 일반 유저 보호 | 의심 계정이 적으면 대기 시간 증가 |
| C | **리플레이 검토 + 신고** | 랭크 리플레이에 입력 시각 기록. 신고 누적 또는 A 점수 상위 계정을 운영자가 검토. | 최종 판단은 사람 | 운영 인력 필요(1인 개발 부담) |
| D | **입력 출처 확인** | 웹은 `isTrusted` 입력 이벤트만, PC는 가상 입력 장치 탐지, 모바일은 접근성 매크로 탐지. | 단순 매크로 차단 | 우회 쉬움, 정상 보조 기기 오탐 위험 |
| E | **랭크 보상 상한** | 판정이 랭크 점수에 주는 영향을 간접적으로만 둔다(승패만 반영, 판정 통계는 점수에 미반영). | 매크로 이득 축소 | 매크로의 전투 이득 자체는 남음 |
| F | **판정 데이터 서명** | 클라이언트가 입력 이벤트 열을 함께 보내고 서버가 재생 시계와의 일관성 검사(예: 입력이 프레임 경계에 정확히 붙는지). | A를 보강 | 구현 복잡, 웹은 위변조 쉬움 |

**채택 조합 (사용자 승인 2026-11-12):** Alpha(온라인) 시점에 **A + B + E**를 기본으로 넣고, **C**는
신고 기능만 먼저, **D**는 웹 `isTrusted`만. F는 보류. 로컬 AI 대전은 대응하지 않는다(혼자 하는 모드).
임계값(표준편차 < 8 ms 등)과 운영 절차는 Network Turn Sync / Ranking GDD에서 구체화한다.
- ~~판정 창 크기의 모바일 차등~~ → 결정(2026-11-12): 모든 판정 창 고정, UI는 모든 플랫폼에서 간섭 없는 크기로(UI 요구사항).
