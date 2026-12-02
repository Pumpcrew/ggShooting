# 설정 & 접근성 (Settings & Accessibility)

> **상태 (Status)**: Approved (2026-12-01 — first review NEEDS REVISION; reduced-scope rounds 1 FAIL ×4, 2 PASS ×4)
> **작성 (Author)**: user + Claude (ux-designer, accessibility-specialist, ui-programmer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-12-01
> **최종 검증 (Last Verified)**: 2026-12-01
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides)
> **접근성 기준**: WCAG 2.1 AA를 참고 기준으로 쓴다(게임 화면에 맞게 — 글자 대비 4.5:1, UI 요소·궤적 3:1, 깜박임 초당 3회 이하). 웹 Unity 빌드는 스크린 리더를 지원하지 않는다(명시적 범위 밖).

## Summary (요약)

각 GDD가 소유한 설정 항목을 **한 설정 화면(탭 7개)** 에 모으고, 항목별 값·기본값·적용 시점·저장 범위를 이 문서의 **항목 표(Rule 1, 정본 목록)** 로
통일한다. 접근성(색약, 글자 크기, 움직임 줄이기, 자막, 궤적 고대비, 턴 시간 넉넉히)을 더해, 색이나 소리만으로 전달되는 정보가 없게 한다.
설정 화면은 오른쪽 위 톱니바퀴(Input Rule 6)와 일시정지 메뉴(Menus Rule 8)에서 열린다.

> **빠른 참조** — 계층: `Meta` · 우선순위: `Vertical Slice` · 핵심 의존: `Input, Contextual HUD`

## Overview (개요)

이 GDD는 새 기능을 거의 만들지 않는다. 각 시스템이 소유한 설정의 **의미와 효과**는 소유 GDD가 정하고, 이 문서는 **어디에, 어떤 범위로, 언제 적용되고,
어디에 저장되는지**를 정한다. 원칙: (1) 바꾸면 **바로 적용·미리보기**(예외는 Rule 4 표에 명시), (2) 매치 중에도 대부분 바꿀 수 있되 **HUD 편집·맵별 BGM·보정 연습 트랙·턴 시간은 게임 밖에서만**,
(3) 저장 실패가 게임을 막지 않음, (4) 대전의 공정성에 영향을 주는 항목은 없다 — 유일한 예외인 "턴 시간 넉넉히"는 **사람 1명 + CPU인 로컬 매치에만** 적용된다(사용자 결정 2026-12-01).

## Player Fantasy (플레이어 판타지)

"내 눈·손·기기에 맞게 한 번 맞춰 두면, 어디서 하든 그대로다." 색을 구분하기 어렵거나, 흔들림에 멀미가 나거나, 손이 느리거나, 소리를 끄고 해도
정보는 하나도 놓치지 않는다 — 실력 말고는 아무것도 승부를 가르지 않는다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구조: 탭 7개와 항목 표 (정본 목록)**

1. 설정 화면의 모든 항목은 아래 표에 있다. **이 표가 정본**이며, 다른 GDD의 "설정" 항목은 이 표의 ID로 참조한다(AC: 각 GDD의 설정 항목 ⊆ 이 표).
   적용 시점 열의 기호는 Rule 4, 저장 범위 열의 기호는 Rule 5a. 매치 중 열의 "잠김"은 Rule 5.

   | 탭 | ID | 항목 | 값 (단계) | 기본 | 적용 | 저장 | 매치 중 | 소유 |
   |---|---|---|---|---|---|---|---|---|
   | 조작 | `keyBindings` | 키 변경(PC·웹, 키보드 연결 모바일) | 동작별 키 | Input Rule 4 표 | 저장 버튼 | 계정 | 가능 | Input Rules 6, 6a |
   | 조작 | `padSensitivity` | 조준 패드 감도(터치) | 2–10 (1) | 5 | 즉시 | 계정 | 가능 | Input F `PAD_DEG_PER_CM` |
   | 조작 | `rotateSensitivity` | 시점 회전 감도 | 50–200% (10) | 100% | 즉시 | 계정 | 가능 | Input F `ROTATE_DEG_PER_CM`·`ROTATE_KEY_DEG_PER_S` |
   | 조작 | `keyHints` | 키 안내 표시 | 켬/끔 | 켬 | 즉시 | 계정 | 가능 | HUD Rule 17 |
   | 조작 | `toggleCharge` | 토글 충전 | 켬/끔 | 끔 | 다음 충전 | 계정 | 가능 | Aiming Rule 4, Input Rule 3 |
   | 진동 | `vibration` | 진동 켬/끔 + 내 피격 / 적 피격 / 아군 피격 | 켬/끔 ×4 | Input Rule 10 | 즉시 | 계정 | 가능 | Input Rule 10 |
   | 판정 | `judgeOffset` | 판정 보정 | −100–+100 ms (5) | 0 | 다음 트랙 | **기기** | 가능 | DTJ Rule 11 |
   | 판정 | — | 보정 연습 트랙 | 동작 | — | — | — | **잠김** | DTJ Rule 11 |
   | 카메라 | `autoView` | 카메라 자동 시점 S0–S5 | 상황별 선택 | Camera Rule 8 | 다음 상황 | 계정 | 가능 | Camera Rules 6–9 |
   | 화면 | `hudScale` | HUD 배율 | 80–120% (5) | 100% | 즉시 | **등급** | 가능 | HUD Rules 18, 18a |
   | 화면 | `hudOpacity` | HUD 판 불투명도 | 50–100% (5) | 70% | 즉시 | 계정 | 가능 | HUD Rule 17b |
   | 화면 | `alertMs` | 알림 표시 시간 | 1–3 s (0.5) | 1 s | 다음 알림 | 계정 | 가능 | HUD Rule 14 |
   | 화면 | `hudLayout` | HUD 편집 | 편집 화면 | 기본 배치 | 저장 버튼 | **등급** | **잠김** | HUD Rule 19 |
   | 화면 | `damageNumbers` | 피해 숫자 | 켬/끔 | 켬 | 즉시 | 계정 | 가능 | HUD Rule 17 |
   | 화면 | `windAlert` | 바람 변경 알림 | 켬/끔 | 켬 | 즉시 | 계정 | 가능 | HUD Rule 17 |
   | 화면 | `shake` | 화면 흔들림 | 0–100% (10) | 100% | 다음 효과 | 계정 | 가능 | Hit Feel Rule 18 |
   | 화면 | `flashReduce` | 섬광 줄이기 | 켬/끔 | 끔 | 다음 효과 | 계정 | 가능 | Hit Feel Rule 18 |
   | 화면 | `glowEffects` | 발광 효과(emissive·bloom) | 켬/끔 | 켬 | 즉시 | 기기 | 가능 | Art Bible §1(2026-12-02 — 끄면 같은 색의 높은 명도 unlit 색으로, 정보는 색 + 형태로 유지) |
   | 화면 | `stageBrightness` | 무대 밝기 | −3…+3 단계 (단계당 ±10%) | 0 | 즉시 | 기기 | 가능 | Art Bible §2(2026-12-02 — 무대 조명만 조절, 발광·HUD·판정 표시는 불변, 무대 명도 상한에서 클램프, 미리보기 장면 제공) |
   | 화면 | `highContrastHud` | 고대비 HUD | 켬/끔 | 끔 | 즉시 | 계정 | 가능 | HUD Rule 17d, Art Bible §7.9(2026-12-02 — 판 불투명·자동 투명화 끔·**화면 전체 발광 끔(HUD + 월드; `glowEffects` 값은 보존)**·외곽선·글자 하한 상향, 색조 불변. 설명 문구: "켜면 화면 전체의 발광 효과도 꺼집니다.") |
   | 화면 | `slowMotion` | 슬로 모션 | 켬/끔 | 켬 | 다음 효과 | 계정 | 가능 | Hit Feel Rule 18 |
   | 화면 | `cutIn` | 필살기 컷인 | 보통 / 짧게(300 ms) / 끔 | 보통 | 다음 컷인 | 계정 | 가능 | Hit Feel Rule 18, Special Gauge |
   | 화면 | `graphicsQuality` | 그래픽 품질 | 자동 / 낮음 / 보통 / 높음 | 자동 | 다음 비행 재생 | **기기** | 가능 | Hit Feel Rule 17b |
   | 소리 | `vol.master` `vol.music` `vol.sfx` `vol.ui` `vol.voice` | 볼륨 5개 | 0–100% (5) | 80 / 70 / 80 / 70 / 80% | 즉시 | 계정 | 가능 | Audio Rule 1 |
   | 소리 | `voiceOff` | 음성 끄기 | 켬/끔 | 끔 | 즉시 | 계정 | 가능 | Audio Rule 14 |
   | 소리 | `crisisMusicOff` | 위기 음악 끄기 | 켬/끔 | 끔 | 다음 층 전환 | 계정 | 가능 | Audio Rule 11a |
   | 소리 | `mapBgm` | 맵별 BGM(Alpha) | 맵마다 곡 | 맵 기본곡 | 다음 매치 | 계정 | **잠김** | Audio Rule 13b |
   | 접근성 | `colorBlind` | 색약 모드 | 끔 / 적색맹 / 녹색맹 / 청색맹 | 끔 | 즉시 | 계정 | 가능 | 이 GDD Rule 6 |
   | 접근성 | `textScale` | 글자 크기 | 80–150% (10) | 100% | 즉시 | **등급** | 가능 | 이 GDD Rule 8 |
   | 접근성 | `reduceMotion` | 움직임 줄이기 | 켬/끔 | 끔 | 다음 효과 | 계정 | 가능 | 이 GDD Rule 9 |
   | 접근성 | `subtitles` | 자막(파일럿 대사) | 켬/끔 | 켬 | 다음 대사 | 계정 | 가능 | 이 GDD Rule 10 |
   | 접근성 | `trailContrast` | 궤적 고대비 | 켬/끔 | 끔 | 다음 비행 재생 | 계정 | 가능 | 이 GDD Rule 11 |
   | 접근성 | `turnTimeExtended` | 턴 시간 넉넉히(로컬 CPU 대전) | 켬/끔 | 끔 | 다음 매치 | 계정 | **잠김** | 이 GDD Rule 11a |

   - **언어**는 지원 언어가 2개 이상이 될 때 표에 넣는다(그 전에는 항목을 보이지 않음 — Menus Rule 2의 "준비 중" 금지). 전체 화면 버튼은 설정이 아니라 메인 메뉴에 있다(Menus Rule 15).
   - 볼륨 기본값은 Audio의 믹스 기준과 함께 플레이테스트로 조정한다(Tuning Knobs).
2. **탭 순서는 위 표 순서**. 진동 탭은 진동을 지원하는 모바일 기기에서만 보인다(지원 안 하면 안내 문구만 — Input Rule 10). 맵별 BGM은 Alpha부터 보인다.
3. **검색.** PC·웹은 설정 맨 위에 검색 칸(항목 이름·ID로 찾기). 모바일은 탭을 왼쪽 세로 목록으로.
3a. **설정 화면 자체의 접근성.** 모든 항목은 키보드만으로 조작된다: Tab·방향키로 포커스 이동(표 순서), 포커스는 2 px 이상 테두리로 보이고(대비 3:1), Enter·Space로 선택, 좌우 방향키로 슬라이더 한 단계,
    Esc는 설정 창 닫기(키 변경의 "새 키 입력" 상태에서는 지정 취소 — Input Rule 6a). 터치 대상 48 dp 이상(Input Rule 9). 설정 화면 글자도 `textScale`을 따른다(Rule 8).

**적용·저장**

4. **적용 시점.** "확인" 버튼 없이 값을 바꾸는 즉시 저장하고, Rule 1의 "적용" 열 시점부터 쓴다. 미리보기: 소리는 짧은 예시음, 화면 효과·궤적·색약은 작은 미리보기 창, 글자 크기·HUD는 화면 자체.

   | 적용 기호 | 뜻 |
   |---|---|
   | 즉시 | 다음 프레임부터 |
   | 다음 효과 / 다음 컷인 / 다음 대사 / 다음 알림 / 다음 층 전환 | 이미 재생 중인 것은 끝까지 그대로, 다음에 시작하는 것부터 |
   | 다음 비행 재생 | 다음 `FlightPlaybackStart`부터(Hit Feel 17b — 품질 전환이 비행 도중 프레임을 끊지 않게) |
   | 다음 트랙 | 다음 판정 트랙이 열릴 때(DTJ Rule 11 — 열린 트랙의 값은 고정) |
   | 다음 상황 | 다음 비행 또는 다음 내 턴의 상황 결정(Camera Rule 9) |
   | 다음 충전 | 진행 중인 충전이 끝난 뒤의 다음 충전 |
   | 다음 매치 | 다음 매치 설정을 만들 때(매치 설정·시뮬레이션에 들어가는 값) |
   | 저장 버튼 | 편집 화면의 "저장"을 누를 때(키 변경은 충돌이 남아 있으면 저장 불가 — Input Rule 6a; HUD 편집 — HUD Rule 19) |

   슬라이더는 끌기를 놓을 때 저장한다(끄는 동안은 미리보기만).
5. **매치 중 잠기는 항목:** HUD 편집, 맵별 BGM, 보정 연습 트랙, 턴 시간 넉넉히(Rule 1 "잠김"). 매치 중에는 회색 + "게임 밖에서 수정". 그 외 항목은 매치 중에도 바뀐다.
   "매치 중"은 로컬 매치·사격장·튜토리얼 단계 매치·온라인 매치를 모두 포함한다.
5a. **저장 서비스 (`settings@v1`).** 설정은 하나의 문서 `settings@v1`(키 → 값)로 저장한다. 같은 서비스를 Menus Rule 10(`lobby@v1`)·Tutorial 진행도 함께 쓴다(Menus `IPlatform` 저장소).
    - **저장 범위 (사용자 결정 2026-12-01):**
      - **계정** — 로그인 전에는 기기, 로그인 후에는 계정(Profile & Save, Alpha)에 저장하고 기기를 바꿔도 따라온다.
      - **등급** — HUD의 기기 등급 `deviceClass`(phone / standard — HUD Rule 1d: 짧은 변 < 600 dp인 터치 기기 = phone, 그 밖 = standard)마다 따로: 키 `이름@phone`, `이름@standard`. 계정에 저장되지만 등급끼리 섞이지 않는다.
        `deviceClass`는 실행 시작과 화면 크기 변화 때 HUD Rule 1d·18a와 같은 순간에 정하며, 마지막 입력 기기(Input Rule 9a)와는 무관하다. 등급이 바뀌면 그 등급의 값을 불러와 다시 배치한다.
      - **기기** — 그 기기에만 저장하고 계정에 올리지 않는다(화면·입력 지연과 성능은 물리 기기마다 다름). 처음 쓰는 기기에서는 기본값이고, 판정 보정이 0인 채로 첫 판정 트랙을 만나면 HUD 알림 한 줄로 보정 연습을 권한다(한 번만).
    - **불러올 때 정리:** 모르는 키는 버린다; 숫자는 먼저 범위 안으로 자르고(clamp) 그다음 단계에 맞게 반올림(RoundHalfAwayFromZero — 판정 보정은 5 ms 단위); 모르는 선택값은 기본값; 스키마 버전이 다르면 아는 키만 읽고 새 버전으로 다시 쓴다.
    - **저장 실패 감지:** 쓰기 뒤 **저장소 자체에서**(엔진 메모리 캐시가 아니라 — 웹은 `IPlatform` 저장소가 jslib로 IndexedDB/localStorage를 직접 읽음; 실기기 확인은 구현 ADR) 같은 키를 다시 읽어 값이 다르거나 예외가 나면 "저장 실패"로 본다. 그때 이번 세션은 메모리 값으로 계속 동작하고, 설정 화면·메인 메뉴에 경고 한 줄("설정이 저장되지 않아요")을 한 번 띄운다.
    - 모든 쓰기는 같은 문서 하나를 통째로 쓴다(키 하나만 바뀌어도). 용량은 수 KB 이내(HUD 편집 2벌 포함).
5b. **초기화.** 탭마다 "이 탭 기본값", 맨 아래 "모든 설정 기본값"(확인 한 번). **"모든 설정 기본값"은 접근성 탭과 판정 보정을 바꾸지 않는다**(실수로 접근성 설정을 잃지 않게 — 접근성 탭은 그 탭의 "이 탭 기본값"으로만).
    매치 중 잠긴 항목은 매치 중 초기화에서도 바뀌지 않는다.
5c. **매치 중 설정 열기 (사용자 결정 2026-12-01).**

    | 진입 | 모드 | 정지 | 닫으면 |
    |---|---|---|---|
    | 톱니바퀴 | 로컬 매치·사격장·튜토리얼 | `PauseReason` **`Settings`**(Menus Rule 8 — 멈추는 것은 `Menu`와 같음, 충전 취소 포함) | 다른 정지 원인이 없으면 **바로 재개**; Hidden·Blur·Portrait 등이 남아 있으면 일시정지 메뉴가 열린다(Menus Rule 8 재개 규칙) |
    | 일시정지 메뉴 "설정" | 로컬 매치·사격장·튜토리얼 | `Menu`(이미 걸려 있음) | 일시정지 메뉴로 돌아감 |
    | 톱니바퀴·메뉴 | 온라인(Alpha) | 없음(매치는 계속) | 매치 화면 |

    온라인에서 설정 창이 열려 있는 동안 **내 판정 트랙이 보이기 시작하거나(HUD `DefenseShown`) 내 차례가 시작되면** 설정 창을 저절로 닫고 입력 컨텍스트를 매치로 돌린다(바꾼 값은 이미 저장됨, Rule 4).
    키 변경의 "새 키 입력" 상태였으면 그 지정은 취소된다. 판정 트랙이 이미 보이는 동안에는 톱니바퀴를 눌러도 트랙이 닫힐 때까지 열지 않는다(온라인만).

**접근성**

6. **색약 모드.** 끔 / 적색맹 / 녹색맹 / 청색맹. 팀색·판정 등급색·필드색과 HUD 색 토큰(타이머, 피해 숫자, 장외, 위기 — HUD Rule 17b)을 그 모드의 팔레트로 바꾼다.
   팔레트 값은 Art Bible §4.5가 정한다(이 GDD는 기준만). 시뮬레이션은 Machado 2009, 심각도 1.0. 기준 ① **필수 쌍**(우리/상대 팀, PERFECT/GREAT)은 그 모드 시뮬레이션에서 CIEDE2000 ΔE00 ≥ 20이고 **모양이 반드시 다르다**(○/△, ◆·글자 크기). ② **모든 색은 배경 대비 3:1 이상**(무대 최악 L* 35, 그 모드 시뮬레이션 포함). 쌍끼리의 명도 대비는 요구하지 않는다(사용자 결정 2026-12-02 — AD-ART-BIBLE). 아이템 종류는 색이 아니라 Neutral Light + 테두리 모양으로 구분한다(Items).
   **모든 모드에서** 팀은 색 외에 모양으로도 구분한다: 우리 팀 이름표·궤적 끝 표식 = 원, 상대 팀 = 삼각형(항상 켜짐).
7. **색만으로 전달하지 않기.** 판정 등급은 글자(PERFECT/GREAT/MISS)와 아이콘으로(Hit Feel Rule 12), 위기 가속은 "×1.5" 아이콘으로, 아이템 종류는 아이콘 모양으로도(HUD Rule 11, Items V/A),
   판정 트랙의 PERFECT·GREAT 구간은 높이·모양으로도(DTJ UI 요구사항) 구분한다.
8. **글자 크기 `textScale`.** 80–150%(10% 단계), 기기 등급별 저장. 적용 대상: HUD의 모든 글자(이름표·피해 숫자·알림 포함 — HUD Rule 2 하한식과 Rule 18a 자동 맞춤), 메뉴·결과 화면, 설정 화면, 튜토리얼 안내 패널, 자막.
   HUD 배율과 따로다. HUD 글자는 HUD Rule 2의 하한(본문 12 dp, 숫자 14 dp) 아래로 내려가지 않으므로 작은 화면에서는 80%가 기본과 같아 보일 수 있다.
   **넘침 정책(메뉴·설정·결과·튜토리얼 패널):** 글자를 자르지 않는다 — 줄바꿈(버튼은 최대 2줄), 그래도 넘치면 그 목록·패널을 세로 스크롤. HUD는 HUD Rule 18a의 `ValidateLayout`이 맞춘다.
9. **움직임 줄이기 (사용자 결정 2026-12-01).** 켜면 아래 값이 **실제로 쓰이고**, 그 동안 개별 항목(흔들림·슬로 모션·컷인)은 **회색 + "움직임 줄이기 켜짐"** 으로 바꿀 수 없다. 끄면 사용자가 정해 둔 개별 값으로 돌아간다(F2).
   - 흔들림 0 · 슬로 모션 끔 · **필살기 컷인 짧게(300 ms)** (끄지 않음 — 무엇이 발동했는지는 정보다) · PERFECT 패리의 고정 정지 없음(Hit Feel Rule 4a — 보통 히트 스톱은 남음).
   - 카메라: 자동 전환 보간을 짧은 페이드(150 ms — 판정 창 안에서는 즉시 전환), 탄 추적 회전 상한 `FOLLOW_YAW_RATE_RM` 90°/s(Camera Rule 15a).
   - HUD·튜토리얼: HUD Rule 17a 표(미끄러짐 즉시, 맥동·깜박임은 고정 표현, 상태 전환 페이드 0.15초는 유지, 튜토리얼 점선 고정).
   - 섬광 줄이기는 움직임 줄이기와 별개 항목이다(바꿀 수 있음).
9a. **광과민성 안내.** 첫 실행 타이틀 화면(Menus Rule 3b)에 한 줄(이 문구가 정본): "섬광·깜박임이 있습니다 — 설정 > 화면에서 섬광 줄이기 · 접근성에서 움직임 줄이기". 깜박임·맥동은 모든 설정에서 초당 3회 이하(HUD 17a, Hit Feel 18).
10. **자막과 소리 신호.**
    - **소리 신호의 시각 표시는 자막 설정과 무관하게 항상 나온다:** Audio Rule 8 신호 표의 모든 신호가 그 표에 적힌 시각 표시(대부분 HUD Rule 14 글자 알림, 자동 발사 경고는 게이지 테두리 + "자동 발사" 글자 — HUD Rule 11)로 나온다 — 내 차례, 연속 턴, 시간 5초(연습·일시정지 중 없음), 자동 발사 경고, 탈락, 장외 주의, 라운드 제한, 필살기 준비 등.
      목록의 정본은 Audio Rule 8 표이며 이 GDD는 따로 나열하지 않는다.
    - **자막(`subtitles`)** 은 파일럿 대사(Audio Rule 14)를 글자로 보인다: 화자 이름(캐릭터명) + 대사, 반투명 어두운 판(HUD 판 불투명도), `textScale` 적용, 최대 2줄, 대사 길이 + 1초,
      위치는 B 띠 바로 위 가운데(카메라 안전 사각형 밖 — HUD Rule 1a; C 구역 알림과 겹치지 않음). 음성을 꺼도(`voiceOff`) 자막이 켜져 있으면 자막은 나온다.
11. **궤적 고대비 `trailContrast`.** 켜면 탄 궤적·조준 가이드 선의 굵기 ×1.5, 어두운 외곽선 1 px(1080p 기준, 해상도 비례)을 더하고, 지형 대비 3:1 이상이 되도록 궤적의 밝기를 올린다(Visual Anchor 1 강화).
    배경 색은 바꾸지 않는다(필드·팀색 판독 유지).
11a. **턴 시간 넉넉히 (사용자 결정 2026-12-01).** 켜면 **사람 1명 + CPU인 로컬 매치**(로비·튜토리얼 단계 5·6)의 턴 시간이 30초 → **45초**(×1.5).
    - 로비는 매치 설정에 Local 전용 필드 `turnTimePct` = 150을 넣는다(Match Setup Rule 1; 끄면 100). 코어는 그 매치의 `turnTickMax` = 1,800 × `turnTimePct` / 100 = 2,700을 쓴다(코어 Rule 4a — 결정론, 리플레이에 기록).
    - 턴 tick에 묶인 표시·소리는 `turnTickMax` 기준으로 옮겨 간다: 자동 발사 = `turnTickMax` − 30, 자동 발사 경고 = `turnTickMax` − 90, 시간 경고(남은 tick 기준)는 그대로(Aiming Rule 8, HUD Rule 6, Audio Rule 8).
    - 사격장은 원래 턴 시간 제한이 없어 해당 없음(Practice Mode Rule 7). 온라인 매치에는 없다(`turnTimePct`는 Online 설정에서 거부 — Match Setup 코드 15).
    - 결과 화면에 "턴 시간 넉넉히" 표시(로컬 기록 비교가 공정하게 보이도록).

**설정에 없는 것 (공정성)**

12. 판정 창 크기, 딜레이 수치, 무기 수치, 조준 보조(자동 조준) — 바꿀 수 없다. 턴 시간은 Rule 11a의 로컬 CPU 대전 예외만 있다. 가이드 종류는 모드·방장 설정이 정한다(Aiming Rule 11), 개인 설정이 아니다.
    판정 보정(Rule 1)은 판정 창을 넓히지 않고 기기 지연만 상쇄한다(DTJ Rule 11).

### States and Transitions (상태와 전이)

설정 화면: `Closed` ⇄ `Open(tab, context)`, context = `Menu`(게임 밖) | `InMatchPaused`(로컬·사격장·튜토리얼, Rule 5c) | `InMatchLive`(온라인).
- `Closed` → `Open(…, InMatchPaused)`: 톱니바퀴(정지 원인 `Settings`) 또는 일시정지 메뉴 "설정".
- `Open(…, InMatchLive)` → `Closed`: 닫기, 또는 내 `DefenseShown`·내 차례 시작(Rule 5c).
- 어떤 `InMatch` 상태에서든 Rule 5의 잠김 항목은 회색.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Input | 조작·진동 탭, 톱니바퀴(Rule 5c), 감도 상수, 키 변경 저장 |
| Defense Timing Judgement | 판정 보정(기기 저장), 보정 연습 트랙 |
| Camera System | 자동 시점, 움직임 줄이기 전환·회전 상한 |
| Contextual HUD | 화면 탭, HUD 편집·배율·글자 크기(등급 저장), 알림, 색 토큰, 17a |
| Hit Feel & VFX | 흔들림·섬광·슬로·컷인·품질, 움직임 줄이기 |
| Audio | 볼륨(Audio Rule 1 합성식), 위기 음악, 맵별 BGM, 신호 표(Rule 8), 대사 자막 |
| Menus & Local Match Lobby | 설정 진입, `PauseReason` `Settings`, 저장 서비스 공유, 광과민성 안내, `turnTimePct` 전달 |
| Match Setup & Roster / Deterministic Simulation Core | `turnTimePct` → `turnTickMax` |
| Aiming | 토글 충전, 자동 발사 tick |
| Tutorial | 글자 크기, 움직임 줄이기 강조 표현 |
| Items | 아이템 종류 모양 구분 |
| Profile & Save (Alpha) | 계정 저장, 첫 로그인 병합 |

## Formulas (공식)

### F1 — setting_storage_key

`key = id + (scope == 등급 ? "@" + deviceClass : "")`, `deviceClass ∈ {phone, standard}`(HUD Rule 1d); `scope == 기기`인 항목은 계정 동기화 대상에서 뺀다.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| id | string | Rule 1 표 | 이 GDD | 항목 ID |
| scope | enum | 계정 / 등급 / 기기 | Rule 1 표 | 저장 범위 |
| deviceClass | enum | phone / standard | HUD Rule 1d | 기기 등급 |

**Output Range:** `settings@v1` 한 문서 = 계정 키 + 등급 키 2벌(`hudLayout`, `hudScale`, `textScale`) + 기기 키(`judgeOffset`, `graphicsQuality` — 동기화 제외).
**Example:** `hudLayout@phone`, `textScale@standard`, `vol.music`(계정), `judgeOffset`(기기).

### F2 — reduce_motion_override

`effective(x) = reduceMotion ? rm(x) : userValue(x)`; `rm(흔들림) = 0`, `rm(슬로 모션) = 끔`, `rm(컷인) = 짧게`, `rm(패리 고정 정지) = 없음`, `rm(카메라 전환) = 150 ms 페이드`, `rm(탄 추적 회전 상한) = 90°/s`, `rm(UI 연출) = HUD Rule 17a 표`.

**Output Range:** 움직임 줄이기를 끄면 `userValue`로 돌아간다(켜 있는 동안 `userValue`는 바꿀 수 없음).
**Example:** 흔들림 70%, 컷인 끔 → 움직임 줄이기 켬 → 흔들림 0, 컷인 짧게 → 끔 → 흔들림 70%, 컷인 끔.

### F3 — turn_tick_max

`turnTickMax = 1,800 × turnTimePct / 100`, `turnTimePct ∈ {100, 150}`(Local만) → 1,800 / 2,700 tick(30 / 45초).

## Edge Cases (예외 상황)

- **계정 설정과 기기 설정이 다름(첫 로그인, Alpha)**: 계정당 한 번 "이 기기의 설정을 계정에 저장할까요, 계정 설정을 불러올까요?" — 등급 키도 함께 묻고, 기기 키(판정 보정·그래픽 품질)는 묻지 않고 기기에 남긴다.
- **키 변경이 충돌인 채로 설정을 닫음**: 충돌 항목만 이전 값으로 되돌리고 알림(Input Rule 6a).
- **모바일에 키보드 연결**: 조작 탭에 키 변경도 보인다(`deviceClass`는 그대로).
- **실행 중 창 크기로 등급이 바뀜(브라우저 창 축소 등)**: 새 등급의 HUD 배치·배율·글자 크기를 불러와 다시 배치(HUD Rule 18a).
- **색약 모드 + 팀색 커스텀**: 팀색 커스텀은 없다(혼란 방지).
- **판정 보정 극단값(±100)**: 허용, 연습 트랙으로 확인 유도. 저장값 ±105는 불러올 때 ±100으로.
- **움직임 줄이기 켜짐 + 컷인 진행 중 끔**: 진행 중인 컷인은 끝까지(다음 컷인부터).
- **턴 시간 넉넉히를 매치 중에 켬**: 잠김(다음 매치부터).
- **저장소가 막힌 웹(시크릿 모드 등)**: 세션 동안 메모리 값, 경고 한 줄.

## Dependencies (의존성)

**상위 (Upstream):** Input, Contextual HUD, Hit Feel & VFX, Camera, Defense Timing Judgement, Audio (각 설정의 의미).

**하위 (Downstream):** Profile & Save(Alpha 계정 저장), Menus(저장 서비스 공유).

**이 GDD가 요구하는 다른 문서 변경 (2026-12-01 반영):**
- Menus Rule 8 — `PauseReason` `Settings`(톱니바퀴, 닫으면 재개); Menus Rule 3b — 광과민성 안내 한 줄.
- Input — `ROTATE_DEG_PER_CM`·`ROTATE_KEY_DEG_PER_S`와 회전 감도(50–200%); Rule 6 톱니바퀴 동작은 Settings Rule 5c.
- DTJ Rule 11 — 판정 보정은 기기 저장(계정 동기화 없음), 보정 연습 트랙은 게임 밖에서만.
- Hit Feel Rule 18 — 움직임 줄이기면 컷인 "짧게"(끔 아님).
- Audio Rule 1 — 볼륨 합성식(사용자 볼륨 + 덕킹 + 일시정지).
- Match Setup Rule 1·코드 15 — Local 전용 `turnTimePct`; 코어 Rule 4a — `turnTickMax`; Aiming Rule 8·F·AC, HUD Rules 6·11·AC, Audio Rule 8 — 자동 발사·경고 tick을 `turnTickMax` 기준으로; Menus Rule 9 — 결과 화면 "턴 시간 넉넉히" 표시.
- HUD Rule 1d — `deviceClass` = `phone` | `standard` 정의; Rules 18·19 — 등급별 저장.
- Camera Rule 9 — "Settings Rule 2" → Rule 1.
- Items V/A — 종류색 + 아이콘 모양(Rule 7).
- Registry — `turn_time_extended_pct`.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| Rule 1 표의 각 항목 기본값 | 표 | 표의 값 범위 | feel | 첫 인상 |
| 볼륨 기본(마스터·음악·효과음·UI·음성) | 80 / 70 / 80 / 70 / 80% | 50–100 | feel | 믹스 균형(Audio와 함께) |
| 턴 시간 넉넉히 배율 | 150% | 125–200 | gate | 손이 느린 플레이어의 여유 |
| 궤적 고대비 굵기 | ×1.5 | 1.25–2 | feel | 궤적 판독 |
| 자막 표시 시간 | 대사 + 1 s | +0.5–2 s | feel | 읽기 여유 |
| 보정 권유 알림 | 1회 | 0–1 | feel | 새 기기 안내 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 색약 팔레트 3종은 Art Bible에서 확정하고 Rule 6의 ΔE00·배경 대비 기준을 색각 시뮬레이션 도구로 확인한다.
- 글자 대비 4.5:1, UI 요소 3:1 — HUD 판 불투명도 최저 50%에서도(HUD Rule 17b).

## UI Requirements (UI 요구사항)

- 상세 배치는 `/ux-design`에서 `design/ux/settings.md`로. 모바일은 탭을 왼쪽 세로 목록으로, 항목 목록은 세로 스크롤.
- 잠긴 항목: 회색 + 이유 한 줄("게임 밖에서 수정", "움직임 줄이기 켜짐").

## Game Feel (게임 감각)

- 설정이 "바로 바뀌는" 느낌 — 흔들림 슬라이더를 움직이면 미리보기 창이 그만큼 흔들린다.

## Cross-References (상호 참조)

- `design/gdd/input.md` — Rules 3, 4, 6, 6a, 9, 9a, 10, F
- `design/gdd/contextual-hud.md` — Rules 1a, 1d, 2, 6, 9, 14, 17, 17a, 17b, 18, 18a, 19
- `design/gdd/hit-feel-vfx.md` — Rules 4a, 12, 17b, 18; `design/gdd/camera.md` — Rules 6–9, 15a
- `design/gdd/defense-timing-judgement.md` — Rule 11; `design/gdd/audio.md` — Rules 1, 3, 8, 11a, 13b, 14, 17
- `design/gdd/menus-local-lobby.md` — Rules 2, 3b, 8, 10, 15; `design/gdd/tutorial.md` — Rule 4a
- `design/gdd/aiming.md` — Rules 4, 8, 11; `design/gdd/items.md` — V/A; `design/gdd/information-visibility.md`
- `design/gdd/match-setup-roster.md` — Rule 1; `design/gdd/deterministic-simulation-core.md` — Rule 4a; `design/gdd/practice-mode.md` — Rule 7

## Acceptance Criteria (인수 기준)

**Rules 1–3a — 항목 표와 설정 화면**
- **GIVEN** 각 GDD의 "설정" 언급(UI 요구사항·규칙), **WHEN** Rule 1 표 ID와 대조하는 문서 검사, **THEN** 모두 표에 있다; 표의 각 항목은 설정 화면에 보이고 값 범위·단계·기본값이 표와 같다(데이터 대조 테스트).
- **GIVEN** 지원 언어 1개, **THEN** 언어 항목이 보이지 않는다.
- **GIVEN** 키보드만, **WHEN** 설정을 열어 Tab으로 마지막 항목까지, **THEN** 모든 항목에 포커스가 가고 포커스 테두리가 보이며, 슬라이더는 방향키로 한 단계씩 바뀐다; Esc로 닫힌다.

**Rules 4–5c — 적용·저장·매치 중**
- **GIVEN** 매치 중 그래픽 품질 변경, **THEN** 진행 중 비행 재생은 그대로, 다음 `FlightPlaybackStart`부터 새 품질.
- **GIVEN** 판정 트랙이 열린 뒤 보정 변경(온라인), **THEN** 그 트랙은 이전 값, 다음 트랙부터 새 값.
- **GIVEN** 매치 중(로컬·사격장·튜토리얼·온라인 각각), **THEN** HUD 편집·맵별 BGM·보정 연습 트랙·턴 시간 넉넉히만 회색이고 나머지는 바뀐다.
- **GIVEN** 로컬 매치에서 톱니바퀴, **THEN** 정지 원인 `Settings`, 충전 중이었으면 충전 취소; 닫으면 "계속" 없이 재개. **GIVEN** 열린 동안 탭 숨김 후 복귀, 닫기, **THEN** 일시정지 메뉴가 열린다.
- **GIVEN** 일시정지 메뉴 → 설정 → 닫기, **THEN** 일시정지 메뉴로.
- **GIVEN** 온라인, 설정 창 열림, **WHEN** 내 `DefenseShown` 시작 또는 내 차례 시작, **THEN** 같은 프레임에 설정 창이 닫히고 방어·조작 입력이 매치로 간다.
- **GIVEN** 로그인 후 PC에서 음악 40%·HUD 배율 110%·글자 130%, **WHEN** 휴대폰에서 로그인, **THEN** 음악 40%; HUD 배율·글자 크기·HUD 편집은 휴대폰(phone) 값; **WHEN** 태블릿(standard), **THEN** 110%·130%.
- **GIVEN** PC에서 판정 보정 −40, **WHEN** 같은 계정으로 다른 PC, **THEN** 보정 0, 첫 판정 트랙 때 보정 권유 알림 1회.
- **GIVEN** 저장 문서에 `judgeOffset` 107 / `textScale` 200 / 모르는 키 `foo`, **WHEN** 불러옴, **THEN** 107 → 100 / 200 → 150 / `foo` 버림, 문서를 새로 씀; 저장값 −12 → −10(범위 안이므로 5 ms 반올림만).
- **GIVEN** 쓰기 후 다시 읽은 값이 다름(저장소 차단 모의), **THEN** 세션은 바뀐 값으로 동작하고 경고 한 줄 1회.
- **GIVEN** 모든 설정 기본값, **THEN** 접근성 탭 값과 판정 보정은 그대로.

**Rules 6–11a — 접근성**
- **GIVEN** 각 색약 모드(끔 포함), **WHEN** Machado 2009(심각도 1.0)로 팀 쌍·PERFECT/GREAT 쌍을 Glow core와 No-glow base 각각 측정, **THEN** 쌍마다 ΔE00 ≥ 20이고 모양이 다르다(우리 ○·상대 △, PERFECT ◆); 각 색은 그 시뮬레이션에서 L* 35 회색 대비 3:1 이상.
- **GIVEN** HUD 판 불투명도 50%, **THEN** HUD 글자 대비 4.5:1, 아이콘·궤적 3:1 이상(대표 경기장 3곳 스크린샷 측정).
- **GIVEN** `textScale` 150%, 휴대폰 최소 화면(800 × 360 dp)과 1280 × 720, **THEN** HUD는 `ValidateLayout` 위반 없음, 메뉴·설정·결과·튜토리얼 패널에 잘린 글자·겹침 없음(넘치면 스크롤).
- **GIVEN** 흔들림 70%·컷인 끔, **WHEN** 움직임 줄이기 켬, **THEN** 흔들림 0, 슬로 모션 없음, 컷인 300 ms, 패리 고정 정지 없음, 카메라 전환 150 ms 페이드, 탄 추적 회전 ≤ 90°/s; 흔들림·슬로·컷인 항목은 회색; **WHEN** 끔, **THEN** 흔들림 70%·컷인 끔.
- **GIVEN** 마스터 볼륨 0 **그리고 자막 끔**, **THEN** Audio Rule 8 표의 모든 신호가 그 표의 시각 표시로 나온다(신호마다 픽스처 — 자동 발사 경고는 게이지 테두리 + 글자).
- **GIVEN** 자막 켬 + 음성 끔, 파일럿 대사, **THEN** 화자 이름 + 대사 자막이 B 띠 위에 대사 길이 + 1초 보인다.
- **GIVEN** 발광 효과 끔, **THEN** 궤적·필드·판정 표시·팀 표식이 bloom·HDR emissive 없이 그려지고, 대표 경기장 3곳에서 궤적 대비 3:1 이상·팀 모양 구분이 유지된다.
- **GIVEN** 무대 밝기 −3과 +3, **THEN** 대표 경기장 3곳에서 렌더 무대 명도가 Art Bible §2·§6 상한(L* 35) 이내로 클램프되고, 궤적 대비 3:1 이상·팀 모양 구분이 유지되며, 발광 요소·HUD·판정 표시의 색과 밝기는 0단계와 같다.
- **GIVEN** 고대비 HUD 켬 + 색약 모드 아무거나, **THEN** HUD 판 불투명 100%·자동 투명화 없음, HUD와 월드 모두 발광 없음(`glowEffects` 값은 그대로 보존), 글자 하한 본문 14·숫자 16 dp, 무대 밝기 +3 최악 배경에서 글자 4.5:1·UI 3:1, 상시 HUD 면적 25% 이하.
- **GIVEN** 궤적 고대비 켬, **THEN** 궤적 굵기 ×1.5, 외곽선, 대표 지형 3곳에서 궤적 대비 3:1 이상.
- **GIVEN** 턴 시간 넉넉히 켬, 로비 AI 대전, **THEN** 설정 `turnTimePct` 150, `Timeout`은 tick 2,700, 자동 발사 2,670–2,673, 경고 2,610부터, "5초" 알림은 2,400(2,399엔 없음), 째깍 5회는 남은 tick 300부터, 타이머 표시는 45초에서 시작; 결과 화면에 표시(Menus Rule 9).
- **GIVEN** 튜토리얼 안내 패널(`TutorialPanel`)이 열린 채 톱니바퀴, **THEN** 패널은 그대로 두고 `Settings` 원인이 더해져 전체 정지; 설정을 닫으면 패널이 열린 상태(턴 시계만 정지)로 돌아간다.
- **GIVEN** `turnTimePct` 150을 넣은 Online 설정, **THEN** `OverrideNotAllowed`.
- **GIVEN** 첫 실행 타이틀, **THEN** 광과민성 안내 한 줄.

**Rule 12**
- **GIVEN** 설정 화면 전체, **THEN** 판정 창·딜레이·무기 수치·자동 조준·가이드 종류 항목이 없고, 턴 시간 항목은 "턴 시간 넉넉히(로컬 CPU 대전)" 하나뿐이다.

## Open Questions (미해결 질문)

- **지원 언어** — 한국어 기본, 출시 언어 목록은 출시 계획에서(2개 이상이 되면 Rule 1에 `language`).
- **한 손 조작 모드**(모바일) — 버튼을 한쪽에 모으는 배치를 접근성 옵션으로 넣을지.
- **모노 오디오·키 반복 지연 조절** — 웹 믹서 제약(Audio Rule 1a) 확인 후 Alpha에서.
