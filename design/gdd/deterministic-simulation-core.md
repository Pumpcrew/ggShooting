# Deterministic Simulation Core

> **Status**: In Review
> **Author**: user + Claude (systems-designer review on Formulas / Acceptance Criteria)
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 1 (Skill Decides), Pillar 4 (Readable Chaos)

## Summary

The Deterministic Simulation Core is the engine-independent pure C# library that turns
**commands** (move, fire, skip, timeout, defense results) into **match state changes and an
event timeline**, on a fixed 60 Hz tick with a seeded random stream. A fire command is
resolved to its full flight timeline at once; the screen only plays that timeline back.
The server's result is the source of truth; clients run the same code for prediction and
presentation and adopt the server's state when they differ.

> **Quick reference** — Layer: `Foundation` · Priority: `MVP` · Key deps: `None`

## Overview

Every combat rule in VECTOR DUEL — ballistics, wind, tornado, amplifier, satellite laser,
damage, turn delay — runs inside this core and nowhere else. The core owns *how* rules run
(time, randomness, command intake, ordering, state snapshot, hashing), not *what* the rules
are; each rule's numbers live in its own GDD and are executed by the core. Keeping this in a
separate assembly with no `UnityEngine` reference does three things the concept requires:
the same code runs on the server, in the Web/PC client and inside the CPU AI's aim solver;
a match can be replayed from its seed and command log alone; and an engine swap stays
possible. For the player this system is invisible — its job is that a shot that looked
right on screen lands exactly where the rules say, every time (Pillar 1), and that every
variable that will affect a shot is fixed and known before the shot is fired (Pillar 4).

## Detailed Design

### Core Rules

1. **Assembly boundary.** The core is one C# assembly (`VectorDuel.Simulation`, asmdef with
   *No Engine References* on). It may not reference `UnityEngine`, PhysX, wall-clock time
   (`DateTime`, `Time`), `System.Random`, threads, or any I/O. Transcendental math (sin, cos, atan2,
   sqrt, pow) goes through the core's own `DetMath` implementations, never `UnityEngine.Mathf` or a
   platform/browser math library, so one build gives one answer on every browser. Every external input arrives as
   a command or as match setup data. Presentation, camera, input, networking and AI live
   outside and talk to it only through commands in and events/state out.
2. **Fixed tick.** Simulation time inside a flight is an integer tick offset from launch (there is
   no global match tick; `Move` and turn changes are untimed state transitions). `DT = 1/60 s`
   (F1). Nothing inside the core reads frame time. Presentation effects (hit stop, slow motion, camera follow) change
   how fast the timeline is *played*, never the ticks it contains.
3. **Match state.** One `MatchState` value holds everything the rules need: participants
   (index, team, character, position, HP, max HP, gauge, delay, last-acted turn, alive),
   turn counter, current actor, field state (wind level/direction, tornado, amplifier),
   arena bounds, and the RNG state. It is serializable to a canonical byte form and hashable.
   Participants are always iterated in ascending participant index.
4. **Commands.** The core accepts exactly these commands, each tagged with the issuing
   participant:
   - `Move(participant, displacement)` — a finite, non-zero displacement is **clamped** to the
     remaining move budget and arena/collision rules owned by Tank Movement and accepted; a zero,
     NaN or infinite displacement is **rejected**.
   - `Fire(participant, weaponSlot, angleDeg, azimuthDeg, power)` — weaponSlot ∈ {main, sub,
     special}.
   - `SkipTurn(participant)`
   - `Timeout(participant)` — issued by the turn authority when the turn timer expires.
   - `DefenseResults(flightId, results[])` — one judgement per judged target (from Defense
     Timing Judgement; judgement *sources* — local input, CPU roll, remote input — are outside
     the core).
   **Pre-aim during other participants' turns is not a command** and never enters the core.
   The barrel orientation it produces is broadcast as a Public *presentation-sync* message
   outside `MatchState` (not hashed); pre-aim values are Team data (Information Visibility
   Rules 3–4).
5. **Validation.** Every command is validated before it changes anything (is it this
   participant's turn, is the phase right, is the weapon available, are values inside their
   ranges, is any value NaN/∞). An invalid command returns a rejection reason and leaves
   `MatchState` byte-identical.
6. **Precomputed flight timeline.** On a valid `Fire`, the core immediately steps every
   projectile of the weapon from launch until each one resolves (impact on a participant, on
   the ground, out of bounds, or the flight tick limit), applying the ballistics and field
   rules owned by their GDDs. The flight tick limit (F2) bounds projectile flight; satellite
   arrival and beam events follow a projectile's impact by a fixed delay owned by Character &
   Weapon Archetypes and are not cut by the limit. The arena is open above. The output is a `FlightTimeline`: an ordered list of events,
   each with a tick offset from launch (projectile spawned, entered/left tornado, amplified,
   impact, satellite arrived, beam struck) plus a list of **pending hits** (target, attacker,
   base damage, hit tick). Pending hits are *not* applied yet.
7. **Defense phase.** If any pending hit lands on a participant other than its attacker, the
   core opens a defense phase for each such target, keyed on that target's earliest pending
   hit tick, and waits for `DefenseResults`. **One judgement per target per flight**: it applies to
   every pending hit on that target in that flight, including later hits of a spread. Hits from
   allies are judged like hits from enemies; only self-hits are not judged.
   `DefenseResults` is rejected as a whole if it has a duplicate target, a target that has no
   defense phase, is missing a judged target, or arrives after the authority substituted MISS. The timing windows and
   multipliers belong to Defense Timing Judgement; the core only waits and applies.
8. **Finalize.** With defense results in (or none needed), the core applies pending hits in
   order (hit tick, then attacker index, then projectile index), then the turn-end rules in
   this order: damage and elimination → gauge → hit-discount on turn delay → victory check
   → turn-limit check → turn counter +1 → wind roll → next actor selection → delay
   normalization. Each rule's content is owned by its GDD; this fixed **order** is owned
   here. Hits on a participant already eliminated earlier in the same finalize are dropped (no
   damage, no gauge, no hit-discount credit). If the victory check or turn-limit check ends the
   match, the remaining steps (turn+1, wind roll, next actor, normalization) are **skipped** and
   the state goes to `Ended`. The turn limit means *N turns completed*: the check passes when the
   turn that just finished is turn N. The result is the new `MatchState` plus a `TurnResolved` event set.
9. **Randomness.** All randomness comes from seeded streams inside the state. The **match
   stream** (seed from Match Setup) is drawn only by match-level rules in a fixed order:
   field placement and initial wind at match start, then the turn-end draws (wind change, field lifecycle). The exact draws inside each
   (e.g. change? → level → direction) are listed by Field Effects and Arena & Level and are
   part of this contract; a rule may never draw a variable number of values except through rejection loops
   (F3, Field Effects F4) and the conditional draws Field Effects lists. Each CPU participant has
   its **own stream**, derived from the match seed and its participant index, used for aim
   noise and its defense judgement — so the number of CPUs, or how long a CPU "thinks",
   never shifts the match stream. Presentation never draws from any stream.
10. **Authority.** The server's `MatchState` is the source of truth (user decision
    2026-11-12). Clients run the same core to preview and to present; after each `Finalize`
    the server sends its state hash and the authoritative state, and the client **always** adopts
    the server's state (≈130 KB including the terrain heightmap; terrain is never re-sent per turn — see destructible-terrain.md Rule 10) before the next turn; the hash comparison is for diagnostics and
    tests only, because a quantized-hash match does not prove sub-millimetre equality (F5). In a
    local/offline match the local process is the authority. Bit-identical float results
    across platforms are **not** required; identical results on the same platform and build
    **are** (CPU solver, tests). Because of this, a replay stores the authoritative state hash
    per turn and an authoritative snapshot every turn it diverges, not only seed + commands.
11. **Information filtering hook.** The core always produces the complete state and events.
    It exposes a projection `ViewFor(recipient)` whose filtering rules are owned by
    Information Visibility (`design/gdd/information-visibility.md`, Rule 3 classification
    table). The match seed is Authority-only until the match ends. Any network message and any enemy CPU input is built from this
    projection, never from the raw state. `ViewFor` never contains RNG stream states (clients
    therefore cannot predict CPU aim noise or CPU defense rolls). A CPU that must simulate
    trial shots rebuilds a simulatable state from its view, filling hidden enemy fields with
    the neutral defaults defined by CPU AI; enemy positions are public (they are part of the
    visible model).
12. **State hash.** At `Setup` and after every `Finalize`, the core computes a 64-bit hash of the canonical
    state form, with positions quantized (see Formulas). Used for desync detection, replay
    verification and tests.

13. **Trial mode (solver support).** The core exposes an outcome-only trial resolution for the
    CPU AI: no timeline event list, no managed-heap allocation, optional lead-projectile-only
    stepping and early-out when a projectile can no longer improve. It uses a state copy and
    never touches live state or the match stream (F7).
14. **Number types.** HP, max HP, gauge, delay and damage are **integers** in the state; scaled
    values are rounded by the owning GDD's formula (Match Setup: `maxHp = floor(5000 / N)`,
    e.g. 6 participants → 833). Positions, angles and wind direction are float32 and are
    quantized only for hashing.

### States and Transitions

| State | Entered when | Accepts | Leaves to |
|---|---|---|---|
| `Setup` | match created | match setup data | `AwaitingCommand` (first actor chosen) |
| `AwaitingCommand(actor)` | turn begins | `Move` (any number, budget allowing), `Fire`, `SkipTurn`, `Timeout` from `actor` only | `Resolving` on `Fire`; `Finalizing` on `SkipTurn`/`Timeout` |
| `Resolving` | valid `Fire` | — (synchronous) | `AwaitingDefense` if any judged pending hit, else `Finalizing` |
| `AwaitingDefense(flightId)` | timeline has judged targets | `DefenseResults(flightId)` | `Finalizing` |
| `Finalizing` | results available | — (synchronous) | `AwaitingCommand(next)` or `Ended` |
| `Ended` | a team eliminated, or turn limit reached | nothing | — |

### Interactions with Other Systems

| System | Gives to the core | Gets from the core |
|---|---|---|
| Match Setup & Roster | participants, teams, HP/damage scaling, turn limit, seed, arena | initial `MatchState` |
| Information Visibility | filtering rules | `ViewFor(recipient)` projection |
| Ballistics, Field Effects | per-tick projectile and field rules | executed inside `Resolving` |
| Damage, Health & Elimination | hit/damage/elimination rules | pending hits, finalize order |
| Turn Delay Economy | delay costs, discount, next-actor rule | `Finalizing` step order |
| Tank Movement | move budget and collision rules | executed on `Move` |
| Defense Timing Judgement | `DefenseResults` (sources outside core) | defense phases with earliest hit tick |
| CPU AI | commands; uses the core as a solver | `ViewFor(cpu)`; private RNG stream |
| Camera, Hit Feel & VFX, HUD, Audio | — | `FlightTimeline` and turn events to play back |
| Network Turn Sync (Alpha) | relays commands, carries server hash/result | state hash, canonical state |
| Replay (Alpha) | — | seed + command log reproduce the match |

## Formulas

*(Proposed by systems-designer, 2026-11-12. Reference vectors are published values recalled from memory — the unit tests confirm them against reference C implementations before relying on them.)*

### F1. Simulation time from tick

The sim_time formula is defined as:

`sim_time_s = tick × DT`, with `DT = 1 / TICK_RATE_HZ`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| tick | int32 | 0 – flight_tick_limit | calculated | Integer tick offset from launch; the only stored time value |
| TICK_RATE_HZ | int32 | 60 | constant | Fixed simulation rate (user decision 2026-11-12) |
| DT | double | 1/60 | constant | Seconds per tick; always the double literal `1.0/60.0` |
| sim_time_s | double | 0 – 25.0 | calculated | Seconds, for display and second-based rule formulas; never stored, never accumulated |

**Output Range:** 0 to flight_tick_limit × DT. Always derived from the integer tick; adding DT per tick is forbidden (error accumulates).
**Example:** tick 1,500 → 25.0 s; tick 37 → 0.61667 s.

### F2. Flight tick limit

The flight_tick_limit formula is defined as:

`flight_tick_limit = ceil(flight_time_limit_s × TICK_RATE_HZ)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| flight_time_limit_s | int32 | 5–60 (default 25) | data file | Longest projectile flight before it is forced to resolve |
| TICK_RATE_HZ | int32 | 60 | constant | See F1 |
| flight_tick_limit | int32 | 300–3,600 (default 1,500) | calculated | Tick at which a still-flying projectile resolves out-of-bounds, 0 damage |

**Output Range:** 300–3,600 ticks (data clamped). Computed once at match-data load and stored as an integer; authoring it directly as a tick count is preferred.
**Example:** 25 s × 60 = 1,500 ticks (the prototype's 25 s was 3,000 steps at 120 Hz).

### F3. Random numbers — PCG32 (XSH-RR 64/32)

The pcg32_next formula is defined as:

`old = state; state = old × PCG_MULT + inc (mod 2^64); pcg32_next = rotr32((uint32)(((old >> 18) ^ old) >> 27), (uint32)(old >> 59))`

Seeding `pcg32_seed(initstate, initseq)`: `state = 0; inc = (initseq << 1) | 1; pcg32_next(); state += initstate; pcg32_next();`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| state | uint64 | 0 – 2^64−1 | calculated | Generator state (in `MatchState`, hashed) |
| inc | uint64 (odd) | odd values | calculated | Stream selector (in `MatchState`, hashed) |
| PCG_MULT | uint64 | 6364136223846793005 | constant | PCG reference multiplier |
| initstate, initseq | uint64 | any | calculated | From F4 |
| pcg32_next | uint32 | 0 – 2^32−1 | calculated | One raw draw |

**Output Range:** full uint32, period 2^64 per stream, integer-only (bit-identical on every platform).
**Example:** `pcg32_seed(42, 54)` → `0xa15c02b7, 0x7b47f409, 0xba1d3330, 0x83d2f293, 0xbfa4784b, 0xcbed606e`.

The rand_unit formula is defined as:

`rand_unit = (pcg32_next >> 8) × 2^-24`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| pcg32_next | uint32 | 0 – 2^32−1 | calculated | One raw draw |
| rand_unit | float32/double | [0, 0.99999994] | calculated | Uniform value; 24-bit, exact conversion |

**Output Range:** 0 to 0.99999994; 1.0 is impossible.
**Example:** 0xa15c02b7 >> 8 = 10,574,850 → 0.630310.

The rand_range formula (unbiased integer in [0, n)) is defined as:

`threshold = (2^32 − n) mod n; repeat r = pcg32_next until r ≥ threshold; rand_range(n) = r mod n`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| n | uint32 | 1 – 2^31 | calculated | Number of outcomes (from the calling rule) |
| threshold | uint32 | 0 – n−1 | calculated | `(uint)(-n) % n` |
| r | uint32 | threshold – 2^32−1 | calculated | Accepted raw draw |
| rand_range | uint32 | 0 – n−1 | calculated | Exactly uniform |

**Output Range:** 0 to n−1; retry probability < 2^-16 for n ≤ 65,536; n = 0 asserts.
**Example:** n = 10,000 → threshold 7,296; r = 2,707,161,783 accepted → **1,783**.

The rand_chance formula is defined as:

`rand_chance(p_bp) = rand_range(10000) < p_bp`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| p_bp | int32 | 0–10,000 | data file (owned by the calling rule's GDD) | Probability in basis points — never a float compare |
| rand_chance | bool | false/true | calculated | Trial outcome |

**Output Range:** 0 bp always false, 10,000 bp always true.
**Example:** wind change (Field Effects) 4,500 bp; draw 1,783 → true.

### F4. Stream seed derivation (SplitMix64)

The stream_seed formula is defined as:

`mix64(z): z1 = (z ^ (z >> 30)) × 0xBF58476D1CE4E5B9; z2 = (z1 ^ (z1 >> 27)) × 0x94D049BB133111EB; mix64 = z2 ^ (z2 >> 31)`

`initstate_k = mix64(match_seed + (2k+1) × GAMMA)`, `initseq_k = mix64(match_seed + (2k+2) × GAMMA)`, then `pcg32_seed(initstate_k, initseq_k)`; `k = 0` match stream, `k = 1 + participant_index` private streams.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| match_seed | uint64 | any | calculated (Match Setup) | One per match; recorded in replays |
| k | uint32 | 0–8 | calculated | Stream index |
| GAMMA | uint64 | 0x9E3779B97F4A7C15 | constant | SplitMix64 increment (odd) |
| mix64 | uint64 | any | calculated | SplitMix64 finalizer (bijective) |
| initstate_k, initseq_k | uint64 | any | calculated | Inputs to F3 |

**Output Range:** full uint64; the 18 inputs per match are distinct, so the 18 outputs are distinct. Adding/removing CPUs never touches stream 0.
**Example:** seed 0 → initstate_0 = 0xE220A8397B1DCDAF, initseq_0 = 0x6E789E6AA1B965F4, initstate_1 = 0x06C45D188009454F (verify against reference C in the unit test).

### F5. Position quantization for the state hash

The quantize formula is defined as:

`q_axis = (int32) round_half_to_even(p_axis_m / POS_QUANTUM_M)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| p_axis_m | float32 | ±2,000 m | calculated | One position axis (finite, Rule 5) |
| POS_QUANTUM_M | double | 0.001 | constant | 1 mm grid; constant because changing it breaks stored hashes |
| q_axis | int32 | ±2,000,000 | calculated | Written to canonical bytes; −0.0 → 0 |

**Output Range:** no overflow in any arena. Float32 ULP is ~7.6 µm at 100 m, so 1 mm is far finer than gameplay radii (0.1–1 m) and far coarser than rounding noise. Same platform: noise is 0, quantization changes nothing. Cross-platform: values near a cell edge can still flip — harmless because clients always adopt server state (Rule 10). Other float fields (wind direction, field geometry) get quanta from their GDDs.
**Example:** 12.3456789 → 12,346; 12.3455 → 12,346; 12.3445 → 12,344.

### F6. State hash (FNV-1a 64)

The state_hash formula is defined as:

`h_0 = FNV_OFFSET; h_{i+1} = (h_i ^ byte_i) × FNV_PRIME (mod 2^64); state_hash = h_len` over `canonical_bytes(MatchState)`

Canonical bytes: little-endian fixed-width fields, no padding/strings/dictionary iteration, booleans u8, floats only as F5 integers — (1) header: format_version u16, core_version u32, turn_counter u32, phase u8, current_actor u8, participant_count u8, turn_limit u16; (2) per participant ascending index: index u8, team u8, character_id u16, qx/qy/qz i32, hp i32, max_hp i32, gauge i32, delay i32, last_acted_turn i32, alive u8; (3) field: wind_level u8, wind_dir quantized i32, tornado present u8 + quantized geometry, amplifier present u8 + quantized geometry; (4) arena bounds i32 × 6; (5) RNG state u64 + inc u64 for streams 0..8.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| canonical_bytes | byte[] | ≈511 bytes at 8 participants | calculated | Canonical form (also snapshots/resync) |
| FNV_OFFSET | uint64 | 0xCBF29CE484222325 | constant | FNV-1a 64 offset basis |
| FNV_PRIME | uint64 | 0x00000100000001B3 | constant | FNV-1a 64 prime |
| state_hash | uint64 | any | calculated | Desync/replay/test fingerprint (not a security mechanism) |

**Output Range:** full uint64; accidental collision ≈ 2^-64; cost < 2 µs.
**Example:** empty input → 0xCBF29CE484222325; byte 0x61 → 0xAF63DC4C8601EC8C.

### F7. Resolution performance budget

The resolution_budget formula is defined as:

`t_res_avg = T_solve × (1 − f_overhead) / N_trials`; `pt_avg_max = t_res_avg / c_pt`; `t_res_worst = P_max × flight_tick_limit × c_pt`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| T_solve | double (ms) | 500 | data file (CPU AI) | Compute allowed per CPU turn solve |
| f_overhead | double | 0.1–0.3 (0.2) | data file | Copies, scoring, bookkeeping |
| N_trials | int32 | 200–2,000 (1,000) | data file (CPU AI) | Trial resolutions per CPU turn |
| P_max | int32 | 12 | constant (largest projectile count in weapon data) | Worst weapon |
| flight_tick_limit | int32 | 1,500 | calculated (F2) | See F2 |
| c_pt | double (ns) | 100–200 (150, benchmark) | calculated | One projectile-tick on Web/wasm incl. fields and 8-tank collision |
| t_res_avg | double (µs) | — | calculated | Average budget per trial |
| pt_avg_max | int32 | — | calculated | Affordable projectile-ticks per trial |
| t_res_worst | double (ms) | — | calculated | One full worst-case resolution |

**Output Range:** t_res_avg = 500 × 0.8 / 1,000 = **400 µs**; at 150 ns, pt_avg_max ≈ **2,667**. Worst case 12 × 1,500 = 18,000 projectile-ticks = **2.7 ms** — fine for one real `Fire`, but 1,000 of them would take 2.7 s. Hence Core Rule 13: solver trials are outcome-only, allocation-free, lead-projectile-only and early-out. Assumes Unity Web IL2CPP→wasm, single-threaded, mid-range laptop Chrome/Edge. 500 ms is compute, not wall time: on the Web main thread the solve is sliced (~8 ms per frame ≈ 1 s wall at 60 fps) unless a worker is used; online matches run CPU AI on the server.
**Example:** lead-only trials averaging 300 ticks → 45 µs × 1,000 = 45 ms (inside); full 12-projectile trials → 540 ms (over).

## Edge Cases

- **If a projectile has not resolved by the flight tick limit**: it resolves as out-of-bounds at the limit tick, with no damage. Guarantees `Resolving` always terminates.
- **If a command arrives from a participant who is not the current actor, or in the wrong state**: rejected with reason; state unchanged (Core Rule 5).
- **If `Fire` names the special weapon with gauge below full**: rejected. The client should never send it; the core still guards it.
- **If any command value or computed position is NaN or infinite**: the command is rejected; if it appears mid-resolution, that projectile resolves as out-of-bounds at that tick and a diagnostic event is emitted.
- **If two pending hits land on the same target on the same tick**: applied in attacker index, then projectile index order (Core Rule 8). Same input → same order.
- **If a defense phase is open and a judged participant's result never arrives** (disconnect, crash): the authority substitutes MISS after the window plus a grace period; the grace length is owned by Network Turn Sync. The core only needs a complete result set.
- **If the actor is eliminated by its own shot**: finalize completes normally; next-actor selection skips eliminated participants.
- **If both teams lose their last participant in the same turn**: the core reports a draw outcome; the rule itself is owned by Damage, Health & Elimination.
- **If a team is eliminated on the turn that reaches the turn limit**: elimination is checked before the turn limit (Core Rule 8 order), so the elimination result stands.
- **If a client's state hash differs from the server's**: the client replaces its state with the server's and plays the server's events; the mismatch is logged with both hashes and the turn number.
- **If a replay was recorded by a different core version**: replay refuses to run and reports the version mismatch, rather than diverging silently.
- **If the CPU AI solver calls the core thousands of times per turn**: it runs on a copy of the state; the live `MatchState` and match RNG stream are untouched.

## Dependencies

**Upstream:** None. This is the Foundation layer.

**Downstream (depend on this system):**
- Information Visibility — consumes `ViewFor` hook; owns the filter rules.
- Ballistics, Field Effects — run inside `Resolving` on the core's tick.
- Damage, Health & Elimination — supplies hit rules; relies on the finalize order and pending-hit contract.
- Turn Delay Economy — supplies delay rules; relies on the finalize order.
- Tank Movement — `Move` command.
- Defense Timing Judgement — supplies `DefenseResults`; relies on the defense phase and earliest-hit tick.
- CPU AI — issues commands, uses the core as a solver on state copies, owns a private RNG stream.
- Camera, Contextual HUD, Hit Feel & VFX, Audio — play back `FlightTimeline` and turn events.
- Network Turn Sync, Replay (Alpha) — rely on commands, canonical state and the state hash.

**Contracts this GDD defines for its dependents (provisional until each GDD confirms):**
- Integer HP/gauge/delay/damage; `maxHp = floor(5000 / N)` (Match Setup must confirm) (Core Rule 14).
- Trial-mode API for CPU AI (Core Rule 13).
- Command set and validation (Core Rules 4–5).
- `FlightTimeline` + pending-hit shape (Core Rule 6).
- Finalize order (Core Rule 8).
- RNG stream ownership and draw order (Core Rule 9).
- Authority and hash (Core Rules 10, 12).

## Visual/Audio Requirements

None directly. The core emits events; Hit Feel & VFX, Camera and Audio decide how they look and sound.

## Game Feel

None directly. Requirement on consumers: presentation may stretch or pause playback (hit stop, slow motion) but must play every timeline event in tick order, and must not apply slow motion before the earliest judged hit (owned by Defense Timing Judgement).

## UI Requirements

None directly. Contextual HUD reads state through `ViewFor(localParticipant)`.

## Cross-References

- `design/gdd/game-concept.md` — Combat Rules table (all numbers executed by this core)
- `design/gdd/systems-index.md` — Information Visibility decision (2026-11-12)
- `production/gate-checks/2026-11-12-concept-to-systems-design.md` — TD determinism concern
- `.claude/docs/technical-preferences.md` — pure C# rules assembly, PhysX not used for flight
- `prototypes/vector-duel-concept/prototype.html` — reference behaviour (120 Hz there; 60 Hz here)

## Acceptance Criteria

*(Proposed by systems-designer, adjusted for the 2026-11-12 rule decisions.)*

**Core Rule 1 — Assembly boundary**
- **GIVEN** `VectorDuel.Simulation.asmdef`, **WHEN** CI inspects it, **THEN** `noEngineReferences` is `true` and `references` contains no Unity/engine assembly.
- **GIVEN** the core source, **WHEN** compiled with `dotnet build` with no Unity DLLs available, **THEN** it builds with 0 errors.
- **GIVEN** the core source, **WHEN** statically scanned for `UnityEngine`, `Mathf`, `System.Random`, `DateTime`, `Stopwatch`, `System.Threading`, `System.IO`, `Environment.TickCount`, `System.Math.Sin|Cos|Atan2|Pow|Exp`, **THEN** there are 0 matches (math goes through `DetMath`).

**Core Rule 2 — Fixed tick, presentation independence**
- **GIVEN** a recorded 20-turn match, **WHEN** played at 1.0×, with hit stop + 0.25× slow motion on every impact, and with a 10 s pause in every flight, **THEN** all per-turn hashes are equal and every `FlightTimeline` has identical event ticks.
- **GIVEN** tick 1,500, **WHEN** sim time is computed, **THEN** it equals 25.0 exactly, and no code path accumulates DT (code review checklist).

**Core Rule 3 — Match state and canonical form**
- **GIVEN** 1,000 random setups, **WHEN** each state is serialized → deserialized → serialized, **THEN** the byte arrays and hashes are equal.
- **GIVEN** the same 4 participants added in order 3,0,2,1 and 0,1,2,3, **WHEN** canonical bytes are produced, **THEN** they are identical.

**Core Rule 4 — Command set, pre-aim**
- **GIVEN** the public API, **WHEN** command types are listed by reflection, **THEN** exactly `Move`, `Fire`, `SkipTurn`, `Timeout`, `DefenseResults` exist.
- **GIVEN** a match where the local client changes pre-aim 500 times during enemy turns, **WHEN** compared with the same match without pre-aim, **THEN** per-turn hashes are equal.
- **GIVEN** a `Move` larger than the remaining budget, **WHEN** submitted, **THEN** it is accepted and clamped to the budget; **GIVEN** a zero or NaN `Move`, **THEN** it is rejected with state unchanged.

**Core Rule 5 — Validation**
- **GIVEN** `AwaitingCommand(actor=0)`, **WHEN** each of: `Fire` from participant 1, `Fire` angle NaN, angle +∞, power above maximum, `Fire(special)` with gauge 1 below full, `DefenseResults` with unknown flightId, `Move` during `AwaitingDefense` is submitted, **THEN** each returns a non-empty reason and canonical bytes are unchanged.
- **GIVEN** 10,000 fuzzed invalid commands, **WHEN** each is applied to a copy of one state, **THEN** 0 change the hash.

**Core Rule 6 — Precomputed timeline**
- **GIVEN** a valid 12-projectile `Fire`, **WHEN** resolved, **THEN** the timeline has 12 spawn events, exactly one terminal event per projectile, and non-decreasing ticks.
- **GIVEN** a `Fire` with ≥1 pending hit on an enemy, **WHEN** state is read before `DefenseResults`, **THEN** every participant's HP, gauge and delay equal their pre-`Fire` values.

**Core Rule 7 — Defense phase**
- **GIVEN** a shot hitting enemy B at ticks 90 and 140, **WHEN** resolved, **THEN** state is `AwaitingDefense` with one phase for B keyed on tick 90, and B's single result is applied to both hits.
- **GIVEN** a shot whose only pending hit is on its attacker, **WHEN** resolved, **THEN** state goes straight to `Finalizing` with no defense phase.
- **GIVEN** a shot from an ally hitting participant C, **WHEN** resolved, **THEN** a defense phase is opened for C.
- **GIVEN** an open phase, **WHEN** `DefenseResults` has a duplicate target, an unjudged target or a missing target, **THEN** the whole set is rejected and state is unchanged.

**Core Rule 8 — Finalize order**
- **GIVEN** two same-tick hits on one target from attackers 2 and 1, **WHEN** finalized, **THEN** attacker 1's applies first, identically over 100 runs.
- **GIVEN** tracing on, **WHEN** a non-final turn finalizes, **THEN** the logged order is exactly damage/elimination → gauge → hit-discount → victory → turn-limit → turn+1 → wind roll → next actor → normalization.
- **GIVEN** a turn that eliminates a team and also reaches the turn limit, **WHEN** finalized, **THEN** the outcome is the elimination victory, and turn+1, wind roll and next-actor steps did not run (match stream draw count unchanged by that turn's wind roll).
- **GIVEN** a spread whose first hit eliminates target D, **WHEN** finalized, **THEN** D's later hits in that flight deal 0 damage and add no gauge or hit-discount credit.
- **GIVEN** a turn limit of 50, **WHEN** turn 50 finishes, **THEN** the match ends; after turn 49 it does not.

**Core Rule 9 — Randomness ownership**
- **GIVEN** seed S and a CPU solver stub running X trials, **WHEN** a 20-turn match is played with X = 0 and X = 1,000, **THEN** stream 0 state and per-turn hashes are equal.
- **GIVEN** seed S, **WHEN** k turn ends pass, **THEN** stream 0 equals a reference PCG32 (stream 0) advanced by exactly the draws Field Effects and Arena & Level list for placement plus k wind rolls.
- **GIVEN** full presentation of one turn, **WHEN** all 9 stream states are compared before and after presentation, **THEN** they are unchanged.

**Core Rule 10 — Authority**
- **GIVEN** a client whose state was altered (one tank +5 m) before `Finalize`, **WHEN** the server's state arrives, **THEN** the client's state bytes equal the server's, the presented events are the server's, and one mismatch log line holds both hashes and the turn number.
- **GIVEN** a client whose state differs from the server's by 0.0002 m (hash equal), **WHEN** the server's state arrives, **THEN** the client still adopts it (bytes equal afterwards).
- **GIVEN** 1,000 recorded matches, **WHEN** each is replayed twice in the Editor, and separately twice in one Web build in one browser, **THEN** every per-turn hash is equal within each pair. Editor-to-Web equality is not required.

**Core Rule 11 — Information filtering**
- **GIVEN** `ViewFor(team A participant)`, **WHEN** inspected for a team B participant, **THEN** it contains only model, position, barrel orientation and current HP; **AND** it contains no RNG stream state for any stream.
- **GIVEN** a CPU on team A, **WHEN** a hidden team B field (gauge or delay) changes with everything else equal, **THEN** the CPU's command is identical over 100 runs, and the CPU AI assembly cannot reference `MatchState` (compile check).

**Core Rule 12 — State hash**
- **GIVEN** a new match, **WHEN** `Setup` completes, **THEN** a setup hash is produced; **WHEN** each turn finalizes, **THEN** exactly one hash is produced and recorded in the turn result.

**Core Rule 13 — Trial mode**
- **GIVEN** a CPU turn with N_trials = 1,000, **WHEN** the solver runs in trial mode, **THEN** total compute ≤ 500 ms, no frame slice > 10 ms, and trials allocate 0 bytes on the managed heap (Profiler GC Alloc = 0).

**Core Rule 14 — Number types**
- **GIVEN** a 3:3 match (N = 6), **WHEN** set up, **THEN** every participant's max HP is 833 (integer), and HP, gauge, delay and damage fields are integers in canonical bytes.

**Edge case — flight termination**
- **GIVEN** 10,000 fuzzed valid `Fire` commands plus one shot fired straight up at minimum power with wind 0 above a stalled position, **WHEN** resolved, **THEN** every projectile has a terminal event at tick ≤ 1,500, and a forced test shot that never lands resolves out-of-bounds at 1,500 with 0 damage.

**Edge case — missing defense result**
- **GIVEN** an open phase, **WHEN** the authority substitutes MISS for an absent participant, **THEN** the hash equals a run where MISS was submitted explicitly.

**F1** — **GIVEN** ticks 1,500 and 37, **WHEN** sim time is computed, **THEN** 25.0 and 0.6166666666666667.
**F2** — **GIVEN** 25 s, **WHEN** data loads, **THEN** 1,500 ticks; **GIVEN** 4 or 61 s, **THEN** a data error and clamp to 300 / 3,600.
**F3** — **GIVEN** `pcg32_seed(42, 54)`, **WHEN** 6 draws are taken on Editor, Web and server, **THEN** they equal the reference vector; **GIVEN** draw 0xFFFFFFFF, **THEN** rand_unit = 0.99999994; **GIVEN** 10,000,000 draws, **THEN** all rand_unit ∈ [0,1); **GIVEN** n = 10,000, **THEN** draw 7,295 is rejected and 2,707,161,783 → 1,783; **GIVEN** 6,000,000 `rand_range(6)` draws, **THEN** chi-square (5 dof) p > 0.01.
**F4** — **GIVEN** seed 0, **THEN** initstate_0 = 0xE220A8397B1DCDAF and initseq_0 = 0x6E789E6AA1B965F4 (confirmed against reference C); **GIVEN** 10,000 random seeds, **THEN** the 18 values per match are distinct.
**F5** — **GIVEN** 12.3456789, 12.3455, 12.3445, −0.0 m, **THEN** 12,346, 12,346, 12,344, 0; **GIVEN** x = 10.0002 m moved +0.0002 m, **THEN** hash unchanged; moved +0.002 m, **THEN** hash changed.
**F6** — **GIVEN** empty input and byte 0x61, **THEN** 0xCBF29CE484222325 and 0xAF63DC4C8601EC8C; **GIVEN** an 8-participant state, **THEN** canonical length equals the documented layout constant.
**F7** — **GIVEN** the Web build on the reference laptop (Chrome), **WHEN** 10,000 single-projectile 1,500-tick flights are benchmarked, **THEN** median c_pt ≤ 150 ns; **GIVEN** a 12-projectile worst-case real `Fire`, **THEN** resolution ≤ 3 ms.

## Open Questions

- **Numeric type** — float with server authority (decided) vs fixed-point. Revisit only if same-platform determinism tests fail or client prediction mismatches are frequent → ADR in Technical Setup.
- **`DetMath` source** — own implementations vs a vetted deterministic math library → ADR.
- **Re-validate prototype tuning at 60 Hz** — the prototype ran at 120 Hz; ballistics/tornado numbers change slightly with the step size (Ballistics, Field Effects GDDs).
- **CPU solve placement** — Web main thread (sliced, ≈1 s wall) vs worker for offline matches; online CPUs run on the server (CPU AI GDD).
- **Server runtime** — .NET version and hosting are not chosen; the core must target a C# language level both Unity 6.6 and the server support → ADR.
- ~~Position quantization~~ — 1 mm evaluated in F5 (accepted).
