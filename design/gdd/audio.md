# 오디오 (Audio)

> **상태 (Status)**: Approved (2026-11-30 — first review NEEDS REVISION; 2 reduced-scope rounds)
> **작성 (Author)**: user + Claude (audio-director, sound-designer, unity-specialist, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-11-30
> **최종 검증 (Last Verified)**: 2026-11-30
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides — 판정 공정성), Pillar 5 (역전의 긴장), Pillar 2 (No Idle Turn)

## Summary (요약)

소리는 "맞았다"는 손맛과 "지금 무슨 일이 일어나는지"를 귀로 알려 준다. 효과음은 무게감 있는 금속·폭발음이 기본이고, 피해 비율에 따라 세지며,
방어 판정·연속 턴·필살기처럼 중요한 순간은 귀만으로도 구분된다. 단, **판정 타이밍을 소리로 알려 주지는 않는다**(기기별 오디오 지연). 음악은
메뉴·전투·위기 층으로 상황에 따라 바뀐다. 모든 빌드는 Unity Web의 제약에 맞춘 한 방식 — **미리 만든 레이어 + 볼륨 조절만** — 으로 소리를 만든다.

> **빠른 참조** — 계층: `Presentation` · 우선순위: `Vertical Slice`(MVP는 임시음) · 핵심 의존: `Hit Feel & VFX, Defense Timing Judgement, Contextual HUD, Menus & Local Match Lobby, Camera`

## Overview (개요)

MVP는 임시 효과음으로 시작하고, Vertical Slice에서 최종 품질 사운드 1세트(맵 1개 분량)를 완성하며, Alpha에서 20개 맵의 전용 음악을 채운다(Rule 13).
이 GDD는 버스와 보이스 관리, 사운드 이벤트 표(트리거·시계·버스·우선순위), 판정과 소리의 관계, 연출 시계와의 연동, 음악 구조와 위기 층, 3D 공간음,
웹·모바일 제약, 성능 예산, 제작 경로를 정한다. 타격감의 시각 규칙은 Hit Feel & VFX, 진동은 Input, 화면 알림은 Contextual HUD가 소유한다.

## Player Fantasy (플레이어 판타지)

"눈을 감아도 전장이 들린다." 내 차례 차임, 다가오는 탄의 휘파람, 쾅 하고 낮게 울리는 큰 한 방, PERFECT의 맑은 금속음. 체력이 밀리면 음악이
한 겹 두꺼워진다 — 지금이 역전할 때다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**구조와 웹 방식 (사용자 결정 2026-11-30)**

1. **버스(믹서 그룹).** 마스터 아래 `음악` · `효과음` · `UI` · `음성`. 효과음 아래 `무기` · `폭발` · `환경(바람·필드)` · `탱크(엔진·이동)` · `신호`(Rule 8).
   설정에서 마스터·음악·효과음·UI·음성 볼륨(0–100%)을 따로 조절(Settings Rule 1).
   **볼륨 합성 (2026-12-01):** 그룹 볼륨 = `userDb + duckDb + pauseDb`(Rule 3 덕킹, Rule 17 일시정지 −12 dB), `userDb = 20 × log10(p / 100)`, p = 0이면 −80 dB(음소거). 덕킹·일시정지는 사용자 값을 덮어쓰지 않고 더한다(슬라이더를 움직여도 진행 중 덕킹 유지).
1a. **한 방식(모든 빌드).** Unity Web의 오디오 믹서는 그룹 **볼륨만** 바꿀 수 있고 필터·이펙트·스트리밍이 없다(Unity 6.6 매뉴얼 "Audio in Web"). 그래서 모든 빌드(웹·PC·모바일)가
   같은 방식을 쓴다: 저음 강조·먹먹함은 **미리 만든 레이어 클립**(몸통 + 저음 층 + 무거운 꼬리 + 먹먹한 꼬리 변형)의 볼륨으로, 덕킹은 노출 파라미터로 그룹 볼륨을 스크립트에서 보간한다.
   믹서 필터·Duck Volume·스냅샷은 쓰지 않는다. 빌드마다 소리가 다르지 않다.
2. **보이스 관리.** 직접 만든 보이스 매니저(AudioSource 풀 `MAX_VOICES` 32 — 음악·UI는 풀 밖)가 재생을 관리한다. 4개는 예약(판정, 신호, 탈락)이다. 넘치면 우선순위 낮은 것 → 먼 것 → 오래된 것 순으로 끊는다.
   **우선순위**(높은 것부터): 판정 > 탈락 > 내 탱크 피격 > 신호(Rule 8) > 필살기(컷인·특수 궤적) > 장외·낙하 > 착탄 폭발 > 아이템 > 발사 > 환경 > 엔진.
   같은 클립은 한 프레임에 2개까지, 같은 클립 재생 간격 ≥ 30 ms. **폭발 음량 예산**(웹에 리미터가 없으므로 스크립트로 클리핑을 막음): 100 ms 창 안에서 첫 폭발은 F1 그대로; 그 뒤 폭발은 창 안 지금까지의 최대 `feelPct`보다 크면 F1 그대로,
   아니면 −9 dB(같은 프레임에 여럿이면 큰 것부터 처리); 창 안 폭발은 3개까지이고, 넘는 폭발은 창 안 최대보다 클 때만 가장 작은 폭발 보이스를 끊고 재생한다(나머지 생략). 이미 시작한 소리의 볼륨은 바꾸지 않는다.
3. **덕킹.** 판정 소리 동안 음악 −6 dB·환경 −4 dB, 필살기 컷인(`cutInMs` 600/300 — Special Gauge, 끄면 덕킹 없음)과 탈락 동안 음악 −6 dB, 음성 대사 동안 효과음 −3 dB.
   들어감 100 ms, 유지 = 그 소리 길이(컷인은 `cutInMs`), 돌아옴 400 ms(그룹 볼륨 보간).

**사운드 이벤트 표**

4. **이벤트 표.** 각 소리의 시작 시점과 버스. "연출 시계" = Hit Feel F4 `contentMs`(이벤트 tick에 도달한 첫 프레임, 이벤트 id당 1회; 건너뛴 tick의 소리는 다음 프레임 — Defense Rule 9),
   "실제 시간" = 화면 시각, "정산 뒤" = 그 비행의 정산 결과를 받은 때와 그 피격 재생 tick 중 늦은 때(Hit Feel Rule 13).

   | 이벤트 | 시작 | 버스 | 3D | 비고 |
   |---|---|---|---|---|
   | 발사(원형별, Rule 4a) | 연출 시계 — 각 탄의 spawn tick(연사는 `burstGapTicks`마다) | 무기 | ○ | 다연발은 round-robin 1보이스 |
   | 비행음(휘파람) | 연출 시계 | 무기 | ○ | 나를 향한 탄은 +3 dB |
   | 착탄 폭발 | 연출 시계(착탄 tick) | 폭발 | ○ | F1, 빗나감은 지형 클립 −12 dB |
   | 공중 폭발 / 장외 탄 페이드 | 연출 시계 | 폭발 | ○ | Ballistics Rule 9 |
   | 관통탄 진입·출구 | 연출 시계 | 폭발 | ○ | Hit Feel Rule 9 |
   | 위성 하강·레이저 | 연출 시계 | 무기 | ○ | `SAT_ARRIVE` 36 tick |
   | 토네이도 진입·증폭 | 연출 시계(실제 진입 지점) | 환경 | ○ | Field Effects V/A |
   | 필살기 컷인 | 실제 시간(재생 tick 0 전, `cutInMs`) | 무기 | — | 짧게 300 ms 변형, 끄면 없음 |
   | 판정 소리 | Rule 7 | 신호 | — | 예약 보이스 |
   | 탈락(탱크 폭발·잔해) | Hit Feel Rule 13의 탈락 연출 시점(보통 정산 뒤; 오프라인·판정 기기 자기 탱크는 재생 tick일 수 있음) | 폭발 | ○ | 무거운 꼬리 층 |
   | 정착 낙하 착지 / 장외 낙하 | 크레이터 공개 때(정산 뒤, Hit Feel Rules 9, 15) | 탱크 | ○ | 세기 = 정산된 `dealt` |
   | 이동 중 절벽 낙하 | 실제 시간(이동 중) | 탱크 | ○ | |
   | 회복(수리 키트·팀 수리) | `ItemUsed` 수신 즉시 | 효과음 | ○ | F1 없음 |
   | 아이템 사용(15종) | `ItemUsed` 수신 즉시 | 효과음 | ○ | 종류 계열(공격·방어·이동)별 음색(Items V/A) |
   | 충전음 | 실제 시간 | 무기 | — | Rule 9 |
   | 엔진·긁힘 | 실제 시간 | 탱크 | ○ | Rule 10 |
   | 신호 | Rule 8 | 신호 | — | |

   2D(— 표시)는 화면 위치와 무관하게 같은 크기다.
4a. **원형별 발사음.** 무기 원형마다 발사음 계열이 다르다 — 귀만으로 원형을 알 수 있게(Character & Weapon Archetypes Rule 10의 실루엣 원칙). 캐릭터별 변형은 같은 계열 안에서 음색만.
    혼동하기 쉬운 쌍(다연발 / 연사)은 리듬으로도 구분한다(Archetypes Rule 6).
5. **폭발 세기와 시간 연출.** 착탄 폭발 = 몸통 클립(볼륨 F1 `bodyDb`) + 저음 층(볼륨 F1 `lowGain`). `feelPct ≥ 25`·탈락·필살기 피격에는 무거운 꼬리 층을 더한다.
   - 세기 값은 Hit Feel Rule 1의 `feelPct`: 착탄 순간 `rawDamage` 기준이고 다시 계산하지 않는다(판정 기기 자기 피격도 확정 전 착탄은 raw, 확정 뒤 착탄은 `judged`). `Fall`/`RingOut`은 정산된 `dealt`. 회복은 F1 없음.
   - **히트 스톱 동안:** 소리의 시작만 연출 시계를 따르고, 이미 재생 중인 소리는 실제 시간·원래 피치로 끝까지 난다. 히트 스톱이 시작되는 프레임에 폭발 꼬리를 "먹먹한 꼬리" 변형으로 바꿔 내고(교차 30 ms), 그동안 다른 효과음 그룹을 −6 dB 덕킹한다(들어감 10 ms, 돌아옴 80 ms).
   - **슬로 모션 동안:** 비행음·환경 루프만 피치 ×0.7(웹은 양수 피치만 지원 — 문제없음), 나머지는 그대로.
6. **3D 공간음.** 청자 = Camera Rule 16의 `ICameraView` 자세(원근 시점은 카메라 위치·방향, 직교 축 시점은 화면 중심이 지면에 닿는 점과 카메라 방향). 거리 감쇠는 Hit Feel F2 `distF`와 같은 곡선:
   40 m 이하 1, 100 m 이상 0.3, 사이는 선형(Custom rolloff 또는 스크립트 볼륨 — 웹 지원 범위는 구현 ADR에서 확인). 직교 축 시점에서는 하한 0.6. 도플러 0. 웹은 HRTF 없이 기본 패닝.
   내 탱크 소리는 공간 혼합 0.5(너무 멀어지지 않게). 4:4에서 다른 탱크 엔진은 가장 가까운 2대만.
7. **판정 소리 (Defense Rule 14, Hit Feel Rule 12와 같은 시점).** PERFECT = 맑은 금속 반향(Hit Feel 4a 패리 스톱과 같은 소리 하나), GREAT = 둔한 막음, MISS = 둔탁한 피격.
   - **판정 기기:** 확정 프레임과 기준 착탄의 재생 시점 중 늦은 때, 0 dB. 착탄 자체는 그 순간의 `feelPct`로 Rule 5 폭발음(확정 전 착탄이면 raw, 확정 뒤 착탄이면 `judged` — 다시 계산 없음). 움직임 줄이기에서도 소리는 유지.
   - **그 밖의 기기(관전·동료·상대):** 착탄 순간에는 등급 없는 폭발음만, 등급 소리는 정산 뒤 −9 dB. 한 비행에 대상이 여럿이면 참가자 index 순서로 150 ms 간격.
   - **"곧 온다" 알림 (사용자 결정 2026-11-30):** 나를 노린 비행이 **재생을 시작할 때**(`playbackAnchor` — 컷인 뒤) 짧은 경고음 1회(비행당, 판정 기기만). 착탄까지의 간격은 비행마다 달라 박자 신호가 되지 않는다.
     **예외:** `preRollMs > 0`인 근거리 비행(Defense Rule 9 — 착탄까지 늘 700 ms로 고정됨)은 경고음을 내지 않는다(고정 간격 = 카운트인); 정지된 tick 0 화면이 그 신호다.
     판정 기기에서 확정이 착탄보다 먼저면 방패 표시는 확정 때(Hit Feel Rule 12), 판정 소리는 착탄 때 — 패리 스톱(Hit Feel 4a)과 소리를 맞추려고 일부러 나눈다.
     트랙 열림·`judgeOpenAt`에는 **별도** 소리를 내지 않는다(Defense Visual/Audio — 오디오 카운트인 금지); 짧은 비행이라 트랙이 `playbackAnchor`에 열리면 그때의 경고음 1회뿐이다.
8. **신호 (Contextual HUD Rule 14와 같은 목록 — 모든 신호는 시각 표시가 함께 있다: HUD 글자 알림, 자동 발사 경고만 게이지 테두리 + "자동 발사" 글자 — HUD Rule 11).**

   | 신호 | 소리 | 조건(출처) |
   |---|---|---|
   | 내 차례 | 차임 | HUD `OwnTurn` 진입 |
   | 연속 턴 / 우리 팀 연속 | 상승 화음 / 짧은 2음 | Turn Delay `ConsecutiveTurn`(HUD Rule 5) |
   | 시간 5초 | 째깍 | 남은 tick ≤ 300에서 60 tick 경계를 넘는 프레임마다 1회(HUD Rule 6); 연습·일시정지 중 없음 |
   | 자동 발사 경고 | 짧은 경고음 | 충전 중 `turnTick ≥ TURN_TICK_MAX − 90`(기본 1,710) 첫 프레임(Aiming Rule 8) |
   | 탈락 | 낮은 종 | Rule 4 탈락 이벤트와 함께 |
   | 장외 주의 | 경보음 | 내 탱크가 `EDGE_WARN_M` 5 m 안으로 들어올 때 1회(Tank Movement Rule 13) |
   | 라운드 제한 | 낮은 2음 | 남은 라운드(HUD Rule 6a)가 3이 되는 턴 시작 |
   | 필살기 준비 | 금속 충전음 | **내** 게이지 Ready(내 기기만 — Special Gauge V/A; 아군 Ready는 소리 없이 HUD 배지) |
   | 바람 변경 | 바람 소리 변화 | 그 턴의 바람이 바뀜(Field Effects) |
   | 필드 예고 | 낮은 웅웅 | 고스트가 새로 생기는 턴 시작(이동·출현·소멸 — Field Effects V/A) |

9. **충전음 (사용자 결정 2026-11-30).** 나와 아군의 충전은 음높이가 파워에 비례해 오르고(5 → 100; 아군 충전은 −6 dB로 내 것과 구분), 100 도달 시 다른 음(Aiming V/A). **상대의 충전은 내 기기에서 소리를 내지 않는다**
   (충전 파워는 Team 정보 — Information Visibility; 상대 기기에는 값도 오지 않는다). 충전 취소는 짧은 내림음(나만).
10. **이동음.** 기체 등급별 엔진 소리(경량 고음, 중량 저음 — Tank Movement V/A), 3상태: 정지 / 평지 / 오르막(×3 구간 — 힘겨운 소리). 경사 막힘 긁힘은 같은 탱크 0.5초에 1회까지.

**음악**

11. **층.** 메뉴 음악 / 전투 음악 / **위기 층**(전투 곡과 길이가 같은 별도 스템). 전투 곡과 위기 스템은 매치 시작 때 `PlayScheduled`로 같은 시각에 시작하고, 위기 층은 볼륨만 2초 페이드로 올리고 내린다.
11a. **위기 조건 (사용자 결정 2026-11-30).** 턴 시작마다 평가(그 사이에는 바꾸지 않음):
    - **체력 조건:** 우리 팀(이 기기 `ViewFor`의 팀 — 탈락해 관전 중이어도 그 팀; 관전자는 없음)의 체력 비율이 상대보다 0.20 이상 낮음. 비율은 Damage Rule 12의 팀 체력 비율이고 정수 교차곱으로 비교한다(F2).
      값은 HUD Rule 3a의 표시 체력(정산된 값)으로 — 정산 전 값을 쓰면 등급이 새어 나간다. 켜진 뒤에는 차이가 0.15 미만이 될 때 끈다(히스테리시스).
    - **라운드 조건:** 라운드 제한 L > 0이고 남은 라운드 `L − n + 1`(HUD Rule 6a)이 3 이하. 한 번 켜지면 매치 끝까지 유지.
    - **모드:** 연습 매치(`practice = true`)는 끔. 튜토리얼(튜토리얼 컨트롤러가 오디오에 주는 표시 계층 플래그 — Tutorial)은 체력 조건만. 설정 "위기 음악" 끄기(Settings Rule 1)면 꺼짐.
12. **매치 결과.** 승리 / 패배 / 무승부 짧은 음악(3–5초) 후 결과 화면 음악.
13. **맵별 전용 BGM (사용자 결정 2026-11-12, 단계 2026-11-30).** 최종 목표는 경기장 20개마다 그 맵의 개성에 맞춘 전용 전투 곡(+위기 스템) 20곡이다(공유 없음).
    - **단계:** MVP 임시곡 1곡 → **Vertical Slice: 잔해 분지 1곡 + 위기 스템, 메뉴 음악, 결과 짧은 음악 3개** → **Alpha: 20곡 + Rule 13b 메뉴**(Arena Rule 15의 Alpha 20개와 같은 시기). 컨셉의 Audio Needs도 이에 맞춘다.
    - 곡 방향 예(Arena Rule 15): 잔해 분지 = 무거운 신스·느린 드럼, 협곡 = 메아리 큰 타악, 섬 군도 = 넓은 패드·물결 리듬, 폭풍 지대 = 빠른 현·바람 효과, 요새 = 행진 드럼.
13a. **기본값 = 그 맵의 곡.**
13b. **맵별 BGM 설정 메뉴(Alpha).** 게임을 진행하지 않을 때만(Settings Rule 5) 설정 > 소리 > "맵별 BGM". 맵 목록 옆 선택 상자: 20곡 중 아무거나 / "무작위(매치마다 20곡 중 하나 — 연출용 난수, 시뮬레이션 시드 아님)" / "기본값".
     각 곡 ▶ 미리 듣기(10초 전용 클립), "모두 기본값". 저장은 Settings Rule 5a의 저장 서비스. 개인 설정이라 온라인에서도 각자 자기 기기에서 고른 곡을 듣는다. 위기 층은 고른 곡의 스템.

**음성**

14. **파일럿 짧은 대사(Vertical Slice부터).** 원형별 공용 대사(발사·필살기·피격·탈락) → 출시 때 캐릭터별 대사. 언어 한국어 기본(영어는 출시 시 결정). 음성 버스, 설정에서 끌 수 있다.

**웹·모바일 제약**

15. **첫 입력 전 무음.** 브라우저는 사용자 입력 전 소리 재생을 막는다 → 타이틀의 첫 입력에서 오디오를 시작한다(Menus Rule 3a).
16. **로드 방식과 무음 모드.** 웹은 스트리밍 로드가 없다. 효과음은 Decompress On Load(짧은 클립), 음악·긴 루프는 Compressed In Memory로, **현재 맵의 곡과 위기 스템만** 매치 로딩 때 불러오고(Addressables) 매치가 끝나면 해제한다(20곡을 함께 올리지 않음).
    iOS 웹에서 무음 스위치를 켜면 Decompress On Load 클립(효과음)은 들리지 않고 Compressed In Memory 클립(음악)은 들릴 수 있다 — 이 차이를 받아들이고 "iOS 무음 모드에서는 효과음이 꺼진다"를 안내하지 않는다(시각 신호로 모든 정보 전달 — Settings Rule 10).
    네이티브 모바일 빌드의 무음 동작은 구현 ADR에서 정한다. 진동은 별도(Input Rule 10).
17. **일시정지·탭 전환 (Menus Rules 8, 17).** 로컬: `PauseReason`이 하나라도 있으면 효과음·음성을 일시정지(`AudioListener.pause`)하고 음악은 −12 dB로 낮춘다(음악·UI 소스는 `ignoreListenerPause` — 음악은 그룹 볼륨으로 −12 dB); UI 소리는 일시정지 메뉴에서도 난다.
    "계속"을 누를 때만 재개한다(원인이 풀려도 자동 재개 없음). 온라인(정지 없음): `Hidden`이면 마스터 음소거, 돌아오면 해제하고, 그사이 지나간 소리는 다시 내지 않는다.
    iOS에서 오디오가 중단되면 다음 입력에서 오디오를 다시 시작한다.

**성능**

18. **예산.** 오디오 런타임 메모리(디코딩된 효과음 + 압축 음악) ≤ 64 MB(1024 MB 전체 예산 — technical-preferences). 측정: 빌드 때 클립 디코딩 크기 합을 계산하는 검사(오프라인) + 기준 기기의 브라우저 메모리 도구. 메인 스레드 오디오 매니저 비용 ≤ 0.5 ms/프레임(Profiler 마커; 브라우저 오디오 스레드의 믹싱은 측정 대상 아님).
    기준 기기는 Hit Feel Rule 17과 같다.
18a. **제작 경로.** 효과음·음악·대사는 사용자 Mac의 Craft 앱(SoundCraft 등, `/Applications/Craft`)으로 Claude가 computer use로 만든다. 에셋 사양: 음악 −16 LUFS(통합), 피크 −1 dBTP, 효과음 피크 −1 dBTP,
    루프는 앞쪽 1024샘플 여유 + WAV `smpl` 청크의 루프 지점(웹 압축 루프 끊김 방지 — Unity Web 권장), 이름 `mus_battle_<arenaId>_main/crisis`, `sfx_<category>_<name>_<variant>`. 스타일 가이드는 `design/audio-style.md`(Vertical Slice).

### States and Transitions (상태와 전이)

음악 상태: `Menu` → (매치 로딩: 곡·스템 로드) → `Battle` ⇄ `Battle + Crisis`(Rule 11a, 턴 시작에만 전이) → `Result` → `Menu`(곡 해제). 연습 매치는 `Battle`만.
일시정지: 어느 상태에서든 `Paused`(음악 −12 dB, 효과음 정지) → "계속"에서 원래 상태.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Hit Feel & VFX | `feelPct`(Rule 1), 연출 시계(F4), 히트 스톱·슬로 신호, 패리 스톱, 탈락·낙하 시점, `distF` |
| Defense Timing Judgement | 판정 소리(확정 뒤 / 정산 뒤), 오디오 카운트인 금지, `playbackAnchor` |
| Contextual HUD | 신호 목록(Rule 14), 타이머 tick(Rule 6), 남은 라운드(Rule 6a), 표시 체력(Rule 3a) |
| Menus & Local Match Lobby | 첫 입력 오디오 시작(3a), `PauseReason`·"계속"(8, 17), 메뉴·결과 음악 |
| Camera System | 청자 자세(Rule 16) |
| Character & Weapon Archetypes / Items / Field Effects | 원형별 발사음, 아이템 사용음, 토네이도·증폭 신호 |
| Aiming / Tank Movement / Turn Delay / Special Gauge | 충전음·자동 발사 경고, 엔진·장외 경고, 연속 턴, 필살기 준비·컷인 |
| Damage, Health & Elimination | 팀 체력 비율(Rule 12) |
| Settings & Accessibility | 볼륨, 음성 끄기, 위기 음악 끄기, 맵별 BGM(5), 저장(5a), 자막(10) |

## Formulas (공식)

### F1 — explosion_layers

`bodyDb = feelPct ≤ 11.25 ? −12 + 0.8 × feelPct : −3 + 3 × min(1, (feelPct − 11.25) / 20.75)`; `lowGain = min(1, feelPct / 32)`(저음 층 선형 볼륨); `feelPct ≥ 25` 또는 탈락·필살기 피격이면 무거운 꼬리 층 0 dB

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| feelPct | float32 | 0–100 | Hit Feel Rule 1 | 연출 세기(`Fall`/`RingOut`은 정산된 `dealt`) |
| bodyDb | float32 (dB) | −12 – 0 | calculated | 몸통 클립 볼륨(폭발 버스 기준, 3D 감쇠는 그 뒤에 곱함) |
| lowGain | float32 | 0–1 | calculated | 저음 층 볼륨 |

**Output Range:** feelPct 0 → 빗나감 지형 클립(−12 dB, 별도 자산); 11.25 → −3 dB; 32 이상 → 0 dB, 저음 층 1.0.
**Example:** feelPct 11.2 → bodyDb −3.04(−3.0 dB), lowGain 0.35. feelPct 32 → 0 dB, 1.0 + 무거운 꼬리.

### F2 — crisis_hp_condition

팀 A = 우리, B = 상대, `hp`·`max` = HUD 표시 체력 합과 최대 체력 합(탈락자는 체력 0, 최대 체력 유지 — Damage Rule 12), int64:
켜기 `5 × (hp_B × max_A − hp_A × max_B) ≥ max_A × max_B`(차이 ≥ 0.20); 켜진 뒤 끄기 `20 × (hp_B × max_A − hp_A × max_B) < 3 × max_A × max_B`(차이 < 0.15)

**Output Range:** 참/거짓, 턴 시작에만 평가, 바뀔 때 2초 페이드.
**Example:** 1:1 표준 기체(최대 2,500): 우리 750(30%) · 상대 1,375(55%) → 5 × (1,375 × 2,500 − 750 × 2,500) = 7,812,500 ≥ 6,250,000 → 켬. 우리 1,250(50%) · 상대 1,750(70%) → 6,250,000 ≥ 6,250,000 → 정확히 0.20, 켬(정수식이라 경계 오차 없음).

## Edge Cases (예외 상황)

- **4:4 필살기 연속 폭발**: Rule 2 폭발 음량 예산(100 ms 창, 창 안 최대보다 큰 폭발만 F1 그대로, 3개까지).
- **판정 대상 기기의 판정 전 착탄**: 폭발음은 raw 세기로 그때 나고, 판정 소리는 Rule 7 시점에 따로.
- **음소거 상태로 매치 시작**: 시각 신호만으로 모든 정보가 전달된다(HUD 알림 — Settings Rule 10).
- **웹 오디오 장치 변경(이어폰 연결)**: 재생 장치 전환을 따라감.
- **관전자**: 판정 소리는 정산 뒤 −9 dB, 위기 층 없음.
- **컷인 끔**: 컷인 소리·덕킹 없음.
- **한 프레임에 착탄 12 tick(건너뛰기)**: 이벤트마다 1회씩 시작하되 Rule 2 예산으로 폭발 3개까지.

## Dependencies (의존성)

**상위 (Upstream):** Hit Feel & VFX, Defense Timing Judgement, Contextual HUD, Menus & Local Match Lobby, Camera, Information Visibility.

**하위 (Downstream):** Settings & Accessibility(볼륨·위기 음악·맵별 BGM), Tutorial(소리 신호 안내).

**이 GDD가 요구하는 다른 문서 변경 (2026-11-30 반영):**
- 컨셉 Audio Needs — 맵별 BGM 단계(VS 1곡, Alpha 20곡).
- Settings Rule 1 소리 탭 — "위기 음악" 끄기 항목(기존), 맵별 BGM은 Alpha부터 보임.
- Registry — `max_voices`, `crisis_hp_gap`(덕킹·폭발 예산 값은 이 GDD Tuning Knobs에만).

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `MAX_VOICES` / 예약 | 32 / 4 | 24–48 / 2–6 | gate | 동시 재생 |
| 같은 클립 프레임당 / 최소 간격 | 2 / 30 ms | 1–4 / 20–60 | feel | 겹침 방지 |
| 폭발 창 / 보조 폭발 감쇄 | 100 ms 3개 / −9 dB | — | feel | 클리핑 방지 |
| 덕킹(판정 / 컷인·탈락 / 음성) | 음악 −6·환경 −4 / 음악 −6 / 효과음 −3 dB | −3 – −12 | feel | |
| 덕킹 들어감 / 돌아옴 | 100 / 400 ms | 50–200 / 200–800 | feel | |
| F1 무릎 / 포화 | 11.25 / 32 | — | feel | Hit Feel 곡선과 맞춤 |
| 비판정 기기 판정 소리 | −9 dB | −6 – −15 | feel | |
| 위기 켜기 / 끄기 | 0.20 / 0.15 | 0.15–0.30 | feel | 히스테리시스 |
| 위기 라운드 기준 | 남은 3 | 2–5 | feel | |
| 일시정지 음악 | −12 dB | −6 – −∞ | feel | |
| 오디오 메모리 / 메인 스레드 | 64 MB / 0.5 ms | — | gate | 성능 |

## Visual/Audio Requirements (시각/청각 요구사항)

이 GDD 전체가 청각 요구사항이다. 사운드 스타일 가이드(재질감·참고작)는 Art Bible과 함께 `design/audio-style.md`로(Vertical Slice).

## UI Requirements (UI 요구사항)

- 설정 > 소리: 마스터·음악·효과음·UI·음성 슬라이더, 음성 끄기, 위기 음악 끄기, **맵별 BGM**(Alpha, 게임 밖에서만 — Rule 13b).

## Game Feel (게임 감각)

- 강한 한 방은 "폭발 시작 + 정지(꼬리가 먹먹하게 이어짐) → 낮은 울림 → 금속 파편"의 3단. PERFECT 방어는 격투 게임 저스트 가드처럼 맑고 짧은 금속음.

## Cross-References (상호 참조)

- `design/gdd/hit-feel-vfx.md` — Rules 1, 2a, 4a, 5, 7, 12, 13, 17, F2, F4
- `design/gdd/defense-timing-judgement.md` — Rules 2a, 9, 14, Visual/Audio
- `design/gdd/contextual-hud.md` — Rules 3a, 5, 6, 6a, 14
- `design/gdd/menus-local-lobby.md` — Rules 3a, 8, 17
- `design/gdd/camera.md` — Rule 16; `design/gdd/settings-accessibility.md` — Rules 1, 5, 5a, 10
- `design/gdd/special-gauge.md` — Rule 11, V/A; `design/gdd/character-weapon-archetypes.md` — Rules 6, 10
- `design/gdd/items.md` — V/A; `design/gdd/field-effects.md` — V/A; `design/gdd/tank-movement.md` — Rule 13, V/A; `design/gdd/aiming.md` — V/A
- `design/gdd/damage-health-elimination.md` — Rule 12; `design/gdd/input.md` — Rule 10; `design/gdd/arena-level.md` — Rule 15

## Acceptance Criteria (인수 기준)

보이스·덕킹·위기 AC는 보이스 매니저와 음악 상태 기계의 카운터·로그로 검사한다(가짜 시계 주입).

**Rules 1–3**
- **GIVEN** 효과음 40개 동시 요청, **THEN** 32개 이하만 재생되고 판정·탈락·신호 소리는 예약 보이스로 항상 남는다.
- **GIVEN** 한 프레임에 같은 폭발 클립 5개, **THEN** 2개만 시작. **GIVEN** 한 프레임에 폭발 feelPct 10·30·5, **THEN** 30만 F1 그대로, 10·5는 −9 dB.
- **GIVEN** 100 ms 창에서 프레임마다 feelPct 10, 8, 20, 6, 40, **THEN** 10(F1), 8(−9 dB), 20(F1), 6(생략 — 3개 초과·최대보다 작음), 40(가장 작은 8의 보이스를 끊고 F1).
- **GIVEN** PERFECT 판정 소리(길이 300 ms), **THEN** 음악 그룹 볼륨이 100 ± 20 ms에 −6 dB, 소리가 끝난 뒤 400 ± 50 ms에 복귀. **GIVEN** 컷인 끔, **THEN** 컷인 덕킹 없음.
- **GIVEN** 모든 빌드, **THEN** 믹서에 필터·이펙트가 없다(볼륨 파라미터만).

**Rules 4–10**
- **GIVEN** 블라인드 테스트(화면 가림, 테스터 10명 이상), **WHEN** VS의 원형 4종(MVP 원형) 발사음, **THEN** 원형별 정답률 ≥ 80%(우연 25%). Alpha에서 12종, 혼동 쌍(다연발/연사) ≥ 70%.
- **GIVEN** feelPct 11.2 / 32 / 0, **THEN** 몸통 −3.0 dB·저음 층 0.35 / 0 dB·1.0 + 무거운 꼬리 / 지형 클립 −12 dB.
- **GIVEN** 히트 스톱 96 ms, **THEN** 진행 중 폭발음은 실제 시간으로 계속되고 먹먹한 꼬리로 바뀌며, 다음 탄의 착탄음은 96 ms 늦게(연출 시계) 시작한다; 피치 변화 없음.
- **GIVEN** 판정 기기, 착탄 전 PERFECT 확정(raw 11.2 → judged 5.6), **THEN** 판정 소리는 착탄 재생 시점에 0 dB 1회, 폭발음은 judged 세기(몸통 −7.52 dB, 저음 층 0.175). **GIVEN** 관전 기기, **THEN** 착탄 때 폭발음만, 정산 뒤 판정 소리 −9 dB.
- **GIVEN** 나를 노린 비행 3개(기준 착탄까지 1.0 / 2.5 / 4.0 s), **THEN** 경고음은 각 비행의 `playbackAnchor`에 1회씩(총 3회); 2.5 / 4.0 s 비행의 트랙 열림 시각(착탄 1,200 ms 전)에는 소리 없음. **GIVEN** 착탄까지 0.5 s(`preRollMs` 200), **THEN** 경고음 없음.
- **GIVEN** 상대가 충전, **THEN** 내 기기에서 충전 소리 없음; 아군 충전은 파워 음높이 소리.
- **GIVEN** 남은 tick 300 → 0, **THEN** 째깍 5회(60 tick 경계마다); 연습 매치에서는 0회. **GIVEN** `turnTick` 1,709 → 1,710(충전 중), **THEN** 자동 발사 경고음 1회; 턴 시간 넉넉히 매치는 2,609 → 2,610에서 1회(HUD 경고와 같은 tick).
- **GIVEN** 아군 Ready, **THEN** 소리 없음; 내 Ready → 금속 충전음.

**Rules 11–13**
- **GIVEN** F2 예시(750 · 1,375 / 2,500), **THEN** 다음 턴 시작에 위기 층이 2초에 걸쳐 들어온다; 차이가 0.18이 되어도 유지, 0.14가 되면 다음 턴 시작에 빠진다.
- **GIVEN** 1,250 · 1,750 / 2,500(정확히 0.20), **THEN** 켜짐. **GIVEN** 라운드 제한 25, 라운드 22 / 23, **THEN** 라운드 조건 거짓 / 참(이후 매치 끝까지 유지).
- **GIVEN** 연습 매치(L 0), **THEN** 위기 층 없음. **GIVEN** 튜토리얼(L 6), 라운드 5, 체력 차 0.1, **THEN** 위기 층 없음(체력 조건만).
- **GIVEN** 설정 위기 음악 끔, **THEN** 조건이 참이어도 위기 층 없음.
- **GIVEN** VS 빌드, **THEN** 잔해 분지 전용 곡과 위기 스템이 매치 시작에 같은 시각으로 시작(10분 뒤 어긋남 ≤ 20 ms); 맵별 BGM 메뉴는 없다.
- **GIVEN** Alpha 빌드, 맵별 BGM에서 "잔해 분지"에 "폭풍 지대" 곡, **THEN** 잔해 분지 매치에서 폭풍 지대 곡(과 그 위기 스템), 다른 참가자 기기에 영향 없음; 매치 중 설정 창에서 이 항목은 비활성.

**Rules 15–18**
- **GIVEN** 웹 첫 로딩, **THEN** 첫 입력 전 소리 없음, 첫 입력 후 메뉴 음악 시작, 콘솔에 오디오 오류(error 수준) 없음.
- **GIVEN** 로컬 매치 중 탭 숨김, **THEN** 효과음 정지·음악 −12 dB; 돌아와도 "계속"을 누르기 전에는 그대로.
- **GIVEN** 매치 로딩, **THEN** 메모리에 올라간 곡은 현재 맵 곡과 위기 스템뿐, 매치 뒤 해제.
- **GIVEN** 기준 기기, 4:4 필살기 장면, **THEN** 오디오 런타임 메모리 ≤ 64 MB, 오디오 매니저 Profiler 마커 ≤ 0.5 ms/프레임.

## Open Questions (미해결 질문)

- **음성 언어** — 한국어 기본, 영어·일본어는 출시 시장에 따라.
- ~~경기장 음악 수~~ → 결정(2026-11-12): 맵마다 전용 BGM 20곡; 단계(2026-11-30): VS 1곡, Alpha 20곡.
- ~~사운드 제작 방식~~ → 결정(2026-11-30): 사용자 Mac의 Craft 앱(SoundCraft 등)을 Claude가 computer use로 사용(Rule 18a).
- **엔진 동작 실기기 확인(구현 ADR)** — 웹 믹서 볼륨만·스트리밍 없음·iOS 무음 스위치(Decompress On Load만 꺼짐), `PlayScheduled`·`AudioListener.pause`·`ignoreListenerPause`·커스텀 감쇠 곡선의 웹 지원, 네이티브 모바일 무음 동작.
