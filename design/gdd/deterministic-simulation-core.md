# Deterministic Simulation Core

> **Status**: In Review
> **Author**: user + Claude (systems-designer review on Formulas / Acceptance Criteria)
> **Last Updated**: 2026-11-16
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 1 (Skill Decides), Pillar 4 (Readable Chaos)

## Summary

The Deterministic Simulation Core is the engine-independent pure C# library that turns
**commands** (move input, fire, use item, skip, timeout, defense results, surrender) into **match state changes and an
event timeline**, on a fixed 60 Hz tick with a seeded random stream. A fire command is
resolved to its full flight timeline at once; the screen only plays that timeline back.
The server's result is the source of truth; clients run the same code for prediction and
presentation and adopt the server's view of the state every turn.

> **Quick reference** — Layer: `Foundation` · Priority: `MVP` · Key deps: `None`

## Overview

Every combat rule in VECTOR DUEL — ballistics, wind, tornado, amplifier, satellite laser,
damage, turn delay — runs inside this core and nowhere else. The core owns *how* rules run
(time, randomness, command intake, ordering, state snapshot, hashing), not *what* the rules
are; each rule's numbers live in its own GDD and are executed by the core. Keeping this in a
separate assembly with no `UnityEngine` reference does three things the concept requires:
the same code runs on the server, in the Web/PC client and inside the CPU AI's aim solver;
within one runtime and build a match is reproduced from its seed, setup and command log alone (tests, server verification); and an engine swap stays
possible. For the player this system is invisible — its job is that a shot that looked
right on screen lands exactly where the rules say, every time (Pillar 1), and that every
variable that will affect a shot is fixed and known before the shot is fired (Pillar 4).

## Detailed Design

### Core Rules

1. **Assembly boundary.** The core is one C# assembly (`VectorDuel.Simulation`, asmdef with
   *No Engine References* on). It may not reference `UnityEngine`, PhysX, wall-clock time
   (`DateTime`, `Time`), `System.Random`, threads, or any I/O. Transcendental math (sin, cos, atan2,
   sqrt, pow, ln — plus the integer helpers `DetMath.ISqrt` (floor of the exact square root of an int64) and `roundHalfUp` (float32 → int32 = `floor(x + 0.5)` evaluated in double — added 2026-12-02, Destructible Terrain F2/F4)) goes through the core's own `DetMath` implementations, never `UnityEngine.Mathf` or a
   platform/browser math library, so one Web build gives the same answer in every browser (the determinism unit is defined in Rule 10). Every external input arrives as
   a command or as match setup data. Presentation, camera, input, networking and AI live
   outside and talk to it only through commands in and events/state out.
2. **Fixed tick.** Simulation time inside a flight is an integer tick offset from launch. Every actor command inside a turn carries an integer **turn tick** that starts at 0 when the turn begins (Rule 4a; Tank Movement Rule 3); movement is stepped on it. There is no global match tick; turn changes are
   untimed state transitions (revised 2026-11-12, design review). `DT = 1/60 s`
   (F1). Nothing inside the core reads frame time. Presentation effects (hit stop, slow motion, camera follow) change
   how fast the timeline is *played*, never the ticks it contains.
3. **Match state.** One `MatchState` value holds everything the rules need: participants (index, team, controller kind `Human | Cpu | Target`, character, position, HP, max HP, gauge, delay, last-acted turn, acted-this-round flag, alive), turn counter, rounds completed and round limit, current actor, field state (wind level and integer direction; as many field slots as the arena defines, each with kind, lifecycle state, geometry, spin, countdown and telegraphed change — Field Effects Rules 5–8, 13), the terrain heightmap (Destructible
   Terrain Rule 10), each participant's distance moved this turn, item loadout, item-used-this-turn
   flag and active item effects (Items), arena bounds, the participant count used for scaling `scalingN` (Match Setup Rules 7, 14), the practice settings (Rule 15), and the match stream RNG state (CPU streams are not part of `MatchState` — Rule 9). It is serializable to a canonical byte form and hashable. Display names and `cpuTier` live in the roster outside `MatchState` (Match Setup Rule 12). `MatchState` is defined **at turn boundaries** (after `Setup` and after each `Finalize`): mid-turn data — the active move input, pending hits, open defense phases — is not part of its canonical form, and a mid-turn resync is the last boundary state plus the accepted commands of the turn (PROVISIONAL — Network Turn Sync) (revised 2026-11-16, design review).
   Participants are always iterated in ascending participant index.
4. **Commands.** The core accepts exactly these commands, each tagged with the issuing participant; every command accepted in `AwaitingCommand` also carries the actor's `turnTick` (Rule 4a):
   - `MoveInput(participant, turnTick, dirDeg | Stop)` — from `turnTick` until the next
     `MoveInput` the core steps the tank once per turn tick by Tank Movement Rule 5 (budget,
     minimum gap, slope, cliff, ring-out). Reaching the move budget **stops** the tank; it is not a
     rejection. **Rejected** if `dirDeg` is outside 0–359; tick checks are Rule 4a (revised 2026-11-12: replaces the earlier `Move(displacement)`).
   - `Fire(participant, turnTick, weaponSlot, angle, azimuth, power, itemSlot?)` — weaponSlot ∈ {main, sub,
     special}; angle, azimuth and power are integers ×10 (Aiming Rule 1); `itemSlot` optionally
     names an attack item or Teleport for this shot (Items Rule 5).
   - `UseItem(participant, turnTick, slot, azimuthTenths, targetIndex)` — defensive and movement items, and Precision Aim (Items Rule 5); `azimuthTenths` (0–3599, the barrel azimuth at use — range-checked by `ValueOutOfRange`; only Earth Wall reads it, Destructible Terrain F4; clients always send the current barrel azimuth — added 2026-12-02); `targetIndex` (−1 or a participant index — only Position Swap reads it: out of range → `ValueOutOfRange`, not a living ally other than self or team size 1 → `ItemUnavailable`, Items Rule 5a — added 2026-12-02); at most one item
     per turn (Items Rule 4). An accepted `UseItem` immediately produces the Public command result `ItemUsed{participant, turnTick, slot, heals[]}` (heals per Damage, Health & Elimination Rule 10a); results totals read `TurnResolved` and `ItemUsed` (added 2026-11-18, design review).
   - `SkipTurn(participant, turnTick)`
   - `Surrender(participant)` — Local matches at MVP (Menus Rule 8): accepted from a human
     participant in any state except `Ended`; pending hits of a flight in progress are discarded
     and the match ends with that participant's team losing, reason `Surrender` (Damage, Health &
     Elimination Rule 13). Online behaviour is owned by Network Turn Sync.
   - `Timeout(participant, turnTick = TURN_TICK_MAX)` — issued by the turn authority when the turn timer expires.
   - `ScriptEnd()` — Local matches only, practice included (user decision 2026-11-16), issued by the tutorial script through the authority (Tutorial Rule 9; added 2026-11-16, design review): accepted in any state except `Ended`; pending hits are discarded and the match ends with no outcome and nothing recorded, reason `ScriptEnd` (Damage, Health & Elimination Rule 13).
   - `DefenseResults(flightId, results[])` — one judgement per judged target (from Defense
     Timing Judgement; judgement *sources* — local input, CPU roll, remote input — are outside
     the core).
   - `PracticeSet(participant, turnTick, setting, value)` — practice matches only (Rule 15): wind pin, field slot on/off/re-draw/unpin/place (`FieldPlace`), target move, defense practice, terrain restore, unlimited movement, the defense-practice target shot `TargetFire` and the practice turn restart `TurnRestart`; settings, validation and draws are owned by Practice Mode (`design/gdd/practice-mode.md` Rules 14–15). Accepted only in `AwaitingCommand`; **rejected** in every non-practice match.
   **Pre-aim during other participants' turns is not a command** and never enters the core.
   The barrel orientation it produces is broadcast as a Public *presentation-sync* message
   outside `MatchState` (not hashed); pre-aim values are Team data (Information Visibility
   Rules 3–4).
4a. **Turn-tick contract** (added 2026-11-16, design review). `TURN_TICK_MAX` is the match's `turnTickMax` = 1,800 × `turnTimePct` / 100 (Match Setup Rule 1; 1,800 by default, 2,700 for a Local match with "턴 시간 넉넉히" — Settings Rule 11a, 2026-12-01); it is fixed for the match and recorded in the replay. Before applying any command stamped `t` in `AwaitingCommand`, the core steps the active `MoveInput` for every turn tick from the last stepped tick up to `t − 1`, then applies the command — so where a tank fires from, uses an item or ends its turn is fixed by the command log alone. A command is **rejected** if `t` is smaller than the watermark `W` (below; equal ticks apply in arrival order) or greater than `TURN_TICK_MAX` (1,800 = the 30 s turn timer × 60; in a practice match the cap is `PRACTICE_TURN_TICK_MAX` and the practice controller restarts the turn before it is reached — Practice Mode Rule 7). Ticks above the cap are always **rejected**, never clamped. The turn authority issues `Timeout` with `t = TURN_TICK_MAX`. **Turn-tick and command-log contract** (revised 2026-11-16, re-review 5 — this table is the reference; other rules and GDDs point here). The core keeps a **watermark** `W` = the next turn tick to step; `W` = 0 at turn start and after `TurnRestart`. `AdvanceTo(t)` is an authority-only entry, not a client command: in `AwaitingCommand` it steps the active `MoveInput` for ticks `W … t − 1` and sets `W = t`; elsewhere, or for `t ≤ W`, it does nothing; `t` is capped at the turn-tick cap. A command stamped `t` is rejected `TickBackwards` if `t < W` and `TickAboveMax` if `t` is above the cap; otherwise the core first calls `AdvanceTo(t)` (catch-up) and then applies the command. The command log holds, in application order, every accepted command plus the `Advance` entries below; rejected and dropped commands are not logged. Replaying an `Advance(t)` entry means calling `AdvanceTo(t)`.

   | Command | Source | Accepted in | Turn tick | Logged | If the catch-up ends the turn |
   |---|---|---|---|---|---|
   | `MoveInput`, `Fire`, `UseItem`, `SkipTurn`, `PracticeSet` settings | actor | `AwaitingCommand` (`PracticeSet` in practice only) | stamped, `W ≤ t ≤ cap` | yes | command dropped with result `TurnEnded`; the authority logs `Advance(k + 1)`, k = the step that ended the turn |
   | `Timeout` | authority | `AwaitingCommand`, not in practice | `t = TURN_TICK_MAX` | yes | — (the authority first calls `AdvanceTo(cap)`; if that ends the turn, no `Timeout` is issued) |
   | `AdvanceTo` | authority, every local frame and before every command | `AwaitingCommand` | monotone, ≤ cap | only when it ends the turn, as `Advance(k + 1)` | ends the turn (ring-out while moving — Rule 8, Tank Movement Rule 8) |
   | `Surrender`, `ScriptEnd` | any human participant / authority (tutorial script) | any state except `Ended` | none | yes, preceded by `Advance(W)` written by the authority | — |
   | `PracticeSet(TargetFire)` | authority (practice controller or tutorial script), tagged with the actor (index 0) | `AwaitingCommand(0)`, only before the turn's first action command | stamped `W` (0 for the controller's shot after an own `Fire`, because the clock is frozen while it is pending) | yes | — |
   | `PracticeSet(TurnRestart)` | authority (practice controller, or tutorial script for step-4 repeat fire — Practice Mode Rule 15a, 2026-12-01), tagged with the actor (index 0) | `AwaitingCommand(0)` | stamped `W` (≈ 35,940 from the controller; the current `W` from the tutorial script), then `W` := 0 and the turn clock := 0 | yes | — |
   | `DefenseResults` | authority (assembled from per-target inputs, MISS substituted — Defense Timing Judgement) | `AwaitingDefense` | none | yes | — |

   Source checks are done by the authority's command router outside the core. A read-only mid-turn query exposes the actor's position (Public), distance moved and current input (Team), filtered per recipient as `ViewFor` is; it never changes state. **Local turn clock** (local authority only; the online clock is PROVISIONAL — Network Turn Sync): the turn tick is an accumulator: each frame it adds `floor(unscaled real time elapsed × 60)` ticks (fraction carried), at most `MAX_TICKS_PER_FRAME` (4) per frame with any excess dropped, independent of the display refresh rate; it is 0 when the turn becomes interactive and is reset to 0 by `TurnRestart`; it starts when the turn-start presentation has ended (locally the turn-start presentation begins after the presentation playback queue drains — Camera Rule 11c) and stops outside `AwaitingCommand`, while a practice target shot is pending, and while the app is paused, hidden or out of focus (details → ADR). Whether a client's stamped tick is plausible against the authority's own clock is checked by the authority before the core sees the command — tolerance owned by Network Turn Sync (PROVISIONAL).
5. **Validation.** Every command is validated before it changes anything (is it this
   participant's turn, is the phase right, is the weapon available, are values inside their
   ranges — command values are integers, so NaN/∞ cannot be encoded). An invalid command returns a rejection code and leaves `MatchState` byte-identical. Checks run in this order and the first failure is reported (added 2026-11-16, design review): `ModeNotAllowed` (`PracticeSet` outside practice, `ScriptEnd` outside a Local match) → `WrongPhase` (command not accepted in the current state) → `NotActor` → `TickBackwards` → `TickAboveMax` → `ValueOutOfRange` (direction, angle, azimuth, power, slot or practice values) → `NoValidPosition` (a practice target move or field placement with no valid position) → `WeaponUnavailable` (special with gauge below full) → `ItemUnavailable` (no such item left, wrong item kind, or a second item this turn) → `UnknownFlight` → `DefenseSetInvalid` (duplicate, missing or unjudged target). A dropped command (`TurnEnded`, Rule 4a) is not a rejection. Practice mapping: `Timeout` in practice → `ModeNotAllowed`; `TargetFire` after an action command → `WrongPhase`; an `Inactive` or unknown shooter → `ValueOutOfRange`; a target move failing Practice Mode Rule 5, or a field on / re-draw / `FieldPlace` with no valid position → `NoValidPosition`; a `FieldPlace` spin given for an amplifier or missing for a tornado → `ValueOutOfRange`.
6. **Precomputed flight timeline.** On a valid `Fire`, the core immediately steps every
   projectile of the weapon from launch until each one resolves (impact on a participant, on
   the ground, out of bounds, or the flight tick limit), applying the ballistics and field
   rules owned by their GDDs. The flight tick limit (F2) bounds projectile flight; satellite
   arrival and beam events follow a projectile's impact by a fixed delay owned by Character &
   Weapon Archetypes and are not cut by the limit. The arena is open above. The output is a `FlightTimeline`: an ordered list of events,
   each with a tick offset from launch (projectile spawned, entered/left tornado, amplified,
   pierce in/out, impact, satellite arrived, beam struck — per-projectile cap: Ballistics Rule 11) plus a list of **pending hits** (fields per Damage, Health & Elimination Rule 4: target, attacker,
   projectile, tick, base damage, falloff and factor bp). Pending hits are *not* applied yet.
7. **Defense phase.** If any pending hit lands on a participant other than its attacker, the
   core opens a defense phase for each such target, keyed on that target's earliest pending
   hit tick, and waits for `DefenseResults`. **One judgement per target per flight**: it applies to
   every pending hit on that target in that flight, including later hits of a spread. Hits from
   allies are judged like hits from enemies; only self-hits are not judged.
   `DefenseResults` is rejected as a whole if it has a duplicate target, a target that has no
   defense phase, is missing a judged target, or arrives after the authority substituted MISS. The timing windows and
   multipliers belong to Defense Timing Judgement; the core only waits and applies.
8. **Finalize.** With defense results in (or none needed), the core applies pending hits in
   order (hit tick, then attacker index, then projectile index, then target index — a total order, Damage, Health & Elimination Rule 8(a)), then the turn-end rules in
   this order: damage and elimination (expanded by Damage, Health & Elimination Rule 8: hits →
   craters/mounds → pushes → ring-out → falls → elimination) → gauge → hit-discount on turn delay
   → victory check → round step (mark the actor as having acted this round; when every alive participant has acted, rounds completed +1 and all flags clear) → round-limit check → turn counter +1 → wind roll → field lifecycle (countdown, telegraph and apply draws — Field Effects Rules 7–8, 16) → next actor selection → delay normalization → **turn start** of the next actor (turn tick 0, distance moved and item-used flag reset, effects that end "at the start of my next turn" expire — Items Rule 2). Each rule's content is owned by its GDD; this fixed **order** is owned
   here. Hits on a participant whose HP is already 0 earlier in the same finalize are dropped (no
   damage, no gauge, no hit-discount credit). If the victory check or round-limit check ends the match, the remaining steps (turn+1, wind roll, field lifecycle, next actor, normalization, turn start) are **skipped** and
   the state goes to `Ended`. The round limit means *R rounds completed* (Match Setup Rule 7; user decision 2026-11-13: a round ends only when every alive participant has acted, so repeated skipping cannot use up an opponent's chances — Pillar 5): the check passes when rounds completed reaches R. `turn_counter` starts at 0 at `Setup`. The result is the new `MatchState` plus a `TurnResolved` event set.
   A `MoveInput` step that drives the actor off the stage ends the turn at once: the state goes to
   `Finalizing` with no `Fire`, and the ring-out is applied in the damage step (Tank Movement Rule 8).
9. **Randomness.** All rule randomness comes from the seeded **match stream** inside the state. The **match
   stream** (seed from Match Setup) is drawn only by match-level rules in a fixed order:
   the setup draws in the order Match Setup Rule 10 fixes (first team, field placement, initial wind, spawn positions), then the turn-end draws (wind change, field lifecycle). The exact draws inside each
   (e.g. change? → level → direction) are listed by Match Setup and Field Effects and are
   part of this contract; a rule may never draw a variable number of values except through rejection loops
   (F3, Field Effects F4) and the conditional draws Field Effects lists. Each CPU participant has its **own stream**, derived from the match seed and its participant index (F4, k = 1 + index). It is used for think time, choice noise, field knowledge, item and landing-error draws and defense rolls, in the fixed order CPU AI Rule 3 lists. It is **not part of `MatchState`** and not hashed: it belongs to that CPU's controller on the authority (CPU AI), which draws aim noise, think time and defense rolls from it; their results enter the core only as commands (`Fire` values, `DefenseResults`), so a command log reproduces a CPU match without the CPU streams (revised 2026-11-16, design review). The number of CPUs, or how long a CPU thinks, never shifts the match stream. Presentation never draws from the match stream. In a practice match, pinned wind or field slots skip their turn-end draws, and some `PracticeSet` settings draw from the match stream at the moment they are accepted, in the order Practice Mode Rule 14 lists.
10. **Authority.** *[PROVISIONAL — Alpha: the per-recipient messages, view hash, terrain hash and snapshot sizes in this rule are finalized by Network Turn Sync.]* The server's `MatchState` is the source of truth (user decision 2026-11-12). The full `MatchState` and its hash (Rule 12) exist **only on the authority**.
    On a valid `Fire` the server sends the Public `FlightTimeline` to every recipient at once —
    playback and defense judgement run on it (Defense Timing Judgement) — before any
    `DefenseResults`. After each `Finalize` the server sends each recipient (a) the turn-result events and (b) that recipient's `ViewFor` state with its **view hash** and a
    separate **terrain hash** (user decision 2026-11-12, design review — replaces "the client
    adopts the full authoritative state", which contradicted Rule 11). A client holds only a
    **view state**: it runs the same core code to preview (trajectory guide, its own tank's
    movement) and to present, never to finalize a turn (the one exception: it applies the turn's craters and mounds to its own terrain copy), and it **always** adopts the server's
    view before the next turn. The view-hash comparison is for diagnostics and tests only,
    because a quantized-hash match does not prove sub-millimetre equality (F5). Terrain is not
    re-sent per turn: the client applies the turn's craters and mounds from the impact records;
    if its terrain hash differs from the server's it requests a full terrain snapshot (≈132 KB,
    also sent on join and resync — Destructible Terrain Rule 10). In a
    local/offline match the local process is the authority and holds the full state (≈133 KB,
    F6); its HUD and CPUs still read `ViewFor` only. **Determinism unit** (revised 2026-11-16, design review): results must be bit-identical within one runtime and build — the same Web build in any browser, the same Editor, the same server build (CPU solver, tests, server verification). Across runtimes (Editor Mono vs Web wasm vs .NET server) bit-identical float results are **not** required. Hence re-simulation from seed + setup + commands is valid only on the runtime and build that recorded it; a player-facing replay that may play elsewhere cannot rely on it, and its format is owned by Replay (Alpha, PROVISIONAL).
11. **Information filtering hook.** The core always produces the complete state and events.
    It exposes a projection `ViewFor(recipient)` whose filtering rules are owned by
    Information Visibility (`design/gdd/information-visibility.md`, Rule 3 classification
    table). The match seed is Authority-only until the match ends. Any network message and any enemy CPU input is built from this
    projection, never from the raw state. `ViewFor` also merges the presentation-sync store (barrel orientation, held by the authority outside `MatchState` — Information Visibility Rule 4). Display names, configured controllers and `cpuTier` are **not** in `ViewFor`: they come from the per-recipient **roster projection** owned by Match Setup (Rule 12), so a recipient's full picture is `ViewFor(r)` + roster projection(r) + presentation sync (revised 2026-11-16, design review).
    `ViewFor` never contains RNG stream states (clients
    therefore cannot predict CPU aim noise or CPU defense rolls). A CPU that must simulate
    trial shots rebuilds a simulatable state from its view, filling hidden enemy fields with
    the neutral defaults defined by CPU AI; enemy positions are public (they are part of the
    visible model).
12. **State hash.** At `Setup`, after every `Finalize` (after its turn-start step) and on entering `Ended` by `Surrender` or `ScriptEnd` (distance moved and item-used written with their current values), the core computes a 64-bit hash of the canonical
    state form, with positions quantized (see Formulas). Used for desync detection, replay
    verification and tests. `ViewFor(p)` has its own canonical form — the same layout with every
    field `p` may not see omitted and no RNG section — and its hash is the **view hash** of Rule 10. The reduced finalize of a practice target shot produces no hash and is not a turn boundary (Practice Mode Rule 15). The view canonical form excludes the heightmap (F6 section 8, covered by the terrain hash) and the presentation-sync store (PROVISIONAL — Network Turn Sync).

13. **Trial mode (solver support).** The core exposes an outcome-only trial resolution for the
    CPU AI: no timeline event list, no managed-heap allocation, optional lead-projectile-only
    stepping and early-out when a projectile can no longer improve. It uses a state copy and never touches live state or the match stream (F7). The lead projectile is defined by Ballistics Rule 17; trials use Ballistics Rules 2–10 and 12 including the shot's item, without Rule 11 outputs (no events, no position sink), and early-out must not change the reported outcome. The terrain is read-only during a flight (Ballistics Rule 14), so trials share the heightmap by reference and copy only the small rule state once per solve, not per trial. The trial API is a preallocated trial context loaded from a `ViewFor` output written into a caller buffer, with a read-only heightmap handle; loading and running allocate nothing. The context also accepts solver overrides — `windScaleBp` (wind strength scale) and a per-field-slot inactive mask (CPU AI Rule 15) — and offers a **movement prediction** call that steps `MoveInput(dir)` on the state copy with the same Tank Movement code and returns arrival point, `usedMm`, fall / ring-out and ticks, counted as one trial (CPU AI Rule 13a). During a CPU participant's turn the authority does not advance the turn clock past that CPU's next planned command tick before the command is submitted (CPU AI Rule 4b). Each trial returns a fixed-size `TrialOutcome`: per-projectile terminal records (kind, point, direct-hit participant; up to `P_max` 24 (F7, checked with weapon data), lead-only mode returns the lead's), `enteredTornado` / `amplified` flags, ring-out flag and pierce path length; damage is not computed by the trial (the CPU applies Damage F1 / Rule 7a to these records). Two modes: lead-only (early-out) and all-projectiles. Solver overrides also include the shooter's launch position and a terminate-at-horizontal-plane height (CPU AI Rule 15a), and movement prediction accepts mobility item effects (booster range scale, jump pack slope bypass) and a tick cap. Its exact shape is an ADR (Technical Setup).
14. **Number types.** HP, max HP, gauge, delay and damage are **integers** in the state; scaled
    values are rounded by the owning GDD's formula (Match Setup:
    `maxHp = floor(5000 × hpBp / (N × 10000))`, registry `max_hp_per_participant`; e.g. standard
    frame, 6 participants → 833). Positions and angles are float32 and are quantized only for hashing; wind direction is an integer 0–359 (Field Effects Rule 1).
15. **Practice switches** (user decision 2026-11-13: details moved to `design/gdd/practice-mode.md`). A match set up
    with `practice = true` (Match Setup Rule 14) runs the same commands, resolution and finalize steps with only these
    switches, each detailed in Practice Mode:
    (a) the Local participant is always the actor — delay cost, hit discount, next-actor selection and normalization
        are skipped, `delay` stays 0, `Timeout` is never issued and is rejected; the turn-tick cap is `PRACTICE_TURN_TICK_MAX`, larger ticks are rejected, and the practice controller restarts the turn before the cap (`TurnRestart`, Practice Mode Rule 7);
    (b) the victory check, round step and round-limit check are skipped; the match ends by `Surrender` (reason `PracticeExit`) or by the tutorial script's `ScriptEnd` (Rule 8);
    (c) hits on the Local participant and on targets produce damage events and gauge as usual but never reduce `hp`;
        at the end of the damage step targets return to their set points and the Local participant returns to the
        practice origin if it fell or left the stage; a target that cannot return yet becomes `Deferred` or `Inactive`, and an `Inactive` target is not an entity for any system; no defense phase is opened for a target (Rules 9–10);
    (d) the defense-practice target shot is `PracticeSet(TargetFire)`, authority-issued with the shooting target as attacker; its `Finalize` runs only the damage step and gauge — no turn is used, no hash, not a turn boundary (Rule 15); the Local participant's defensive item effects last into its next turn and expire after that turn's target shot or before its first action command, whichever comes first (Rule 13);
    (e) pinned wind or field slots skip their turn-end draws; some settings draw at acceptance (Rule 14);
    (f) with unlimited movement on, the budget stop of Tank Movement Rule 5(a) is skipped (Rule 12);
    (g) max HP and damage use `scalingN` = 2 whatever the target count (Rule 2);
    (h) item uses do not consume the loadout (Rule 13);
    (i) everything else — ballistics, fields, terrain, craters, gauge, item effects — is unchanged.
    Practice settings are part of `MatchState` (F6 section 7).

### States and Transitions

| State | Entered when | Accepts | Leaves to |
|---|---|---|---|
| `Setup` | match created | match setup data | `AwaitingCommand` (first actor chosen) |
| `AwaitingCommand(actor)` | turn begins | `MoveInput` (any number), `UseItem` (one item per turn), `Fire`, `SkipTurn`, `Timeout` from `actor` only, each with a turn tick (Rule 4a); `PracticeSet` in practice matches | `Resolving` on `Fire` or `PracticeSet(TargetFire)`; `Finalizing` on `SkipTurn`/`Timeout` or when movement rings the actor out |
| `Resolving` | valid `Fire` | — (synchronous) | `AwaitingDefense` if any judged pending hit, else `Finalizing` |
| `AwaitingDefense(flightId)` | timeline has judged targets | `DefenseResults(flightId)` | `Finalizing` |
| `Finalizing` | results available | — (synchronous) | `AwaitingCommand(next)` or `Ended` |
| `Ended` | a team eliminated, round limit reached, or `Surrender` (accepted in any other state); a practice match ends by `Surrender` (reason `PracticeExit`) or `ScriptEnd` (Rule 15); a Local tutorial match may end by `ScriptEnd` | nothing | — |

### Interactions with Other Systems

| System | Gives to the core | Gets from the core |
|---|---|---|
| Match Setup & Roster | participants, teams, controller kinds, HP/damage scaling, round limit, Local initial overrides, seed, arena | initial `MatchState` |
| Information Visibility | filtering rules | `ViewFor(recipient)` projection |
| Ballistics, Field Effects | per-tick projectile and field rules | executed inside `Resolving` |
| Damage, Health & Elimination | hit/damage/elimination rules | pending hits, finalize order |
| Turn Delay Economy | delay costs, discount, next-actor rule | `Finalizing` step order |
| Tank Movement | move budget and collision rules | executed per turn tick on `MoveInput` |
| Items | item effects, validation (own turn, item left, one per turn) | `UseItem`, `Fire.itemSlot`; loadout and effects in `MatchState` |
| Destructible Terrain | crater, mound and fall rules | heightmap in `MatchState`, hashed; applied in the damage step |
| Defense Timing Judgement | `DefenseResults` (sources outside core) | defense phases with earliest hit tick |
| CPU AI | commands (think time, choice noise, field knowledge, item and landing-error draws and defense rolls from its own stream, held by the CPU controller outside `MatchState` — CPU AI Rule 3); uses the core as a solver (Rule 13 `TrialOutcome`, movement prediction); during its turn the authority waits at its next planned tick (Rule 13) | `ViewFor(cpu)`; stream seed derivation (F4) |
| Camera, Hit Feel & VFX, HUD, Audio | — | `FlightTimeline` and turn events to play back |
| Network Turn Sync (Alpha) | relays commands; carries each recipient's view, view hash, terrain hash and turn events | `ViewFor`, view hash; the full state and its hash stay on the server (Rule 10) |
| Practice Mode (Practice Range, Tutorial) | switch details, `PracticeSet` settings and draws | practice switches (Rule 15) |
| Replay (Alpha) | — | seed + setup + command log reproduce the match within one runtime and build; the player replay format is owned by Replay (PROVISIONAL) |

## Formulas

*(Proposed by systems-designer, 2026-11-12. Reference vectors are published values recalled from memory — the unit tests confirm them against reference C implementations before relying on them.)*

### F1. Simulation time from tick

The sim_time formula is defined as:

`sim_time_s = tick × DT`, with `DT = 1 / TICK_RATE_HZ`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| tick | int32 | 0 – (latest spawn delay + flight_tick_limit), plus satellite delays | calculated | Integer tick offset from launch; the only stored time value |
| TICK_RATE_HZ | int32 | 60 | constant | Fixed simulation rate (user decision 2026-11-12) |
| DT | double | 1/60 | constant | Seconds per tick; always the double literal `1.0/60.0` |
| sim_time_s | double | 0 – ≈61 (limit 3,600 + spawn delays) | calculated | Seconds, for display and second-based rule formulas; never stored, never accumulated |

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
| flight_tick_limit | int32 | 300–3,600 (default 1,500) | calculated | Tick (from the projectile's own launch) at which a still-flying projectile resolves `TickLimit`, 0 damage (Ballistics Rule 4); must exceed Ballistics `t_max` |

**Output Range:** 300–3,600 ticks (data clamped). Computed once at match-data load and stored as an integer; authoring it directly as a tick count is preferred.
**Example:** 25 s × 60 = 1,500 ticks (the prototype's 25 s was 3,000 steps at 120 Hz).

### F3. Random numbers — PCG32 (XSH-RR 64/32)

The pcg32_next formula is defined as:

`old = state; state = old × PCG_MULT + inc (mod 2^64); pcg32_next = rotr32((uint32)(((old >> 18) ^ old) >> 27), (uint32)(old >> 59))`

Seeding `pcg32_seed(initstate, initseq)`: `state = 0; inc = (initseq << 1) | 1; pcg32_next(); state += initstate; pcg32_next();`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| state | uint64 | 0 – 2^64−1 | calculated | Generator state (match stream: in `MatchState`, hashed; CPU streams: in the CPU controller) |
| inc | uint64 (odd) | odd values | calculated | Stream selector (match stream: in `MatchState`, hashed; CPU streams: in the CPU controller) |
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

**Output Range:** 0 to n−1; retry probability < 2^-16 for n ≤ 65,536; n = 0 asserts. Draw counts in contracts and ACs count `rand_unit` / `rand_range` / `rand_chance` **calls**; a retry inside one `rand_range` call is not an extra draw.
**Example:** n = 10,000 → threshold 7,296; r = 2,707,161,783 accepted → **1,783**.

The rand_chance formula is defined as:

`rand_chance(p_bp) = rand_range(10000) < p_bp`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| p_bp | int32 | 0–10,000 | data file (owned by the calling rule's GDD) | Probability in basis points — never a float compare |
| rand_chance | bool | false/true | calculated | Trial outcome |

**Output Range:** 0 bp always false, 10,000 bp always true.
**Example:** wind change (Field Effects `WIND_CHANGE_BP[1]`, 1:1) 4,500 bp; draw 1,783 → true.

### F4. Stream seed derivation (SplitMix64)

The stream_seed formula is defined as:

`mix64(z): z1 = (z ^ (z >> 30)) × 0xBF58476D1CE4E5B9; z2 = (z1 ^ (z1 >> 27)) × 0x94D049BB133111EB; mix64 = z2 ^ (z2 >> 31)`

`initstate_k = mix64(match_seed + (2k+1) × GAMMA)`, `initseq_k = mix64(match_seed + (2k+2) × GAMMA)`, then `pcg32_seed(initstate_k, initseq_k)`; `k = 0` match stream (in `MatchState`), `k = 1 + participant_index` CPU streams (held by CPU controllers, not in `MatchState` — Rule 9).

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
| p_axis_m | float32 | ±2,000 m | calculated | One position axis (finite — see Edge Cases) |
| POS_QUANTUM_M | double | 0.001 | constant | 1 mm grid; constant because changing it breaks stored hashes |
| q_axis | int32 | ±2,000,000 | calculated | Written to canonical bytes; −0.0 → 0 |

**Output Range:** no overflow in any arena. Float32 ULP is ~7.6 µm at 100 m, so 1 mm is far finer than gameplay radii (0.1–1 m) and far coarser than rounding noise. Same platform: noise is 0, quantization changes nothing. Cross-platform: values near a cell edge can still flip — harmless because clients always adopt server state (Rule 10). Other float fields (wind direction, field geometry) get quanta from their GDDs.
**Example:** 12.3456789 → 12,346; 12.3455 → 12,345 (float32 stores 12.34549999, so it is not a tie); 12.3445 → 12,344 (float32 12.34449959).

### F6. State hash (FNV-1a 64)

The state_hash formula is defined as:

`h_0 = FNV_OFFSET; h_{i+1} = (h_i ^ byte_i) × FNV_PRIME (mod 2^64); state_hash = h_len` over `canonical_bytes(MatchState)`

Canonical bytes (turn-boundary state only — Rule 3): little-endian fixed-width fields, no padding/strings/dictionary iteration, booleans u8, floats only as F5 integers — (1) header: format_version u16, core_version u32, turn_counter u32, rounds_completed u16, round_limit u16 (0 in a practice match), outcome u8 (0 none / 1 TeamWin / 2 Draw), winner u8 (team + 1; 0 = none), end_reason u8 (0 not ended / 1 Elimination / 2 RoundLimit / 3 Surrender / 4 PracticeExit / 5 ScriptEnd) — Damage Rule 13, phase u8, current_actor u8, participant_count u8, scaling_n u8 (= participant_count; 2 in a practice match — Match Setup Rule 14); (2) per participant ascending index: index u8, team u8, controller u8 (Human/Cpu/Target), character_id u16, qx/qy/qz i32, hp i32, max_hp i32, gauge i32, delay i32, last_acted_turn i32, acted_this_round u8, alive u8; (3) wind_level u8, wind_dir u16 (integer 0–359); field slot_count u8, then per slot in slot order: kind u8, state u8 (Active/Dormant), quantized centre x/z i32, spin u8, turns_left u8, telegraph u8 (none/move/vanish/appear/stays) + ghost x/z i32 + ghost spin u8 — values per Field Effects "Canonical encoding"; (4) arena bounds i32 × 6 (mm: xMin −128,000, xMax 128,000, zMin −128,000, zMax 128,000, yMin = KILL_Y −20,000, yMax = ARENA_MAX_HEIGHT 60,000 — Arena Rule 1b); (5) match stream RNG state u64 + inc u64 (CPU streams are not in `MatchState` — Rule 9); (6) per participant (23 bytes): distance moved this turn (mm, i32 — 0 at a turn boundary, kept for the layout), loadout 5 × (item_id u8, used u8), item-used-this-turn u8, active effects 4 × (effect_id u8, ends u8 — 0 = at the owner's next turn start, 1 = in the owner's next turn, after that turn's practice target shot or before its first action command is applied, whichever comes first — Practice Mode Rule 13) — the layout constant the F6 test checks records these widths; (7) practice settings: practice flag u8, unlimited-move u8, wind pin mode u8 (none/fixed/random every turn end) + level u8 + direction u16, field pin u8 per slot, defense practice u8 + shooter index u8, per participant set point qx/qz i32 and target state u8 (AtPoint/Deferred/Inactive — `Displaced` exists only inside the damage step) (all zero in a normal match — Practice Mode); (8) terrain heightmap, 257 × 257 u16 cm, row-major = 132,098 bytes (Destructible Terrain Rule 10). **Layout constant:** length = 132,171 + 71 × participants + 23 × field slots bytes (132,785 at 8 participants and 2 slots); ghost fields are always written, 0 when there is no telegraph, and a Dormant slot writes centre 0. Match configuration that is not rule state (`mode`, `guideMode`, display names, `cpuTier`) is not part of the canonical bytes (revised 2026-11-16, design review).

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| canonical_bytes | byte[] | ≈133 KB at 8 participants (≈0.7 KB of fields + 132,098-byte heightmap) | calculated | Canonical form (also snapshots/resync) |
| FNV_OFFSET | uint64 | 0xCBF29CE484222325 | constant | FNV-1a 64 offset basis |
| FNV_PRIME | uint64 | 0x00000100000001B3 | constant | FNV-1a 64 prime |
| state_hash | uint64 | any | calculated | Desync/replay/test fingerprint (not a security mechanism) |

**Output Range:** full uint64; accidental collision ≈ 2^-64; cost ≈ 0.3 ms per hash, dominated by the heightmap (Destructible Terrain).
**Example:** empty input → 0xCBF29CE484222325; byte 0x61 → 0xAF63DC4C8601EC8C.

### F7. Resolution performance budget

The resolution_budget formula is defined as:

`t_res_avg = T_solve × (1 − f_overhead) / N_trials`; `pt_avg_max = t_res_avg / c_pt`; `t_res_worst = P_max × flight_tick_limit × c_pt`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| T_solve | double (ms) | 500 | data file (CPU AI) | Compute allowed per CPU turn solve |
| f_overhead | double | 0.1–0.3 (0.2) | data file | Copies, scoring, bookkeeping |
| N_trials | int32 | 2,292 fixed, all tiers (cap 2,800) | data file (CPU AI) | Trial resolutions per CPU turn, everything included — CPU AI Rule 13 budget table (move prediction 33–41, move checks 490, main grid 1,058, other weapon 245, item candidates 450, full-projectile checks 3, sensitivity 4, previous-shot replay 1) |
| P_max | int32 | 24 | constant (most projectiles one `Fire` can have, split sub-shells included — 12-shot pattern × Dual Shot today; weapon data validation enforces it) | Worst real `Fire` |
| flight_tick_limit | int32 | 1,500 | calculated (F2) | See F2 |
| c_pt | double (ns) | 100–200 (150, benchmark) | calculated | One projectile-tick on Web/wasm incl. fields and 8-tank collision |
| t_res_avg | double (µs) | — | calculated | Average budget per trial |
| pt_avg_max | int32 | — | calculated | Affordable projectile-ticks per trial |
| t_res_worst | double (ms) | — | calculated | One full worst-case resolution |

**Output Range:** t_res_avg = 500 × 0.8 / 2,800 ≈ **143 µs**; at 150 ns, pt_avg_max ≈ **952**. Worst case 24 × 1,500 = 36,000 projectile-ticks = **5.4 ms** — acceptable for one real `Fire`, but 2,800 of them would take 15 s. Hence Core Rule 13: solver trials are outcome-only, allocation-free, lead-projectile-only and early-out. Assumes Unity Web IL2CPP→wasm, single-threaded, mid-range laptop Chrome/Edge; the reference devices (including a mobile browser) and the fallback ladder if c_pt misses its target are fixed by the performance ADR at Technical Setup. The core cannot read a clock (Rule 1): the caller (CPU AI) slices the solve by trial count. 500 ms is compute, not wall time: on the Web main thread the solve is sliced (~8 ms per frame ≈ 1 s wall at 60 fps) unless a worker is used; online matches run CPU AI on the server.
**Example:** lead-only trials averaging 300 ticks → 45 µs × 2,800 = 126 ms (inside); full 12-projectile trials → 1,512 ms (over).

## Edge Cases

- **If a projectile has not resolved by the flight tick limit**: it resolves as `TickLimit` at the limit tick (Ballistics Rule 4), with no damage. Guarantees `Resolving` always terminates.
- **If a command arrives from a participant who is not the current actor, or in the wrong state**: rejected with reason; state unchanged (Core Rule 5).
- **If `Fire` names the special weapon with gauge below full**: rejected. The client should never send it; the core still guards it.
- **If a command value is outside its integer range**: the command is rejected (Core Rule 5). **If a computed position becomes NaN or infinite mid-resolution**: that projectile resolves as `OutOfBounds` at that tick and a diagnostic event is emitted.
- **If pending hits share a tick**: applied by attacker index, then projectile index, then target index (Damage, Health & Elimination Rule 8(a) — a total order; one explosion hitting several tanks is ordered by target). Same input → same order.
- **If a defense phase is open and a judged participant's result never arrives** (disconnect, crash): the authority substitutes MISS after the window plus a grace period; the grace length is owned by Defense Timing Judgement (`DEF_GRACE_MS` = 2,000 ms, its Rule 13). The core only needs a complete result set.
- **If the actor is eliminated by its own shot**: finalize completes normally; next-actor selection skips eliminated participants.
- **If both teams lose their last participant in the same turn**: the core reports a draw outcome; the rule itself is owned by Damage, Health & Elimination.
- **If a team is eliminated on the turn that completes the last round**: elimination is checked before the round limit (Core Rule 8 order), so the elimination result stands.
- **If a command's turn tick is below the watermark or above the cap**: rejected, state unchanged (Core Rule 4a).
- **Test fixtures** (test arenas, test weapon data — Match Setup AC Rule 8, core AC F7 and the flight-termination ACs): loaded through a test-only loader that skips data and arena validation (test data may also override `flight_tick_limit`, set `round_limit` 0 — no round-limit check, as in a practice match — and disable the victory check for long-run tests). For damage tests the fixtures provide a `TestState` builder (HP, position, item effects, alive, Target state per participant; wind `windLevel`/`windDirDeg` — Arena & Level mirror AC), `InjectImpact(record)` (Ballistics impact records and Satellite Beam strike records alike), `ForceGrades(target → grade)` and `InjectCliffFall(target, turnTick, dropMm)` (it records the Anchor / Jump Pack state of the target's item effects in `TestState` at the call); Damage, Health & Elimination exposes its pure entries (F1, F2, CapEff, BuildPendingHits, ApplyDamageStep); they never ship. A projectile that reaches the flight tick limit ends with outcome `TickLimit` (Ballistics Rule 4). Weapon, arena and tuning validation also checks that `flight_tick_limit` exceeds the longest legitimate flight `t_max` (Ballistics F3: 1,134 ticks with the MVP extremes). Ballistics golden tests step a single projectile through the test entry `Step(p, v, weapon)` with no tank in the arena, and a segment harness tests one `p0 → p1` segment against terrain and spheres.
- **If a client's view hash differs from the server's view hash for that client**: the client replaces its view state with the server's and plays the server's events; the mismatch is logged with both hashes and the turn number. If only the terrain hash differs, the client requests a terrain snapshot (Core Rule 10).
- **If a replay was recorded by a different core version**: replay refuses to run and reports the version mismatch, rather than diverging silently.
- **If the CPU AI solver calls the core thousands of times per turn**: it runs on a copy of the state; the live `MatchState` and match RNG stream are untouched.

## Dependencies

**Upstream:** None. This is the Foundation layer.

**Downstream (depend on this system):**
- Information Visibility — consumes `ViewFor` hook; owns the filter rules.
- Ballistics, Field Effects — run inside `Resolving` on the core's tick.
- Damage, Health & Elimination — supplies hit rules; relies on the finalize order and pending-hit contract.
- Turn Delay Economy — supplies delay rules; relies on the finalize order.
- Tank Movement — `MoveInput` command, per-turn-tick stepping.
- Items — `UseItem`, `Fire.itemSlot`; loadout and effects in `MatchState`.
- Destructible Terrain — heightmap in `MatchState` and canonical bytes; applied in the damage step.
- Defense Timing Judgement — supplies `DefenseResults`; relies on the defense phase and earliest-hit tick.
- CPU AI — issues commands, uses the core as a solver on state copies, owns a private RNG stream.
- Camera, Contextual HUD, Hit Feel & VFX, Audio — play back `FlightTimeline` and turn events.
- Network Turn Sync (Alpha) — relies on commands, `ViewFor`, the view hash, the terrain hash and turn events. Replay (Alpha) — relies on commands, canonical state and the state hash.
- Practice Mode (`design/gdd/practice-mode.md`) — practice switch details and `PracticeSet` (Core Rule 15); used by Menus & Local Match Lobby (Practice Range) and Tutorial.

**Contracts this GDD defines for its dependents (provisional until each GDD confirms):**
- Integer HP/gauge/delay/damage; `maxHp = floor(5000 × hpBp / (N × 10000))` (owned by Match Setup, confirmed) (Core Rule 14).
- Trial-mode API for CPU AI (Core Rule 13).
- Command set, turn-tick contract and validation (Core Rules 4–5).
- `FlightTimeline` + pending-hit shape (Core Rule 6).
- Finalize order (Core Rule 8).
- RNG stream ownership and draw order (Core Rule 9).
- Authority, view state and hashes (Core Rules 10, 12).
- Practice switches (Core Rule 15; details in Practice Mode).

## Visual/Audio Requirements

None directly. The core emits events; Hit Feel & VFX, Camera and Audio decide how they look and sound.

## Game Feel

None directly. Requirement on consumers: presentation may stretch or pause playback (hit stop, slow motion) but must play every timeline event in tick order, and must not apply hit stop or slow motion on a judging device before its judgement is settled (input or window close — Defense Timing Judgement Rules 10, 11a).

## UI Requirements

None directly. Contextual HUD reads state through `ViewFor(localParticipant)`.

## Cross-References

- `design/gdd/game-concept.md` — Combat Rules table (all numbers executed by this core)
- `design/gdd/systems-index.md` — Information Visibility decision (2026-11-12)
- `production/gate-checks/2026-11-12-concept-to-systems-design.md` — TD determinism concern
- `.claude/docs/technical-preferences.md` — pure C# rules assembly, PhysX not used for flight
- `prototypes/vector-duel-concept/prototype.html` — reference behaviour (120 Hz there; 60 Hz here)
- `design/gdd/practice-mode.md` — practice switch details (Rule 15)

## Acceptance Criteria

*(Proposed by systems-designer, adjusted for the 2026-11-12 rule decisions.)*

**Core Rule 1 — Assembly boundary**
- **GIVEN** `VectorDuel.Simulation.asmdef`, **WHEN** CI inspects it, **THEN** `noEngineReferences` is `true` and `references` contains no Unity/engine assembly.
- **GIVEN** the core source, **WHEN** compiled with `dotnet build` with no Unity DLLs available, **THEN** it builds with 0 errors.
- **GIVEN** the core source, **WHEN** checked by a banned-API analyzer (symbol-based, run in `dotnet build` and in Unity — not a text regex) for `UnityEngine`, `Mathf`, `MathF`, any `System.Math` member outside `DetMath`, `System.Numerics`, `System.Random`, `DateTime`, `Stopwatch`, `Environment`, `Guid`, `System.Threading`, `Task`/`async`, `System.IO`, culture-dependent parse/format, `string.GetHashCode`, enumeration of `Dictionary`/`HashSet` in rule code, `Array.Sort`/`List.Sort` without a total-order comparer, and mutable `static` fields, **THEN** there are 0 findings (math goes through `DetMath`).

**Core Rule 2 — Fixed tick, presentation independence**
- **GIVEN** a recorded 20-turn match, **WHEN** played at 1.0×, with hit stop + 0.25× slow motion on every impact, and with a 10 s pause in every flight, **THEN** all per-turn hashes are equal and every `FlightTimeline` has identical event ticks.
- **GIVEN** tick 1,500, **WHEN** sim time is computed, **THEN** it equals 25.0 exactly, and no code path accumulates DT (code review checklist).

**Core Rule 3 — Match state and canonical form**
- **GIVEN** 1,000 random setups, **WHEN** each state is serialized → deserialized → serialized, **THEN** the byte arrays and hashes are equal.
- **GIVEN** the same 4 participants added in order 3,0,2,1 and 0,1,2,3, **WHEN** canonical bytes are produced, **THEN** they are identical.

**Core Rule 4 — Command set, pre-aim**
- **GIVEN** the public API, **WHEN** command types are listed by reflection, **THEN** exactly `MoveInput`, `Fire`, `UseItem`, `SkipTurn`, `Timeout`, `DefenseResults`, `Surrender`, `ScriptEnd`, `PracticeSet` exist, plus the authority entry `AdvanceTo`.
- **GIVEN** a match where the local client changes pre-aim 500 times during enemy turns, **WHEN** compared with the same match without pre-aim, **THEN** per-turn hashes are equal.
- **GIVEN** a standard-frame tank (budget 20 m) and a `MoveInput` held until the budget is spent, **WHEN** stepped, **THEN** the tank stops with distance moved = 20,000 mm and later ticks move it 0 mm; **GIVEN** a `MoveInput` with `dirDeg` 360, or any command with a `turnTick` below the watermark `W` (`TickBackwards`) or above 1,800 (`TickAboveMax`), **THEN** it is rejected with state unchanged.
- **GIVEN** a standard-frame tank on flat ground, `MoveInput(t = 0, dir 0)` then `Fire(t = 60)`, **WHEN** applied, **THEN** the shot is launched from the position reached after exactly 60 ticks of stepping (8,000 mm — Tank Movement F1), identically over 100 runs and when the same log is replayed.
- **GIVEN** `AwaitingCommand(actor 0)` after 12 m of movement, **WHEN** the authority issues `Timeout(0, 1,800)`, **THEN** the state goes to `Finalizing` and the actor's turn cost is the move cost plus `COST_TIMEOUT`; **GIVEN** `Timeout` naming participant 1, **THEN** it is rejected.
- **GIVEN** a `MoveInput` that drives the actor off the stage, **WHEN** the authority calls `AdvanceTo` past the ring-out tick with no further command, **THEN** the state goes to `Finalizing` without a `Fire`, the actor is eliminated with kind `RingOut`, and the turn cost is the move cost only.
- **GIVEN** `MoveInput(t = 0)` toward the edge reaching it at tick 50, then `Fire(t = 100)`, **WHEN** applied, **THEN** the turn ended at step 50, the `Fire` result is `TurnEnded` and is not logged, the log holds `Advance(51)`, and replaying the log gives the same hashes.
- **GIVEN** `AdvanceTo(60)` was called, **WHEN** `Fire(t = 30)` arrives, **THEN** it is rejected `TickBackwards` and the bytes are unchanged.
- **GIVEN** a tank still moving at tick 200, **WHEN** `Surrender` is applied, **THEN** the log holds `Advance(W)` then `Surrender`, and replaying it with `AdvanceTo` called every tick, every 4 ticks, or never gives the same `Ended` hash.
- **GIVEN** a Local tutorial match in `AwaitingCommand` or `AwaitingDefense`, **WHEN** `ScriptEnd` is applied, **THEN** the state is `Ended` with reason `ScriptEnd`, no outcome and no pending hit applied; **GIVEN** an Online match, **THEN** `ScriptEnd` is rejected `ModeNotAllowed`.
- **GIVEN** a Local match in `AwaitingCommand`, `AwaitingDefense` or mid-turn, **WHEN** the human participant submits `Surrender`, **THEN** the state is `Ended`, the outcome is a loss for that participant's team with reason `Surrender`, and no pending hit was applied.

**Core Rule 5 — Validation**
- **GIVEN** `AwaitingCommand(actor=0)`, **WHEN** each of: `Fire` from participant 1, `Fire` angle 891 (above 89.0°), azimuth 3600, power 1001, power 49, `UseItem` azimuth 3600 (→ `ValueOutOfRange`), `UseItem` Position Swap with `targetIndex` 9 in a 2:2 (→ `ValueOutOfRange`) or naming self / an enemy / a 1:1 (→ `ItemUnavailable`), `Fire(special)` with gauge 1 below full, a second `UseItem` in one turn is submitted, **THEN** they return `NotActor`, `ValueOutOfRange` (× 4), `WeaponUnavailable` (gauge 9,999) and `ItemUnavailable` respectively, and canonical bytes are unchanged (one test case per input).
- **GIVEN** `AwaitingDefense(f)`, **WHEN** `DefenseResults` for another flightId arrives, **THEN** it is rejected `UnknownFlight`.
- **GIVEN** `AwaitingDefense`, **WHEN** a `MoveInput` or `Fire` from the attacker is submitted, **THEN** it is rejected `WrongPhase` and canonical bytes are unchanged.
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
- **GIVEN** two same-tick pending hits on one target from projectiles 3 and 1 of one flight, **WHEN** finalized, **THEN** projectile 1's applies first, identically over 100 runs.
- **GIVEN** tracing on, **WHEN** a non-final turn finalizes, **THEN** the logged order is exactly damage/elimination → gauge → hit-discount → victory → round step → round-limit → turn+1 → wind roll → field lifecycle → next actor → normalization → turn start.
- **GIVEN** a turn that eliminates a team and also completes the last round, **WHEN** finalized, **THEN** the outcome is the elimination victory, and turn+1, wind roll, field lifecycle, next-actor and turn-start steps did not run (match stream draw count unchanged by that turn end).
- **GIVEN** a spread whose first hit eliminates target D, **WHEN** finalized, **THEN** D's later hits in that flight deal 0 damage and add no gauge or hit-discount credit.
- **GIVEN** a 1:1 match with round limit 25, **WHEN** the `Finalize` that completes round 25 runs, **THEN** the match ends with reason `RoundLimit`; after round 24 it does not.
- **GIVEN** a 1:1 round in which A skips three times in a row (consecutive turns) before B acts once, **WHEN** B's turn finalizes, **THEN** rounds completed rose by exactly 1 over those four turns.
- **GIVEN** a participant with an active Shield (ends "at the start of my next turn"), **WHEN** its next turn starts, **THEN** the shield is gone, its distance moved is 0 and its item-used flag is clear before any command.

**Core Rule 9 — Randomness ownership**
- **GIVEN** seed S and a CPU solver stub running X trials, **WHEN** a 20-turn match is played with X = 0 and X = 1,000, **THEN** stream 0 state and per-turn hashes are equal.
- **GIVEN** seed S, **WHEN** k turn ends pass, **THEN** stream 0 equals a reference PCG32 (stream 0) advanced by exactly the setup draws Match Setup Rule 10 lists plus, for each of the k turn ends, the wind and field-lifecycle draws Field Effects Rule 16 lists (counted as `rand_*` calls by a debug draw log — F3).
- **GIVEN** full presentation of one turn, **WHEN** the match stream state and every CPU controller's stream state are compared before and after presentation, **THEN** they are unchanged.
- **GIVEN** a recorded Local match with 3 CPUs, **WHEN** it is replayed in the same build from seed + setup + command log alone, with no CPU controllers running, **THEN** every per-turn hash equals the recording.

**Core Rule 10 — Authority** *(online parts PROVISIONAL; tested at MVP through an in-process loopback harness — an authority core and a view-state client instance in one process; packet-level checks move to Network Turn Sync at Alpha)*
- **GIVEN** the loopback harness and a view state whose tank at x = 10.0002 m was altered by +5 m, **WHEN** the turn result and `ViewFor(p)` are applied, **THEN** the view canonical bytes equal the authority's `ViewFor(p)` bytes and one mismatch log line holds both view hashes and the turn number.
- **GIVEN** a view whose tank is at x = 10.0004 m while the authority's is at 10.0002 m (both quantize to 10,000), **WHEN** the turn result arrives, **THEN** the view hashes are equal and the client still adopts the authority's bytes.
- **GIVEN** `ViewFor(team A participant)` serialized as a per-turn message, **WHEN** inspected, **THEN** it contains no RNG stream state, no match seed, no full-state hash, no team B gauge or delay, and no heightmap section.
- **GIVEN** a view-state terrain that differs from the authority's in one cell by 1 cm, **WHEN** the turn result arrives, **THEN** the terrain-hash mismatch is logged, a terrain snapshot is requested and applied, and afterwards the heightmap bytes are equal.
- **GIVEN** 1,000 recorded matches, **WHEN** each is replayed twice in the Editor, and once each in the same Web build in Chrome and in Firefox, **THEN** every per-turn hash is equal within the Editor pair and between the two browsers. Editor-to-Web equality is not required.

**Core Rule 11 — Information filtering**
- **GIVEN** `ViewFor(team A participant)`, **WHEN** inspected for a team B participant, **THEN** it and the recipient's roster projection together contain exactly the Public rows of Information Visibility Rule 3 for that participant — index, team, characterId, position, alive, HP, max HP, `lastActedTurn`, item-used flag and barrel orientation at 1° from `ViewFor`; display name and controller kind from the roster projection (Match Setup Rule 12) — and none of the Team or Self rows; **AND** it contains no RNG stream state for any stream.
- **GIVEN** a CPU on team A, **WHEN** a hidden team B field (gauge or delay) changes with everything else equal, **THEN** the CPU's command is identical over 100 runs, and the CPU AI assembly cannot reference `MatchState` (compile check).

**Core Rule 12 — State hash**
- **GIVEN** a new match, **WHEN** `Setup` completes, **THEN** a setup hash is produced; **WHEN** each turn finalizes, **THEN** exactly one hash is produced and recorded in the turn result.

**Core Rule 13 — Trial mode**
- **GIVEN** the reference scenario (4:4, CPU tier 8, arrow archetype, tornado and amplifier Active) on the reference laptop of the performance ADR (until it exists: the developer's laptop, latest Chrome, Web Release build, IL2CPP), **WHEN** one CPU turn runs the solver in trial mode with `N_trials` forced to 2,800 by a test override (all tiers use 2,292), **THEN** the summed trial compute is ≤ 500 ms (measured by the caller, which slices at ≤ 8 ms per frame — CPU AI Rule 4a).
- **GIVEN** the same solve in an EditMode test and in `dotnet test`, **WHEN** run, **THEN** the whole solve, including the rebuild from `ViewFor`, allocates 0 bytes on the managed heap (`Is.Not.AllocatingGCMemory()` / `GC.GetAllocatedBytesForCurrentThread()` delta = 0).

**Core Rule 14 — Number types**
- **GIVEN** a 3:3 match (N = 6) with standard, light and heavy frames present, **WHEN** set up, **THEN** their max HP is 833, 708 and 958 (integers), and HP, gauge, delay and damage fields are integers in canonical bytes.

**Core Rule 15 — Practice switches** *(behaviour of each switch is verified by the Practice Mode acceptance criteria)*
- **GIVEN** a non-practice match, **WHEN** any `PracticeSet` is submitted, **THEN** it is rejected and canonical bytes are unchanged.
- **GIVEN** a practice match and a normal 1:1 match with the same seed and shots, **WHEN** finalize steps are traced, **THEN** they differ only in switches (a)–(h).

**Edge case — flight termination**
- **GIVEN** 10,000 valid `Fire` commands generated from fixed fuzz seed S, **WHEN** resolved, **THEN** every projectile has a terminal event at tick ≤ its spawn tick + `flight_tick_limit` (a Dual Shot second shell spawns 30 ticks later).
- **GIVEN** test weapon data with gravity 0, fired straight up with wind 0, **WHEN** resolved, **THEN** the projectile resolves `TickLimit` at tick 1,500 (from its launch) with 0 pending hits.

**Edge case — missing defense result**
- **GIVEN** an open phase, **WHEN** the authority substitutes MISS for an absent participant, **THEN** the hash equals a run where MISS was submitted explicitly.

**F1** — **GIVEN** ticks 1,500 and 37, **WHEN** sim time is computed, **THEN** 25.0 and 0.6166666666666667.
**F2** — **GIVEN** 25 s, **WHEN** data loads, **THEN** 1,500 ticks; **GIVEN** 4 or 61 s, **THEN** a data validation warning and the value clamped to 300 / 3,600.
**F3** — **GIVEN** `pcg32_seed(42, 54)`, **WHEN** 6 draws are taken in the Editor, the Web build and `dotnet test`, **THEN** they equal the reference vector; **GIVEN** draw 0xFFFFFFFF, **THEN** rand_unit = 0.99999994; **GIVEN** 10,000,000 draws, **THEN** all rand_unit ∈ [0,1); **GIVEN** n = 10,000, **THEN** draw 7,295 is rejected and 2,707,161,783 → 1,783; **GIVEN** `pcg32_seed(42, 54)` and 6,000,000 `rand_range(6)` draws, **THEN** chi-square (5 dof) ≤ 15.09.
**F4** — **GIVEN** seed 0, **THEN** initstate_0 = 0xE220A8397B1DCDAF and initseq_0 = 0x6E789E6AA1B965F4 (confirmed against reference C); **GIVEN** 10,000 random seeds, **THEN** the 18 values per match are distinct.
**F5** — **GIVEN** 12.3456789, 12.3455, 12.3445, −0.0 m, **THEN** 12,346, 12,345, 12,344, 0; **GIVEN** x = 10.0002 m moved +0.0002 m, **THEN** hash unchanged; moved +0.002 m, **THEN** hash changed.
**F6** — **GIVEN** empty input and byte 0x61, **THEN** 0xCBF29CE484222325 and 0xAF63DC4C8601EC8C; **GIVEN** an 8-participant state, **THEN** canonical length equals the documented layout constant.
**F7** — **GIVEN** the Web build on the reference laptop (Chrome), **WHEN** a fixed-seed set of flights with 8 tanks, tornado and amplifier Active and low terrain-hugging trajectories, totalling ≥ 10,000,000 projectile-ticks, is benchmarked in one run, **THEN** c_pt = total time ÷ total ticks ≤ 150 ns; **GIVEN** test weapon data firing 24 projectiles that all fly to `flight_tick_limit` (gravity 0, straight up) with 8 tanks and both fields Active, **THEN** resolution ≤ 6 ms.

## Open Questions

- **Numeric type** — float with server authority (decided) vs fixed-point. Revisit only if same-platform determinism tests fail or client prediction mismatches are frequent → ADR in Technical Setup.
- **`DetMath` source** — own implementations vs a vetted deterministic math library → ADR.
- **Re-validate prototype tuning at 60 Hz** — the prototype ran at 120 Hz; ballistics/tornado numbers change slightly with the step size (Ballistics, Field Effects GDDs).
- **CPU solve placement** — Web main thread (sliced, ≈1 s wall) vs worker for offline matches; online CPUs run on the server (CPU AI GDD).
- **Server runtime** — .NET version and hosting are not chosen; the core must target a C# language level both Unity 6.6 and the server support → ADR.
- ~~Position quantization~~ — 1 mm evaluated in F5 (accepted).
- **`Surrender` online** — whether a single player's surrender ends the match for the team, needs a team vote, or converts the slot to a CPU → Network Turn Sync (Alpha).
- ~~Practice rule details~~ — resolved 2026-11-13 (user decisions) and moved to Practice Mode.
- **Online contract (PROVISIONAL, Alpha)** — view-hash content; terrain sync (resolved 2026-12-02: Destructible Terrain F2/F4 are integer functions of quantised impact records and commands; cross-runtime float equality of the inputs remains part of the numeric-type ADR); seed secrecy (PCG32 is not cryptographic and stream outputs are visible through spawns and wind — consider a server-secret CSPRNG before Alpha, security review); version and data-hash handshake; mid-turn sync messages; `Forfeit` / `SetController` for disconnects → Network Turn Sync.
- **Replay format** — authoritative per-turn record vs re-simulation (Rule 10) → Replay GDD. A replay corpus for the cross-browser AC must be generated in the same Web build; Safari and the PC macOS universal binary (FMA contraction) are open risks.
- **Cross-runtime guide accuracy** — no AC yet measures the server-vs-Web landing difference (Pillar 1 "looked right lands right"); spike before Alpha → numeric type ADR.
- **Dual build, data pipeline and data hash, Web test harness, reference devices, trial-context API, local turn clock** → Technical Setup ADRs.
- ~~Turn-tick upper bound~~ — `TURN_TICK_MAX` = 1,800 (Rule 4a).
