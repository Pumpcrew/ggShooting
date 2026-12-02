# 밴픽 단계 (Ban/Pick Phase)

> **상태 (Status)**: Approved (2026-12-02 — first review NEEDS REVISION; reduced-scope rounds 1 PASS ×3 / FAIL ×1, 2 PASS — all four PASS)
> **작성 (Author)**: user + Claude (network-programmer, ux-designer, systems-designer, qa-lead review)
> **최종 수정 (Last Updated)**: 2026-12-02
> **최종 검증 (Last Verified)**: 2026-12-02
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)
> **의존 문서 상태**: Network Turn Sync, Matchmaking Queue, Ranking, Account GDD는 아직 없다 — 그쪽에 기대는 규칙은 **PROVISIONAL**로 표시한다.

## Summary (요약)

온라인 매치가 시작되기 전, 모든 참가자가 **20초 동안 동시에** 캐릭터를 밴하고 고르며, 각 팀은 맵 하나를
밴하고 방장은 남은 맵 중 하나(또는 Random)를 고른다(사용자 결정 2026-11-12). **Ready는 0.5초 길게 눌러 확정하고 취소할 수
없으며**, 20초가 지나면 그때 상태 그대로 자동 Ready 처리한다. 한 매치에서 **같은 캐릭터는 한 명만** 쓸 수 있다.
규칙은 서버와 기기(튜토리얼 강좌 F)가 함께 쓰는 순수 상태 기계(F0)로 정의한다.

> **빠른 참조** — 계층: `Online / Meta` · 우선순위: `Alpha` · 핵심 의존: `Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, Matchmaking Queue(PROVISIONAL)`

## Overview (개요)

캐릭터 40명·맵 20개가 있으면 "무엇을 고르느냐"부터 승부가 시작된다. 롤(LoL)의 밴픽처럼 상대가 잘하는
캐릭터나 맵을 빼고, 팀 조합을 맞추는 단계를 둔다. 턴제 포격 게임의 템포에 맞춰 순서대로 돌아가는
긴 밴픽 대신 **20초 동시 진행**으로 짧게 끝낸다. 결과물은 평범한 매치 설정(캐릭터 목록, `arenaId`)이며,
이후는 Match Setup & Roster가 처리한다. 밴픽은 `MatchState` 밖에서 권위(서버)가 진행한다.

## Player Fantasy (플레이어 판타지)

"상대가 아끼는 캐릭터를 빼고, 우리 팀 조합을 맞추고, 무거운 Ready를 누른다." 20초의 판단이 매치의 첫 수다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**적용 모드 (사용자 결정)**

1. **온라인 전부:** 랭크, 일반 매칭, 친선전. 친선전은 방장이 방 설정에서 **캐릭터 밴을 끌 수 있다**(그때는 픽만, 중복 불가는 유지; 맵 밴은 그대로 —
   방 설정 화면은 Matchmaking/친선전 방 GDD 소유, PROVISIONAL). **로컬 AI 대전은 이 단계가 없다** — 로비에서 픽만, 중복 허용(Match Setup Rule 3).
   튜토리얼 강좌 F는 기기에서 같은 규칙을 돌린다(Rule 14).

**참가자 순서 (index 대신 슬롯 순서)**

1a. 밴픽 시점에는 참가자 index가 아직 없다(index는 `Setup`에서 정해짐 — Match Setup Rules 4–5). 이 단계의 순서는 **팀 슬롯 순서**다: 팀 A의 슬롯 0, 1, … 다음 팀 B.
    **팀 대표** = 그 팀에서 슬롯 순서가 가장 앞인 **사람** 참가자. 슬롯 순서는 매칭이 정한다(Matchmaking, PROVISIONAL); 친선전은 방 슬롯 순서.

**진행**

2. **한 화면, 20초, 동시 진행.** 매칭이 끝나면(또는 방장이 시작을 누르면) 모든 참가자가 밴픽 화면에 들어가고
   `PHASE_SECONDS` = 20초 타이머가 시작된다. 모두 동시에 행동한다.
2a. **시계와 권위.** 마감은 권위의 단조 시계로 `deadlineMs = startMs + PHASE_SECONDS × 1000`이다. 판정은 **권위가 요청을 받은 시각**으로 하고,
    받은 시각 ≥ `deadlineMs`이면 `PhaseOver`로 거부한다(유예 없음). 단계 시작·재동기화 메시지에 `remainingMs`를 싣고, 클라이언트는 그 값에서 RTT/2를 빼
    표시한다(표시는 참고 — 권위가 최종). 요청은 권위의 **한 줄 직렬 큐**에서 받은 순서대로 처리한다("동시"는 없다).
3. **참가자마다 할 일 (요청은 F0의 메시지):**
   - **캐릭터 밴 1개**(선택 사항): 권위가 받아들이면 확정, 모두에게 보이고 그 캐릭터는 이 매치에서 아무도 못 쓴다. 밴은 바꿀 수 없다.
     **아직 Ready하지 않은 사람이 차지(픽)만 한 캐릭터도 밴할 수 있다**(사용자 결정 2026-12-02 — 차지해서 밴을 막는 플레이 방지). 그 사람의 픽은 풀리고
     "내 픽이 밴되었어요 — 다시 고르세요" 알림을 받는다. **Ready한 사람의 캐릭터는 밴할 수 없다**(`Locked`).
   - **캐릭터 픽 1개**(필수): 받아들여지면 그 캐릭터를 **차지**한다(다른 사람은 못 고름). Ready 전에는 다른 캐릭터로 바꿀 수 있다(이전 캐릭터는 풀림).
   - **Ready**: 픽이 있어야 한다. **0.5초 길게 눌러 확정**(사용자 결정 2026-12-02 — 진행 링이 차면 요청을 보냄, 중간에 떼면 취소; 키보드는 R 0.5초 유지, Ready 버튼에 포커스가 있으면 Enter 0.5초 유지 — UI 요구사항).
     **확정하면 취소할 수 없다**. Ready 후에는 그 사람의 밴·픽이 잠긴다. 밴을 안 했으면 밴 권리는 사라진다 — 그래서 밴할 수 있는데 안 했으면 버튼 문구가 "Ready(밴 없음)"(밴이 꺼졌거나 상한에 도달했으면 그냥 "Ready"),
     팀 대표가 맵 밴을 안 했으면 "Ready(밴·맵 밴 없음)"으로 바뀐다.
   - 화면은 요청을 보낸 뒤 권위의 응답을 받을 때까지 그 칸을 **대기 중**(점선 테두리)으로 보이고, 받아들여지면 확정, 거부되면 되돌리며 거부 사유를 알림(글자 + 짧은 소리)으로 보인다.
4. **팀의 맵 밴 1개:** 각 팀의 **대표**(Rule 1a)가 맵 하나를 밴한다(선택 사항, 받아들여지면 확정, 모두에게 보임). 이미 밴된 맵은 `Banned`로 거부(다른 맵으로 다시 할 수 있음).
   대표가 Ready하면 맵 밴 권리도 끝난다.
5. **맵 선택 (사용자 결정: 밴 후 방장 선택):** 대상 맵 = 사용 가능한 경기장(Arena Rule 16 — `kind = Training` 제외, Arena Rule 9a). 그 수가 3개 미만이면 맵 밴을 건너뛴다(Arena Rule 16).
   - 친선전: **방장**이 언제든 맵 하나 또는 "Random"을 고를 수 있다(밴된 맵은 고를 수 없음). 방장이 Ready하면 잠긴다.
   - 매칭(방장 없음): 맵은 항상 Random.
   - **최종 맵**은 단계가 끝날 때 정한다(F3): 방장이 고른 맵이 그때 밴되어 있지 않으면 그 맵, 아니면(밴되었거나 Random이거나 선택 없음)
     **밴되지 않은 맵 중 균등 Random**(Arena F3 `random_arena`, `IArenaPicker`; 직전 맵도 가능 — 사용자 결정).
6. **선착순.** 같은 캐릭터·맵을 둘이 요청하면 **권위가 먼저 받은 요청**이 이긴다(Rule 2a). 진 쪽은 `AlreadyTaken`/`Banned`를 받고 아무 일도 일어나지 않는다.
7. **중복 불가 (사용자 결정: 매치 전체).** 한 매치에서 한 캐릭터는 한 명만 쓴다(팀이 달라도).

**종료**

8. **일찍 끝남:** 사람 참가자가 모두 Ready하면 바로 끝난다.
9. **시간 종료 (사용자 결정):** `deadlineMs`에 아직 Ready하지 않은 사람은 **지금 상태 그대로 자동 Ready**:
   - 픽한 캐릭터가 있으면 그 캐릭터; 없으면 남은 캐릭터 중 무작위(F2);
   - 밴하지 않았으면 밴 없음; 맵은 Rule 5의 최종 맵 규칙.
10. **CPU 참가자**(매칭 채움): 밴하지 않는다. 단계가 끝난 뒤 팀 슬롯 순서대로 남은 캐릭터 중 무작위로 고른다(F2). 화면의 CPU 슬롯은 "CPU — 마지막에 결정"으로 보인다.
    처리 순서(`Resolving`): (1) 자동 Ready 사람의 픽(슬롯 순서) → (2) CPU 픽(슬롯 순서) → (3) 최종 맵. 뽑은 값과 후보 목록은 권위가 분쟁 대비로 기록한다.
11. **나가기·연결 끊김 (사용자 결정 2026-12-02).**
    - **직접 나가기**(`Leave` 메시지 — 나가기 버튼, 탭을 닫을 때 `pagehide`에서 보내기 시도): 즉시 매치 취소. 웹은 탭 닫기 때 `Leave`가 도착한다는 보장이 없으므로, `Leave` 없이 끊기면 아래 끊김 규칙(5초)을 따른다.
    - **연결 끊김**(소켓이 나가기 표시 없이 끊김, 모바일 앱 전환 포함): **`DISCONNECT_CANCEL_MS` 5초 안에 다시 연결하면** 그대로 이어서 하고(전체 상태 스냅샷으로 재동기화 — F0),
      5초를 넘기면 매치 취소. 끊김 타이머도 F0의 `nowMs`로 판정한다. 마감 때 끊긴 사람이 있으면 `Resolving`은 그 사람이 재연결하거나(→ 진행) 5초 창이 끝날 때까지(→ 취소) 기다린다. 단계가 끝난 뒤(`Resolving`·`Loading`)의 끊김은 Network Turn Sync가 맡는다(PROVISIONAL).
    - 취소되면: 매칭은 나간·끊긴 사람에게 매칭 대기 벌칙(랭크 — Ranking, PROVISIONAL), 나머지는 대기열 앞쪽으로 돌아간다(Matchmaking, PROVISIONAL);
      친선전은 벌칙·대기열 없이 방으로 돌아간다. 방장·팀 대표가 나가거나 끊겨도 같은 규칙(취소)이다.
12. **결과.** 단계가 끝나면 권위가 매치 설정(Match Setup Rule 1)을 만든다: 슬롯별 `characterId`(이 단계), `arenaId`(이 단계), 그리고 이 단계 밖에서 이미 정해진
    `queue`·`guideMode`(Competitive)·`itemsEnabled`·`loadout`(대기열 진입 전 확정 — Items Rule 9)·`cpuTier`(매칭), 시드(권위 생성 — Match Setup Rule 1)·`arenaContentHash`(Arena).
    Match Setup 검증이 실패하면(예: 그 사이 캐릭터 비활성 — `DisabledCharacter`) 단계는 `Cancelled(SetupRejected)`로 끝나고 Rule 11의 취소처럼 처리한다(벌칙 없음).
    성공하면 로딩으로 넘어가고, 로딩 화면에 양 팀 캐릭터와 맵을 공개한다.

**공개 범위**

13. | 정보 | 공개 |
    |---|---|
    | 캐릭터 밴, 픽(차지), Ready 여부, 맵 밴, 방장의 맵 선택, 남은 시간 | **Public**(모두에게 실시간) |
    | 우리 팀 로드아웃·남은 아이템 수 | **Team**(Items Rule 16, Information Visibility) — 적 클라이언트에는 보내지 않는다 |
    | 우리 팀 CPU 티어 | **Team**(Match Setup Rule 12) |
    | 대기 중(아직 받아들여지지 않은) 요청 | 보낸 사람만 |

**튜토리얼 로컬 스크립트 모드 (Alpha, Tutorial 강좌 F)**

14. 기기에서 F0의 같은 상태 기계를 돌린다(서버 없음, 시계·picker 주입, 시드 고정).
    - 구성: 2:2 친선전 모양, **플레이어 = 팀 A 슬롯 0(팀 대표이자 방장)**, 가상 참가자 3명(팀 A 슬롯 1, 팀 B 슬롯 0·1).
    - 가상 참가자 고정 시간표(단계 시작 기준): 3초 팀 B 대표가 맵 하나 밴; 5초 팀 B 슬롯 1이 캐릭터 하나 밴; 6초 플레이어가 **선택(하이라이트)만 하고 아직 픽하지 않은** 캐릭터가 있으면 팀 A 슬롯 1이 그 캐릭터를 먼저 픽
      ("이미 선택됨" 시연 — 없으면 아무것도 하지 않음); 10초 팀 A 슬롯 1 Ready; 12초 팀 B 두 명 픽 후 Ready.
    - 성공: 플레이어가 20초 안에 픽하고 Ready(밴·맵 밴은 해 볼 수 있지만 필수 아님 — Tutorial 강좌 F 표와 같음). 실패: 시간 종료 — 실패 화면에 "실제 대전에서는 시간이 끝나면 지금 상태로 자동 Ready됩니다" 한 줄, "다시 하기".
    - 튜토리얼 안내 패널(Tutorial Rule 4a)이 열려 있는 동안 이 모드의 20초 시계는 멈춘다(로컬이라 가능 — 온라인에는 없음).
    - 소요: 안내 약 10초 + 단계 ≤ 20초 ≈ 30초(Tutorial 안내 문구와 같음).

### States and Transitions (상태와 전이)

| 참가자 상태 | 들어오는 조건 | 나가는 곳 |
|---|---|---|
| `Choosing` | 단계 시작 | `Ready`(Ready 확정, 픽 있음), `AutoReady`(마감), `Choosing`(내 픽이 밴됨 — 다시 고름) |
| `Ready` / `AutoReady` | — | 되돌릴 수 없음 |
| `Disconnected` | 소켓 끊김 | `Choosing`/`Ready`(5초 안 재연결), 단계 `Cancelled(Disconnect)`(5초 초과) |

| 단계 상태 | 조건 | 다음 |
|---|---|---|
| `Running` | 시작 | `Resolving`(사람 모두 Ready 또는 마감) / `Cancelled(Leave / Disconnect)` |
| `Resolving` | 자동 픽 → CPU 픽 → 최종 맵(Rule 10) | `Loading`(설정 검증 통과) / `Cancelled(SetupRejected)` |

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Match Setup & Roster | 결과 = 매치 설정, 온라인 중복 불가(Rule 3), 검증 실패 처리 |
| Character & Weapon Archetypes | 사용 가능(활성) 캐릭터 목록 |
| Arena & Level | 사용 가능 경기장(Training 제외), F3 Random, `IArenaPicker`, 맵 밴 생략 기준 |
| Items / Information Visibility | 로드아웃은 이 단계 전에 확정, Team으로만 전달 |
| Tutorial | 강좌 F 로컬 스크립트 모드(Rule 14) |
| Matchmaking Queue (PROVISIONAL) | 단계 시작, 슬롯 순서, CPU 채움, 취소 뒤 대기열 복귀 |
| Network Turn Sync (PROVISIONAL) | 전송 계층, 재접속 |
| Ranking (PROVISIONAL) | 닷지 벌칙 |
| Menus / 친선전 방 (PROVISIONAL) | 밴 끄기 설정, 방 복귀 |
| Settings / Input / Contextual HUD | 색약 모양, 글자 크기, 키보드 조작, 타이머 표시 |

## Formulas (공식)

### F0 — ban_pick_reducer (규칙의 정본)

`(state, request, nowMs) → (state′, result)` — 순수 함수. 요청: `Ban(char)`, `Pick(char)`, `Ready`, `MapBan(arena)`, `HostMap(arena | Random)`, `Leave`.
모든 요청은 `clientSeq`(보낸 사람별 증가)를 갖고, 이미 처리한 `clientSeq`는 같은 결과를 다시 돌려준다(멱등). 받아들인 변경마다 `phaseRev`가 1 오르고
변경분(델타)이 모두에게(Team 정보는 팀에만) 간다. 재연결은 현재 `phaseRev`의 전체 스냅샷을 받는다.

| 거부 코드 | 조건 |
|---|---|
| `PhaseOver` | 받은 시각 ≥ `deadlineMs` 또는 단계가 `Running`이 아님 |
| `Locked` | 보낸 사람이 이미 Ready; 또는 밴 대상이 Ready한 사람의 캐릭터 |
| `AlreadyTaken` | 픽 대상을 다른 사람이 차지 |
| `Banned` | 대상 캐릭터·맵이 이미 밴됨 |
| `BanUsed` | 이미 밴함(캐릭터 밴 1개, 팀 맵 밴 1개) |
| `BanDisabled` | 밴 꺼짐(친선전 설정, F1) / 맵 밴 생략(경기장 3개 미만) |
| `NotRepresentative` / `NotHost` | 맵 밴은 대표만, 방장 맵 선택은 방장만(매칭은 아무도) |
| `NoPick` | 픽 없이 Ready |
| `Unknown` | 모르는·비활성 캐릭터, 사용할 수 없는 경기장 |

### F1 — ban_capacity

`maxCharBans = max(0, C − N)`; 캐릭터 밴은 받은 순서대로 그 수까지 받고, 넘으면 `BanDisabled`(화면: "이번 매치 캐릭터 밴 마감").

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| C | int32 | 16(Alpha)–40 | Archetypes(활성 캐릭터 수) | 고를 수 있는 캐릭터 |
| N | int32 | 2–8 | 매칭 | 참가자 수(CPU 포함 — 모두 픽해야 함) |
| H | int32 | 1–8 | 매칭 | 사람 수(밴은 사람만, 최대 H개) |

**Output Range:** 남는 캐릭터 ≥ 0이 항상 보장된다(밴 ≤ C − N이므로 N명이 모두 픽할 수 있음). Alpha 16명 4:4(사람 8): 밴 최대 8 → 픽 8 → 0 남음; 활성 15명이면 밴 최대 7.
**Example:** 출시 40명, 4:4 전원 밴 → 밴 8 + 픽 8 = 16, 24명 남음.

### F2 — auto_pick

`characterId = available[picker.Next(len(available))]` — `IBanPickPicker`(실제: 서버 암호학적 난수, 튜토리얼: 기기 난수; 테스트: 시드 PRNG; **modulo 편향 없는 거부 샘플링** — Arena F3와 같은 방식). 매치 시드와 별개.

**Output Range:** 남은 캐릭터 중 균등. 처리 순서는 Rule 10.
**Example:** 남은 28명 → `Next(28)` = 5 → 6번째.

### F3 — map_resolution

`finalMap = (hostChoice가 맵 ∧ hostChoice ∉ banned) ? hostChoice : enabledMaps − banned 중 IArenaPicker로 균등`

**Output Range:** 맵 20개, 밴 최대 2개 → 최소 18개; 사용 가능 3개 + 밴 2 → 1개.
**Example:** 방장이 "분화구"를 골랐는데 상대 팀이 "분화구"를 밴 → 남은 18개 중 Random.

## Edge Cases (예외 상황)

- **같은 캐릭터를 둘이 요청**: 권위가 먼저 받은 쪽(Rule 2a, 6).
- **팀원이 차지해 둔 캐릭터를 상대가 밴**: 가능(그 팀원이 아직 Ready 전이면) — 팀원의 픽이 풀리고 다시 고른다. Ready한 캐릭터는 밴 불가.
- **픽이 밴된 직후 마감**: 그 사람은 픽이 없으므로 무작위 자동 픽(F2).
- **픽 없이 Ready**: 버튼 비활성(요청도 `NoPick`).
- **캐릭터가 모자람**: F1 상한으로 밴 수를 제한(밴 전체를 끄지 않음).
- **방장이 맵을 고른 뒤 상대가 그 맵을 밴 / 방장이 Ready한 뒤 자기 맵이 밴됨**: 최종 맵은 남은 맵에서 Random(F3).
- **두 팀이 같은 맵을 밴**: 두 번째는 `Banned` — 다른 맵을 밴할 수 있다.
- **모두 자동 Ready**: 정상(전원 무작위 픽 가능).
- **친선전 1:1, 밴 끔**: 픽만 20초, 중복 불가, 맵 밴은 그대로.
- **마감 직전(19.99초)에 보낸 Ready가 20.01초에 도착**: `PhaseOver` — 그 사람은 지금 상태로 자동 Ready(결과는 같다; 밴을 보낸 경우엔 밴이 안 됨).
- **모바일 앱 전환 4초 뒤 복귀**: 재동기화하고 계속; 6초 뒤 복귀 → 이미 취소됨.
- **로컬 AI 대전**: 이 단계 없음.

## Dependencies (의존성)

**상위 (Upstream):** Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, Items(로드아웃), Matchmaking Queue(PROVISIONAL).

**하위 (Downstream):** Ranking(닷지 벌칙, PROVISIONAL), 친선전 방(밴 끄기, PROVISIONAL), Tutorial(강좌 F), 로딩 화면.

**이 GDD가 요구하는 다른 문서 변경:**
- (2026-11-12 반영) Match Setup Rule 3 온라인 중복 불가; Arena Rules 16–17 맵 밴 후 방장 선택; Systems Index #33.
- (2026-12-02) Tutorial 강좌 F는 이 GDD Rule 14를 참조(내용 변경 없음).

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `PHASE_SECONDS` | 20 | 15–40 | feel | 결정 압박 |
| `READY_HOLD_MS` | 500 | 300–800 | feel | 오조작 방지 |
| `DISCONNECT_CANCEL_MS` | 5,000 | 3,000–10,000 | gate | 끊김 허용 |
| 마지막 경고 | 5초 | 3–10 | feel | 타이머 강조 시작 |
| 캐릭터 밴 / 팀 맵 밴 수 | 1 / 1 | 0–2 | gate | 밴 깊이 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 밴: 초상화에 **X 표시와 어둡게**(색만으로 구분하지 않음 — Settings Rule 7)와 금속 잠금 효과음. 픽: 팀색 테두리 + 팀 모양(우리 원, 상대 삼각형 — Settings Rule 6).
  내 픽: 굵은 테두리 + "나" 배지. 대기 중: 점선 테두리. Ready: 초상화 고정 연출과 무거운 소리.
- 남은 초 숫자는 항상 보인다; 마지막 5초는 숫자 굵게 + 빨강 + 째깍(소리 없이도 숫자로 보임).

## UI Requirements (UI 요구사항)

- 가운데 캐릭터 격자(원형별 필터 탭), 양쪽 팀 슬롯(픽·Ready·대기 중 표시), 위쪽 맵 밴·방장 맵 선택 줄, 아래 동작 줄: **초상화를 누르면 선택(하이라이트)만**,
  동작 줄의 **[픽]** / **[밴 ✕]**(모양과 위치가 다른 버튼)으로 확정, 큰 **Ready** 버튼(0.5초 길게 — 진행 링, 문구는 Rule 3).
- **휴대폰(`deviceClass` phone, 800 × 360 dp 이상):** 팀 슬롯은 위쪽 얇은 띠로 접고, 격자 칸 48 dp 이상, 격자는 세로 스크롤, 최근에 쓴 캐릭터 3명을 맨 앞에. `textScale` 150%에서 버튼 문구가 잘리지 않는다(줄바꿈).
- **키보드:** 방향키로 격자 이동, Enter = 픽, B = 밴, Tab으로 영역 이동(맵 줄 / 격자 / 동작 줄), **R 0.5초 유지 = Ready**(Ready 버튼에 포커스가 있으면 Enter 0.5초 유지도 Ready). 키 반복(`repeat`) 이벤트는 무시. 포커스 테두리 2 px 이상(Settings Rule 3a).
- 이 단계에는 "턴 시간 넉넉히"가 적용되지 않는다(Settings Rule 11a는 로컬 전용).

## Game Feel (게임 감각)

- 20초는 짧다 — 결정의 압박이 매치 전 긴장을 만든다. 길게 누르는 Ready의 무게가 그 긴장을 끝맺는다.

## Cross-References (상호 참조)

- `design/gdd/match-setup-roster.md` — Rules 1, 3, 4–5, 12
- `design/gdd/arena-level.md` — Rules 9a, 16–17, F3
- `design/gdd/character-weapon-archetypes.md` — Rules 1, 7
- `design/gdd/items.md` — Rules 9, 16; `design/gdd/information-visibility.md`
- `design/gdd/tutorial.md` — 강좌 F, Rule 4a; `design/gdd/cpu-ai.md` — 매칭 채움
- `design/gdd/settings-accessibility.md` — Rules 3a, 6–7, 11a; `design/gdd/input.md`; `design/gdd/contextual-hud.md` — Rule 1d

## Acceptance Criteria (인수 기준)

규칙 AC는 F0 상태 기계에 시계·picker를 주입해 검사한다; 네트워크 AC는 지정한 망 조건에서.

**Rules 2–4, F0**
- **GIVEN** 2:2, A가 캐릭터 X를 밴, **THEN** 받아들여지고 `phaseRev` +1, 모든 클라이언트에 X가 밴으로 보인다(RTT 150 ms·손실 0% 망 시뮬레이션에서 p95 ≤ 0.5초); 이후 X 픽 요청은 `Banned`.
- **GIVEN** A가 X를 차지(Ready 전), **WHEN** 상대 B가 X를 밴, **THEN** 받아들여지고 A의 픽이 풀리며 A에게 "내 픽이 밴되었어요" 알림. **GIVEN** A가 Ready한 뒤, **THEN** B의 X 밴은 `Locked`.
- **GIVEN** A가 Ready, **THEN** A의 밴·픽 요청은 모두 `Locked`.
- **GIVEN** Ready 버튼을 0.4초 누르고 뗌 / 0.5초 유지, **THEN** 요청 없음 / Ready 요청. 밴을 안 한 상태면 버튼 문구 "Ready(밴 없음)".
- **GIVEN** 같은 `clientSeq`의 Pick을 두 번 보냄, **THEN** 한 번만 적용, 두 번째는 같은 결과를 돌려받음.
- **GIVEN** 두 사람이 같은 캐릭터 픽, 권위 수신 시각 주입 t₁ < t₂, **THEN** t₁ 쪽만 성공, t₂ 쪽은 `AlreadyTaken`.

**Rules 5–7, F3**
- **GIVEN** 방장이 맵 M을 고르고 상대 팀이 M을 밴, **THEN** 최종 맵은 M이 아닌 밴되지 않은 맵 중 하나(`IArenaPicker` 시드 고정 시 기준값과 같음).
- **GIVEN** 두 팀이 같은 맵을 밴, **THEN** 두 번째는 `Banned`, 그 팀은 다른 맵을 밴할 수 있다.
- **GIVEN** 사용 가능 경기장 3개 + 밴 2개, **THEN** 남은 1개; 2개면 맵 밴 요청은 `BanDisabled`. 맵 목록에 `Training` 경기장이 없다.
- **GIVEN** 방장이 아무것도 고르지 않음, **THEN** Random과 같다.
- **GIVEN** 온라인 매치 설정, **THEN** 같은 `characterId`가 두 슬롯에 없다.

**Rules 8–12, F1, F2**
- **GIVEN** 주입 시계로 모두 8,000 ms에 Ready, **THEN** 단계가 정확히 8,000 ms에 `Resolving`으로 간다.
- **GIVEN** B가 20초 동안 아무것도 안 함, **THEN** B는 남은 캐릭터 중 무작위로 자동 Ready, 밴 없음. **GIVEN** C가 픽만 하고 Ready 안 함, **THEN** 그 픽으로 자동 Ready.
- **GIVEN** 수신 시각 19,999 ms / 20,000 ms의 Ready, **THEN** 받아들여짐 / `PhaseOver`.
- **GIVEN** 시드 PRNG `IBanPickPicker`, 남은 28명, 28,000번 자동 픽, **THEN** 기준 결과와 같고 χ² 균등성 p ≥ 0.001; 구현은 modulo 편향이 없다.
- **GIVEN** 자동 Ready 사람 2명과 CPU 2명, **THEN** 사람(슬롯 순서) → CPU(슬롯 순서) → 맵 순서로 뽑히고 기록된다.
- **GIVEN** Alpha 활성 16명, 4:4 사람 8명이 모두 밴, **THEN** 8개까지 받아들여지고 모두 픽할 수 있다; 활성 15명이면 8번째 밴은 `BanDisabled`, 마지막 자동 픽 시점에도 남은 캐릭터 ≥ 1.
- **GIVEN** Resolving 중 한 캐릭터가 비활성이 되어 설정 검증 실패, **THEN** `Cancelled(SetupRejected)`, 벌칙 없음.

**Rule 11**
- **GIVEN** 밴픽 중 한 명이 `Leave`를 보냄, **THEN** 즉시 매치 취소, 나머지는 대기열 앞으로(매칭) / 방으로(친선전).
- **GIVEN** 한 명의 소켓이 끊기고 4.9초 뒤 재연결, **THEN** 전체 스냅샷을 받고 이어서 진행; 5.1초면 매치 취소.
- **GIVEN** 18초에 끊김, **THEN** 20초 마감 뒤 `Resolving`이 대기하다가 22.9초 재연결이면 진행(그 사람은 자동 Ready 적용), 23초를 넘기면 취소.

**Rule 13**
- **GIVEN** 적 클라이언트, **THEN** 밴픽 중 받은 메시지에 우리 팀 로드아웃·CPU 티어가 없다.

**Rule 14 — 강좌 F**
- **GIVEN** 강좌 F, 고정 시드, **THEN** 가상 참가자가 시간표대로(3·5·6·10·12초) 움직이고 서버 연결이 없다; 플레이어가 20초 안에 픽·Ready하면 성공, 마감이면 실패 화면과 "다시 하기".
- **GIVEN** 안내 패널이 열림, **THEN** 강좌 F의 20초 시계가 멈춘다.
- **GIVEN** 6초에 플레이어가 캐릭터 X를 하이라이트만 함 / 아무것도 하이라이트 안 함, **THEN** 가상 팀원이 X를 픽하고 플레이어의 X 픽은 `AlreadyTaken` / 가상 팀원은 아무것도 하지 않음.
- **GIVEN** 격자에 포커스, Enter를 1초 누름, **THEN** 픽 1회(반복 무시)이고 Ready가 아니다; R 0.5초 유지 → Ready.
- **GIVEN** 휴대폰 800 × 360 dp, `textScale` 150%, **THEN** 동작 줄과 Ready 버튼이 잘리지 않고 격자가 최소 3줄 보인다.

## Open Questions (미해결 질문)

- **CPU 픽 성향** — 무작위(현재) vs 티어별로 팀 조합을 맞춰 고르기.
- **선호 캐릭터 미리 등록** — 대기열 진입 전 1–3순위를 정해 자동 Ready에 무작위보다 먼저 쓰기(접근성·편의, Alpha 범위 결정).
- **닷지 벌칙 정도** — Ranking GDD.
- **맵 밴 권리** — 팀 대표 한 명(현재) vs 팀원 투표.
- **팀 전용 "고려 중" 표시** — 팀원끼리 의도 공유(정보 공개 범위 변경 필요).
