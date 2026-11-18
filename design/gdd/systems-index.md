# Systems Index: VECTOR DUEL

> **Status**: Draft
> **Created**: 2026-11-12
> **Last Updated**: 2026-11-12
> **Source Concept**: design/gdd/game-concept.md (v2.1, design-review APPROVED 2026-11-12)

---

## Overview

VECTOR DUEL은 1:1~4:4 팀 턴제 3D 포격전이다. 기계적 범위는 세 축으로 나뉜다. **(1) 결정론적 전투 코어** — 탄도·바람·회오리·증폭·피해를 엔진과 분리된 순수 C# 고정 스텝 시뮬레이션으로 계산하고, 모든 입력을 "명령"으로 받아 같은 결과를 재현한다(서버 권위 온라인, 리플레이, CPU 조준 계산이 모두 이 위에 선다). **(2) 턴 경제와 판단** — 포트리스식 턴 딜레이(이동 < 주무기 < 보조무기 < 필살기, 명중 할인, 연속 턴), 30초 제한, 다른 참가자 턴의 조준 준비, 피격 시 방어 타이밍 판정이 Pillar 2(빈 턴은 없다)와 Pillar 5(끝까지 모른다)를 만든다. **(3) 읽을 수 있는 정보** — 다중 카메라(탱크·전체·X/Y/Z·자유)와 상황별 HUD가 Pillar 4(읽을 수 있는 변수)를 책임지며, **정보 공개 범위** 규칙이 무엇을 읽을 수 있는지를 정한다(적에게는 모델·포신 방향·현재 체력만, 아군에게는 전부).

**결정론적 시뮬레이션 코어**는 모든 전투 시스템의 병목이다 — 고정 timestep, 시드 RNG(바람 변경 — 1:1 기준 45%, 인원에 따라 조정, CPU 판정), 명령→시뮬레이션→결과 계약을 여기서 정한다. 서버(.NET)와 Web(IL2CPP/wasm)의 float 일치는 보장되지 않으므로 고정소수점 vs 서버 권위(클라이언트는 연출만)는 Technical Setup의 ADR 후보다(TD-PHASE-GATE 2026-11-12).

**캐릭터·무기 아키타입**은 범위의 병목이다 — 출시 40명(무기 120종)을 감당하려면 무기를 "아키타입 + 파라미터" 데이터로, 캐릭터를 "공통 기체 + 파일럿·무기 모듈"로 정의해야 한다. 이 GDD의 성공 기준에 **캐릭터 1명 추가 비용**을 넣고, Vertical Slice 종료 시 실측해 출시 범위를 재판단한다(PR-PHASE-GATE 2026-11-12).

**정보 공개 범위**(2026-11-12 사용자 결정): 나 이외의 **적**(사용자·CPU)에게는 캐릭터 모델(포신은 항상 실제 방향 — 눈으로 대략 읽을 수 있음)과 현재 체력만 공개한다. 포신에는 다른 참가자 턴의 조준 준비도 그대로 반영된다(2026-11-12). 앞으로의 턴 순서는 포트리스처럼 모두에게 공개하되 딜레이 숫자는 비공개(상세: `design/gdd/information-visibility.md`). 각도·방위·파워 수치, 조준 준비, 필살기 게이지, 턴 딜레이 값, 선택 무기는 비공개. **아군**에게는 모두 공개. 영향: 턴 딜레이·HUD의 "다음 턴 예측"은 적의 딜레이 없이 다시 설계해야 하고(적은 "?"), 적 CPU는 공개 정보만 사용하며, 온라인에서는 서버가 수신자별로 필터링한다(클라이언트 숨김이 아님).

온라인 기능(계정·네트워크 동기화·매칭·랭크·리플레이)은 Alpha이지만, 그 계약 — 결정론, 명령 구조, 판정 주체 분리(본인/CPU/원격), "CPU 채움"이 로컬 매치와 같은 로직, 정보 필터링 — 은 MVP GDD에 먼저 넣는다.

---

## Systems Enumeration

| # | System Name | Category | Priority | Status | Design Doc | Depends On |
|---|-------------|----------|----------|--------|------------|------------|
| 1 | Deterministic Simulation Core (inferred) | Core | MVP | Approved | design/gdd/deterministic-simulation-core.md | — |
| 2 | Input | Core | MVP | In Review | design/gdd/input.md | — |
| 3 | Match Setup & Roster (inferred) | Core | MVP | Approved | design/gdd/match-setup-roster.md | — |
| 4 | Information Visibility | Core | MVP | Approved | design/gdd/information-visibility.md | Deterministic Simulation Core, Match Setup & Roster |
| 5 | Ballistics | Gameplay | MVP | Approved | design/gdd/ballistics.md | Deterministic Simulation Core, Destructible Terrain |
| 6 | Field Effects (wind, tornado, amplifier) | Gameplay | MVP | Approved | design/gdd/field-effects.md | Deterministic Simulation Core, Ballistics |
| 7 | Damage, Health & Elimination (inferred) | Gameplay | MVP | Needs Revision | design/gdd/damage-health-elimination.md | Match Setup & Roster, Ballistics |
| 8 | Turn Delay Economy | Gameplay | MVP | In Review | design/gdd/turn-delay-economy.md | Deterministic Simulation Core, Match Setup & Roster, Information Visibility |
| 9 | Character & Weapon Archetypes | Gameplay | MVP | In Review | design/gdd/character-weapon-archetypes.md | Ballistics, Damage, Health & Elimination |
| 10 | Aiming | Gameplay | MVP | In Review | design/gdd/aiming.md | Input, Ballistics, Turn Delay Economy, Information Visibility |
| 11 | Tank Movement | Gameplay | MVP | In Review | design/gdd/tank-movement.md | Input, Match Setup & Roster, Turn Delay Economy, Destructible Terrain |
| 12 | Defense Timing Judgement | Gameplay | MVP | In Review | design/gdd/defense-timing-judgement.md | Input, Ballistics, Damage, Health & Elimination |
| 13 | Special Gauge | Gameplay | MVP | In Review | design/gdd/special-gauge.md | Damage, Health & Elimination, Defense Timing Judgement, Information Visibility |
| 14 | Camera | Core | MVP | In Review | design/gdd/camera.md | Input, Aiming |
| 15 | CPU AI | Gameplay | MVP | In Review | design/gdd/cpu-ai.md | Ballistics, Field Effects, Turn Delay Economy, Character & Weapon Archetypes, Information Visibility |
| 16 | Arena & Level (inferred) | Gameplay | MVP | In Review | design/gdd/arena-level.md | Match Setup & Roster, Field Effects, Destructible Terrain |
| 17 | Contextual HUD | UI | MVP | In Review | design/gdd/contextual-hud.md | Turn Delay Economy, Field Effects, Damage, Health & Elimination, Defense Timing Judgement, Special Gauge, Information Visibility |
| 18 | Hit Feel & VFX (inferred) | Presentation | MVP | In Review | design/gdd/hit-feel-vfx.md | Ballistics, Damage, Health & Elimination, Defense Timing Judgement |
| 19 | Menus & Local Match Lobby (inferred) | UI | MVP | In Review | design/gdd/menus-local-lobby.md | Match Setup & Roster, Character & Weapon Archetypes |
| 20 | Audio | Audio | Vertical Slice | In Review | design/gdd/audio.md | Hit Feel & VFX, Defense Timing Judgement |
| 21 | Tutorial | Meta | Vertical Slice | In Review | design/gdd/tutorial.md | Aiming, Camera, Defense Timing Judgement, Turn Delay Economy |
| 22 | Settings & Accessibility (inferred) | Meta | Vertical Slice | In Review | design/gdd/settings-accessibility.md | Input, Contextual HUD |
| 23 | Account & Authentication | Persistence | Alpha | Not Started | — | — |
| 24 | Network Turn Sync (inferred) | Online | Alpha | Not Started | — | Deterministic Simulation Core, Turn Delay Economy, Defense Timing Judgement, Information Visibility |
| 25 | Rank Tiers | Progression | Alpha | Not Started | — | Account & Authentication |
| 26 | Matchmaking Queue | Online | Alpha | Not Started | — | Account & Authentication, Network Turn Sync, Rank Tiers, CPU AI |
| 27 | Profile & Save (inferred) | Persistence | Alpha | Not Started | — | Account & Authentication |
| 28 | Replay | Meta | Alpha | Not Started | — | Deterministic Simulation Core, Information Visibility |
| 29 | Character Mastery & Stats | Progression | Full Vision | Not Started | — | Profile & Save, Character & Weapon Archetypes |
| 30 | Season Pass, Skins & Payments | Economy | Full Vision | Not Started | — | Account & Authentication, Character & Weapon Archetypes |
| 31 | Analytics & Telemetry (inferred) | Meta | Full Vision | Not Started | — | Account & Authentication |
| 32 | Destructible Terrain | Core | MVP | In Review | design/gdd/destructible-terrain.md | Deterministic Simulation Core, Match Setup & Roster |
| 33 | Ban/Pick Phase (밴픽, added 2026-11-12) | Online | Alpha | In Review | design/gdd/ban-pick-phase.md | Match Setup & Roster, Character & Weapon Archetypes, Arena & Level, Matchmaking Queue |
| 34 | Items (아이템 — 효과·로컬 MVP / 골드·상점 Alpha, 2026-11-12) | Gameplay | MVP | In Review | design/gdd/items.md | Turn Delay Economy, Damage, Health & Elimination, Character & Weapon Archetypes |
| 35 | Practice Range / Practice Mode (사격장·연습 모드, added 2026-11-12; rules split out 2026-11-16) | Meta | MVP | Approved | design/gdd/practice-mode.md (UI: menus-local-lobby.md Rules 14–18) | Deterministic Simulation Core, Match Setup & Roster, Ballistics, Field Effects |

---

## Categories

| Category | Description | Typical Systems |
|----------|-------------|-----------------|
| **Core** | Foundation systems everything depends on | Simulation core, input, match setup, information visibility, camera |
| **Gameplay** | The systems that make the game fun | Ballistics, field effects, turn delay, damage, characters, aiming, movement, defense, gauge, CPU AI, arena |
| **Progression** | How the player grows over time | Rank tiers, character mastery |
| **Economy** | Resource creation and consumption | Season pass, cosmetic skins, payments (no power for sale) |
| **Persistence** | Save state and continuity | Account, profile & save |
| **UI** | Player-facing information displays | Contextual HUD, menus & lobby |
| **Audio** | Sound and music systems | SFX, judgement sounds, arena music |
| **Presentation** (custom) | Feel and visual feedback | Hit stop, shake, slow motion, judgement FX, trajectory rendering |
| **Online** (custom) | Networked play | Network turn sync, matchmaking queue |
| **Meta** | Systems outside the core game loop | Tutorial, settings & accessibility, replay, analytics |

---

## Priority Tiers

| Tier | Definition | Target Milestone | Design Urgency |
|------|------------|------------------|----------------|
| **MVP** | Required for the core loop to function. Without these, you can't test "is this fun?" | First playable (local 1:1–4:4 vs CPU) | Design FIRST |
| **Vertical Slice** | Required for one complete, polished area. Demonstrates the full experience. | Vertical slice / external playtest | Design SECOND |
| **Alpha** | All features present in rough form. Complete mechanical scope, placeholder content OK. | Alpha (web release candidate, online 4:4) | Design THIRD |
| **Full Vision** | Polish, edge cases, nice-to-haves, and content-complete features. | Release (40 characters, rank, pass, PC) | Design as needed |

`PR-SCOPE skipped — Lean mode.` `TD-SYSTEM-BOUNDARY skipped — Lean mode.` `CD-SYSTEMS skipped — Lean mode.`

---

## Dependency Map

### Foundation Layer (no dependencies)

1. Deterministic Simulation Core — every combat rule runs on it; replay, server authority and CPU solving reuse it.
2. Input — keyboard/mouse, touch gestures (pinch zoom, three-finger rotate), D-pad, mobile landscape lock.
3. Match Setup & Roster — player count/teams, HP = 5000 ÷ N, damage scale = 20 ÷ N, round limit = ceil((50 + 10 × (N − 2)) ÷ N), spawn layout.
4. Account & Authentication — no in-game dependency (Alpha).

### Core Layer (depends on foundation)

1. Information Visibility — depends on: Deterministic Simulation Core, Match Setup & Roster
2. Ballistics — depends on: Deterministic Simulation Core, Destructible Terrain (height query)
6. Destructible Terrain — depends on: Deterministic Simulation Core, Match Setup & Roster
3. Field Effects — depends on: Deterministic Simulation Core, Ballistics
4. Damage, Health & Elimination — depends on: Match Setup & Roster, Ballistics
5. Turn Delay Economy — depends on: Deterministic Simulation Core, Match Setup & Roster, Information Visibility

### Feature Layer (depends on core)

1. Character & Weapon Archetypes — depends on: Ballistics, Damage, Health & Elimination
2. Aiming — depends on: Input, Ballistics, Turn Delay Economy, Information Visibility
3. Tank Movement — depends on: Input, Match Setup & Roster, Turn Delay Economy
4. Defense Timing Judgement — depends on: Input, Ballistics, Damage, Health & Elimination
5. Special Gauge — depends on: Damage, Health & Elimination, Defense Timing Judgement, Information Visibility
6. Camera — depends on: Input, Aiming
7. CPU AI — depends on: Ballistics, Field Effects, Turn Delay Economy, Character & Weapon Archetypes, Information Visibility
8. Arena & Level — depends on: Match Setup & Roster, Field Effects
9. Network Turn Sync — depends on: Deterministic Simulation Core, Turn Delay Economy, Defense Timing Judgement, Information Visibility (Alpha)
10. Rank Tiers, Profile & Save — depend on: Account & Authentication (Alpha)

### Presentation Layer (depends on features)

1. Contextual HUD — depends on: Turn Delay Economy, Field Effects, Damage, Defense Timing Judgement, Special Gauge, Information Visibility
2. Hit Feel & VFX — depends on: Ballistics, Damage, Defense Timing Judgement
3. Menus & Local Match Lobby — depends on: Match Setup & Roster, Character & Weapon Archetypes
4. Audio — depends on: Hit Feel & VFX, Defense Timing Judgement

### Polish Layer (depends on everything)

1. Tutorial — depends on: Aiming, Camera, Defense Timing Judgement, Turn Delay Economy
2. Settings & Accessibility — depends on: Input, Contextual HUD
3. Matchmaking Queue — depends on: Account, Network Turn Sync, Rank Tiers, CPU AI
4. Replay — depends on: Deterministic Simulation Core, Information Visibility
5. Character Mastery & Stats, Season Pass & Payments, Analytics — depend on: Account / Profile, Character & Weapon Archetypes

**Bottlenecks:** Deterministic Simulation Core (≈ every combat system), Ballistics, Turn Delay Economy, Information Visibility (Aiming, Turn Delay, Gauge, CPU AI, HUD, Network, Replay).

---

## Recommended Design Order

| Order | System | Priority | Layer | Agent(s) | Est. Effort |
|-------|--------|----------|-------|----------|-------------|
| 1 | Deterministic Simulation Core | MVP | Foundation | systems-designer, technical-director | M |
| 2 | Match Setup & Roster | MVP | Foundation | game-designer, systems-designer | S |
| 3 | Information Visibility | MVP | Core | game-designer, network-programmer | S |
| 4 | Ballistics | MVP | Core | systems-designer, gameplay-programmer | M |
| 5 | Destructible Terrain | MVP | Core | systems-designer, technical-artist, level-designer | L |
| 6 | Field Effects | MVP | Core | systems-designer, level-designer | M |
| 7 | Damage, Health & Elimination | MVP | Core | systems-designer | S |
| 8 | Turn Delay Economy | MVP | Core | game-designer, systems-designer | M |
| 9 | Character & Weapon Archetypes | MVP | Feature | game-designer, systems-designer, art-director | L |
| 10 | Aiming | MVP | Feature | game-designer, ux-designer | M |
| 11 | Tank Movement | MVP | Feature | game-designer | S |
| 12 | Defense Timing Judgement | MVP | Feature | game-designer, network-programmer | M |
| 13 | Special Gauge | MVP | Feature | systems-designer | S |
| 14 | Input | MVP | Foundation | ux-designer, unity-specialist | S |
| 15 | Camera | MVP | Feature | gameplay-programmer, ux-designer | M |
| 16 | CPU AI | MVP | Feature | ai-programmer | M |
| 17 | Arena & Level | MVP | Feature | level-designer | M |
| 18 | Contextual HUD | MVP | Presentation | ux-designer, ui-programmer | M |
| 19 | Hit Feel & VFX | MVP | Presentation | gameplay-programmer, art-director | S |
| 20 | Menus & Local Match Lobby | MVP | Presentation | ux-designer | S |
| 21 | Audio | Vertical Slice | Presentation | audio-director | S |
| 22 | Tutorial | Vertical Slice | Polish | game-designer, ux-designer | S |
| 23 | Settings & Accessibility | Vertical Slice | Polish | ux-designer | S |
| 24 | Account & Authentication | Alpha | Foundation | network-programmer, security-engineer | M |
| 25 | Network Turn Sync | Alpha | Feature | network-programmer, technical-director | L |
| 26 | Rank Tiers | Alpha | Feature | game-designer, economy-designer | S |
| 27 | Profile & Save | Alpha | Feature | network-programmer | S |
| 28 | Matchmaking Queue | Alpha | Polish | network-programmer, game-designer | M |
| 29 | Replay | Alpha | Polish | gameplay-programmer | S |
| 30 | Character Mastery & Stats | Full Vision | Polish | game-designer | S |
| 31 | Season Pass, Skins & Payments | Full Vision | Polish | economy-designer | M |
| 32 | Analytics & Telemetry | Full Vision | Polish | analytics-engineer | S |

Input is a Foundation system but is designed 13th: Aiming, Movement and Defense define what it must capture; it has no design dependency of its own.

---

## Circular Dependencies

- None found.
- Damage, Health & Elimination ↔ Defense Timing Judgement: damage to a locally-judged target waits for the judgement result before it is applied. Resolved by a contract owned by Damage ("pending hit until judgement resolved or window closed"), not by mutual dependency.

---

## High-Risk Systems

| System | Risk Type | Risk Description | Mitigation |
|--------|-----------|-----------------|------------|
| Deterministic Simulation Core | Technical | Float results may differ between server (.NET) and Web (IL2CPP/wasm) | ADR in Technical Setup: fixed-point vs server-authoritative; determinism test suite from day one |
| Character & Weapon Archetypes | Scope | 40 characters × 3 weapons at launch, solo developer, unproven 3D pipeline (Craft tools; no human-pilot modeller) | Data-driven archetypes, modular chassis + pilot/weapon parts; per-character add cost as acceptance criterion; re-decide scope at Vertical Slice end |
| Defense Timing Judgement | Technical | ±70/±160 ms windows are narrower than network RTT; remote judgement can be spoofed | Server-announced impact time, client timestamp, server-side tolerance validation (Network Turn Sync) |
| Information Visibility | Technical / Design | Hidden values leak if only hidden client-side; enemy turn-order preview impossible without enemy delays | Server filters per recipient; Turn Delay/HUD redesign preview with "?" for enemies; enemy CPU reads only public state |
| Turn Delay Economy | Design | 4:4 has long stretches of other players' turns (Pillar 2) | Pre-aim during others' turns; validate engagement at Vertical Slice |
| Field Effects | Design | Tornado sends shells too far (prototype); wind + tornado + amplifier can read as luck | Tuning knobs for exit height/speed; spike before GDD approval |
| Camera / Input | Technical / UX | Mobile browser gesture conflicts, landscape lock limits, UI overload (prototype) | Contextual HUD, early mobile-web spike |
| Network Turn Sync | Technical | First online game; 8-player authoritative turn state | Command-based core from MVP; dedicated ADRs in Technical Setup |
| Destructible Terrain | Technical / Scope | 3D destructible heightmap (user decision 2026-11-12): state grows from ~0.5 KB to tens of KB, mesh rebuild cost on Web, CPU solver must test terrain, tank falling + fall damage | Integer-mm heights, craters applied deterministically from impact records (send impacts, not terrain), chunked mesh rebuild, spike before GDD approval |

---

## Progress Tracker

| Metric | Count |
|--------|-------|
| Total systems identified | 32 |
| Design docs started | 4 |
| Design docs reviewed | 0 |
| Design docs approved | 0 |
| MVP systems designed | 0/20 |
| Vertical Slice systems designed | 0/3 |

---

## Next Steps

- [x] Review and approve this systems enumeration (2026-11-12, information visibility added)
- [ ] Design MVP-tier systems first (use `/design-system [system-name]`)
- [ ] Run `/design-review` on each completed GDD
- [ ] Run `/gate-check technical-setup` when MVP systems are designed
- [ ] Validate the highest-risk systems with `/vertical-slice` before committing to Production

> **Note (2026-11-12):** Hit Feel & VFX must follow Defense Timing Judgement Rule 10 — no slow motion or hit stop before a device's judged impact.
