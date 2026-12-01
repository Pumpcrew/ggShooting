# 메뉴 & 로컬 대전 로비 (Menus & Local Match Lobby)

> **상태 (Status)**: Approved (2026-11-30 — first review NEEDS REVISION; 2 reduced-scope rounds)
> **작성 (Author)**: user + Claude (ux-designer, systems-designer, ui-programmer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-11-30
> **최종 검증 (Last Verified)**: 2026-11-30
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: MVP 가설 "한 판 더"(컨셉 — 매치까지 빠르게), Pillar 4 (Readable Chaos — 안티 필러 "한 화면에 모든 정보"를 피함)

## Summary (요약)

게임을 켜서 AI 대전을 시작하고, 끝나면 결과를 보고 다시 하는 흐름의 모든 화면이다: **타이틀 → 메인 메뉴 → 로컬 대전 로비 → 로딩 →
(매치) → 일시정지 → 결과**, 그리고 **사격장**. MVP는 로그인 없는 로컬 AI 대전만 있고, 로비는 **두 층**(기본 층 + "팀 편집" 시트)이다.
목표는 **첫 실행 3번의 입력으로 매치 시작**, 연속 매치는 1번이다.

> **빠른 참조** — 계층: `UI` · 우선순위: `MVP` · 핵심 의존: `Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, CPU AI, Items, Practice Mode`

## Overview (개요)

MVP 가설("3D 조준·방어 판정·턴 딜레이가 들어간 팀 턴제 포격전이 재미있는가")은 AI 대전으로 검증한다(컨셉). 그래서 메뉴는 짧고, 로비는 기본값으로
바로 시작할 수 있으며, 지난 설정을 기억해 "다시 하기"가 한 번에 된다. 온라인(로그인, 매칭, 친선전 방, 밴픽)은 Alpha에서 이 구조에 메뉴 항목을 더한다.
이 GDD는 화면 목록과 이동, 로비 항목과 매치 설정 변환·검증, 일시정지·나가기·결과·상세 통계, 사격장 화면 흐름, 웹 특유의 처리를 정한다.
설정 화면 세부는 Settings & Accessibility와 각 GDD가, 사격장의 실행 규칙은 Practice Mode가 소유한다.

## Player Fantasy (플레이어 판타지)

"켜자마자 한 판, 끝나자마자 한 판 더." 결과 화면에서 무엇이 승부를 갈랐는지(역전 순간, 내 PERFECT, 큰 한 방) 한눈에 보고, 버튼 하나로 다시 붙는다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**화면 흐름**

1. **화면 목록과 이동.**

   | 화면 | 들어오는 곳 | 나가는 곳 |
   |---|---|---|
   | 타이틀 | 실행 | 메인 메뉴(첫 입력 — Rule 3a) |
   | 메인 메뉴 | 타이틀, 결과, 사격장 나가기 | 로컬 대전 로비, 사격장 설정, 설정, (PC) 종료 |
   | 로컬 대전 로비 | 메인 메뉴, 결과("로비로") | 로딩(시작), 메인 메뉴(뒤로) |
   | 사격장 설정 | 메인 메뉴 | 로딩(시작), 메인 메뉴(뒤로) |
   | 로딩 | 로비, 사격장 설정, 결과("다시 하기") | 매치 / 사격장 |
   | 매치 | 로딩 | 일시정지, 결과 |
   | 사격장 | 로딩 | 일시정지(사격장) |
   | 일시정지 | 매치·사격장(Rule 8 원인) | 계속, 설정, 항복 → 결과, 나가기 → 메인 메뉴(Rule 8); 사격장은 계속·설정·나가기 → 사격장 설정 |
   | 결과 | 매치 끝(`Ended`) | 로딩(다시 하기), 로비, 메인 메뉴, 상세 통계 |
   | 설정 | 메인 메뉴, 일시정지 | 들어온 곳 |
   | HUD 편집 | 설정 > 화면 > HUD 편집(게임 밖에서만 — HUD Rule 19, Settings Rule 5) | 설정 |

   겹쳐 뜨는 것(overlay): CPU 난이도 패널, 팀 편집 시트, 로드아웃 시트, 확인 창, 회전 안내(어느 화면 위에나). 화면마다 Esc·Android 뒤로 = 맨 위 overlay 닫기,
   overlay가 없으면 Rule 1의 "뒤로"(매치·사격장에서는 일시정지). 버튼은 처리 중 다시 눌러도 첫 입력만 처리한다(연타 방지, 모든 화면).
2. **메인 메뉴 항목 (MVP).** "AI 대전"(가장 크게, 기본 선택), "사격장"(Rule 14), "설정", PC에서만 "종료". Vertical Slice에 "튜토리얼", Alpha에 "온라인 대전"(랭크·일반·친선전),
   "로그인/계정"이 더해진다. 아직 없는 기능은 메뉴에 보이지 않는다(회색 "준비 중" 금지 — 첫인상). HUD 편집은 설정 안에서 연다(진입점 하나).
3. **입력 수 목표 (F1, 사용자 결정 2026-11-30).** 첫 실행: 타이틀 첫 입력 → "AI 대전" → 로비 기본값 그대로 "시작" = 3번. 첫 실행에도 CPU 난이도 패널은 **자동으로 열리지 않는다**
   (기본 티어 3, 로비의 "CPU 난이도" 칩으로 연다 — Rule 4a). 두 번째부터 로비는 지난 설정을 불러오고(Rule 10), 결과 화면 "다시 하기"는 1번.
   VS의 튜토리얼 첫 안내(Tutorial Rule 1)는 메인 메뉴 위 배너로 두어 입력을 요구하지 않는다(무시하고 "AI 대전"을 누를 수 있음).
3a. **"입력 1번"의 정의.** 키 누름, 클릭, 터치 시작 하나. 타이틀 첫 입력 하나가 순서대로 ① 오디오 시작(Audio Rule 15), ② 전체 화면 요청, ③ 가로 고정 시도(Rule 11)를 한다
   — 셋 다 브라우저가 사용자 입력 처리 안에서만 허락하므로 같은 입력에 묶는다. 브라우저의 전체 화면 허락 팝업은 입력으로 세지 않는다.
3b. **광과민성 안내 (2026-12-01, Settings Rule 9a).** 첫 실행 타이틀 화면에 한 줄(문구 정본은 Settings Rule 9a)(입력을 요구하지 않음, 입력 수 F1에 포함 안 됨).

**로컬 대전 로비 (두 층 — 사용자 결정 2026-11-30)**

4. **기본 층 (한 화면, 모바일 가로 포함).**

   | 항목 | 값 | 기본값 |
   |---|---|---|
   | 팀 인원 | 1:1 · 2:2 · 3:3 · 4:4 | 1:1 |
   | 내 캐릭터 | 사용 가능 캐릭터(MVP 4명) + 무작위 | 노바 |
   | 맵 | 사용 가능 `Arena` + Random(Arena Rule 16 — 로컬은 기기 주인이 고름; `Training` 제외) | Random |
   | CPU 난이도 칩 | "CPU 난이도 · 티어 n"(모든 CPU가 같으면) / "CPU 난이도 · 섞임" — 누르면 Rule 4a 패널 | 내 기본 티어(없으면 3) |
   | 아이템 | 켜기/끄기(`itemsEnabled`) + 로드아웃 요약(5칸 아이콘) — 누르면 로드아웃 시트(Rule 4c) | 켜기, 지난 로드아웃(첫 실행은 빈 칸) |
   | 팀 편집 | 버튼 — 누르면 팀 편집 시트(Rule 4b) | — |
   | 시작 | Rule 5 검증 통과 시 활성 | — |

   캐릭터 옆에 기체 등급 아이콘·원형·무기 이름(수치 없음 — Archetypes Rule 11). 가이드는 로컬에서 안내형 고정이라 로비에 표시하지 않는다(Aiming Rule 11, Match Setup — `guideMode = Assist`).
   모든 터치 대상 ≥ 48 dp(Input Rule 9), 키보드·게임패드 포커스 순서는 표의 위에서 아래(시작이 마지막, 기본 포커스는 시작).
4a. **CPU 난이도 패널.** 티어 1…T(CPU AI Rule 6, MVP T = 8)를 세로 목록으로. 각 티어에 이름(Ranking 확정 전에는 "티어 n")과 **종합 막대 1개**(사용자 결정 2026-11-30 —
    CPU AI의 매개변수는 모두 하나의 `f = (t − 1)/(T − 1)`로 함께 오르므로 축별 막대는 같은 값이 된다): 막대 칸 = `1 + RoundHalfAwayFromZero((BARS − 1) × f)`(`BARS` 5 — 1–5칸).
    - **적용 범위 탭:** "모든 CPU"(기본) / "아군 CPU" / "적 CPU" / "슬롯별". 고르면 해당 슬롯에 바로 반영.
    - **"이 티어를 기본으로":** 새 슬롯·다음 로비의 기본값이 된다(Rule 10). 패널에서 티어를 고르기만 하면 기본은 바뀌지 않는다.
4b. **팀 편집 시트.** 왼쪽 우리 팀, 오른쪽 적 팀 슬롯 목록(F2: 아군 CPU = s − 1, 적 CPU = s). 슬롯마다 캐릭터(또는 무작위)와 티어(칩), 팀별 "모든 CPU 티어 한 번에".
    "CPU 아이템: 없음 / 무작위 / 티어에 따라"(Items Rule 9, CPU AI Rule 12k — 기본 무작위). 캐릭터 중복 허용(Match Setup Rule 3 — 로컬; Ban/Pick 로컬은 픽만·중복 허용).
    4:4 모바일은 슬롯 타일(초상화 + 티어 숫자)로 줄이고 세로 스크롤 없이 두 열.
4c. **로드아웃 시트.** 15종(Items Rule 3) 중 5칸을 자유롭게(같은 아이템 여러 칸 허용 — Items Rule 9, 재화 없음). `itemsEnabled`를 끄면 내·CPU 로드아웃이 모두 빈 목록이 된다.
5. **매치 설정 변환과 검증.** "시작"을 누르면 로비가 먼저 무작위 항목을 정하고(Rule 6), 다음 설정을 만들어 Match Setup의 검증 함수(Rule 2 — 시작 버튼 활성 판단에도 같은 함수)를 부른다:

   | 필드 | 값 |
   |---|---|
   | `mode` / `queue` / `practice` | Local / 없음 / false |
   | `guideMode` | Assist(Competitive는 `GuideModeNotAllowed`) |
   | `teamSize`, 슬롯 | 인원, 슬롯 0 = 나(Local Human), 나머지 Cpu + 구체 `characterId`·`cpuTier` |
   | `arenaId`, `arenaContentHash` | Rule 6 결과와 그 해시(Arena Rule 1a) |
   | `itemsEnabled`, 슬롯별 `loadout` | 로비 값; CPU 로드아웃은 Rule 6에서 구체 item id 5개 이하로 |
   | 오버라이드(`roundLimitOverride`, `initialDelayOverride`, `initialGaugeOverride`) | 없음(공식 라운드 제한 25/18/15/14 — Match Setup Rule 7) |
   | `matchSeed` | 기기 암호학적 난수 u64(웹은 Web Crypto — 구현 ADR), 테스트는 주입 |
   | 표시 이름 | "나", CPU는 캐릭터 이름 + 번호(티어 표시 없음 — Match Setup Rule 12) |

   - **사람 슬롯 필수(사용자 결정 2026-11-30):** 로비는 CPU만으로 된 매치를 만들지 않는다. CPU끼리의 매치는 테스트 하네스 전용이다(Match Setup Edge Case 수정 요청).
   - **거부되면:** 로비에 머물고 그 항목을 붉게 표시 + 코드별 한 줄 안내(예: `DisabledCharacter` → "이 캐릭터는 지금 쓸 수 없어요"), 로그를 남긴다. 정상 경로에서는 Rule 10의 정리 때문에 거부가 나지 않아야 한다(AC).
6. **무작위 처리.** 시작 버튼을 누르는 순간, 검증 전에 정한다(결과는 설정에 구체 값으로 기록, 매치 시드와 별개):
   - **맵:** Arena F3 `random_arena`(`IArenaPicker` — 균등, 사용 가능 `Arena` 목록, `Training` 제외).
   - **캐릭터·CPU 로드아웃:** 주입 가능한 로비 picker(`ILobbyPicker` — 실제는 기기 난수, 테스트는 시드 PRNG)로. 캐릭터는 사용 가능(enabled) 목록에서 균등(거부 샘플링, modulo 편향 없음).
     CPU 로드아웃 "무작위"·"티어에 따라"는 CPU AI Rule 12k의 규칙(정밀 조준·위치 교환 제외 등)대로 5칸을 구체 id로.
   - 로딩 화면에 뽑힌 맵·캐릭터를 크게 보인다. "다시 하기"는 이 단계부터 다시 뽑는다.

**로딩**

7. 로딩 화면: 맵 이름·미리보기, 양 팀 캐릭터 초상화와 CPU 티어(우리 팀만 — Match Setup Rule 12), 셋업 뒤 **첫 행동 팀과 턴 순서**(Match Setup UI 요구사항), 조작 팁 한 줄(무작위).
   진행률은 두 단계: 웹 첫 실행의 엔진·에셋 다운로드(로더 진행률), 매치 준비(경기장·에셋 로드 → `Setup`). 다운로드 실패·오프라인이면 "다시 시도" 버튼.
   목표: 캐시가 찬 상태에서 "시작" → `Setup` 첫 프레임 ≤ 3초(기준 기기 — 성능 ADR, Hit Feel Rule 17과 같은 기기).

**일시정지·나가기·결과**

8. **일시정지(로컬만 실제 정지).**
   - **원인 `PauseReason`:** 상태형 {Menu(Esc·M·일시정지 버튼 — P는 턴 넘기기, Input Rule 4), Hidden(탭 숨김 `visibilitychange`), Blur(창 포커스 잃음), Portrait(터치 기기에서 `screen.orientation`이 세로, 없으면 화면 높이 > 폭 — PC 창은 해당 없음)},
     일회형 {FullscreenExit(전체 화면이 풀림 — 일시정지 메뉴를 연 순간 풀린다, 창 모드로 계속할 수 있음)}. 상태형이 하나라도 남아 있거나 일회형이 걸리면 정지.
   - **멈추는 것:** 로컬 턴 시계(코어 Rule 4a), 판정 시계 `pausedMs`(Defense Rule 11b), 비행 재생·연출 시계(Hit Feel F4), 매 프레임 나눠 도는 CPU 계산, 소리(Audio). 코어 `MatchState`는 바뀌지 않는다(정지는 표시 계층).
     충전 중이었으면 충전은 취소(Input Rule 13).
   - **재개:** Hidden·Blur·Portrait·FullscreenExit가 모두 풀려도 저절로 재개하지 않고 **일시정지 메뉴가 열린 채** "계속"을 눌러야 이어진다(`Menu`를 뺀 상태형 원인이 남아 있으면 "계속" 비활성). 일시정지 화면에서 Esc·Android 뒤로 = 확인 창이 열려 있으면 취소, 아니면 "계속"과 같다(`Menu`를 뺀 원인이 남아 있으면 아무 동작 없음).
   - **메뉴:** 계속 / 설정 / 항복 / 메인 메뉴로 나가기. 항복·나가기는 확인 한 번. **항복** = 코어 `Surrender`(나, 탈락해 관전 중이어도 사람이면 가능 — 코어 Rule 4) → 결과 화면(사유 `Surrender` — Damage Rule 13).
     **나가기(사용자 결정 2026-11-30)** = 같은 `Surrender`를 보내 결과를 기록한 뒤 결과 화면 없이 메인 메뉴로.
   - **사격장:** 메뉴는 계속 / 설정 / 나가기. 나가기 = `Surrender` → `PracticeExit`(Practice Mode Rule 8, 기록 없음) → 사격장 설정 화면.
   - **튜토리얼 안에서는** 이 메뉴 대신 Tutorial Rule 3의 전용 메뉴(계속 / 설정 / 이 단계 건너뛰기 / 튜토리얼 나가기 — 기록 없이 끝냄, 2026-12-01).
   - **원인 `Settings` (톱니바퀴, 2026-12-01 — Settings Rule 5c):** 상태형. 멈추는 것은 `Menu`와 같고(충전 취소 포함) 일시정지 메뉴 없이 설정 창만 연다. 설정을 닫으면 원인이 풀리고, 다른 원인이 없으면 "계속" 없이 재개, 남아 있으면 일시정지 메뉴를 연다. 일시정지 메뉴의 "설정"은 `Menu` 그대로(닫으면 메뉴로).
   - **원인 `TutorialPanel` (튜토리얼 안내 패널, 2026-12-01):** 위 원인들과 따로, 로컬 턴 시계만 멈춘다(판정·비행 재생·소리·CPU 계산은 그대로, 충전 취소 없음). 일시정지 메뉴를 열지 않고 패널을 접으면 저절로 재개한다(Tutorial Rule 4a).
   - 온라인(Alpha)에서는 정지가 없고 같은 버튼이 설정 창만 연다(Network Turn Sync).
9. **결과 화면 (첫 페이지는 짧게).**
   - 승/패/무승부, 사유(전멸 · 라운드 제한 · 항복), 라운드 제한이면 양 팀 체력 비율 %(Damage UI 요구사항).
   - 내 핵심 3개: 적에게 준 피해, 받은 피해, 내 판정(PERFECT/GREAT/MISS 수). 큰 버튼 **다시 하기**(기본 포커스) · 로비로 · 메인 메뉴 · **상세 통계**(Rule 9a).
   - "턴 시간 넉넉히"(`turnTimePct` 150) 매치면 결과 화면 사유 줄 옆에 "턴 시간 넉넉히" 표시(Settings Rule 11a, 2026-12-01).
   - 튜토리얼 단계 6(`tutorialScript`)의 결과 화면: 다시 하기 = 단계 6 다시 · "로비로" 대신 **튜토리얼 메뉴로**(Tutorial Rule 5, 2026-12-01).
9a. **상세 통계 (MVP).**
    - **참가자 표:** 적에게 준 피해, 아군·자신에게 준 피해, 받은 피해, 회복(Damage Rule 13 — 정의는 그쪽 하나), 그리고 이 GDD의 파생 값(F3): 사격 수, 명중률, 평균 피해, 최대 한 방, 연속 턴 횟수,
      판정 등급 수. **공개 범위(매치 종료 — Information Visibility Rule 9):** 위 값은 모든 참가자 Public. **본인 행에만:** 내 딜레이 합계(Turn Delay Rule 11), 평균 판정 오차 ms(Defense Rule 14 —
      Information Visibility Rule 9 예외에 추가 요청). 상대의 딜레이·비용·명중 할인·오차는 어디에도 없다. CPU는 등급 수만(오차 없음).
    - **턴별 피해 그래프:** 가로축 턴, 세로축 그 턴에 적에게 준 피해. 기본은 "나 + 우리 팀 합계 + 상대 팀 합계" 3선, 범례를 누르면 참가자별 선을 켬. 선마다 팀색 + 모양 표식(원·삼각형 — Settings Rule 6), 점을 누르면 값.
    - **팀 체력 비율 그래프:** 턴마다 각 팀 체력 비율 — 역전 순간이 보이게.
    - **타임라인 띠:** 턴마다 아이콘 — 필살기 사용, 연속 턴, 탈락, PERFECT 방어, 바람 변경, 필드 이동·출현·소멸, 아이템 사용(`ItemUsed`). 아이콘(터치 ≥ 48 dp — Input Rule 9)을 누르면 그 턴 요약(누가 무엇을 쏘아 누구에게 얼마).
    - **데이터 출처:** 기기가 매치 중 모은 **매치 기록** = 매 턴 `TurnResolved` 이벤트(피해 이벤트 Damage Rule 9, `ConsecutiveTurn` Turn Delay), 턴 경계 `ViewFor` 스냅샷(바람 상태 Field Effects Rule 1, 필드 슬롯 상태 — 앞 턴과 비교해 바람 변경·필드 이동·출현·소멸을 찾음), `ItemUsed`(Damage Rule 10a),
      내 판정 오차(로컬). 리플레이와 같은 원천(온라인은 서버 기록). 매치 중에는 그래프를 보여 주지 않는다. 모바일은 그래프 좌우 스크롤.
10. **지난 설정 기억과 정리.** 로비 설정(인원, 내 캐릭터, 맵, 슬롯 캐릭터·티어, 기본 티어, `itemsEnabled`, 로드아웃, CPU 아이템 모드)은 Settings Rule 5a와 같은 저장 서비스에
    `lobby@v1` 스키마로 저장(시작을 누를 때 저장, 저장한 T 값 함께). "무작위"는 뽑힌 결과가 아니라 "무작위"로 저장. **불러올 때 정리:** 없는·비활성 캐릭터·맵 → 기본값, 해시가 바뀐 맵은 그대로(새 해시로 시작),
    티어는 T가 바뀌었으면 F4로 환산 후 1…T로 clamp, 로드아웃은 모르는 id를 빼고 5개로 자름, 스키마 버전이 다르면 아는 필드만. 저장소가 막혀 있으면 기본값으로 진행하고 경고 한 줄(Settings Rule 5a) — 게임을 막지 않는다.

**사격장 (화면 — 실행 규칙은 Practice Mode)**

11. **흐름.** 메인 메뉴 "사격장" → 사격장 설정 화면 → 로딩 → 사격장 → 일시정지 "나가기" → 사격장 설정(Rule 1).
12. **사격장 설정 화면 항목.** 내 캐릭터, 맵(사용 가능 `Arena` + 훈련장 — 첫 실행 기본 훈련장, 이후 지난 값), 가이드(안내형/경쟁형/끔 — Practice Mode가 허용하는 값), 표적 수 1–4,
    표적 거리(가까움 40 / 중간 90 / 멀리 150 m / 무작위 — 첫 실행 기본 중간, 이후 지난 값; 로비가 Practice Mode F1로 좌표로 바꿔 제출, Practice Mode Rule 4), 표적 캐릭터(표적 슬롯 `characterId` — 기본 노바, 바꿀 수 있음),
    로드아웃(Rule 4c와 같은 시트 — 사격장에서는 소모하지 않음, Practice Mode Rule 13). 설정 형식·검증·실행은 Practice Mode(설정 `practice = true`, Match Setup Rule 14).
13. **연습 설정 패널(사격장 중 언제든).** 화면 배치는 이 GDD, 항목·값·명령(`PracticeSet`)은 Practice Mode Rules 9–15(바람 고정·무작위, 필드, 표적 거리 프리셋·직접 지정, 지형 복구, 방어 연습, 이동 무제한).
    패널은 HUD 연습 설정 버튼(Contextual HUD Rule 1a, 휴대폰은 Rule 1d — 위 띠의 타이머 자리)으로 연다.
14. **기록 표시.** 화면 구석에 이번 세션 명중률(F3과 같은 정의, 표적 피격 기준), 최근 10발 착탄 오차(m), 방어 판정 수. 세션이 끝나면 버림(저장 안 함).

**웹 특유 처리**

15. **전체 화면·가로 고정.** 타이틀 첫 입력(Rule 3a)에서 요청한다. 브라우저가 지원하지 않거나 거부하면(예: iPhone Safari는 Fullscreen API·화면 방향 고정이 없음) Rule 16 회전 안내만으로 대신하고,
    iOS에서는 메인 메뉴에 "홈 화면에 추가하면 전체 화면" 안내를 한 번 띄운다. 메인 메뉴에 전체 화면 버튼(지원할 때만). PC 웹 전체 화면에서 Esc는 브라우저가 먼저 써서 전체 화면을 풀므로
    `fullscreenchange`로 `FullscreenExit` 정지를 건다(Rule 8); 일시정지는 M 키로도 연다.
16. **가로 회전 안내.** 세로면 화면 전체에 "가로로 돌려 주세요"(HUD Edge Case와 같음) overlay, 매치·사격장은 `Portrait` 정지.
17. **탭 전환.** `visibilitychange` 숨김 → `Hidden`, 창 `blur` → `Blur` 정지(Input Rule 13). 로딩 중이면 로딩은 계속하고, 로딩이 끝나 매치가 시작될 때 정지 상태로 연다.

### States and Transitions (상태와 전이)

화면 상태 = Rule 1 표(`ScreenId`) + overlay 스택. 매치 상태(코어)는 로딩 완료 시 `Setup`, 결과 화면 진입 시 `Ended`. HUD 상태와의 대응: 일시정지 = HUD `Paused` overlay, 결과 = HUD `Result`(Contextual HUD Rule 3).
화면 상태 기계와 플랫폼 기능(전체 화면, 화면 숨김, 저장소, 난수, 시계)은 주입 가능한 인터페이스(`IPlatform`)로 분리해 에디터 테스트에서 검사한다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Match Setup & Roster | 로비 → 매치 설정(Rule 5 표), 검증 함수, 거부 코드, 로스터 투영(표시 이름·티어) |
| Character & Weapon Archetypes | 캐릭터 목록·설명(수치 없음) |
| Arena & Level | 맵 목록·미리보기, Random(F3, `IArenaPicker`), `arenaContentHash`, 훈련장 |
| CPU AI | 티어 목록(T, `f`), CPU 로드아웃 규칙(12k) |
| Items | 15종, 로드아웃 5칸, `itemsEnabled`, `ItemUsed` |
| Damage, Health & Elimination | 결과 기록·사유, 참가자별 합계(Rule 13), 체력 비율 |
| Turn Delay Economy | 내 딜레이(본인만), `ConsecutiveTurn` |
| Defense Timing Judgement | 판정 통계, 오차 ms(본인만), 정지 시 `pausedMs` |
| Information Visibility | 매치 종료 공개 범위(Rule 9)와 예외 |
| Deterministic Simulation Core | `Surrender`, 로컬 턴 시계 정지(Rule 4a) |
| Practice Mode | 사격장 설정·패널·나가기(`PracticeExit`) |
| Settings & Accessibility / Contextual HUD | 설정 진입, HUD 편집, 저장 서비스(5a), HUD `Paused`/`Result` |
| Input / Audio | 탭 전환·충전 취소(Input Rule 13), 첫 입력 오디오 시작(Audio Rule 15) |
| Tutorial (VS) / Ban/Pick·Matchmaking·Account (Alpha) | 메뉴 항목 추가 |

## Formulas (공식)

### F1 — inputs_to_match

`firstRun = 1(타이틀) + 1(AI 대전) + 1(시작) = 3`; `repeatLaunch = 3`(지난 설정으로 같은 경로); `rematch = 1`(결과 "다시 하기")

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| 입력 | int | 1–3 | Rule 3a | 키 누름·클릭·터치 시작 하나(브라우저 허락 팝업 제외) |

**Output Range:** 첫 매치 3, 연속 매치 1.
**Example:** 결과 → 다시 하기 → 로딩 → 매치.

### F2 — slot_count

`아군 CPU = s − 1`, `적 CPU = s`, `s ∈ {1, 2, 3, 4}`

**Output Range:** CPU 1–7명. **Example:** 3:3 → 아군 CPU 2, 적 CPU 3.

### F3 — derived_stats (참가자 p, 매치 기록 기준)

- `shots(p)` = p의 받아들여진 `Fire` 수(다탄·필살기도 1회; 사격장의 표적 사격 `TargetFire`는 표적의 사격이라 p에 안 셈).
- `hitShots(p)` = 적 팀 탱크에 `relation = Enemy`이고 `dealt > 0`인 피해 이벤트를 하나 이상 만든 p의 `Fire` 수.
- `hitRate = hitShots / shots`(%, 정수 반올림); `shots = 0`이면 "—".
- `avgDamage = dealtToEnemies(p) / shots`(정수 반올림, Damage Rule 13의 합계); `shots = 0`이면 "—".
- `maxHit = max over p의 Fire of Σ dealt(그 Fire가 적에게 준 피해)`; 없으면 0.
- `consecutiveTurns(p)` = p의 `ConsecutiveTurn` 이벤트 수. `grades(p)` = p가 판정 대상이었던 등급별 수(PERFECT/GREAT/MISS).

**Output Range:** hitRate 0–100% 또는 "—". **Example:** 노바가 20턴에 18번 쏘아 12번 적에게 피해, 적에게 준 피해 3,240 → 명중률 67%, 평균 180.

### F4 — tier_remap

`t_new = clamp(1 + RoundHalfAwayFromZero((t − 1) × (T_new − 1) / (T_old − 1)), 1, T_new)`(T_old = 1이면 t_new = 1)

**Output Range:** 1…T_new, 양 끝 보존(1 → 1, T_old → T_new). **Example:** T 8 → 3: t 1, 2, 3, 4, 5, 6, 7, 8 → 1, 1, 2, 2, 2, 3, 3, 3.

## Edge Cases (예외 상황)

- **팀 인원을 줄임**: 넘치는 CPU 슬롯은 지워지고, 다시 늘리면 무작위 캐릭터·**내 기본 티어(없으면 3)**로 채움.
- **저장된 캐릭터·맵이 없거나 비활성**: Rule 10 정리로 그 항목만 기본값.
- **로딩 중 탭 전환**: 로딩은 계속, 매치는 `Hidden` 정지 상태로 시작(Rule 17).
- **결과 화면에서 다시 하기 연타**: 첫 입력만 처리.
- **항복·나가기 확인 창에서 Esc**: 취소(일시정지 메뉴로).
- **CPU 티어 T가 바뀜**(Ranking 확정): F4로 환산.
- **세로 + 탭 숨김이 겹침**: 두 원인이 모두 풀린 뒤에야 "계속"이 활성.
- **탈락해 관전 중 항복**: 가능(우리 팀 패배로 즉시 끝).

## Dependencies (의존성)

**상위 (Upstream):** Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, CPU AI, Items, Practice Mode, Damage, Health & Elimination, Information Visibility.

**하위 (Downstream):** Tutorial(VS — 메뉴 배너), Account & Authentication·Matchmaking·Ban/Pick(Alpha — 온라인 메뉴), Settings & Accessibility(설정 화면 구조).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-30 반영):**
- Information Visibility Rule 9 — 매치 종료 후에도 본인만: 방어 입력 오차·판정 보정(Defense Rule 14).
- Match Setup Edge Case — CPU만으로 된 로컬 매치는 테스트 하네스 전용(로비는 만들지 않음).
- Practice Mode — 사격장 화면 규칙 번호(Menus Rules 11–14), 기본 맵(훈련장) 결정.
- Tutorial Rule 1 — 첫 실행 안내를 입력이 필요 없는 배너로(3입력 목표 — Rule 3).
- (2026-11-12 반영 완료) Damage Rule 13 사유 `Surrender`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| 입력 수 목표 | 첫 3 / 연속 1 | — | gate | 첫인상·한 판 더 |
| 기본 CPU 티어 | 3 | 1–T | feel | 첫 매치 난이도 |
| CPU 아이템 기본 | 무작위 | — | feel | |
| 난이도 막대 칸 `BARS` | 5 | 3–10 | feel | 패널 표시(Rule 4a 식) |
| 로딩 목표 | ≤ 3 s(캐시 있음) | 2–5 | gate | 다시 하기 템포 |
| 사격장 기본 맵 | 훈련장 | — | feel | 첫 사격장 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 메인 메뉴 배경: 경기장 플랫폼 위를 천천히 도는 카메라(실제 맵 사용, 저채도; 움직임 줄이기면 정지 화면). 메뉴 음악.
- 버튼 반응음, 로비에서 캐릭터를 고르면 그 캐릭터 발사음.

## UI Requirements (UI 요구사항)

- 기본 층: 위 팀 인원, 가운데 내 캐릭터 큰 초상화, 오른쪽 맵 카드, 아래 CPU 난이도 칩·아이템 요약·팀 편집·시작(가장 큼). 모바일도 같은 배치(가로).
- 상세 화면 배치는 `/ux-design`에서 `design/ux/main-menu.md`, `design/ux/local-lobby.md`, `design/ux/results.md`로.

## Game Feel (게임 감각)

- "한 판 더"가 쉬워야 한다: 결과 화면에서 다시 하기가 가장 크고 기본 선택.

## Cross-References (상호 참조)

- `design/gdd/match-setup-roster.md` — Rules 1–3, 7, 12, 14, Edge Cases, UI
- `design/gdd/arena-level.md` — Rules 1a, 14a, 16–17, F3
- `design/gdd/cpu-ai.md` — Rule 6, 12k; `design/gdd/items.md` — Rules 3, 9
- `design/gdd/damage-health-elimination.md` — Rules 9, 10a, 13, UI
- `design/gdd/information-visibility.md` — Rule 9; `design/gdd/turn-delay-economy.md` — Rule 11; `design/gdd/defense-timing-judgement.md` — Rules 11b, 14
- `design/gdd/deterministic-simulation-core.md` — Rule 4, 4a; `design/gdd/practice-mode.md` — Rules 8–15
- `design/gdd/contextual-hud.md` — Rules 1a, 3, 19; `design/gdd/settings-accessibility.md` — Rules 5, 5a, 6
- `design/gdd/input.md` — Rules 9, 13; `design/gdd/audio.md` — Rule 15; `design/gdd/aiming.md` — Rule 11; `design/gdd/ban-pick-phase.md`; `design/gdd/tutorial.md` — Rule 1

## Acceptance Criteria (인수 기준)

화면 흐름 AC는 화면 상태 기계 + 가짜 `IPlatform`으로 한다.

**Rules 1–3 / F1**
- **GIVEN** 첫 실행(저장 없음), **WHEN** 타이틀 터치 → "AI 대전" → "시작", **THEN** 3번의 입력으로 매치가 시작되고, 그 사이 CPU 난이도 패널은 열리지 않으며 모든 CPU가 티어 3이다.
- **GIVEN** 웹 타이틀 첫 입력, **THEN** 같은 입력 처리 안에서 오디오 시작·전체 화면 요청·가로 고정 시도가 이 순서로 호출된다; 지원하지 않는 플랫폼에서는 회전 안내만.
- **GIVEN** MVP 빌드, **THEN** 메인 메뉴에 온라인·튜토리얼 항목이 없고, HUD 편집은 설정 안에만 있다.
- **GIVEN** 결과 → 다시 하기 연타 3번, **THEN** 새 매치 1개.

**Rules 4–6**
- **GIVEN** 3:3, **THEN** 팀 편집 시트에 아군 CPU 2, 적 CPU 3 슬롯.
- **GIVEN** 패널 "적 CPU" 탭에서 티어 6, **THEN** 적 CPU만 6, 칩은 "섞임", 기본 티어는 그대로; "이 티어를 기본으로" 뒤 슬롯을 늘리면 새 슬롯이 6.
- **GIVEN** T 8, 티어 1 / 5 / 8, **THEN** 막대 1 / 3 / 5칸(f 0 / 0.571 / 1).
- **GIVEN** 시드 주입 `ILobbyPicker`·`IArenaPicker`, 캐릭터·맵 무작위, **WHEN** 시작, **THEN** 결과가 커밋된 기준과 같고, 매치 설정에는 구체 `characterId`·`arenaId`·`arenaContentHash`가 있고 `Training`이 뽑히지 않는다; 비활성 캐릭터는 10,000번 중 0번.
- **GIVEN** 같은 캐릭터 8명, **THEN** 시작 가능(로컬 중복 허용).
- **GIVEN** CPU 아이템 "무작위", **WHEN** 시작, **THEN** 모든 CPU 설정 로드아웃이 구체 id ≤ 5개이고 정밀 조준·위치 교환이 없다(CPU AI 12k); `itemsEnabled` 끔이면 모든 로드아웃이 빈 목록.
- **GIVEN** 로비가 만든 설정, **THEN** `guideMode` Assist, 오버라이드 없음, `practice` false, `mode` Local, 슬롯 0이 Local Human(CPU만인 설정은 만들 수 없음).
- **GIVEN** 검증 함수가 `DisabledCharacter`를 돌려주도록 주입, **THEN** 로비에 머물고 그 슬롯이 붉게 + 안내 한 줄.

**Rules 7–10**
- **GIVEN** 셋업 완료, **THEN** 로딩 화면에 첫 행동 팀과 턴 순서; 적 CPU 티어는 없다.
- **GIVEN** 로컬 매치에서 Esc(또는 P), **THEN** 턴 시계·판정 시계·재생·CPU 계산이 멈추고 `MatchState` 해시가 그대로다.
- **GIVEN** 탭 숨김 후 복귀, **THEN** 일시정지 메뉴가 열려 있고 "계속"을 눌러야 이어진다; 세로 상태면 "계속" 비활성.
- **GIVEN** 항복 확인, **THEN** 결과 화면에 패배·사유 "항복". **GIVEN** 나가기 확인, **THEN** `Surrender`가 기록되고 결과 화면 없이 메인 메뉴.
- **GIVEN** 고정 명령 픽스처의 1:1 20턴 매치 종료 → 상세 통계, **THEN** "나" 선에 20개 점(가로축은 매치의 모든 턴, 내가 행동하지 않은 턴은 0), 필살기·탈락·아이템 아이콘이 해당 턴에 있고, 상대의 딜레이·비용·할인·오차 ms는 어디에도 없다; 내 행에는 내 딜레이 합계와 평균 오차.
- **GIVEN** 고정 명령·시드의 2:2 픽스처, **THEN** F3의 사격 수·명중률·평균·최대 한 방·연속 턴이 커밋된 골든 값과 같다; 쏘지 않고 탈락한 참가자는 명중률·평균 "—".
- **GIVEN** 저장소 차단, **THEN** 로비가 기본값으로 열리고 경고 한 줄, 오류 없이 진행.
- **GIVEN** 저장된 로비에 삭제된 캐릭터, 모르는 아이템 id, T 8 기준 티어 1, 지금 T 3, **WHEN** 로비 열기, **THEN** 그 캐릭터는 노바, 그 아이템은 빠짐, 티어 1(F4), 시작하면 거부 없이 통과.
- **GIVEN** F4, T 8 → 3, **THEN** 1…8 → 1, 1, 2, 2, 2, 3, 3, 3.

**Rules 11–14 — 사격장**
- **GIVEN** 메인 메뉴 → 사격장 → 시작 → 나가기, **THEN** `PracticeExit`(기록 없음) 뒤 사격장 설정 화면; 첫 실행 맵 기본값은 훈련장, 표적 거리 기본 중간(90 m) — 표적 1개는 `practiceOrigin` 정면 90 m(Practice Mode F1).
- **GIVEN** 사격장 연습 설정 패널, **THEN** 항목이 Practice Mode Rules 9–15와 같다(이 GDD에 따로 정의된 값 없음).

**Rules 15–17 — 웹**
- **GIVEN** 모바일 세로, **THEN** 회전 안내만 보이고 로컬 매치는 `Portrait` 정지.
- **GIVEN** PC 웹 전체 화면에서 Esc, **THEN** 전체 화면이 풀리고 `FullscreenExit` 정지로 일시정지 메뉴가 열리며, "계속"을 누르면 창 모드로 이어진다. **GIVEN** PC에서 세로로 긴 창, **THEN** `Portrait` 정지 없음.
- **GIVEN** 로컬 매치 중 탭 전환, **THEN** 정지, 충전 중이었다면 취소.
- **GIVEN** 기준 기기·캐시 있음, **WHEN** 시작 → `Setup` 첫 프레임, **THEN** ≤ 3초(20회 중앙값).

## Open Questions (미해결 질문)

- ~~사격장~~ → 결정(2026-11-12): MVP(Rules 11–14, 실행 규칙은 Practice Mode).
- ~~로비 기본 CPU 티어~~ → 결정(2026-11-30): 자동 패널 없음, 티어 3 + 칩.
- ~~상세 통계~~ → 결정(2026-11-12): MVP(Rule 9a), 정의 F3(2026-11-30).
- ~~아이템 시스템~~ → `design/gdd/items.md`로 반영(15종, 로드아웃 5칸).
- **이동 거리 통계** — 코어 이벤트에 턴 이동 거리가 없어 MVP 통계에서 뺐다. 필요하면 `TurnResolved`에 필드 추가를 코어에 요청.
