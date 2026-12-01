# Practice Mode (연습 모드 — 사격장·튜토리얼)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude
> **최종 수정 (Last Updated)**: 2026-11-16 (설계 리뷰 반영)
> **최종 검증 (Last Verified)**: 2026-11-16
> **언어**: 한국어
> **구현 필러 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 4 (Readable Chaos)
> **출처**: 2026-11-13 full 설계 리뷰 — 코어 Rule 15와 Match Setup Rule 14의 practice 규칙을 이 문서로 분리
> (사용자 결정). 사용자 결정 2026-11-13: 내 탱크 무적 + 원위치 복귀, 방어 연습 표적 사격은 턴을 쓰지 않고 내 사격 뒤 1발,
> 튜토리얼 5단계는 practice가 아닌 일반 로컬 매치.

## Summary (요약)

연습 모드는 사격장(Menus Rules 11–14)과 튜토리얼 1–4단계·선택 강좌가 쓰는 **특별한 로컬 매치**다. 내 탱크 1대와
움직이지 않는 표적 1–4개로 이루어지고, 사격·탄도·바람·필드·지형은 실제 매치와 **같은 코드**로 돈다. 다른 점은 승패·턴
딜레이·턴 타이머가 없고, 아무도 체력을 잃지 않으며, 떨어지거나 장외로 나간 탱크는 제자리로 돌아온다는 것뿐이다.

> **Quick reference** — Layer: `Feature` · Priority: `MVP` · Key deps: Deterministic Simulation Core, Match Setup & Roster,
> Arena & Level, Field Effects, CPU AI

## Overview (개요)

연습에서 익힌 감각이 실전에 그대로 통해야 한다(Pillar 1). 그래서 연습 모드는 별도 시뮬레이션을 만들지 않고, 코어에
`practice = true` 설정으로 들어가 **몇 가지 스위치만 끈다**. 이 문서는 그 스위치의 세부(코어 Rule 15가 목록만 가짐),
연습 설정의 형식과 검증(Match Setup Rule 14가 이 문서를 가리킴), 거리 프리셋을 좌표로 바꾸는 방법, 연습 설정 패널의
`PracticeSet` 명령, 방어 연습 표적 사격을 정한다. 화면·메뉴·기록 표시는 Menus & Local Match Lobby, 단계 스크립트와
성공 판정은 Tutorial이 소유한다.

## Player Fantasy (플레이어 판타지)

"실패해도 아무 일도 없는 곳에서, 실전과 똑같은 탄을 원하는 만큼 쏜다." 매치를 기다리지도, 체력을 신경 쓰지도 않고
바람과 거리를 바꿔 가며 한 가지 감각만 반복한다. 연습 결과가 실전과 다르면 연습은 해롭다 — 그래서 수치(피해·게이지)는
실제 1:1과 같고, 다른 것은 생존(체력이 줄지 않고 위기 가속도 없음)·차례(기다리지 않음, 표적 사격은 턴이 아님)·변화 리듬(Rule 11)·방어형 효과의 만료 시점(Rule 13)이다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**설정 (Match Setup Rule 14가 참조)**

1. **구성.** `mode = Local`, `practice = true`. 팀 A에 `Local` 슬롯 정확히 1개, 팀 B에 `Target` 슬롯 1–4개. 표적
   슬롯은 `characterId`(모델·기체 등급·주무기)와 `position (x, z)`를 갖고, loadout·`cpuTier`는 없다. 내 슬롯은
   loadout(Items Rule 8, 무료 선택)과 선택적으로 `initialGaugeOverride`(0–10,000, 선택 강좌 C = 9,000)를 가질 수 있다.
   `firstTeamOverride`·`initialDelayOverride`·`roundLimitOverride`는 거부된다(Match Setup Rule 2, 코드 `PracticeShape`).
2. **인덱스와 수치.** 내 탱크 index 0, 표적 1…n. 첫 팀 추첨 없음. `scalingN = 2`(표적 수와 무관하게 1:1과 같은 최대
   체력·피해). `roundLimit = 0`(라운드 검사 없음). 모든 `delay = 0`.
3. **내 시작 위치.** 경기장 정의 파일의 `practiceOrigin (x, z)`, 높이는 지형 높이 `H(x, z)`(Arena & Level Rule 1).
   방위 초기값은 `practiceForwardDeg`, 각도 45.0°. 스폰 추첨은 없다.
4. **표적 위치.** 설정에 적힌 `(x, z)`, 높이 `H(x, z)`. 로비·튜토리얼 스크립트가 제출 전에 거리 프리셋을 좌표로 바꾼다
   (F1). 표적의 초기 방위는 내 탱크 쪽.
5. **위치 검증 `ValidPracticePoint(p)`.** 설정 시와 런타임(`PracticeSet` 표적 이동) 모두 같은 함수로 검사한다:
   (a) 높이맵 영역 안이고 가장자리에서 `EDGE_WARN_M`(5 m) 이상 — `|x|, |z| ≤ 128 − 5`;
   (b) 경기장 정의 파일의 `holeMask` 위가 아님(Arena & Level Rules 1, 4 — MVP 경기장에는 구멍이 없다; 높이 0, 곧 기반암까지 파인 크레이터는 구멍이 아니다);
   (c) `practiceOrigin`과, 내 탱크의 현재 위치와, 다른 모든 표적의 지정 위치에서 수평 거리 `MIN_TANK_GAP`(10 m) 이상;
   (d) 런타임에서만: 활성 필드와 예고 고스트의 금지 구역 밖(수평 거리 > `r + TANK_CLEARANCE`, `TANK_CLEARANCE` = registry `tank_hit_radius`, Field Effects Rule 10);
   (e) 경사: `p`에서 수평 거리 3 m 안의 모든 정점과 그 4방향 이웃의 **현재 지형** 높이 차 `|Δh|` ≤ 36 cm(20° — Arena & Level V07과 같은 기준, 2026-11-30 Arena 리뷰).
   능선 옆면·절벽·크레이터 벽 위에는 표적을 놓지 않는다.
   설정 시 (d)를 보지 않는 이유: 표적을 먼저 놓고 필드를 뽑으므로(Rule 6) 필드가 표적을 피한다.
6. **필드와 바람 추첨 순서.** 표적과 내 탱크를 먼저 놓은 뒤 필드 배치와 초기 바람을 평소대로 뽑는다(Match Setup Rule
   10 (2)). 필드 위치 검증(Field Effects Rule 10)의 "살아 있는 탱크를 포함하지 않음"이 내 탱크와 표적에 적용된다.

**실행 (코어 Rule 15의 스위치 세부)**

7. **(a) 항상 내 차례.** 내 탱크가 언제나 행동자다. 딜레이 비용·명중 할인·다음 행동자 선택·정규화는 건너뛰고
   `delay = 0`을 유지한다. 턴 타이머가 없어 `Timeout`은 발행되지 않고, 제출되면 거부한다. 턴 tick 상한은 `PRACTICE_TURN_TICK_MAX`(36,000 = 10분)이고, 그보다 큰 tick의 명령은 일반 매치처럼 거부한다(코어 Rule 4a). 남은 tick이 60 이하가 되면 연습 컨트롤러가 권위로서 `PracticeSet(TurnRestart)`를 낸다(튜토리얼 4단계 스크립트도 Rule 15a로 낸다): 턴 tick이 0으로 돌아가고, 위치와 현재 이동 입력은 이어지며(이동 중이면 tick 0부터 같은 방향으로 계속), 이동한 거리는 0이 된다(연습에는 딜레이가 없으므로 불이익 없음). 워터마크도 0이 되며(코어 Rule 4a 계약 표), 아이템 사용 여부와 "이번 턴 행동 명령 받음" 여부는 그대로 유지된다. 턴 종료 단계(바람·필드)는 실행하지 않는다(2026-11-16 설계 리뷰 — 이전의 "잘라서 받기"는 10분 뒤 탱크를 영구히 멈추게 했다).
8. **(b) 종료.** 승리·라운드 검사를 건너뛴다. 매치는 나가기(`Surrender`, 사유 `PracticeExit`) 또는 튜토리얼 스크립트의 `ScriptEnd`(사유 `ScriptEnd`, 사용자 결정 2026-11-16)로 끝나며, 어느 쪽이든 outcome이 없고 아무 기록도 남지 않는다(Damage, Health & Elimination Rule 13).
9. **(c) 체력이 줄지 않음.** 피해 단계에서 내 탱크와 표적에 대한 피격은 평소대로 계산되어 **피해 이벤트(숫자)와 게이지**는
   그대로 나오지만 `hp`는 깎지 않는다. 따라서 아무도 탈락하지 않고, Damage Rule 8a의 "HP 0 이후 버림"도 일어나지 않아 한
   비행의 피해 숫자는 HP 0 버림으로 잘리지 않지만 한 사격 상한(Damage Rule 7a)은 실전처럼 적용되며, 체력 30% 이하 게이지 가속(Special Gauge Rule 6)도 켜지지 않는다. 표적(`Target`)은 게이지를 얻지 않는다(Special Gauge Rule 3).
10. **(c) 제자리로 복귀와 표적 상태** (2026-11-16 설계 리뷰). 피해 단계의 밀기·장외·낙하(Damage Rule 8 (c)–(e))는
    평소대로 적용된 뒤, 피해 단계 끝에서 이 순서로 되돌린다:
    ① **내 탱크**가 장외로 나갔거나 낙하했으면 `practiceOrigin`(높이 `H`)으로 돌아온다. 원점에서 `MIN_TANK_GAP`(10 m) 미만에 표적이 있으면 그 표적을
       먼저 지정 위치로 돌려보내고, 그 지정 위치가 막혀 있으면 그 표적은 `Inactive`가 된다.
    ② **표적**을 index 오름차순으로 처리하며, 앞서 처리한 표적의 새 위치를 다음 판정에 쓴다. 지정 위치를 벗어난 표적은 지정
       위치(높이 `H`)로 돌아와 `AtPoint`가 된다. 단 지정 위치가 다른 탱크의 **현재 위치**(`Inactive` 표적 제외)에서 `MIN_TANK_GAP` 미만이면
       돌아오지 못하고, 장외였으면 `Inactive`, 아니면 `Deferred`(제자리에 남고 맞을 수 있음)가 된다.
    표적 상태는 `AtPoint` / `Deferred` / `Inactive`이며 코어 F6 (7)에 있다(밀림·낙하 직후의 `Displaced`는 이 피해 단계 안에서만
    쓰이고 저장되지 않는다). `Deferred`·`Inactive`는 매 피해 단계 끝에 다시 검사한다.
    **`Inactive`는 어떤 시스템에서도 엔티티가 아니다** — 이 문단이 기준이고 다른 문서는 이곳을 가리킨다: 좌표는 지정 위치로
    저장하고, 보이지 않으며, 탄 충돌(Ballistics Rule 8), 최소 간격(Tank Movement Rule 5(b)), 필드 배치(Field Effects Rule 10),
    피격(Damage Rule 2), 안착·낙하(Damage Rule 8(e))에서 모두 제외된다.
    연습에서는 장외로 나간 탱크도 체력이 줄지 않으므로, Damage Rule 8(e)의 안착·낙하는 그 피해 단계의 (d)에서 장외로 나간 탱크를 건너뛴다. 이동 중 장외(Tank Movement Rule 8)도 같다: 그 tick에 턴이 끝나고(코어 Rule 4a) 내 탱크는 원위치로 돌아온다. 낙하 피해 숫자는
    이벤트로만 표시한다.
11. **(e) 바람·필드 고정.** 연습 설정 패널의 고정 상태에 따라 턴 종료 추첨이 바뀐다(Rule 14).
    **리듬 차이 (사용자 결정 2026-11-16: 문서화만).** 연습은 내 사격 한 번에 턴 종료가 한 번이라, 실전(내 두 사격 사이에 1:1 약 2회,
    4:4 약 8회)보다 바람·필드가 느리게 바뀐다. 실전처럼 바뀌는 바람은 "턴 종료마다 무작위"로 연습한다.
12. **(f) 이동 무제한.** 켜면 Tank Movement Rule 5(a)의 이동량 정지를 건너뛴다(tick 상한 Rule 7은 유지).
13. **(h) 아이템이 줄지 않음.** 아이템을 써도 loadout의 개수가 줄지 않는다. 한 턴 1개 규칙(Items Rule 4)과 효과·추가 딜레이 계산은 그대로다(딜레이는 Rule 7에 따라 적용되지 않음). **방어형 효과**(실드·앵커 등, Items Rule 2)의 만료는 연습에서 "내 다음 턴 시작"이 아니라, 그 다음 턴에 들어오는 표적 사격의 축소 Finalize가 끝날 때 또는 그 턴의 첫 행동 명령을 **적용하기 전** 중 먼저 오는 때로 미룬다(새 방어형 `UseItem`은 만료 뒤에 적용된다) — 방어 연습에서 실전처럼 상대 사격을 막아 준다(사용자 결정 2026-11-16; 코어 F6 (6) `ends` = 1).

**연습 설정 패널 = `PracticeSet` 명령**

14. **설정과 난수.** 모든 `PracticeSet`은 `AwaitingCommand(내 탱크)`에서만 받고, 턴 tick을 가진다(코어 Rule 4). 매치
    스트림을 쓰는 설정은 **명령을 받은 순간** 아래 순서로 뽑는다(코어 Rule 9의 practice 예외).
    | 설정 | 값 | 턴 종료 추첨에 주는 영향 | 즉시 추첨 |
    |---|---|---|---|
    | 바람 고정 | 세기 0–10, 방향 0–359 | 바람 변경 추첨 없음(0회) | 없음; 받는 즉시 바람 세기·방향을 그 값으로 쓴다 |
    | 바람 턴 종료마다 무작위 | — | 모든 턴 종료(사격·넘기기·장외)마다 변경 여부 추첨 없이 세기·방향 2회; 표적 사격 뒤에는 없음 | 없음 |
    | 바람 고정 해제 | — | 평소대로(Field Effects Rule 4) | 없음 |
    | 필드 슬롯 끄기 | 슬롯 번호 | 그 슬롯은 `Dormant`로 고정, 카운트다운·예고·적용 추첨 없음 | 없음 |
    | 필드 슬롯 켜기 | 슬롯 번호 | 그 슬롯은 `Active`로 고정, 카운트다운 없음 | 이미 `Active`면 추첨 없이 그 자리에 고정; `Dormant`면 새 위치 후보(F4)·스핀(토네이도만) — 유효 위치가 없으면 거부 |
    | 필드 위치 다시 뽑기 | 슬롯 번호 | 고정 유지 | 위치 후보(F4)·스핀 — 유효 위치가 없으면 거부 |
    | 필드 위치 지정 `FieldPlace` | 슬롯 번호, 중심 x·z(0.1 m 정수), 스핀(토네이도만, ±1) | 그 슬롯은 `Active`로 고정 | 없음; 위치는 Field Effects Rule 10으로 검증, 실패 시 `NoValidPosition`으로 거부(튜토리얼 강좌 B — 2026-11-17 설계 리뷰) |
    | 필드 고정 해제 | 슬롯 번호 | 평소대로 | 새 카운트다운 1회(현재 상태의 범위: Active 4–10, Dormant 2–5, × `LIFE_SCALE` — 연습에서는 1) |
    | 표적 이동 | 표적 index, (x, z) | — | 없음; `ValidPracticePoint` 실패 시 거부 |
    | 방어 연습 | 켜기/끄기, 쏠 표적 index | — | 없음; 기본 사수 = 켜는 순간 내 탱크 현재 위치에서 가장 가까운 `Inactive`가 아닌 표적, 동률이면 낮은 index — 그때 확정해 F6 (7)에 저장 |
    | 지형 복구 | — | — | 없음; 높이맵을 경기장 초기값으로 |
    | 이동 무제한 | 켜기/끄기 | — | 없음 |
    | 표적 사격 | 표적 index, 무기 `main`, 각도·방위·파워 | — | 없음 (Rule 15, 권위 발행) |
    | 턴 재시작 | — | — | 없음 (Rule 7, 권위 발행) |
    값이 범위 밖이면 거부한다(`ValueOutOfRange`). 필드 슬롯을 고정하는 모든 설정(끄기·켜기·다시 뽑기·`FieldPlace`)은 그 슬롯의 예고(telegraph)와 고스트를 지운다. 켜기(Dormant 슬롯)·다시 뽑기·`FieldPlace`는 이동(move)이 아니다 — 자기 현재 기둥과 자기 고스트는 장애물에서 빼고 나머지 Field Effects Rule 10 조건(다른 슬롯과 그 고스트, 탱크)은 적용한다. `FieldPlace`는 슬롯의 상태·고정 여부와 관계없이 받으며, 증폭기에 스핀을 주거나 토네이도에 스핀이 없으면 `ValueOutOfRange`로 거부한다(2026-11-18 Field Effects 설계 리뷰). 즉시 추첨하는 설정이 유효 위치를 찾지 못해 거부되면 매치 스트림을 명령 전 상태로 되돌린다(추첨 전 스트림 상태를 복사해 두고 성공했을 때만 반영) — 거부는 상태를 바꾸지 않는다(코어 Rule 5). 표적 수 변경(1–4)은 `PracticeSet`이 아니라 **새 연습 매치를 만드는 것**이다(로비가 현재
    설정으로 다시 셋업; 지형·바람은 새로 시작).
15. **방어 연습 표적 사격 (사용자 결정).** 방어 연습이 켜져 있으면, 내 `Fire`가 Finalize된 직후(다음 내 턴의 첫 명령
    전에) 연습 컨트롤러(코어 밖, 로컬 권위 쪽)가 `PracticeSet(표적 사격)`을 한 번 낸다. 튜토리얼 스크립트도 같은 명령을
    단계가 요구할 때 낸다.
    - 발행과 공격자: 연습 컨트롤러가 권위로서 발행한다(코어 Rule 4a 출처). 명령에는 행동자(index 0) 태그를 달고 **공격자**는 명령 값의 표적 index이므로, 내 탱크 피격은 자기 피격이 아니고 방어 단계가 열린다. 저장된 사수가 `Inactive`이면 그 회는 쏘지 않고 "사격 불가"로 처리한다.
    - 받는 시점: `AwaitingCommand(내 탱크)`에서 이번 턴에 아직 행동 명령(이동·아이템·발사·넘기기)을 받지 않았을 때만.
    - **입력 잠금:** 표적 사격이 예정되면 표적 사격이 끝나거나 "사격 불가"가 나올 때까지 로컬 권위는 내 행동 명령과 다른 `PracticeSet`을 받지 않고 보류한다(지형 복구가 조준 계산 중에 지형을 바꾸는 일도 막는다). 조준 계산은 내 탄의 비행 연출 동안 진행할 수 있다 — 계산 방식·예산은 CPU AI의 솔버 모드(CPU AI Rule 14b). 턴 tick 시계는 `AwaitingCommand` 밖에서, 그리고 표적 사격이 예정된 동안 멈춘다. 그래서 표적 사격은 그 턴의 tick 0(워터마크 0)에 찍히고, 보류한 명령은 잠금이 풀릴 때의 시계로 다시 찍혀 적용된다(코어 Rule 4a 계약 표). 잠금은 표적 사격 연출이 끝난 뒤(그 표적 비행의 `FlightPresentationEnded` — Camera Rules 11a, 11c; 표적 사격 재생은 내 비행 연출이 끝난 뒤 시작) 풀리고, 보류된 이동 입력은 가장 최근 것 하나만 남긴다. `Surrender`와 일시정지는 잠금 대상이 아니다.
    - 무기: 그 표적 캐릭터의 **주무기**(게이지 조건 없음).
    - 조준: CPU AI 솔버 모드(CPU AI Rule 14b — 바람·필드 지식 1.0, **오차 0**, 고정 격자 1,058회, 결정적 동률 처리, 스트림 미사용)로 내 탱크를 노린다. 명중(전 탄 모드 `TrialOutcome`으로 CPU가 계산한 내 탱크 피해 > 0) 해가 없으면 `CannotShoot` → 쏘지 않는다(이벤트 "사격 불가" 표시 — 이 이벤트는 코어가 아니라 연습 컨트롤러가 낸다).
    - 처리: 일반 `Fire`처럼 `Resolving`으로 가고, 내 탱크에 피격이 있으면 방어 단계가 열린다. 빗나가면 방어 단계 없이 끝난다.
    - **턴을 쓰지 않음:** 이 비행의 Finalize는 피해 단계(Rule 9–10 적용 — 크레이터는 실제로 생김)와 게이지(내 방어 판정
      보너스, Special Gauge)만 실행하고, 딜레이·승리·라운드·턴 카운터·바람·필드 수명·다음 행동자·턴 시작 단계는 건너뛴다.
      바람과 필드는 조준하던 그대로다(Pillar 4). 해시를 만들지 않으며 턴 경계가 아니다(코어 Rule 12).
15a. **튜토리얼 반복 사격 (Tutorial 단계 4, 2026-12-01).** 튜토리얼 4단계 스크립트는 이번 턴에 행동 명령을 받지 않은 채로 표적 사격을 되풀이한다: 직전 표적 비행의 `FlightPresentationEnded` 1.5초 뒤(입력 잠금이 풀린 뒤) `PracticeSet(TurnRestart)`(Rule 7 — 턴 tick·워터마크 0, "행동 명령 받음" 없음 유지)를 내고, 이어서 같은 tick 0에 `PracticeSet(표적 사격)`을 낸다(Rule 15의 받는 시점 조건을 그대로 만족). 표적 사격이 "사격 불가"로 끝나 비행이 없으면 그 표시 1.5초 뒤 같은 방식으로 다시 낸다. 이 단계에서는 입력 계층이 행동 입력을 막는다(Tutorial Rule 5).
- **GIVEN** 튜토리얼 4단계, 행동 없음, **WHEN** 표적 비행 연출 종료 + 1.5초, **THEN** `TurnRestart` 뒤 tick 0 표적 사격이 받아들여진다(`TickBackwards` 없음).

### States and Transitions (상태와 전이)

코어 상태표(코어 States)를 그대로 쓴다. 연습에서 달라지는 전이만 적는다.

| 상태 | 연습에서의 차이 |
|---|---|
| `AwaitingCommand(local)` | 행동자는 항상 index 0. `PracticeSet`을 받음. `PracticeSet(표적 사격)` → `Resolving` |
| `Resolving` → `AwaitingDefense` | 표적 사격이 내 탱크를 맞힐 때만 열림. 표적에는 방어 단계가 없다(피해 감소 없이 계산) |
| `Finalizing` | 내 사격: 스위치 (a)(b) 적용. 표적 사격: Rule 15의 축소 Finalize |
| `Ended` | `Surrender`(사유 `PracticeExit`) 또는 튜토리얼 1–4단계·강좌 A–E 스크립트의 `ScriptEnd`(사유 `ScriptEnd`) |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 방향 | 내용 |
|---|---|---|
| Deterministic Simulation Core | → | 스위치 목록(코어 Rule 15)의 세부, `PracticeSet` 설정, 추첨 예외(코어 Rule 9) |
| Match Setup & Roster | → | 연습 설정 형식·검증(Match Setup Rule 14가 참조), 거부 코드 `PracticeShape`·`PracticeTargetPosition` |
| Arena & Level | ← | `practiceOrigin`, `practiceForwardDeg`, 높이맵, 훈련장 |
| Field Effects | ← / → | 필드 배치는 표적을 피함; 고정 시 턴 종료 추첨 생략 |
| Damage, Health & Elimination | ← / → | 피해 계산은 그대로, `hp` 미적용, 사유 `PracticeExit` |
| Special Gauge | ← | 게이지 획득은 그대로 |
| CPU AI | ← | 표적 사격 조준(솔버, 오차 0) |
| Items | ← | 효과 그대로, 개수 소모 없음 |
| Menus & Local Match Lobby | ← | 사격장 화면·연습 설정 패널·기록(Rules 14–18), 프리셋 선택 |
| Tutorial | ← | 단계 1–4·선택 강좌 A·B·C·D·E의 연습 설정과 스크립트 |

## Formulas (공식)

### F1. 거리 프리셋 → 표적 좌표

The practice_target formula is defined as:

`fwd = (cos f, sin f)`, `side = (−sin f, cos f)`, `target_k = origin + d × fwd + (L + (k − (n − 1) / 2) × TARGET_SPACING) × side` (k = 0 … n−1)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| origin | float32 (m) × 2 | 경기장 안 | data file (Arena `practiceOrigin`) | 내 시작 위치 (x, z) |
| f | int32 (deg) | 0–359 | data file (Arena `practiceForwardDeg`) | "정면" 방향; 0° = +X, 90° = +Z (Tank Movement와 같은 규약) |
| d | float32 (m) | 프리셋 40 / 90 / 150, 무작위 40–150, 스크립트 20–180 | 설정 (Menus Rule 12 사격장 설정·Rule 13 연습 설정 패널, Tutorial) | 앞쪽 거리 |
| L | float32 (m) | −100–100 (기본 0) | 설정 (튜토리얼 스크립트) | 옆 이동 — 튜토리얼 2단계 "측면 40 m" = 40 |
| n | int32 | 1–4 | 설정 | 표적 수 |
| TARGET_SPACING | float32 (m) | 20 | data file | 표적 사이 옆 간격 |
| target_k | float32 (m) × 2 | — | calculated | k번째 표적 (x, z) |

**Output Range:** n = 4이면 옆 오프셋 −30, −10, +10, +30 m — 표적끼리 20 m, 내 탱크와 ≥ 40 m. 결과는 Rule 5로 검증하고, 하나라도 실패하면 d를 10 m 줄여 최대 3회 다시 계산하며(d ≥ 20), 그래도 실패하면 로비가 "이 거리에 놓을 수 없음"을 표시하고 가까운 프리셋을 제안한다.
**Example:** 잔해 분지 origin (−70, 0), f = 0°, d = 90, n = 2 → (20, −10), (20, 10) — 능선(|x| ≤ 12) 바로 뒤 분지 바닥이라 높은 각도가 필요한 어려운 표적이다.
튜토리얼은 평평한 훈련장(Arena & Level Rule 14a)에서 하므로 1단계 d = 60, L = 0 → (−10, 0); 2단계 d = 60, L = 40 → (−10, 40)이 그대로 유효하다. 같은 좌표가 잔해 분지에서는
능선 옆면이라 Rule 5 (e)로 거부된다.

**무작위 프리셋:** 로비의 시드 지정 가능한 난수(매치 스트림 아님 — 좌표가 설정에 들어가므로 결정론에 영향 없음; 테스트는 시드를 주입)로 `d ∈ [40, 150]`, 방향 `f + 정수 [−30, 30]`°(0–359로 감음)를 뽑아 F1을 계산하고, Rule 5 실패 시 최대 16회 다시 뽑은 뒤 "중간" 프리셋으로 대체한다.
**맵 누르기:** 누른 점을 그대로 `ValidPracticePoint`로 검사한다.

## Edge Cases (예외 상황)

- **내 탱크가 자기 탄의 크레이터로 떨어짐**: 낙하 피해 숫자만 표시, 높이 변화가 2 m를 넘어 낙하로 판정되면 원위치로 복귀(Rule 10).
- **이동 무제한으로 표적 지정 위치 10 m 안에 들어감**: Tank Movement 최소 간격이 표적 본체를 막는다. 표적이 밀려 지정 위치가 빈 동안 내 탱크가 그 근처로 오면 표적은 `Deferred`가 되어 복귀를 미룬다(Rule 10 ②).
- **표적 사격의 명중 해가 없음**(능선에 가림): 쏘지 않고 "사격 불가" 이벤트. 방어 연습은 다음 내 사격 뒤 다시 시도한다.
- **표적 사격 중 나가기**: `Surrender`는 모든 상태에서 받으므로 진행 중 비행은 버리고 `PracticeExit`.
- **지형 복구 시 탱크가 공중에 뜸**(흙 쌓기로 올라간 자리): 복구 후 모든 탱크 높이를 `H`로 다시 맞춘다(낙하 판정 없음).
- **필드 켜기에 유효 위치가 없음**(탱크·표적이 필드 구역을 메움): 명령 거부, 패널에 "놓을 자리 없음".
- **표적 수 1–4를 바꿈**: 새 연습 매치(Rule 14). 바람 고정 등 패널 설정은 로비가 새 매치에 다시 보낸다.

## Dependencies (의존성)

**Upstream (이 문서가 의존):** Deterministic Simulation Core(Rule 15 스위치, `PracticeSet`), Match Setup & Roster(Rule 14, 거부 코드),
Arena & Level(`practiceOrigin`, `practiceForwardDeg`), Field Effects(배치·수명), Damage, Health & Elimination, Special Gauge,
Tank Movement, Items, CPU AI(솔버).

**Downstream (이 문서에 의존):** Menus & Local Match Lobby(사격장 Rules 14–18), Tutorial(Rule 9).

## Tuning Knobs (튜닝 노브)

| 노브 | 기본 | 범위 | 영향 |
|---|---|---|---|
| `TARGET_SPACING` | 20 m | 12–40 | 여러 표적의 옆 간격(≥ 10 m 필수) |
| 거리 프리셋 | 40 / 90 / 150 m | 20–180 | 사격장 기본 거리 |
| 무작위 프리셋 범위 | 40–150 m, ±30° | — | 무작위 연습의 폭 |
| `PRACTICE_TURN_TICK_MAX` | 36,000 tick (10분) | 1,800–216,000 | 한 연습 턴의 이동 계산 상한 |
| 표적 사격 조준 오차 | 0 | 0–최저 티어 σ | 방어 연습의 정확도 |

## Acceptance Criteria (인수 기준)

- **GIVEN** 내 탱크 1 + 표적 3(표준 기체), **WHEN** 셋업, **THEN** 내 탱크 index 0이 `practiceOrigin`에 있고, 모든 maxHp 2,500,
  피해 배율 10, `roundLimit` 0, 매치 스트림은 필드 배치 + 초기 바람 추첨만큼만 진행했다.
- **GIVEN** 잔해 분지, d = 90, n = 2, **WHEN** F1 계산, **THEN** 표적은 (20, −10), (20, 10).
- **GIVEN** 표적 좌표가 x = 125(가장자리 3 m), 시험 경기장의 구멍 마스크 위, 다른 표적에서 9 m, `practiceOrigin`에서 9 m 중 하나, **WHEN** 셋업 또는
  `PracticeSet(표적 이동)`, **THEN** 셋업은 `PracticeTargetPosition`, `PracticeSet`은 `NoValidPosition`(코어 Rule 5)으로 거부되고 상태는 그대로다; 정확히 10 m는 통과한다.
- **GIVEN** 잔해 분지 표적 좌표 (−10, 0)(능선 옆면, 높이 차 425 cm/m) 또는 3 m 안 이웃 차 37 cm인 시험 경사, **WHEN** 셋업 또는 `PracticeSet(표적 이동)`, **THEN** `PracticeTargetPosition` / `NoValidPosition`; 차 36 cm와 (−20, 0)은 통과. 런타임에 크레이터로 경사가 생긴 곳으로의 표적 이동도 같은 이유로 거부된다.
- **GIVEN** 루멘(표준) 주무기(포톤 빔, B 46, 빔 반경 3.5 m — Archetypes Rule 8)의 빔이 표적에서 수평 3.5 m 안에 떨어짐(증폭 없음), **WHEN** Finalize, **THEN** 피해 이벤트 460, 표적 hp 2,500 그대로,
  방어 단계는 열리지 않았다, 상태는 `AwaitingCommand(0)`, 내 delay 0.
- **GIVEN** 시험 무기 데이터(12발, B 25, 모두 직격, 증폭 없음)로 한 표적을 쏨, **WHEN** Finalize, **THEN** 피해 이벤트 12개의 `judged`가 모두 250(합 3,000)이고, 한 사격 상한(최대 체력 2,500, 등급 None → `capEff` 1,250, Damage Rule 7a)으로 처음 5개는 `dealt` 250, 6번째부터는 `dealt` 0 + `capped`이며(`dealt` 합 1,250), 표적 hp는 2,500 그대로다.
- **GIVEN** 내 탄의 폭발이 내 탱크를 맞힘(체력 30% 상당), **WHEN** Finalize, **THEN** 내 hp는 그대로이고 다음 게이지 획득에 ×1.5가 없다.
- **GIVEN** 이동 무제한 켬, `MoveInput`으로 내 탱크가 장외로 나감, **WHEN** 진행, **THEN** 턴이 끝나고 내 탱크는 `practiceOrigin`(높이 H)에 있으며
  매치는 `Ended`가 아니다.
- *(표적 변위 AC는 테스트용 변위 주입 훅으로 검증한다 — MVP에는 밀기 무기가 없다.)*
- **GIVEN** 주입 훅으로 표적이 장외로 밀리고 지정 위치가 비어 있음, **WHEN** 피해 단계 끝, **THEN** 표적은 지정 위치(높이 H)에 있다.
- **GIVEN** 바람 고정 7·90°, **WHEN** 20번 사격, **THEN** 매 턴 시작 바람이 7·90°이고, 매치 스트림은 20턴 동안 바람 추첨을 한 번도 하지 않았다;
  "턴 종료마다 무작위"면 턴 종료마다 정확히 2회(`rand_*` 호출) 추첨했다.
- **GIVEN** 필드 슬롯 0 끄기, **WHEN** 10턴, **THEN** 슬롯 0은 `Dormant`이고 그 슬롯의 카운트다운·예고 추첨이 0회다; **WHEN** 켜기, **THEN**
  명령을 받은 순간 위치 후보·스핀 추첨이 일어나고 그 위치는 어느 탱크의 r + 3 m 안에도 없다.
- **GIVEN** 방어 연습 켬, **WHEN** 내 `Fire`가 Finalize, **THEN** 표적 사격이 1회 일어나 내 탱크에 방어 단계가 열리고 판정 등급이 이벤트에
  있으며, 내 hp·바람·필드 카운트다운·턴 카운터는 표적 사격 전과 같다.
- **GIVEN** 이번 턴에 `MoveInput`을 이미 받음, **WHEN** `PracticeSet(표적 사격)`, **THEN** `WrongPhase`로 거부.
- **GIVEN** 아이템 "실드" 1개, **WHEN** 3턴 연속 사용, **THEN** 3번 모두 받아들여지고 loadout 개수는 1 그대로다.
- **GIVEN** 연습 매치, **WHEN** `Surrender`, **THEN** `Ended`, 사유 `PracticeExit`, 승패 기록 없음; **WHEN** `Timeout` 제출, **THEN** `ModeNotAllowed`로 거부.
- **GIVEN** 튜토리얼 1–4단계·강좌 A–E의 연습 매치, **WHEN** 스크립트가 `ScriptEnd`, **THEN** `Ended`, 사유 `ScriptEnd`, outcome·기록 없음.
- **GIVEN** 연습 매치, 아무 명령 없이 턴 tick이 35,940에 닿음, **WHEN** 진행, **THEN** 연습 컨트롤러가 `TurnRestart`를 내고 턴 tick과 워터마크는 0, 위치는 그대로, 바람·필드 카운트다운도 그대로이며, 이어지는 `MoveInput(t = 10)`은 받아들여진다; **GIVEN** turnTick 36,001인 명령, **THEN** `TickAboveMax`로 거부.
- **GIVEN** 표적 사격이 내 탱크를 맞힘, **WHEN** 해결, **THEN** 공격자는 쏜 표적이고 내 탱크에 방어 단계가 열린다.
- **GIVEN** n = 2 기본 배치(표적 (20, −10), (20, 10)), 내 탱크가 원점, **WHEN** 방어 연습을 켬, **THEN** 사수는 index 1.
- **GIVEN** 실드를 쓰고 쏨, 방어 연습 켬, **WHEN** 표적 사격이 내 탱크를 맞힘, **THEN** 실드 감소가 적용되고, 그 뒤에 실드가 만료된다.
- **GIVEN** 방어 연습 끔, 실드를 쓰고 쏨, **WHEN** 다음 턴 첫 `MoveInput`, **THEN** 실드는 그 명령이 적용되기 전에 만료된다.
- **GIVEN** 표적 사격이 예정됨, **WHEN** 그 사이 `MoveInput`이 들어옴, **THEN** 표적 사격이 tick 0에 먼저 처리되고, `MoveInput`은 잠금이 풀린 시점의 tick으로 다시 찍혀 거부 없이 적용된다.
- **GIVEN** 주입 훅으로 밀린 표적(장외 아님)의 지정 위치 10 m 안에 내 탱크가 있음, **WHEN** 피해 단계 끝, **THEN** 표적은 `Deferred`; **WHEN** 내 탱크가 15 m 떨어진 뒤 다음 피해 단계 끝(예: `SkipTurn`의 Finalize), **THEN** `AtPoint`; **GIVEN** 같은 상황에서 표적이 장외로 밀림, **THEN** `Inactive`이고, 그 표적 좌표를 중심으로 한 폭발(주입)에도 그 표적의 피해 이벤트는 0이며 탄은 그 자리를 통과한다.
- **GIVEN** 모든 위치가 막힌 상태에서 "필드 켜기", **WHEN** 거부, **THEN** 매치 스트림과 정규 바이트가 명령 전과 같다.

## Open Questions (미해결 질문)

- **훈련장 데이터** — `practiceOrigin` (−70, 0), 정면 0°는 Claude 기본값. 훈련장 변형(강좌 A 언덕·절벽, 강좌 B 필드)의 원점도 같게 둔다 → Arena & Level에서 확정.
- **표적 사격 정확도** — 오차 0은 방어 연습에 맞지만 "실전처럼 빗나가는 탄"을 연습할 옵션이 필요할 수 있다(플레이테스트).
- **90 m 프리셋이 잔해 분지 능선 바로 뒤** — 의도된 어려운 거리로 두었다. ~~사격장 기본 맵~~ → 결정(2026-11-30, Menus Rule 12): 첫 실행 훈련장, 이후 지난 값.
