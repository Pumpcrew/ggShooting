# 밴픽 단계 (Ban/Pick Phase)

> **상태 (Status)**: In Review
> **작성 (Author)**: user + Claude (systems-designer, ux-designer review)
> **최종 수정 (Last Updated)**: 2026-11-12
> **최종 검증 (Last Verified)**: 2026-11-12
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)

## Summary (요약)

온라인 매치가 시작되기 전, 모든 참가자가 **20초 동안 동시에** 캐릭터를 밴하고 고르며, 각 팀은 맵 하나를
밴하고 방장은 남은 맵 중 하나(또는 Random)를 고른다(사용자 결정 2026-11-12). **Ready를 누르면 취소할 수
없고**, 20초가 지나면 그때 상태 그대로 결정된 것으로 보고 자동 Ready 처리한다. 한 매치에서 **같은 캐릭터는
한 명만** 쓸 수 있다.

> **빠른 참조** — 계층: `Online / Meta` · 우선순위: `Alpha` · 핵심 의존: `Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, Matchmaking Queue`

## Overview (개요)

캐릭터 40명·맵 20개가 있으면 "무엇을 고르느냐"부터 승부가 시작된다. 롤(LoL)의 밴픽처럼 상대가 잘하는
캐릭터나 맵을 빼고, 팀 조합을 맞추는 단계를 둔다. 다만 턴제 포격 게임의 템포에 맞춰 순서대로 돌아가는
긴 밴픽 대신 **20초 동시 진행**으로 짧게 끝낸다. 결과물은 평범한 매치 설정(캐릭터 목록, `arenaId`)이며,
이후는 Match Setup & Roster가 처리한다. 밴픽은 `MatchState` 밖에서 서버가 진행한다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**적용 모드 (사용자 결정)**

1. **온라인 전부:** 랭크, 일반 매칭, 친선전. 친선전은 방장이 방 설정에서 **밴을 끌 수 있다**(그때는 픽만,
   중복 불가는 유지). **로컬 AI 대전은 밴 없이 픽만**, 중복 허용(Match Setup Rule 3 유지).

**진행**

2. **한 화면, 20초, 동시 진행.** 매칭이 끝나면(또는 방장이 시작을 누르면) 모든 참가자가 밴픽 화면에 들어가고
   `PHASE_SECONDS` = 20초 타이머가 시작된다. 모두 동시에 행동한다.
3. **참가자마다 할 일:**
   - **캐릭터 밴 1개**(선택 사항): 누른 즉시 확정, 모두에게 보이고 그 캐릭터는 이 매치에서 아무도 못 쓴다.
     밴은 바꿀 수 없다.
   - **캐릭터 픽 1개**(필수): 누른 즉시 그 캐릭터를 **차지**한다(다른 사람은 못 고름). Ready 전에는 다른
     캐릭터로 바꿀 수 있다(이전 캐릭터는 풀림).
   - **Ready**: 픽이 있어야 누를 수 있다. **누르면 취소할 수 없다**(사용자 결정). Ready 후에는 그 사람의 밴·픽이
     잠긴다. 밴을 안 했으면 밴 권리는 사라진다.
4. **팀의 맵 밴 1개:** 각 팀의 **대표**(그 팀에서 index가 가장 낮은 사람)가 맵 하나를 밴한다(선택 사항, 즉시 확정,
   모두에게 보임). 대표가 Ready하면 맵 밴 권리도 끝난다.
5. **맵 선택 (사용자 결정: 밴 후 방장 선택):** 사용 가능한 경기장이 3개 미만이면 맵 밴을 건너뛴다(Arena & Level Rule 16).
   - 친선전: **방장**이 언제든 맵 하나 또는 "Random"을 고를 수 있다(밴된 맵은 고를 수 없음). 방장이 Ready하면
     잠긴다.
   - 매칭(방장 없음): 맵은 항상 Random.
   - **최종 맵**은 단계가 끝날 때 정한다: 방장이 고른 맵이 그때 밴되어 있지 않으면 그 맵, 아니면(밴되었거나
     Random이거나 선택 없음) **밴되지 않은 맵 중 균등 Random**(Arena & Level F4, 직전 맵도 가능 — 사용자 결정).
6. **선착순.** 동시에 같은 캐릭터를 밴·픽하면 **서버가 먼저 받은 요청**이 이긴다. 진 쪽에는 "이미 선택됨"이
   뜨고 아무 일도 일어나지 않는다. 다른 사람이 차지한 캐릭터는 밴할 수 없다.
7. **중복 불가 (사용자 결정: 매치 전체).** 한 매치에서 한 캐릭터는 한 명만 쓴다(팀이 달라도).

**종료**

8. **일찍 끝남:** 사람 참가자가 모두 Ready하면 바로 끝난다.
9. **시간 종료 (사용자 결정):** 20초가 지나면 아직 Ready하지 않은 사람은 **지금 상태 그대로 자동 Ready**:
   - 픽한 캐릭터가 있으면 그 캐릭터; **없으면 남은 캐릭터 중 무작위**(서버 난수, F2);
   - 밴하지 않았으면 밴 없음;
   - 맵은 Rule 5의 최종 맵 규칙.
10. **CPU 참가자**(매칭 채움): 밴하지 않는다. 단계가 끝난 뒤 index 순으로 남은 캐릭터 중 무작위로 고른다
    (CPU 티어별 선호는 Open Question).
11. **나가기·연결 끊김:** 밴픽 중 사람이 나가면 매치를 취소하고(LoL의 닷지), 나간 사람은 매칭 대기 벌칙(랭크),
    나머지는 대기열 앞쪽으로 돌아간다. 연결이 잠깐 끊긴 사람은 그대로 시간 종료 규칙(Rule 9)을 적용받는다.
12. **결과.** 단계가 끝나면 서버가 매치 설정(Match Setup Rule 1: 슬롯별 `characterId`, `arenaId`, `guideMode` 등)을
    만들고 로딩으로 넘어간다. 로딩 화면에 양 팀 캐릭터와 맵을 공개한다.

**공개 범위**

13. 밴(캐릭터·맵), 픽(차지한 캐릭터), Ready 여부, 방장의 맵 선택은 **모두에게 실시간 공개**(LoL 방식). 이 단계에
    비공개 정보는 없다.

### States and Transitions (상태와 전이)

| 참가자 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Choosing` | 단계 시작 | `Ready`(Ready 누름, 픽 있음), `AutoReady`(20초) |
| `Ready` / `AutoReady` | — | 되돌릴 수 없음 |

| 단계 상태 | 조건 | 다음 |
|---|---|---|
| `Running` | 시작 | `Resolving`(모두 Ready 또는 20초) / `Cancelled`(나감) |
| `Resolving` | 자동 픽·CPU 픽·최종 맵 | `Loading` |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Match Setup & Roster | 결과 = 매치 설정, 온라인 중복 불가(Rule 3 개정) |
| Character & Weapon Archetypes | 사용 가능 캐릭터 목록 |
| Arena & Level | 맵 목록, Random 규칙, 방장 선택 |
| Matchmaking Queue | 단계 시작, 닷지 처리, CPU 채움 |
| Menus & Local Match Lobby | 친선전 방 설정(밴 끄기), 로컬 픽 화면 |
| Ranking | 닷지 벌칙 |
| Network Turn Sync | 서버 진행, 선착순 판정 |

## Formulas (공식)

The ban_pick_capacity formula is defined as:

`남는 캐릭터 = C − 밴 수 − 픽 수 ≥ 0`, 최악 `C − 2N` (N = 참가자 수, 사람 모두 밴)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| C | int32 | 16(Alpha)–40 | data file | 사용 가능 캐릭터 수 |
| N | int32 | 2–8 | Match Setup | 참가자 수 |

**Output Range:** Alpha(16명) 4:4 최악 16 − 16 = 0 — 빠듯하지만 모두 고를 수 있다. **C < 2N이면 그 매치는 캐릭터 밴을 끈다**(픽만, Edge Case). 출시(40명)는 40 − 16 = 24 남음.
**Example:** 출시, 4:4 전원 밴 → 밴 8 + 픽 8 = 16, 24명 남음.

The auto_pick formula is defined as:

`characterId = available[r mod len(available)]`, r = 서버 난수(매치 시드와 별개)

**Output Range:** 남은 캐릭터 중 균등.
**Example:** 남은 28명 중 r mod 28 = 5 → 6번째.

The map_resolution formula is defined as:

`finalMap = (hostChoice ∉ banned ∧ hostChoice ≠ Random ∧ 있음) ? hostChoice : uniform(maps − banned)`

**Output Range:** 맵 20개, 밴 최대 2개 → 최소 18개에서 선택.
**Example:** 방장이 "분화구"를 골랐는데 상대 팀이 "분화구"를 밴 → 남은 18개 중 Random.

## Edge Cases (예외 상황)

- **같은 순간 같은 캐릭터 클릭**: 서버 도착 순서(Rule 6).
- **내가 차지한 캐릭터를 상대가 밴하려 함**: 불가(차지된 캐릭터는 밴 대상 아님).
- **픽 없이 Ready**: 버튼 비활성.
- **캐릭터가 모자람(C < 2N)**: 그 매치는 캐릭터 밴 없이 픽만(F1). 화면에 "이번 매치 캐릭터 밴 없음" 표시. 맵 밴은 유지.
- **방장이 맵을 고른 뒤 상대가 그 맵을 밴**: 최종 맵은 남은 맵에서 Random(Rule 5) — 밴의 전략적 의미.
- **방장이 Ready한 뒤 자기 맵이 밴됨**: 같음 — Random.
- **모두 자동 Ready**: 정상(전원 무작위 픽 가능).
- **친선전 1:1, 밴 끔**: 픽만 20초, 중복 불가.
- **로컬 AI 대전**: 이 단계 없음 — 로비에서 자유롭게 고르고(중복 허용) 바로 시작.

## Dependencies (의존성)

**상위 (Upstream):** Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, Matchmaking Queue.

**하위 (Downstream):** Ranking(닷지 벌칙), Menus(친선전 설정), 로딩 화면.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-12 반영):**
- Match Setup & Roster Rule 3: 온라인 매치는 캐릭터 중복 불가, 로컬 AI 대전만 중복 허용.
- Arena & Level Rules 16–17: 온라인은 맵 밴 후 방장 선택(매칭은 밴 후 Random), Random은 직전 맵 포함.
- Systems Index: 새 시스템 #33 Ban/Pick Phase(Alpha).

**튜토리얼 로컬 스크립트 모드 (Alpha, Tutorial 강좌 F — 2026-12-01 요구):** 서버 없이 기기에서 같은 규칙(20초, 밴 1·픽 1, 맵 밴, 방장 선택, Ready 취소 불가, 자동 Ready)을 돌리고 가상 참가자 3명을 스크립트가 움직이는 연습 모드. 세부는 이 GDD 개정 때.

## Visual/Audio Requirements (시각/청각 요구사항)

- 밴: 초상화에 붉은 X와 금속 잠금 효과음. 픽: 팀색 테두리. Ready: 초상화 고정 연출(되돌릴 수 없다는 느낌의 무거운 소리).
- 마지막 5초: 타이머 빨강, 째깍.

## UI Requirements (UI 요구사항)

- 가운데 캐릭터 격자(40칸, 원형별 필터), 왼쪽 우리 팀·오른쪽 상대 팀 슬롯(픽·Ready 표시), 위쪽 맵 밴·방장 맵 선택 줄, 아래 큰 Ready 버튼(픽 전 비활성, 누르면 "취소 불가" 안내 없이 바로 잠김 — 버튼에 "Ready(취소 불가)" 문구).
- 모바일: 격자 스크롤, 같은 구성.

## Game Feel (게임 감각)

- 20초는 짧다 — 결정의 압박이 매치 전 긴장을 만든다. Ready의 무게(취소 불가)가 그 긴장을 끝맺는다.

## Cross-References (상호 참조)

- `design/gdd/match-setup-roster.md` — Rules 1, 3
- `design/gdd/arena-level.md` — Rules 15–17, F4
- `design/gdd/character-weapon-archetypes.md` — Rules 1, 7

## Acceptance Criteria (인수 기준)

**Rules 2–4**
- **GIVEN** 2:2 온라인, **WHEN** A가 캐릭터 X를 밴, **THEN** 0.5초 안에 모든 클라이언트에서 X가 밴으로 보이고 아무도 고를 수 없다.
- **GIVEN** A가 X를 픽(차지), **THEN** 다른 모든 사람에게 X는 선택 불가; A가 Y로 바꾸면 X가 다시 풀린다.
- **GIVEN** A가 Ready, **THEN** A의 픽·밴 변경 요청은 모두 거부된다(취소 불가).

**Rules 5–7**
- **GIVEN** 방장이 맵 M을 고르고 상대 팀이 M을 밴, **THEN** 최종 맵은 M이 아닌 밴되지 않은 맵 중 하나.
- **GIVEN** 두 사람이 같은 캐릭터를 10 ms 차이로 픽, **THEN** 먼저 도착한 사람만 성공한다.
- **GIVEN** 온라인 매치 설정, **THEN** 같은 `characterId`가 두 슬롯에 없다.

**Rules 8–10**
- **GIVEN** 모두 8초에 Ready, **THEN** 8초에 단계가 끝난다.
- **GIVEN** B가 20초 동안 아무것도 안 함, **THEN** B는 남은 캐릭터 중 무작위로 자동 Ready, 밴 없음.
- **GIVEN** C가 픽만 하고 Ready 안 함, **THEN** 20초에 그 픽으로 자동 Ready.

**Rule 11**
- **GIVEN** 밴픽 중 한 명이 나감, **THEN** 매치 취소, 나머지는 대기열로 돌아간다.

## Open Questions (미해결 질문)

- **CPU 픽 성향** — 무작위(현재) vs 티어별로 팀 조합을 맞춰 고르기.
- **닷지 벌칙 정도** — Ranking GDD.
- **맵 밴 권리** — 팀 대표 한 명(현재) vs 팀원 투표.
