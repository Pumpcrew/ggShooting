# 타격감 & 이펙트 (Hit Feel & VFX)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (gameplay-programmer, art-director review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos)

## Summary (요약)

맞으면 아파 보여야 한다(격투 게임 손맛 — 컨셉). 착탄 순간 **히트 스톱**(화면 정지), **카메라 흔들림**,
큰 피해면 **짧은 슬로 모션**을 주고, 세기는 **맞은 쪽 최대체력 대비 피해 비율**로 정한다(인원 수와 무관한
같은 체감). 모든 연출은 시뮬레이션과 무관한 표시일 뿐이며, **방어 판정을 하는 기기에서는 판정이 끝나기
전까지 시간 조작을 하지 않는다**(Defense Timing Rule 10).

> **빠른 참조** — 계층: `Presentation` · 우선순위: `MVP` · 핵심 의존: `Ballistics, Damage, Health & Elimination, Defense Timing Judgement`

## Overview (개요)

프로토타입에서 "맞힐 때의 쾌감"이 가장 좋은 순간으로 꼽혔고, 그 핵심은 피해에 비례하는 정지·흔들림·슬로
모션이었다. 이 GDD는 그 공식을 인원 수에 무관한 비율 기준으로 옮기고, 판정·네트워크와 충돌하지 않는
규칙(언제 시간을 멈출 수 있나, 한 비행에 얼마나), 이펙트 종류와 가독성 원칙, 성능 예산, 접근성 옵션을
정한다. 소리는 Audio가, 화면 숫자는 Contextual HUD가 소유한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**세기 기준**

1. **체감 비율.** 피해 이벤트마다 `pct = dealt / 대상 maxHp × 100`(%)로 세기를 정한다. 1:1과 4:4에서 같은
   비율의 피해는 같은 세기다(프로토타입의 "기본 피해 기준"을 대체 — 프로토타입 1:1에서 피해/10 ≈ 2.5 × pct).
2. **한 순간 하나.** 같은 tick의 여러 피해(스플래시로 여러 명)는 가장 큰 `pct` 하나로 연출한다.

**시간 연출**

3. **히트 스톱.** 착탄 순간 화면의 시간 진행을 0으로: `min(200 ms, 50 ms + 10 ms × pct)`(F1). 프로토타입 값과 같다.
4. **슬로 모션.** `pct ≥ 10`(프로토타입 "feel ≥ 25")이면 히트 스톱 뒤 0.5초 동안 0.35× 속도.
5. **판정 기기 규칙 (Defense Timing Rule 10).** 내가 방어 판정 대상인 비행에서는, 내 기기의 히트 스톱·슬로 모션을
   **내 판정이 확정된 뒤**(입력했거나 `judgeCloseAt` = 기준 착탄 + 120 ms − 판정 보정이 지난 뒤 — Defense Rule 11a)에만 시작한다. 그 전의 착탄(다른 사람에게
   먼저 떨어진 탄 포함)은 히트 스톱 없이 흔들림·이펙트만. 판정 트랙은 항상 실제 시간으로 움직인다.
6. **비행당 상한.** 한 비행의 히트 스톱 + 슬로 모션으로 늘어나는 재생 시간 합계는 `MAX_TIME_STRETCH`(1.0초) 이하.
   넘는 연출은 줄인다(판정 뒤의 연출이라 온라인 마감과는 무관하다; 로컬 정산과 다음 턴이 너무 늦어지지 않게 하기 위해서다).
7. **시뮬레이션과 무관.** 시간 연출은 화면 재생에만 적용된다. 서버·다른 기기와 맞출 필요가 없다(각 기기 독립).

**카메라 흔들림**

8. **세기.** `min(1.6, pct / 7.2)`(프로토타입 `feel/18`), 초당 4씩 감쇠. 원근 카메라에만(Camera Rule 14 — 직교
   축 시점은 흔들지 않음). 내 탱크가 맞으면 ×1.3, 멀리 다른 사람이 맞으면 거리 100 m 이상에서 ×0.3.

**이펙트 (VFX)**

9. **폭발.** 크기 = 무기 폭발 반경 R(빅 붐이면 ×1.5) — **보이는 폭발이 탱크 판정 구에 닿으면 피해**(Damage F1, 2026-11-18). 증폭이면 폭발 반경 R 안에서 녹색 섬광을 더하고 짧은 반짝임(glint)을 준다 — 크기는 키우지 않는다(보이는 폭발 = 피해 범위), 팀색 섬광 + 흙 파편. 크레이터는 그 사격의 마지막 이벤트(위성 레이저 포함,
   `lastEventTick`)가 끝나고 정산 결과가 나오면 탱크가 내려앉는 연출과 함께 한꺼번에 보여 준다(Destructible Terrain Rule 11,
   Ballistics Rule 14 — 화면의 지형 = 탄이 지난 지형, 떠 있는 탱크 없음). 관통탄은 들어간 지점에서 흙을 튀기며 숨기고, 숨은 동안 지형 속 경로를 위치 기록(Ballistics Rule 11)으로 점선 표시한 뒤
   기록 tick에 그 지점에서 폭발시킨다. 벽을 뚫고 나가면 출구에서 파편을 튀기며 다시 보인다(2026-11-17 사용자 결정). 크레이터가 보이기 전까지 착탄 지점에는 그을음 데칼과 먼지를 먼저
   띄우고, 공개 순간 지형이 무너지는 연출로 바꾼다(2026-11-17 사용자 결정). 경기장 밖 공중에서 끝난 탄은 궤적을 서서히 지우고 가장자리에 "장외" 표식을 잠깐 띄운다(Ballistics Rule 9).
10. **원형별 탄 모양.** 탄 실루엣·궤적 색으로 원형과 팀을 구분한다(팀색 궤적, 화살형은 원뿔, 대형탄은 큰 구 —
    프로토타입). 증폭된 탄은 녹색으로 바뀌고 커진다(Field Effects).
11. **위성 레이저.** 표식 착탄 → 위성이 하늘에서 내려옴(0.6초) → 수직 빔(Character & Weapon Archetypes F3). 빔의 시각 반경 = `beamHitRadius` = 크레이터 반경(Rule 9의 보이는 범위 = 피해 범위).
12. **방어 판정.** PERFECT: 금색 방패 + 금속 반향 + 피해 숫자가 `rawDamage` → `judged`로 깎이는 연출(방어), 이어 `dealt`(GREAT도 같은 연출, 녹색); 한 사격 상한에 걸린 피격(`capped`)은 "MAX" 표식(Damage Rule 9). GREAT: 녹색 방패. MISS: 없음. 판정 대상이 아닌 기기(관전·동료)는 착탄 순간 등급 없는 중립 피격 이펙트를 보이고, 그 비행의 `DefenseResults` 정산 뒤 등급 표식과 피해 숫자를 보인다(Defense Timing Judgement Rule 14).
    판정 대상 기기에서 크게, 다른 기기에서는 작게.
13. **탈락.** 탱크 폭발 → 잔해(시각만, 충돌 없음 — Damage Rule 10), 히트 스톱 +50 ms 추가(상한 Rule 6 안).
14. **필살기.** 발사 시 컷인(`SPECIAL_CUTIN_MS` 0.6초 이하, **모든 기기에서 재생 tick 0 전에** 재생 — 그 시간은 판정 마감에 더해진다,
    Defense Timing Judgement Rules 9, 13; Public 연출, 설정에서 짧게·끄기 가능 — Rule 18),
    특수 궤적 효과.
15. **낙하·장외.** 착지 먼지 + 무거운 충격음, 장외는 탱크가 아래 구름 속으로 떨어지는 연출(카메라 추적은 Camera Rule 11b — 1.0초, 시뮬레이션을 늦추지 않음).

**가독성 원칙 (Pillar 4)**

16. 이펙트는 탄 궤적과 착탄 지점을 가리지 않는다: 연기·파편은 착탄 후 0.3초 안에 반투명해지고, 다음 탄 궤적
    주변에서는 자동으로 옅어진다. 화면 중앙(HUD Rule 1)의 연기 불투명도 최대 60%.

**성능 (웹 기준)**

17. 동시 파티클 `MAX_PARTICLES` 2,000개, 이펙트 드로우콜 60 이하(전체 예산 300 — technical-preferences),
    크레이터 메시 갱신 ≤ 4 ms(Destructible Terrain AC). 품질 설정 낮음/보통/높음(파티클 50/100/100%, 파편 수).

**진동 (모바일)**

17a. 피격 진동은 Input Rule 10의 설정(On/Off, 내·적·아군 항목)을 따르고, 세기는 Rule 1의 `pct`로 정한다
     (내 캐릭터 `min(120, 40 + 8 × pct)` ms, 적·아군 `min(60, 20 + 4 × pct)` ms). 판정 대상 기기에서는 판정이
     확정된 뒤에 진동한다(Rule 5와 같은 이유 — 판정 입력과 혼동 방지).

**접근성**

18. 설정: 흔들림 0–100%, 섬광 줄이기(밝은 섬광 50% 감광), 슬로 모션 끄기, 컷인 짧게(300 ms)/끄기 — 판정 마감은 바뀌지 않음(Special Gauge Visual/Audio, `SPECIAL_CUTIN_MS`).
    끌 수 없는 것: 판정 표시(공정성).

### States and Transitions (상태와 전이)

재생 시간 상태: `Normal(1.0×)` → `HitStop(0×)` → `Slow(0.35×)` → `Normal`. 판정 대상 기기에서는 판정 확정 전
`HitStop`·`Slow`로 들어가지 않는다(Rule 5).

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Damage, Health & Elimination | 피해 이벤트(`dealt`, 대상 maxHp, kind), 탈락 |
| Defense Timing Judgement | 판정 확정 시점(Rule 5), 판정 연출, 마감 여유(Rule 6) |
| Ballistics / 타임라인 | 착탄 tick, 탄 위치 |
| Camera System | 흔들림 적용(원근만), 장외 추적 |
| Destructible Terrain | 크레이터 생성 연출 |
| Field Effects | 증폭 탄 색, 토네이도 소용돌이 |
| Character & Weapon Archetypes | 원형별 탄·폭발 모양, 위성 |
| Special Gauge | 필살기 컷인 |
| Contextual HUD | 피해 숫자(색), 알림 문구 |
| Audio | 효과음 연동 |
| Settings & Accessibility | 흔들림·섬광·슬로·컷인 옵션, 품질 |

## Formulas (공식)

The hitstop_duration formula is defined as:

`hitstopMs = min(200, 50 + 10 × pct)`, `pct = dealt × 100 / maxHp` (`dealt` 0이면 0 ms)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| dealt | int32 | 0– | Damage 이벤트 | 실제 깎인 체력 (상한에 걸린 0 이벤트는 히트스톱 없이 "MAX"만) |
| maxHp | int32 | 531–2,875 | state | 대상 최대체력 |
| pct | float32 | 0–100 | calculated | 체감 비율 |

**Output Range:** 50–200 ms. pct 15% 이상이면 200 ms.
**Example:** 1:1 표준 대상에 280 → pct 11.2 → 162 ms(프로토타입과 같음).

The shake_strength formula is defined as:

`shake = min(1.6, pct / 7.2) × (내 탱크 ? 1.3 : 1) × (거리 ≥ 100 m ? 0.3 : 1) × 설정 흔들림 비율`

**Output Range:** 0–2.08(내 탱크 최대).
**Example:** pct 11.2, 다른 사람, 60 m → 1.56.

The time_stretch_cap formula is defined as:

`Σ(hitstop + slow × (1 − 0.35)) ≤ 1.0 s` per flight; 초과분은 뒤쪽 연출부터 줄인다

**Output Range:** 재생이 최대 1.0초 늘어남.
**Example:** 큰 피해 3번(200 ms + 0.5 s × 0.65 = 0.525 s씩) → 1.575 s → 둘째부터 줄여 합 1.0 s.

## Edge Cases (예외 상황)

- **다연발 12발이 연속 착탄**: 한 tick당 하나(Rule 2) + 비행당 상한(Rule 6). 작은 피해는 흔들림만.
- **내가 판정 대상인데 앞선 착탄이 아군에게**: 그 착탄은 히트 스톱 없이(Rule 5).
- **판정 창 중 내가 PERFECT를 누름**: 그 즉시 확정 → 히트 스톱 시작 가능.
- **설정에서 슬로 모션 끔**: 히트 스톱만.
- **저사양 기기**: 품질 자동 낮춤(프레임 50 fps 이하 3초 지속 시).
- **관전자**: 판정 대상이 아니므로 Rule 5 제약 없음.

## Dependencies (의존성)

**상위 (Upstream):** Ballistics, Damage, Health & Elimination, Defense Timing Judgement.

**하위 (Downstream):** Audio(효과음 타이밍), Settings & Accessibility, Art Bible(이펙트 스타일).

**이 GDD가 요구하는 다른 문서 변경:** 없음(Defense Timing Rule 10을 Rule 5로 구현).

## Visual/Audio Requirements (시각/청각 요구사항)

이 GDD 전체가 시각 요구사항이다. 소리: 착탄음 세기도 pct 비례(Audio GDD), 히트 스톱 동안 저역 강조.

## UI Requirements (UI 요구사항)

- 설정 > 화면 효과: 흔들림 슬라이더, 섬광 줄이기, 슬로 모션, 컷인, 품질.

## Game Feel (게임 감각)

- 강한 한 방은 "멈췄다가 터지는" 리듬: 정지(≤ 0.2초) → 흔들림 → 느린 잔향(0.5초). 약한 다연발은 "타다닥" 가볍게.

## Cross-References (상호 참조)

- `design/gdd/defense-timing-judgement.md` — Rules 9–10, F2
- `design/gdd/damage-health-elimination.md` — Rules 9–10
- `design/gdd/camera.md` — Rule 14
- `design/gdd/special-gauge.md` — 컷인

## Acceptance Criteria (인수 기준)

**Rules 1–4 / hitstop_duration**
- **GIVEN** 1:1 표준 대상 280 피해, **THEN** 히트 스톱 162 ms, 슬로 모션 0.5초(pct 11.2 ≥ 10).
- **GIVEN** 4:4 표준 대상(625)에 70 피해(pct 11.2), **THEN** 1:1과 같은 162 ms.

**Rule 5**
- **GIVEN** 나를 향한 비행, **WHEN** 판정 확정 전 아군이 먼저 맞음, **THEN** 내 기기에서 히트 스톱이 없고 판정 트랙은 실제 시간으로 진행.
- **GIVEN** 같은 상황의 관전자·다른 기기, **THEN** 히트 스톱이 정상 적용(기기 독립).

**Rule 6 / time_stretch_cap**
- **GIVEN** 메테오 레인(8발) 전탄이 큰 피해, **THEN** 재생 시간 증가 ≤ 1.0초.

**Rules 8, 17–18**
- **GIVEN** X 축 시점, **THEN** 흔들림 0.
- **GIVEN** 웹 기준 노트북, 4:4 필살기 동시 폭발, **THEN** 파티클 ≤ 2,000, 프레임 ≤ 16.67 ms.
- **GIVEN** 흔들림 0%, **THEN** 카메라가 전혀 흔들리지 않는다.

## Open Questions (미해결 질문)

- **슬로 모션 0.35×·0.5초** — 4:4에서 잦으면 템포가 느려짐 → 큰 피해만 또는 탈락만으로 제한할지.
- **이펙트 아트 스타일** — Art Bible(Craft 도구 연결 후).
