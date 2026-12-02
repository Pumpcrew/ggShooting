# 카메라 (Camera)

> **상태 (Status)**: Approved (first review 2026-11-24: NEEDS REVISION → revised; reduced-scope checks 2026-11-24 (2 rounds) → fixes applied)
> **작성 (Author)**: user + Claude (gameplay-programmer, ux-designer review)
> **최종 수정 (Last Updated)**: 2026-11-24
> **최종 검증 (Last Verified)**: 2026-11-24
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 3 (Every Hit Lands Hard)

## Summary (요약)

카메라는 조준을 확인하는 도구이자 사격을 보여 주는 연출이다. 플레이어는 **탱크 · 전체 · X/Y/Z
축(직교) · 자유** 시점을 키 하나로 바꾸고, 줌·회전·이동을 할 수 있다. 탄이 날아가는 동안의 자동 시점은
**발사 때 한 번 정한다**: 나를 향한 탄이면 **방어 시점**(내 탱크와 날아오는 탄을 함께), 그 밖에는 **탄 자동 추적**이
기본이고, 상황별로 사용자가 바꿀 수 있다(사용자 결정 2026-11-12, 2026-11-24). 판정 창이 열린 동안 카메라는
자동으로 시점을 바꾸지 않는다. 카메라는 연출일 뿐 시뮬레이션에 영향을 주지 않는다.

> **빠른 참조** — 계층: `Core` · 우선순위: `MVP` · 핵심 의존: `Input, Aiming, Defense Timing Judgement`

## Overview (개요)

3D 포격에서 가장 어려운 것은 "거리와 높이를 읽는 것"이다. VECTOR DUEL은 이를 다중 시점으로 푼다:
탱크 시점으로 방향을 잡고, X·Z 축 측면 시점으로 높이와 거리를, Y 축 위 시점으로 방위를 확인한다
(컨셉의 "시점 버튼을 오가며 교차 검증하는 조준 루틴"). 사격이 시작되면 카메라는 탄을 따라가 착탄과
타격감을 보여 주고(Pillar 3), 나를 향한 탄이면 방어 타이밍을 읽을 수 있는 구도를 판정 창이 열리기 전에
잡아 둔다(Pillar 1, Defense Timing Judgement). 이 GDD는 시점 종류, 조작, 비행 중 자동 시점과 그 설정, 전환 규칙,
카메라가 다른 시스템에 주는 값, 성능 기준을 정한다. 키·제스처 배치는 Input이 소유한다.

## Player Fantasy (플레이어 판타지)

"내 눈이 곧 계산기다." 측면 시점으로 높이를, 위 시점으로 방위를 확인하고 쏘면, 카메라가 탄을 따라가
착탄을 보여 준다. 적의 탄이 날아올 때는 화면이 흔들리거나 돌지 않고, 내 탱크와 날아오는 탄이 한 화면에
들어와 "지금이다"를 내 감각으로 맞춘다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**시점 종류**

1. **탱크 시점(T).** 내 탱크 뒤 위에서 포신 방위 방향을 본다(원근). 조준 방위를 바꾸면 카메라도
   따라 돈다(미리 준비 중 포함). 기본 위치: 뒤 `TANK_BACK` 13 m, 위 `TANK_UP` 9 m, 앞 `TANK_LOOK` 45 m 지점을 바라봄. 줌 0.2–4.
2. **전체 시점(O).** 살아 있는 모든 탱크의 수평 중심 위 비스듬한 원근 시점(위 125 m × 줌, 뒤 135 m × 줌). "뒤"는 그 중심에서
   내 탱크 쪽(관전 중이면 마지막 내 위치, 없으면 −X 쪽)이다. 줌 기본값은 F3(모든 탱크가 안전 사각형 안)로 자동 맞춘다(사용자가 바꾸면 그 값 우선,
   그 매치 안에서). 줌 0.6–3.5. "수평 중심" = 살아 있는 탱크들의 수평 경계 상자 중심, 높이는 그 탱크들의 높이 평균.
3. **축 시점(X / Y / Z, 직교 투영, 사용자 결정 2026-11-24).** 화면 높이 140 m × 줌(줌 0.25–3).
   | 시점 | 카메라 위치 → 보는 방향 | 화면 오른쪽 | 화면 위 | 읽는 것 |
   |---|---|---|---|---|
   | **X** | +X 쪽 → −X | +Z | +Y | 높이와 Z 거리 |
   | **Z** | −Z 쪽 → +Z | +X | +Y | 높이와 X 거리 |
   | **Y** | 위 → 아래 | +X | +Z | 방위와 위치 |
   (Unity 왼손 좌표계에서 각 축의 + 방향이 화면 오른쪽·위가 되도록 정함.)
   **중심**은 **내 탱크와 선택한 표적의 중간점**이다. 표적 기본값은 가장 가까운 살아 있는 적, Tab(모바일: 표적 표식 탭)으로
   살아 있는 적을 순환한다(관전 중이면 살아 있는 탱크 전체의 중심). 두 점이 안전 사각형(Rule 16a)에 들어오지 않으면 그 진입 때
   줌을 넓힌다(F5). 직교라 원근 왜곡이 없어 거리·높이를 그대로 읽을 수 있다. 바람 화살표·필드 범위·탄 궤적 가이드가 모든
   축 시점에 보인다(Field Effects UI 요구사항).
3a. **축 시점 가독성.** 탱크·탄·조준 가이드·착탄 표식은 축 시점에서 **항상 지형 위에 외곽선과 함께** 그린다(가려도 보임).
   10 m 격자 위에 50 m마다 내 탱크 기준 거리·높이 숫자를 넣는다. 내 탱크와 선택 표적은 모양으로 구분한다(Settings Rules 6–7).
   가까운 쪽 지형을 잘라 보여 주기는 Alpha에서 검토한다(성능).
4. **자유 시점(F).** 기준점을 중심으로 회전(yaw·pitch)·줌(거리 5–400 m)·이동(기준점 평행 이동).
   다른 시점에서 회전 입력을 하면 그 순간의 화면에서 자유 시점으로 바뀐다. pitch는 −11°(올려다보기)–86°;
   땅 아래로 가는 것은 Rule 15가 막는다.
5. **줌 기억.** 시점(T/O/X/Y/Z/F)과 자동 동작(탄 추적·방어 시점·위성)마다 줌을 따로 기억한다(매치 안). 시점을 바꿔도
   각 줌이 유지된다. 원근 시점의 기준 세로 화각 `CAM_VFOV` 50°(가로 화각은 화면비로 계산). 지원 화면비는 가로 4:3–21:9
   (세로는 Menus Rule 16에 따라 회전 안내).

**비행 중 자동 시점 (사용자 결정 2026-11-12, 2026-11-24)**

6. **상황은 발사 때 한 번 정한다.** 기기가 비행 타임라인을 받는 순간(`FlightReceived(id)` — 컷인과 재생 tick 0 전) 타임라인의
   피격 기록(위성은 `SatBeamStrike` 기록 — Damage Rule 4에 따라 레이저 피격은 레이저 tick에 생기므로)과 공개 정보(Information
   Visibility Rule 3)로 그 비행의 상황을 하나 정하고, 비행이 끝날 때까지 바꾸지 않는다(바람·필드와 상관없이 — 타임라인은 이미
   정해져 있다). 우선순위 순:

   | # | 상황 | 판단 |
   |---|---|---|
   | S1 | **나를 향한 탄** | 이 기기의 사람 참가자에게 판정 대상 피격이 있음(Defense Timing Judgement Rules 1–2) |
   | S2 | **내 사격** | 내가 쏜 비행 |
   | S3 | **아군 사격** | 같은 팀 다른 참가자의 비행 |
   | S4 | **그 밖의 사격** | 적의 비행(나 아님), 연습 표적 사격(나를 맞히지 않음) |

   S0 **"내 턴 시작"** 은 비행이 아니라 내 턴이 시작될 때의 시점이다(Rule 11).
6a. **위성 단계(S5).** 위성 레이저 비행은 상황과 상관없이 표식탄 착탄 뒤 **위성 단계**에 들어간다: 기준점은 레이저 지점(들)이고
   `strikeTick` + 유지 시간까지 머문다(F4). 동작이 "탄 자동 추적"이면 F4 구도, "방어 시점"이면 `incoming` = 레이저 지점(F2),
   "전체"·"유지"면 그대로. 표식이 `OutOfBounds`로 끝나 레이저가 없으면 위성 단계는 없다. 설정에서는 S5 줄로 따로 고른다
   (기본: 탄 자동 추적). 위성 단계는 그 비행의 **마지막** 표식이 착탄한 뒤 시작하고(듀얼·프리즘), 판정 창 밖이면 `CAM_BLEND`로
   보간해 들어간다. S1의 위성 비행은 S1 동작을 따른다: 판정 창은 표식 착탄 전에 열리므로(`SAT_BEAM_DELAY_TICKS` 60이면 0.2초 전)
   위성 단계로의 구도 전환은 없고, 기준점이 표식탄에서 레이저 지점으로 **이어진다**(방어 시점의 `incoming`, 탄 추적이면 레이저
   지점에 머묾 — Rule 6b).
6b. **판정 창 보호.** 보호 구간 = [`protectFrom`, `judgeCloseAt`], `protectFrom = max(playbackAnchor, impactAt − CUE_LEAD_MS ×
   TRACK_DISPLAY_SCALE)`(트랙이 보이기 시작하는 때 — Defense Timing Judgement Rules 2a, 11a, Tuning Knobs; `TRACK_DISPLAY_SCALE`은 그 비행의 표시 배율, 기본 1.0 — Tutorial Rule 9a). S1의 자동 자세는 재생
   tick 0 전에 잡는다: 컷인이 있으면 컷인 동안(오버레이 밑에서), `Open.PreRoll`이면 멈춘 tick 0 화면에서 이미 그 자세다. 둘 다 없으면
   `playbackAnchor`부터 `CAM_BLEND`(움직임 줄이기면 `CAM_FADE_MS`) 동안 보간하되, `protectFrom`이 그 끝보다 이르면(기준 착탄까지
   `CUE_LEAD_MS × TRACK_DISPLAY_SCALE + CAM_BLEND` 미만 — 기본 1.5초) 보간 없이 바로 그 자세로 바꾼다. **보호 구간 안에서는 자동
   시점 전환·보간·페이드·복귀·추적 대상 교체·유지 연출 시작이 없다**(Pillar 1). 방어 시점은 `protectFrom`에 **자세를 한 번 정해 고정**한다(F2 — 남은 궤적 전체를 담는 자세, 흔들림만 Hit Feel이 더함).
   탄 추적은 기준 탄 → 기준 착탄 지점으로 대상을 고정한다(F1). 보호 구간 안에 생긴 착탄·낙하 연출(Rules 7, 11b)은
   `max(그 이벤트, judgeCloseAt)`에 시작한다.

7. **동작 선택지.** 각 상황마다 다음 중 하나를 고른다:

   | 동작 | 내용 |
   |---|---|
   | **탄 자동 추적** | 선두 탄(Ballistics Rule 17)을 따라간다(F1). 선두 탄이 끝나면 비행 중인 탄들의 중심을 따라간다(아직 발사되지 않은 탄은 제외). 비행 중인 탄이 하나도 없으면(듀얼 샷 사이, `spawnDelay` 대기, 위성 레이저 대기) 마지막 terminal 지점(위성은 레이저 지점)에 머물고, 다음 탄이 발사되면 그 탄을 따라간다. 다른 탄은 줌을 넓혀 담는다(F1 spread). 착탄 지점 유지 `HOLD_IMPACT` 0.6초는 비행의 **마지막** terminal 이벤트에서만 한다(중간 착탄은 유지 없이 다음 대상으로). 선두 탄이 장외로 끝나면 장외 기록 tick까지 따라간 뒤(Ballistics Rule 9) 마지막 가장자리 통과 지점의 "장외" 표식을 `HOLD_OOB` 0.4초 보여 준다. 구멍으로 떨어진 탄은 표식 없이 KILL_Y까지 비춘다. |
   | **방어 시점** | 내 탱크와 날아오는 기준 탄(위성은 레이저 지점)이 함께 들어오는 시점(F2). S1이 아닌 상황에서는 그 비행의 기준 착탄 대상 탱크 기준(대상이 없거나 여럿이면 기준 착탄 지점과 첫 대상). |
   | **전체 시점** | Rule 2로 전환. |
   | **시점 유지** | 지금 시점 그대로(자동 전환 없음). |

8. **기본값(사용자 결정 2026-11-24): S1 = 방어 시점, S2–S5 = 탄 자동 추적, S0 = 탱크 시점.**
9. **설정 메뉴 "카메라 자동 시점".** 설정 창(Input Rule 6)의 카메라 탭(Settings & Accessibility Rule 1)에 S0–S5를 줄로,
   동작을 선택 상자로 둔다(S0의 선택지: 탱크 · 전체 · 시점 유지). "모두 기본값" 버튼. 저장은 Settings Rule 5a를 따른다
   (저장소가 막히면 기본값 + 경고 한 줄). 매치 중 바꾸면 즉시 저장되고, 다음 상황 결정(다음 비행 또는 다음 내 턴)부터
   쓰인다(Settings Rule 4 "즉시 적용"의 예외 — 지금 비행의 상황은 이미 정해져 있다).

10. **수동 조작 우선.** 자동 시점 중에 사용자가 아래 입력을 하면 그 비행이 끝날 때까지 자동 시점을 멈추고 사용자 조작을 따른다
    (`Overridden(mode)`):
    - 시점 키·버튼 → 그 시점; 회전(오른쪽 드래그, Q/E, 문턱을 넘은 한 손가락 드래그) → 그 화면에서 F; 자유 이동 → F.
    - **수동 조작이 아닌 것:** 줌(휠·핀치·+/−)은 지금 자동 동작의 줌만 바꾸고(Rule 5) 자동을 유지한다. 조준 입력
      (미리 준비의 각도·방위·충전)과 탭은 수동 조작이 아니다.
10a. **터치 문턱과 방어 버튼 주변 (사용자 결정 2026-11-24).** 한 손가락 회전은 `ROTATE_THRESHOLD_DP`(10 dp, Input 소유)를
    넘게 움직였을 때만 시작한다. 판정 창이 열린 동안 방어 버튼 **경계에서** `DEFENSE_DEADZONE_DP` 24 dp 안에서 시작한 터치는
    카메라 조작도 판정 입력도 아니며 무시한다(Defense Timing Judgement Rule 9a — 판정은 버튼 위 터치만).
11. **복귀와 내 턴 시작.** 비행 연출이 끝나면(Rule 11a) `Auto`였던 카메라는 비행 시작 직전의 시점·줌으로 `CAM_BLEND`(움직임
    줄이기면 `CAM_FADE_MS` 페이드)에 걸쳐 돌아간다(탱크 시점은 저장한 자세가 아니라 **지금 포신 방위**로 다시 계산; 그 사이 내 탱크가
    탈락했으면 O). `Overridden(mode)`였으면 복귀하지 않고 `Manual(mode)`에 남는다.
    - 재생 큐(Rule 11c)에 다음 비행이 있으면 복귀를 건너뛰고 지금 자세에서 다음 비행의 자동 시점으로 간다.
    - **내 턴 시작(`MyTurnStart`)** = 이 기기에서 내 턴의 턴 시작 연출이 시작되는 때. 로컬 매치에서 턴 시작 연출은 재생 큐가 빈 뒤에
      시작한다(코어 Rule 4a — 턴 시계는 턴 시작 연출이 끝난 뒤 시작). 그때 S0 시점으로 **한 번만** 간다(복귀보다 우선, 복귀 중이면 끊음).
      연습 매치에서 표적 사격이 예정되어 있으면(Practice Mode Rule 15) S0은 그 표적 사격의 `FlightPresentationEnded` 뒤로 미룬다.
      연습 매치의 S0은 매치 시작과 `TurnRestart`가 아닌 실제 내 턴 시작에만 적용한다.
    - 온라인에서는 턴 시작이 재생 큐를 기다리지 않는다(턴 시간은 권위 소유 — Network Turn Sync, PROVISIONAL): `MyTurnStart`가 오면
      남은 유지 연출을 끊고 S0으로 간다.
11a. **비행 연출 끝(`FlightPresentationEnded(id)`).** = max(`lastEventTick` 재생 완료 — 크레이터 공개 포함(Ballistics Rule 14),
    고정 연출 유지 시간 끝, Hit Feel & VFX의 시간 늘림 끝 — 연출 시계 Hit Feel F4; 재생 큐에 다음 비행이 있으면 늘림은 끊긴다, Hit Feel Rule 6). 고정 연출 유지 시간은 **카메라 설정·수동 조작과 무관하게** 타임라인으로
    정한다: 마지막 terminal 이벤트의 `HOLD_IMPACT`(장외면 `HOLD_OOB`), 위성 유지(F4), 낙하·장외 탱크(Rule 11b)의 `HOLD_TANK_FALL` 중
    가장 늦은 것(`HOLD_TANK_FALL`은 그 비행의 Finalize 피해 이벤트로 정함 — Rule 11b). 각 유지의 시작은 보호 구간 미룸
    `max(이벤트, judgeCloseAt)`(Rule 6b)을 반영하되 카메라 모드와 무관하게 계산한다. 탱크 추적(11b)이 있으면 그것이 착탄 지점 유지를
    대체한다(카메라는 탱크를 따라감; 계산상 두 유지 중 늦은 끝을 씀). 재생 큐(Rule 11c)가 비행마다 정확히 한 번 낸다(끊긴 비행 포함). Practice Mode Rule 15의 "표적 사격 연출이 끝난 뒤" =
    그 표적 비행 id의 이 이벤트. 유지 시간은 **시뮬레이션·판정 마감을 늦추지 않는다**: 로컬 정산은 그 전에 일어날 수 있다(Defense
    Timing Judgement Rule 13). 다음 비행이 큐에 들어와 있으면 유지 시간은 0으로 줄어든다(재생과 시간 늘림만 기다림).
11b. **탱크 낙하·장외 추적.** 이 비행의 Finalize 피해 이벤트에 `RingOut` 또는 `dealt > 0`인 `Fall`(Damage Rule 8 (d)(e))이 있으면,
    `Auto`인 카메라는 `lastEventTick`(보호 구간 안이면 `judgeCloseAt`) 뒤 그 탱크를 `HOLD_TANK_FALL` 1.0초 따라간다(Hit Feel & VFX
    Rule 15, Tank Movement V/A). 여럿이면 내 탱크 → 아군 → 적 순으로 하나. Finalize 결과가 그 비행의 `FlightPresentationEnded` 뒤에
    도착하면(온라인 마감) 건너뛴다.
11c. **재생 큐(`FlightPlaybackQueue`, 연출 계층).** 이 기기가 받은 비행 타임라인은 받은 순서대로 하나씩 재생한다. 다음 비행의
    컷인(또는 재생 tick 0)은 앞 비행의 `FlightPresentationEnded`에 시작한다(`FlightPlaybackStart(id)`; Defense Timing Judgement의
    `playbackAnchor` = 이 시작 + 컷인). 비행이 겹쳐 재생되지 않으므로 앞 비행 연출 중에 판정 창이 열리지 않는다. 이 규칙의 소유는
    연출 계층이며, 별도 연출 문서가 생기기 전까지 이 GDD가 정한다.
12. **판정 시야 보장.** S1에서 동작이 "시점 유지"이거나 수동 조작 중이라 기준 착탄 지점이 안전 사각형(Rule 16a) 밖이면(`IsOnScreen`,
    Rule 16), 화면 가장자리에 착탄 방향 화살표를 띄운다. 안이면 띄우지 않는다. 판정 트랙(Defense UI)은 어느 시점에서나 보인다.

**전환과 연출**

13. **전환 시간.** 사용자가 누른 시점 키(T/O/X/Y/Z/F)는 **입력 이벤트 뒤 첫 렌더 프레임**에 바뀐다 — 조준 교차 검증의
    속도가 실력이다. 자동 전환과 복귀는 `CAM_BLEND` 0.3초 보간(원근↔직교 전환은 보간 없이 즉시). 카메라의 모든 시간(보간·유지)은 실제 시간
    (unscaled)이고 Defense Timing Judgement Rule 9의 재생 시계를 쓴다 — 로컬 일시정지(Defense Timing Judgement Rule 11b)에 함께 멈춘다. 탄 위치는 재생
    시각에서 tick 사이를 보간해 읽는다(건너뛴 tick의 착탄도 비춤 대상).
14. **흔들림·연출.** 카메라 흔들림·짧은 확대는 Hit Feel & VFX가 요청하고 카메라가 적용한다(설정의 흔들림 비율이 자동 시점에도
    적용). 축 시점(직교)에는 흔들림을 적용하지 않는다. 슬로 모션 등 시간 조작은 Defense Timing Judgement Rule 10을 따른다.
15. **충돌.** 원근 카메라는 **화면에 보이는 지형**(크레이터는 `lastEventTick`에 공개 — `MatchState` 높이맵이 아님) 높이 + 1.5 m
    아래로 내려가지 않는다(내려가면 위로 밀어 올림).
15a. **움직임 줄이기 (Settings & Accessibility Rule 9).** 켜면 자동 전환·복귀 보간 대신 `CAM_FADE_MS` 150 ms 페이드를 쓰고(판정 창
    안에서는 페이드 대신 즉시 전환 — Rule 6b), 탄 추적 회전 속도 상한을 `FOLLOW_YAW_RATE_RM` 90°/s로 낮추며, 흔들림은 0이다.

**정보, 시뮬레이션, 다른 시스템에 주는 값**

16. **연출 전용.** 카메라는 `MatchState`를 쓰지 않고, 카메라 상태는 네트워크로 보내지 않는다. 읽는 것은: 이 기기의 비행
    타임라인(연출용 사본)과 재생 큐 이벤트, 이 기기의 판정 상태(`judgeOpenAt`·`judgeCloseAt`·`Open.PreRoll`, Defense Timing Judgement),
    이 기기의 `ViewFor`, 로컬 조준값(포신 방위), 설정, HUD가 주는 안전 사각형(Rule 16a), 화면에 보이는 지형뿐이다(적의 비공개 정보는
    애초에 기기에 없다 — Information Visibility).
    카메라는 읽기 전용 `ICameraView`를 제공한다(값은 마지막으로 렌더된 프레임 기준, LateUpdate):
    - `Forward`, `Right`, `Up`; `YawDeg` = `atan2(f.z, f.x)`를 [0, 360)°로(0° = +X, 90° = +Z — Tank Movement Rule 2의 규약, Unity
      `eulerAngles.y`가 아님). `f` = 카메라 앞을 X–Z에 투영한 값이고, 그 길이가 0.001 미만(Y 시점 등)이면 화면 위쪽 방향을 쓴다 —
      이 대체 계산은 Camera가 하고 Tank Movement·HUD는 `YawDeg`만 읽는다.
    - `Mode`(T/O/X/Y/Z/F/Follow/Defense/Satellite) + `BaseMode`(돌아갈 수동 시점), `IsOrtho`.
    - `IsOnScreen(p)`(안전 사각형 기준, Rule 12), 오디오 청자 자세(Audio), `CameraViewUsed(mode)` 이벤트(Rule 17).
    HUD 바람 다이얼은 `YawDeg`로 돈다.
16a. **화면 안전 사각형.** "화면 안" = 뷰포트 정규 좌표(왼쪽 아래 0, 오른쪽 위 1)의 사각형 x ∈ [`SAFE_X0` 0.10, `SAFE_X1` 0.90],
    y ∈ [`SAFE_Y0` 0.30, `SAFE_Y1` 0.86] 안(아래 30%: 판정 트랙 띠와 좌우 아래 조작부, 위 14%: 턴 순서 바·시점 버튼, 좌우 10%:
    가장자리 여백). 값은 **고정 상수**이고 Contextual HUD가 데이터로 주며(Contextual HUD Rule 1b — HUD 편집·배율이 이 사각형을 침범하지 못하게 막는다, 2026-11-30), 기기 안전 영역(노치) 안쪽 기준이다. 방어 버튼 둘레 무시 영역(Rule 10a)은 HUD가 주는 `DefenseButtonRect`에서 잰다. 휴대폰(짧은 변 < 600 dp)은 고정 dp 여백(좌우 168, 아래 144, 위 56 dp)으로 정한 사각형을 쓴다(Contextual HUD Rule 1d) — 위 분수 값은 PC·웹·태블릿 값이다. TL·TR 팀 목록
    모서리와는 겹칠 수 있다(그 모서리 밑의 탄은 허용). 맞춤(F2–F5)은 이 사각형에 맞추고, O·축 시점·자동 시점은 렌즈 시프트(직교는
    투영 오프셋)로 바라보는 점(축 시점은 중심)을 사각형 중심(`((SAFE_X0 + SAFE_X1)/2, (SAFE_Y0 + SAFE_Y1)/2)` — PC 기본값 (0.5, 0.58))에 놓는다. 아래 공식의 `SAFE_W = SAFE_X1 − SAFE_X0`(PC 0.8), `SAFE_H = SAFE_Y1 − SAFE_Y0`(PC 0.56)은 HUD가 준 사각형에서 매번 계산한다(휴대폰 960 × 432 dp: 중심 (0.5, 0.602), 0.65, 0.537 — Contextual HUD Rule 1d). T·F 시점은 시프트 없음 — 자동 전환과 복귀
    보간은 시프트도 함께 보간한다. 원근 원거리 클리핑 `CAM_FAR_CLIP` 2,000 m.
17. **시점 사용 이벤트(Tutorial).** 사용자 입력(시점 키·버튼·회전으로 F)으로 `Manual(mode)`에 들어갈 때마다 `CameraViewUsed(mode)`를
    낸다. 자동 시점·복귀·S0은 내지 않는다. Tutorial 2단계는 한 시도의 조준 중 서로 다른 mode 수를 센다(Tutorial).
18. **관전과 특수 매치.** 탈락 후(Input `Spectate`) T 시점은 비활성(버튼 회색)이고 O로 시작한다; S1은 생기지 않으며 다른 자동 설정은
    그대로다. CPU만의 로컬 매치에서는 S2가 생기지 않는다. 키보드만으로도 회전(Q/E)·줌(+/−)을 할 수 있다(Input Rule 4).

### States and Transitions (상태와 전이)

| 상태 | 이벤트 | 다음 |
|---|---|---|
| `Manual(mode)` | 시점 키·버튼·회전·자유 이동 | `Manual(새 mode)`(`CameraViewUsed`) |
| `Manual(mode)` / `Returning` | `FlightPlaybackStart`(상황 결정은 `FlightReceived`, 동작 ≠ 시점 유지) | `Auto(situation)` — Rule 6b 시점에 자세 |
| `Manual(mode)` | `FlightPlaybackStart`(동작 = 시점 유지) | `Manual(mode)` 그대로 |
| `Manual(T)` / `Auto` / `Returning` | 내 탱크 탈락(관전 진입) | T는 O로 바뀜(Rule 18); 자동은 그대로 |
| `Auto(s)` | 줌·조준 입력·탭 | `Auto(s)`(줌만 반영) |
| `Auto(s)` | 시점 키·회전·자유 이동(Rule 10) | `Overridden(mode)`(`CameraViewUsed`) |
| `Overridden(mode)` | 시점 키·회전·자유 이동 | `Overridden(새 mode)`(`CameraViewUsed`) |
| `Auto(s)` | 위성 표식 착탄 | `Auto(s)` 위성 단계(Rule 6a) |
| `Auto(s)` / `Overridden(mode)` / `Manual` | `FlightPlaybackStart`(재생 큐의 다음 비행, Rule 11c) | 그 비행의 상황(지금 자세에서, 복귀 없음; `Overridden`이면 `Manual(mode)`로 간주) |
| `Auto(s)` | `FlightPresentationEnded`(큐 빔) | `Returning` |
| `Overridden(mode)` | `FlightPresentationEnded` | `Manual(mode)` |
| `Returning` | `CAM_BLEND`(움직임 줄이기면 `CAM_FADE_MS`) 지남 | `Manual(비행 전 mode)`(그 mode가 T이고 내 탱크가 탈락했으면 O) |
| `Returning` | 사용자 시점 입력 | `Manual(새 mode)` |
| 모든 상태 | `MyTurnStart`(Rule 11) | S0 동작으로 한 번 이동(`CAM_BLEND`); 복귀 중이면 끊음 |

**공통 규칙:** 어떤 전이든 다음 동작이 "시점 유지"인데 지금 자세가 자동 자세(Follow·Defense·Satellite)면 그 자리의 `Manual(F)`가 된다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Input | 시점·줌·회전·이동 동작(키, 마우스, Q/E·+/−, 한 손가락 회전(문턱)·핀치·두 손가락 이동), Tab 표적 순환 |
| Aiming | 탱크 시점이 포신 방위를 따라감(미리 준비 포함), 가이드 선 표시 |
| Tank Movement | `ICameraView.YawDeg`로 이동 방향의 "앞"(Y 시점은 화면 위) |
| Defense Timing Judgement | S1 결정(판정 대상), `judgeOpenAt`/`judgeCloseAt`/PreRoll, 재생 시계, 컷인 시점, 버튼 주변 터치 |
| Ballistics / 비행 타임라인 | 탄 위치·선두 탄(Rule 17)·장외 tick(Rule 9)·`lastEventTick`(Rule 14) |
| Character & Weapon Archetypes | 위성 레이저 지점·`strikeTick`(F3) |
| Special Gauge | 필살기 컷인(재생 tick 0 전) |
| Damage, Health & Elimination | 낙하·장외 탱크(Rule 8) |
| Hit Feel & VFX | 흔들림·확대 요청, 시간 늘림, 장외 추적(Rule 15) |
| Destructible Terrain | 화면에 보이는 지형(충돌) |
| Arena & Level | 카메라 기본값(전체 시점 범위) |
| Settings & Accessibility | 카메라 탭, 움직임 줄이기(Rule 9), 흔들림 비율, 저장 |
| Contextual HUD | 시점 버튼 상태, 안전 프레임, 착탄 방향 화살표, 바람 다이얼 회전 |
| Practice Mode | 표적 사격 연속 재생, `FlightPresentationEnded` |
| Tutorial | `CameraViewUsed`(2단계) |
| Audio | 청자 자세 |
| Information Visibility | 보여 주는 정보는 `ViewFor`뿐 |

## Formulas (공식)

모든 카메라 계산은 연출용 float32이다(결정론 대상 아님). 평활은 dt 기반 지수 감쇠 `k = 1 − exp(−dt / τ)`로 프레임률과 무관하게 한다.

### F1 — follow_camera

`target` = 선두 탄 위치(끝나면 비행 중인 탄들의 중심), `dir` = target 수평 속도의 단위 벡터 — 크기가 `MIN_DIR_SPEED` 1 m/s 미만이면
직전 `dir`(tick 0이면 쏜 탱크의 포신 방위). `dir`의 회전은 `FOLLOW_YAW_RATE` 180°/s로 제한한다.
`pos = target − dir × 18 × zoom × spreadMul + (0, 7 × zoom × spreadMul, 0)`, 바라보는 점 = `target + dir × FOLLOW_LOOK_AHEAD`(10 m),
`spreadMul = clamp(1 + spread / 60, 1, 1.5)` (`spread` = 비행 중인 탄들과 target 사이 최대 수평 거리, m). 위치는 τ `FOLLOW_TAU` 0.12 s로 평활.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| target | float32 ×3 (m) | — | 재생(tick 사이 보간) | 따라갈 점 |
| dir | float32 ×2 | 단위 | calculated | 진행 방향(평활·회전 제한) |
| zoom | float32 | 0.5–2 | 사용자(탄 추적 줌) | 추적 줌 |
| spread | float32 (m) | 0– | calculated | 퍼짐 |

평활은 `CAM_SUBSTEP` 240 Hz 고정 하위 스텝으로 돌리고(하위 스텝마다 target을 재생 시각으로 보간), 회전 상한도 하위 스텝마다 적용한다 —
하위 스텝 격자는 `playbackAnchor`부터 1/240초 간격이다. 프레임률이 달라도 같은 재생 시각의 위치가 거의 같다. 보호 구간(Rule 6b) 안에서는 target = 기준 탄(착탄 뒤 기준 착탄 지점)으로 고정하고
`spreadMul`도 `protectFrom` 때 값으로 고정한다.

**Output Range:** 줌 1, 한 발에서 탄 뒤 18 m·위 7 m; 퍼짐 30 m면 ×1.5까지.
**Example:** 탄 (40, 20, 0)이 +X로 진행, 줌 1, 한 발 → 카메라 (22, 27, 0), 바라보는 점 (50, 20, 0). 맞바람에 수평 속도가 0을 지나 뒤집혀도
1 m/s 미만 동안은 직전 방향을 유지하고, 뒤집힌 방향으로는 180°/s로만 돈다(1~2프레임에 반대편으로 튀지 않음).

### F2 — defense_view

`c = (myTank + incoming) / 2`, 바라보는 점 = `c`(렌즈 시프트로 안전 사각형 중심, Rule 16a),
`pos(d) = c + (side × cos(DEF_ELEV) + up × sin(DEF_ELEV)) × d`, `DEF_ELEV` 25°,
`dist = fit × zoom`, `fit` = `myTank`와 `incoming`이 둘 다 안전 사각형 안에 투영되는 가장 작은 `d`(`DEF_MIN_DIST` 25 m – 600 m 이분 탐색
24회; 25 m에서 이미 들어가면 25 m). `zoom` 1–1.5(넓히기만 — 사용자 줌이 맞춤보다 가깝게 만들지 못함).
`side`는 **비행 시작 때 한 번** 정해 비행 내내 고정한다: `side = normalize(cross(up, h))`, `h` = (myTank − 발사 위치)의 수평 성분.
|h| < 1 m이면 그때의 카메라 `Right`. `incoming` = 기준 탄의 현재 위치(발사 전이면 발사 위치, 위성은 표식 착탄 전 표식탄 → 그 뒤 레이저 지점,
착탄 뒤 `judgeCloseAt`까지는 기준 착탄 지점).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| myTank | float32 ×3 | — | 연출 위치 | 내 탱크 중심 |
| incoming | float32 ×3 | — | 재생 | 기준 탄(또는 레이저·착탄 지점) |
| hFOV, vFOV | float32 (°) | vFOV 50 | `CAM_VFOV`, 화면비 | 16:9에서 hFOV 79.3° |
| zoom | float32 | 1–1.5 | 사용자(방어 시점 줌) | 넓히기 배율 |

**보호 구간 고정:** `protectFrom`에 점 집합 = {내 탱크} ∪ {`protectFrom`부터 기준 착탄까지 기준 탄의 타임라인 위치(tick마다)} ∪ {기준 착탄 지점}으로
`c` = 그 집합의 경계 상자 중심, `fit` = 집합 전체가 안전 사각형 안에 드는 최소 거리를 한 번 구해 `judgeCloseAt`까지 고정한다(`side`는 그대로).
보호 구간 밖(S1 아닌 상황의 방어 시점, 보호 전)에서는 매 하위 스텝 두 점(`myTank`, `incoming`)으로 다시 맞춘다. 600 m에서도 들어가지 않으면
600 m에 고정하고 Rule 12 화살표를 띄운다.

**Output Range:** 두 점(또는 고정 점 집합)이 안전 사각형 안에 들어오는 최소 거리(25–600 m). 탄이 탱크 바로 위에 있어도 성립한다.
**Example (16:9, 줌 1):** 내 탱크 (0, 0, 0), 기준 탄 (60, 0, 0)이 +X 쪽에서 다가옴(발사 위치 +X) → `side` (0, 0, 1), dist 45.2 m →
카메라 (30, 19.1, 41.0), 바라보는 점 (30, 0, 0). 탄 (51, 36.5, 0) → 71.1 m. 탄이 탱크 바로 위 60 m → 116.8 m, 150 m → 292.0 m.
4:3에서 수평 60 m → 60.3 m, 21:9 → 34.5 m.

### F3 — overview_fit

`zoomFit` = 살아 있는 모든 탱크가 안전 사각형 안에 투영되는 가장 작은 줌(0.6–3.5, 이분 탐색 24회; 카메라 = 수평 경계 상자 중심(높이 = 탱크 높이 평균) + (위 125, 뒤 135) × 줌).
탱크가 하나면 0.6. 탈락·이동 뒤 O로 들어갈 때 다시 계산한다(사용자가 그 매치에서 O 줌을 바꿨으면 그 값).

**Output Range:** 0.6–3.5. 경기장 최대 범위(256 m, Arena Rule 1)에서 내 탱크가 모서리일 때 약 3.3(세로 — 화면 깊이 방향이 한계).
**Example:** 탱크가 한 점이면 0.6; 퍼질수록 커진다. 8대가 경기장 네 모서리 근처면 16:9·4:3·21:9 모두 약 2.36(세로가 한계).

### F4 — satellite_phase

`target` = 레이저 지점들의 중심, 반지름 `rs` = 지점들 사이 최대 거리 / 2 + 빔 반경 + `SAT_PAD` 6 m, 바라보는 점 = `target`.
`pos = target + (−dirShot × cos(SAT_PITCH) + up × sin(SAT_PITCH)) × max(SAT_DIST 40, rs / sin(min(aH, aV))) × zoom`, `SAT_PITCH` 40°,
`aH = atan(tan(hFOV/2) × SAFE_W)`, `aV = atan(tan(vFOV/2) × SAFE_H)`(안전 사각형의 반폭·반높이 비율, Rule 16a — PC 0.8, 0.56), `dirShot` = 쏜 탱크 → target
수평 단위 벡터(길이 1 m 미만이면 그때 카메라 `Forward`의 수평 성분). 유지: `strikeTick` 재생 + `HOLD_IMPACT`(0.6초).

**Output Range:** 레이저 하나면 거리 40 m, 프리즘 3발처럼 퍼지면 모든 지점이 안전 사각형 안.
**Example:** 레이저 하나(빔 3.5 m), 16:9 → rs 9.5 → 9.5 / sin 14.6° = 37.6 → 40 m(최소), 위 25.7 m.

### F5 — axis_fit

축 시점 진입 때와 선택 표적이 바뀔 때(Tab, 표적 탈락):
`zoom = min(3, max(사용자 줌, (spanR + 2 × AXIS_PAD) / (AXIS_HEIGHT × aspect × SAFE_W), (spanU + 2 × AXIS_PAD) / (AXIS_HEIGHT × SAFE_H)))`,
`spanR`·`spanU` = 내 탱크와 선택 표적의 화면 오른쪽·위 축 방향 거리(m), `AXIS_PAD` 20 m. 넓히기만 하고, 넓힌 값은 줌 기억(Rule 5)에 저장하지 않는다.

**Example:** 16:9 Z 시점, 내 탱크–표적 X 거리 200 m, 높이 차 10 m → (240) / (140 × 1.778 × 0.8 = 199.1) = 1.205 → 줌 1.21.

## Edge Cases (예외 상황)

- **여러 발이 서로 다른 방향으로 흩어짐**: 선두 탄을 따라가며 `spreadMul`로 최대 ×1.5까지 넓힌다. 선두 탄이 끝나면 남은 탄들의 중심(평활).
- **탄이 경계 밖으로 나감**: 장외 기록 tick까지 계속 따라간다(돌아올 수 있음). 끝나면 "장외" 표식 0.4초 뒤 다음 탄 또는 복귀.
- **한 비행이 나와 다른 사람을 모두 맞힘**: S1(나를 향한 탄).
- **판정 창이 tick 0에 열림(짧은 비행)**: `Open.PreRoll`의 멈춘 화면에서 이미 S1 자세(Rule 6b).
- **필살기 컷인**: 컷인 동안 카메라는 오버레이 밑에서 그 비행의 자동 자세를 잡는다. 컷인을 끈 기기는 tick 0에 바로 그 자세(Rule 6b).
- **위성 레이저가 나를 향함**: S1 — 판정 창은 표식 착탄 전에 열리므로(`SAT_BEAM_DELAY_TICKS` 60이면 0.2초 전) 위성 단계 구도로 바꾸지 않고, 방어 시점의 `incoming`이 표식탄 → 레이저 지점으로 이어진다(연속 추적, 전환 아님).
- **위성 표식이 장외로 끝남**: 레이저가 없으므로 위성 단계 없이 착탄 처리.
- **판정 창이 열린 동안 방어 버튼 근처를 스침(모바일)**: 무시(Rule 10a). 버튼 밖 먼 곳 드래그는 수동 조작이 되지만 판정에는 영향이 없다.
- **연습 매치**: 내 사격 직후 표적 사격이 이어지면 재생 큐에 따라 내 비행 연출이 끝난 뒤 복귀 없이 표적 사격의 자동 시점(나를 맞히면 S1, 아니면 S4). S0은 표적 사격 연출 뒤.
- **듀얼 샷 사이·`spawnDelay` 대기**: 날아가는 탄이 없으면 마지막 terminal 지점에 머물다가 다음 탄을 따라간다.
- **탈락 후**: 관전 — T 비활성, O로 시작, S1 없음(Rule 18).
- **충전 중 시점 키**: 시점은 바뀐다(조준 값은 잠김이지만 카메라는 자유 — Input `Camera` 컨텍스트 항상 켜짐).
- **축 시점에서 탱크가 겹쳐 보임**: 직교라 겹칠 수 있다 — 다른 축으로 바꿔 확인(의도된 교차 검증). 지형 뒤에 있어도 외곽선으로 보인다(Rule 3a).
- **설정을 매치 중 변경**: 다음 상황 결정부터(지금 비행은 정해진 상황 유지).
- **복귀 중 내 턴 시작**: S0으로 한 번만 이동(복귀를 끊음).

## Dependencies (의존성)

**상위 (Upstream):** Input, Aiming, Defense Timing Judgement, Ballistics(타임라인), Character & Weapon Archetypes(위성), Information Visibility.

**하위 (Downstream):** Tank Movement(방향 기준), Contextual HUD(시점 버튼·화살표·바람 다이얼), Hit Feel & VFX(흔들림 적용), Audio(청자), Tutorial(2단계 `CameraViewUsed`), Practice Mode(`FlightPresentationEnded`), Settings(카메라 탭).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-24 반영):**
- Input Rule 4 — 회전 Q/E, 줌 +/−, 표적 순환 Tab; Rule 8 — 한 손가락 회전 문턱 10 dp, 판정 창 중 방어 버튼 주변 24 dp 무시.
- Settings & Accessibility Rule 9 — 움직임 줄이기 페이드 150 ms, 판정 창 안에서는 즉시 전환.
- Tutorial — 2단계 판정은 `CameraViewUsed`의 서로 다른 mode 수.
- Practice Mode Rule 15 — "표적 사격 연출이 끝난 뒤" = 그 표적 비행 id의 `FlightPresentationEnded`.
- Hit Feel & VFX Rule 15 — 장외 추적은 Camera Rule 11b.
- Contextual HUD Rule 1 — 안전 사각형 값(`SAFE_X0`–`SAFE_Y1`)을 데이터로 제공, 바람 다이얼은 `YawDeg`.
- Defense Timing Judgement Rule 9 — `playbackAnchor`는 재생 큐 시작(`FlightPlaybackStart`) + 컷인.
- Deterministic Simulation Core Rule 4a — 로컬 턴 시작 연출은 재생 큐가 빈 뒤 시작.
- Settings & Accessibility Rule 4 — 카메라 자동 시점은 다음 상황 결정부터 적용(예외).
- Registry — 카메라 상수(Tuning Knobs의 주요 값).

## Visual/Audio Requirements (시각/청각 요구사항)

- 축 시점에는 거리 눈금 격자(10 m, 50 m마다 숫자)와 축 표시를 겹쳐 그린다. 탱크·탄·가이드는 외곽선으로 지형 위에 보인다(Rule 3a).
- 탄 추적 시 바람 소리·탄 비행음이 카메라(청자) 가까이에서 커진다(Audio).

## UI Requirements (UI 요구사항)

- 시점 버튼 6개(현재 시점 강조, 관전 중 T 회색), 모바일은 위쪽 가운데(Input Rule 7).
- 축 시점의 선택 표적 표식(탭하면 다음 표적).
- 설정 > 카메라 자동 시점: S0–S5 각 줄에 선택 상자 + "모두 기본값".
- 착탄 방향 화살표(Rule 12).

## Game Feel (게임 감각)

- 시점 키 전환은 즉시, 자동 연출은 부드럽게. 탄 추적은 탄보다 살짝 늦게 따라가 속도감을 준다(`FOLLOW_TAU`).
- 나를 향한 탄에서는 화면이 고요해야 한다 — 방어 시점은 판정 창 동안 자세가 고정되고, 탄만 다가온다(Rule 6b, F2).

## Cross-References (상호 참조)

- `design/gdd/input.md` — Rules 2, 4, 6, 7, 8
- `design/gdd/aiming.md` — Rules 1–3, 12, 15(미리 준비), 가이드
- `design/gdd/defense-timing-judgement.md` — Rules 1–2, 2a, 9, 9a, 10, 11a, 11b, 13, UI 요구사항
- `design/gdd/ballistics.md` — Rules 9, 14, 17
- `design/gdd/character-weapon-archetypes.md` — 위성 레이저(F3)
- `design/gdd/special-gauge.md` — 컷인
- `design/gdd/damage-health-elimination.md` — Rule 8
- `design/gdd/hit-feel-vfx.md` — Rules 6–8, 14, 15, 18
- `design/gdd/settings-accessibility.md` — Rules 2, 5, 6–7, 9
- `design/gdd/contextual-hud.md` — 시점 버튼, 바람 다이얼, 안전 프레임
- `design/gdd/tank-movement.md` — Rule 2
- `design/gdd/practice-mode.md` — Rule 15
- `design/gdd/tutorial.md` — 2단계
- `design/gdd/information-visibility.md` — Rule 3
- `design/gdd/arena-level.md` — 카메라 기본값
- `design/gdd/menus-local-lobby.md` — Rule 12(세로 화면)
- `design/gdd/game-concept.md` — 다중 카메라

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `TANK_BACK` / `TANK_UP` / `TANK_LOOK` | 13 / 9 / 45 m | ±50% | feel | 탱크 시점 구도 |
| `OVERVIEW_UP` / `OVERVIEW_BACK` | 125 / 135 m | ±30% | feel | 전체 시점 |
| `CAM_FAR_CLIP` | 2,000 m | 1,000–3,000 | gate | 원근 원거리 클리핑 |
| `AXIS_HEIGHT` | 140 m | 100–200 | feel | 축 시점 화면 높이(줌 1) |
| `CAM_VFOV` | 50° | 40–65° | feel | 원근 세로 화각 |
| `FOLLOW_BACK` / `FOLLOW_UP` | 18 / 7 m | ±50% | feel | 탄 추적 거리 |
| `FOLLOW_TAU` / `FOLLOW_YAW_RATE` / `MIN_DIR_SPEED` / `FOLLOW_LOOK_AHEAD` | 0.12 s / 180°/s / 1 m/s / 10 m | 0.05–0.3 / 90–360 / 0.5–3 / 0–20 | feel | 추적 부드러움·멀미 |
| `DEF_MIN_DIST` / `DEF_ELEV` | 25 m / 25° | 15–40 / 15–40° | feel | 방어 시점 |
| `SAT_DIST` / `SAT_PITCH` | 40 m / 40° | 25–80 / 25–60° | feel | 위성 단계 |
| `HOLD_IMPACT` / `HOLD_OOB` / `HOLD_TANK_FALL` | 0.6 / 0.4 / 1.0 s | 0.3–1.0 / 0.2–0.8 / 0.5–1.5 | feel | 유지 시간(시뮬레이션 영향 없음) |
| `CAM_BLEND` | 0.3 s | 0.15–0.5 | feel | 자동 전환·복귀 보간 |
| `CAM_FADE_MS` | 150 ms | 100–300 | feel | 움직임 줄이기 페이드 |
| `ROTATE_THRESHOLD_DP` / `DEFENSE_DEADZONE_DP` | 10 / 24 dp | 6–16 / 16–32 | gate | 터치 오조작 방지(Input 소유) |
| `TERRAIN_CLEARANCE` | 1.5 m | 1–3 | gate | 카메라 지형 충돌(화면 지형 `displayHeights` 기준 — Destructible Terrain Rule 11) |
| 줌 범위 | T 0.2–4 · O 0.6–3.5 · X/Y/Z 0.25–3 · F 5–400 m · 추적 0.5–2 · 방어 1–1.5 | — | — | 시점별 |
| `FOLLOW_YAW_RATE_RM` | 90°/s | 45–180 | feel | 움직임 줄이기의 추적 회전 상한 |
| spread 기준 / 상한 | 60 m / ×1.5 | 30–120 / 1.2–2 | feel | 여러 발 줌아웃 |
| `AXIS_PAD` / `SAT_PAD` | 20 m / 6 m | 10–40 / 3–12 | gate | 축 시점·위성 여백 |
| `SAFE_X0`–`SAFE_X1` / `SAFE_Y0`–`SAFE_Y1` | 0.10–0.90 / 0.30–0.86 | 고정(HUD 편집 제약이 지킴 — Contextual HUD Rule 1b) | gate | 안전 사각형(Contextual HUD가 데이터로 줌) |
| `CAM_SUBSTEP` | 240 Hz | 120–480 | gate | 평활 하위 스텝 |
| 자유 시점 pitch | −11°–86° | — | gate | 회전 제한 |
| 축 격자 | 10 m(숫자 50 m) | — | feel | 읽기 보조 |

## Acceptance Criteria (인수 기준)

테스트는 카메라 단위 테스트(가짜 타임라인·가짜 판정 상태·고정 화면비 16:9 / 19.5:9 / 4:3)와 플레이 모드 테스트로 한다.
"화면 안" = Rule 16a의 안전 사각형 투영 검사(렌더된 프레임마다).

**Rules 1–5**
- **GIVEN** 조준 중 X 키, **THEN** 입력 이벤트 뒤 첫 렌더 프레임에 X 축 직교 시점이고, 화면 오른쪽이 +Z, 위가 +Y다. Z 시점은 오른쪽 +X, Y 시점은 오른쪽 +X·위 +Z.
- **GIVEN** 탱크 시점 줌 2, 전체 시점으로 갔다가 돌아옴, **THEN** 탱크 시점 줌 2 유지. **GIVEN** 탄 추적 중 휠 줌, **THEN** 자동 유지, 다음 탄 추적도 그 줌.
- **GIVEN** 탱크 시점에서 한 손가락 12 dp 드래그(모바일) 또는 오른쪽 드래그·Q/E(PC), **THEN** 그 화면에서 자유 시점으로 회전; 8 dp 드래그는 회전 없음.
- **GIVEN** 16:9 / 4:3 / 21:9, 탱크 8대가 ±128 m 네 모서리에 있고 내 탱크도 한 모서리, O 진입, **THEN** 모든 탱크가 안전 사각형 안이고 줌 ≤ 3.5; 탱크 하나면 0.6.
- **GIVEN** Z 시점, 내 탱크와 표적 사이에 MVP 중앙 능선(마루 46 m — Arena Rule 10), **THEN** 두 탱크·탄·가이드가 외곽선과 함께 보인다. **GIVEN** Tab, **THEN** 중심이 내 탱크와 다음 살아 있는 적의 중간으로 바뀌고, 그 적이 200 m 떨어져 있으면 줌이 1.21로 넓어져 둘 다 안전 사각형 안이다(F5).
- **GIVEN** 자유 시점 pitch 입력 −20° / 90°, **THEN** −11° / 86°로 제한; 카메라 높이는 보이는 지형 + 1.5 m 이상.

**Rules 6–9 — 자동 시점**
- **GIVEN** 기본 설정, **WHEN** 적이 나를 쏨, **THEN** 방어 시점; **WHEN** 내가 쏨·아군이 쏨·적이 아군을 쏨, **THEN** 탄 추적.
- **GIVEN** 적이 쏜 탄이 처음에는 아군 쪽으로 가다가 토네이도로 꺾여 나를 맞히는 타임라인, **THEN** `FlightReceived` 때 S1로 정해지고 비행 내내 S1이다(비행 중 상황 전환 없음).
- **GIVEN** S1 방어 시점, 줌 1 또는 1.5, 기준 착탄까지 2.5초, **THEN** `protectFrom`부터 `judgeCloseAt`까지 카메라 자세(위치·회전, 흔들림 제외)가 바뀌지 않고, 렌더된 모든 프레임에서 내 탱크와 기준 탄(착탄 뒤는 착탄 지점)이 안전 사각형 안이며, 시점 전환·보간·페이드·유지 연출 시작이 없다. **GIVEN** S1 탄 추적, 트리플 애로우, **THEN** 보호 구간 동안 추적 대상은 기준 탄 → 기준 착탄 지점이고 `spreadMul`이 바뀌지 않는다. **GIVEN** 보정 −100 ms로 `judgeCloseAt`이 착탄 + 220 ms이고 그 착탄에 탱크가 장외로 밀림, **THEN** 탱크 추적은 `judgeCloseAt`에 시작한다.
- **GIVEN** Tutorial 4단계(`TRACK_DISPLAY_SCALE` 1.5), 기준 착탄까지 2.0초, **THEN** 보간 없이 tick 0에 방어 시점 자세(문턱 1.8 + 0.3 = 2.1초).
- **GIVEN** 기준 착탄까지 400 ms(`preRollMs` 300), **THEN** 멈춘 tick 0 화면이 이미 방어 시점 자세다. **GIVEN** 필살기 컷인 600 ms, **THEN** 컷인이 끝나는 프레임에 이미 그 자세다. **GIVEN** 기준 착탄 1.3초(컷인·PreRoll 없음), **THEN** tick 0에 보간 없이 그 자세.
- **GIVEN** 16:9, 내 탱크 (0,0,0)·기준 탄 (60,0,0)·발사 위치 +X, **THEN** 방어 시점 거리 45.2 m ± 0.5, 카메라 (30, 19.1, 41.0) ± 0.5. **GIVEN** 탄이 내 탱크 바로 위 60 m / 150 m에서 수직으로 떨어짐, **THEN** 둘 다 안전 사각형 안(거리 116.8 / 292.0 m ± 1).
- **GIVEN** 내가 쏜 위성(레이저 하나), **THEN** 표식 착탄 뒤 `CAM_BLEND`로 위성 단계 구도(F4, 거리 40 m)에 들어가 `strikeTick` + 0.6초까지 레이저 지점이 안전 사각형 안. **GIVEN** 프리즘 3발, **THEN** 마지막 표식 착탄 뒤 들어가고 세 지점 모두 안. **GIVEN** 표식이 장외, **THEN** 위성 단계 없음. **GIVEN** 위성 레이저가 나를 향함(S1, 탄 추적 설정), **THEN** 표식 착탄부터 `strikeTick`까지 카메라는 레이저 지점에 머물고 구도 전환이 없다.
- **GIVEN** 설정에서 S4를 "시점 유지", **WHEN** 적이 내 아군을 쏨, **THEN** 카메라가 움직이지 않는다; 같은 적이 나를 쏘면 S1(방어 시점)이 적용된다.
- **GIVEN** 설정 변경 후 새로고침, **THEN** 설정 유지. **GIVEN** 저장소 막힘, **THEN** 기본값 + 경고 한 줄(Settings Rule 5a).

**Rules 10–12**
- **GIVEN** 자동 추적 중 사용자가 Y 키, **THEN** 그 비행 동안 Y 시점, 비행 후 복귀 없이 `Manual(Y)`. **GIVEN** 자동 중 회전, **THEN** `Overridden(F)` → 비행 후 `Manual(F)`.
- **GIVEN** 미리 준비 중 A/D 조준 입력이 자동 추적 중에 들어옴, **THEN** 자동 유지, 복귀한 탱크 시점은 지금 포신 방위.
- **GIVEN** 판정 창이 열린 동안 방어 버튼 **경계에서** 15 dp 떨어진 곳에서 시작한 드래그, **THEN** 카메라 변화 없음, 판정 입력도 아님, 자동 유지. 30 dp 떨어진 곳 드래그는 수동 조작(`Overridden(F)`).
- **GIVEN** 연습에서 내 사격 직후 표적 사격이 예정됨, **THEN** 표적 사격의 컷인·재생은 내 비행의 `FlightPresentationEnded` 뒤에 시작하고(겹치지 않음), 카메라는 복귀 없이 표적 사격의 자동 시점으로 간 뒤, 표적 비행의 `FlightPresentationEnded` 뒤에 S0으로 한 번 간다. `FlightPresentationEnded`는 두 비행에 각각 한 번씩 나온다.
- **GIVEN** 같은 비행을 카메라 설정 "시점 유지"와 "탄 추적"으로 재생, **THEN** `FlightPresentationEnded` 시각이 같다.
- **GIVEN** 로컬 1:1, 비행 끝 다음이 내 턴, **THEN** 턴 시작 연출은 `FlightPresentationEnded` 뒤에 시작하고, 카메라는 S0 시점으로 한 번만 이동한다(복귀 → S0 두 번 이동 없음).
- **GIVEN** 적 탄에 내 탱크가 장외로 밀림(로컬), **THEN** `lastEventTick` 뒤 1.0초 내 탱크를 따라가고, 로컬 정산은 그보다 먼저 일어날 수 있다(늦어지지 않음).
- **GIVEN** 다연발 12발이 퍼짐 30 m 이상, **THEN** 추적 거리 ×1.5. **GIVEN** 선두 탄이 장외로 끝남, **THEN** 장외 tick까지 따라간 뒤 "장외" 표식 0.4초. **GIVEN** 탄이 구멍으로 떨어짐, **THEN** 표식 없이 KILL_Y까지.
- **GIVEN** 맞바람으로 수평 속도가 +0.15 → −0.15 m/s로 2 tick에 뒤집힘, **THEN** 카메라 위치가 한 프레임에 2 m 넘게 바뀌지 않는다.
- **GIVEN** 충전 중 X 키, **THEN** 시점은 바뀌고 조준 값은 잠긴 그대로.
- **GIVEN** S1 "시점 유지"이고 착탄 지점이 안전 영역 밖, **THEN** 착탄 방향 화살표가 보인다; 안이면 없다.

**Rules 13–18**
- **GIVEN** 기준 기기(성능 ADR; 확정 전까지는 개발자 노트북 + 최신 Chrome + Web Release IL2CPP 빌드, 모바일은 ADR 뒤), CPU 솔버가 돌지 않을 때, 셰이더 예열 뒤, 4:4·탄 12발 장면에서 시점 키 100회, **THEN** 전환 프레임 p99 ≤ 16.67 ms, 최대 ≤ 33 ms; 카메라 업데이트 ≤ 0.3 ms/프레임, 프레임당 GC 할당 0; 축 시점 외곽선 패스의 추가 draw call ≤ 탱크·탄 수 + 2.
- **GIVEN** 같은 타임라인(탄 속도 최대 90 m/s)을 30·60·120 fps로 재생, **THEN** 같은 재생 시각의 탄 추적 카메라 위치 차이 ≤ 0.05 m; 50·144 fps는 ≤ 0.5 m(하위 스텝 격자는 `playbackAnchor` 기준, F1).
- **GIVEN** 원근 → 직교 자동 전환, **THEN** 보간 없이 즉시. **GIVEN** 자동 전환, **THEN** 0.3초 보간; 움직임 줄이기 켬 → 150 ms 페이드(복귀도), 보호 구간 안이면 즉시.
- **GIVEN** 축 시점, **WHEN** 착탄 흔들림 요청, **THEN** 직교 카메라는 흔들리지 않는다.
- **GIVEN** 정산이 크레이터 공개보다 먼저 옴(로컬), **THEN** 카메라 충돌은 아직 공개되지 않은 크레이터를 쓰지 않는다.
- **GIVEN** 코드 검사, **THEN** 카메라 어셈블리는 `MatchState`를 쓰지 않고 네트워크 메시지를 보내지 않는다.
- **GIVEN** 휴대폰 960 × 432 dp(노치 없음), HUD 사각형 (0.175, 0.825, 0.333, 0.870), Z 시점, X 거리 200 m, 높이 차 10 m, **THEN** `SAFE_W` 0.65, `SAFE_H` 0.537, 줌 = 240 / (140 × aspect 2.222 × 0.65) = 1.19, 바라보는 점은 정규 좌표 (0.5, 0.602).
- **GIVEN** Tutorial 2단계 조준 중 X 키 → Y 버튼, **THEN** `CameraViewUsed(X)`, `CameraViewUsed(Y)`; 자동 추적·복귀·S0 전환은 이벤트를 내지 않는다.
- **GIVEN** 탈락 후 관전, **THEN** T 버튼 비활성, O로 시작, S1 없음. **GIVEN** `Manual(T)`에서 비행 중 내 탱크가 탈락, **THEN** 비행 뒤 O.
- **GIVEN** 카메라 앞이 +Z를 향함, **THEN** `YawDeg` 90; Y 시점이면 화면 위쪽(+Z) 기준 90.

## Open Questions (미해결 질문)

- **온라인 재생 큐와 판정 마감** — 온라인에서 앞 비행 연출 때문에 다음 비행 재생이 늦어지면 마감(`fireProcessedAt` 기준) 여유가 줄어든다. Network Turn Sync(Alpha)에서 큐 대기 상한 또는 마감 보정을 정한다.

- **축 시점 앞쪽 지형 자르기** — 외곽선으로 부족하면 Alpha에서 클립 평면·단면 표시(웹·모바일 셰이더 비용 확인).
- **자동 추적 멀미** — 플레이테스트로 `FOLLOW_TAU`·회전 상한 조정. 화각(FOV) 설정은 Alpha에서 검토(설정 화면 과밀 방지).
- **관전(탈락 후) 전용 시점** — 아군 탱크 시점 순환 등, Vertical Slice에서.
