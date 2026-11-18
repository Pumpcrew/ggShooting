# Damage, Health & Elimination

> **Status**: In Review
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 3 (Every Hit Lands Hard), Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)

## Summary

This system turns impacts into HP loss and decides who is out and who wins. A direct hit
deals the weapon's full scaled damage; nearby tanks take splash that fades to 50% at the
edge of the blast (prototype rule, user decision 2026-11-12). All damage math is integer.
A team with no tank left loses; if both teams lose their last tank on the same turn, the
match is a draw (user decision 2026-11-12); at the round limit, the higher team HP wins.

> **Quick reference** — Layer: `Gameplay` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Ballistics, Match Setup & Roster`

## Overview

Every shot in VECTOR DUEL ends in this system. Ballistics reports where each projectile
ended; this GDD decides which tanks are hurt and by how much, builds the **pending hits**
that the core holds until defense judgement is in, and then — in `Finalize` — applies them,
runs terrain craters and fall damage in the right place, marks eliminations and checks for
victory. It owns: the explosion damage formula and splash falloff, the integer rounding of
the ×20/N damage scale, friendly fire, the elimination rule, the victory and draw rules, and
the round-limit decision. It does not own the defense windows (Defense Timing Judgement), the
gauge (Special Gauge) or the delay discount (Turn Delay Economy); it hands them damage
events.

## Detailed Design

### Core Rules

**Hits**

1. **Explosion sources.** Each Ballistics impact record with `explodes = true` (Ballistics Rule 10; always of kind `Tank` or `Terrain`) is one
   explosion at the impact point with the weapon's base damage `B` (integer) and explosion
   radius `R` (from Character & Weapon Archetypes). A satellite beam strike is one explosion
   at the beam's ground point (owned by Archetypes). `OutOfBounds`, `TickLimit`, satellite marker and teleport-shell records
   (`explodes = false`) make no explosion.
2. **Who is hit.** For each explosion, every alive tank (except an `Inactive` practice target — Practice Mode Rule 10) is tested with its centre point
   `c = (x, y + TANK_CENTER_Y, z)` (`TANK_CENTER_Y` = registry `tank_hit_center_y`, 1.5 m above its ground position, same as Ballistics'
   hit sphere):
   - the tank named by a `Tank` impact takes a **direct hit**: falloff 100%;
   - any other tank with distance `d = |c − impact| < R + INNER_FULL_M` takes **splash**
     with falloff F1 (100% within `INNER_FULL_M` = 2 m, down to 50% at the edge);
   - otherwise nothing.
3. **Friendly fire.** Every explosion hurts every tank in range, including the shooter and
   allies (concept rule). Damage to self or allies is the same formula.
4. **Pending hits.** At `Fire`, each (explosion, tank) pair from Rule 2 becomes a pending hit
   `{target, attacker, tick, base, falloffBp, amplified, kind}`, kept until `Finalize` (core
   Rule 6). Its final damage needs the target's defense grade, so it is computed in
   `Finalize` (F2).
5. **Defense judgement.** A pending hit on a target other than its attacker uses the target's
   judgement grade for that flight (core Rule 7): multiplier `defenseBp` from Defense Timing
   Judgement (MVP: PERFECT 5,000, GREAT 7,500, MISS 10,000). Self-hits use 10,000.
6. **Amplifier.** An amplified projectile (Field Effects Rule 14) multiplies its explosion
   damage by `AMP_DAMAGE_BP` = 15,000 bp (×1.5), inside F1 — no float enters the HP path.
7. **Integer damage.** All factors are integers or basis points; damage is one int64 product
   rounded half-up once at the end (F2), with a minimum of 1 for any pending hit whose result
   is > 0 before rounding. No float enters the HP path.

**Finalize damage step** (the first step of core Rule 8, expanded here)

8. **Order inside the step:**
   (a) apply pending hits in core order (tick, attacker index, projectile index). Each one:
       if the target's HP is already 0, drop it (no damage, no credit); otherwise
       `dealt = min(damage, hp)`, `hp −= dealt`, and record a damage event;
   (b) apply the turn's craters and mounds (Destructible Terrain Rules 4, 6);
   (c) apply shockwave pushes in impact order (Character & Weapon Archetypes #11) to tanks
       with HP > 0 — Fortress rules: pushed tanks move horizontally, then fall like any tank;
   (d) **ring-out**: every tank with HP > 0 whose centre is outside the stage footprint loses
       all remaining HP (`dealt = hp`, kind `RingOut`, never judged, credited to the shooter
       whose push moved it, or Self if it drove off) — user decision 2026-11-12: falling off
       the stage edge or out of the arena is always elimination;
   (e) settle every tank with HP > 0 (not an `Inactive` practice target, and in practice not a tank that left the stage in (d) — Practice Mode Rule 10) and apply fall damage (Destructible Terrain Rules 7–8);
       cliff falls recorded during this turn's movement (Tank Movement Rule 7, credited Self)
       are applied here too, before crater falls; fall damage is recorded as a damage event of
       kind `Fall`, never judged;
   (f) every tank with HP 0 is **eliminated** (`alive = false`), in ascending index.
9. **Damage events.** Each event is `{target, creditTo, dealt, kind (Direct / Splash / Beam /
   Fall / RingOut), relation (Enemy / Ally / Self), grade, amplified}`. `relation` compares `creditTo`'s
   team with the target's team. Special Gauge and Turn Delay Economy read only these events.
   `dealt` is what the HP actually lost (overkill is not counted).
10. **Elimination.** An eliminated tank is removed from play: no collision, no turns, no
    defense phases, no further damage; its wreck stays as a visual only and does not block
    shots. HP never regenerates and max HP never changes during a match.

**Outcome**

11. **Victory check** (after the damage step and the gauge and hit-discount steps, core Rule 8):
    count teams that have at least one alive tank.
    - exactly one → that team **wins**;
    - zero → **draw** (both teams lost their last tank in the same turn);
    - two → continue.
12. **Round-limit decision.** If the match reaches the round limit (core Rule 8; counted in rounds since 2026-11-13) without a
    victory, compare each team's **HP ratio** = sum of current HP / sum of max HP (eliminated
    count 0 current HP but keep their max HP). The higher ratio **wins**; equal → **draw**.
    Ratios are compared exactly by integer cross-multiplication. (Revised 2026-11-12: frame
    classes make team max HP totals differ — Character & Weapon Archetypes Rule 4.)
13. **Results record.** `Ended` stores `outcome (TeamWin / Draw)`, the winning team (if any),
    the reason (`Elimination` / `RoundLimit` / `Surrender` — local surrender, Menus Rule 8, added 2026-11-12 / `PracticeExit` — practice only, no outcome, nothing recorded, Practice Mode Rule 8 / `ScriptEnd` — Local tutorial script, no outcome, nothing recorded, core Rule 4), and per-participant totals (dealt to enemies,
    dealt to allies/self, taken), for the results screen and ranking.

**Information**

14. Current HP is **Public** (Information Visibility). Damage events are Public after
    `Finalize` (core). Pending-hit damage numbers are not shown before judgement.

### States and Transitions

| Tank state | Entered by | Exits to |
|---|---|---|
| `Alive` | setup | `Eliminated` (HP 0 at step 8d) |
| `Eliminated` | step 8d | — (until the match ends) |

| Match outcome | Entered by |
|---|---|
| `TeamWin(team, Elimination)` | Rule 11 |
| `Draw(Elimination)` | Rule 11, no team alive |
| `TeamWin(team, RoundLimit)` / `Draw(RoundLimit)` | Rule 12 |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | pending-hit contract, finalize order, HP/alive in `MatchState` |
| Ballistics | impact records (kind, point, struck tank, amplified) |
| Match Setup & Roster | `maxHp`, `damageScale` numerator/denominator, team list |
| Destructible Terrain | craters (8b) and fall damage (8c) inside the damage step |
| Field Effects | amplified flag, `AMP_DAMAGE_BP` |
| Defense Timing Judgement | grade → `defenseBp`; one grade per target per flight |
| Character & Weapon Archetypes | `B`, `R`, beam ground point per weapon |
| Special Gauge | reads damage events (enemy `dealt`) |
| Turn Delay Economy | reads damage events (hit discount: Enemy → −20%, else Ally/Self → −10%) |
| Contextual HUD, Hit Feel & VFX | damage numbers, HP bars, elimination feedback, results screen |
| Ranking (Alpha) | reads results record |

## Formulas

The splash_falloff formula is defined as:

`falloffBp = 10000` for a direct hit or `d ≤ INNER_FULL_M`; otherwise `falloffBp = 10000 − round(5000 × (d − INNER_FULL_M) / R)` for `d < R + INNER_FULL_M`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| d | float32 (m) | 0–(R + 2) | calculated | Distance from impact to tank centre |
| INNER_FULL_M | float32 (m) | 2.0 | data file | Full-damage inner radius |
| R | float32 (m) | 3–12 | data file (weapon) | Explosion radius |
| falloffBp | int32 | 5,000–10,000 | calculated | Splash factor in basis points (computed once per pending hit at `Fire`, stored) |

**Output Range:** 10,000 (≤ 2 m) to 5,000 (at R + 2 m); beyond that no hit. Stored as an integer, so later math is exact.
**Example:** R = 7, d = 5.5 → 10000 − round(5000 × 3.5 / 7) = 7,500.

The hit_damage formula is defined as:

`damage = max(1, roundHalfUp( B × NUM × falloffBp × ampBp × defenseBp × itemAtkBp × itemDefBp / (N × 10⁴ × 10⁴ × 10⁴ × 10⁴ × 10⁴) ))`, computed with a 128-bit intermediate (or two-step int64 with exact rational reduction)

(Item factors added 2026-11-12 — Items GDD: `itemAtkBp` 13,000 for 파워 업 else 10,000; `itemDefBp` 7,000 when the target has an active 실드 and the hit is not Fall/RingOut, else 10,000. 빅 붐 multiplies the weapon's R by 1.5 before splash falloff.)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| B | int32 | 5–60 | data file (weapon) | Base damage per projectile |
| NUM | int32 | 20 | data file (Match Setup) | Damage-scale numerator (`damageScale = NUM / N`) |
| N | int32 | 2–8 | calculated (Match Setup) | Participant count used for scaling (`scalingN` in `MatchState`; 2 in a practice match — Match Setup Rule 14) |
| falloffBp | int32 | 5,000–10,000 | calculated (F1) | Splash factor |
| ampBp | int32 | 10,000 / 15,000 | calculated (Field Effects) | Amplifier |
| defenseBp | int32 | 5,000 / 7,500 / 10,000 | calculated (Defense Timing) | Judgement result |
| damage | int32 | 1–900 | calculated | HP to remove before overkill clamp |

`roundHalfUp(p / q) = (2p + q) / (2q)` in integer division. Max numerator 60 × 20 × 10⁴ × 1.5·10⁴ × 10⁴ = 1.8·10¹⁵ < 9.2·10¹⁸ (int64 safe).
**Output Range:** 1:1 Titan special (B 55) direct + amplified + MISS = 55 × 10 × 1.5 = 825; worst case B 60 → 900. Minimum 1.
**Example:** 1:1, Titan Heavy Shell B 28, splash 7,500, no amp, GREAT → 28 × 20 × 7500 × 10000 × 7500 / (2 × 10¹²) = 157.5 → **158**.

The team_hp formula (round limit) is defined as:

`teamHp(t) = Σ hp(i)`, `teamMax(t) = Σ maxHp(i)` over team t; A wins if `teamHp(A) × teamMax(B) > teamHp(B) × teamMax(A)` (int64)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hp(i) | int32 | 0–maxHp | calculated (state) | Current HP |
| teamHp | int32 | 0–11,500 | calculated | Team current HP total |
| teamMax | int32 | 4,248–11,500 | calculated | Team max HP total (frame classes) |

**Output Range:** ratio 0–1. Higher wins; equal → draw.
**Example:** 1:1, A heavy 900/2,875 (31.3%) vs B light 700/2,125 (32.9%) → 900 × 2,125 = 1,912,500 < 700 × 2,875 = 2,012,500 → **B wins** despite less HP.

## Edge Cases

- **If one explosion directly hits tank A and splashes tank B**: two pending hits; A at 100%, B by F1.
- **If a spread puts several explosions on one target**: each is its own pending hit; all use the one judgement grade for that flight (core Rule 7).
- **If the shooter is in its own blast**: self-hit, not judged (defenseBp 10,000), credited as Self.
- **If an earlier hit in the same finalize already took a target to 0**: later hits on it are dropped (Rule 8a) — no event, no credit.
- **If a tank survives the explosions with 1 HP and then falls**: fall damage can eliminate it in 8c; it is credited to the crater's shooter.
- **If the actor eliminates itself and the last enemy in the same turn**: zero teams alive → draw only if its own team has no other alive tank; otherwise its team wins.
- **If the last tank of each team dies to the same turn's fall damage**: draw (Rule 11 runs after 8c).
- **If rounding gives 0** (tiny factors at 4:4): the minimum of 1 applies, so every hit is visible.
- **If a hit's factors produce exactly .5**: rounds up (half-up), same on every platform (integer math).
- **If the round limit is reached on a turn that also eliminates a team**: the elimination result stands (core Rule 8 order: victory check first).

## Dependencies

**Upstream:**
- Deterministic Simulation Core — pending hits, finalize order, `MatchState`.
- Ballistics — impact records.
- Match Setup & Roster — maxHp, damage-scale numerator, N, teams.

**Downstream:**
- Defense Timing Judgement — supplies `defenseBp`; reads pending-hit targets/ticks.
- Special Gauge, Turn Delay Economy — read damage events.
- Destructible Terrain — runs inside this damage step.
- Contextual HUD, Hit Feel & VFX, Ranking, Results.

**Changes this GDD requires elsewhere:** none. (Core Rule 8 already names this step first;
Destructible Terrain Rule 9 matches step 8.)

## Visual/Audio Requirements

- Damage numbers per hit, coloured by relation (enemy hit / friendly fire / self) and grade.
- Elimination: tank explodes to a wreck, a strong hit stop (Hit Feel), and a team counter update.

## UI Requirements

- HP bars for every tank (Public), with team colours.
- Results screen: outcome, reason, per-participant totals (Rule 13).
- Round-limit result shows both team HP sums.

## Game Feel

- Splash should still feel like a real hit (minimum 50%) — the prototype found this keeps near misses meaningful (Pillar 3).

## Cross-References

- `design/gdd/deterministic-simulation-core.md` — Rules 6–8, 14
- `design/gdd/destructible-terrain.md` — Rules 6–9
- `design/gdd/field-effects.md` — Rule 14
- `design/gdd/match-setup-roster.md` — max_hp, damage_scale

## Acceptance Criteria

**Rules 1–2 / splash_falloff**
- **GIVEN** an explosion with R = 7, **WHEN** tanks are at d = 1.5, 5.5, 8.9 and 9.1 m, **THEN** their falloffBp is 10,000, 7,500, 5,071 and no hit.
- **GIVEN** a `Tank` impact on tank A, **THEN** A's falloffBp is 10,000 whatever the distance to its centre.

**Rule 7 / hit_damage**
- **GIVEN** 1:1, B 28, falloff 7,500, no amp, GREAT, **WHEN** finalized, **THEN** damage is 158.
- **GIVEN** the same inputs on Editor, Web and server, **THEN** damage is identical (integer path; a code check finds no float in the HP path).
- **GIVEN** 4:4, B 5, falloff 5,000, PERFECT, **THEN** damage is round(3.125) = 3; and for any factors giving a result > 0 but < 0.5, damage is 1.

**Rule 3, 5**
- **GIVEN** a shot that splashes its own shooter and an ally, **THEN** the shooter's hit uses defenseBp 10,000 (no judgement), the ally's hit uses the ally's grade, and both events have relation Self / Ally.

**Rule 8 — Finalize order**
- **GIVEN** tank T with 100 HP hit for 80 and then its ground dropped 6 m in 1:1, **WHEN** finalized, **THEN** T takes 80 then 200 fall damage capped to 20 dealt, and is eliminated at step 8d with the fall credited to the crater's shooter.
- **GIVEN** an explosion that takes T to 0, **WHEN** its ground is also dug, **THEN** T has no Fall event.
- **GIVEN** two hits on T where the first takes T to 0, **THEN** the second produces no event and no credit.

**Rules 11–12 — Outcome**
- **GIVEN** 1:1 where A's shot eliminates both A and B, **WHEN** finalized, **THEN** the outcome is `Draw(Elimination)`.
- **GIVEN** 2:2 where A1's shot eliminates A1 and the last B tank while A2 is alive, **THEN** team A wins.
- **GIVEN** round 25 completes in 1:1 with HP 900 vs 900, **THEN** `Draw(RoundLimit)`; with 900 vs 880 (both standard), the 900 team wins; with heavy 900/2,875 vs light 700/2,125, the light team wins.

**Rule 9 — Events**
- **GIVEN** a hit for 300 on a tank with 120 HP, **THEN** the event's `dealt` is 120.

## Open Questions

- **Wreck behaviour** — visual only in MVP; could block shots or be pushable later.
- **Splash in 3D vs height** — splash uses full 3D distance, so a tank on a cliff above a blast takes less; confirm it reads well from the cameras.
- **Draw in ranked play** — rank-point handling owned by Ranking (Alpha).
