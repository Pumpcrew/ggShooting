# Information Visibility

> **Status**: In Review
> **Author**: user + Claude
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 1 (Skill Decides), Pillar 4 (Readable Chaos)

## Summary

Information Visibility decides who may know what during a match. An enemy — human or CPU —
sees your tank model, where it stands, which way its barrel points, and your current HP; it
never sees your power, weapon choice, special gauge or turn delay. Your own team sees
everything. The upcoming turn order is shown to everyone, Fortress-style, without the delay
numbers behind it.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Match Setup & Roster`

## Overview

VECTOR DUEL's mind game (concept: "예상했던 전략이 정확하게 통했을 때", "상대가 무기력함을
느낄 때") needs hidden information: if an enemy could read your exact power and gauge, there
would be no bluff and no surprise special. This system classifies every piece of match data
as **Public** (everyone), **Team** (your team, including you), or **Authority-only** (the
server, or the local device in an offline match), and makes every consumer — network
messages, the HUD, enemy CPU AI — read through one per-recipient projection,
`ViewFor(recipient)`, defined by the Deterministic Simulation Core. Enforcement is by **not
sending** hidden data, never by merely hiding it on screen. Two user decisions shape it
(2026-11-12): the barrel always shows its real direction, including pre-aim during other
players' turns, so an attentive enemy can roughly read your angle and azimuth by eye; and
the upcoming turn order is public while the delay values that produce it are not.

## Detailed Design

### Core Rules

1. **Three classes.** Every field of `MatchState`, every turn event and every presentation
   sync message carries one class: **Public**, **Team**, **Self** (that participant only — added 2026-11-12 by Turn Delay Economy), or **Authority-only**. A field with
   no class assigned is treated as Authority-only (closed by default).
2. **Recipients.** A recipient is a participant (human or CPU). `ViewFor(p)` contains all
   Public data, the Team data of `p`'s team, the Self data of `p` only, and nothing else. Eliminated participants keep
   their team's view until the match ends.
3. **Classification table** (authoritative list; new data must be added here before use):

   | Data | Class |
   |---|---|
   | Participant index, team, display name, controller kind (player/CPU), characterId, model | Public |
   | Position, alive/eliminated, current HP, max HP | Public |
   | **Barrel orientation (angle + azimuth) — live, including pre-aim** | Public |
   | Current actor, turn counter, turn limit, current turn timer | Public |
   | **Upcoming turn order** (ordered list of participant indices) | Public |
   | "Consecutive turn" announcement | Public |
   | Wind level and direction, tornado and amplifier geometry and spin, telegraphed next field change (ghost position, move/vanish/appear) | Public |
   | Field countdowns (`turnsLeft`) | Authority-only (reveal future field changes) |
   | After a `Fire`: weapon slot used, projectiles, full flight timeline, impacts | Public |
   | Damage dealt per hit, defense judgement grade of each judged target | Public |
   | Power value, numeric angle/azimuth readouts, trajectory preview line | Team |
   | Pre-aim values (angle, azimuth, weapon — power is charged on one's own turn, Aiming 2026-11-12) | Team |
   | Selected weapon before firing | Team |
   | Special gauge value | Team |
   | Turn delay values, turn cost, hit-discount results (no breakdown is ever shown — turn-delay-economy.md Rules 11–15) | Self |
   | Delay cost table (only the participant's own character, online) | Self |
   | Remaining move budget | Team |
   | Item loadout and remaining item count (Items, 2026-11-12) | Team |
   | Item used (name, effect) and active defensive item effects (shield, anchor) | Public |
   | `cpuTier`, CPU intent/target | Team |
   | RNG stream states, match seed (until match end) | Authority-only |
4. **Barrel orientation is presentation sync, not match state.** The owner's client
   broadcasts its tank's barrel orientation whenever it changes — during its own turn and
   while pre-aiming in other participants' turns — quantized and rate-limited (Formulas).
   It is not a command, is not in `MatchState`, and is not hashed. The authoritative launch
   orientation is the one in the `Fire` command. Power is never part of this message.
5. **Upcoming turn order.** After every `Finalize` the authority computes the full order of
   alive participants by the next-actor rule of Turn Delay Economy (lowest delay, then
   earliest `lastActedTurn`, then lowest index) and publishes it as a list of indices. The
   delay values themselves stay Team. Viewers can infer *relative* order of delays but not
   their size.
6. **Enforcement.** Online: the server builds every outgoing message from
   `ViewFor(recipient)`; a client never receives an enemy's Team data or any Authority-only
   data. Team data travels on a per-team channel. Local (offline) matches: one device holds
   the full state; the HUD and every enemy CPU must still read only `ViewFor` (the local
   player's view for the HUD, each CPU's own view for that CPU).
7. **CPU fairness.** An enemy CPU's decisions may use only its `ViewFor` — which includes
   public barrel orientation and positions, but not power, gauge or delay. An allied CPU uses
   its team view, the same as an allied human.
8. **Self-revealing actions are fine.** Firing reveals the weapon slot and, through the
   flight, the exact launch vector; firing the special reveals that the gauge was full;
   current HP reveals the damage taken and therefore the judgement grade. These are Public
   by Rule 3 because they are already visible.
9. **Match end.** When the match reaches `Ended`, everything becomes Public for the result
   screen and the replay, including the seed — **except turn delay values, costs and
   hit-discount results, which stay Self even after the match** (Turn Delay Economy Rules
   11–15: the formula stays internal; revised 2026-11-12).
10. **One human per device.** A device shows exactly one human participant's view; local
    hot-seat play (two humans on one screen) is not supported because Team data could not be
    kept from the other human.

### States and Transitions

| State | Visibility |
|---|---|
| Match `Setup`/`AwaitingCommand`/`Resolving`/`AwaitingDefense`/`Finalizing` | Rules 1–8 apply |
| Match `Ended` | Rule 9: everything Public |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | owns `ViewFor`; this GDD supplies its filter (Rule 3); seed and RNG stay Authority-only |
| Match Setup & Roster | public roster fields (its Rule 12) are the first rows of Rule 3 |
| Turn Delay Economy | owns the next-actor rule used for the public order; its delay values are Team |
| Aiming | pre-aim values are Team; barrel orientation is Public (Rule 4) |
| Special Gauge | gauge value is Team |
| CPU AI | enemy CPUs read only `ViewFor(cpu)` (Rule 7) |
| Contextual HUD | shows the local player's view only; enemy hidden values appear as "?" |
| Network Turn Sync (Alpha) | builds messages from `ViewFor`; per-team channel; barrel sync messages |
| Replay (Alpha) | full information (Rule 9) |

## Formulas

The barrel_sync_quantize formula is defined as:

`q_deg = round(value_deg / BARREL_SYNC_QUANTUM_DEG) × BARREL_SYNC_QUANTUM_DEG`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| value_deg | float32 | angle 0–89, azimuth −180–180 | calculated | Current barrel angle or azimuth on the owner's client |
| BARREL_SYNC_QUANTUM_DEG | float32 | 0.1 | data file | Broadcast resolution; fine enough that the barrel looks continuous |
| q_deg | float32 | same as input | calculated | Value sent in the sync message |

**Output Range:** same range as the input, in 0.1° steps.
**Example:** azimuth 12.347° → 12.3°; angle 44.96° → 45.0°.

The barrel_sync_rate formula is defined as:

`send when (|Δangle| ≥ BARREL_SYNC_QUANTUM_DEG or |Δazimuth| ≥ BARREL_SYNC_QUANTUM_DEG) and (t − t_last_send) ≥ 1 / BARREL_SYNC_MAX_HZ`; always send once when changes stop

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| BARREL_SYNC_MAX_HZ | int32 | 10 | data file | Maximum sync messages per second per tank |
| t, t_last_send | double (s) | ≥ 0 | calculated | Client clock; presentation only |
| Δangle, Δazimuth | float32 | — | calculated | Change since last sent value |

**Output Range:** 0–10 messages/s per tank; 8 tanks × 10 = at most 80 small messages/s per match. Receivers interpolate between received values over 100 ms.
**Example:** a player sweeping azimuth continuously for 2 s sends 20 messages; holding still sends 0 after the final one.

The public_turn_order formula is defined as:

`order = sort(alive participants, by (delay ascending, lastActedTurn ascending, index ascending))`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| delay | int32 | ≥ 0 | calculated (Turn Delay Economy, Team class) | Accumulated delay |
| lastActedTurn | int32 | ≥ 0 | calculated | Turn the participant last acted |
| index | int32 | 0–7 | calculated (Match Setup) | Tie-break |
| order | int32[] | length = alive count | calculated | Published list of indices (Public) |

**Output Range:** a permutation of alive participants; `order[0]` is the next actor. Only the list is published, never the keys.
**Example:** delays A0 = 40, B0 = 12, A1 = 12 (A1 acted earlier) → order = [A1, B0, A0].

## Edge Cases

- **If a client sends a barrel sync for a tank it does not own**: the server drops it.
- **If a client's barrel sync arrives after that tank has fired**: dropped; the launch orientation of the `Fire` command is authoritative and the barrel snaps to it.
- **If an enemy reads a pre-aimed barrel and the wind then changes at turn end**: allowed — the barrel shows what the player chose; it promises nothing about the shot.
- **If two participants tie on delay and `lastActedTurn`**: the public order uses index (same rule as the next-actor choice), so the published order always matches who actually acts next.
- **If a CPU is on the local player's team in an offline match**: the HUD may show that CPU's Team data (allies see everything); an enemy CPU's Team data is never shown.
- **If a 1:1 match**: the Team channel contains only yourself; the rules still apply.
- **If the match ends by turn limit or elimination**: all data, including the seed, is revealed (Rule 9); the replay shows every hidden value.
- **If a network message type is added without a class**: it is treated as Authority-only (Rule 1) and a build-time check fails until it is classified.

## Dependencies

**Upstream:**
- Deterministic Simulation Core — `ViewFor` hook, `MatchState` fields to classify, seed/RNG.
- Match Setup & Roster — participant identity and public roster fields.

**Downstream:**
- Turn Delay Economy — delay values Team; next-actor rule produces the public order.
- Aiming — pre-aim Team, barrel sync Public.
- Special Gauge — gauge Team.
- CPU AI — enemy CPUs use public view only.
- Contextual HUD — local view only; "?" for hidden enemy values.
- Network Turn Sync, Replay (Alpha).

**Change this GDD requires in the Deterministic Simulation Core:** barrel orientation (including pre-aim) is a Public presentation-sync message outside `MatchState` (its Rules 4 and 11); the match seed is Authority-only until `Ended`.

## Visual/Audio Requirements

- An enemy barrel moves smoothly (interpolated sync) and never shows numbers.
- Hidden enemy values that the HUD layout reserves space for are shown as "?" rather than omitted, so players learn that the information exists but is hidden.

## UI Requirements

- Turn order strip: everyone's upcoming order (Public), with your team's delay values next to your team's entries only.
- Your own and allies' gauge/delay/weapon visible; enemies' as "?".

## Cross-References

- `design/gdd/systems-index.md` — visibility decision (2026-11-12)
- `design/gdd/deterministic-simulation-core.md` — Rules 4, 9, 11 (`ViewFor`, RNG, pre-aim)
- `design/gdd/match-setup-roster.md` — Rule 12 (public roster)

## Acceptance Criteria

**Rules 1–3 — Classification**
- **GIVEN** the list of `MatchState` fields and network message types, **WHEN** the build-time classification check runs, **THEN** every field and message has exactly one class, and the build fails if any is unclassified.
- **GIVEN** `ViewFor(team A participant)` in a 2:2 match, **WHEN** inspected, **THEN** for each team B participant it contains index, team, name, controller kind, characterId, position, alive, HP, max HP and barrel orientation, and contains none of power, pre-aim values, selected weapon, gauge, delay, move budget, cpuTier; for its ally it contains all of them.
- **GIVEN** any `ViewFor`, **WHEN** inspected, **THEN** it contains no RNG stream state and no match seed while the match is not `Ended`.

**Rule 4 — Barrel sync (formulas barrel_sync_quantize, barrel_sync_rate)**
- **GIVEN** a player pre-aiming during an enemy's turn, **WHEN** they change azimuth from 0° to 30°, **THEN** enemy clients show the barrel at 30.0° ± 0.1° within 200 ms, and the messages received contain no power or weapon field.
- **GIVEN** a continuous 2-second azimuth sweep, **WHEN** messages are counted, **THEN** at most 21 were sent; **GIVEN** no change for 2 s, **THEN** 0 were sent after the final one.
- **GIVEN** barrel sync messages during a turn, **WHEN** the turn finalizes, **THEN** the state hash equals that of the same match with no sync messages.
- **GIVEN** a barrel sync from client X for a tank X does not own, **WHEN** it reaches the server, **THEN** it is dropped and not forwarded.

**Rule 5 — Public turn order (formula public_turn_order)**
- **GIVEN** delays A0 = 40, B0 = 12, A1 = 12 with A1 having acted earlier, **WHEN** order is published, **THEN** it is [A1, B0, A0], and the next actor chosen by the core is A1.
- **GIVEN** any published order message, **WHEN** inspected by an enemy client, **THEN** it contains only participant indices, no delay values.

**Rule 6 — Enforcement**
- **GIVEN** a packet capture of an enemy client during a full 4:4 online match, **WHEN** searched for the other team's gauge, delay, power, pre-aim, weapon selection or move budget, **THEN** none appears before the match ends.
- **GIVEN** an offline match, **WHEN** the HUD renders, **THEN** every value it shows for an enemy comes from the local player's `ViewFor` (enemy gauge/delay shown as "?").

**Rule 7 — CPU fairness**
- **GIVEN** an enemy CPU and a human whose hidden power and gauge differ between two runs (all public data equal), **WHEN** the CPU decides, **THEN** its command is identical over 100 runs.

**Rule 8 — Self-revealing actions**
- **GIVEN** a `Fire` with the special weapon, **WHEN** the turn resolves, **THEN** every client receives the weapon slot and the flight timeline.

**Rule 9 — Match end**
- **GIVEN** a match reaching `Ended`, **WHEN** the result screen and replay load, **THEN** all values including the seed are available to every participant.

**Rule 10 — One human per device**
- **GIVEN** the local match lobby, **WHEN** a second slot is set to a local human, **THEN** the lobby does not allow it.

## Open Questions

- **Fortress delay display** — interpreted as "order public, delay numbers hidden" (2026-11-12). Confirm with the user if Fortress also showed delay numbers; if so, delay moves to Public and this GDD's Rule 3 changes.
- **Visual readability of the barrel** — the barrel reveals angle/azimuth to a careful enemy; Vertical Slice playtest checks whether this feels like a fair read or a giveaway.
- **Team channel in Online** — transport and ordering → Network Turn Sync.
