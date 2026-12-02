# 튜토리얼 (Tutorial)

> **상태 (Status)**: In Review (first review 2026-12-01: NEEDS REVISION — revised 2026-12-01, reduced-scope check pending)
> **작성 (Author)**: user + Claude (game-designer, ux-designer, systems-designer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-12-01
> **최종 검증 (Last Verified)**: 2026-12-01
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 4 (Readable Chaos)

## Summary (요약)

처음 하는 사람이 **약 10분** 안에 3D 조준·시점 교차 검증·바람·방어 판정·턴 딜레이를 몸으로 익히고 쉬운 CPU와 첫 매치를 끝내게 하는
단계별 강좌다(컨셉 Onboarding 6단계). 각 단계는 목표 하나, 성공 조건 하나, 실패 정의 하나이며, 실제 매치와 같은 시뮬레이션 위에서 돌아간다.
**능선 없는 훈련장**을 쓴다. 기본 6단계 뒤에는 지형·필드·필살기·아이템·원형·밴픽 선택 강좌가 있다.

> **빠른 참조** — 계층: `Meta` · 우선순위: `Vertical Slice` · 핵심 의존: `Practice Mode, Aiming, Camera, Defense Timing Judgement, Turn Delay Economy, Match Setup & Roster`

## Overview (개요)

프로토타입에서 첫 명중이 3–4턴째였고, MVP 맵은 능선 때문에 더 늦어질 수 있다 — 의도된 난이도다(사용자 결정 2026-11-12). 그래서 튜토리얼이
"어떻게 맞히는가"를 먼저 가르친다. 원칙은 넷이다. (1) **읽기보다 해 보기** — 안내는 두 문장 이하, 나머지는 직접 성공해야 넘어간다.
(2) **실전과 같은 코드** — 사격장과 같은 연습 설정(Practice Mode) 또는 일반 로컬 매치 위에 단계 스크립트만 더한다. (3) **숫자 비공개 유지** —
턴 딜레이는 "가볍다·무겁다"로만 가르친다(Turn Delay Rule 14). (4) **답을 주지 않고 길을 준다** — 힌트는 끝까지 숫자 정답을 보여 주지 않는다(Pillar 1).

## Player Fantasy (플레이어 판타지)

"처음엔 어디로 쏴야 할지 몰랐는데, 10분 뒤엔 바람을 읽고 시점을 돌려 확인하고, 날아오는 탄을 PERFECT로 받아쳤다." 막히면 화면이 길을
비춰 주지만, 마지막 한 발은 늘 내 손으로 맞힌다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**진입과 진행**

1. **첫 실행 안내.** 처음 메인 메뉴에 들어오면 메인 메뉴 위 **배너**로 "튜토리얼을 해 볼까요?(약 10분)" — 시작 버튼과 닫기(✕). 배너는 입력을 요구하지 않고
   기본 포커스는 "AI 대전"에 그대로 둔다(Tab·클릭으로만 배너 선택 — Menus Rule 3). 닫거나 첫 매치(AI 대전 또는 사격장)를 시작하면 다시 뜨지 않는다.
   메인 메뉴 "튜토리얼" 항목(Vertical Slice부터, Menus Rule 2)은 진행을 보인다(예: "3/6 이어 하기").
2. **단계 구조.** 각 단계 = 목표 문구(한 줄, C 구역 — Contextual HUD Rule 1a) + 안내 패널(두 문장 이하, Rule 4a) + 성공 조건 + 실패 정의 + 힌트(Rule 11, F1).
   성공하면 C 구역에 "성공!"을 1.5초(소리 + 글자 — 자막과 무관하게 글자) 보인 뒤 다음 단계.
3. **튜토리얼 일시정지 메뉴와 나가기 (사용자 결정 2026-12-01).** 튜토리얼 안에서는 Menus Rule 8 대신 전용 메뉴: 계속 / 설정 / **이 단계 건너뛰기** / **튜토리얼 나가기**.
   - 건너뛰기·나가기는 **기록 없이** 그 매치를 끝낸다: 연습 단계(1–4, 강좌 A–E)는 `Surrender` → 사유 `PracticeExit`(Practice Mode Rule 8), 로컬 단계(5·6)는 스크립트의 `ScriptEnd`(코어 Rule 4 — `Ended` 아닌 모든 상태에서 받음).
     어느 쪽도 결과 화면·전적이 없다.
   - 건너뛰기 → 다음 단계(건너뛴 단계는 미완료 — 보상 없음, Rule 13). 나가기 → 튜토리얼 메뉴. 다시 들어오면 **그 단계의 처음부터**(매치 중간 저장 없음).
   - 단계 진행(완료 단계 목록)은 기기에 저장(Settings Rule 5a 저장 서비스; 로그인 후 계정). 메뉴에서 단계별 다시 하기.
4. **기기별 안내.** 각 단계의 안내 문구와 강조 대상은 키보드·마우스 / 터치 두 벌이다(Rule 5 표의 "안내" 열 — 데이터 파일). 문구 안 키 이름은 현재 바인딩에서 채우는 토큰
   (`{Fire}`, `{Defend}`, `{SkipTurn}`, `{ViewX}` … — Input Rule 6), 터치는 버튼 이름("큰 버튼", "시점 버튼", "턴 넘기기 버튼"). 기기 판정은 **마지막으로 쓴 입력 기기**(Input에 요구 — Input Rule 9a)이며 바뀌면 다음 프레임에 문구·강조를 갱신한다.
4a. **안내 패널과 건너뛰기 버튼.** 안내 패널은 T 구역 아래(카메라 안전 사각형 밖, 휴대폰은 C 구역 위쪽 줄과 합침 — HUD Rule 1d)에 뜨고 "확인"(또는 5초 뒤 자동)으로 접히며, ❔로 다시 볼 수 있다.
   패널은 단계 시작과 ❔에서만, **내 `AwaitingCommand`이고 충전 중이 아닐 때만** 연다(충전 중 ❔은 무시). 열려 있는 동안은 Menus Rule 8의 원인 **`TutorialPanel`**로 **로컬 턴 시계만** 멈추고(비행 재생·소리·판정 시계는 그대로 — 일시정지 메뉴가 아님), 패널을 접으면 저절로 다시 흐른다.
   매치 도중의 추가 안내(단계 6 위기 안내 등)는 패널이 아니라 C 구역 알림(HUD Rule 14)으로 띄운다. 건너뛰기는 일시정지 메뉴 안에만 있다(실수로 누르지 않게 —
   화면 버튼 없음); 힌트 3(Rule 11) 뒤에는 일시정지 버튼에 "건너뛰기 가능" 점 표시를 붙인다.
   튜토리얼 강조는 흰 점선 테두리 + 화살표(모양으로 구분 — 위기 가속의 흰 실선 가장자리 맥동과 다름); 움직임 줄이기면 점선이 움직이지 않는다(HUD Rule 17a에 추가).

**기본 6단계 (컨셉 Onboarding)**

5. 단계별 설정은 데이터 파일(`tutorial_steps`)에 둔다 — 표적 좌표는 `practiceOrigin` 기준 (x, z)이며 Practice Mode Rule 5로 검증한다. 맵은 모두 훈련장(Arena Rule 14a).

   | 단계 | 목표 | 성공 조건 | 실패(1회) | 설정 |
   |---|---|---|---|---|
   | 1 탱크 시점 조준 | 정지 표적 맞히기 | 착탄점이 표적 중심에서 수평 3.0 m 이하이거나 표적에 피해 이벤트 > 0 | 위 조건을 못 채운 착탄 | 연습, 바람 0 고정, 표적 1개 정면 60 m, 가이드 안내형 |
   | 2 시점 교차 검증 | 다른 시점으로 확인하고 맞히기 | 한 시도(내 `AwaitingCommand` 시작 → `Fire` 수락) 안에 사용자 입력으로 들어간 **서로 다른 시점 2개 이상**(`CameraViewUsed` — 시작 시점 T는 세지 않음, 회전으로 들어간 F는 셈 — Camera Rule 17) + 표적 피해 > 0 | 시점 1개 이하로 쏜 시도, 또는 피해 0 | 연습, 바람 0, 표적 1개 정면 60 m · 옆 40 m(Practice F1 d 60, L 40), 가이드 경쟁형 |
   | 3 바람 읽기 | 바람을 보고 조준 수정 | 바람 4(90°, 옆바람)에서 표적 피해 > 0 → 바람 8(90°)에서 표적 피해 > 0 | 피해 0인 착탄 | 연습, 바람 고정(`PracticeSet`), 표적 정면 90 m, 가이드 경쟁형(바람 미반영 — 직접 보정) |
   | 4 방어 타이밍 | 날아오는 탄 막기 | 판정이 열린 비행에서 GREAT 이상 **누적 2회** | MISS 1회(누르지 않음 포함 — DTJ Rule 4) | 연습, 방어 연습 스위치 끔; **플레이어는 쏘지 않고 방어만**(사용자 결정 2026-12-01): 이 단계에서는 입력 계층이 행동 입력(이동·조준·발사·아이템·넘기기)을 막고 방어·시점·일시정지만 받는다; **스크립트 반복 사격**(Practice Mode Rule 15a): 단계 시작 tick 0에 `PracticeSet(표적 사격)`, 이후 직전 표적 비행의 `FlightPresentationEnded` 1.5초 뒤 `PracticeSet(TurnRestart)` → 같은 tick 0에 다음 표적 사격; 표적 캐릭터는 단발 주무기(강타형), 표적 좌표는 명중 해가 있는 고정값(데이터 AC); 판정이 열린 처음 3번의 비행은 트랙 표시 배율 1.5, 4번째부터 1.0(Rule 9a) |
   | 5 턴 딜레이·연속 턴 | 가벼운 행동으로 연속 턴 만들기 | Turn Delay Rule 9의 연속 턴 Public 이벤트(`ConsecutiveTurn`)가 나(index 0)에게 나오면 즉시 `ScriptEnd` | 내 턴이 연속 턴 없이 CPU에게 넘어감 → 즉시 `ScriptEnd`, 같은 설정으로 단계 5를 새 매치로 다시 시작(실패 수는 유지 — 출발 딜레이 0/30이 늘 보장됨) | 일반 로컬 1:1(practice 아님, `tutorialScript` = true), 훈련장, `guideMode` Assist, 내 캐릭터 노바, CPU 노바 티어 1, `firstTeamOverride` = 내 팀, `initialDelayOverride` 나 0 · **CPU 30**(사용자 결정 2026-12-01 — 넘기기(20)·이동 9 m 이하 + 넘기기(이동 1/m, 합 ≤ 29)는 연속 턴, 이동 10 m 이상 + 넘기기(≥ 30, 같으면 연속 턴 아님)와 주무기 명중(48)·빗나감(60)은 CPU 차례 — 데이터 `step5MoveCapM` 9); 안내 "이동·턴 넘기기는 가볍고 필살기는 가장 무겁다." |
   | 6 첫 매치 | 쉬운 CPU와 1:1 | 매치가 `Elimination` 또는 `RoundLimit`으로 끝남(승패 무관; 나가기·건너뛰기는 미완료) | 없음 | 일반 로컬 1:1(`tutorialScript` = true), 훈련장(필드 슬롯은 평소대로 추첨), Assist, CPU 티어 1, `roundLimitOverride` = **6**(Claude 기본값 — 약 4분), 결과 화면 표시(버튼: 다시 하기 = 단계 6 다시 · 튜토리얼 메뉴로 — Menus Rule 9) |

   - **단계 5 성공 직후 한 줄(사용자 결정 2026-12-01):** "가벼운 행동을 하면 다음 차례가 빨리 와요 — 맞히면 조금 더 빨라져요."(숫자 없음 — Turn Delay Rule 14).
     이어서 위기 가속을 한 줄로: "체력이 30% 이하이고 우리 팀이 밀리고 있으면 필살기 게이지가 더 빨리 차요."(Special Gauge F2의 두 조건). 단계 6에서 Special Gauge F2 위기가 처음 참이 된 게이지 획득 때 같은 줄을 C 구역 알림(HUD Rule 14)으로 한 번 더 띄운다.
   - **단계 5가 성공 전에 끝나면**(탈락·라운드 제한): 기록 없이 단계 5를 다시 시작한다.
6. **충전 연습.** 단계 1 시작에 "누르고 있으면 파워가 차고, 떼면 발사"를 가이드 표시와 함께 연습한다 — 발사 3회(맞든 안 맞든, 실패로 세지 않음) 뒤 단계 1의 시도가 시작된다(Aiming Rule 4).
   단계 2부터 충전 중 조준 잠금(Aiming Rule 5)을 한 문장으로 알려 준다. 단계 2는 시작 때 시점 버튼 묶음을 강조하고, C 구역에 "시점 1/2 ✓" 진행 카운터를 보인다.

**선택 강좌 (기본 6단계 뒤, 순서 자유)**

7. | 강좌 | 내용 | 성공 조건 | 실패(1회) | 설정 |
   |---|---|---|---|---|
   | A 지형 파기·낙하 | 적 밑을 파서 떨어뜨리기, 장외 위험 | 표적에 낙하(`Fall`) 피해 이벤트 > 0(연습은 표적이 제자리로 돌아오므로 이벤트로 판정 — Practice Mode Rule 10) | 낙하 피해 없는 턴 | 훈련장 변형 A(언덕·절벽) |
   | B 토네이도·증폭기 | 토네이도로 휘어 맞히기, 증폭기 통과 | 토네이도 진입(`enteredTornado`) 명중 1회, 증폭(`amplified`) 명중 1회 | 해당 조건 없는 착탄 | 훈련장 변형 B; 스크립트: 바람 0 고정 → 두 슬롯 끄기 → `FieldPlace` 토네이도(슬롯 0) → `FieldPlace` 증폭기(슬롯 1), 좌표·스핀은 변형 데이터(Practice Mode Rule 14) |
   | C 필살기 | 게이지 채우기(적 피해·방어 성공), 필살기 쓰기 | 필살기 사용 1회 | 없음 | `initialGaugeOverride` 9,000; 남은 10%는 표적 명중으로 채운다; 위기 가속은 단계 5·6에서(연습에서는 체력이 줄지 않음) |
   | D 아이템 | 공격·방어·이동형 각 1개 써 보기, 아이템은 딜레이가 더 든다(안내 문구로만 — 연습엔 딜레이 없음) | 종류별 1회 사용 | 없음 | 로드아웃: 빅 붐(공격)·수리 키트(방어)·텔레포트(이동) 각 1, 한 턴 하나(Items Rule 4) — 공격 → 방어 → 이동 순서 안내 |
   | E 무기 원형 | MVP 원형 4종(강타·다연발·위성 레이저·화살) 차례로 쏴 보기 | 원형마다 표적 피해 > 0 | 피해 0인 착탄 | 원형마다 그 원형을 가진 캐릭터·슬롯으로 새 연습 매치(Character & Weapon Archetypes Rule 3 표); 필살기 원형은 `initialGaugeOverride` 10,000 |
   | **F 밴픽** (Alpha) | 20초 동시 밴픽 연습: 캐릭터 밴 1·픽 1, 팀 맵 밴, 방장 맵 선택, Ready 취소 불가, 시간 종료 자동 Ready | 가상 참가자 3명(스크립트)과 함께 20초 안에 픽·Ready 완료(밴·맵 밴은 해 볼 수 있지만 필수 아님 — Ban/Pick Rule 14) | 시간 종료 | Ban/Pick Phase의 **로컬 스크립트 모드**(가상 참가자 3명, 고정 시간표 — Ban/Pick Rule 14) |

   **강좌 F 자동 안내:** 처음 "온라인 대전"에 들어갈 때(Alpha) 강좌 F를 아직 안 했으면 "밴픽을 연습해 볼까요?(약 30초)" — 시작 / 건너뛰기. 건너뛰어도 튜토리얼 메뉴에서 언제든.

**튜토리얼 맵**

8. **훈련장**(Arena Rule 14a, `kind = Training`): 평평한 지면 12 m, 시작 구역·대체 위치·`practiceOrigin`은 MVP와 같다. 변형 A(언덕·절벽), 변형 B(`fixedFields` — 토네이도·증폭기 고정 좌표와 스핀).
   `Training` 경기장은 연습 매치와 **튜토리얼 스크립트가 제출한 로컬 매치**(단계 5·6 — 설정 필드 `tutorialScript` = true, Match Setup Rule 1)에서만 받는다(Match Setup 코드 7 — 로비 Random·목록에는 없음, Arena Rule 9a).
   로비는 `tutorialScript`를 만들지 않는다.

**시뮬레이션**

9. 단계 1–4와 강좌 A–E는 `practice` 설정 + 단계 스크립트(표적 위치, 바람 고정, 표적 사격, 성공 판정)로 돌아간다(Practice Mode). 단계 5·6은 일반 로컬 매치(`Local`)이고 오버라이드(Match Setup Rule 1)만 쓴다.
   실제 매치와 다른 규칙은 없다 — 단계 4의 트랙 표시 배율은 표시만 바꾸고 판정 창은 같다(Defense Rule 2b). 성공 판정이 나면 스크립트가 `ScriptEnd`로 끝낸다(기록 없음; 단계 6은 정상 종료).
   튜토리얼 컨트롤러는 오디오에 표시 계층 플래그 `tutorialActive`(단계 매치 로드부터 종료까지)를 준다 — 위기 층은 체력 조건만(Audio Rule 11a).
9a. **트랙 표시 배율.** `TRACK_DISPLAY_SCALE`은 비행마다 정하는 **표시 매개변수**다(기본 1.0). 튜토리얼 스크립트가 단계 4에서 판정이 열린 처음 3번의 비행에 1.5를 주고, Defense·Camera(Rule 6b 보호 구간)·HUD가 그 비행의 값을 읽는다.
    힌트로 배율을 바꾸지 않는다.

**힌트 (사용자 결정 2026-12-01)**

11. 실패 횟수(단계마다 0부터, Rule 5·7 표의 실패 정의)로 힌트 레벨을 올린다(F1). 레벨별 내용:

    | 단계·강좌 | 레벨 1 | 레벨 2 | 레벨 3 |
    |---|---|---|---|
    | 1 | 방향 말("조금 더 멀리") | 착탄 표시 강조 | **포신 고스트**(정답 조준 방향의 포신 잔상만, 각도·방위·파워 숫자 없음) |
    | 2 | "다른 시점으로도 확인해 보세요" + 시점 버튼 강조 | 시점별 확인 요령 한 줄 | 포신 고스트 + 시점 전환 강조 |
    | 3 | 바람 다이얼 강조 | "바람 반대쪽으로" 방향 말 | 포신 고스트(가이드는 경쟁형 그대로) |
    | 4 | 트랙 강조 | 방어 버튼 강조 + "표식이 선에 닿을 때" | 건너뛰기 가능 표시 |
    | 5 | 턴 넘기기 버튼 강조 | "무거운 행동은 다음 차례를 늦춰요 — 조금만 움직이거나 바로 넘겨 보세요" | 건너뛰기 가능 표시 |
    | A·B·E | 목표 지점 강조 | 방향 말 | 포신 고스트(B는 조건부 풀이 — CPU AI Rule 14a) |

    포신 고스트의 출처: CPU AI Rule 14b 솔버를 매개변수 **사수** = 나(index 0), **무기 슬롯** = 그 단계·원형의 슬롯(E는 원형별), **성공 판정** = 그 단계 성공 조건(단계 1은 수평 3.0 m 또는 피해 > 0, A는 `Fall` 피해, 나머지는 피해 > 0)으로 돌린다(B는 14a).
    해가 없거나(`CannotShoot`) B에서 `conditionMet = false`이면 고스트 없이 건너뛰기 가능 표시(조건 없는 풀이는 보여 주지 않음).
    힌트로 성공해도 보상은 같다(Rule 13).

**완주 보상 (사용자 결정 2026-11-12)**

13. 튜토리얼을 마치면 **골드**(Items Rule 12 — 획득처 추가 요청)를 **계정당 한 번** 준다:

    | 완료 | 골드 |
    |---|---|
    | 기본 6단계 모두 | `TUTORIAL_GOLD_CORE` 300 |
    | 선택 강좌 A–F 각각 | `TUTORIAL_GOLD_LESSON` 50 |

    - 골드는 계정(Alpha)에 쌓인다. 로그인 전(MVP·Vertical Slice)에 마친 단계는 기기에 **자격 표시**로 기록하고, 처음 로그인할 때 "튜토리얼 보상 받기"로 지급한다. 실제 지급 여부는 계정 서버 플래그로 판정한다
      (기기 기록은 보안 장치가 아님 — 계정당 한 번만).
    - 건너뛴 단계는 보상 없음; 나중에 그 단계를 마치면 그때 지급. Vertical Slice에서 받을 수 있는 최대는 550(강좌 F는 Alpha).
    - 기본 300골드 ≈ 아이템 2.5–3.75개(가격 80–120) — 첫 아이템전을 바로 해 볼 수 있는 양.

**통계**

14. 튜토리얼 완료율·단계별 소요 시간(단계 진입 → 성공, 일시정지 제외)·포기 단계·힌트 레벨 도달을 기록(Analytics, Full Vision — 로컬에서는 기기에만).

### States and Transitions (상태와 전이)

`NotStarted` → `Step(n)` → (`Hint(k)`) → `Step(n+1)` … → `CoreDone` → (선택 강좌) → `AllDone`.
`Step(n)`에서 건너뛰기 → `Step(n+1)`(미완료 표시), 나가기 → 튜토리얼 메뉴(다시 들어오면 `Step(n)` 처음부터).

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Practice Mode | 단계 1–4·강좌 A–E 설정, `PracticeSet`(바람 고정, 표적 사격, `FieldPlace`), `PracticeExit` |
| Match Setup & Roster | 단계 5·6 오버라이드, `Training` 경기장 허용, `guideMode` |
| Deterministic Simulation Core | `ScriptEnd`(Rule 4) |
| Aiming | 충전·가이드 종류(단계별 고정) |
| Camera System | 단계 2 `CameraViewUsed`(Rule 17), 트랙 배율과 보호 구간(6b) |
| Defense Timing Judgement | 단계 4, 비행별 트랙 표시 배율(판정 창 불변) |
| Turn Delay Economy | 단계 5 `ConsecutiveTurn`, 정성적 안내 |
| Special Gauge | 위기 가속 안내(F2) |
| CPU AI | 힌트 솔버(14a, 14b) |
| Field Effects / Destructible Terrain / Tank Movement / Items / Character & Weapon Archetypes | 강좌 A–E |
| Menus & Local Match Lobby | 첫 실행 배너(Rule 3), 메뉴 항목, 튜토리얼 일시정지 예외(Rule 8) |
| Arena & Level | 훈련장과 변형(14a) |
| Input / Contextual HUD / Settings | 기기별 안내·키 토큰, 강조·목표 문구, 움직임 줄이기 |
| Audio | `tutorialActive` 플래그(Rule 11a) |
| Ban/Pick Phase (Alpha) | 강좌 F 로컬 스크립트 모드 |

## Formulas (공식)

### F1 — hint_escalation

`hintLevel = min(3, floor(failures / 2))` — 0: 목표만, 1–3: Rule 11 표

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| failures | int32 | 0– | 단계 스크립트 | 이 단계의 실패 수(Rule 5·7 표 정의, 단계 시작마다 0) |
| hintLevel | int32 | 0–3 | calculated | 힌트 레벨 |

**Output Range:** 실패 2·4·6회에 레벨 1·2·3.
**Example:** 단계 3에서 바람 4 착탄 3번 빗나감 → 레벨 1(바람 다이얼 강조).

### F2 — tutorial_time_target

`Σ 단계 목표 = 1:00 + 1:30 + 1:30 + 1:30 + 1:00 + 4:00 ≈ 10:30`(단계 시간 = 단계 진입 → 성공, 일시정지 제외)

**Output Range:** 기본 6단계 약 10분. 기준은 하나: 플레이테스트 중앙값 ≤ 12분. 단계별 중앙값이 목표의 1.5배를 넘으면 그 단계의 안내·힌트를 조정.
**Example:** 단계 6 = 6라운드(1:1 최대 12턴) × 평균 20초 ≈ 4분.

## Edge Cases (예외 상황)

- **단계 1에서 첫 발에 명중**: 바로 다음 단계(반복 강요 없음; 충전 연습 3발은 별도).
- **단계 4에서 계속 MISS**: 힌트 표대로 강조, 레벨 3에서 건너뛰기 가능 표시(판정 창은 넓히지 않음).
- **단계 4 표적 사격이 해를 못 찾음(`CannotShoot`)**: 그 턴은 실패로 세지 않고 다음 턴에 다시(데이터 AC로 일어나지 않게 좌표를 고정).
- **단계 6에서 짐**: 성공 처리(종료 사유 `Elimination`/`RoundLimit`), "다시 해 보기" 제안 → 단계 6 다시 시작.
- **단계 6에서 항복·나가기**: 미완료, 보상 없음(Rule 3).
- **모바일에서 가로가 아님**: 회전 안내(Menus Rule 16). **탭 전환**: 일시정지(Menus Rule 17).
- **입력 기기가 단계 중 바뀜**: 다음 프레임에 안내 문구·강조 갱신(Rule 4).
- **이미 숙련자**: 배너를 무시하거나 닫음 → 메뉴에서 언제든.

## Dependencies (의존성)

**상위 (Upstream):** Practice Mode, Match Setup & Roster, Aiming, Camera, Defense Timing Judgement, Turn Delay Economy, Special Gauge, CPU AI, Arena & Level, Menus & Local Match Lobby.

**하위 (Downstream):** Analytics(완료율), Settings & Accessibility(안내 문구 크기), Items·Account(골드 지급, Alpha), Ban/Pick Phase(강좌 F), Audio(플래그).

**이 GDD가 요구하는 다른 문서 변경 (2026-12-01 반영):**
- Menus Rule 8 — 튜토리얼 안에서는 Tutorial Rule 3의 전용 일시정지 메뉴; 원인 `TutorialPanel`(턴 시계만 정지, 패널을 접으면 자동 재개); 일시정지 키 P → M(P는 Input Rule 4의 턴 넘기기). Menus Rule 9 — 튜토리얼 결과 화면 버튼.
- Match Setup Rule 1 — Local 전용 필드 `tutorialScript`(bool); 코드 7: `Training` arenaId는 practice 매치와 `tutorialScript` 매치에서만 허용; 단계 6 라운드 제한 10 → 6(Rule 7, 상호작용 표, registry `round_limit` notes, Audio AC).
- Practice Mode Rule 15a — 튜토리얼 반복 사격(`TurnRestart` 뒤 tick 0 재사격).
- CPU AI Rule 14b — 솔버 매개변수(사수, 무기 슬롯, 성공 판정).
- Input Rule 9a — 마지막으로 쓴 입력 기기 판정; Rule 4 표에 일시정지(M).
- Defense Timing Judgement Tuning·Camera 6b — `TRACK_DISPLAY_SCALE`은 비행별 표시 매개변수(기본 1.0).
- Practice Mode States·AC — `ScriptEnd`는 튜토리얼 1–4단계와 강좌 A–E.
- Contextual HUD Rule 17a — 튜토리얼 강조(점선 + 화살표, 움직임 줄이기면 고정).
- Items Rule 12 — 골드 획득처에 튜토리얼 보상 추가.
- Ban/Pick Phase — 강좌 F용 로컬 스크립트 모드(가상 참가자), Alpha.
- Registry — `tutorial_gold_core`, `tutorial_gold_lesson`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| 힌트 간격 / 상한 | 실패 2회 / 레벨 3 | 1–3 / 3 | feel | 막힘 방지 |
| 단계 4 배율 적용 비행 수 / 배율 | 3 / 1.5 | 0–5 / 1.0–2.0 | feel | 방어 입문 |
| 단계 4 성공 | GREAT 이상 누적 2 | 1–3 | feel | |
| 단계 5 CPU 초기 딜레이 | 30 | 21–35 | gate | 가벼운 행동만 연속 턴(넘기기 20 < 값 ≤ 무기 최소 명중 비용 36 − 1) |
| 단계 5 이동 상한 `step5MoveCapM` | 9 m | CPU 딜레이 − 21 | gate | 이동 + 넘기기가 연속 턴이 되는 한계(데이터 — 플레이어에게 숫자 비공개) |
| 단계 6 라운드 제한 | 6 | 5–10 | feel | 첫 매치 길이 |
| 단계 1 명중 반경 | 3.0 m | 2–5 | feel | |
| 안내 패널 자동 접힘 / 성공 표시 | 5 s / 1.5 s | 3–10 / 1–3 | feel | |
| `TUTORIAL_GOLD_CORE` / `_LESSON` | 300 / 50 | — | economy | 보상 |
| 단계 목표 시간 | F2 | — | gate | 10분 목표 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 목표 문구는 C 구역 위쪽 줄 큰 글씨, 튜토리얼 동안 상시(Contextual HUD Rule 1a). 조작 강조는 흰 점선 테두리 + 화살표(Rule 4a).
- 단계 성공: 짧은 효과음 + 체크 표시 + "성공!" 1.5초.

## UI Requirements (UI 요구사항)

- 튜토리얼 메뉴: 기본 6단계와 선택 강좌 목록(완료 체크, 진행 "n/6 이어 하기"), 단계별 다시 하기.
- 튜토리얼 일시정지 메뉴(Rule 3), 안내 패널(Rule 4a). 안내 패널은 중앙 영역을 가리지 않는다(HUD Rule 1a).

## Game Feel (게임 감각)

- 매 단계가 "한 번 성공했다"는 작은 쾌감으로 끝나야 한다 — 실패해도 힌트가 다음 시도를 쉽게 만들지만, 마지막 조정은 플레이어 손으로.

## Cross-References (상호 참조)

- `design/gdd/game-concept.md` — Onboarding curve
- `design/gdd/practice-mode.md` — Rules 1, 5, 8, 10, 14, 15
- `design/gdd/menus-local-lobby.md` — Rules 2, 3, 8, 11–14, 16, 17
- `design/gdd/match-setup-roster.md` — Rule 1 오버라이드, Rule 13 guideMode
- `design/gdd/defense-timing-judgement.md` — Rules 2, 2b, Tuning; `design/gdd/camera.md` — Rules 6b, 17
- `design/gdd/turn-delay-economy.md` — Rules 3, 9, 14; `design/gdd/special-gauge.md` — F2
- `design/gdd/cpu-ai.md` — Rules 14a, 14b; `design/gdd/arena-level.md` — Rules 9a, 14a
- `design/gdd/contextual-hud.md` — Rules 1a, 1d, 3, 17a; `design/gdd/input.md` — Rules 4, 6, 9; `design/gdd/audio.md` — Rule 11a
- `design/gdd/items.md` — Rules 4, 12; `design/gdd/character-weapon-archetypes.md` — Rule 3; `design/gdd/ban-pick-phase.md`

## Acceptance Criteria (인수 기준)

단계 AC는 단계 스크립트 + 고정 시드·지형의 픽스처로 한다.

**Rules 1–4a — 진입·나가기·안내**
- **GIVEN** 첫 실행, **THEN** 메인 메뉴에 배너가 뜨고 포커스는 "AI 대전"; "AI 대전"을 바로 누를 수 있다; 닫거나 AI 대전·사격장을 시작하면 다시 뜨지 않는다.
- **GIVEN** 단계 3 도중 튜토리얼 나가기, **THEN** 사유 `PracticeExit`, 결과 화면·기록 없음, 튜토리얼 메뉴로; 다음에 단계 3 처음부터.
- **GIVEN** 단계 5 도중 나가기, **THEN** `ScriptEnd`, 기록 없음; 단계 6 도중 항복·나가기, **THEN** 미완료, 보상 없음.
- **GIVEN** 단계 4 건너뛰기, **THEN** 단계 5로, 단계 4는 미완료; 나중에 단계 4를 마치면 그때 완료 처리.
- **GIVEN** 터치 기기, 단계 1, **THEN** 안내에 "Space"가 없고 "큰 버튼"이 있다; 키보드에서 `{Fire}`를 G로 바꾸면 문구에 "G"(F는 자유 시점 — Input Rule 6a 충돌).
- **GIVEN** 단계 5 안내 패널이 열림, **THEN** 로컬 턴 시계가 멈춰 있고(일시정지 메뉴는 열리지 않음), 확인 또는 5초 자동 접힘 뒤 "계속" 없이 다시 흐른다; 충전 중 ❔은 패널을 열지 않고 충전도 끊기지 않는다.
- **GIVEN** PC 웹 전체 화면에서 M, **THEN** 튜토리얼 일시정지 메뉴; P는 턴 넘기기.

**Rules 5–6 — 기본 단계**
- **GIVEN** 단계 1, 착탄 수평 거리 2.99 / 3.00 / 3.01 m(피해 0), **THEN** 성공 / 성공 / 실패 1.
- **GIVEN** 단계 2, X만 / X → Y / X → X / 자동 추적만, 그리고 명중, **THEN** 실패 / 성공 / 실패 / 실패; C 구역 카운터가 "1/2", "2/2 ✓".
- **GIVEN** 단계 3, 바람 4 명중 후 바람 8 명중, **THEN** 성공; 바람 8 단계로 넘어갈 때 바람 고정이 8·90°.
- **GIVEN** 단계 4, 플레이어가 방어 외 입력을 하지 않음, **THEN** 첫 표적 사격이 tick 0에, 이후 매 표적 비행 `FlightPresentationEnded` 1.5초 뒤 `TurnRestart`와 tick 0 표적 사격이 이어져 성공·건너뛰기까지 사격이 멈추지 않는다; 이동·발사·넘기기 입력은 무시된다; 판정 창은 ±50/±120 ms 그대로; 판정이 열린 1–3번째 비행은 배율 1.5, 4번째 1.0;
  GREAT·PERFECT 누적 2회로 성공, MISS마다 실패 1.
- **GIVEN** 단계 5, 첫 행동 턴 넘기기, **THEN** 연속 턴 → 즉시 `ScriptEnd`, 성공 한 줄과 위기 안내 한 줄(두 조건). **GIVEN** 첫 행동 주무기 명중 또는 빗나감, **THEN** CPU 차례가 되는 순간 실패 1, `ScriptEnd`, 새 매치로 단계 5 재시작(딜레이 나 0 · CPU 30, 실패 수 1 유지).
- **GIVEN** 단계 5, 이동 9.0 m 뒤 넘기기 / 이동 10.0 m 뒤 넘기기, **THEN** 연속 턴(성공) / 실패 1.
- **GIVEN** 단계 5·6 안내 문구, **THEN** 딜레이 숫자·계산식이 없다.
- **GIVEN** 단계 6, **THEN** 훈련장, Assist, 라운드 제한 6, CPU 티어 1; 지면 결과 화면이 뜨고 단계 완료; 결과 화면 버튼은 "다시 하기"(단계 6) · "튜토리얼 메뉴로".
- **GIVEN** 튜토리얼 단계 매치, **THEN** 오디오 `tutorialActive`가 켜져 있고 위기 층은 체력 조건만.

**Rules 7–9a — 강좌·맵**
- **GIVEN** 강좌 A, 크레이터로 표적이 낙하, **THEN** `Fall` 피해 이벤트로 성공(표적은 제자리로 돌아와도).
- **GIVEN** 강좌 B, 모든 시드, **WHEN** 스크립트 배치 완료, **THEN** 두 `FieldPlace`가 받아들여지고 필드가 변형 데이터 좌표·스핀에 있다.
- **GIVEN** 강좌 C, **THEN** 게이지 90%로 시작, 표적 명중으로 100%, 필살기 사용으로 성공.
- **GIVEN** 강좌 D, **THEN** 빅 붐·수리 키트·텔레포트를 각 1회 쓰면 성공(한 턴 하나).
- **GIVEN** 강좌 E, **THEN** 원형마다 새 연습 매치, 4개 모두 피해 > 0이면 성공.
- **GIVEN** 훈련장, **THEN** 능선 없음, 평지 12 m; `tutorialScript` = true인 Local 설정의 `Training` arenaId는 받아들여지고, 필드 없는(로비) Local 설정이면 `UnknownArena`로 거부된다; Online 설정에 `tutorialScript`가 있으면 `OverrideNotAllowed`.
- **GIVEN** 튜토리얼과 사격장에서 같은 시드·지형·조준·바람, **THEN** 같은 착탄.

**Rule 11 / F1 — 힌트**
- **GIVEN** 단계 1에서 실패 2 / 4 / 6, **THEN** 레벨 1 / 2 / 3; 레벨 3은 포신 고스트만 있고 각도·방위·파워 숫자가 화면에 없다.
- **GIVEN** 단계 3 레벨 2, **THEN** 가이드는 경쟁형 그대로(바람 미반영).
- **GIVEN** 힌트 3 솔버가 해를 못 찾음, 또는 강좌 B에서 `conditionMet = false`, **THEN** 고스트 없이 건너뛰기 가능 표시.
- **GIVEN** 단계 1 힌트 3, 착탄이 표적 중심 2.5 m(피해 0)인 해만 있는 픽스처, **THEN** 솔버가 성공 판정(수평 3.0 m)으로 그 해를 고스트로 보인다.

**Rule 13 — 보상**
- **GIVEN** 로그인 전 기본 6단계 완료, **WHEN** 처음 로그인, **THEN** 300골드가 한 번 지급; 같은 계정이 다시 완주하거나 다른 기기 기록을 가져와도 추가 지급 없음(서버 플래그).
- **GIVEN** 힌트 3으로 단계 1 성공, **THEN** 보상 자격은 같다.
- **GIVEN** 처음 온라인 대전 진입, 강좌 F 미완료, **THEN** 밴픽 연습 안내가 뜬다.

**F2 — 시간 (플레이테스트 증거)**
- **GIVEN** 처음 하는 테스터 10명, **THEN** 기본 6단계 중앙값 ≤ 12분, 완주율 ≥ 80%.

## Open Questions (미해결 질문)

- ~~튜토리얼 보상~~ → 결정(2026-11-12): 골드(Rule 13).
- ~~밴픽 설명 강좌~~ → 결정(2026-11-12): 강좌 F, 온라인 첫 진입 시 자동 안내.
- **선택 강좌 추가** — 원형 5–12(각 원형 단계 착수 시).
