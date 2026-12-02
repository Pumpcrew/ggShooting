# 상황별 HUD (Contextual HUD)

> **상태 (Status)**: Approved (2026-11-30 — first review NEEDS REVISION; 4 reduced-scope rounds)
> **작성 (Author)**: user + Claude (ux-designer, ui-programmer, qa-lead, accessibility-specialist review)
> **최종 수정 (Last Updated)**: 2026-11-30
> **최종 검증 (Last Verified)**: 2026-11-30
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 4 (Readable Chaos), Pillar 3 (연출 먼저), Pillar 2 (No Idle Turn), Pillar 1 (Skill Decides)

## Summary (요약)

전투 화면의 모든 정보 표시를 한 배치로 모은 시스템이다. 화면 가운데(착탄이 보이는 곳)는 비워 두고,
정보는 **가장자리 여섯 구역**에 둔다. 표시 요소는 **HUD 상태(내 턴 / 충전 / 상대 턴 / 비행 / 방어 / 컷인 / 관전 …)** 에 따라
나타나고 줄어들고 사라져, 지금 필요한 것만 보인다(프로토타입 피드백: "모바일 UI가 복잡하다"). 무엇을 보여 줄 수
있는지는 Information Visibility가 정하고, HUD는 자기 `ViewFor`에 있는 것만 그리며, 값은 **비행 재생에 맞춰** 바꾼다.

> **빠른 참조** — 계층: `UI` · 우선순위: `MVP` · 핵심 의존: `Turn Delay Economy, Field Effects, Damage, Health & Elimination, Defense Timing Judgement, Special Gauge, Information Visibility, Camera, Input, Settings & Accessibility`

## Overview (개요)

각 GDD가 자기 화면 요소를 정했다(조준 숫자, 파워 게이지, 딜레이 예상값, 판정 트랙, 바람 다이얼, 필드 고스트, 장외 경고,
시점 버튼, 설정 버튼 등). 이 GDD는 그것들을 하나의 화면 배치, 상태 기계, 표시 규칙으로 묶는다. 원칙은 넷이다.
(1) **중앙은 비운다** — 궤적과 착탄이 주인공이다(컨셉 Visual Anchor 1). (2) **상황별로 보인다** — 내 턴에는 조준·이동,
상대 턴에는 순서·방어. (3) **숨긴 값은 데이터가 없다** — 칸이 있어도 값은 `ViewFor`에 없고 고정 "?"만 그린다(Information
Visibility Rule 6). (4) **결과는 연출과 함께** — 체력·탈락·게이지·순서는 착탄 장면이 재생될 때 바뀐다(Pillar 3). 가로 화면
기준이며 PC·웹·모바일이 같은 구역 배치를 쓰고 크기만 다르다.

## Player Fantasy (플레이어 판타지)

"화면은 내 사격을 보여 주고, 필요한 숫자는 손 닿는 곳에 있다." 내 차례가 오면 조작부가 올라오고, 상대 턴에는 화면이 넓어지며,
방어 순간에는 트랙과 버튼만 남는다. 상대가 무엇을 숨기고 있는지는 "?"로 보인다 — 읽어 내는 것이 실력이다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**좌표와 구역**

1. **좌표계.** 모든 HUD 배치·검사는 **기기 안전 영역(`Screen.safeArea`, 노치 제외) 기준 정규 좌표**(왼쪽 아래 0, 오른쪽 위 1)로 한다.
   크기 단위는 dp(`dp = px × 160 / dpi`; 웹은 `dpi = 96 × devicePixelRatio`, 프레임워크·기준 DPI는 구현 ADR에서 고정)이고,
   검사 전에 dp → px → 정규 좌표로 바꾼다. 사각형끼리의 겹침은 **교집합 면적 > 0**일 때만 겹침이다(경계선이 맞닿는 것은 겹침이 아님).
   월드에 붙는 표시(Rule 13 — 화면 가장자리 장외 띠 포함)는 구역·면적 검사에서 뺀다. 터치 판정 사각형은 그려지지 않으므로 F1·F2에서 빼고, 안전 영역 안·서로 겹치지 않음만 검사한다.
   터치 하한(Rule 2)은 터치 기기에만 적용한다(PC·웹 마우스는 그려진 크기 = 판정 크기).
1a. **여섯 구역 (PC·웹·태블릿 기본 배치 — 휴대폰은 Rule 1d).**

   | 구역 | 기본 영역 (정규 좌표 x, y) | 들어가는 것 |
   |---|---|---|
   | **T 위** | x 0.25–0.75, y 0.86–1 | 턴 순서 바, 턴 타이머, 바람 다이얼(타이머 옆), 라운드 표시, 연속 턴 배지, 시점 버튼 |
   | **TL 왼쪽 위** | x 0–0.25, y 0.75–1 | 우리 팀 목록(이름·체력·게이지·CPU 티어) |
   | **TR 오른쪽 위** | x 0.75–1, y 0.75–1 | 상대 팀 목록(이름·체력·게이지 "?"), 설정 버튼, 연습 설정 버튼(연습만) |
   | **BL 왼쪽 아래** | x 0–0.25, y 0–0.30 | 이동 D-pad(아래), 조준 패드·±0.1° 미세 버튼 4개(D-pad 위, Input Rule 7), 이동량 바, 각도·방위 숫자 |
   | **BR 오른쪽 아래** | x 0.75–1, y 0–0.30 | 큰 버튼(충전·방어), 그 위 무기 1·2·3 줄 + 아이템 1–5 줄, 턴 넘기기, 충전 취소(충전 중에만), 파워 게이지, 내 딜레이 |
   | **C 아래 가운데** | x 0.25–0.75, y 0–0.30 | 방어 판정 트랙(열릴 때만), 알림 문구(Rule 14), 튜토리얼 목표 문구(위쪽 줄, 튜토리얼 동안) |

   **중앙 영역** = x 0.25–0.75 × y 0.30–0.75. 여기에는 HUD 요소를 두지 않는다(월드 표시만 허용).
1b. **카메라 안전 사각형 (사용자 결정 2026-11-30: 고정값).** PC·웹·태블릿은 x 0.10–0.90, y 0.30–0.86(Camera Rule 16a `SAFE_X0`–`SAFE_Y1`),
    휴대폰은 Rule 1d의 고정 dp 여백으로 정한 사각형이다 — 어느 쪽도 **HUD 배치에서 계산하지 않는 고정 규칙**이다. HUD는 이 값을 안전 영역 기준
    정규 좌표로 Camera에 주고, Camera는 안전 영역 인셋을 더해 뷰포트 좌표로 바꾼다(Camera Rule 16a). 어떤 HUD 요소(트랙·알림·버튼 포함)도 이 사각형 안에
    그려지지 않는다 — 예외는 TL·TR 모서리 상자(x ≤ 0.25 또는 x ≥ 0.75, 그리고 y ≥ `CORNER_Y0` — PC·웹·태블릿 0.75, 휴대폰 `1 − 112 dp / H_dp`, `H_dp` = 안전 영역 높이(dp), Rule 1d)와 일시적인 펼침 목록(시점·아이템, Rule 20)뿐이다(카메라는 이 겹침을 감수). 편집(Rule 19)·배율(Rule 18)·
    글자 크기가 이 제약을 깨면 Rule 18a 자동 맞춤이 먼저 줄이고, 그래도 안 되면 저장 불가(편집) 또는 기본 배치로 되돌린다(배율).
1c. **방어 버튼 영역.** HUD는 런타임 데이터 `DefenseButtonRect`(px, 안전 영역 반영 — 그려진 크기가 아니라 터치 판정 사각형)를
    Input·Camera에 준다. 둘레 24 dp `DEFENSE_DEADZONE_DP`는 Input Rule 8·Camera Rule 10a가 이 사각형에서 잰다.
1d. **휴대폰 기본 배치 (dp 고정 여백).** 기기 등급 `deviceClass` = `phone`(아래 조건) / `standard`(그 밖 — PC·웹·태블릿, Rule 1a; Settings Rule 5a의 저장 구분에도 씀). `phone` = 짧은 변 < 600 dp인 터치 기기(웹도 같은 dp 환산 — `devicePixelRatio`; 실행 중 화면 크기가 바뀌어 등급이 바뀌면 Rule 18a로 다시 계산). 아래 띠 `B` = 144 dp, 위 띠 `T` = 56 dp, 좌우 열 `S` = 168 dp를 고정으로 두고,
    카메라 안전 사각형 = 안전 영역에서 이 여백을 뺀 사각형이다(정규 좌표는 화면마다 계산하지만 배치와 무관한 고정 규칙). 지원 최소 화면 800 × 360 dp.
    휴대폰의 TL·TR 모서리 상자는 폭 0.25 W × 높이 112 dp(위에서부터, 카메라 사각형과 겹침 허용)이다.

    | 자리 | 내용 (터치 크기) | 필요 크기 | 800 × 360 dp에서 가용 |
    |---|---|---|---|
    | 왼쪽 아래 모서리 (S × B) | 원형 D-pad 128 dp(4방향 부채꼴, 각 부채꼴 폭 ≥ 48 dp) | 128 × 128 | 168 × 144 |
    | 왼쪽 열 (x < S, B ~ 모서리 상자 아래) | 조준 드래그 영역 56 dp 폭 + ±0.1° 버튼 2 × 2(48 dp, 간격 8) | 168 × 104 | 168 × 104 |
    | 오른쪽 아래 모서리 (S × B) | 큰 버튼 72 dp + 왼쪽에 턴 넘기기/충전 취소 48 dp(같은 자리, 동시에 안 보임) + 세로 파워 게이지 16 dp | 152 × 72 | 168 × 144 |
    | 오른쪽 열 | 무기 1·2·3 + "아이템" 펼침 버튼 2 × 2(48 dp) | 104 × 104 | 168 × 104 (딜레이 숫자는 C 오른쪽 끝) |
    | 아래 가운데 C (S ~ W − S, 0 ~ B) | 판정 트랙(6% = 22 dp), 알림 2줄, 튜토리얼 목표 줄, 각도·방위 숫자(왼쪽 끝), 딜레이 숫자(오른쪽 끝) | textScale 150%: 22 + 2 × (18 + 6) + 24 + 여백 16 = 110 | 464 × 144 |
    | 위 띠 T (높이 56: 초상화 40 + 여백 16; 숫자 150% = 21 dp는 48 dp 원 안) | 턴 순서 초상화 40 dp 앞 4명 + "+N"(누르면 전체 순서 펼침), 타이머 48, 바람 48, 라운드 56, 시점 버튼 48, 설정 버튼 48(연습은 타이머 자리에 연습 설정 버튼) | 172 + 248 + 간격 5 × 8 = 460 | 464 × 56 |
    | TL·TR 모서리 상자 (0.25 W × 112 dp) | 팀 목록 4:4: 2 × 2 타일 96 × 52 dp — 1줄: 캐릭터 아이콘 20(턴 순서 초상화와 같은 그림) + 팀 모양 10 + 체력 숫자(150%에서 21 dp, "2,500" 약 40 dp 폭) + 상태 아이콘 칸 16(✕ > READY > ×1.5, 하나만) = 86 + 간격 ≤ 96; 2줄: 체력 바 8 dp + 게이지 바 6 dp(우리 팀 — % 숫자 없음, 타일을 누르면 이름·%·위기 상태 팝업) / 상대 타일은 게이지 바 자리에 고정 "?"(값 바인딩 없음, 상태 칸에는 ✕만); 1:1–3:3은 타일 수만 적음 | 200 × 112 | 200 × 112 |

    960 × 432 dp(2400 × 1080 px, 400 dpi)는 모든 칸에 여유가 있다. 휴대폰에서 상대 게이지 "?"는 게이지 바 자리에 "?" 아이콘으로 그린다. 아이템 슬롯 1–5는 "아이템" 버튼을 누르면 왼쪽으로 펼쳐지는 일시 목록이다(Rule 20과 같은 방식).
2. **크기 예산.** 상시 HUD 면적(F1)은 안전 영역 면적의 25% 이하(모든 HUD 상태, 모든 기기). 판정 트랙은 화면 높이 6% 이하(Defense UI 요구사항).
   터치 판정 사각형은 배율과 상관없이 모든 버튼 ≥ 48 × 48 dp, 큰 버튼(충전·방어) ≥ 72 dp, 버튼 사이 ≥ 8 dp(Input Rule 9) — 배율은 그림만 줄인다.
   **글자 하한(멈추는 하한):** 글자 크기 = `max(하한, 기본 × hudScale × elementScale × textScale)` — 본문 하한 12 dp, 숫자(체력·각도·파워·타이머) 14 dp.
   `autoFit`과 ○(0.8)는 판·아이콘에만 걸고 글자에는 걸지 않는다(사용자가 고른 `textScale`을 지움 없이 지킴). 글자가 들어가도록 상자가 커지고, 커진 크기로 F1·F2를 검사한다;
   폭이 모자라면 이름만 말줄임(…), 숫자는 줄이지 않는다.

**HUD 상태 기계와 재생 계약**

3. **HUD 상태.** 기본 상태 하나 + 겹치는 상태(overlay)로 이루어진다.

   | 상태 | 들어오는 이벤트 | 나가는 이벤트 |
   |---|---|---|
   | `OwnTurn` (기본) | 내 `AwaitingCommand` 턴 시작 표시(Camera S0 시점 — 앞 비행의 `FlightPresentationEnded` 뒤, 연습 표적 사격이 있으면 그 뒤) | 충전 시작 → `Charging`; 내 `Fire` 전송 → `FlightMine`; 턴 넘김·`Timeout` → `OtherTurn` |
   | `Charging` (기본) | 충전 누름(Aiming Rule 4) | 내 `Fire` 전송(발사·자동 발사) → `FlightMine`; 충전 취소 → `OwnTurn` |
   | `OtherTurn` (기본) | 다른 참가자의 턴 시작 표시 | 그 참가자 비행 `FlightReceived` → `FlightOther` |
   | `FlightMine` (기본) | 내 `Fire` 전송(로컬에서 보낸 순간 — 한 진입 이벤트). `FlightReceived` 전에는 입력 잠금 + 큰 버튼 ○ + "발사됨" 표시만, 값은 그대로(온라인 지연 PROVISIONAL) | 내 비행의 `FlightPresentationEnded`(Camera Rule 11a) → 다음 상태 |
   | `FlightOther` (기본) | 다른 참가자(연습 표적 포함)의 비행 `FlightReceived`(Camera Rule 6) | 그 비행의 `FlightPresentationEnded` → 다음 상태 |
   | `CutIn` (overlay) | 필살기 컷인 시작(Special Gauge, Hit Feel Rule 14 — 재생 tick 0 전) | 컷인 끝 |
   | `DefenseShown` (overlay) | Camera Rule 6b의 `protectFrom = max(playbackAnchor, impactAt − CUE_LEAD_MS × TRACK_DISPLAY_SCALE)`(DTJ Rules 2a, 11a) — `playbackAnchor`는 컷인 뒤이므로 `CutIn`과 겹치지 않는다 | 등급 표시 끝(`Judged`/`Missed` + `ALERT_MS`) |
   | `DefenseOpen` (overlay, `DefenseShown` 안) | `judgeOpenAt`(DTJ 11a) — 버튼이 방어 입력을 받음 | `Judged`, `Missed`, `judgeCloseAt` 중 가장 이른 것 |
   | `Paused` (overlay) | 로컬 일시정지(DTJ 11b, Menus Rule 8) | 재개 |
   | `Spectate` (기본) | 내 탱크 탈락 또는 관전자 | 매치 끝 → `Result` |
   | `Result` (기본) | 매치 종료 화면(Damage Rule 13) | — |

   - **모드 변형:** `Practice`(타이머·턴 순서 바의 고스트·딜레이·자동 발사 경고 숨김, 연습 설정 버튼 표시 — TDE Rule 12, Practice Mode Rule 7),
     `Tutorial`(C 구역 위쪽 줄 목표 문구, 강조 대상 요소의 테두리 — Tutorial V/A).
   - **연습 표적 사격 흐름(Practice Mode Rule 15, Camera Rule 9):** `FlightMine` → 내 비행 `FlightPresentationEnded` → 표적 비행 `FlightReceived` → `FlightOther` + `DefenseShown` →
     표적 비행 `FlightPresentationEnded` → S0 → `OwnTurn`. 한 비행에 내 판정은 하나다(다탄도 하나 — Defense Rule 2).
   - overlay 우선순위: `Paused` > `DefenseShown` > `CutIn`(정의상 `DefenseShown`과 `CutIn`은 겹치지 않지만, 겹치면 트랙이 이긴다).
   - 상태 사이 전환은 0.15초 페이드(`HUD_FADE_MS`). **예외:** `DefenseShown`·`DefenseOpen` 진입과 `CutIn`은 즉시(페이드 없음).
3a. **재생 계약 (Pillar 3).** HUD가 그리는 값 = **턴 경계의 `ViewFor` 스냅샷 + 재생 중인 비행 타임라인의 이벤트를 그 재생 tick에 적용한 것**이다.
    `ViewFor`를 바로 그리지 않는다(정산이 끝난 값이라 착탄 장면보다 먼저 결과를 보여 줌).

    | 값 | 바뀌는 때 | 출처 |
    |---|---|---|
    | 피해 숫자 | 판정 기기의 자기 피격: 확정 순간 `rawDamage` → `judged`, 정산 뒤 `dealt`. 그 밖: 착탄 때는 숫자 없음(Damage Rule 14), 정산 뒤(재생 tick이 더 늦으면 그 tick에 — 연출 시계, Hit Feel F4) `rawDamage` → `judged` → `dealt`(Hit Feel Rule 12) | 비행 타임라인 → `ViewFor` |
    | 체력 바·숫자 | 그 피해 이벤트의 재생 tick과 정산 결과 수신 중 늦은 때(로컬은 정산이 즉시라 재생 tick) | `ViewFor` |
    | 탈락 ✕ | 그 탈락 이벤트의 재생 tick과 정산 결과 수신 중 늦은 때(Hit Feel Rule 13) | `ViewFor` |
    | 게이지·Ready, 턴 순서 바, 내 딜레이, 바람 다이얼, 필드 라벨·고스트, 라운드 표시 | 그 비행의 `FlightPresentationEnded` 때 새 `ViewFor` 스냅샷으로 | `ViewFor` |
    | 비행 없는 턴의 결과(턴 넘기기·`Timeout`, 이동 중 절벽 낙하, 이동 장외 — Damage Rule 8) | 그 턴의 Finalize를 받는 즉시(장외 추적 연출 Camera Rule 11b가 진행 중이면 그 끝에) | `ViewFor` |
    | 아이템 즉시 효과(수리 키트·팀 수리 "+N" 등) | 그 아이템 사용 이벤트를 받는 즉시 | `ViewFor` 이벤트 |
    | 등급 표시(판정 대상 기기) | 로컬 `Judged`/`Missed` 즉시; 오차 ms는 본인만(DTJ Rule 14) | DTJ |
    | 등급 표시(그 밖의 기기) | 그 비행의 `DefenseResults` 정산 뒤(Hit Feel Rule 12, DTJ Rule 14) | `ViewFor` |
    | 이름·캐릭터·CPU 티어 | 매치 시작 | 로스터 투영(core Rule 11, Match Setup Rule 12) |
    | 각도·방위·파워·이동량 | 매 프레임 | 로컬 조준·이동 입력(Aiming, Tank Movement) |
    | 턴 타이머, 자동 발사 경고 | 매 프레임 | 로컬 턴 시계(core Rule 4a) |

    구독하는 이벤트: 턴 시작 표시, Input 컨텍스트 전환, `FlightReceived`, 재생 tick, `FlightPresentationEnded`, 컷인 시작·끝, DTJ
    `Open.PreRoll`/`Open.Playing`/`Judged`/`Missed`, 일시정지, 설정 변경, 화면 크기·안전 영역 변경. 온라인 전달 지연은 PROVISIONAL(Network Turn Sync).

**상황별 표시**

4. **표시 표** (● 보임, ○ 줄여서 보임 = 크기 0.8·판 불투명도 50% — 글자·아이콘은 100%(Art Bible §4.7), — 숨김). 기본 상태 열; overlay는 아래 줄.

   | 요소 | OwnTurn | Charging | OtherTurn | Flight | Spectate |
   |---|---|---|---|---|---|
   | 턴 순서 바·타이머·라운드 | ● | ● | ● | ● | ● |
   | 팀 목록(TL·TR) | ● | ○ | ● | ○ | ● |
   | 바람 다이얼 | ● | ● | ● | ● | ● |
   | 이동 D-pad·이동량 바 | ● | — | — | — | — |
   | 조준 패드·±0.1°·각도·방위 | ● | ●(잠김) | ●(미리 준비) | ○ | — |
   | 무기·아이템 슬롯 | ● | ○(선택만) | ●(미리 준비) | — | — |
   | 턴 넘기기 / 충전 취소 | ● / — | — / ● | — | — | — |
   | 파워 게이지 | ●(지난 파워) | ●(충전) | ○ | — | — |
   | 큰 버튼(모바일) | ●(충전) | ●(충전) | ○(비활성) | ○(비활성) | — |
   | 내 딜레이 / 예상 증가분 2개 | 예상 2개 ● | 예상 2개 ● | 현재값 ○ | 현재값 ○ | — |
   | 시점 버튼·설정 버튼 | ● | ● | ● | ● | ● |

   - **`DefenseShown` overlay:** 판정 트랙 ●, 큰 버튼 = 방어 ●(`DefenseOpen` 동안 활성), 그 밖의 모든 요소 ○(T 순서 바·타이머 포함).
   - **`CutIn` overlay:** 모든 HUD ○, 컷인이 C·중앙을 쓴다. **`Paused`:** HUD 그대로, 일시정지 메뉴가 위에.
   - **`Practice`:** 타이머·딜레이·고스트 — , 연습 설정 버튼 ●. **`Result`:** HUD 숨김, 결과 화면(Damage Rule 13).

**요소별 규칙**

5. **턴 순서 바.** 공개 턴 순서(Turn Delay Rule 10)대로 초상화를 왼쪽부터. 현재 행동자는 크게, 다음 행동자는 테두리 강조. 초상화 테두리에
   팀 모양(우리 = 원, 상대 = 삼각형 — Settings Rule 6). 숫자(딜레이 값)는 없다. 같은 참가자가 연속이면 "연속 턴" 배지. 턴이 끝나면
   방금 행동한 초상화만 새 자리로 끼어든다(Turn Delay Rule 10). 내 턴에는 내 예상 순위(빗나감 / 적 명중)를 반투명 고스트 초상화 2개로
   표시하고 각각 작은 아이콘(✕ 빗나감 / 착탄 버스트 `ico_hit` 명중 — Art Bible §7.5)을 붙이며, 맨 앞이면 "연속 턴"(Turn Delay Rule 13, 내 화면만). 팀 모드에서 같은 팀이 연달아
   행동하면 "우리 팀 연속". 초상화는 최대 8개; T 구역 폭이 모자라면(Rule 18a 뒤에도) 앞 5명 + "+N".
6. **턴 타이머.** 원형 타이머 + **남은 초 숫자(항상)**. 남은 tick = `TURN_TICK_MAX − turnTick`(`TURN_TICK_MAX` = 매치의 `turnTickMax` 1,800, 턴 시간 넉넉히면 2,700 — 로컬 턴 시계를 뺌; 남은 tick 기준 색·경고는 그대로). 남은 tick ≤ 600(10초)
   흰색 유지 + 링 두께 2배(노랑 단계 없음 — Art Bible §4, 2026-12-02), ≤ 300(5초) 빨강 + 숫자 굵게 + 초마다 째깍 1회. `turnTick ≥ TURN_TICK_MAX − 300`(기본 1,500 — `TURN_TICK_MAX`는 매치의 `turnTickMax`, 턴 시간 넉넉히면 2,700 — Settings Rule 11a)인 첫 프레임에 알림 "5초"(Rule 14 — 프레임당 여러 tick이 오를 수 있으므로 "정확히 1,500"이 아님; 소리 없이도 글자로 보임).
   연습 매치에서는 숨긴다(타이머 없음 — core Rule 15). 일시정지 중에는 로컬 턴 시계가 멈춘 대로 표시한다(로컬만; 온라인은 멈추지 않음).
6a. **라운드 표시.** T 구역에 "라운드 n / L"(L = 라운드 제한, Match Setup). 남은 라운드 `= L − n + 1`(현재 라운드 포함 — Audio F 위기 조건과 같은 정의)이 ≤ 3이면 강조하고 각 팀 **체력 비율 %**를 옆에 표시한다
    (Damage UI 요구사항; Audio 위기 층과 같은 기준). 라운드 제한 0(연습·제한 없음)이면 숨긴다.
7. **팀 목록.**
   - 우리 팀(TL): 머리에 원 표식, 이름, 캐릭터 아이콘, 체력 바 + 숫자, **게이지 바**(Team, 숫자는 내림 % `floor(gauge/100)` — 100%는 Ready일 때만,
     Special Gauge UI), Ready면 "READY" 배지(Team — 아군 Ready도 보임), CPU면 "CPU · 티어"(Team), 탈락 시 회색 ✕.
   - 상대 팀(TR): 머리에 삼각형 표식, 이름, 캐릭터 아이콘, 체력 바 + 숫자, CPU 표시(티어 없음), **게이지 칸 = 고정 문자열 "?"**(사용자 결정 2026-11-30;
     값 바인딩 없음 — 그 값은 이 기기의 `ViewFor`에 없다, Information Visibility Rules 3, 6). **딜레이 칸은 누구에게도 없다**(내 딜레이만 BR에, Rule 9).
   - 위기 가속(Special Gauge F2가 참)인 우리 팀원: 게이지 옆 "×1.5" 아이콘 + 흰색(Neutral Light) 맥동 테두리 — 빨강은 장외·타이머 종료 전용(Art Bible §4)(움직임 줄이기면 맥동 대신 고정 굵은 테두리 — Rule 17a).
   - 4:4는 4줄 고정, 줄 높이 최소 28 dp × 글자 배율. 넘치면 이름부터 말줄임(…), 숫자는 줄이지 않는다.
8. **바람 다이얼(T, 타이머 옆 — 사용자 결정 2026-11-30).** 화살표(방향, 카메라 `ICameraView.YawDeg` 기준으로 회전 — Camera Rule 16) + 세기 숫자 0–10.
   바람이 바뀐 턴에는 1초 강조(테두리 굵게 + 밝게; 움직임 없는 강조라 움직임 줄이기에서도 유지). 바람 변경 알림(Rule 14)을 꺼도 다이얼 강조는 남는다.
9. **내 딜레이(BR).** 남의 턴에는 내 현재 딜레이 숫자 하나. 내 턴에는 그 대신 예상 증가분 2개(✕ 빗나감 / 착탄 버스트 적 명중 — Turn Delay Rule 12; 내 턴의 현재 딜레이는 항상 0).
   계산 과정·항목·상수는 표시하지 않는다(Turn Delay Rule 12). 연습에서는 숨긴다.
10. **조준 숫자(BL).** 각도·방위 0.1° 단위, 충전 중에는 자물쇠 아이콘(Aiming Rule 5). 파워는 게이지 바 + 숫자, 지난 파워 눈금. 포신 막힘·텔레포트 실패
    경고(Aiming Rule 13)는 각도 숫자 옆 경고 아이콘 + 글자.
11. **무기·아이템 슬롯(BR).** 무기 줄: 1 주무기 · 2 보조 · 3 필살기 — 아이콘 + 이름. 필살기는 `gauge = 10,000`에서만 활성 — 채움 아이콘 + Neutral Light 2 dp 테두리 + "READY" 글자, **비발광**(Art Bible §7.3), 활성으로 바뀌는 순간 명도 스윕 1회 300 ms(움직임 줄이기면 없음). 아이템 줄: 슬롯 1–5
    (고른 공격형·텔레포트는 강조, 쓸 수 없는 슬롯은 비활성 — Aiming Rule 3a; 종류는 아이콘 모양으로도 구분 — Settings Rule 7). 모바일: 두 줄 각 48 dp 슬롯, 간격 8 dp.
    충전 중 `turnTick ≥ TURN_TICK_MAX − 90`(기본 1,710, 턴 시간 넉넉히 2,610 — Settings Rule 11a)부터 자동 발사 경고(Aiming Rule 8): 파워 게이지 테두리 깜박임 2 Hz + "자동 발사" 글자(움직임 줄이기면 깜박임 없이 굵은 테두리 + 글자). 연습에는 없다.
    수치(피해·딜레이 비용)는 표시하지 않는다(Character & Weapon Archetypes Rule 11).
12. **이동량 바(BL).** 남은 이동량(m)을 바와 숫자로, 이동 중 실시간 감소. 연습의 이동 무제한이면 "∞".
13. **월드 표시.**
    - 이름표(탱크 위): 팀 모양(원 / 삼각형) + 이름 + 작은 체력 바. 우리 팀은 게이지 점도.
    - **피해 숫자**(착탄 지점에서 떠오름): 색은 Damage 이벤트의 `relation`(Damage Rule 9, UI 요구사항) — `Enemy` = 흰색, `Ally`(아군 오사)·`Self` = 주황 +
      앞에 "⚠". 숫자 옆에 **맞은 탱크의 팀 모양**(원 = 우리 팀, 삼각형 = 상대). 회복(Items 수리 키트·팀 수리)은 녹색 "+N" + 흰 외곽선(버프 초록과 "+" 접두로 구분 — Art Bible §4). 낙하 = "낙하 −N", 장외 = "장외"(귀속·relation은 Damage Rule 9).
      숫자의 깎이는 연출(raw → judged → dealt)·"MAX" 표식·등급 꼬리표는 Hit Feel Rule 12가 소유하고, HUD는 색·접두어·모양·위치만 정한다. 연습 표적도 같은 규칙(이벤트 값 그대로).
    - 필드 라벨: 토네이도·증폭기 이름, 고스트에는 "다음 턴 이동/출현/소멸"(Field Effects).
    - 장외 경고: 내 탱크가 가장자리나 구멍(`OffStage`)까지 `EDGE_WARN_M`(5 m) **이하**이면(Tank Movement Rule 13) 그쪽 화면 가장자리에 붉은 띠 + 방향 화살표 + "장외 주의" 글자, 처음 진입 때 알림(Rule 14).
    - 착탄 방향 화살표: Camera Rule 12. 가이드 선: Aiming Rule 11(월드 표시, HUD는 그리지 않음).
14. **알림(C 구역, 트랙 위쪽 줄).** 우선순위 큐: 동시에 최대 2개를 위아래로 쌓아 보이고, 각 `ALERT_MS`(1초, 설정 1–3초). 큐에서 2초 넘게 기다린 알림은 버린다 —
    **단 판정 등급은 버리지 않는다**(트랙 바로 위 고정 자리에 따로 표시; 관전·동료 기기에서 한 비행에 여러 대상의 등급이 나오면 차례로). 우선순위(높은 것부터):
    판정 등급 > 탈락 > 내 차례 > 연속 턴 > 5초 > 장외 주의 > 라운드 제한(남은 3) > 필살기 준비(나만 — 아군 Ready는 TL 배지) > 바람 변경 > 필드 예고(이동·출현).
    "내 차례"는 `OwnTurn` 진입마다 1회(움직임 줄이기와 무관하게 보이는 시각 신호). 소리 신호(Audio)가 있는 알림은 자막 설정과 무관하게 글자로 나온다(Settings Rule 10을 충족).

**정보 규칙**

15. **ViewFor만 그린다.** HUD는 자기 `ViewFor`(로컬 플레이어의 뷰)와 로스터 투영, 로컬 입력에서만 값을 읽는다(Information Visibility Rule 6). 상대 게이지 칸은
    고정 "?"이고 값 경로가 없다. 적 CPU의 Team 데이터는 보이지 않는다; 오프라인 아군 CPU의 Team 데이터는 보인다(Information Visibility Edge Case).
16. **수치 비공개 원칙.** 무기 수치, 딜레이 상수, 판정 경계 외의 내부 수치는 HUD에 나오지 않는다. 판정 오차(ms)는 본인에게만(Defense Rule 14).

**설정 연동**

17. 설정에서 끌 수 있는 것: 키 안내, 피해 숫자, 바람 변경 알림, 진동(Input Rule 10). 끌 수 없는 것: 턴 순서, 체력, 판정 트랙, 장외 경고, 타이머 숫자(공정성·안전).
17a. **움직임 줄이기(Settings Rule 9) 대응.**

    | 연출 | 기본 | 움직임 줄이기 |
    |---|---|---|
    | BL·BR 미끄러져 올라옴(Game Feel) | 0.15초 | 즉시 |
    | 상태 전환 페이드 | 0.15초 | 0.15초 유지(움직임 아님) |
    | 위기 가속 맥동 | 1 Hz 맥동 | 고정 굵은 테두리 |
    | 자동 발사 경고 | 2 Hz 깜박임 + 글자 | 굵은 테두리 + 글자 |
    | 바람 변경 강조, 알림 | 밝게·굵게 | 같음 |
    | 판정 트랙 표식 이동 | 움직임 | 유지(DTJ — 판정에 필요) |
    | 튜토리얼 강조(흰 점선 + 화살표 — Tutorial Rule 4a) | 점선이 흐름 | 고정 점선 + 화살표 |

    깜박임·맥동은 모두 초당 3회 이하.
17b. **HUD 판 불투명도(사용자 결정 2026-11-30).** 설정 > 화면에 슬라이더 50–100%(기본 70%).
17c. **패널 자동 투명화(Art Bible §7.2, 2026-12-02).** 탄·궤적 가이드의 화면 사각형이 HUD 판과 겹치는 동안 그 판만 불투명도 25%로 낮춘다. 판 실효 불투명도가 50% 미만인 동안 판 안 글자에 2 dp Stage Navy 85% 외곽선(아이콘 1.5 dp)을 켠다. 버튼 위치·터치 판정은 그대로. 겹침이 끝나면 120 ms 동안 원래 불투명도로 돌아오고(움직임 줄이기면 즉시) 50% 이상이 되면 외곽선을 끈다. `highContrastHud`가 켜져 있으면 이 규칙은 동작하지 않는다(판은 항상 100%).
17d. **고대비 HUD(사용자 결정 2026-12-02 — Art Bible §7).** 설정 > 화면 `highContrastHud` 토글 하나. 켜면: 판 불투명 100% + 1 dp Neutral Light 테두리(`hudOpacity` 무시), 발광 강제 끔 — **HUD와 월드(궤적·팀 마커·필드·경계 띠·판정 이펙트) 모두** No-glow base(Art Bible §8.6 `_GlowMode = 0`; `glowEffects` 저장값은 바꾸지 않음), 패널 자동 투명화(Rule 17c) 끔, 글자 외곽선 2.5/3 dp, 글자 하한 본문 14·숫자 16 dp, 아이콘 획 3 dp, 월드 라벨 뒤에 Stage Navy 판. 색조는 바꾸지 않아 색약 모드와 함께 켤 수 있다. 상시 HUD 면적 25% 제한은 유지하고, 늘어난 글자는 라벨 축약·캡션 생략으로 흡수한다.
    HUD 색(타이머 흰색·빨강, 피해 흰색·주황(⚠)·녹색(+), 장외 빨강, 위기 흰색 맥동 — 값은 Art Bible §4)은 색약 모드 팔레트(Settings Rule 6)에 포함한다.
18. **HUD 배율.** 설정에서 HUD 배율 80–120%(구역 배치는 유지). HUD 배율·글자 크기·HUD 편집 배치는 `deviceClass`별로 저장한다(Settings Rule 5a).
18a. **배율 계산과 자동 맞춤.** 판·아이콘의 그려지는 크기 = 기본 크기 × `effectiveScale`(글자 크기는 Rule 2 하한식 — `textScale` 80–150%, Settings Rule 8, `autoFit` 제외; 글자가 들어가도록 상자가 커짐),
     `effectiveScale = hudScale × elementScale(편집, 70–150%) × autoFit`(F3). `autoFit`은 1.00, 0.95, …, 0.70 중 `ValidateLayout`(F1, F2, Rule 1b, 겹침 없음)을
     통과하는 가장 큰 값이다. 0.70에서도 실패하면 편집 화면은 저장 불가, 매치 화면은 그 `deviceClass`의 기본 배치에 같은 계산을 적용한다(기본 배치는
     모든 배율·글자 조합에서 통과하도록 만든다 — AC). 해상도·안전 영역·기기 등급(Rule 1d)·배율·글자 크기가 바뀔 때만 다시 계산한다. 터치 판정 사각형은 Rule 2 하한을 유지한다.
19. **HUD 편집 화면 (사용자 결정 2026-11-12, 유지 2026-11-30).** 게임을 진행하지 않는 상태(메인 메뉴·대기 화면)에서 설정 > **"HUD 편집"** 을 누르면 편집 페이지가 열린다. 매치 중에는 열 수 없다.
    - 예시 전투 화면(내 턴, 모든 요소 표시)이 깔리고, 각 HUD **요소 묶음**(턴 순서 바, 타이머·바람·라운드 묶음, 우리 팀 목록, 상대 팀 목록, 조준 숫자, 파워 게이지,
      무기·아이템 슬롯, 딜레이, 이동량 바, 판정 트랙, 모바일 버튼 묶음)을 끌어서 **위치**를 옮기고, 모서리를 끌어 **크기**(70–150%)를 바꾼다.
    - 제약(실시간 `ValidateLayout`, 어기면 그 요소가 붉게 + 사유 글자, 저장 불가): 안전 영역 안; **카메라 안전 사각형 밖**(Rule 1b 모서리 예외만); 요소끼리
      겹치지 않음(터치 판정 사각형 포함, 간격 8 dp); 상시 HUD 면적 25% 이하(F1, 모든 HUD 상태); 터치·글자 하한(Rule 2). 판정 트랙은 y < 0.30 띠 안에서만 움직인다.
    - 위치는 **가장 가까운 화면 모서리 앵커 + 오프셋(안전 영역 비율)**으로 저장해, 화면비가 바뀌어도 요소가 가운데로 밀려들지 않는다. `deviceClass`(phone / standard — Rule 1d)별로 따로 저장(Settings Rule 5a).
    - 버튼: "기본값으로", "취소", "저장". 저장은 키 설정과 같은 곳(브라우저 저장소 → 로그인 후 계정).
20. **모바일 시점 버튼(사용자 결정 2026-11-30).** 모바일은 T 구역에 시점 버튼 1개(현재 시점 아이콘)를 두고, 누르면 6종(탱크·전체·X·Y·Z·자유)이 아래로 펼쳐진다
    (펼친 목록은 중앙 영역 위에 일시적으로 겹쳐도 됨 — 상시 요소 아님, 선택하거나 다른 곳을 누르면 닫힘). PC·웹은 T 구역 폭이 허락하면 6개를 펼친 채로 두고, 모자라면(1280 × 720 등) 같은 방식으로 접는다(키보드는 시점 키 T·O·X·Y·Z·F — Input Rule 4). 휴대폰의 아이템 슬롯도 같은 펼침 방식(Rule 1d).
    **예 (1280 × 720, PC):** T 구역 640 × 101 px — 초상화 8 × 48 + 간격 = 412, 타이머 56, 바람 56, 라운드 72, 접힌 시점 버튼 40 → 636 px ≤ 640.

**검사 진입점 (테스트용 순수 함수)**

21. `HudVisibility(baseState, overlays, mode, deviceClass, element) → Shown | Reduced | Hidden`(Rule 4 표), `ValidateLayout(layout, viewportPx, safeAreaPx, dpi, hudScale, textScale) → 위반 목록`
    (편집기·매치·AC가 같은 함수), `EffectiveScale(...)`(Rule 18a), `AlertQueue.Push/Tick`(Rule 14), `DamageNumberStyle(event) → (색, 접두어, 팀 모양)`(Rule 13).

### States and Transitions (상태와 전이)

Rule 3 표가 기준이다. 기본 상태는 Input 컨텍스트(Input Rule 2)와 같은 때 바뀌지만 더 잘게 나뉜다: Input `OwnTurn` = HUD `OwnTurn`/`Charging`, Input `OtherTurn` = HUD `OtherTurn`/`FlightMine`/`FlightOther`, Input `Spectate` = HUD `Spectate`.
overlay(`CutIn`, `DefenseShown`/`DefenseOpen`, `Paused`)는 기본 상태 위에 겹친다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Information Visibility | `ViewFor`만 읽음, 적 게이지 칸 "?" |
| Turn Delay Economy | 공개 턴 순서, 내 딜레이·예상값·예상 순위 |
| Damage, Health & Elimination | 체력, 피해 이벤트(`tick`, `relation`, 숫자), 탈락, 라운드 제한·체력 비율 % |
| Special Gauge | 우리 팀 게이지·Ready(Team), 위기 가속(F2) |
| Defense Timing Judgement | 트랙 표시 시각, `judgeOpenAt`/`judgeCloseAt`, `Open.PreRoll`, 등급·오차 |
| Field Effects | 바람 다이얼, 필드 라벨·고스트 |
| Aiming | 각도·방위·파워 숫자, 충전 잠금, 자동 발사 경고(`TURN_TICK_MAX` − 90), 포신 막힘 경고, 아이템 선택 |
| Tank Movement | 이동량 바, 장외 경고(`EDGE_WARN_M`) |
| Character & Weapon Archetypes / Items | 무기·아이템 이름·아이콘 |
| Camera System | 안전 사각형(고정, Rule 1b), `YawDeg`, 시점 버튼, 착탄 방향 화살표, `FlightReceived`/`FlightPresentationEnded` |
| Input | 터치 버튼 배치(Rules 1a, 20), `DefenseButtonRect` |
| Hit Feel & VFX | 피해 숫자 연출 소유 구분(Rule 13), 컷인 |
| Settings & Accessibility | 끄기, 배율·글자 크기, 움직임 줄이기, 자막, 색약, 판 불투명도 |
| Practice Mode / Tutorial / Menus | 연습 설정 버튼, 목표 문구, 일시정지·결과 |

## Formulas (공식)

### F1 — hud_area_budget

`ratio(state) = Σ_{e ∈ 상시 요소, HudVisibility(state, e) ≠ Hidden} area(drawnRect_e × (Reduced면 0.8²)) / area(safeArea) ≤ HUD_AREA_BUDGET (0.25)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| 상시 요소 | — | Rule 4 표의 행 | 이 GDD | 판정 트랙·알림·컷인·펼친 시점 목록·월드 표시는 제외 |
| drawnRect_e | px² | — | 배치 × Rule 18a | 그려진 사각형(터치 판정 사각형이 아님) |
| safeArea | px² | — | `Screen.safeArea` | 분모 |

**Output Range:** 0–0.25. 모든 기본 상태(`OwnTurn`이 가장 큼)에서 검사.
**Example:** 1920 × 1080(노치 없음), 기본 배치, 배율 100%: `OwnTurn` 합 456,000 px² / 2,073,600 = 0.22 → 통과. 배율 120%면 ×1.44 = 0.317 → `autoFit` 0.85
(1.2 × 0.85 = 1.02, 0.22 × 1.02² = 0.229) → 통과.

### F2 — center_and_camera_clear

`valid ⇔ ∀ HUD 요소 e(상시·비상시 모두, 펼침 목록 제외): area((drawnRect_e ∩ cameraSafeRect) \ cornerBoxes) = 0`, `cornerBoxes = {x ≤ 0.25 ∨ x ≥ 0.75} ∧ y ≥ CORNER_Y0`(PC·웹·태블릿 0.75, 휴대폰 `1 − 112 / H_dp` — 800 × 360 dp에서 0.689, 960 × 432 dp에서 0.741)
(중앙 영역은 카메라 안전 사각형 안이므로 함께 지켜진다.)

**Output Range:** 참/거짓(`ValidateLayout`).
**Example:** 기본 BL 윗변 y = 0.30은 사각형 아랫변과 맞닿기만 함 → 면적 0 → 통과. 판정 트랙을 y 0.32로 올림 → 겹침 면적 > 0 → 위반 "카메라 영역".

### F3 — effective_scale

`effectiveScale = hudScale × elementScale × autoFit`, `autoFit = max{ a ∈ {1.00, 0.95, …, 0.70} : ValidateLayout = ∅ }`

**Output Range:** 0.8 × 0.7 × 0.7 = 0.392 – 1.2 × 1.5 × 1 = 1.8(판·아이콘). 글자는 Rule 2 글자 하한식(`autoFit` 제외), 터치 판정 사각형은 Rule 2 하한(48 / 72 dp)으로 따로 잡는다.
**Example:** 위 F1 예시 → 0.85.

## Edge Cases (예외 상황)

- **4:4에서 팀 목록이 길어짐**: 4줄 고정(Rule 7), 넘치면 이름 말줄임.
- **세로로 돌린 모바일**: 가로 고정 — 세로면 "가로로 돌려 주세요" 안내만(Menus).
- **작은 창(1280 × 720 이하)·큰 글자**: Rule 18a 자동 맞춤이 처리한다(특별 규칙 없음).
- **알림이 겹침**: Rule 14 큐(최대 2개 보임, 판정은 버리지 않음).
- **아군이 모두 탈락하고 나만 남음**: 우리 팀 목록 그대로, 탈락자 회색 ✕.
- **관전 중(`Spectate`)**: Rule 4 표의 Spectate 열(순서·타이머·라운드·팀 목록·바람·시점·설정만).
- **방어와 내 턴이 겹침**: 겹치지 않는다. 판정은 비행 중에만 열리고, 연습 표적 사격도 내 `OwnTurn` 전에 `FlightOther`로 재생된다(Rule 3 흐름).
- **편집한 배치가 새 기기·화면비에서 깨짐**: 앵커 저장(Rule 19) 후 Rule 18a; 그래도 실패하면 기본 배치.
- **필살기 컷인 끄기**: `CutIn` overlay가 생기지 않는다.

## Dependencies (의존성)

**상위 (Upstream):** Turn Delay Economy, Field Effects, Damage, Health & Elimination, Defense Timing Judgement, Special Gauge, Information Visibility, Aiming, Tank Movement, Camera, Input, Settings & Accessibility.

**하위 (Downstream):** Settings & Accessibility(끄기·배율·불투명도), Tutorial(요소 강조·목표 문구), Practice Mode/Menus(연습 설정 버튼), Art Bible(UI 스타일·색약 팔레트), `design/ux/hud.md`.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-30 반영):**
- Information Visibility AC — "enemy gauge shown as '?'; no delay slot exists except your own".
- Camera Rule 16a·Tuning — 안전 사각형은 고정 상수, HUD 편집 제약이 지킨다; `DefenseButtonRect`는 HUD가 준다.
- Input Rule 7 — 모바일 시점 버튼 1개 + 펼침(Rule 20).
- Settings Rule 1 화면 탭 — HUD 판 불투명도 50–100%; Rule 9 — UI 연출 대응은 HUD Rule 17a.
- Tutorial V/A — 목표 문구 위치는 C 구역 위쪽 줄(알림 위, 튜토리얼 동안 상시 — 휴대폰 T 띠가 좁으므로).
- Settings Rule 6 — 팔레트 대상에 HUD 색; Rule 10 — 중요 소리 신호는 자막 설정과 무관하게 글자(HUD Rule 14); reduce_motion_override의 "UI 연출" = HUD Rule 17a 표.
- Camera Rule 16a — 휴대폰 사각형은 HUD Rule 1d의 dp 여백.
- Registry — `hud_area_budget`, `hud_fade_ms`, `hud_alert_ms`, `camera_safe_rect`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `HUD_AREA_BUDGET` | 0.25 | 0.20–0.30 | gate | 상시 HUD 면적 상한 |
| 중앙 영역 / 카메라 안전 사각형 | x 0.25–0.75 × y 0.30–0.75 / x 0.10–0.90 × y 0.30–0.86 | 고정 | gate | 화면 가운데 비움(Camera 16a) |
| `HUD_FADE_MS` | 150 | 0–300 | feel | 상태 전환 페이드 |
| 줄인 표시(○) | 크기 0.8 · 불투명도 50% | 0.6–0.9 / 30–70% | feel | 덜 중요한 요소 |
| `ALERT_MS` / 대기 버림 | 1,000 ms / 2,000 ms | 1,000–3,000 | feel | 알림 표시 시간(설정 1–3초) |
| 타이머 경고 | 남은 600 / 300 tick | 300–900 / 120–420 | feel | 굵은 링·빨강 |
| 자동 발사 경고 | `turnTick` ≥ `TURN_TICK_MAX` − 90(기본 1,710) | Aiming Rule 8 | — | Aiming 소유 |
| HUD 배율 / 편집 크기 / autoFit 하한 | 80–120% / 70–150% / 0.70 | — | gate | Rule 18a |
| 글자 하한 | 본문 12 dp / 숫자 14 dp | 10–16 | gate | 가독성 |
| 팀 목록 줄 높이 | 28 dp × 글자 배율 | 24–36 | feel | 4:4 |
| 판 불투명도 | 70% (50–100) | — | access | 고대비 대용 |
| 깜박임·맥동 | 2 Hz / 1 Hz | ≤ 3 Hz | access | 섬광 기준 |

## Visual/Audio Requirements (시각/청각 요구사항)

- HUD는 반투명 어두운 판(불투명도 설정) + 고채도 강조색(팀색: 우리 청록, 상대 분홍 — 프로토타입) + 팀 모양(원 / 삼각형). 색만으로 전달하지 않는다(Settings Rule 7).
- 기본 불투명도에서 판 위 글자 대비 ≥ 4.5:1, 아이콘 ≥ 3:1(Art Bible에서 검증).
- 타이머 5초 이하 째깍, 판정·연속 턴 효과음(Audio) — 모두 글자 알림이 함께 있다(Rule 14).

## UI Requirements (UI 요구사항)

이 GDD 자체가 UI 요구사항이다. UX 상세 명세(픽셀 배치, 글꼴, 애니메이션)와 구현 경로(UI Toolkit 화면 HUD — 물리 크기 기준, `Screen.safeArea`; 월드 표시 경로; 웹 dpi 대체)는
`/ux-design` 단계의 `design/ux/hud.md`와 구현 ADR에서 고정한다. 글꼴 기호: `· × … ∞ ○ △ ◆`; 스프라이트: ⚠ ✕ 착탄 버스트(`ico_hit`)·↑ ↓(버프·너프 전용)·방향 셰브론 ›·아이템 테두리(Art Bible §7.4)(엔진 API는 `docs/engine-reference/unity/VERSION.md`로 확인).

## Game Feel (게임 감각)

- 내 턴이 오면 BL·BR이 아래에서 미끄러져 올라오고(0.15초), 상대 턴에는 내려가 화면이 넓어진다 — "내 차례"가 몸으로 느껴지게(움직임 줄이기면 즉시, "내 차례" 알림은 항상).
- 방어 순간 트랙 외 모든 것이 즉시 줄어든다 — 손과 눈이 판정에만.

## Cross-References (상호 참조)

- `design/gdd/information-visibility.md` — Rules 3, 6, Edge Cases, UI notes
- `design/gdd/turn-delay-economy.md` — Rules 10–13
- `design/gdd/defense-timing-judgement.md` — Rules 2a, 9, 9a, 11a, 11b, 14, States, UI 요구사항
- `design/gdd/special-gauge.md` — Rules 11, F2, UI
- `design/gdd/damage-health-elimination.md` — Rules 9, 13, UI 요구사항
- `design/gdd/aiming.md` — Rules 3a, 4, 5, 8, 11, 13
- `design/gdd/tank-movement.md` — Rule 13
- `design/gdd/input.md` — Rules 2, 7, 8, 9, 10
- `design/gdd/camera.md` — Rules 6, 10a, 11a, 12, 16, 16a
- `design/gdd/hit-feel-vfx.md` — Rules 12, 14
- `design/gdd/settings-accessibility.md` — Rules 1, 5a, 6–10
- `design/gdd/field-effects.md`, `design/gdd/items.md`, `design/gdd/character-weapon-archetypes.md` — Rule 11
- `design/gdd/practice-mode.md` — Rules 7, 15; `design/gdd/tutorial.md` — V/A; `design/gdd/menus-local-lobby.md` — Rule 8; `design/gdd/audio.md`
- `design/gdd/deterministic-simulation-core.md` — Rules 4a, 11, 15

## Acceptance Criteria (인수 기준)

검사 AC는 Rule 21 순수 함수로 한다. 픽스처(해상도, dpi): PC 1920 × 1080 @ 96, PC 1280 × 720 @ 96, 웹 1920 × 1080 @ devicePixelRatio 2(192), 태블릿 2048 × 1536 @ 264,
휴대폰 2400 × 1080 @ 400(960 × 432 dp) + 노치 인셋 왼쪽 80 px, 휴대폰 최소 1600 × 720 @ 320(800 × 360 dp).

**Rules 1–2, 18a, F1–F3 — 배치**
- **GIVEN** 각 픽스처 × hudScale {80, 100, 120}% × textScale {80, 100, 150}%, 기본 배치, **WHEN** `ValidateLayout`, **THEN** 위반 없음(필요하면 `autoFit` < 1), 모든 기본 상태에서 F1 ≤ 0.25.
- **GIVEN** 1920 × 1080, 배율 120%, 기본 배치, **THEN** `autoFit` = 0.85, F1(`OwnTurn`) ≈ 0.229.
- **GIVEN** 휴대폰 픽스처 2개, hudScale 80%, textScale 80%, autoFit 0.70, **THEN** 모든 버튼의 터치 판정 사각형 ≥ 48 dp, 충전·방어 ≥ 72 dp, 서로 겹치지 않고 간격 ≥ 8 dp; 숫자 글자 ≥ 14 dp, 본문 ≥ 12 dp(하한에서 멈춤).
- **GIVEN** 휴대폰 800 × 360 dp, 4:4, textScale 150%, **THEN** Rule 1d 표의 모든 칸이 가용 크기 안에 들어가고(팀 타일 96 × 52 dp, 모서리 상자 200 × 112 dp, T 띠 460 ≤ 464 dp) `ValidateLayout` 위반이 없다; 글자는 150% 그대로(이름은 타일에 없고 팝업으로).
- **GIVEN** 휴대폰 800 × 360 dp, TL 팀 목록 상자 y 0.689–1, x 0–0.25, **THEN** 카메라 사각형(x 0.21–0.79)과의 겹침 x 0.21–0.25 × y 0.689–0.844는 `cornerBoxes`(`CORNER_Y0` = 1 − 112/360 = 0.689) 안이라 F2 위반이 아니다; 같은 상자를 PC 기준(`CORNER_Y0` 0.75)으로 검사하면 위반이다.
- **GIVEN** 휴대폰 4:4, 우리 팀원 위기 가속 + 상대 게이지 10,000, **THEN** 그 우리 타일 상태 칸에 "×1.5"(Ready면 READY가 우선), 상대 타일 2줄은 "?"이고 값 바인딩이 없다.
- **GIVEN** 휴대폰 4:4, T 띠의 "+4", **WHEN** 누름, **THEN** 8명 전체 순서가 펼쳐진다(일시 목록, F1·F2 제외).
- **GIVEN** textScale 150%, autoFit 0.80이 필요한 배치, **THEN** 판·아이콘은 0.80배, 글자는 `max(하한, 기본 × 1.5 × hudScale × elementScale)` 그대로.
- **GIVEN** 노치 픽스처, **THEN** 모든 요소가 `safeArea` 안이고 정규 좌표가 안전 영역 기준이다.
- **GIVEN** 휴대폰 960 × 432 dp(노치 인셋 없음), **THEN** 카메라 사각형 = (168/960, 1 − 168/960, 144/432, 1 − 56/432) = (0.175, 0.825, 0.333, 0.870)(안전 영역 기준); Camera의 맞춤 중심·폭·높이는 이 값에서 계산된다(Camera Rule 16a, F5 — 중심 (0.5, 0.602), 폭 0.65, 높이 0.537). **GIVEN** 같은 휴대폰 + 왼쪽 노치 80 px(안전 영역 2,320 px = 928 dp), **THEN** x0 = 168/928 ≈ 0.181, x1 ≈ 0.819. **GIVEN** PC 기본 배치, **THEN** HUD가 Camera에 주는 사각형은 (0.10, 0.90, 0.30, 0.86)이고, 기본 BL·BR·C 윗변(y 0.30)은 맞닿기만 해 위반이 아니며, 카메라 사각형과 겹치는 요소는 TL·TR 모서리 상자 안뿐이다; `DefenseButtonRect`는 그려진 큰 버튼을 덮는 ≥ 72 dp 사각형이다.

**Rules 3, 3a, 4 — 상태와 재생**
- **GIVEN** Rule 4 표의 각 (상태, 요소), **WHEN** `HudVisibility`, **THEN** 표와 같다(표 기반 단위 테스트); overlay `DefenseShown`이면 트랙·큰 버튼 외 모두 Reduced.
- **GIVEN** 상대 비행에서 내 판정, `TRACK_DISPLAY_SCALE` 1.5, 기준 착탄이 `playbackAnchor` + 3,000 ms, **THEN** `DefenseShown`은 기준 착탄 − 1,800 ms에 즉시(페이드 0) 시작하고, 방어 버튼은 `judgeOpenAt`부터 `Judged` 때까지만 활성.
  **GIVEN** 짧은 비행(기준 착탄이 `playbackAnchor` + 800 ms)과 필살기 컷인, **THEN** `DefenseShown`은 `playbackAnchor`(컷인 끝)에 시작하고 `CutIn`과 겹치지 않는다.
- **GIVEN** 온라인에서 내 `Fire` 전송 후 `FlightReceived`까지 300 ms, **THEN** 그동안 `FlightMine`(입력 잠금, 큰 버튼 ○, "발사됨"), 체력·순서 값은 그대로.
- **GIVEN** 이동 중 절벽 낙하 200(relation `Self`)로 턴을 넘김, **THEN** 체력 바와 "낙하 −200"(주황 + "⚠")은 그 턴의 Finalize를 받는 즉시 바뀐다.
- **GIVEN** 다탄 비행(12발 중 5발이 나에게), **THEN** 내 판정은 하나이고 `DefenseShown`은 한 번 열린다. **GIVEN** 관전 기기, 한 비행에 판정 대상 3명, **THEN** 정산 뒤 등급 표시 3개가 모두 차례로 보인다(버림 없음).
- **GIVEN** 적에게 1,000 피해를 주는 비행, **WHEN** 재생, **THEN** 적 체력 바는 그 피해 이벤트의 재생 tick 전에는 바뀌지 않고, 턴 순서 바·게이지는 `FlightPresentationEnded`까지 이전 값이다.
- **GIVEN** 필살기 컷인 켬, **THEN** `CutIn` 동안 모든 HUD가 Reduced; 컷인 끔이면 `CutIn` 상태가 없다.
- **GIVEN** 연습 매치, **THEN** 타이머·딜레이·고스트·자동 발사 경고가 없고 연습 설정 버튼이 있다; 표적 사격이 예정되면 상태가 `FlightMine` → `FlightOther` + `DefenseShown` → `OwnTurn` 순서다.

**Rules 5–12 — 요소**
- **GIVEN** 2:2 온라인, 상대 게이지 5,000, **WHEN** HUD 트리 검사, **THEN** TR 상대 줄의 게이지 노드는 고정 "?"(PC·웹은 글자, 휴대폰은 "?" 아이콘 — 둘 다 노드 속성 `hiddenValue = true`로 검사)이고 값 바인딩이 없으며, 내 `ViewFor`에 상대 게이지 필드가 없다; 누구의 딜레이 칸도 TR·TL에 없다; 우리 팀 게이지는 내림 %로 있다.
- **GIVEN** 아군 게이지 10,000, **THEN** TL에 그 아군 "READY" 배지; "필살기 준비" 알림은 내 Ready에만.
- **GIVEN** 내 턴, **THEN** 딜레이 영역에 숫자 2개(✕ / 착탄 버스트)만 있고 "+60" 같은 항목 문자열이 없으며, 턴 순서 바에 아이콘 붙은 고스트 초상화 2개; **GIVEN** 남의 턴, **THEN** 숫자 1개(내 현재 딜레이).
- **GIVEN** `turnTick` 1,199 / 1,200 / 1,499 / 1,500, **THEN** 타이머 기본 / 굵은 링(흰색) / 굵은 링(흰색) / 빨강, 남은 초 숫자는 항상 보임; `turnTick`이 1,498 → 1,501로 한 프레임에 뛰어도 그 프레임에 "5초" 알림 1회.
- **GIVEN** `turnTimePct` 150 매치, `turnTick` 2,399 / 2,400, **THEN** "5초" 알림 없음 / 있음, 타이머는 tick 0에서 45초 표시.
- **GIVEN** 충전 중 `turnTick` 1,709 / 1,710(턴 시간 넉넉히: 2,609 / 2,610), **THEN** 자동 발사 경고 없음 / 있음(깜박임 ≤ 3 Hz + "자동 발사" 글자).
- **GIVEN** 우리 팀원 체력 30%, 팀 체력 비율 동률(Special Gauge F2 참), **THEN** "×1.5" 아이콘 + 맥동; 움직임 줄이기면 맥동 없이 굵은 테두리.
- **GIVEN** 라운드 제한 25, 현재 라운드 22 / 23(남은 4 / 3 = L − n + 1), **THEN** 강조 없음 / 강조 + 팀 체력 비율 %; 연습이면 라운드 표시 없음.
- **GIVEN** 내 탱크가 가장자리에서 5.0 m / 5.1 m, **THEN** 장외 경고(띠 + 화살표 + 글자) 있음 / 없음.

**Rule 13 — 피해 숫자**
- **GIVEN** 1:1, 내 사격이 적을 맞힘(relation `Enemy`), **THEN** 흰색, 접두어 없음, 삼각형 표식.
- **GIVEN** 2:2, 적의 사격이 내 아군을 맞힘(relation `Enemy`), **THEN** 흰색, 원 표식.
- **GIVEN** 2:2, 내 사격이 내 아군을 맞힘(relation `Ally`), **THEN** 주황 + "⚠", 원 표식.
- **GIVEN** 적 사격으로 생긴 정착 낙하 270이 내 탱크에(relation `Enemy`, Damage Rule 9), **THEN** "낙하 −270" 흰색 + 원; **GIVEN** 내가 몰고 간 절벽 낙하(relation `Self`), **THEN** 주황 + "⚠".
- **GIVEN** 수리 키트 375 회복, **THEN** 녹색 "+375". **GIVEN** 설정에서 피해 숫자 끔, **THEN** 숫자는 사라지고 체력 바는 그대로.

**Rules 14, 17 — 알림·설정**
- **GIVEN** 같은 프레임에 판정 PERFECT, 탈락, 바람 변경, **THEN** 판정은 고정 자리, 탈락과 바람이 큐의 두 줄로 보인다; 바람 변경이 2초 넘게 밀리면 버려진다.
- **GIVEN** 소리 끔·자막 끔, **THEN** "내 차례", "5초", "장외 주의"가 글자로 보인다.
- **GIVEN** 판정 트랙·턴 순서·체력·장외 경고·타이머 숫자, **THEN** 설정에 끄는 항목이 없다.
- **GIVEN** 움직임 줄이기, **THEN** Rule 17a 표대로(미끄러짐 즉시, 맥동·깜박임 없음, 트랙 표식은 움직임).
- **GIVEN** 판 불투명도 50% / 100%, **THEN** HUD 판 알파 0.5 / 1.0, 배치 검사 결과는 같다. (대비 ≥ 4.5:1은 판 불투명도 50%와 ○ 상태에서도 — Art Bible 확정 뒤 검증.)

**Rule 19 — HUD 편집**
- **GIVEN** 메인 메뉴, **WHEN** 바람·타이머 묶음을 BL 위쪽으로 옮기고 저장, **THEN** 다음 매치에서 그 위치(모서리 앵커 + 오프셋); 16:9 → 21:9로 바꿔도 같은 모서리 기준 위치.
- **GIVEN** 편집 중 요소를 y 0.40으로 끎 또는 판정 트랙을 y 0.32로, **THEN** 붉게 + "카메라 영역" 사유, 저장 비활성.
- **GIVEN** 편집 중 무기 슬롯을 150%로 키워 F1 > 0.25, **THEN** "면적 초과", 저장 비활성.
- **GIVEN** 매치 중, **THEN** 설정 창의 HUD 편집 항목이 비활성("게임 밖에서 수정").

**Rule 20 — 모바일 시점 버튼**
- **GIVEN** 휴대폰, **THEN** T 구역에 시점 버튼 1개, 아이템은 "아이템" 버튼 1개(누르면 슬롯 1–5 펼침); 누르면 6종이 펼쳐지고 하나를 고르거나 다른 곳을 누르면 닫힌다; 펼친 목록은 F1·F2 검사에서 빠진다.

## Open Questions (미해결 질문)

- ~~팀 목록 위치·바람 다이얼 붐빔~~ → 결정(2026-11-30): 바람 다이얼을 T 구역 타이머 옆으로.
- ~~4:4 턴 순서 바 길이~~ → 8명, 폭이 모자라면 앞 5명 + "+N"(Rule 5).
- ~~색약 대응~~ → Settings Rule 6(팀 모양 원·삼각형) 반영(Rules 5, 7, 13).
- ~~정식 고대비 HUD~~ → 결정(2026-12-02): `highContrastHud` 토글(Rule 17d, Art Bible §7).
- **UI 프레임워크·웹 dpi 경로** — 구현 ADR에서 고정(UI Requirements).
