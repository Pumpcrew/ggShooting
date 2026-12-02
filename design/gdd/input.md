# 입력 (Input)

> **상태 (Status)**: In Review (first review 2026-12-01: NEEDS REVISION — revised 2026-12-01, reduced-scope check pending)
> **작성 (Author)**: user + Claude (ux-designer, unity-specialist, gameplay-programmer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-12-01
> **최종 검증 (Last Verified)**: 2026-12-01
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 4 (Readable Chaos)

## Summary (요약)

키보드·마우스와 터치 입력을 게임 **동작(Action)** 으로 바꾸는 계층이다. 입력은 시뮬레이션을 직접 바꾸지 않고 코어 **명령**(`MoveInput`, `Fire`, `UseItem`, `SkipTurn` — 코어 Rule 4),
판정 기기의 **방어 입력 메시지**(`DefenseInput` → 권위가 `DefenseResults`를 만든다 — DTJ Rule 12), **연출 신호**(포신 방향, 카메라)만 만든다.
상황(컨텍스트)에 따라 같은 키가 다른 뜻을 가지며, 특히 **Space는 내 턴에는 충전·발사, 상대 턴과 방어 전용 상황에는 방어**다. Unity Input System으로 구현하고, 웹의 판정 입력은 jslib 경로로 받는다(Rule 11).

> **빠른 참조** — 계층: `Foundation` · 우선순위: `MVP` · 핵심 의존: 없음(엔진 입력만)

## Overview (개요)

VECTOR DUEL은 웹 우선(PC 브라우저와 모바일 브라우저)으로 출시하고 이후 PC로 간다. 그래서 처음부터 **키보드·마우스**와 **터치(가로 화면 고정)** 를 같은 품질로 지원한다.
조준·이동·방어는 실력이 드러나는 입력이라 지연과 오입력이 적어야 하고, 방어 판정은 입력 시각을 ms 단위로 정확히 재야 한다. 이 GDD는 입력 컨텍스트와 전이, 동작 ID와 기본 키,
반복·미세 조작, 터치 제스처, 입력 시각 측정, 재배치(리바인딩), 포커스 처리를 정한다. 각 동작의 의미(충전 규칙 등)는 해당 GDD가, **터치 버튼의 화면 배치는 Contextual HUD**가 소유한다.

## Player Fantasy (플레이어 판타지)

"손이 생각을 따라온다." 키를 누르면 같은 프레임에 포신이 움직이고, 길게 누르면 빠르게, Shift로 정밀하게. 날아오는 탄을 막는 순간의 누름은 프레임이 아니라 내 손가락이 닿은 그 시각으로 잰다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구조**

1. **입력 → 동작 → 명령/신호.** 입력 계층은 기기 입력을 동작으로 바꾸고, 동작은 현재 컨텍스트의 소유 시스템(Aiming, Tank Movement, Defense, Camera, Menus)이 해석한다.
   입력 계층은 `MatchState`를 읽거나 쓰지 않는다(코어 Rule 1). 컨텍스트 전이는 코어·연출 이벤트를 구독해서만 일어난다(Rule 2a).
2. **컨텍스트(Action Map).** 한 번에 하나의 게임 컨텍스트가 켜진다. `Camera`는 `Menu`를 뺀 모든 컨텍스트와 함께 켜진다. `Global`(메뉴 열기)은 항상 켜진다.

   | 컨텍스트 | 켜지는 때 | 받는 동작 |
   |---|---|---|
   | `OwnTurn` | 내 턴의 `Aiming`·`Moving`(Aiming 상태표) | 이동, 각도·방위, 무기 선택, 아이템(Aiming Rule 3a), 충전 시작, 턴 넘기기 |
   | `Charging` | 충전 중(Aiming `Charging`) | 충전 유지·떼기(토글 충전은 두 번째 누름), 충전 취소 — 각도·방위·무기·아이템·이동은 무시(Aiming Rule 5) |
   | `OwnFlight` | 내 `Fire` 전송(Aiming `Submitted`)부터 그 비행 연출 종료(`FlightPresentationEnded`)까지(거부면 끝) | 없음(카메라만) |
   | `DefenseOnly` | 내 턴인데 표적 사격이 예정되었거나 진행 중일 때(Practice Mode Rule 15 — 예정 순간부터 그 표적 비행의 `FlightPresentationEnded`까지) | 방어(판정 창이 열렸을 때만) |
   | `ActionBlocked` | 튜토리얼이 행동 입력을 막는 동안(Tutorial Rule 5 단계 4) | 방어(판정 창이 열렸을 때만) |
   | `OtherTurn` | 다른 참가자의 턴(Aiming `PreAim`) | 미리 준비(각도·방위·무기 — Aiming Rule 15), 방어(판정 창이 열렸을 때만) |
   | `Waiting` | 내 `Fire`를 보낸 뒤 다음 턴 시작 연출까지(내 비행 연출이 끝난 뒤의 틈 포함) | 없음(카메라만) |
   | `Spectate` | 내 탱크 탈락 후 | 없음(카메라만) |
   | `Menu` | 메뉴·일시정지·설정·결과 화면(온라인 설정 창 포함 — 턴은 계속 흐름, Settings Rule 5c) | UI 탐색 |
   | `Camera` | `Menu` 밖 항상 | 시점 전환, 표적 순환, 줌, 회전, 자유 이동 |
   | `Global` | 항상 | 메뉴(Esc·M) |

2a. **컨텍스트 결정 (기본 컨텍스트 + 플래그).** 실제 컨텍스트는 매 프레임 아래 순서에서 **처음 참인 것**이다. 이벤트는 기본 컨텍스트나 플래그만 바꾸고, 서로를 덮어쓰지 않는다.

   | 순위 | 조건 | 컨텍스트 |
   |---|---|---|
   | 1 | `menuOpen` — Menus Rule 8의 `PauseReason` 중 `TutorialPanel`을 뺀 것이 하나라도 있거나, 온라인 메뉴·설정 창이 열림 | `Menu` |
   | 2 | 내 탱크 탈락 | `Spectate` |
   | 3 | `tutorialBlock` | `ActionBlocked` |
   | 4 | `targetFirePending` | `DefenseOnly` |
   | 5 | `ownFlightActive` | `OwnFlight` |
   | 6 | 그 밖 | 기본 컨텍스트(`OwnTurn` / `Charging` / `OtherTurn` / `Waiting`) |

   | 이벤트 | 바뀌는 것 |
   |---|---|
   | **연출 기준 턴 시작** — 내 턴: Camera Rule 11의 `MyTurnStart`(연속 턴 포함); 다른 참가자: 같은 기준의 그 참가자 턴 시작 연출(로컬은 재생 큐가 빈 뒤, 온라인은 권위의 턴 시작 — Camera Rule 11) | 기본 = `OwnTurn` / `OtherTurn` |
   | 충전 시작(Aiming Rule 6 조건; 토글 충전은 첫 누름을 **뗀 순간**) | 기본 = `Charging` |
   | 충전 취소(`CancelCharge`), 입력 끊김(Rule 13), `TurnRestart`, `menuOpen`이 켜짐(온라인 포함 — 메뉴를 열면 충전 취소) | 기본이 `Charging`이면 `OwnTurn` |
   | 내 `Fire` 전송(Aiming `Submitted`) | `ownFlightActive` 켬, 기본 = `Waiting` |
   | `Fire` 거부(Aiming `Submitted` → `Aiming`) | `ownFlightActive` 끔, 기본 = `OwnTurn` |
   | `Fire`가 비행 없이 끝남 — 턴이 이미 넘어가 버려짐(`TurnEnded`)·`WrongPhase`(Aiming `Submitted` → `PreAim`) | `ownFlightActive` 끔(기본은 다음 턴 시작 이벤트가 정함) |
   | 내 비행의 `FlightPresentationEnded` | `ownFlightActive` 끔 |
   | `TargetFireScheduled` — 표적 사격 예정 로컬 이벤트(연습 컨트롤러: 내 `Fire`가 Finalize된 직후 — Practice Mode Rule 15; 튜토리얼 스크립트: `PracticeSet(TargetFire)`를 내기로 한 때 — Practice Mode Rule 15a) | `targetFirePending` 켬(기본이 `Charging`이면 `OwnTurn`) |
   | 그 표적 비행의 `FlightPresentationEnded`, 또는 "사격 불가" | `targetFirePending` 끔 |
   | 튜토리얼 행동 차단 시작 / 끝(Tutorial Rule 5 단계 4) | `tutorialBlock` 켬 / 끔 |
   | 내 탱크 탈락 | `ownFlightActive`·`targetFirePending`·`tutorialBlock` 끔 |
   | 매치 종료 | 모든 플래그 끔, `Menu` |

   - 턴 시작 이벤트가 비행 연출 도중에 와도 `ownFlightActive`·`targetFirePending`이 켜져 있는 동안은 그 플래그의 컨텍스트가 이긴다(기본만 미리 바뀜). 그래서 튜토리얼 단계 4의 사격 사이에도 `ActionBlocked`가 유지되고, 설정 창을 닫으면 그동안 바뀐 기본 컨텍스트로 간다.
   - 튜토리얼 안내 패널(`TutorialPanel` — 턴 시계만 정지, Tutorial Rule 4a)은 컨텍스트를 바꾸지 않는다: 그 동안도 방어·시점·메뉴를 받고, 충전은 취소되지 않는다(패널은 충전 중에 열리지 않음). 패널의 "확인"은 UI 클릭·탭으로.
   - 컨텍스트가 바뀌면 Rule 3의 다시 누르기 규칙이 적용된다.

3. **Space 공용 규칙.** `OwnTurn`의 Space(`Fire` 동작) = 충전 시작(누름)·발사(뗌). `OtherTurn`·`DefenseOnly`·`ActionBlocked`의 Space(`Defend` 동작) = 방어(판정 창이 열렸을 때만, 그 외에는 무시).
   방어 입력은 판정 창이 열린 뒤의 누름(`repeat = false`)만 센다(DTJ Rule 9a). **다시 누르기 규칙:** 컨텍스트가 바뀌는 순간 눌려 있던 키·손가락은 새 컨텍스트에서
   **떼었다가 다시 눌러야** 인식한다(동작마다 "무장" 플래그 — 뗌을 본 뒤에만 다음 누름을 받음). 터치 큰 버튼에도 같다.
   **이동 중 Space:** 이동 키를 떼는 프레임의 Space는 `MoveInput(Stop)`을 먼저 보내고 충전, 이동 키를 누르고 있는 동안의 Space는 무시(Aiming Rule 6).
   **토글 충전**(설정 > 조작, Aiming Rule 4): 첫 누름(뗌까지)으로 충전을 시작하고 다음 누름으로 발사한다 — 터치 큰 버튼은 첫 탭으로 시작, 두 번째 탭으로 발사. 방어 입력은 토글과 무관하다.

**동작 ID와 키보드·마우스 기본 배치 (PC·웹)**

4. 동작 ID는 재배치 저장(Rule 6b), 키 안내(HUD Rule 17), 튜토리얼 키 토큰(`{ID}` — Tutorial Rule 4)이 함께 쓰는 정본이다.

   | ID | 동작 | 컨텍스트 | 기본 키 | 재배치 |
   |---|---|---|---|---|
   | `MoveUp` `MoveDown` `MoveLeft` `MoveRight` | 이동(시점 기준) | OwnTurn | ↑ ↓ ← → | 가능 |
   | `AngleUp` `AngleDown` | 각도 +/− (1°) | OwnTurn·OtherTurn | W / S | 가능 |
   | `AzimuthLeft` `AzimuthRight` | 방위 −/+ (1°) | OwnTurn·OtherTurn | A / D | 가능 |
   | `Fine` | 미세 조작 수식키(0.1°) | OwnTurn·OtherTurn | Shift | 가능 |
   | `Weapon1` `Weapon2` `Weapon3` | 주무기·보조무기·필살기 | OwnTurn·OtherTurn | 1 · 2 · 3 | 가능 |
   | `Item1`–`Item5` | 아이템 슬롯 1–5(Aiming Rule 3a) | OwnTurn | 4–8 | 가능 |
   | `Fire` | 충전·발사 | OwnTurn·Charging | Space | 가능 |
   | `Defend` | 방어 | OtherTurn·DefenseOnly·ActionBlocked | Space | 가능 |
   | `CancelCharge` | 충전 취소 | Charging | **Esc + C** (사용자 결정 2026-12-01 — C는 재배치 가능한 보조 키, Esc는 고정) | C만 가능 |
   | `SkipTurn` | 턴 넘기기 | OwnTurn | P | 가능 |
   | `ViewTank` `ViewOverview` `ViewX` `ViewY` `ViewZ` `ViewFree` | 시점 | Camera | T · O · X · Y · Z · F | 가능 |
   | `TargetCycle` | 축 시점 표적 순환(Camera Rule 3) | Camera | Tab | 가능 |
   | `ZoomIn` `ZoomOut` | 줌 | Camera | 휠 · + / − | 가능 |
   | `RotateLeft` `RotateRight` / `RotateDrag` | 회전 | Camera | Q / E · 마우스 오른쪽 드래그 | 가능 |
   | `PanDrag` | 자유 시점 이동 | Camera | 마우스 가운데 드래그 | 가능 |
   | `Menu` | 일시정지 메뉴(로컬) / 설정 창(온라인) | Global | **Esc**(충전 중이 아니면) · **M**(항상 — 사용자 결정 2026-12-01) | 불가 |

   - `Fire`와 `Defend`는 다른 동작이지만 기본 키가 같다(컨텍스트가 겹치지 않음).
   - PC 웹 전체 화면에서 Esc는 브라우저가 먼저 써서 전체 화면을 풀고 `FullscreenExit` 정지가 걸린다(Menus Rule 15) — 이 정지는 충전을 취소한다(Menus Rule 8). 그래서 Esc는 어디서나 "충전 취소 또는 메뉴"로 끝나고, 전체 화면에서도 C·M이 같은 일을 한다.
   - 프로토타입의 Q/E 파워, Enter 발사는 파워 충전식 전환(Aiming)으로 없앴다.
5. **가속 반복 (사용자 결정 2026-11-12).** `AngleUp/Down`·`AzimuthLeft/Right`(그리고 `Fine`과 함께, 모바일 ±0.1° 버튼)는 누를 때 1회(1° — `Fine`이면 0.1°, Aiming Rule 2), 누른 지 300 ms부터 반복하고,
   **누를수록 빨라진다**: 첫 반복 간격 100 ms에서 반복마다 5 ms씩 줄어 최소 25 ms(초당 40회)까지(F1). 반복 시각은 **입력 이벤트 시계**로 정하고, 한 프레임 안에 반복 시각이 여러 개 지났으면 모두 적용한다(30 fps에서도 같은 결과).
   키를 떼면 가속은 처음으로. 각도는 0–89°에서 멈추고(Aiming Rule 2), 방위는 0–359.9°를 넘으면 반대쪽으로 이어진다.

**재배치 (PC·웹)**

6. **설정 진입.** 웹·PC·모바일 화면에는 항상 설정 버튼(톱니바퀴, 오른쪽 위 — 배치는 HUD)을 둔다(사용자 결정 2026-11-12). 매치 중 동작은 Settings Rule 5c.
6a. **키 변경 UI.**
   - 목록: 컨텍스트별(이동·조준·사격·방어·시점·기타)로 동작 이름과 현재 키. 표시는 실제 자판 배열의 글자로(`GetBindingDisplayString` — 바인딩은 물리 키 위치, 표시는 그 자판의 글자).
   - 바꾸기: 동작을 누르면 "새 키를 누르세요" → 다음 키를 지정. Esc는 지정 취소.
   - **충돌 검사 범위:** 그 동작의 컨텍스트 ∪ `Camera` ∪ `Global`에서 이미 쓰는 키면 경고와 함께 "맞바꾸기 / 취소"(저장 시 충돌이 남아 있으면 저장 불가). 컨텍스트가 겹치지 않는 동작끼리(`Fire`와 `Defend`)는 같은 키 허용.
   - **예약 키(지정 불가):** Esc, M(메뉴), 마우스 왼쪽 클릭(UI), Shift+Tab·Alt+Tab, F5, F11, F12, Ctrl/Cmd 조합. (Tab 단독은 `TargetCycle`로 쓰고 브라우저 포커스 이동은 막는다 — Rule 14a.) 지정 시도는 "이 키는 쓸 수 없어요" 한 줄.
   - 초기화: 동작별 "기본값", 전체 "모두 기본값". 저장은 "저장" 버튼(Settings Rule 4 표).
6b. **저장.** `InputActionAsset`의 바인딩 덮어쓰기 JSON(`SaveBindingOverridesAsJson`)을 Settings의 `settings@v1.keyBindings`(계정 범위 — Settings Rule 5a)에 저장하고 시작 때 `LoadBindingOverridesFromJson`으로 불러온다.
    모르는 동작 ID·잘못된 경로는 버린다(그 동작은 기본 키).

**터치 (모바일 웹, 가로 화면 고정)**

7. **터치 동작과 크기.** 터치 버튼의 **배치는 Contextual HUD Rules 1a·1d·11·20이 소유**한다. 입력이 요구하는 것: D-pad(이동, 4방향), 조준 드래그 영역 + ±0.1° 버튼 4개, 큰 버튼(내 턴 = `Fire`, 방어 상황 = `Defend`),
   턴 넘기기·충전 취소(충전 중에만), 무기 1·2·3, 아이템(펼침), 시점 버튼, 설정·일시정지 버튼. 큰 버튼의 터치 사각형은 HUD의 `DefenseButtonRect`.
7a. **조준 드래그 (사용자 결정 2026-12-01).** 조준 드래그 영역에서 시작한 터치는 **손가락을 뗄 때까지 화면 어디로 나가도 조준 드래그로 계속 받는다**(pointer capture — 회전·버튼으로 바뀌지 않음).
    드래그 거리는 터치 시작부터 반올림 없이 누적하고 각도·방위 값으로 바꿀 때만 0.1° 단위로 반올림한다(F2). 위아래 = 각도, 좌우 = 방위.
8. **화면 제스처** (버튼·조준 영역이 아닌 곳): **한 손가락 드래그 = 회전**(사용자 결정 2026-11-12), 두 손가락 벌리기 = 줌, 두 손가락 드래그 = 자유 시점 이동, 축 시점의 표적 표식 **탭**(이동 < 10 dp, 300 ms 안에 뗌) = 표적 순환(Camera Rule 3).
   버튼·조준 영역에서 시작한 터치는 제스처가 아니다(버튼 우선). 한 손가락 회전은 10 dp(`ROTATE_THRESHOLD_DP`)를 **넘게** 움직여야 시작하고, 판정 창이 열린 동안
   큰 버튼 둘레 24 dp(`DEFENSE_DEADZONE_DP`) 안에서 시작한 터치는 무시한다(Camera Rule 10a).
9. **터치 영역과 단위.** 모든 버튼 최소 48 × 48 dp, 주요 버튼(충전·방어) 72 dp, 버튼 사이 간격 8 dp 이상. **dp** = CSS 픽셀(Unity 화면 픽셀 ÷ jslib `devicePixelRatio`) — HUD Rule 1d와 같다.
   웹은 물리 dpi를 알 수 없으므로 감도는 **명목 1 cm = 63 dp**(160 dp/inch)로 정의한다(F2).
9a. **마지막으로 쓴 입력 기기 (2026-12-01, Tutorial 요구).** 키보드·마우스 / 터치 중 마지막으로 누름·클릭·터치 시작이 온 기기를 `lastDevice`로 둔다(마우스 이동·휠만은 세지 않음). 바뀌면 다음 프레임에 이를 구독하는 표시(튜토리얼 안내·키 토큰)가 갱신된다.
10. **진동 (모바일, 사용자 결정 2026-11-12).** 설정 > **진동**(Settings Rule 1 `vibration`):
    - **진동 On/Off**(기본 On). Off면 모든 진동이 꺼진다. On일 때만 항목 선택이 펼쳐진다: 내 캐릭터 피격(켬) / 적 피격(켬) / 아군 피격(끔). 낙하·장외 피해도 피격에 포함.
    - 피격 진동의 길이와 "한 착탄에 하나(나 > 적 > 아군)", 100 ms 안 겹침 규칙은 **Hit Feel Rule 17a가 소유**한다(`feelPct` 기반).
    - 항목 선택 없이 On/Off만 따르는 진동: 방어 판정 확정 순간 30 ms, 충전 100 도달 20 ms, 장외 경고(Tank Movement Rule 13) 2 × 40 ms(간격 60 ms).
    - 구현: jslib `navigator.vibrate(ms 또는 패턴)`(웹 진동은 길이만 있고 세기가 없다). 사용자 입력이 한 번 있기 전에는 브라우저가 막으므로 첫 입력(Menus Rule 3a) 전에는 진동하지 않는다.
      `navigator.vibrate`가 없는 브라우저(예: iOS)는 진동 탭을 숨기고 안내 문구만(Settings Rule 2). PC에는 진동이 없다(게임패드 추가 시 재검토).

**시간과 정확도**

11. **입력 시각과 웹 경로.** 방어(`Defend`)와 충전(`Fire`) 입력은 프레임 시각이 아니라 **입력 이벤트 자체의 시각**을 쓴다.
    - **웹(필수):** 동작은 **Unity Input System이 일으키고**(재배치된 바인딩 그대로), jslib는 시각과 출처만 붙인다. jslib의 capture 단계 리스너(`keydown`/`keyup`, 캔버스 `pointerdown`/`pointerup`)가
      `{code, phase, timeStamp, isTrusted, repeat, pointerId, touchId, x, y}`(터치는 `touchstart`/`touchend`의 `changedTouches[].identifier`와 CSS px 위치도)를 최근 64개 고리 버퍼에 기록한다. `Fire`·`Defend` 동작이 일어나면 그 컨트롤의 DOM `code`(키 — Unity `Key` → `KeyboardEvent.code`는 엔진 표 그대로) 또는 터치(같은 phase이고 위치가 그 컨트롤 사각형 — 큰 버튼은 `DefenseButtonRect` — 안; `pointerId`/`touchId` 대응은 구현 스파이크에서 확인)와 같은 phase의
      **아직 짝짓지 않은 가장 오래된 기록**(직전에 처리한 프레임 이후에 기록된 것 — 프레임이 길게 멈춰도 놓치지 않음; 한 프레임에 같은 동작이 여러 번이면 순서대로 짝지음; 짝짓지 못한 채 다음 프레임까지 남은 기록은 버림)과 짝지어, 그 기록의 `timeStamp`를 판정·충전 시각으로 쓰고 `isTrusted`를 붙인다. 짝이 없으면 그 프레임의 `performance.now()`를 쓰고 `isTrusted`는 false로 본다.
      비교하는 재생 시계도 jslib `performance.now()` 하나로 통일한다(같은 시계 — DTJ Rule 9).
    - **PC·에디터:** Unity `InputEvent.time` ↔ `Time.realtimeSinceStartupAsDouble`(DTJ Rule 9).
12. **처리 지연 예산.** 입력 이벤트 → 동작 처리까지 같은 프레임 안(≤ 16.67 ms). 입력 처리에 프레임당 0.3 ms 이하(기준 기기: Camera 성능 AC와 같은 중급 휴대폰 웹, wasm 빌드 Profiler로 측정).
13. **입력 끊김.** 다음 중 하나가 오면 눌린 키·터치를 모두 뗀 것으로 처리한다(이동 정지, 충전은 **취소** — 의도치 않은 발사 방지, 조준 드래그 종료): 창 `blur`, `visibilitychange`(hidden),
    `pointercancel`/`touchcancel`(시스템 제스처·알림창), 캔버스 포커스 잃음. 로컬에서는 이와 함께 Menus Rule 8 정지(Blur·Hidden)가 걸리고, 온라인에서는 턴이 계속 흐른다.
14. **입력 출처 확인.** **온라인 매치에서만**(DTJ 부정 입력 대응 D — 로컬 AI 대전·연습은 대응하지 않음) 웹은 Rule 11에서 짝지은 기록이 `isTrusted = false`이거나 짝이 없는 `Defend`·`Fire` 동작을 버린다. **키 이벤트 없이 나가는 `Fire`(마감 자동 발사 — Aiming Rule 8)** 는 그 충전을 시작한 누름의 기록(keydown·pointerdown — 토글 충전도 첫 누름의 keydown)으로 검사한다(그 누름이 trusted면 보냄, 아니면 충전 자체가 시작되지 않았음)
    (스크립트로 만든 이벤트로는 방어·발사가 되지 않는다). 다른 동작은 검사하지 않는다.
14a. **브라우저 기본 동작 막기.** 게임 캔버스에서 Space 스크롤, Tab 포커스 이동, 오른쪽 클릭 메뉴, 휠 스크롤, 핀치 확대, 더블탭 확대, 당겨서 새로고침을 막는다(`touch-action: none`, `overscroll-behavior: none`, 해당 이벤트 `preventDefault`).
     iOS 가장자리 뒤로가기 스와이프는 막을 수 없다(가장자리에 중요한 버튼을 두지 않음 — HUD 안전 영역).

**게임패드**

15. MVP·웹 출시에는 없다. PC 출시(Full Vision) 때 추가한다(Open Question).

### States and Transitions (상태와 전이)

컨텍스트와 전이는 Rule 2·2a 표가 정본이다(기본 컨텍스트 + 플래그 순위). Aiming `Submitted`·`Fired` 뒤 다음 턴 전까지는 `OwnFlight` 또는 `Waiting`. Aiming 상태표와의 대응: `PreAim` = `OtherTurn`, `Aiming`·`Moving` = `OwnTurn`, `Charging` = `Charging`, `Submitted`·`Fired` = `OwnFlight`(거부면 `OwnTurn`).

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | 명령(`MoveInput`, `Fire`, `UseItem`, `SkipTurn`)만 전달, 턴 이벤트로 컨텍스트 전환 |
| Aiming | 각도·방위·무기·아이템·충전 동작, 상태표 대응 |
| Tank Movement | 이동 → `MoveInput` |
| Defense Timing Judgement | `Defend` 동작과 jslib 타임스탬프, `DefenseInput` 메시지 |
| Camera System | 시점·표적·줌·회전·이동 동작, 탭 제스처 |
| Turn Delay Economy | `SkipTurn` |
| Contextual HUD | 터치 배치(소유), 키 안내, `DefenseButtonRect` |
| Menus & Local Match Lobby | `Menu` 컨텍스트, 정지 원인, 첫 입력 |
| Practice Mode / Tutorial | `DefenseOnly`, `ActionBlocked`, 키 토큰 |
| Settings & Accessibility | 키 변경 저장, 감도, 토글 충전, 진동 |
| Hit Feel & VFX | 피격 진동 길이 |

## Formulas (공식)

### F1 — key_repeat

`t_0 = 0`(누른 시각), `t_1 = REPEAT_DELAY`, `t_{k+2} = t_{k+1} + max(MIN_INTERVAL, START_INTERVAL − k × ACCEL)`; 누른 시각부터 뗀 시각 T까지 **`t_i ≤ T`인 입력 수** = 적용 횟수(1회 = 1°, `Fine`이면 0.1°).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| REPEAT_DELAY | int32 (ms) | 300 | data file | 반복 시작까지 |
| START_INTERVAL | int32 (ms) | 100 | data file | 첫 반복 간격 |
| ACCEL | int32 (ms) | 5 | data file | 반복마다 줄어드는 간격 |
| MIN_INTERVAL | int32 (ms) | 25 | data file | 최소 간격(초당 40회) |
| k | int32 | 0– | calculated | 반복 순번 |

**Output Range:** 입력 시각 0, 300, 400, 495, 585, 670, 750, 825, 895, 960, 1,020 … 1,275, 그 뒤 25 ms 간격(1,300, 1,325 …). 누른 시간별 입력 수(첫 입력 포함): 0.5초 4 · 1초 10 · 1.5초 26 · 2초 46 · 3초 86. 약 1.3초 뒤 최고 속도. 각도 0→89°는 약 3초.
**Example:** 각도 30°에서 W를 2초(뗀 시각 2,000 ms 포함) → 76°; Shift+W 1초 → +1.0°.

### F2 — aim_pad_drag / rotate_drag

`Δ각도 = −dragY_dp × PAD_DEG_PER_CM / DP_PER_CM`, `Δ방위 = dragX_dp × PAD_DEG_PER_CM / DP_PER_CM` — `dragX_dp`, `dragY_dp`는 터치 시작부터의 누적값(반올림 없음), 적용 값 = 시작 값 + Δ를 0.1° 단위로 반올림(RoundHalfAwayFromZero)·각도 0–89 clamp.
`회전 = drag_dp × ROTATE_DEG_PER_CM × rotateSensitivity / DP_PER_CM`; Q/E는 `ROTATE_KEY_DEG_PER_S × rotateSensitivity`.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| dragX_dp, dragY_dp | float32 (dp) | — | 입력 | 누적 드래그 거리 |
| DP_PER_CM | float32 | 63 | data file | 명목 1 cm(160 dp/inch) |
| PAD_DEG_PER_CM | float32 | 5(설정 `padSensitivity` 2–10) | data file / 설정 | 조준 감도 |
| ROTATE_DEG_PER_CM | float32 | 30 | data file | 시점 회전 기본 |
| ROTATE_KEY_DEG_PER_S | float32 | 90 | data file | Q/E 초당 회전 |
| rotateSensitivity | float32 | 0.5–2.0(설정 50–200%) | 설정 | 회전 감도 |

**Output Range:** 기본 감도에서 126 dp(명목 2 cm) 드래그 = 10°. 휴대폰 조준 영역 높이 104 dp ≈ 8.3° — 영역 밖으로 이어서 끌 수 있다(Rule 7a).
**Example:** 오른쪽으로 19 dp(명목 0.3 cm) → 방위 +1.5°(19 × 5 / 63 = 1.508 → 1.5); 1 dp씩 19번 이벤트로 나눠 끌어도 같은 +1.5°.

## Edge Cases (예외 상황)

- **컨텍스트가 바뀔 때 키·손가락을 누르고 있음**: 새 컨텍스트에서 무시, 떼고 다시 눌러야 함(Rule 3).
- **충전 중 입력 끊김(Rule 13)**: 충전 취소(발사 아님); 로컬은 정지, 온라인은 턴 계속.
- **충전 중 표적 사격 예정(연습 방어 연습)**: 충전 취소 후 `DefenseOnly`(Rule 2a) — 실제로는 표적 사격이 내 `Fire` 뒤에 예정되므로 드묾.
- **방향키와 W/S 동시 입력**: 이동과 각도 조절은 독립 — 둘 다 처리.
- **이동 키를 누른 채 Space**: 무시; 이동 키를 떼는 프레임의 Space는 Stop 후 충전(Aiming Rule 6).
- **토글 충전 중 판정 창**: 내 턴에는 나를 향한 판정이 없다(표적 사격은 `DefenseOnly`로 먼저 바뀜).
- **한 손가락 회전 중 두 번째 손가락**: 회전을 멈추고 두 손가락 제스처로.
- **조준 영역에서 시작한 드래그가 큰 버튼 위로 감**: 조준 드래그 유지, 큰 버튼은 눌리지 않음(Rule 7a).
- **버튼에서 시작한 터치가 화면으로 끌려 나감**: 제스처가 아니다(버튼 우선).
- **재배치로 `Fire`와 `Defend`를 다른 키에**: 각각 동작.
- **하드웨어 키보드가 연결된 모바일**: 키보드 배치도 동시에 동작, 화면 버튼은 그대로.
- **AZERTY 등 다른 자판**: 바인딩은 물리 위치(W 자리), 키 안내·토큰은 그 자판의 글자로(Rule 6a).

## Dependencies (의존성)

**상위 (Upstream):** 없음(Unity Input System 패키지, jslib).

**하위 (Downstream):** Aiming, Tank Movement, Defense Timing Judgement, Camera System, Contextual HUD, Settings, Tutorial, Menus, Practice Mode.

**이 GDD가 요구하는 다른 문서 변경 (2026-12-01 반영):**
- Contextual HUD Rule 20 — "키 1–6" → 시점 키 T·O·X·Y·Z·F(Input Rule 4).
- Aiming AC — "Shift+↑ / ↑" → "Shift+W / W"(↑는 이동).
- Hit Feel Rule 17a — 피격 진동 길이는 Hit Feel이 소유(Input Rule 10이 참조).
- DTJ Rule 9 — 웹은 jslib 경로 필수(Input Rule 11).
- Tutorial AC — `{Fire}` 재배치 예시 키 F → G(F는 자유 시점).
- Settings Rule 1 — `padSensitivity`·`rotateSensitivity` 소유 상수 이름(F2).
- Registry — `key_repeat_*`, `dp_per_cm`, `pad_deg_per_cm`, `rotate_deg_per_cm`, `rotate_key_deg_per_s`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| REPEAT_DELAY / START / ACCEL / MIN | 300 / 100 / 5 / 25 ms | 200–400 / 60–150 / 2–10 / 16–40 | feel | 키 반복 손맛 |
| PAD_DEG_PER_CM | 5 | 2–10(설정) | feel | 터치 조준 감도 |
| ROTATE_DEG_PER_CM / ROTATE_KEY_DEG_PER_S | 30 / 90 | 15–60 / 45–180 | feel | 시점 회전 |
| DP_PER_CM | 63 | 고정 | gate | 명목 단위 |
| ROTATE_THRESHOLD_DP / DEFENSE_DEADZONE_DP | 10 / 24 | 6–16 / 16–32 | feel | 오조작 방지 |
| 판정·충전 100·장외 진동 | 30 / 20 / 2 × 40 ms | 10–80 | feel | 촉각 신호 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 터치 버튼 눌림 피드백(즉시 색 변화 + 크기 95%), 키보드 사용 시 키 안내(HUD Rule 17, 설정에서 숨김).

## UI Requirements (UI 요구사항)

- 터치 배치는 HUD Rules 1a·1d·11·20. 키 변경 UI는 Rule 6a.

## Game Feel (게임 감각)

- 각도·방위 키를 누르면 포신이 같은 프레임에 움직여야 한다. 반복 속도는 "빠르게 크게, Shift로 정밀하게"가 자연스러워야 한다.

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 1, 4, 4a
- `design/gdd/aiming.md` — Rules 2–8, 15, States
- `design/gdd/tank-movement.md` — Rules 1–3, 13
- `design/gdd/defense-timing-judgement.md` — Rules 3, 9, 9a, 12, 부정 입력 대응
- `design/gdd/camera.md` — Rules 3, 10a; `design/gdd/contextual-hud.md` — Rules 1a, 1d, 11, 17, 20
- `design/gdd/menus-local-lobby.md` — Rules 3a, 8, 15; `design/gdd/settings-accessibility.md` — Rules 1, 2, 4, 5a, 5c
- `design/gdd/practice-mode.md` — Rule 15; `design/gdd/tutorial.md` — Rules 4, 5; `design/gdd/hit-feel-vfx.md` — Rule 17a; `design/gdd/game-concept.md`

## Acceptance Criteria (인수 기준)

입력 AC는 `InputTestFixture` + 주입 시계(이벤트 시각을 지정)로 한다. 웹 jslib 경로는 별도 브라우저 테스트.

**Rules 1–3 — 컨텍스트**
- **GIVEN** 내 턴, **WHEN** Space 누름 → 1.375초 → 뗌, **THEN** 파워 60.0 `Fire` 하나만 나간다.
- **GIVEN** 상대 턴, 판정 창 닫힘, **WHEN** Space, **THEN** 아무 동작 없음; 창 열림에서 Space → 방어 입력 1회.
- **GIVEN** 내 턴이 끝나는 순간 Space를 누르고 있음, **THEN** 다음 상대 턴에서 방어로 인식되지 않고, 떼었다 누르면 인식된다.
- **GIVEN** 내 `Fire` 수락 직후 내 탄 비행 중, **WHEN** W·Space·1, **THEN** 각도·무기 변화와 충전·방어 없음(`OwnFlight`); 다른 참가자 턴 시작 후 W → 미리 준비.
- **GIVEN** 연습, 방어 연습 켬, 내 `Fire` 수락 뒤 표적 사격 예정, **WHEN** 판정 창이 열리기 전 Space, **THEN** 충전 시작 없음; 창이 열린 뒤 Space → 방어 1회; 그 표적 비행 연출 종료 후 Space → 충전.
- **GIVEN** 튜토리얼 단계 4(`ActionBlocked`), **WHEN** ↑·W·P·4, **THEN** 무시; 판정 창에서 Space → 방어; M → 튜토리얼 일시정지 메뉴. **GIVEN** 단계 4의 사격 사이 1.5초(표적 비행 연출 종료 ~ `TurnRestart` 뒤), **WHEN** W·Space, **THEN** 무시(`ActionBlocked` 유지).
- **GIVEN** 온라인, 설정 창이 열린 동안 내 턴이 끝나고 상대 턴 시작, **WHEN** 설정 닫힘, **THEN** `OtherTurn`. **GIVEN** 온라인, 충전 중 M, **THEN** 충전 취소 후 `Menu`(자동 발사 없음).
- **GIVEN** 온라인(턴 시작이 재생 큐를 기다리지 않음 — Camera Rule 11) 또는 주입 테스트, 상대 턴 시작 이벤트가 내 탄 비행 연출 도중에 옴, **WHEN** 연출 중 W, **THEN** 무시(`OwnFlight`); 연출 종료 뒤 W → 미리 준비.
- **GIVEN** 연습 방어 연습, 내 `Fire` Finalize(`TargetFireScheduled`) → 다음 내 턴 시작, **WHEN** 표적 비행이 끝나기 전 ↑·Space(창 닫힘), **THEN** 무시; 끝난 뒤 이동·충전 가능.
- **GIVEN** 토글 충전 켬, **WHEN** Space 누름·뗌, **THEN** 뗀 순간 `Charging`; 다음 **누름 순간** 발사(길게 눌렀다 떼도 누름 순간의 파워); 터치 큰 버튼 탭 두 번도 같다.
- **GIVEN** 로컬, 내 비행 연출 종료 뒤 다음 턴 시작 연출 전, **WHEN** Space·C·W, **THEN** 모두 무시(`Waiting`).
- **GIVEN** `Fire` 거부(`WrongPhase` 외), **THEN** `OwnTurn`으로 돌아가 파워 초기화. **GIVEN** `Fire`가 `TurnEnded`로 버려짐·`WrongPhase`, **THEN** `OwnFlight`에 남지 않고 다음 턴 시작 이벤트의 컨텍스트로(상대 턴이면 방어 가능).
- **GIVEN** 코드 검사, **THEN** 입력 계층 어셈블리는 `MatchState`를 참조하지 않는다.

**Rules 4–6b — 키·반복·재배치**
- **GIVEN** 각도 30°, **WHEN** W를 1.0초(뗀 시각 1,000 ms), **THEN** 40°; 1.99초 → 75°; 2.0초(반복 시각과 같음, 포함) → 76°; 0.5초 → 34°; Shift+W 1.0초 → 31.0°.
- **GIVEN** 30 fps(프레임 33 ms), **WHEN** W 1.0초, **THEN** 60 fps와 같은 +10°.
- **GIVEN** W 2초 누르고 뗀 뒤 다시 1초, **THEN** 두 번째는 +10°(가속 초기화). **GIVEN** 각도 85°에서 W 1초, **THEN** 89°. **GIVEN** 방위 359.5°에서 D 1회, **THEN** 0.5°.
- **GIVEN** 키 변경에서 `Fire`를 G로, 저장, **THEN** G로 충전·발사, Space는 `Defend`로만; 새로고침 후 유지(저장소 사용 가능할 때). **GIVEN** `Fire`를 F로, **THEN** `ViewFree`와 충돌 경고(맞바꾸기 / 취소), 그대로는 저장 불가.
- **GIVEN** `AngleUp`에 Esc·M·F5·Ctrl+W 지정 시도, **THEN** "이 키는 쓸 수 없어요", 지정 안 됨.
- **GIVEN** 충전 중 C, **THEN** 충전 취소; 충전 중 Esc(창 모드), **THEN** 충전 취소(메뉴 열리지 않음); 충전 중 아닐 때 Esc 또는 M, **THEN** 메뉴. **GIVEN** PC 웹 전체 화면, 충전 중 Esc, **THEN** 전체 화면 풀림 + `FullscreenExit` 정지 + 충전 취소.
- **GIVEN** 바인딩 JSON에 모르는 동작 ID, **WHEN** 불러옴, **THEN** 그 항목 무시, 나머지 적용.
- **GIVEN** AZERTY 자판, **THEN** 각도 + 키 안내가 "Z"로 표시되고 그 키로 동작.

**Rules 7–10 — 터치**
- **GIVEN** 휴대폰 최소 화면 800 × 360 dp, **THEN** HUD 배치의 모든 터치 버튼 48 dp 이상, 큰 버튼 72 dp, 간격 8 dp 이상.
- **GIVEN** 조준 영역에서 오른쪽 19 dp, 기본 감도, **THEN** 방위 +1.5°; 1 dp씩 19회 이벤트로도 +1.5°.
- **GIVEN** 조준 영역에서 시작해 위로 300 dp(영역 밖까지), **THEN** 각도 +23.8°(300 × 5 / 63), 카메라 회전 없음; 큰 버튼 위를 지나도 눌리지 않음.
- **GIVEN** 버튼·조준 영역 밖에서 한 손가락 10 dp / 11 dp 이동, **THEN** 회전 없음 / 회전 시작; 판정 창 중 `DefenseButtonRect` 가장자리에서 23 dp / 25 dp 밖에서 시작해 11 dp 움직인 터치, **THEN** 무시 / 회전.
- **GIVEN** 축 시점, 표적 표식 탭, **THEN** 다음 표적.
- **GIVEN** 키보드 입력 뒤 화면 터치, **THEN** `lastDevice` = 터치(다음 프레임 안내 갱신); 마우스 이동만 → 그대로.
- **GIVEN** 진동 On, 내 피격 켬, 한 착탄에 나와 적이 맞음, **THEN** 진동 1회(내 캐릭터 길이 — Hit Feel 17a). **GIVEN** 진동 Off, **THEN** 판정·충전·장외 진동도 없음. **GIVEN** `navigator.vibrate` 없음, **THEN** 진동 탭 숨김 + 안내.
- **GIVEN** 회전 감도 50% / 200%, 한 손가락 63 dp 드래그, **THEN** 회전 15° / 60°.

**Rules 11–14a — 시간·출처**
- **GIVEN** 주입 이벤트 시각 `impactAt` + 37 ms의 방어 누름, 프레임은 30 ms 늦게 처리, **THEN** `raw` = 37(프레임 지연 무관). **GIVEN** 웹, 프레임이 150 ms 멈춘 사이의 실제 누름, **THEN** 다음 프레임에 짝이 맺어져 방어가 인정된다(온라인에서도 버려지지 않음).
- **GIVEN** 튜토리얼 안내 패널이 열린 동안 판정 창, **WHEN** Space, **THEN** 방어 1회(패널은 `Menu`가 아님).
- **GIVEN** 충전 중 탭 숨김(`visibilitychange`) / `pointercancel`, **THEN** 충전이 취소되고 `Fire`가 나가지 않는다.
- **GIVEN** 온라인 매치(웹), `dispatchEvent`로 만든 Space keydown(`isTrusted = false`), **THEN** 방어·충전 모두 없음; 로컬 매치에서는 검사하지 않음. **GIVEN** 온라인, 실제 누름으로 시작한 충전이 `autoFireTick`까지 유지, **THEN** 자동 발사 `Fire`가 나간다.
- **GIVEN** 모바일 웹에서 캔버스 위 핀치·더블탭·아래로 당기기, **THEN** 페이지 확대·새로고침 없음.

## Open Questions (미해결 질문)

- **게임패드 배치** — PC 출시 때(아날로그 스틱 조준, 트리거 충전?).
- **조준 영역 위치** — 왼손이 이동·조준을 모두 맡는 배치가 불편하면 오른쪽으로(플레이테스트, HUD 1d와 함께).
- ~~반복 속도~~ → 결정(2026-11-12): 가속 반복(Rule 5). 수치는 플레이테스트로 조정.
- ~~충전 취소 키~~ → 결정(2026-12-01): Esc + C(보조, 재배치 가능), M은 항상 메뉴.
- ~~휴대폰 조준 영역이 작음~~ → 결정(2026-12-01): 영역 밖으로 나가도 드래그 계속(Rule 7a).
