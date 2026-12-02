# 방어 타이밍 판정 (Defense Timing Judgement)

> **상태 (Status)**: Approved (first review 2026-11-23: NEEDS REVISION → revised; reduced-scope check 2026-11-23 → fixes applied)
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-23
> **최종 검증 (Last Verified)**: 2026-11-23
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard)

## Summary (요약)

내게 피해를 줄 탄이 날아오면 화면에 타이밍 트랙이 열리고, 착탄 순간에 맞춰 방어 키를 한 번
누른다. 착탄과의 차이가 **±50 ms 안이면 PERFECT(피해 −50%), ±120 ms 안이면 GREAT(−25%)**,
그 밖이거나 누르지 않으면 MISS(감소 없음)다(사용자 결정 2026-11-23으로 좁힘). 판정은 맞는 사람의
기기에서 재생 시계로 재고, 권위가 등급을 다시 계산한다. CPU는 자기 비공개 난수로 판정한다. 리듬
게임(DJMAX)처럼 기기별 판정 보정을 둔다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Input, Ballistics, Damage, Health & Elimination, Deterministic Simulation Core`

## Overview (개요)

컨셉의 "상대 턴에도 할 일이 있다"(Pillar 2)와 격투 게임 같은 손맛(Pillar 3)을 만드는
시스템이다. 사격이 일어나면 비행 타임라인이 미리 계산되어 모든 기기에 전달되므로(코어 Rule 6),
착탄 tick은 발사 순간 이미 정해져 있다. 맞을 사람의 기기는 그 타임라인을 재생하면서 착탄 예정
시각과 입력 순간의 차이를 같은 로컬 시계로 재고, 결과를 권위(서버 또는 로컬 기기)에 보낸다.
권위는 모든 판정이 들어오거나 마감이 지나면 피해를 정산한다(코어 Rule 7–8). 판정 창은 네트워크
왕복 시간보다 좁지만, **판정이 각자 기기의 재생 시계로 이루어지므로 지연과 무관하다** — 지연은
결과가 늦게 도착하는 문제일 뿐이고, 이것은 마감 시간으로 처리한다.

## Player Fantasy (플레이어 판타지)

"저스트 가드." 큰 탄이 머리 위로 떨어지는 순간 정확히 막아 피해를 반으로 깎고, 금속 반향과 함께
게이지가 차오른다. 상대 턴에도 내 손이 결과를 바꾼다. 너무 성급하면 실패하고, 침착하면 막는다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**언제 판정하나**

1. **대상.** 한 번의 `Fire`에서 다른 참가자가 쏜 탄의 대기 피격(pending hit)이 하나라도 있는
   참가자마다 판정 하나를 연다(코어 Rule 7). 적의 탄과 아군의 탄 모두 판정하고, 자기 탄에 맞는
   경우는 판정하지 않는다(grade `None` — Damage Rule 5). **연습 표적(controller `Target`)과 `Inactive`
   표적은 판정하지 않는다**(코어 Rule 15(c), Damage Rule 5).
2. **기준 착탄.** 그 참가자의 대기 피격 중 **가장 이른 tick**(`refTick`)이 기준이다. 위성 레이저는 표식탄
   착탄이 아니라 레이저가 꽂히는 tick(`strikeTick` = 착탄 + 60 — Archetypes F3)이 기준이다. 판정 결과 하나가
   그 비행의 그 참가자 피격 모두에 적용된다(다연발 여러 발도 하나의 판정). 판정 기기는 기준 탄(또는 레이저
   지점)을 월드에서 강조하고, 뒤따르는 피격은 트랙에 흐린 눈금으로 보여 준다(한 번에 전부 막는다는 것이 읽히게).
2a. **트랙 열림.** 트랙은 기준 착탄 `CUE_LEAD_MS` = **1,200 ms 전**에 열린다(사용자 확정 2026-11-12).
   재생 tick 0부터 기준 착탄까지가 1,200 ms보다 짧으면 tick 0과 함께 열린다. **최소 안내(사용자 결정
   2026-11-23):** 그 시간이 `MIN_CUE_LEAD_MS`(700 ms)보다 짧으면, 판정 기기는 tick 0 화면을 부족한 만큼
   (`preRollMs`) 멈춘 채 트랙을 먼저 열고 재생한다(연출만 늦추고 타임라인은 바뀌지 않는다).
   `preRollMs = max(0, MIN_CUE_LEAD_MS − ceil(refTick × 1000 / 60))` (정수 ms).
2b. **판정 창은 모든 플랫폼에서 고정.** PERFECT ±50 ms, GREAT ±120 ms는 PC·웹·모바일 모두 같다
   (사용자 결정 2026-11-12 기기별 차등 없음, 2026-11-23 크기 조정). 기기 지연은 판정 보정(Rule 11)으로만 맞춘다.
3. **한 번만 누른다.** 트랙이 열린 뒤의 **첫 입력** 하나만 센다(Rule 9a). 보정 후 오차 `Δ`가
   `−EARLY_LOCK_MS`(−400 ms) 이상 `−WIN_GREAT_MS`(−120 ms) 미만이면 그 자리에서 MISS로 확정된다. 그보다
   이른 입력(Δ < −400)은 **무시**하고 판정은 계속 열려 있다(사용자 결정 2026-11-23 — 위성 표식탄(−1,000 ms)이나
   다연발 첫 탄 같은 미끼에 대한 반응은 용서하고, 마구 누르기는 벌한다). 판정 후 추가 입력은 무시된다.

**등급과 효과**

4. **등급.** `Δ`(F1):
   - `|Δ| ≤ WIN_PERFECT_MS`(50) → **PERFECT**: 피해 배율 5,000 bp(−50%)
   - `|Δ| ≤ WIN_GREAT_MS`(120) → **GREAT**: 7,500 bp(−25%)
   - 그 밖, 또는 누르지 않음 → **MISS**: 10,000 bp
   피해 배율은 Damage, Health & Elimination F2의 `defenseBp`로 들어간다(한 사격 상한도 등급에 따라 — Damage Rule 7a).
5. **게이지 보너스.** PERFECT +800, GREAT +400(게이지 10,000 기준, 화면 +8% / +4%; 위기 시 배율과 "실제 피해 0이면 0"은
   Special Gauge Rules 5–6이 소유). **적의 탄에 대한 판정만** 보너스를 준다 — 아군 탄의 판정은 피해 감소만 있고
   게이지는 없다(사용자 결정 2026-11-23, 아군 스플래시로 게이지를 모으는 악용 방지).

**누가 판정하나**

6. **사람.** 맞는 사람이 **자기 기기**에서 직접 누른다. 로컬 AI 대전에서는 기기의 주인 한 명만 사람이다
   (한 기기 한 사람, Information Visibility Rule 10). **연습 표적 사격**(Practice Mode Rule 15)은 내 턴에 나를
   향하므로 내 턴에도 판정 창이 열린다; 그동안 Space와 모바일 공용 버튼은 방어 전용이고 충전·발사는
   시작되지 않는다(Aiming Edge Cases). 연습의 판정은 로컬 권위가 하고 게이지 보너스도 준다.
7. **CPU.** CPU는 입력 없이 자기 **비공개 난수 스트림**(코어 Rule 9)으로 등급을 뽑는다(F3). 등급별 확률은
   CPU 티어마다 CPU AI 티어 표(`pPerfect`, `pGreat`)가 정한다(데이터 검증: `pPerfect + pGreat ≤ 10,000`).
   **뽑는 규칙:** 판정 대상 CPU마다 비행당 정확히 한 번 `rand_range(10000)`, 권위가 `AwaitingDefense`에 들어가는
   순간 대상 index 오름차순, 그 CPU 자신의 스트림에서. 같은 비행의 앞선 피격으로 탈락할 대상도 뽑는다.
   매치 스트림은 쓰지 않는다. 온라인에서는 권위의 CPU 컨트롤러가 뽑고, 등급은 정산 전 클라이언트에 보내지 않는다.
8. **원격 사람.** 온라인에서 다른 사람은 그 사람 기기에서 판정해 결과를 보낸다. 연결이 끊겼거나 마감까지
   결과가 없으면 MISS(Rule 13).

**시간 측정**

9. **재생 시계 기준 (2026-11-23).** 판정 기기는 입력 이벤트와 **같은 단조 시계**를 쓴다(Unity
   `InputEvent.time` ↔ `Time.realtimeSinceStartupAsDouble`, 웹 `event.timeStamp` ↔ `performance.now()` — **웹은 jslib 경로 필수**: capture 리스너의
   `timeStamp`와 `performance.now()`를 쓴다, Input Rule 11, 2026-12-01). 기준 시각은 화면 프레임이 아니라 **예정 시각**이다:
   `impactAt = playbackAnchor + preRollMs + refTick × 1000 / 60 + pausedMs` (`playbackAnchor` = 재생 tick 0을 시작한 시각 — 연출 재생 큐에서 그 비행 차례가 와서 컷인이 끝난 때(Camera Rule 11c),
   한 번만 정함). 재생은 이 시계를 따라간다(연출 시계 `contentMs`는 여기서 Hit Feel의 시간 늘림 `stretchMs`를 뺀 값 — 늘림은 그 기기의 판정 확정 뒤에만 쌓이므로 `impactAt`에는 항이 없다, Hit Feel F4) — 프레임이 늦으면 tick을 건너뛰고 늦추지 않는다(건너뛴 tick의 이벤트 —
   착탄 이펙트·효과음 — 는 다음 프레임에 그대로 낸다). 필살기 컷인은 모든 기기에서 재생 tick 0 전에(`playbackAnchor` 이전)
   재생하고, 그 시간 `cutInMs`(필살기 `Fire`면 `SPECIAL_CUTIN_MS` 600, 아니면 0 — Special Gauge)를 마감에 더한다(Rule 13).
   컷인을 끈 기기는 바로 재생한다(마감은 그대로). 판정 창이 열린 동안
   기준을 다시 맞추는(재동기화) 일은 없다. 네트워크 지연은 Δ에 들어가지 않는다.
9a. **입력의 정의.** 트랙이 열린 뒤의 누름(key-down, `repeat = false`)·**방어 버튼 위의** 터치 시작(pointerdown, 첫 손가락)만 센다
   (화면의 다른 곳 터치는 카메라 조작이므로 세지 않는다; 창이 열린 동안 버튼 둘레 24 dp 안에서 시작한 터치는 카메라
   조작으로도 쓰지 않고 무시한다 — Input Rule 8, Camera Rule 10a).
   창이 열리기 전부터 눌려 있던 키는 한 번 뗀 뒤에만 센다(Input Rule 3). 키를 바꾼 방어 동작도 같다(Input Rule 6a).
   뗌은 무시한다.
10. **판정 확정 전까지 연출 속도 1.0×.** 슬로 모션·히트 스톱 같은 시간 조작은 그 기기의 판정이 **확정된 뒤**
    (입력했거나 `judgeCloseAt`이 지난 뒤)에만 쓴다(Hit Feel & VFX Rule 5). 그래야 화면의 착탄과 판정 시각이 일치한다.
    판정 트랙은 항상 실제 시간으로 움직인다.
11. **판정 보정.** 설정에 **판정 보정**(−100 ~ +100 ms, 5 ms 단위, 기본 0)을 둔다. 화면·입력 장치의 지연을
    사용자가 맞춘다: `Δ = raw + calibrationMs`(F1). 화면이나 입력이 늦어 늘 늦게 찍히는 기기는 **−값**, 늘 일찍 찍히는
    기기는 **+값**이다. 값은
    트랙이 열리는 순간 고정된다. 값은 **그 기기에만** 저장한다(계정 동기화 없음 — Settings Rule 5a, 2026-12-01). 설정 화면에 보정 연습 트랙을 둔다(게임 밖에서만 — Settings Rule 5): 16번 누르고, 원시 오차 중앙값의 반대 부호를
    5 ms 단위로 반올림해 제안한다.
11a. **창 닫힘.** `judgeOpenAt = max(playbackAnchor, impactAt − CUE_LEAD_MS)`, `judgeCloseAt = impactAt + WIN_GREAT_MS − calibrationMs`.
    닫히는 순간까지 입력이 없으면 MISS로 확정된다.
11b. **일시정지·포커스.** 로컬(오프라인)에서 재생이 멈추면(Esc 메뉴, 탭 이탈, 세로 회전 — Menus) 판정 시계도 함께
    멈추고 멈춘 시간을 `pausedMs`에 더한다; 멈춘 동안의 입력은 무시한다. 온라인에서는 멈추지 않는다 — 포커스를 잃거나
    탭이 숨겨지면 입력이 없으므로 `judgeCloseAt`에 MISS다. 로컬 권위는 마감(Rule 13)을 쓰지 않으므로 일시정지가
    길어도 MISS로 대체되지 않는다.
12. **결과 전송.** 판정이 확정되면(입력 또는 창 닫힘) 기기는 권위에
    `DefenseInput{flightId, target, pressed, rawDeltaMs, calibrationMs, clientGrade}`를 보낸다(`rawDeltaMs` =
    `RoundHalfAwayFromZero(pressAt − impactAt)`, `clientGrade`는 표시용). 권위는 다음 순서로 검사하고 등급을
    **다시 계산**한다(기기가 보낸 등급을 믿지 않음):
    1. 보낸 연결이 `target`의 주인인가(아니면 버림);
    2. 그 비행에 `target`의 방어 단계가 있는가;
    3. 그 대상의 첫 메시지만 받는다(이후는 버림);
    4. `calibrationMs`를 −100…+100으로 자른다;
    5. `pressed = false`이면 MISS;
    6. `pressed = true`이고 `Δ = rawDeltaMs + calibrationMs`(4의 자른 값)가 `[−EARLY_LOCK_MS, WIN_GREAT_MS]` 밖이면 MISS로
       하고 이상으로 기록한다(정상 기기는 −400보다 이른 입력을 보내지 않고, 창은 Δ = +120에서 닫힌다);
    7. 그 밖에는 F1로 등급.
    권위는 사람 등급, CPU 등급(Rule 7), MISS 대체(Rule 13)를 모아 코어 명령
    `DefenseResults(flightId, results[] = {target, grade}, 대상 index 오름차순)`을 만든다(코어 Rule 4, 7). 명령 로그에는
    등급이 남으므로 등급 경계를 바꿔도 옛 로그의 재생은 같다. `rawDeltaMs`·`calibrationMs`는 이상 탐지(부정 입력
    대응 A)용으로만 서버에 남는다.
13. **마감.** 대상별 `deadline = fireProcessedAt + cutInMs + max(MIN_CUE_LEAD_MS, ceil(refTick × 1000 / 60)) + WIN_GREAT_MS + 100 + DEF_GRACE_MS`
    (= `cutInMs + preRollMs + ceil(refTick × 1000 / 60)` + …)
    (권위의 단조 시계, F2). 비행의 마감은 대상들 중 가장 늦은 값이다. 마감 시각 이후(≥)에 도착한 결과는 거부하고
    MISS로 대체한다(코어 Rule 7). **로컬(오프라인) 권위는 마감을 쓰지 않는다:** 모든 대상의 결과(사람은 입력 또는
    `judgeCloseAt`, CPU는 Rule 7)가 확정되는 즉시 정산한다(재생 끝을 기다리지 않는다).

**공개 범위**

14. 판정 트랙은 맞는 사람 화면에만 열린다. 등급 결과는 권위가 `DefenseResults`를 적용할 때(그 비행의 정산) Public이
    된다(Information Visibility Rule 3) — 판정 대상이 아닌 기기는 착탄 순간 중립 이펙트를 보이고 정산 뒤 등급 표식을
    보인다(Hit Feel Rule 12). 입력 오차(ms)와 보정값은 본인에게만(Self) "빠름 12 ms / 느림 12 ms"로 표시한다. 계정별 오차
    통계는 서버 전용, 랭크 리플레이의 입력 시각은 운영자 전용이다.

### States and Transitions (상태와 전이)

| 상태(대상별) | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Closed` | 대기 피격 없음 | `Open`(`judgeOpenAt`; 남은 시간 < 700 ms면 `Open.PreRoll`로 시작) |
| `Open.PreRoll` (Open의 하위 상태) | tick 0 화면을 멈추고 트랙 표시 — 창은 이미 열려 입력을 받는다 | `Open.Playing`(`preRollMs` 지남), `Judged` / `Missed`(Open과 같음) |
| `Open` / `Open.Playing` | 트랙 표시 | `Judged`(유효 입력), `Missed`(`Δ`가 −400…−121 · `judgeCloseAt` 지남) |
| `Judged` / `Missed` | 등급 확정 | `Sent`(`DefenseInput` 전송) |
| `Sent` | 권위가 받음 | — (정산) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | 방어 단계(Rule 7), `DefenseResults(flightId, {target, grade}[])` 수락·거부(Rule 4), CPU 비공개 스트림(Rule 9), 연습 규칙(Rule 15) |
| Ballistics / Character & Weapon Archetypes | 기준 착탄 tick(위성 레이저는 `strikeTick`), `lastEventTick` |
| Damage, Health & Elimination | `defenseBp`, grade `None`(자기·표적), 등급에 따른 한 사격 상한 |
| Special Gauge | 성공 보너스(+800 / +400, 적 탄만) |
| Input | 방어 키(Space, 모바일 공용 버튼), 이벤트 시각(Rule 11), 누름 정의, 턴 전환 시 다시 누르기(Rule 3) |
| Aiming | 판정 창이 열리면 Space는 방어 전용(연습 표적 사격 포함) |
| CPU AI | 티어별 `pPerfect`·`pGreat` |
| Hit Feel & VFX | 판정 확정 전 시간 조작 금지(Rule 5), 다른 기기의 등급 표식(Rule 12) |
| Practice Mode | 표적 제외, 표적 사격의 내 턴 판정 |
| Tutorial | 트랙 표시 배율(`TRACK_DISPLAY_SCALE`) |
| Information Visibility | 등급 Public(정산 시), 오차·보정 Self, 서버 통계 |
| Network Turn Sync | 결과 전송·마감, 이상 탐지 |
| Settings | 판정 보정과 연습 트랙 |
| Contextual HUD | 타이밍 트랙, 등급 표시 |

## Formulas (공식)

The judgement_grade formula is defined as:

`raw = RoundHalfAwayFromZero(pressAt − impactAt)`, `Δ = raw + calibrationMs`; `|Δ| ≤ 50 → PERFECT`, `|Δ| ≤ 120 → GREAT`, `−400 ≤ Δ < −120 → MISS(즉시)`, `Δ < −400 → 무시`, 그 밖·누르지 않음 → `MISS`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| pressAt | double (ms) | — | 입력 이벤트(Rule 9) | 입력 시각 |
| impactAt | double (ms) | — | Rule 9 | 기준 착탄 예정 시각 |
| calibrationMs | int32 (ms) | −100 – +100 (5 ms 단위) | 설정 | 판정 보정(창이 열릴 때 고정) |
| WIN_PERFECT_MS | int32 | 50 | data file | PERFECT 반폭 |
| WIN_GREAT_MS | int32 | 120 | data file | GREAT 반폭 |
| EARLY_LOCK_MS | int32 | 400 | data file | 이보다 이른 입력은 무시 |
| Δ | int32 (ms) | — | calculated | 보정 후 오차 |

**Output Range:** PERFECT 창 101 ms, GREAT 창 241 ms(양쪽 합). 사람 오차 σ 40 ms(보정 후 평균 0)이면 PERFECT 약 79%, σ 60 ms면 약 60% — 플레이테스트 목표는 PERFECT 비율 중앙값 50–65%(Tuning Knobs).
**Example:** 착탄 12 ms 뒤 입력, 보정 0 → Δ = +12 → PERFECT; 원시 +50.5 ms → raw 51 → GREAT.

The defense_deadline formula is defined as:

`deadline = fireProcessedAt + cutInMs + max(MIN_CUE_LEAD_MS, ceil(refTick × 1000 / 60)) + WIN_GREAT_MS + 100 + DEF_GRACE_MS` (대상별; 비행 마감 = 최댓값; 온라인 권위만)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| refTick | int32 | 0–1,710 | 타임라인 | 그 대상의 기준 착탄 tick(위성은 레이저 tick; 상한은 Ballistics Rule 14의 `lastEventTick`) |
| cutInMs | int32 (ms) | 0 / 600 | Rule 9, Special Gauge | 필살기 `Fire`면 `SPECIAL_CUTIN_MS`, 아니면 0 |
| preRollMs | int32 (ms) | 0–700 | Rule 2a | `max(0, 700 − ceil(refTick × 1000 / 60))` — 최소 안내를 위해 멈춘 시간 |
| DEF_GRACE_MS | int32 (ms) | 2,000 | data file | 지연 여유 |
| deadline | int64 (ms) | — | 권위의 단조 시계 | 이후 도착은 MISS 대체 |

**Output Range:** 보통 기준 착탄 2.5–4 s → 마감 4.7–6.2 s; 상한 `refTick` 1,710 → 28,500 + 2,220 = 30,720 ms(필살기면 + 600 = 31,320 ms).
**Example:** `refTick` 180 → 3,000 + 120 + 100 + 2,000 = 5,220 ms 뒤 마감.

The cpu_grade formula is defined as:

`r = rand_range(10000)` (그 CPU의 비공개 스트림, 비행당 한 번 — Rule 7); `r < pPerfect → PERFECT`, `r < pPerfect + pGreat → GREAT`, otherwise `MISS`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| pPerfect | int32 (bp) | 0–10,000 | CPU AI 티어 표 | 티어 1: 500 … 티어 8: 4,500 |
| pGreat | int32 (bp) | 0–10,000 | CPU AI 티어 표 | 티어 1: 2,000 … 티어 8: 4,000 |

**Output Range:** 대상 CPU 판정 하나당 1회 뽑기. 기대 피해 배율 = (5,000 pP + 7,500 pG + 10,000 (10,000 − pP − pG)) / 10⁸: 티어 1 0.925, 티어 8 0.675.
**Example:** 티어 1, r = 2,100 → GREAT(500 ≤ r < 2,500).

## Edge Cases (예외 상황)

- **같은 비행에서 여러 발이 시간차로 맞음**: 가장 이른 착탄 기준 판정 하나가 모두에 적용(Rule 2). 다연발 마지막 탄에 맞춰 눌러도 기준은 첫 탄(강조 표시).
- **아군 탄에 맞음**: 판정한다(Rule 1) — 피해는 줄지만 게이지 보너스는 없다(Rule 5).
- **내 탄이 나에게 튐**: 판정 없음, 10,000 bp.
- **연습 표적이 맞음**: 판정 없음(Rule 1).
- **위성 레이저**: 표식탄이 떨어질 때(기준 −1,000 ms)가 아니라 레이저가 꽂힐 때 누른다. 표식탄에 반응한 입력은 −400 ms보다 이르므로 무시된다(Rule 3).
- **근접 사격·발사 직후 착탄**: 최소 안내로 tick 0 화면이 최대 700 ms 멈춘 뒤 재생된다(Rule 2a).
- **기기가 느려 프레임이 끊김**: 기준이 예정 시각이고 입력은 이벤트 시각이므로 프레임 수와 무관; 재생은 tick을 건너뛴다(Rule 9).
- **판정 창이 열린 채 연결 끊김**: 마감 후 MISS.
- **판정 창이 열린 채 일시정지(로컬)**: 재생과 판정이 함께 멈췄다가 그대로 이어진다(Rule 11b).
- **결과가 정해진 범위 밖의 값**: 권위가 MISS로 처리하고 이상 기록(Rule 12).
- **방어 대상이 이미 앞선 피격으로 탈락**: 정산에서 남은 피격이 버려지므로 판정 결과도 의미 없음(코어 Rule 8). CPU는 그래도 한 번 뽑는다(Rule 7).

## Dependencies (의존성)

**상위 (Upstream):**
- Input, Ballistics, Character & Weapon Archetypes, Damage, Health & Elimination, Deterministic Simulation Core, CPU AI(티어 표).

**하위 (Downstream):**
- Special Gauge(성공 보너스), Hit Feel & VFX(연출 시간 규칙), Network Turn Sync(마감·이상 탐지), Contextual HUD, Tutorial(4단계 방어 타이밍), Settings(판정 보정), Practice Mode.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-23 반영):**
- Input Rule 3: 연습 표적 사격은 내 턴에도 판정 창(Space = 방어).
- Hit Feel & VFX Rule 5: 확정 = 입력 또는 `judgeCloseAt`(보정 반영); Rule 6: 근거 문구(로컬 정산 시점 관련).
- 코어 Game Feel 요구: "판정 확정 전 시간 조작 금지"(이 문서 Rule 10).
- Special Gauge Rule 5: +800 / +400, 적 탄만, 참가자당 Finalize당 한 번.
- Information Visibility Rule 3: 오차·보정 Self, 서버 통계 서버 전용, 리플레이 입력 시각 운영자 전용, 등급 Public(정산 시).
- Game Concept: 방어 판정 ±50 / ±120 ms, 게이지 +8% / +4%.
- Tutorial: 단계 4 AC의 판정 창 수치, 트랙 표시 배율.
- Registry: `defense_windows_ms` 50 / 120, `defense_early_lock_ms` 400, `defense_min_cue_lead_ms` 700, `track_display_scale`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `WIN_PERFECT_MS` | 50 | 40–70 | 저스트 가드의 어려움 |
| `WIN_GREAT_MS` | 120 | 100–160 | 보통 방어의 관대함 |
| `CUE_LEAD_MS` | 1,200 | 900–1,500 | 트랙을 보는 시간 |
| `MIN_CUE_LEAD_MS` | 700 | 500–900 | 짧은 비행의 최소 안내 |
| `EARLY_LOCK_MS` | 400 | 250–600 | 성급한 입력의 벌칙 구간 |
| `DEF_GRACE_MS` | 2,000 | 1,000–3,000 | 온라인 결과 지연 여유 |
| `TRACK_DISPLAY_SCALE` | 1.0 | 1.0–2.0 | 트랙 표시만 늘림: 트랙을 `CUE_LEAD_MS × scale` 전에 보이고 표식 속도를 ÷ scale로 늦춘다; PERFECT·GREAT 구간 폭은 실제 ms 그대로, 판정 창(`judgeOpenAt` 포함)은 불변. **비행마다 정하는 표시 매개변수**(기본 1.0) — 튜토리얼 4단계 스크립트가 판정이 열린 처음 3번의 비행에 1.5(Tutorial Rule 9a); Camera 6b·HUD는 그 비행의 값을 읽는다 |

**조정 제약:** 위성 레이저의 표식→레이저 간격(`SAT_BEAM_DELAY_TICKS` 하한 45 tick = 750 ms, Character & Weapon Archetypes)은 `EARLY_LOCK_MS` 상한(600 ms)보다 커야 한다 — 그래야 표식탄에 반응한 입력이 항상 무시 구간에 든다.

**지표:** 사람 PERFECT 비율 중앙값 50–65%(플레이테스트), 3D 화면에서의 실제 오차 σ, 기기·fps별 평균 오차.

## Visual/Audio Requirements (시각/청각 요구사항)

- 타이밍 트랙: 착탄 선을 향해 표식이 다가오고, PERFECT·GREAT 구간이 색과 **높이·모양**으로 함께 구분된다(색약 모드 팔레트 — Settings Rules 6–7). "움직임 줄이기"에서도 트랙 애니메이션은 유지한다.
- 등급 표시: PERFECT Gold 28 dp 글자 + ◆ 아이콘(◆만 발광 ≤ 0.5 s, 글자는 비발광 — Art Bible §8.10), GREAT Neutral Light 22 dp, MISS Neutral Light 22 dp 글자 + Miss Grey ✕ 아이콘(Art Bible §4.4, 2026-12-02) + 등급별 효과음과 방패 이펙트.
- 판정 순간 진동(모바일).
- 오디오 카운트인은 두지 않는다(블루투스 오디오 지연 150–250 ms가 보정 범위를 넘는다).

## UI Requirements (UI 요구사항)

- **다른 UI와 간섭 금지(사용자 결정 2026-11-12).** 타이밍 트랙과 방어 버튼은 모든 플랫폼에서 화면
  중앙(착탄이 보이는 영역)·조준 패드·턴 순서 바·체력 바를 가리지 않는 크기와 위치로 둔다:
  - 트랙: 화면 높이의 6% 이하, 하단 중앙 HUD 안전 영역 안, 반투명;
  - 모바일 방어 버튼: 최소 터치 영역 48 × 48 dp(권장 72 dp), 오른쪽 엄지 영역, 발사 버튼과 같은 자리를
    공유(판정 창이 열린 동안은 방어 전용 — 연습 표적 사격 포함), 기기 안전 영역(노치·홈 바) 밖;
  - PC·웹: 같은 배치, 키보드 Space 안내만 추가.
  판정 창이 열릴 때만 활성.
- 결과 화면에 내 판정 통계(PERFECT/GREAT/MISS 비율, 평균 오차 — Self).

## Game Feel (게임 감각)

- PERFECT는 격투 게임의 저스트 가드처럼 느껴져야 한다: 짧은 정지(판정 확정 후), 금속 반향음, 피해 숫자가 반으로 깎이는 연출.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 6–9, 15
- `design/gdd/damage-health-elimination.md` — Rules 5, 7a, F2
- `design/gdd/character-weapon-archetypes.md` — satellite_strike
- `design/gdd/ballistics.md` — Rule 14
- `design/gdd/information-visibility.md` — Rules 3, 10
- `design/gdd/input.md` — Rules 3, 6a, 11
- `design/gdd/practice-mode.md` — Rule 15
- `design/gdd/special-gauge.md` — Rules 5–6, `SPECIAL_CUTIN_MS`
- `design/gdd/cpu-ai.md` — 티어 표, Rule 17
- `design/gdd/hit-feel-vfx.md` — Rules 5, 6, 12
- `design/gdd/aiming.md` — 방어 입력과 조준 입력의 분리, 연습 표적 판정
- `design/gdd/settings-accessibility.md` — 판정 보정, 색약
- `design/gdd/tutorial.md` — 단계 4

## Acceptance Criteria (인수 기준)

테스트는 주입 가능한 단조 시계(`IDefenseClock`)와 코어 테스트 하니스로 한다.

**Rules 1–3**
- **GIVEN** 다연발 5발 중 3발이 나에게 맞는 비행, **THEN** 판정 창은 하나이고 첫 착탄 tick 기준이며, 등급이 세 피격 모두에 적용된다.
- **GIVEN** 내 탄이 나에게 맞음, 또는 연습 표적이 맞음, **THEN** 판정 창이 열리지 않는다.
- **GIVEN** 위성 레이저(표식 착탄 tick 140), **THEN** `refTick` 200.
- **GIVEN** 보정 0, 기준 착탄 300 ms 전에 누름, **THEN** 즉시 MISS 확정, 이후 입력 무시. **GIVEN** 1,000 ms 전에 누름(위성 표식탄), **THEN** 무시되고 이어서 착탄 +10 ms에 누르면 PERFECT.
- **GIVEN** 재생 tick 0부터 기준 착탄까지 400 ms(`refTick` 24), **THEN** `preRollMs` 300으로 tick 0 화면이 멈춘 채 트랙이 열리고, 마감은 `fireProcessedAt` + 700 + 2,220. **GIVEN** `refTick` 25(416.67 ms), **THEN** `preRollMs` = 700 − 417 = 283.
- **GIVEN** PreRoll 중 착탄 −300 ms 시점 입력, **THEN** 즉시 MISS(창은 PreRoll에서도 열려 있다).
- **GIVEN** 터치 기기에서 방어 버튼 밖을 터치, **THEN** 입력으로 세지 않는다.
- **GIVEN** 트랙이 열리기 전부터 Space를 누르고 있음, **THEN** 뗐다가 다시 눌러야 센다; 키 자동반복은 세지 않는다.

**Rule 4 / judgement_grade**
- **GIVEN** 보정 0, raw = +12, −50, −51, +120, +121 ms, **THEN** PERFECT, PERFECT, GREAT, GREAT, MISS. **GIVEN** 원시 차이 +50.4 / +50.5 / −50.5 ms, **THEN** PERFECT / GREAT / GREAT(반올림은 0에서 멀어지는 쪽).
- **GIVEN** 보정 +20 ms, raw −65 ms, **THEN** Δ = −45 → PERFECT. **GIVEN** 보정 −100, raw +210 ms, **THEN** Δ = +110 → GREAT이고 그 시점까지 재생 속도 1.0×.

**Rules 9–11b**
- **GIVEN** 같은 입력 시각 열을 30·60·144 fps와 프레임 200 ms 정지로 재생, **THEN** 모든 경우 Δ가 같다.
- **GIVEN** 대상 웹 브라우저마다 합성하지 않은 키 입력 200회, **WHEN** `r = (pressAt − playbackAnchor) mod (1000/60)`을 1 ms 구간 17개에 담음, **THEN** 한 구간이 20%를 넘지 않고 8개 이상 구간에 입력이 있다(프레임 시각에 몰리지 않음). 타이머 해상도가 1 ms인 브라우저도 이 기준을 통과한다.
- **GIVEN** 30 fps에서 착탄 tick을 건너뛰는 프레임, **THEN** 착탄 이펙트·효과음은 다음 프레임에 한 번 나온다.
- **GIVEN** 판정 확정 전, **THEN** 재생 속도는 1.0×이고 슬로 모션·히트 스톱이 없다.
- **GIVEN** 로컬, 창이 열린 채 2초 일시정지 후 재개, **THEN** `impactAt`이 2,000 ms 늦어지고 판정이 이어진다. **GIVEN** 로컬, `refTick` 180, 창이 열린 채 10초 일시정지 후 재개해 착탄 +10 ms에 누름, **THEN** PERFECT(마감 대체 없음). **GIVEN** 온라인, 창이 열린 채 탭 숨김, **THEN** `judgeCloseAt`에 MISS.

**Rules 12–13 / defense_deadline**
- **GIVEN** 기기가 `clientGrade` PERFECT와 `rawDeltaMs` 100, 보정 0을 보냄, **THEN** 권위는 GREAT로 정산한다.
- **GIVEN** `{pressed: false, rawDeltaMs: 0}`, **THEN** MISS. **GIVEN** 다른 연결이 보낸 내 대상의 결과, **THEN** 버린다. **GIVEN** 같은 대상의 두 번째 메시지, **THEN** 버린다. **GIVEN** `rawDeltaMs` 5,000 또는 −1,000(보정 0), **THEN** MISS와 이상 기록. **GIVEN** `calibrationMs` 150, `rawDeltaMs` −140, **THEN** 보정은 100으로 잘려 Δ = −40 → PERFECT.
- **GIVEN** 사람 1명과 CPU 1명이 판정 대상인 비행, **THEN** `DefenseResults.results`가 대상 index 순으로 2개이고 등급만 담긴다.
- **GIVEN** `refTick` 180, **WHEN** 결과가 `fireProcessedAt` + 5,219 ms에 도착, **THEN** 수락; + 5,220 ms면 MISS 대체 후 거부되고, 해시는 MISS를 직접 보낸 경우와 같다. **GIVEN** 같은 `refTick`의 필살기 `Fire`, **THEN** 마감은 + 5,820 ms(`cutInMs` 600).

**Rules 5, 7 / gauge, cpu_grade**
- **GIVEN** 적 탄에 PERFECT, **THEN** 게이지 +800(Special Gauge 배율 전); **GIVEN** 아군 탄에 PERFECT, **THEN** 피해는 −50%, 게이지 +0.
- **GIVEN** 같은 시드, **WHEN** 같은 매치 재현, **THEN** CPU 판정 등급이 같고 매치 스트림 상태는 CPU 뽑기 전후로 바이트 단위로 같다.
- **GIVEN** 티어 1 CPU, 고정 시드로 10,000번 뽑기, **THEN** PERFECT·GREAT 개수가 기준 벡터와 정확히 같다(무작위 시드면 5% ± 0.8, 20% ± 1.4 — ±3.5σ, 0.1%p 단위 올림). 티어 8도 같은 방식(45% ± 1.8, 40% ± 1.8). CPU AI Rule 17 AC도 이 값을 쓴다.

**Rule 14**
- **GIVEN** 2:2 온라인, **THEN** 판정 트랙과 ms 오차는 판정하는 사람 화면에만 있고, 등급은 정산 메시지로 모두에게 간다.

## Open Questions (미해결 질문)

- ~~`CUE_LEAD_MS`~~ → 결정(2026-11-12): 1,200 ms 유지.
- ~~봇·매크로 입력 방지~~ → 결정(2026-11-12): 아래 "부정 입력 대응" 채택 조합.
- ~~판정 창 크기의 모바일 차등~~ → 결정(2026-11-12): 모든 판정 창 고정, UI는 모든 플랫폼에서 간섭 없는 크기로(UI 요구사항).
- **판정 창 ±50 / ±120의 최종값** — 플레이테스트 지표로 조정(Tuning Knobs).

## 부정 입력 대응 (Anti-Macro — 2026-11-12 사용자 승인)

전제: 비행 타임라인은 화면을 그리기 위해 클라이언트에 있어야 하므로 착탄 시각을 숨길 수 없다.
따라서 "입력 자체를 막는" 방법은 없고, **잡아내고 불이익을 주는** 방법을 조합한다.

| # | 대안 | 방법 | 장점 | 단점 |
|---|---|---|---|---|
| A | **오차 분포 통계 탐지** (권장, 핵심) | 서버가 계정별 최근 N(예: 200)회 `rawDeltaMs`를 모은다. 사람은 평균 오차가 0 근처라도 표준편차가 대개 25–60 ms다. 표준편차가 비정상적으로 작거나(예: < 8 ms), PERFECT 비율이 상위 0.1%를 꾸준히 넘거나, 오차가 프레임 단위로 고르게 떨어지면 의심 점수를 올린다. | 클라이언트 변경 없음, 모든 플랫폼 공통 | 숙련자 오탐 가능 → 자동 제재 금지, 점수만 |
| B | **그림자 매칭** | 의심 점수가 높은 계정은 의심 계정끼리 매칭(랭크만). 공개 제재 없음. | 오탐 피해가 작음, 일반 유저 보호 | 의심 계정이 적으면 대기 시간 증가 |
| C | **리플레이 검토 + 신고** | 랭크 리플레이에 입력 시각 기록(운영자 전용). 신고 누적 또는 A 점수 상위 계정을 운영자가 검토. | 최종 판단은 사람 | 운영 인력 필요(1인 개발 부담) |
| D | **입력 출처 확인** | 웹은 `isTrusted` 입력 이벤트만, PC는 가상 입력 장치 탐지, 모바일은 접근성 매크로 탐지. | 단순 매크로 차단 | 우회 쉬움, 정상 보조 기기 오탐 위험 |
| E | **랭크 보상 상한** | 판정이 랭크 점수에 주는 영향을 간접적으로만 둔다(승패만 반영, 판정 통계는 점수에 미반영). | 매크로 이득 축소 | 매크로의 전투 이득 자체는 남음 |
| F | **판정 데이터 서명** | 클라이언트가 입력 이벤트 열을 함께 보내고 서버가 재생 시계와의 일관성 검사(예: 입력이 프레임 경계에 정확히 붙는지). | A를 보강 | 구현 복잡, 웹은 위변조 쉬움 |

**채택 조합 (사용자 승인 2026-11-12):** Alpha(온라인) 시점에 **A + B + E**를 기본으로 넣고, **C**는
신고 기능만 먼저, **D**는 웹 `isTrusted`만. F는 보류. 로컬 AI 대전과 연습은 대응하지 않는다(혼자 하는 모드).
임계값(표준편차 < 8 ms 등)과 운영 절차는 Network Turn Sync / Ranking GDD에서 구체화한다.
