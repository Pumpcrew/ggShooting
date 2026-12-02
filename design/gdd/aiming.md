# 조준 (Aiming)

> **상태 (Status)**: Approved (first review 2026-11-23 NEEDS REVISION; revised; reduced-scope check fixes applied 2026-11-23)
> **작성 (Author)**: user + Claude (systems-designer review)
> **최종 수정 (Last Updated)**: 2026-11-23
> **최종 검증 (Last Verified)**: 2026-11-23
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 2 (No Idle Turn), Pillar 4 (Readable Chaos)

## Summary (요약)

조준은 각도·방위·무기(·아이템)를 맞추고, **발사 키를 누르고 있는 동안 파워가 차오르다가 떼는
순간 발사**되는 포트리스식 입력이다(사용자 결정 2026-11-12). 파워는 입력 이벤트의 정수 ms로
재므로 프레임률과 무관하다(2026-11-23). 궤적 가이드는 **모드별로 다르다**: 연습·AI 대전은 길고
바람·필드를 반영하고, 온라인 대전은 짧고 중력만 반영한다. 상대 턴에는 각도·방위·무기를 미리
준비할 수 있다.

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Deterministic Simulation Core, Ballistics, Input, Character & Weapon Archetypes, Information Visibility`

## Overview (개요)

조준은 플레이어 실력이 가장 직접적으로 드러나는 시스템이다(Pillar 1). 3D이므로 2D
포트리스의 "각도 + 파워"에 **방위(좌우 회전)** 가 더해지고, 다중 카메라(Camera System)로
X/Y/Z 축과 전체 시점을 오가며 확인한다. 파워는 포트리스처럼 **충전식**이라 "얼마나 오래
누를지"의 손감각이 실력이 된다. 이 GDD는 조준 값의 범위와 해상도, 입력 방식, 충전 규칙,
아이템 선택, 궤적 가이드, 미리 준비(pre-aim), 선택 동기화, 그리고 시뮬레이션에 넘기는 `Fire`
명령의 형식을 정한다. 카메라 조작과 기기별 키 배치는 Camera System과 Input이 정한다.

## Player Fantasy (플레이어 판타지)

"쏘고, 보고, 고친다." 지난 파워 눈금보다 조금 더 누를지 덜 누를지, 직전 탄의 잔상과 비교해
방위를 얼마나 틀지 — 한 발마다 손이 기억하는 사수. 가이드가 짧은 온라인에서도 내 손감각으로
맞히는 것이 이 게임의 실력이다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**조준 값**

1. **값과 범위.** 각도 0.0–89.0°, 방위 0.0–359.9°(X–Z 평면, 0 = +X, 위에서 볼 때 반시계),
   파워 5.0–100.0. 세 값 모두 **0.1 단위**로 양자화해 `Fire` 명령에 정수(×10)로 담는다
   — 결정론과 네트워크 크기를 위해서다.
2. **각도·방위 조작.** 키보드 한 번 누름 = 1°, Shift와 함께 = 0.1°, 누르고 있으면 반복
   (Input이 반복 속도 정의). 모바일은 드래그(조준 패드)와 ±0.1° 미세 버튼. 방위는 0°/360°에서
   이어진다. 조작은 포신에 즉시 반영된다 — 포신 방향은 아군에게 0.1°, 적에게 1°로 반올림되어
   보인다(Information Visibility Rules 3–4).
3. **무기 선택.** 1 주무기 · 2 보조무기 · 3 필살기. 필살기는 `gauge = 10,000`일 때만 고를 수 있다
   (Special Gauge Rule 9); 미리 준비 중 필살기를 골라 두었는데 내 턴 시작 때 게이지가 가득이 아니면
   주무기로 되돌린다(방어 코드 — 게이지는 내 필살기로만 줄어들므로 정상 흐름에서는 일어나지 않는다; 게이지가 10,000이면
   미리 준비 중에도 고를 수 있다, Special Gauge Rule 9). 선택은 Team 정보다.
3a. **아이템 선택 (2026-11-23).** 내 턴의 `Aiming` 상태에서만 쓴다(한 턴 하나 — Items Rule 4).
   - **공격형·텔레포트**는 아이템 키로 고르거나 해제하고(토글), 고른 아이템은 `Fire.itemSlot`에 실린다(Items Rule 5).
   - **정밀 조준**(공격형)만은 예외로, 아이템 키를 누르는 즉시 `UseItem`으로 쓰고 소모된다(사용자 결정 2026-11-23 — 골라서 가이드만 보고 해제하는 무료 이용을 막는다). 딜레이 추가분은 공격형 그대로(+10%)이고, 그 턴에는 다른 아이템을 쓸 수 없다.
   - **방어형·이동형(텔레포트 제외)**은 아이템 키로 바로 `UseItem`을 보낸다(발사 전에만 — Items Rule 4).
   - 이미 아이템을 썼거나 골랐으면 다른 아이템은 고를 수 없다(HUD가 비활성으로 표시).
   - 충전 중에는 아이템 선택·해제·`UseItem`도 잠긴다(Rule 5).
   - 무기나 아이템 선택이 바뀌면 가이드(Rule 12)와 딜레이 예상값(`DelayPreview`, Turn Delay Rules 12–13)을 다시 계산한다(Rule 16).
   - 미리 준비(Rule 15)에서는 아이템을 고를 수 없다.

**파워 충전 (사용자 결정)**

4. **누르면 충전, 떼면 발사.** 내 턴에 발사 키(키보드 Space, 모바일 발사 버튼)를 누르는 순간
   파워가 5.0에서 시작해 `CHARGE_RATE`(초당 40)로 오른다. 키를 떼는 순간의 파워로 즉시
   발사한다(F1). 100에 닿으면 100에 머문다. **토글 충전 옵션**(설정 > 조작, 사용자 결정 2026-11-23,
   모든 모드 허용): 켜면 한 번 눌렀다 떼면 충전이 시작되고, 다시 누르는 순간 발사한다(시각은 두 번째
   누름 이벤트). 충전 속도와 공식은 같다. `CHARGE_RATE`는 모든 기기·모드에서 하나의 값이다.
5. **충전 중 조작 잠금.** 충전 중에는 **각도·방위·무기·아이템을 바꿀 수 없고 이동도 할 수 없다**
   (사용자 결정 2026-11-12 — 포트리스처럼 조준을 먼저 끝내고 충전한다). 충전 중 이 입력들은 무시된다.
6. **이동과 충전.** 충전은 **마지막으로 보낸 `MoveInput`이 `Stop`일 때만** 시작한다(코어는 활성
   `MoveInput`을 다음 명령의 tick까지 진행한다 — 코어 Rule 4a). 이동 키를 떼는 프레임에 발사 키를
   누르면 `MoveInput(Stop, t)`을 먼저 보내고 충전을 시작한다. 이동 키를 누르고 있는 동안의 발사 키는
   무시한다. 턴이 바뀌는 순간 눌려 있던 발사 키는 떼었다가 다시 눌러야 인식한다(Input Rule 3).
7. **충전 취소.** 충전 중 취소 키(Esc / 모바일 취소 버튼)를 누르면 발사하지 않고 파워가
   초기화된다. 턴 비용은 생기지 않는다. 창이 포커스를 잃어도 충전은 취소된다(Input Rule 13). 연습
   매치의 `TurnRestart`(Practice Mode Rule 7)도 진행 중인 충전을 취소한다.
8. **마감 자동 발사 (사용자 결정 2026-11-23).** 충전 중 턴 시계가 `TURN_TICK_MAX − AUTO_FIRE_MARGIN`
   (1,800 − 30 = **1,770**, 0.5초 전; `TURN_TICK_MAX`는 매치의 `turnTickMax` — 턴 시간 넉넉히면 2,700 − 30 = **2,670**, Settings Rule 11a) 이상이 된 첫 프레임에 클라이언트가 그 순간 파워로 `Fire`를 보낸다(시간초과가
   아니라 발사로 친다). `turnTick`은 그 프레임의 턴 tick(`max(autoFireTick, 현재 tick)`, ≤ `TURN_TICK_MAX` — 프레임당 최대 4 tick이 오르므로
   기본 1,770–1,773, 넉넉히 2,670–2,673일 수 있다)이고 `heldMs`는 그 프레임 시각 − 누름 이벤트 시각이다. `autoFireTick` 이후에 충전을 시작하면
   그 즉시 그 tick으로 5.0 발사된다.
   HUD는 충전 중 1,710 tick(`TURN_TICK_MAX` − 90 — 턴 시간 넉넉히면 2,610; `TURN_TICK_MAX`는 매치의 `turnTickMax`, 코어 Rule 4a)부터 자동 발사 경고를 띄운다. 로컬 권위는 같은 프레임 큐의 `Fire`를
   `Timeout`보다 먼저 처리한다. 온라인 지연 유예(마감 전 tick이 찍힌 `Fire`를 얼마나 기다리는지)는
   Network Turn Sync가 정한다. 충전하지 않은 채 마감이면 Turn Delay의 시간초과(`Timeout`, 코어 Rule 4a).
   연습 매치에는 `Timeout`이 없으므로(코어 Rule 15) 자동 발사도 없다.
9. **지난 파워 표시.** 파워 게이지에 **내가 직전 사격에 쓴 파워**를 눈금으로 표시한다(포트리스
   방식). 수락된 `Fire`(자동 발사·텔레포트 포함)에서만 갱신하고, 무기 슬롯과 무관하게 값 하나이며,
   매치가 끝나면 지운다. 아직 쏜 적이 없으면 파워 50.0(`powerTenths` 500). Team 정보(사용자 결정 2026-11-23 —
   충전 전 가이드를 아군도 그리려면 필요하고, 충전 중 파워는 이미 Team이다; Information Visibility).
10. **충전 시간 측정.** 충전 시간은 **입력 이벤트 타임스탬프의 정수 ms 차이**로 잰다(Input Rule 11 —
    Unity Input System 이벤트 시각, 웹 `timeStamp`; 프레임 시각이 아님). 충전 중 게이지 표시도 같은 식을
    매 프레임 현재 시각으로 계산한다. 이벤트 시각(초, double)은 `heldMs = floor((releaseSec − pressSec) × 1000)`으로
    바꾼다(뺀 뒤 한 번 내림). 자동 발사는 Rule 8. **명령 tick:** 한 프레임에 만든 명령은 그 프레임의 `AdvanceTo`보다
    먼저 제출하고, `turnTick`은 그 프레임에 들어올 때의 턴 tick 이상·새 턴 시계 이하로 찍는다(코어 Rule 4a의
    워터마크를 넘지 않게). 서버는 범위(50–1000)만 검증한다(각도·방위와 같은 수준의 신뢰). 같은 파워를 정확히
    반복하는 매크로는 알려진 한계이며, Network Turn Sync의 이상 탐지가 같은 `powerTenths` 반복 빈도를 본다.

**궤적 가이드 (사용자 결정: 모드별)**

11. **가이드 종류와 결정 순서.** 이번 턴에 그릴 가이드(`effectiveGuide`)는 다음 순서로 정한다(앞이 우선):

    1. **정밀 조준**(Items, 이번 턴): 안내형 `GUIDE_TICKS_PRECISION` 150 tick, 가이드 끔 모드에서도 켜짐.
    2. **튜토리얼 단계 데이터·힌트**(Tutorial Rule 9, F `hintLevel` 2 = 안내형 90 tick): 표시용 덮어쓰기이며 `guideMode` 검증과 무관하다.
    3. **`guideMode`**(Match Setup Rule 1, 매치 내내 고정, Public):

    | 모드 | `guideMode` | 길이 | 반영 요소 |
    |---|---|---|---|
    | 로컬 AI 대전(연습 아님) | Assist 고정 | `GUIDE_TICKS_ASSIST` 90 tick(1.5초) | 중력 + 바람 + 토네이도 + 증폭 표시 + 착탄 표시 |
    | 연습(사격장·튜토리얼 단계 1–4·선택 강좌 A–E) | 플레이어 선택(기본 Assist; 튜토리얼은 단계 데이터, 없으면 Assist) | 선택에 따름 | 선택에 따름 |
    | 온라인 매칭(일반·랭크) | Competitive 고정 | `GUIDE_TICKS_COMPETITIVE` 36 tick(0.6초) | 중력만(바람·필드 미반영), 착탄 표시 없음 |
    | 온라인 친선전(사설 방) | 방장이 시작 전에 선택: Assist / Competitive / Off(기본 Competitive) | 선택에 따름 | 선택에 따름 |

    친선전 방 설정 화면에 **가이드 노출 설정 UI**를 둔다(사용자 결정 2026-11-12). 설정은 매치
    시작 전에 정해지고 매치 중 바뀌지 않으며, 모든 참가자에게 같다(Public, 대기실에 표시).

    모든 모드에서 필드 휨은 가이드 외에도 규칙·경계 링·**내 직전 탄 궤적 잔상**으로 읽는다 — 쏘고,
    휨을 보고, 고치는 포트리스식 학습(Field Effects Game Feel; 2026-11-18 사용자 결정 — 잔상은 MVP 전 모드).
    잔상은 내 수락된 `Fire`의 선두 탄(Ballistics Rule 17) 전체 궤적이며, 내 다음 발사까지 남고 서서히
    옅어진다(Self, 로컬 표시). 연습의 표적 사격(`TargetFire`) 탄은 잔상에 남기지 않는다.

12. **계산과 그리기.** 가이드는 Ballistics `PredictPath(shot, ticks, includeFields, buffer)`(Rule 16 —
    호출자 버퍼, 할당 0; 버퍼 크기는 `max(GUIDE_TICKS_*)`)로 그린다.
    - 안내형: `includeFields = true`, 결과의 `count`까지 그리고, **탄이 `ticks` 안에 착탄할 때만** 착탄 지점에 표식(정밀 조준 150 tick도 같음 — Items Rule 1, 사용자 결정 2026-12-02). 관통탄은 `endPoint`까지
      그리고 지형 속 구간은 점선, `pierceEntry`에 "관통 소진" 표식(Ballistics Rule 16).
    - 경쟁형: `includeFields = false`, 바람 0. **`count`까지만 그리고 착탄 표식은 달지 않는다**(사용자 결정
      2026-11-23 — 0.6초 안의 충돌은 화면에서도 보이므로 더 새는 정보가 거의 없다).
    - 끔: 선은 그리지 않지만, 포신 막힘 경고(Rule 13)를 위해 `PredictPath(shot, 0, …)`를 호출해
      `blocked`만 읽는다.
    - 이번 사격에 쓸 아이템(관통탄·윈드 브레이커·텔레포트)을 반영한다(Ballistics Rule 16).
    - 다연발 무기는 패턴의 **선두 탄**(Ballistics Rule 17) 하나만 그린다.
    - **다시 계산하는 때:** 각도·방위·파워(`powerTenths`)·무기·아이템·내 탱크 위치가 바뀌었을 때, 다른 탱크가
      움직였을 때(미리 준비 중 상대 이동), 지형이나 필드가 바뀌었을 때(턴 시작). 그 밖에는 이전 결과를 다시 그린다(매 프레임 계산하지 않음).
    - 충전 전에는 지난 파워(Rule 9)로, 충전 중에는 차오르는 파워로 그린다.
    - 실제 비행과 같은 코드라 안내형 가이드는 같은 빌드(로컬·오프라인)에서 실제 궤적과 정확히
      겹친다. 온라인에서는 서버와 클라이언트 런타임이 다를 수 있어(코어 Rule 10) 착탄점이 미세하게
      다를 수 있고, 재생은 서버 착탄 기록에 맞춘다(Ballistics Rule 11).
13. **포신 막힘 경고.** 패턴의 탄 중 하나라도 발사 점검에서 막히면(Ballistics Rule 5, `PredictPath`가
    막힌 탄 수를 알려 줌) "포신 막힘" 경고를 표시한다. 텔레포트를 골랐으면 문구는 "텔레포트 실패"
    (아이템이 소모됨 — Items F4). 경고는 내 포신에 대한 Self 정보라 가이드 모드와 상관없이(끔 포함)
    항상 보인다.
14. **가이드 공개 범위.** 가이드 선·각도·방위 숫자·충전 중 파워는 Team 정보(Information Visibility
    Rule 3): 아군은 보고 적은 보지 못한다. 로컬 매치는 사람이 한 명이므로(Match Setup `TooManyLocal`)
    아군 CPU의 가이드는 그리지 않는다. CPU의 내부 시험 사격은 가이드와 무관하다(CPU AI).

**미리 준비 (Pre-aim)**

15. 다른 참가자의 턴에는 각도·방위·무기를 미리 바꿔 둘 수 있다(컨셉 결정). 파워와 아이템은 미리
    준비하지 않는다. 미리 준비 중에도 가이드(내 현재 위치 기준, 지난 파워)를 그린다(Team). 미리 준비한
    포신 방향은 실시간으로 보인다(Information Visibility Rule 4). 방어 판정 창이 열리면 방어 입력이
    우선이고, 같은 키(Space)는 그동안 방어로만 쓰인다(Defense Timing Judgement); 각도·방위 키는 그동안에도
    미리 준비에 쓰인다.

**선택 동기화와 발사 명령**

16. **선택 동기화 (2026-11-23).** 무기·아이템 선택과 충전 상태는 명령이 아니라 표시용 메시지
    `AimSelection{participant, weaponSlot, itemSlot?, charging, powerTenths}`로 보낸다. 해시와 명령 로그에
    들어가지 않는다(Information Visibility Rule 4의 포신 동기화와 같은 저장소). 보내는 때: 선택이 바뀔 때,
    충전 시작·끝, 충전 중 `powerTenths`가 바뀔 때(최대 10 Hz; 제한에 걸려도 마지막 값은 반드시 보낸다). `powerTenths`는
    충전 중이면 현재 파워, 아니면 지난 파워(Rule 9)다. 받는 쪽: 권위와 아군(Team). 권위는 이것으로
    `DelayPreview`를 다시 계산한다(Turn Delay Rule 13). 로컬 매치는 같은 내용을 로컬 코어에 바로 넘긴다.
    시뮬레이션이 쓰는 발사 값은 언제나 `Fire` 명령의 값이다.
17. **`Fire` 명령 형식** (코어 Rule 4 그대로): `Fire{participant, turnTick, weaponSlot (Main/Sub/Special),
    angleTenths (0–890), azimuthTenths (0–3599), powerTenths (50–1000), itemSlot?}`. `turnTick`은 발사 키를 뗀
    순간(토글 충전은 두 번째 누름, 자동 발사는 `autoFireTick`, 기본 1,770)의 턴 tick이다. `itemSlot`은 Rule 3a로 고른 공격형·텔레포트
    아이템이다. 검증과 거부 코드는 코어 Rule 5를 따른다(`NotActor`, `TickBackwards`, `TickAboveMax`,
    `ValueOutOfRange`, `WeaponUnavailable`, `ItemUnavailable`, `WrongPhase`). 거부되면 `Aiming`으로 돌아가
    파워를 초기화하고 사유를 표시한다 — 단 턴이 이미 넘어갔으면(온라인에서 `Timeout` 뒤에 도착해 `WrongPhase`) 턴 전환을
    따른다(`PreAim`). 이동 후에도 발사할 수 있다(이동과 발사는 같은 턴, Tank Movement).

### States and Transitions (상태와 전이)

| 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `PreAim` | 다른 참가자의 턴 | `Aiming`(내 턴 시작) |
| `Aiming` | 내 턴 시작, 이동 멈춤, 취소, 거부 | `Moving`(이동 입력), `Charging`(발사 키, 마지막 `MoveInput`이 Stop), `UseItem`(방어형·이동형 — `Aiming` 유지), 턴 종료(턴 넘기기·`Timeout`) |
| `Moving` | 이동 입력 | `Aiming`(`MoveInput(Stop)`), 턴 종료(`Timeout`·장외 — 코어 Rule 4a, Tank Movement Rule 8) |
| `Charging` | 발사 키 누름(토글 충전은 첫 누름을 뗀 순간; 조준 값·아이템·이동 잠금) | `Submitted`(뗌·토글 두 번째 누름·자동 발사), `Aiming`(취소·포커스 잃음·`TurnRestart`), 턴 종료 이벤트 |
| `Submitted` | `Fire` 전송 | `Fired`(수락), `Aiming`(거부 — 파워 초기화, 사유 표시), `PreAim`(턴이 이미 넘어감 — `TurnEnded`로 버려지거나 `WrongPhase`) |
| `Fired` | `Fire` 수락 | — (턴의 비행·정산 단계로) |

Input의 컨텍스트 전환은 코어 이벤트(턴 시작, 수락, 거부, 턴 종료)로만 일어난다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | `Fire`(Rule 4), 검증 코드(Rule 5), `MoveInput`·`Timeout`(Rule 4a), 연습의 `TurnRestart`(Rule 15) |
| Ballistics | `PredictPath`(Rule 16)로 가이드, 발사 점검(Rule 5), 선두 탄(Rule 17); `Fire` 값이 발사 입력 |
| Input | 키·터치 배치(아이템 키 포함), 반복 속도, Space 공용(Rule 3), 이벤트 시각(Rule 11), 포커스 잃음(Rule 13), 토글 충전 옵션 |
| Camera System | 조준 확인용 다중 시점(조준 자체는 카메라와 독립) |
| Character & Weapon Archetypes | 무기 패턴(가이드는 선두 탄) |
| Special Gauge | 필살기 선택 가능 여부(`gauge = 10,000`) |
| Items | 공격형·텔레포트는 `Fire.itemSlot`, 방어형·이동형은 `UseItem`, 정밀 조준(가이드 150 tick), 텔레포트 실패 문구 |
| Turn Delay Economy | 선택이 바뀌면 `DelayPreview` 재계산(Rules 12–13), 시간초과 비용 |
| Tank Movement | 이동 중 충전 불가, `Stop` 먼저 |
| Defense Timing Judgement | 상대 턴의 Space 우선권 |
| Information Visibility | 포신 공개(1°/0.1°), 가이드·선택·숫자·충전 파워·지난 파워는 Team, 막힘 경고는 Self, `AimSelection` |
| Field Effects | 궤적 잔상(전 모드) |
| Practice Mode | 가이드 선택, `TurnRestart`가 충전 취소, 시간초과·자동 발사 없음, 표적 사격 탄은 잔상 제외 |
| Tutorial | 단계 데이터·힌트의 가이드 덮어쓰기 |
| Match Setup & Roster | `guideMode`와 모드별 허용 값 |
| Contextual HUD | 각도·방위·파워 표시, 파워 게이지와 지난 파워 눈금, 자동 발사 경고, 아이템 선택 표시 |
| CPU AI | 같은 `Fire` 형식, 충전 연출 시간 = F1의 역(파워에 맞는 길이) |

## Formulas (공식)

The power_charge formula is defined as:

`powerTenths = min(1000, 50 + floor(heldMs × CHARGE_RATE_TENTHS / 1000))`, `CHARGE_RATE_TENTHS` = 400 (= 초당 40),
즉 `50 + floor(heldMs × 2 / 5)`; `heldMs = releaseEventMs − pressEventMs`(정수 ms, Input Rule 11)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| CHARGE_RATE_TENTHS | int32 | 400 /s | data file | 초당 파워 증가(0.1 단위) |
| heldMs | int32 (ms) | 0– | calculated (client, 입력 이벤트 시각) | 누른 시간(토글 충전: 첫 누름의 뗌 ~ 두 번째 누름) |
| powerTenths | int32 | 50–1000 | calculated | 발사 파워(0.1 단위) |

**Output Range:** 50(살짝 누름)–1000(2,375 ms 이상). 1 ms당 0.04이므로 0.1 단위의 모든 값에 손이 닿는다(2.5 ms 간격). 프레임률과 무관하다 — 30·60·144 fps에서 같은 `heldMs`는 같은 값이다.
**Example:** 1,375 ms 누름 → 50 + 550 = 600(60.0); 1,374 ms → 599.

The auto_fire formula is defined as:

`autoFireTick = TURN_TICK_MAX − AUTO_FIRE_MARGIN` = 1,800 − 30 = 1,770(턴 시간 넉넉히: 2,700 − 30 = 2,670); 자동 발사의 `heldMs`는 그 tick의 로컬 시각과 누름 시각의 차이.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| TURN_TICK_MAX | int32 | 1,800 / 2,700 | core | 턴 tick 상한(30초, 턴 시간 넉넉히 45초 — 매치의 `turnTickMax`) |
| AUTO_FIRE_MARGIN | int32 | 30 (15–60) | data file | 마감 전 여유(0.5초) |

**Output Range:** 충전 중 마감 전 0.5초에 발사.
**Example:** tick 1,650에 충전 시작 → tick 1,770에 자동 발사(120 tick = 2,000 ms → 850).

The guide_length formula is defined as:

`ticks = GUIDE_TICKS_PRECISION (150)` (정밀 조준) / `GUIDE_TICKS_ASSIST (90)` (안내형) / `GUIDE_TICKS_COMPETITIVE (36)` (경쟁형); 그린 점 수 = `min(ticks, PredictPath count)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| ticks | int32 | 36 / 90 / 150 | data file | 가이드에 그릴 최대 tick 수 |

**Output Range:** (y = 0에서 발사, Ballistics 골든 기준) 파워 60·45°(36 m/s)에서 경쟁형 36 tick ≈ 수평 15 m, 안내형 90 tick ≈ 수평 38 m(비행 152 tick 중 59%). 길이가 tick이라 낮은 궤적일수록 비행의 더 큰 비율이 보인다(파워 100·10°: 안내형은 착탄까지, 경쟁형 약 57%; 파워 100·80°: 안내형 약 25%, 경쟁형 약 10%) — 의도한 것이다(높은 포물선은 손감각 영역).
**Example:** 파워 60, 각도 45°, 안내형 → 90개 점, 바람에 휘는 궤적.

## Edge Cases (예외 상황)

- **충전 시작 직후 떼기**: 파워 5.0으로 발사(거의 제자리).
- **100 도달 후 계속 누름**: 100에서 머문다. `autoFireTick`(기본 1,770)이 되면 100으로 자동 발사.
- **`autoFireTick`(기본 1,770) 이후 충전 시작**: 즉시 5.0으로 발사(Rule 8).
- **충전 중 방어 판정 창**: 일반 매치의 내 턴에는 나를 향한 탄이 없으므로 발생하지 않는다. 연습의 표적 사격(Practice Mode Rule 15)이 내 턴에 예정·진행 중이면 충전을 시작할 수 없고 Space는 방어로만 쓰인다; 끝나면 `Aiming`.
- **연결이 충전 중 끊김**: 서버는 `Fire`를 받지 못했으므로 시간초과 처리(Turn Delay).
- **방위가 359.9°에서 +0.1**: 0.0°로 넘어간다.
- **미리 준비로 필살기를 골라 둠, 게이지 미달**: 내 턴 시작 때 주무기로 되돌린다(Rule 3).
- **필살기 선택 후 게이지가 0이 되는 일**: 내 턴 중에는 게이지가 줄지 않으므로 없음.
- **가이드가 탱크·지형에 닿음**: 안내형은 첫 충돌 지점에서 선을 멈추고 표시; 경쟁형은 그 지점까지 표식 없이 그린다(Rule 12).
- **포신이 막힌 채 텔레포트**: 경고 문구를 "텔레포트 실패"로 바꾼다(아이템이 소모됨 — Items F4).
- **친구끼리 안내형을 원함**: 친선전 방에서 방장이 안내형을 고른다(Rule 11). 랭크·일반 매칭은 항상 경쟁형.
- **충전 중 각도·이동·아이템 키를 누름**: 무시. 떼서 발사하거나 취소한 뒤에 바꿀 수 있다.
- **이동 키를 누른 채 발사 키**: 무시(Rule 6).
- **`Fire`가 거부됨**: `Aiming`으로 돌아가 파워를 초기화하고 사유를 표시(Rule 17).
- **연습 중 `TurnRestart`**: 진행 중인 충전 취소(Rule 7).

## Dependencies (의존성)

**상위 (Upstream):**
- Deterministic Simulation Core — `Fire`·`MoveInput`·`Timeout` 계약, 검증 코드.
- Ballistics — `PredictPath`, 발사 공식, 발사 점검, 선두 탄.
- Input — 키·터치 입력, 이벤트 시각.
- Character & Weapon Archetypes — 무기·패턴.
- Information Visibility — 공개 등급, 표시용 동기화 저장소.
- Items — 아이템 종류와 사용 규칙.

**하위 (Downstream):**
- Contextual HUD, CPU AI(같은 `Fire` 형식), Tutorial(가이드 덮어쓰기), Defense Timing Judgement(Space 공용), Network Turn Sync(자동 발사 유예, 이상 탐지), Turn Delay Economy(`DelayPreview` 입력).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-23 반영):**
- Information Visibility Rule 3 표: "선택한 아이템(발사 전)" Team, "포신 막힘 경고" Self 행; Rule 4: `AimSelection`을 같은 표시용 저장소에.
- Input: 아이템 키(4–8 = 아이템 슬롯 1–5), 토글 충전 옵션, 이벤트 시각으로 충전.
- Registry: `charge_rate_tenths`, `auto_fire_margin_ticks`, `guide_ticks`(정밀 150 포함).

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `CHARGE_RATE_TENTHS` | 400 /s | 300–600 | 충전 속도 — 느릴수록 정밀하지만 답답하다 |
| `GUIDE_TICKS_ASSIST` | 90 | 60–120 | 안내형 가이드 길이(정밀 조준보다 짧게) |
| `GUIDE_TICKS_COMPETITIVE` | 36 | 0–60 | 경쟁형 가이드 길이 |
| `GUIDE_TICKS_PRECISION` | 150 | 120–200 | 정밀 조준 아이템의 가치 |
| `AUTO_FIRE_MARGIN` | 30 tick | 15–60 | 마감 전 여유(온라인 지연을 덮는 정도) |

## Visual/Audio Requirements (시각/청각 요구사항)

- 충전음: 파워에 따라 음높이가 오르는 소리, 100 도달 시 다른 음.
- 자동 발사 경고: `TURN_TICK_MAX` − 90 tick(기본 1,710)부터 게이지 테두리가 깜박이고 짧은 경고음.
- 가이드 선: 고채도 발광(컨셉 Visual Anchor 1). 안내형의 바람 영향 구간은 점선 간격으로 표시한다(색 불변 — Art Bible §4.3).

## UI Requirements (UI 요구사항)

- 각도·방위·파워 숫자(0.1 단위)와 파워 게이지, 지난 파워 눈금, 고른 무기·아이템 표시.
- 모바일: 조준 패드, 미세 버튼, 큰 발사(충전) 버튼, 취소 버튼, 아이템 버튼 — 가로 화면 고정.

## Game Feel (게임 감각)

- 충전 게이지는 부드럽게 오르고, 떼는 순간 발사가 0프레임 지연 없이 느껴져야 한다(입력 → 포신 반동 → 발사음이 같은 프레임).

## Cross-References (상호 참조)

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 4a, 5, 15
- `design/gdd/ballistics.md` — Rules 2, 5, 11, 16, 17
- `design/gdd/input.md` — Rules 3, 4, 11, 13
- `design/gdd/information-visibility.md` — Rules 3, 4
- `design/gdd/items.md` — Rules 4, 5, F4, 정밀 조준
- `design/gdd/turn-delay-economy.md` — Rules 12–13, 시간초과
- `design/gdd/match-setup-roster.md` — Rule 1, 검증 13
- `design/gdd/practice-mode.md` — Rule 7
- `design/gdd/tutorial.md` — Rule 9, `hintLevel`
- `design/gdd/field-effects.md` — 궤적 잔상
- `design/gdd/special-gauge.md` — Rule 9
- `design/gdd/character-weapon-archetypes.md` — 패턴

## Acceptance Criteria (인수 기준)

테스트는 입력 이벤트 시각을 주입할 수 있는 시계와 코어 테스트 하니스로 한다.

**Rules 1–3a**
- **GIVEN** 각도 45.0°에서 Shift+W, **THEN** 45.1°; W만 누르면 46.0°; 89.0°에서 W는 89.0° 유지(↑는 이동 — Input Rule 4).
- **GIVEN** 방위 359.9°에서 +0.1°, **THEN** 0.0°.
- **GIVEN** (방어 코드 단위 테스트) 미리 준비로 필살기를 골라 둔 상태에서 `gauge`를 9,999로 주입하고 내 턴 시작, **THEN** 선택은 주무기.
- **GIVEN** 로컬 매치에서 파워 업을 고름, **WHEN** 발사, **THEN** `Fire.itemSlot`이 그 슬롯이고, 고른 순간 같은 프레임에 가이드와 `DelayPreview`가 다시 계산된다.
- **GIVEN** 정밀 조준 키를 누름, **THEN** 즉시 `UseItem`이 보내져 아이템이 소모되고 이번 턴 150 tick 가이드가 켜진다; 그 뒤 다른 아이템 키는 무시된다.
- **GIVEN** 충전 중, **WHEN** 아이템 키를 누름, **THEN** 선택이 바뀌지 않고 `UseItem`도 보내지지 않는다.

**Rules 4–10 / power_charge, auto_fire**
- **GIVEN** 누름·뗌 이벤트 시각 차이 1,375 ms, **THEN** `Fire.powerTenths` = 600; 1,374 ms → 599; 0 ms → 50; 2,375 ms 이상 → 1000. 30·60·144 fps 시뮬레이션에서 결과가 같다.
- **GIVEN** 토글 충전 옵션, 첫 누름의 뗌과 두 번째 누름의 시각 차이 1,375 ms, **THEN** 600.
- **GIVEN** 충전 중 취소(또는 포커스 잃음), **THEN** `Fire`가 전송되지 않고 턴이 계속되며 딜레이 변화 없음.
- **GIVEN** 로컬 매치, 60 fps 주입 시계 하네스, tick 1,650에 충전 시작해 누른 채 둠, **THEN** tick 1,770에 `Fire(turnTick 1,770, powerTenths 850)`가 전송·수락되고, 턴 비용은 무기 비용이다(`COST_TIMEOUT` 아님).
- **GIVEN** 24 fps(프레임당 2–3 tick)로 턴 시계가 1,769에서 1,771로 넘어감, **THEN** 자동 발사 `Fire`는 `turnTick` 1,771로 찍혀 수락된다(`TickBackwards` 아님). **GIVEN** tick 1,785에 충전 시작, **THEN** 즉시 `Fire(turnTick 1,785, powerTenths 50)`가 수락된다.
- **GIVEN** 연습 매치, 내 턴에 표적 사격이 예정됨, **WHEN** Space, **THEN** 충전이 시작되지 않고 방어 입력으로 처리된다.
- **GIVEN** 충전하지 않은 채 tick 1,800, **THEN** `Timeout`이 적용된다(비용 50, 이동 0일 때).
- **GIVEN** `turnTimePct` 150 매치, 충전 중, **THEN** 경고는 tick 2,610, 자동 발사 `Fire`는 tick 2,670–2,673, 충전하지 않으면 `Timeout`은 2,700.
- **GIVEN** 이동 키를 누른 채 Space, **THEN** 충전되지 않는다; **GIVEN** 충전 중 이동 키, **THEN** 탱크 위치가 그대로다.
- **GIVEN** 이동 키를 뗀 프레임에 Space, **THEN** `MoveInput(Stop, t)`이 `Fire`보다 먼저 전송된다.
- **GIVEN** 연습 매치에서 충전 중 `TurnRestart`, **THEN** 충전이 취소되고 이전 tick의 `Fire`는 전송되지 않는다.
- **GIVEN** 첫 사격 전, **THEN** 지난 파워 눈금은 50.0; 600으로 발사가 수락된 뒤 → 60.0; 거부된 `Fire`는 눈금을 바꾸지 않는다.

**Rules 11–14 / guide**
- **GIVEN** AI 대전, 바람 5, 착탄이 90 tick보다 늦음, **WHEN** 조준, **THEN** 가이드 점 90개가 같은 빌드의 실제 비행 위치(position sink)와 비트 단위로 같다; 착탄이 더 이르면 점 수는 `count`.
- **GIVEN** 랭크 대전, 바람 5, **THEN** 가이드는 최대 36개 점이고 바람 0 기준 궤적이며 착탄 표식이 없다.
- **GIVEN** 정밀 조준, 친선전 끔 모드, **THEN** 이번 턴에만 150 tick 안내형 가이드가 그려진다.
- **GIVEN** 튜토리얼 `hintLevel` 2, 단계 가이드 경쟁형, **THEN** 가이드가 90 tick 안내형으로 그려지고 `guideMode`는 바뀌지 않는다.
- **GIVEN** 연습 매치 설정에서 경쟁형을 고름, **THEN** 연습 중 가이드는 경쟁형이다.
- **GIVEN** 충전 중, **THEN** `powerTenths`가 바뀐 프레임에만 `PredictPath`가 다시 호출된다(모바일 기준 1회 ≤ 0.5 ms).
- **GIVEN** 친선전에서 방장이 "끔"을 선택, **THEN** 매치 내내 가이드 선이 그려지지 않고 대기실·매치 정보에 설정이 표시된다; 포신 막힘 경고와 궤적 잔상은 그대로 보인다.
- **GIVEN** 스캐터 5발 중 1발이 발사 점검에서 막히는 조준, **THEN** 끔 모드에서도 "포신 막힘" 경고가 뜬다; 텔레포트를 골랐으면 "텔레포트 실패".
- **GIVEN** 관통탄을 고른 안내형 가이드, **THEN** 지형 속 구간이 점선이고 `pierceEntry`에 "관통 소진" 표식.

**Rules 14–16 / 공개·동기화**
- **GIVEN** 2:2 온라인, **WHEN** 내가 조준·충전 중, **THEN** 아군 클라이언트는 내 가이드 선·숫자·충전 파워·지난 파워(`AimSelection`, ≤ 10 Hz)를 받고, 적 클라이언트는 1°로 반올림된 포신 방향만 받는다.
- **GIVEN** 온라인에서 무기를 바꿈, **THEN** 서버가 `AimSelection`을 받고 `DelayPreview`를 다시 보낸다.
- **GIVEN** 상대 턴, **WHEN** 각도·방위·무기를 바꿈, **THEN** 내 턴 시작 시 그 값이 유지되고 파워는 지난 파워 눈금만 남는다.

**Rule 17 / Fire**
- **GIVEN** 발사, **THEN** `Fire`에 `turnTick`(뗀 순간의 tick)과 고른 `itemSlot`이 담긴다; **GIVEN** 코어가 `WeaponUnavailable`로 거부, **THEN** `Aiming`으로 돌아가 파워가 초기화되고 사유가 표시된다.

## Open Questions (미해결 질문)

- ~~온라인 일반 대전의 가이드~~ → 결정(2026-11-12): 매칭은 경쟁형, 친선전은 방장이 안내형/경쟁형/끔을 선택.
- **`CHARGE_RATE` 40/s** — 포트리스 체감과 비교해 플레이테스트로 조정(모든 기기 같은 값 — 2026-11-23).
- ~~충전 중 각도·방위 변경 허용~~ → 결정(2026-11-12): 충전 중 변경 불가.
- **온라인 자동 발사 유예** — Network Turn Sync에서 서버가 마감 전 tick의 `Fire`를 얼마나 기다릴지.
