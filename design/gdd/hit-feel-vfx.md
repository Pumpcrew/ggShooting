# 타격감 & 이펙트 (Hit Feel & VFX)

> **상태 (Status)**: Approved (2026-11-30 — first review NEEDS REVISION; 3 reduced-scope rounds)
> **작성 (Author)**: user + Claude (game-designer, gameplay-programmer, technical-artist, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-11-30
> **최종 검증 (Last Verified)**: 2026-11-30
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos), Pillar 2 (No Idle Turn — 템포)

## Summary (요약)

맞으면 아파 보여야 하고, 막으면 통쾌해야 한다(격투 게임 손맛 — 컨셉). 착탄 순간 **히트 스톱**(화면 정지), **카메라 흔들림**,
큰 한 방에는 **짧은 슬로 모션**을 주고, 세기는 **맞은 쪽 최대체력 대비 피해 비율**(`feelPct`)로 정한다(인원 수와 무관한 같은 체감).
보통 명중은 중간 세기, 큰 한 방·탈락·필살기만 최대다. PERFECT 방어에는 고정 **패리 스톱**을 준다. 모든 연출은 시뮬레이션과 무관한
표시이고, 늘어난 재생 시간은 **연출 시계**가 관리하며, **방어 판정을 하는 기기는 판정 확정 전까지 시간을 조작하지 않는다**(Defense Timing Rule 10).

> **빠른 참조** — 계층: `Presentation` · 우선순위: `MVP` · 핵심 의존: `Ballistics, Damage, Health & Elimination, Defense Timing Judgement, Camera, Contextual HUD`

## Overview (개요)

프로토타입에서 "맞힐 때의 쾌감"이 가장 좋은 순간으로 꼽혔고, 그 핵심은 피해에 비례하는 정지·흔들림·슬로 모션이었다. 이 GDD는
(1) 착탄 순간 어느 기기가 어떤 값을 아는지에 맞춘 세기 출처, (2) 보통 명중이 중간에 오는 세기 곡선, (3) 시간 늘림을 다루는 연출 시계와
상한 배분, (4) 이펙트 종류·가독성·섬광 규칙, (5) 측정 가능한 성능 예산을 정한다. 소리는 Audio가, 화면 숫자의 색·위치는 Contextual HUD가 소유한다.

## Player Fantasy (플레이어 판타지)

"내 한 방이 화면을 멈춘다. 상대의 한 방은 PERFECT로 받아쳐 금빛으로 튕겨 낸다." 작은 연타는 타다닥 가볍고, 큰 한 방은 멈췄다가 터지고
느리게 울린다. 화면은 흔들려도 다음 탄이 어디로 가는지는 언제나 보인다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**세기 기준 (사용자 결정 2026-11-30)**

1. **세기 출처 `feelPct`.** 착탄 순간에는 정산 결과 `dealt`를 어느 기기도 모른다(Damage Rule 9 이벤트는 Finalize에서 생김; 등급은
   정산 때 Public — Defense Rule 14). 그래서 연출 세기는 다음 값으로 정한다:

   | 기기 · 피격 | 값 | 비고 |
   |---|---|---|
   | 모든 기기, 모든 피격(기본) | `rawDamage` — 비행 타임라인의 대기 피격 값(감쇠·배율 반영, 방어·한 사격 상한 전 — Damage Rules 4, 9) | 등급과 무관해 정보 유출 없음 |
   | 판정 기기, **자기 탱크**가 맞은 피격, 판정 확정 뒤 | 자기 등급으로 계산한 `judged`(Damage F — 로컬 계산, 본인 정보) | PERFECT면 내 화면에서 덜 아프다 = 회피의 보상 |

   `feelPct = clamp(0, 100, min(value, 그 순간 표시 체력) × 100 / 대상 maxHp)`(표시 체력 = HUD Rule 3a의 체력 바 값 — 정산 전 비판정 기기에서는 그 비행 시작 때 체력).
   **예외 — 정산 값이 필요한 연출:** 정착 낙하·장외(`Fall`/`RingOut` — 대기 피격이 없고 크레이터 공개 때 정산 뒤에 재생됨)는 정산된 `dealt`로, 탈락은 Rule 13의 시점 규칙으로 정한다. `dealt`·`capped`는 숫자 연출(Rule 12)에만 쓴다. Audio F1과
   진동(Rule 17a)도 같은 `feelPct`를 쓴다.
2. **묶음.** 같은 **이벤트 tick**의 피격(스플래시로 여러 명)은 가장 큰 `feelPct` 하나로 시간·흔들림 연출을 한다(진동 대상 선택은 Input Rule 10 순서 — 나 > 적 > 아군).
   tick 건너뛰기로 한 프레임에 여러 tick이 처리되어도 tick별로 따로 계산한다(Rule 6 배분 순서 = tick 순서).
2a. **종류별 처리.**

    | 이벤트 | 히트 스톱 | 흔들림 | 슬로 모션 | 진동 |
    |---|---|---|---|---|
    | 직격·스플래시·레이저(`Direct`/`Splash`/`Beam`) | F1 | F2 | `feelPct ≥ 25` 또는 필살기 피격 | Input Rule 10 |
    | 정착 낙하(`Fall`, 크레이터 공개 때 — Rule 9; 세기 = 정산된 `dealt`) | F1 | F2 | 없음(탈락 제외) | Input Rule 10 |
    | 이동 중 절벽 낙하(비행 없음) | F1 | F2 | 없음(탈락 제외) | Input Rule 10 |
    | 장외(`RingOut`) | 없음 | 0.8 × `distF` × `effective(흔들림 비율)`(× 보호 구간 0.3 — F2와 같은 계수) | 탈락 연출(Rule 13); **연습 매치**는 탈락이 없으므로(Damage Rule 8(e′)) 흔들림만 | 내 탱크면 120 ms |
    | 탈락(정산으로 체력 0이 된 탱크 — Rule 13 시점) | 탈락 연출이 착탄과 같은 시점이면 `min(200, F1 + 50)`; 정산이 늦어 따로 오면 착탄 때 F1, 탈락 시점에 +50 ms(예산 안) | F2 | 0.5초 | Input Rule 10 |
    | 회복(Items 수리 키트·팀 수리) | 없음 | 없음 | 없음 | 없음 |
    | 한 사격 상한에 걸린 피격 | `feelPct`(raw 기준)대로 — "MAX"는 숫자 연출만 | 같음 | 같음 | 같음 |

    "필살기 피격" = 필살기 `Fire`의 탄·레이저가 만든 피격(Character & Weapon Archetypes).

**시간 연출**

3. **히트 스톱(F1).** 연출 시계를 0×로: `feelPct < HITSTOP_MIN_PCT`(2)면 0, 아니면 `min(200, RoundHalfAwayFromZero(40 + 5 × feelPct))` ms(정수 ms). 보통 주무기 직격(≈ 11%)은 약 95 ms,
   32% 이상에서 200 ms.
4. **슬로 모션.** Rule 2a 조건(`feelPct ≥ 25`, 탈락, 필살기 피격)일 때 히트 스톱 뒤 **실제 시간 0.5초** 동안 0.35×(`SLOW_SPEED`). 보통 명중에는 없다.
4a. **패리 스톱 (사용자 결정 2026-11-30).** 판정 기기에서 내 판정이 PERFECT로 확정되면, 그 기준 착탄에 고정 `PARRY_STOP_MS`(120 ms) 정지 + 금색 섬광을 준다.
    그 착탄의 히트 스톱은 `max(PARRY_STOP_MS, F1(judged))`(따로 더하지 않음). 비행당 상한(Rule 6) 안이다. 움직임 줄이기면 패리의 고정 정지만 빠지고 그 착탄은 보통 히트 스톱 `F1(judged)`(예: 68 ms)과 섬광만 받는다(Rule 18).
5. **판정 기기 규칙 (Defense Timing Rule 10, 사용자 결정 2026-11-30).** 내가 판정 대상인 비행에서(한 비행에 대상당 판정 하나 — Defense Rule 2):
   - 내 판정이 **확정되기 전**의 모든 착탄(먼저 떨어진 아군 피격 포함)은 히트 스톱·슬로 없이 흔들림·이펙트만, 흔들림은 Camera Rule 6b 보호 구간 안에서 ×0.3.
   - **확정이 기준 착탄보다 먼저**(입력이 착탄 전)면 기준 착탄은 평소대로(F1, 패리).
   - **확정이 기준 착탄 뒤 `LATE_HITSTOP_MAX_MS`(150 ms) 이내**면(착탄 직후 PERFECT, 또는 보정이 작아 `judgeCloseAt`이 이른 경우), 확정 프레임에서 그 기준 착탄의 히트 스톱(·패리)을 **소급 없이** 시작한다 — "막고 → 쾅".
   - 150 ms를 넘으면(보정 큰 `judgeCloseAt` 확정) 그 착탄은 흔들림만.
   판정 트랙은 항상 실제 시간으로 움직인다.
6. **비행당 상한(F3).** 한 비행(또는 비행 없는 한 턴)의 시간 늘림 합계 ≤ `MAX_TIME_STRETCH`(1.0초). tick 순서로 남은 예산을 쓴다: 각 연출은 히트 스톱 먼저,
   그다음 슬로 모션의 늘림(`길이 × (1 − 0.35)`)을 남은 예산만큼만 받는다(예산이 모자라면 슬로부터 줄고, 그다음 히트 스톱이 0까지 준다).
   - **겹침:** 히트 스톱 중 새 히트 스톱 → 남은 정지 = max(남은 것, 새 것)(늘어난 만큼만 예산 차감). 슬로 중 새 슬로 조건 → 끝 시각 = max(지금 끝, 지금 + 0.5초)(늘어난 만큼만 차감); 슬로 중 히트 스톱 → 정지가 끝나면 슬로를 이어 간다.
   - **다음 비행 대기:** 재생 큐(Camera Rule 11c)에 다음 비행이 있으면 남은 늘림을 즉시 0으로 끊는다 — 늘림이 다음 비행의 판정 마감 여유(Defense Rule 13 `DEF_GRACE`)를 깎지 않게.
7. **연출 시계(F4).** 시간 연출은 화면 재생에만 적용되고 기기마다 독립이다(서버·다른 기기와 맞추지 않음). 전역 `Time.timeScale`은 쓰지 않는다(UI·입력·판정 트랙까지 바뀌므로).
   대신 `PresentationClock`이 연출 시각을 준다:
   `contentMs = now − playbackAnchor − preRollMs − pausedMs − stretchMs`, `playbackTick = floor(contentMs × 60 / 1000)`.
   `stretchMs`는 히트 스톱 동안 `dt`, 슬로 동안 `dt × 0.65`씩 늘어난다. 판정 기기에서 `stretchMs`는 그 기기의 판정 확정 뒤에만 늘어나므로 그 판정의
   `impactAt`(Defense Rule 9)은 바뀌지 않는다. tick 건너뛰기(Defense Rule 9)는 `contentMs` 기준으로 그대로 한다(늘림 뒤 따라잡기 점프 없음).

   | 연출 시계(`contentMs`)를 따르는 것 | 실제 시간을 따르는 것 |
   |---|---|
   | 탄 위치·궤적, 착탄 이펙트, 파티클 `simulationSpeed`, HUD 피해 숫자·체력 변화(HUD Rule 3a), 착탄음·폭발음(Audio), 크레이터 공개(`lastEventTick`), 위성 연출 | 판정 트랙·입력, HUD 페이드·알림·타이머, 카메라 보간·유지(`HOLD_*`, Camera Rule 13), 흔들림 감쇠, 진동, 슬로 모션의 0.5초, 섬광 빈도 창 |

   `FlightPresentationEnded`(Camera Rule 11a)는 늘림이 끝난 뒤다.

**카메라 흔들림 (F2)**

8. **세기.** 진폭 단위 = 원근 카메라 위치 오프셋(m), 노이즈 25 Hz. `amp0 = min(1.6, 1.6 × feelPct / 30) × 거리 계수 × (내 탱크 ? 1.3 : 1) × effective(흔들림 비율)`
   (Settings F `reduce_motion_override` — 움직임 줄이기면 0). 거리 계수: 카메라 → 착탄점 `d` ≤ 40 m에서 1, 100 m 이상 0.3, 사이는 선형.
   감쇠는 실제 시간 선형 `amp(t) = max(0, amp0 − 4 × t)`(m/s). 새 흔들림은 `amp = max(현재, 새 amp0)`. 원근 카메라에만(Camera Rule 14 — 직교 축 시점은 흔들지 않음).
   판정 기기의 보호 구간(Camera Rule 6b)에서는 ×0.3(Rule 5).

**이펙트 (VFX)**

9. **폭발.** 크기 = 무기 폭발 반경 R(빅 붐이면 ×1.5) — **보이는 폭발이 탱크 판정 구에 닿으면 피해**(Damage F1). "보이는 폭발"은 **경계 요소**(최대 크기 프레임의
   충격파 링·반구 메시, 반경 = R ± 1%)로 정의하고, 연기·파편·섬광 입자는 장식이라 R 안팎으로 퍼져도 된다. 증폭이면 경계 요소 안에 녹색 섬광과 짧은 반짝임(glint)을 더하고 크기는 그대로다.
   - **크레이터:** 그 사격의 마지막 이벤트(`lastEventTick`, 위성 레이저 포함)가 끝나고 정산 결과가 나오면 탱크가 내려앉는 연출과 함께 한꺼번에 보인다(Destructible Terrain Rule 11, Ballistics Rule 14 — 떠 있는 탱크 없음).
     정산 결과를 받는 즉시 바뀔 청크 메시를 **여러 프레임에 나눠 미리 만들고**(프레임당 ≤ 4 ms), 공개 프레임에는 교체만 한다. 미리 만들기가 공개 시각까지 끝나지 않으면 공개를 그만큼 늦추되 최대 `REVEAL_WAIT_MAX_MS` 250 ms(그 뒤 남은 청크는 공개 프레임에 만든다 — Destructible Terrain Rule 11; 연출만, Camera 11a가 기다림). 품질 낮음은 프레임당 ≤ 2 ms. 화면의 지형은 연출용 사본 `displayHeights`(공개 때만 바뀜)로 그린다.
     공개 전까지 착탄 지점에는 그을음 데칼과 먼지를 띄우고, 공개 순간 지형이 무너지는 연출로 바꾼다(2026-11-17).
   - **관통탄:** 들어간 지점에서 흙을 튀기며 숨고, 숨은 동안 지형 속 경로를 위치 기록(Ballistics Rule 11)으로 점선 표시한 뒤 기록 tick에 그 지점에서 폭발한다. 벽을 뚫고 나가면 출구에서 파편과 함께 다시 보인다(2026-11-17).
   - **장외 탄:** 경기장 밖 공중에서 끝난 탄은 궤적을 `OOB_FADE_MS`(400 ms) 동안 지우고 가장자리에 "장외" 표식을 잠깐 띄운다(Ballistics Rule 9).
10. **원형별 탄 모양.** 탄 실루엣·궤적 색으로 원형과 팀을 구분하고(팀색 궤적, 화살형은 원뿔, 대형탄은 큰 구 — 프로토타입), 궤적 끝에 팀 모양(원 / 삼각형 — Settings Rule 6)을 붙인다.
    증폭된 탄은 녹색으로 바뀌고 커진다(Field Effects). 궤적 정점 ≤ 256개/탄, 팀색은 머티리얼 인스턴싱(SRP Batcher)으로 그린다.
11. **위성 레이저.** 표식 착탄 → 위성이 하늘에서 내려옴(`SAT_ARRIVE` 36 tick = 0.6초) → 수직 빔(Character & Weapon Archetypes F3). 빔의 경계 요소 반경 = `beamHitRadius`.
12. **방어 판정 표시.** 등급 표식은 **글자 + 아이콘 + 색**(색만으로 구분하지 않음 — Settings Rule 7; 색약 팔레트 포함 — Settings Rule 6):
    PERFECT = "PERFECT" + 금색 방패, GREAT = "GREAT" + **은청색** 방패(녹색은 회복·증폭 전용), MISS = "MISS" 작은 회색 글자.
    - **판정 기기(내 피격):** 확정 순간 방패와 등급 꼬리표(크기 ×1.0), 피해 숫자가 `rawDamage`로 떠올라 `judged`로 깎이고, 정산 뒤(로컬은 즉시) `dealt`로(한 사격 상한에 걸리면 "MAX" — Damage Rule 9).
    - **그 밖의 기기·그 밖의 피격:** 착탄 순간에는 등급 없는 중립 피격 이펙트만 보이고 **숫자는 없다**(Damage Rule 14 — 판정 전 대기 피격 숫자 비공개). 그 비행의 `DefenseResults` 정산 뒤(그 피격의 재생 tick이 더 늦으면 그 tick에)
      등급 꼬리표(크기 ×0.6)와 숫자 `rawDamage` → `judged` → `dealt` 깎임을 한 번에 보인다(Defense Rule 14).
    - 숫자의 색·접두어·팀 모양·위치는 Contextual HUD Rule 13이 정하고, 이 GDD는 깎임 애니메이션·"MAX"·등급 꼬리표·방패를 정한다.
13. **탈락.** 탱크 폭발 → 잔해(시각만, 충돌 없음 — Damage Rule 10), Rule 2a의 히트 스톱 +50 ms(200 상한 안)와 슬로 0.5초. 탈락은 정산(Damage Rule 8(f))으로 정해지므로
    **연출 시점 = max(그 탈락을 만든 이벤트의 재생 tick, 정산 결과를 받은 때)**다. 판정 기기의 자기 탱크는 확정 뒤 로컬 계산(`min(Σ judged(그 Fire의 내 피격), capEff) ≥ 표시 체력` — 한 사격 상한 Damage Rule 7a·F4의 `capEff`는 내 등급·방패로 로컬 계산)으로 그 재생 tick에 정할 수 있다.
    오프라인은 정산이 즉시라 보통 재생 tick이고 정지는 합쳐서 `min(200, F1 + 50)`이다. 착탄 때 F1을 이미 줬고 탈락 연출이 나중이면 그때는 +50 ms만 준다. 늦은 탈락 연출도 Rule 6 예산 안이며, HUD 탈락 ✕도 같은 시점이다(HUD Rule 3a).
14. **필살기.** 발사 시 컷인(`SPECIAL_CUTIN_MS` 0.6초 이하, **모든 기기에서 재생 tick 0 전에** — 그 시간은 판정 마감에 더해진다, Defense Rules 9, 13; Public 연출, 설정에서 짧게 300 ms·끄기 — Rule 18), 특수 궤적 효과.
15. **낙하·장외.** 착지 먼지 + 무거운 충격음, 장외는 탱크가 아래 구름 속으로 떨어지는 연출(카메라 추적 Camera Rule 11b — 1.0초, 시뮬레이션을 늦추지 않음).

**가독성 원칙 (Pillar 4)**

16. 이펙트는 탄 궤적과 착탄 지점을 가리지 않는다:
    - 연기·파편은 착탄 후 연출 시계 0.3초에 불투명도 0.4 이하로 내려간다.
    - **중앙 영역**(Contextual HUD Rule 1a: x 0.25–0.75 × y 0.30–0.75)에서 연기·파편 레이어의 **픽셀별 누적 알파 ≤ 0.6**.
    - 이 비행에서 아직 날고 있는 탄의 궤적(내 턴에는 조준 가이드 선도)에서 화면 거리 `SMOKE_CLEAR_RADIUS_PX`(64 px × 화면 높이 px / 1080) 안의 연기는 알파 ×0.3(셰이더에서 선분 거리, 선분 ≤ 64개).
    - 판정 기기의 보호 구간(Camera Rule 6b)에는 카메라 안전 사각형 안 연기 누적 알파 ≤ 0.4.
    - 화면을 덮는 반투명 레이어는 같은 픽셀에 3겹 이하(큰 폭발은 스프라이트를 쌓지 않고 메시 충격파로).

**성능**

17. **기준 기기와 측정.** 성능 ADR의 기준 기기(확정 전까지: 개발자 노트북 + 최신 Chrome + Web Release IL2CPP, WebGL2, 1920 × 1080 DPR 1, 품질 높음, 셰이더 예열 뒤, CPU 솔버 정지 — Camera AC와 같음).
    WebGPU는 따로 측정한다. 모바일은 성능 ADR 뒤(기본 품질 낮음). WebGL2에는 compute가 없으므로 웹은 CPU 파티클(Shuriken)을 쓰고 VFX Graph는 쓰지 않는다(Unity 6.6 확인 — 구현 ADR).

    | 품질 | `MAX_PARTICLES` | 파편 수 | 연기 해상도 | 동시 데칼 | 이펙트 드로우콜 |
    |---|---|---|---|---|---|
    | 낮음 | 600 | 30% | 1/4 | 16 | ≤ 40 |
    | 보통 | 1,200 | 60% | 1/2 | 32 | ≤ 60 |
    | 높음 | 2,000 | 100% | 1/2 | 48 | ≤ 60 |

    이펙트 드로우콜은 전체 예산(technical-preferences, 300 — 확인)의 일부. 파티클 CPU ≤ 2 ms/프레임(높음, 기준 기기), 이펙트 GC 할당 0/프레임(풀링).
    **상한 도달:** 새 연기 → 파편 → 반짝임 순으로 생성을 거부한다; 착탄 섬광, 폭발 경계 요소, 방어 방패, 탈락 폭발은 항상 그린다.
17b. **품질 자동 낮춤.** 설정 "그래픽 품질" = 자동(기본) / 낮음 / 보통 / 높음. 자동이면 히트 스톱·컷인·로딩·셰이더 예열을 뺀 실제 시간 3초 평균 프레임 > 20 ms일 때
     한 단계 내리고, 다음 `FlightPlaybackStart`부터 적용하며 HUD 알림 1회. 매치 중에는 다시 올리지 않는다(다음 매치 시작에 설정값으로). 사용자가 단계를 고르면 자동은 꺼진다.

**진동 (모바일)**

17a. 피격 진동은 Input Rule 10의 설정(On/Off, 내·적·아군 항목, 한 착탄에 하나 — 나 > 적 > 아군, 낙하·장외 포함)을 따르고, 길이는 Rule 1의 `feelPct`로 정한다(웹 진동은 길이만 있음 — Input Rule 10)
     (내 캐릭터 `min(120, 40 + 8 × feelPct)` ms, 적·아군 `min(60, 20 + 4 × feelPct)` ms — 이 공식의 소유는 이 Rule, Input Rule 10이 참조). 판정 기기에서는 판정이 확정된 뒤에 진동한다(Rule 5와 같은 이유).
     판정 순간 진동(Input Rule 10)과 피격 진동이 100 ms 안이면 센 쪽 하나만.

**접근성**

18. **섬광.** 섬광 이펙트 = 폭발 섬광, 증폭 녹색 섬광·반짝임, PERFECT 금색 섬광·패리, 위성 빔, 탈락 폭발, 필살기 컷인.
    - **항상 적용:** 화면 면적 10% 이상(섬광 경계 구를 화면에 투영한 넓이 기준)을 밝게 하는 큰 섬광은 실제 시간 1초 창에 3회 이하(WCAG 2.3.1) — 넘는 것은 생략하거나 앞 섬광에 합친다. 전체 화면 흰색은 쓰지 않는다.
      이 빈도 제한은 Rule 17의 "착탄 섬광은 항상 그린다"보다 우선하며, 합친 섬광도 그린 것으로 친다.
    - **섬광 줄이기(설정):** 섬광의 최대 밝기·bloom ×0.5.
    - **움직임 줄이기(Settings Rule 9):** 흔들림 0, 슬로 모션 끔, 컷인 **짧게(300 ms)**(사용자 결정 2026-12-01 — 끄지 않음), 패리의 고정 정지 없음(그 착탄은 보통 F1). 히트 스톱은 남는다(움직임 없는 짧은 정지).
    - 개별 설정: 흔들림 0–100%, 섬광 줄이기, 슬로 모션 끄기, 컷인 짧게(300 ms)/끄기 — 판정 마감은 바뀌지 않음(Special Gauge, `SPECIAL_CUTIN_MS`). 끌 수 없는 것: 판정 표시(공정성).

### States and Transitions (상태와 전이)

연출 시계 상태(기기별): `Normal(1.0×)` → `HitStop(0×)` → `Slow(0.35×)` → `Normal`.
- `HitStop` 중 새 히트 스톱 → 남은 시간 = max; `Slow` 중 히트 스톱 → `HitStop` 뒤 `Slow`로 돌아가 남은 슬로를 이어 감; `Slow` 중 새 슬로 조건 → 끝 시각 연장(Rule 6).
- 예산(Rule 6)이 0이면 어떤 상태로도 들어가지 않는다. 다음 비행이 큐에 있으면 즉시 `Normal`.
- 판정 기기에서는 판정 확정 전 `HitStop`·`Slow`로 들어가지 않는다(Rule 5). 확정 뒤 150 ms 안이면 확정 프레임에 `HitStop`.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Damage, Health & Elimination | 대기 피격 `rawDamage`(타임라인), 피해 이벤트(`judged`, `dealt`, `capped`, `kind`, `grade`), 탈락 |
| Defense Timing Judgement | 판정 확정 시점(Rule 5), `impactAt`·재생 시계(Rule 9 — 연출 시계와의 관계 F4), 등급 표시(Rule 14), 마감(Rule 13) |
| Ballistics / 타임라인 | 착탄 tick, 탄 위치, `lastEventTick`, 관통 경로, 장외 |
| Camera System | 흔들림 적용(원근만, Rule 14), 보호 구간(6b), `FlightPresentationEnded`(11a — 늘림 끝), 장외 추적(11b), 재생 큐(11c) |
| Contextual HUD | 숫자 색·위치(HUD 13), 숫자·체력 변경 시점(HUD 3a — 연출 시계), 품질 낮춤 알림 |
| Destructible Terrain | 크레이터 공개, 메시 미리 만들기 |
| Field Effects / Items | 증폭 탄 색·섬광, 토네이도 소용돌이; 빅 붐 ×1.5, 회복(연출 없음) |
| Character & Weapon Archetypes / Special Gauge | 원형별 탄·폭발 모양, 위성, 필살기 피격·컷인 |
| Audio | `feelPct`, 연출 시계 기준 착탄음, 히트 스톱 동안 저역 강조 |
| Input | 진동 설정·대상 순서(Rule 10) |
| Settings & Accessibility | 흔들림·섬광·슬로·컷인·움직임 줄이기·품질(자동) |

## Formulas (공식)

### F1 — hitstop_duration

`hitstopMs = feelPct < 2 ? 0 : min(200, RoundHalfAwayFromZero(40 + 5 × feelPct))`; 탈락 연출이 같은 시점이면(Rule 13) `min(200, hitstopMs + 50)`, 따로 오면 그때 50; PERFECT 확정(판정 기기)이면 `max(120, hitstopMs)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| feelPct | float32 | 0–100 | Rule 1 | 연출 세기 |
| PARRY_STOP_MS | int | 120 | 이 GDD | 패리 스톱 |

**Output Range:** 0 또는 50–200 ms(정수, 반올림 `RoundHalfAwayFromZero`). feelPct 32% 이상이면 200 ms.
**Example:** 1:1 표준 대상(2,500)에 raw 280 → feelPct 11.2 → 96 ms, 슬로 없음. 같은 탄을 판정 기기가 PERFECT(judged 140, 5.6%) → `max(120, 68)` = 120 ms.
4:4 표준 대상(625)에 raw 70 → 11.2 → 96 ms(1:1과 같음). feelPct 25 → 165 ms + 슬로.

### F2 — shake_strength

`amp0 = min(1.6, 1.6 × feelPct / 30) × distF(d) × (내 탱크 ? 1.3 : 1) × effective(흔들림 비율)`, `distF(d) = d ≤ 40 ? 1 : d ≥ 100 ? 0.3 : 1 − 0.7 × (d − 40) / 60`, `amp(t) = max(0, amp0 − 4t)`

**Output Range:** 0–2.08 m(내 탱크, 30% 이상, 가까이). 판정 기기 보호 구간 ×0.3.
**Example:** feelPct 11.2, 다른 사람, 카메라에서 60 m → 0.597 × 0.767 = 0.458 m, 0.1145초에 0.

### F3 — time_stretch_budget

`budget = 1.0 s`; tick 순서로 각 연출: `hs' = min(hs, budget)`; `budget −= hs'`; `slowStretch' = min(slowLen × 0.65, budget)`; `budget −= slowStretch'`; `slowLen' = slowStretch' / 0.65`

**Output Range:** 비행당(또는 비행 없는 턴당) 늘림 합 0–1.0 s.
**Example:** 비판정 기기, 서로 다른 탱크 3대에 feelPct 30 피격이 tick 100·200·300(겹치지 않음): 1번 190 ms + 슬로 0.5 s(늘림 0.325) → 남은 0.485; 2번 190 ms → 0.295, 슬로 0.454 s(늘림 0.295) → 0; 3번 0 ms·슬로 없음. 합 1.000 s.

### F4 — presentation_clock

`contentMs = now − playbackAnchor − preRollMs − pausedMs − stretchMs`, `playbackTick = floor(contentMs × 60 / 1000)`, `d(stretchMs)/dt = 1 − speed`(HitStop 1, Slow 0.65, Normal 0)

**Output Range:** `stretchMs` 0–1,000 ms(F3). 판정 기기의 판정 `impactAt`은 확정 전 `stretchMs` = 0이므로 영향 없음.
**Example:** 비판정 기기, tick 180 착탄에 96 ms 정지 → 그 뒤 모든 탄·숫자·소리가 96 ms 늦게 재생되고, `FlightPresentationEnded`도 96 ms 늦다.

## Edge Cases (예외 상황)

- **다연발 12발이 연속 착탄**: tick마다 Rule 2, 보통 명중은 흔들림 + 짧은 정지, 예산 1.0초(F3). 큰 섬광은 초당 3회까지(Rule 18).
- **내가 판정 대상인데 앞선 착탄이 아군에게**: 그 착탄은 히트 스톱 없이, 흔들림 ×0.3(Rule 5).
- **착탄 +30 ms에 PERFECT**: 확정 프레임에 패리 스톱 120 ms 시작(Rule 5).
- **보정 −100 ms로 `judgeCloseAt`이 착탄 +220 ms**: 무입력이면 흔들림만(150 ms 초과).
- **설정에서 슬로 모션 끔 / 움직임 줄이기**: 히트 스톱만(움직임 줄이기는 흔들림 0, 패리 정지 없음).
- **저사양 기기**: 자동 품질이 한 단계 낮춤(Rule 17b).
- **관전자**: 판정 대상이 아니므로 Rule 5 제약 없음, 세기는 raw.
- **다음 비행이 이미 큐에 있음**: 남은 늘림을 끊는다(Rule 6).
- **크레이터 미리 만들기가 늦음**: 공개를 늦추고 카메라가 기다린다(Rule 9).

## Dependencies (의존성)

**상위 (Upstream):** Ballistics, Damage, Health & Elimination, Defense Timing Judgement, Camera, Contextual HUD.

**하위 (Downstream):** Audio(연출 시계·`feelPct`), Settings & Accessibility, Art Bible(이펙트 스타일·색약 팔레트).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-30 반영):**
- Defense Timing Rule 9 — 연출 시계 메모: 시간 늘림 `stretchMs`는 그 기기의 판정 확정 뒤에만 쌓이므로 `impactAt`에 항이 없다(Hit Feel F4).
- Camera Rules 11a·13 — 늘림 끝 = 연출 시계; 보간·유지는 실제 시간.
- Contextual HUD Rule 3a — 피해 숫자: 판정 기기 자기 피격은 확정 순간 `rawDamage` → `judged`, 그 밖은 착탄 때 숫자 없이 정산 뒤 `rawDamage` → `judged` → `dealt`(Damage Rule 14); 탈락 ✕는 Hit Feel Rule 13 시점; 체력 바는 정산된 값을 이벤트 재생 tick과 정산 수신 중 늦은 때; Rule 3·14·AC — 한 비행에 내 판정은 하나(Defense Rule 2).
- Audio F1 — `pct` = Hit Feel `feelPct`, 착탄음은 연출 시계.
- Destructible Terrain AC — 크레이터 메시 미리 만들기(프레임당 ≤ 4 ms), 공개 프레임은 교체만.
- Settings Rule 1 — 그래픽 품질 "자동" 기본.
- Registry — `max_time_stretch_s`, `parry_stop_ms`, `late_hitstop_max_ms`, `max_particles`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| 히트 스톱 곡선 | 40 + 5 × pct, 상한 200 ms | 30–60 / 3–8 / 150–250 | feel | 보통 명중 ≈ 95 ms |
| `HITSTOP_MIN_PCT` | 2% | 0–5 | feel | 아주 작은 피격은 정지 없음 |
| 슬로 조건 / 속도 / 길이 | pct ≥ 25, 탈락, 필살기 / 0.35× / 0.5 s(실제) | 20–35 / 0.25–0.5 / 0.3–0.8 | feel | 큰 한 방만 |
| `PARRY_STOP_MS` | 120 | 80–160 | feel | PERFECT 손맛 |
| `LATE_HITSTOP_MAX_MS` | 150 | 100–220 | feel | 늦은 확정 허용 |
| `MAX_TIME_STRETCH` | 1.0 s | 0.6–1.5 | gate | 템포 |
| 흔들림 상한 / 포화 pct / 감쇠 | 1.6 m / 30 / 4 m/s | 1.0–2.0 / 20–40 / 2–8 | feel | 흔들림 |
| 거리 계수 | 40 m → 100 m, 0.3 | — | feel | 먼 착탄 |
| 보호 구간 흔들림 배율 | 0.3 | 0–0.5 | gate | 판정 가독성 |
| `SMOKE_CLEAR_RADIUS_PX` / 중앙 누적 알파 | 64 px / 0.6 | 32–128 / 0.4–0.7 | gate | 가독성 |
| `MAX_PARTICLES` (낮음/보통/높음) | 600 / 1,200 / 2,000 | ADR | gate | 성능 |
| 이펙트 드로우콜 | 40 / 60 / 60 | ADR | gate | 성능 |
| 큰 섬광 빈도 | 1초에 3회 | ≤ 3 | access | 광과민 |
| `OOB_FADE_MS` | 400 | 200–800 | feel | 장외 궤적 |

## Visual/Audio Requirements (시각/청각 요구사항)

이 GDD 전체가 시각 요구사항이다. 소리: 착탄음 세기도 `feelPct` 비례(Audio F1), 히트 스톱 동안 저역 강조, 패리 스톱에 금속 반향. 색: 녹색 = 회복·증폭 전용, GREAT = 은청색.

## UI Requirements (UI 요구사항)

- 설정 > 화면 효과: 흔들림 슬라이더, 섬광 줄이기, 슬로 모션, 컷인(보통/짧게/끔), 그래픽 품질(자동/낮음/보통/높음).

## Game Feel (게임 감각)

- 강한 한 방은 "멈췄다가 터지는" 리듬: 정지(≤ 0.2초) → 흔들림 → 느린 잔향(0.5초). 보통 명중은 짧은 정지(≈ 0.1초) + 흔들림. 약한 다연발은 "타다닥" 가볍게.
- PERFECT는 "막고 → 쾅": 금빛 방패와 0.12초 정지.

## Cross-References (상호 참조)

- `design/gdd/defense-timing-judgement.md` — Rules 2, 9–11a, 13, 14
- `design/gdd/damage-health-elimination.md` — Rules 4, 8, 9, 10, F
- `design/gdd/camera.md` — Rules 6b, 11a, 11b, 11c, 13, 14, 15a
- `design/gdd/contextual-hud.md` — Rules 1a, 3a, 13, 17a
- `design/gdd/settings-accessibility.md` — Rules 1, 6, 7, 9, F
- `design/gdd/input.md` — Rule 10
- `design/gdd/ballistics.md` — Rules 9, 11, 14; `design/gdd/destructible-terrain.md` — Rule 11, AC
- `design/gdd/character-weapon-archetypes.md` — 위성·필살기; `design/gdd/special-gauge.md` — 컷인; `design/gdd/items.md`; `design/gdd/field-effects.md`; `design/gdd/audio.md` — F1

## Acceptance Criteria (인수 기준)

**Rules 1–4 / F1 — 세기**
- **GIVEN** 관전 기기, 1:1 표준 대상에 raw 280(MISS든 PERFECT든), **THEN** 착탄 순간 히트 스톱 96 ms, 슬로 없음, 중립 이펙트만(숫자 없음); 정산 뒤 등급 꼬리표와 숫자 280 → judged → dealt.
- **GIVEN** 판정 기기, 같은 탄을 착탄 전에 PERFECT로 확정, **THEN** 그 착탄의 정지 120 ms(패리) + 금색 방패 + "PERFECT" 글자, 숫자 280 → 140.
- **GIVEN** 4:4 표준 대상(625)에 raw 70, **THEN** 1:1과 같은 96 ms.
- **GIVEN** feelPct 1.99 / 2.0 / 24.99 / 25 / 32 / 40, **THEN** 0 / 50 / 165(164.95 반올림) · 슬로 없음 / 165 · 슬로 0.5초 / 200 / 200 ms(정수 ms 정확히).
- **GIVEN** 필살기 탄이 feelPct 8로 맞음, **THEN** 80 ms + 슬로 0.5초.
- **GIVEN** 오프라인, 적 CPU(MISS)가 feelPct 30 피격으로 탈락, **THEN** 그 재생 tick에 min(200, 190 + 50) = 200 ms + 슬로 + 탱크 폭발 + HUD ✕.
- **GIVEN** 온라인 관전 기기, 탈락 이벤트의 재생 tick이 정산 수신보다 300 ms 이르다, **THEN** 착탄 순간은 190 ms 정지만(탈락 연출 없음), 정산 수신 순간 탱크 폭발 + 50 ms 정지 + 슬로 + ✕(예산 안). **GIVEN** 판정 기기, PERFECT로 살아남음, **THEN** 탈락 연출 없음. **GIVEN** 판정 기기, 체력 1,500, 다탄 MISS 합 judged 1,600, `capEff` 1,250, **THEN** 탈락 연출 없음(체력 250 생존).
- **GIVEN** 연습 매치 장외, **THEN** 흔들림 0.8 × 계수만, 슬로·탈락 연출 없음. **GIVEN** 움직임 줄이기 + PERFECT(judged 5.6%), **THEN** 정지 68 ms, 패리 고정 정지 없음, 금색 섬광.
- **GIVEN** 수리 키트 회복, **THEN** 시간 연출·흔들림·진동 없음. **GIVEN** 내 탱크 장외(카메라 30 m, 흔들림 100%), **THEN** 히트 스톱 0, 흔들림 0.8 m, 탈락 연출; 흔들림 0%면 0.

**Rule 5 — 판정 기기**
- **GIVEN** 나를 향한 비행, 확정 전 아군이 먼저 맞음(feelPct 30), **THEN** 내 기기에서 히트 스톱·슬로 없음, 흔들림 ≤ 0.3 × 정상값, 판정 트랙은 실제 시간.
- **GIVEN** 같은 상황의 관전 기기, **THEN** 히트 스톱 190 ms(기기 독립).
- **GIVEN** 기준 착탄 −30 ms / +30 ms / +149 ms / +151 ms에 확정, **THEN** 착탄 순간 / 확정 프레임 / 확정 프레임 / 없음(흔들림만) 히트 스톱.

**Rules 6–7 / F3–F4 — 시간 늘림**
- **GIVEN** F3 예시 픽스처(주입 피격 3개), **THEN** 늘림 합 = 1.000 s ± 1 ms, 3번 정지 0 ms.
- **GIVEN** 히트 스톱 96 ms 뒤, **THEN** 다음 탄의 위치·착탄음·HUD 숫자가 96 ms 늦게(연출 시계), 건너뛰기 점프 없이 재생되고 판정 트랙·HUD 타이머·카메라 보간은 실제 시간으로 진행.
- **GIVEN** 판정 기기에서 확정 전, **THEN** `stretchMs` = 0이고 `impactAt`이 Defense Rule 9 식과 같다.
- **GIVEN** 늘림 중 재생 큐에 다음 비행이 들어옴, **THEN** 남은 늘림이 0이 되고 다음 비행의 `playbackAnchor`가 늦어지지 않는다.
- **GIVEN** `Time.timeScale` 검사, **THEN** 매치 내내 1.

**Rule 8 / F2 — 흔들림**
- **GIVEN** X 축 시점, **THEN** 흔들림 0. **GIVEN** 흔들림 0% 또는 움직임 줄이기, **THEN** 흔들림 0.
- **GIVEN** feelPct 11.2, 다른 탱크, 카메라 60 m, **THEN** amp0 0.458 m(± 0.001), 0.1145초(± 0.005) 뒤 0.

**Rules 9–16 — 이펙트·가독성**
- **GIVEN** 빅 붐(R 18 m), **THEN** 경계 요소 최대 반경 = 18 m ± 1%.
- **GIVEN** 탄 12발 크레이터 + 기준 기기, **THEN** 메시 미리 만들기 프레임당 ≤ 4 ms, 공개 프레임 ≤ 16.67 ms(교체만), 떠 있는 탱크 없음.
- **GIVEN** 등급 표시, **THEN** PERFECT/GREAT/MISS 글자가 항상 있고 GREAT 방패는 녹색이 아니다; 관전 기기에는 착탄 때 중립 이펙트, 정산 뒤 꼬리표(×0.6).
- **GIVEN** 4:4 탄 12발 장면의 테스트 렌더(1080p), **THEN** 중앙 영역 연기·파편 누적 알파 ≤ 0.6, 날고 있는 탄 궤적 64 px 안 연기 알파 ≤ 0.3 × 원래값, 착탄 뒤 연출 시계 0.3초에 연기 알파 ≤ 0.4.
- **GIVEN** 장외 탄, **THEN** 궤적이 400 ms에 사라지고 "장외" 표식.

**Rules 17–18 — 성능·섬광·진동**
- **GIVEN** 기준 기기, 품질 높음, 4:4 필살기 동시 폭발, **THEN** 파티클 ≤ 2,000, 이펙트 드로우콜 ≤ 60, 파티클 CPU ≤ 2 ms, 프레임 p99 ≤ 16.67 ms, 최대 ≤ 33 ms, 이펙트 GC 할당 0.
- **GIVEN** 파티클 상한 도달, **THEN** 새 연기부터 거부되고 착탄 섬광·경계 요소·방패는 그려진다.
- **GIVEN** 자동 품질, 3초 평균 22 ms(히트 스톱 제외), **THEN** 다음 `FlightPlaybackStart`부터 한 단계 낮음 + HUD 알림 1회; 매치 중 다시 올라가지 않음; 수동 선택이면 바뀌지 않음.
- **GIVEN** 탄 12발이 0.1초 간격 착탄, **THEN** 1초 창의 큰 섬광 ≤ 3회.
- **GIVEN** 섬광 줄이기, **THEN** 섬광 최대 밝기·bloom이 기본의 50%.
- **GIVEN** 모바일, 내 탱크 feelPct 10, **THEN** 진동 120 ms 상한 안 `40 + 80` = 120 ms; 판정 기기에서는 확정 뒤.

## Open Questions (미해결 질문)

- ~~슬로 모션 0.35×·0.5초가 4:4에서 잦음~~ → 결정(2026-11-30): 슬로는 pct ≥ 25·탈락·필살기만, 곡선 재기준.
- **이펙트 아트 스타일** — Art Bible(Craft 앱 연결 후).
- **모바일 성능 예산** — 성능 ADR 뒤 확정.
