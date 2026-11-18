# Damage, Health & Elimination

> **Status**: In Review (revised 2026-11-18 after the first design review — re-review pending)
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-18
> **Last Verified**: 2026-11-18
> **Implements Pillar**: Pillar 3 (Every Hit Lands Hard), Pillar 1 (Skill Decides), Pillar 5 (Comeback Window — no single shot takes more than half a tank's HP, Rule 7a)

## Summary

This system turns impacts into HP loss and decides who is out and who wins. A direct hit
deals the weapon's full scaled damage; a tank touched by the visible explosion takes splash
that fades to 50% at the explosion's edge, measured from the tank's hit-sphere surface (user
decision 2026-11-18). No single `Fire` can take more than half of a tank's max HP with
explosions (user decision 2026-11-18). All damage math is integer. A team with no tank left
loses; if both teams lose their last tank on the same turn, the match is a draw (user decision
2026-11-12); at the round limit, the higher team HP ratio wins.

> **Quick reference** — Layer: `Gameplay` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Ballistics, Match Setup & Roster`

## Overview

Every shot in VECTOR DUEL ends in this system. Ballistics reports where each projectile
ended; this GDD decides which tanks are hurt and by how much, builds the **pending hits**
that the core holds until defense judgement is in, and then — in `Finalize` — applies them,
runs terrain craters and fall damage in the right place, marks eliminations and checks for
victory. It owns: the explosion damage formulas (F1 splash falloff, F2 hit damage), the
integer rounding of the ×20/N damage scale, the one-`Fire` cap, friendly fire, healing by
items, the elimination rule, the victory and draw rules, and the round-limit decision. It does
not own the defense windows (Defense Timing Judgement), the gauge (Special Gauge), the delay
discount (Turn Delay Economy), the fall-damage formula or the off-stage test (Destructible
Terrain); it hands them damage events.

## Player Fantasy

"That was close — and it still hurt." A shell that lands beside a tank visibly catches it in
the blast and takes a real chunk; a perfect defense visibly halves the number; a friendly
splash stings because it is real. No single shot ends a healthy tank, so a player who falls
behind always has another turn to answer — but a ring-out off the edge is final.

## Detailed Design

### Core Rules

**Hits**

1. **Explosion sources.** Each Ballistics impact record with `explodes = true` (Ballistics
   Rule 10; always of kind `Tank` or `Terrain`) is one explosion at the impact point with the
   weapon's base damage `B` (integer) and explosion radius `R` (Character & Weapon
   Archetypes; × 1.5 with Big Boom, Items). A satellite beam strike is one **beam** at the beam's
   ground point (Character & Weapon Archetypes F3). `OutOfBounds`, `TickLimit`, satellite
   marker and teleport-shell records (`explodes = false`) make no explosion.
2. **Who is hit.** For each explosion, every alive tank (except an `Inactive` practice
   target — Practice Mode Rule 10) is tested against its hit sphere: centre
   `c = (x, y + TANK_CENTER_Y, z)` (`TANK_CENTER_Y` = registry `tank_hit_center_y`, 1.5 m) and
   radius `TANK_HIT_RADIUS` (registry `tank_hit_radius`, 3 m — the same sphere as Ballistics):
   - the tank named by a `Tank` impact takes a **direct hit**: falloff 10,000;
   - any other tank whose sphere surface is within the explosion — `dSurf = max(0, d − TANK_HIT_RADIUS) < R`, with `d = |c − impact|` — takes **splash** with falloff F1 (10,000 at the surface, down to 5,000 at the explosion's edge);
   - otherwise nothing.
   For a **beam**: a tank whose horizontal distance from the beam point is `< beamHitRadius`
   (2.6 m, Archetypes F3) takes a direct hit, kind `Beam`, falloff 10,000; every other tank takes
   nothing (the beam's R is its crater radius only). Distances are quantised once at `Fire`
   (F1): `dMm = roundHalfUp(d × 1000)` with `DetMath`, then all later math is integer.
3. **Friendly fire.** Every explosion hurts every tank in range, including the shooter and
   allies (concept rule). Damage to self or allies is the same formula.
4. **Pending hits.** At `Fire` (for a beam, at its strike), each (explosion or beam, tank) pair
   from Rule 2 becomes a pending hit
   `{target, attacker, projectile, tick, base, falloffBp, ampBp, itemAtkBp, itemDefBp, kind}`,
   kept until `Finalize` (core Rule 6 refers here). `projectile` is the Fire-wide projectile index
   (Ballistics Rule 3; a beam uses its marker's index), `tick` the impact or strike tick,
   `ampBp` 15,000 if the projectile (or the beam's marker) is amplified else 10,000, `itemAtkBp`
   13,000 with Power Up else 10,000, `itemDefBp` 7,000 if the target has an active Shield at
   `Fire` else 10,000 (snapshot — the target's items cannot change during the flight). Its final
   damage needs the target's defense grade, so it is computed in `Finalize` (F2).
5. **Defense judgement.** A pending hit on a target other than its attacker uses the target's
   judgement grade for that flight (core Rule 7): `defenseBp` from Defense Timing Judgement
   (MVP: PERFECT 5,000, GREAT 7,500, MISS 10,000). A self-hit, or a target with no defense phase
   (a practice target — Practice Mode Rule 9), uses 10,000 with grade `None`.
6. **Amplifier.** An amplified projectile (Field Effects Rule 14) multiplies its explosion
   damage by `AMP_DAMAGE_BP` = 15,000 bp (× 1.5), as the `ampBp` factor of F2.
7. **Integer damage.** HP math starts from stored integers — `falloffBp`, `dMm`, and fall heights
   in mm (Destructible Terrain F3) — and is integer from there: F2 is one int64 product rounded
   half-up once, with a minimum of 1 for any pending hit whose result is > 0 before rounding.
   Every bp factor except `falloffBp` must be a multiple of 100 (data validation), which keeps
   F2 inside int64 exactly.
7a. **One-`Fire` cap** (user decision 2026-11-18, Pillar 5). The explosion damage (kinds
    `Direct`, `Splash`, `Beam`) one `Fire` deals to one tank is at most
    `cap = floor(maxHp × ONE_FIRE_CAP_BP / 10000)` (`ONE_FIRE_CAP_BP` 5,000): in step 8(a) each
    hit's damage is cut to `cap − alreadyDealtThisFire(target)` (never below 0; a hit cut to 0
    makes no event). Fall and RingOut damage are not capped. The cap counts all projectiles of the
    `Fire`, Dual Shot copies and the satellite beam included.

**Finalize damage step** (the first step of core Rule 8, expanded here)

8. **Order inside the step:**
   (a) apply pending hits sorted by (tick, attacker, projectile, target) — a total order. Each
       one: if the target's HP is already 0, drop it (no damage, no credit); otherwise apply the
       one-`Fire` cap (Rule 7a), `dealt = min(damage, hp)`, `hp −= dealt`, and record a damage
       event. In a practice match the event and gauge are produced but `hp` is unchanged
       (Practice Mode Rule 9);
   (b) apply the turn's craters and mounds (Destructible Terrain Rules 4, 6);
   (c) apply shockwave pushes in impact order (Character & Weapon Archetypes #11) to tanks with
       HP > 0 — Fortress rules: pushed tanks move horizontally, then fall like any tank. A tank
       with an active Anchor is not pushed (Items);
   (d) **ring-out**: every tank with HP > 0 for which `OffStage(centre)` holds (outside the
       heightmap footprint or over a hole — Destructible Terrain Rule 4a) loses all remaining HP
       (`dealt = hp`, kind `RingOut`, grade `None`, credited to the shooter whose push moved it,
       or Self if it drove off) — user decision 2026-11-12: falling off the stage is always
       elimination. In a practice match `hp` is unchanged and the tank returns in (e′);
   (e) settle every tank with HP > 0 (not an `Inactive` practice target, and in practice not a
       tank that left the stage in (d)), in ascending index; for each tank, first the cliff falls
       recorded during this turn's movement (Tank Movement Rule 7, credited Self, in recorded
       order), then its settle fall from the craters (Destructible Terrain Rules 7–8, credited to
       the crater's shooter). Fall damage comes from Destructible Terrain F3 (integer mm), is a
       damage event of kind `Fall`, grade `None`, never judged; an active Anchor or Jump Pack
       makes it 0 (Items: Anchor all falls, Jump Pack cliff falls);
   (e′) practice only: return tanks to their places (Practice Mode Rule 10);
   (f) every tank with HP 0 is **eliminated** (`alive = false`), in ascending index.
   The damage event list is in application order.
9. **Damage events.** Each event is
   `{tick, target, creditTo, projectile?, rawDamage, dealt, kind (Direct / Splash / Beam / Fall /
   RingOut), relation (Enemy / Ally / Self), grade (Perfect / Great / Miss / None), amplified}`.
   `rawDamage` is F2 with `defenseBp` 10,000 and no cap (for "the number halves" feedback —
   Hit Feel & VFX Rule 12); `dealt` is what the HP actually lost (overkill and the cap are not
   counted). `relation` compares `creditTo`'s team with the target's team. Special Gauge and
   Turn Delay Economy read only these events; a `Self` event is a cost only — it gives no hit
   discount (user decision 2026-11-18, Turn Delay Economy Rule 5).
10. **Elimination.** An eliminated tank is removed from play: no collision, no turns, no defense
    phases, no further damage or healing; its wreck stays as a visual only and does not block
    shots. HP changes only by damage (Rule 8) and by healing items (Rule 10a); max HP never
    changes during a match.
10a. **Healing (Items).** Repair Kit heals the user by `floor(maxHp × 1500 / 10000)`; Team Repair
    heals the user and every alive ally whose centre is within 30 m (3D, squared distance in mm)
    by `floor(maxHp × 800 / 10000)` each, in ascending index. HP is clamped to `maxHp`. Healing
    applies when the `UseItem` command is accepted (Items Rule 4), outside `Finalize`, and is
    recorded as a `Heal` event `{target, amount}` — not a damage event, so it moves neither the
    gauge nor the delay discount. An eliminated tank cannot be healed. In a practice match
    healing is a no-op on HP (HP never drops there).

**Outcome**

11. **Victory check** (after the damage step and the gauge and hit-discount steps, core Rule 8):
    count teams that have at least one alive tank.
    - exactly one → that team **wins**;
    - zero → **draw** (both teams lost their last tank in the same turn);
    - two → continue.
12. **Round-limit decision.** If the match reaches the round limit (core Rule 8; counted in
    rounds since 2026-11-13) without a victory, compare each team's **HP ratio** = sum of current
    HP / sum of max HP (eliminated count 0 current HP but keep their max HP). The higher ratio
    **wins**; equal → **draw**. Ratios are compared exactly by integer cross-multiplication
    (F3). (Frame classes make team max HP totals differ — Character & Weapon Archetypes Rule 4.)
13. **Results record.** `Ended` stores `outcome (None / TeamWin / Draw)`, the winning team (if
    any) and the reason (`Elimination` / `RoundLimit` / `Surrender` — local surrender, Menus
    Rule 8 / `PracticeExit` — practice only, outcome `None`, nothing recorded, Practice Mode
    Rule 8 / `ScriptEnd` — Local tutorial script, outcome `None`, nothing recorded, core Rule 4)
    — these are already in core F6. Per-participant totals (dealt to enemies, dealt to
    allies/self, taken, healed) are **derived from the turn results' event streams** and kept
    outside `MatchState` for the results screen and ranking (not hashed; Menus & Local Lobby and
    Ranking consume this one definition).

**Information**

14. Current HP is **Public** (Information Visibility). Damage events are Public after
    `Finalize` (core). Pending-hit damage numbers are not shown before judgement; a target's
    number is shown as soon as its judgement is done (Hit Feel & VFX).

### States and Transitions

| Tank state | Entered by | Exits to |
|---|---|---|
| `Alive` | setup | `Eliminated` (HP 0 at step 8(f)) |
| `Eliminated` | step 8(f) | — (until the match ends) |

| Match outcome | Entered by |
|---|---|
| `TeamWin(team, Elimination)` | Rule 11 |
| `Draw(Elimination)` | Rule 11, no team alive |
| `TeamWin(team, RoundLimit)` / `Draw(RoundLimit)` | Rule 12 |
| `TeamWin(team, Surrender)` | local surrender (Menus Rule 8; core Rule 4) |
| `None(PracticeExit)` / `None(ScriptEnd)` | practice exit, tutorial script end (core Rule 4) |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | pending-hit contract (Rule 4), finalize order, HP/alive in `MatchState`, outcome/reason in F6 |
| Ballistics | impact records (kind, point, struck tank, projectile, tick, amplified, explodes) |
| Match Setup & Roster | `maxHp`, `damageScale` numerator/denominator (`scalingN`), team list |
| Destructible Terrain | craters (8(b)), fall damage F3 and settle (8(e)), `OffStage` (8(d)) |
| Tank Movement | cliff falls recorded during movement (8(e)) |
| Field Effects | amplified flag, `AMP_DAMAGE_BP` (F2) |
| Defense Timing Judgement | grade → `defenseBp`; one grade per target per flight |
| Character & Weapon Archetypes | `B`, `R`, beam point and `beamHitRadius`, shockwave |
| Items | Power Up, Shield, Big Boom factors; Repair Kit, Team Repair (Rule 10a); Anchor, Jump Pack |
| Special Gauge | reads damage events (enemy `dealt`; grade `None` counts as not judged) |
| Turn Delay Economy | reads damage events (hit discount: Enemy → −20%, Ally → −10%, Self → none) |
| Practice Mode | hp unchanged (8(a), 8(d)), return hook (8(e′)) |
| Contextual HUD, Hit Feel & VFX | damage numbers (`rawDamage` / `dealt`), HP bars, elimination feedback, explosion radius = damage reach |
| Menus & Local Lobby, Ranking (Alpha) | results record and derived totals |

## Formulas

### F1 — splash_falloff

The splash_falloff formula is defined as:

`dMm = roundHalfUp(|c − impact| × 1000)` (once, `DetMath`, float32 → int32); `dSurfMm = max(0, dMm − 3000)`; for `dSurfMm < RMm`: `falloffBp = 10000 − (2 × 5000 × dSurfMm + RMm) / (2 × RMm)` (integer, half-up); a direct hit has `falloffBp = 10000`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| dMm | int32 (mm) | 0–21,000 | calculated | Distance from impact to tank centre |
| dSurfMm | int32 (mm) | 0–18,000 | calculated | Distance to the hit-sphere surface (`TANK_HIT_RADIUS` 3,000 mm) |
| RMm | int32 (mm) | 3,000–18,000 | data file (weapon; × 1.5 Big Boom) | Explosion radius |
| SPLASH_EDGE_BP | int32 | 5,000 | registry `splash_edge_falloff_bp` | Falloff at the edge |
| falloffBp | int32 | 5,001–10,000 | calculated | Splash factor (stored in the pending hit) |

**Output Range:** 10,000 at the sphere surface to just above 5,000 at the explosion's edge; beyond the edge, no hit. The explosion VFX radius equals R, so a tank touched by the visible blast is hit (Hit Feel & VFX Rule 9).
**Example:** R = 7 m, tank centre 5.5 m from the impact → dSurf 2,500 mm → 10000 − (25,000,000 + 7,000) / 14,000 = 10000 − 1,786 = **8,214**.

### F2 — hit_damage

The hit_damage formula is defined as:

`p = B × NUM × falloffBp × (ampBp / 100) × (defenseBp / 100) × (itemAtkBp / 100) × (itemDefBp / 100)`; `q = N × 10¹²`; `damage = max(1, (2p + q) / (2q))` (integer division = half-up); then the cap of Rule 7a

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| B | int32 | 5–60 | data file (weapon) | Base damage per projectile |
| NUM | int32 | 20 | data file (Match Setup) | Damage-scale numerator (`damageScale = NUM / N`) |
| N | int32 | 2–8 | calculated (Match Setup) | `scalingN` (2 in a practice match — Match Setup Rule 14) |
| falloffBp | int32 | 5,001–10,000 | calculated (F1) | Splash factor |
| ampBp | int32 | 10,000 / 15,000 | Field Effects | Amplifier (multiple of 100) |
| defenseBp | int32 | 5,000 / 7,500 / 10,000 | Defense Timing | Judgement (multiple of 100) |
| itemAtkBp | int32 | 10,000 / 13,000 | Items | Power Up (multiple of 100) |
| itemDefBp | int32 | 7,000 / 10,000 | Items | Shield (multiple of 100) |
| damage | int32 | 1–1,170 | calculated | HP to remove before the cap and overkill clamp |

**Output Range:** 1–1,170 before the cap (1:1, B 60, direct, amplified, Power Up, MISS = 60 × 10 × 1.5 × 1.3 = 1,170). `p ≤ 2.34 × 10¹⁵`, `2p + q ≤ 4.7 × 10¹⁵ < 9.2 × 10¹⁸` — exact in int64. Minimum 1 (reachable only with test data: real data's minimum is 2).
**Example:** 1:1, Titan Heavy Shell B 28, splash 7,500, no amp, GREAT → p = 28 × 20 × 7,500 × 100 × 75 × 100 × 100 = 3.15 × 10¹⁴, q = 2 × 10¹² → 157.5 → **158**; amplified → 236.25 → **236**.

### F3 — team_hp

The team_hp formula (round limit) is defined as:

`teamHp(t) = Σ hp(i)`, `teamMax(t) = Σ maxHp(i)` over team t; A wins if `teamHp(A) × teamMax(B) > teamHp(B) × teamMax(A)` (int64)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| hp(i) | int32 | 0–maxHp | calculated (state) | Current HP |
| teamHp | int32 | 0–2,875 | calculated | Team current HP total |
| teamMax | int32 | 2,124–2,875 | calculated | Team max HP total (4:4 all light 2,124; 1:1 heavy 2,875) |

**Output Range:** ratio 0–1. Higher wins; equal → draw.
**Example:** 1:1, A heavy 900/2,875 (31.3%) vs B light 700/2,125 (32.9%) → 900 × 2,125 = 1,912,500 < 700 × 2,875 = 2,012,500 → **B wins** despite less HP.

### F4 — one_fire_cap

The one_fire_cap formula is defined as:

`cap = floor(maxHp × ONE_FIRE_CAP_BP / 10000)`; applied damage of a hit = `min(damage, cap − alreadyDealtThisFire(target))`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| ONE_FIRE_CAP_BP | int32 | 5,000 | registry `one_fire_cap_bp` | Share of max HP one `Fire` can take with explosions |
| maxHp | int32 | 531–2,875 | Match Setup | Target's max HP |

**Output Range:** 265–1,437 HP per tank per `Fire`. The current worst combination (1:1 Titan special B 55 + amplifier + Power Up + MISS on a light 2,125 tank = 1,073) is cut to 1,062.
**Example:** a light tank with 2,125 max HP hit by 700 and then 500 from one Fire → 700 + 362 = 1,062.

## Tuning Knobs

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `SPLASH_EDGE_BP` | 5,000 | 3,000–7,000 | How much a near miss still hurts |
| `ONE_FIRE_CAP_BP` | 5,000 | 4,000–6,000 | Largest share of a tank one shot can take |
| `AMP_DAMAGE_BP` | 15,000 | 12,500–17,500 (multiple of 100) | Amplifier reward (Field Effects) |
| Repair 1,500 / Team Repair 800 bp | — | 1,000–2,000 / 500–1,200 | Healing items (Items) |

## Edge Cases

- **If one explosion directly hits tank A and splashes tank B**: two pending hits; A at 10,000, B by F1.
- **If a spread puts several explosions on one target**: each is its own pending hit; all use the one judgement grade for that flight (core Rule 7); together they are limited by the one-`Fire` cap.
- **If a shell lands on the ground right next to a tank**: the impact is ≥ 3 m from the tank centre (hit sphere), `dSurf` is near 0 and the splash is close to 10,000 — a near miss that touches the tank's sphere hurts almost like a hit.
- **If the shooter is in its own blast**: self-hit, not judged (defenseBp 10,000, grade `None`), credited as Self, no hit discount.
- **If an earlier hit in the same finalize already took a target to 0**: later hits on it are dropped (Rule 8(a)) — no event, no credit.
- **If the cap is already used up by earlier hits of the Fire**: later explosion hits on that tank make no event; its falls still apply.
- **If a tank survives the explosions with 1 HP and then falls**: fall damage can eliminate it in 8(e); it is credited to the crater's shooter.
- **If the actor eliminates itself and the last enemy in the same turn**: zero teams alive → draw only if its own team has no other alive tank; otherwise its team wins.
- **If the last tank of each team dies to the same turn's fall damage**: draw (Rule 11 runs after 8(e)).
- **If a beam lands 2.7 m (horizontally) from a tank**: no damage — the beam hits only inside `beamHitRadius`.
- **If a tank is pushed over a hole**: `OffStage` holds → ring-out in 8(d).
- **If Repair Kit is used at full HP**: heals 0 (Items warns first).
- **If a hit's factors produce exactly .5**: rounds up (half-up, integer math).
- **If the round limit is reached on a turn that also eliminates a team**: the elimination result stands (core Rule 8 order: victory check first).

## Dependencies

**Upstream:**
- Deterministic Simulation Core — pending hits, finalize order, `MatchState`, F6 outcome.
- Ballistics — impact records.
- Match Setup & Roster — maxHp, damage-scale numerator, `scalingN`, teams.
- Destructible Terrain — fall-damage formula F3, `OffStage`.
- Items — item factors and healing amounts.

**Downstream:**
- Defense Timing Judgement — supplies `defenseBp`; reads pending-hit targets/ticks.
- Special Gauge, Turn Delay Economy — read damage events.
- Contextual HUD, Hit Feel & VFX, Menus & Local Lobby, Ranking.

**Changes this GDD requires elsewhere (2026-11-18 review):** core Rule 6 pending-hit list points
to Rule 4 here and its sort key adds `target`; Destructible Terrain F3 becomes integer mm and
owns `OffStage` (Rule 4a), its Rule 9 order matches step 8; Tank Movement 5(c) uses `OffStage`;
Character & Weapon Archetypes F3: outside `beamHitRadius` no damage; Turn Delay Economy Rule 5:
Self events give no discount; Hit Feel & VFX Rule 9: explosion radius = R = damage reach, Rule 12
uses `rawDamage`; Field Effects Rule 14 cites F2; Items: healing and factor names per Rules 4,
10a; Menus: totals from the event streams.

## Visual/Audio Requirements

- Damage numbers per hit, coloured by relation (enemy hit / friendly fire / self) and grade; a
  judged hit shows `rawDamage` shrinking to `dealt` (Hit Feel & VFX Rule 12).
- The explosion VFX radius is exactly R — what touches it is hit.
- Heal: a green number and a short glow.
- Elimination: tank explodes to a wreck, a strong hit stop (Hit Feel), and a team counter update.

## UI Requirements

- HP bars for every tank (Public), with team colours.
- Results screen: outcome, reason, per-participant totals (Rule 13).
- Round-limit result and the HUD in the last rounds show each team's **HP ratio %** (not HP sums, which can mislead across frame classes).

## Game Feel

- Splash should still feel like a real hit (at least 50%) — the prototype found this keeps near
  misses meaningful (Pillar 3); measuring from the sphere surface makes "the blast touched it"
  and "it took damage" the same thing (Pillar 4).

## Cross-References

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 6–8, 14; F6
- `design/gdd/destructible-terrain.md` — Rules 4a, 6–9; F3
- `design/gdd/field-effects.md` — Rule 14
- `design/gdd/match-setup-roster.md` — max_hp, damage_scale
- `design/gdd/items.md` — Rules 1, 4
- `design/gdd/character-weapon-archetypes.md` — F3 (satellite)
- `design/gdd/practice-mode.md` — Rules 9–10

## Acceptance Criteria

Tests use the core test entry with a flat test arena and impact injection (core Test fixtures) unless stated.

**Rules 1–2 / F1 splash_falloff**
- **GIVEN** an explosion with R = 7 m, **WHEN** tank centres are at d = 1.5, 5.5, 9.9 and 10.1 m, **THEN** their falloffBp is 10,000, 8,214, 5,071 and no hit.
- **GIVEN** d = 3.0 m (dSurf 0) and d = 9.999 m (dSurf 6,999 mm) with R 7, **THEN** 10,000 and 5,001; at dSurf = R exactly, no hit.
- **GIVEN** a `Tank` impact on tank A, **THEN** A's falloffBp is 10,000 whatever the distance to its centre.
- **GIVEN** a satellite beam with B 20 in 1:1, **WHEN** a tank is 2.5 m horizontally from the beam point, **THEN** it takes 200 (Beam, 10,000); at 2.7 m, nothing.
- **GIVEN** an impact record with `explodes = false`, **THEN** no pending hit is created.
- **GIVEN** an `Inactive` practice target inside the blast, **THEN** it gets no pending hit.

**Rules 4–7a / F2 hit_damage, F4 cap**
- **GIVEN** 1:1, B 28, falloff 7,500, no amp, GREAT, **WHEN** finalized, **THEN** damage is 158; amplified, 236; with Power Up, 205 (204.75); with the target's Shield, 110 (110.25).
- **GIVEN** 1:1, B 60, direct, amplified, Power Up, MISS on a 2,875-HP heavy tank, **THEN** F2 gives 1,170, below that tank's cap of 1,437, so 1,170 is applied; on a 2,125 light tank the cap of 1,062 applies.
- **GIVEN** the F2 integer function, **WHEN** run with every combination of factor extremes in EditMode and in `dotnet test`, **THEN** the results are identical and no intermediate exceeds int64 (2p + q ≤ 4.7 × 10¹⁵).
- **GIVEN** a test weapon with B 1 in 4:4, falloff 5,001, PERFECT, target Shield, **THEN** damage is 1 (0.4376 → minimum 1).
- **GIVEN** weapon or item data with a non-falloff bp factor that is not a multiple of 100, **WHEN** validated, **THEN** the build is rejected.
- **GIVEN** a shot that splashes its own shooter and an ally, **THEN** the shooter's hit uses defenseBp 10,000 with grade `None`, the ally's hit uses the ally's grade, and the events have relation Self / Ally.
- **GIVEN** the same match on one runtime and build run twice, **THEN** every damage event is identical (core Rule 10 determinism unit).

**Rule 8 — Finalize order**
- **GIVEN** tank T with 100 HP hit for 80 and then its ground dropped 6 m in 1:1, **WHEN** finalized, **THEN** T takes 80, then a 200 fall capped to 20 dealt, and is eliminated at step 8(f) with the fall credited to the crater's shooter.
- **GIVEN** an explosion that takes T to 0, **WHEN** its ground is also dug, **THEN** T has no Fall event.
- **GIVEN** two hits on T where the first takes T to 0, **THEN** the second produces no event and no credit.
- **GIVEN** one explosion hitting tanks 3 and 1 at the same tick, **THEN** the event for tank 1 comes first (sort by target last).
- **GIVEN** a tank that fell off a cliff while moving and whose ground was then dug, **THEN** its cliff-fall event precedes its settle-fall event.
- **GIVEN** a tank pushed by a shockwave over the footprint edge (or over a hole), **THEN** it loses all HP as `RingOut` credited to the pusher; a tank that drove off is credited Self; a tank with Anchor is not pushed.
- **GIVEN** a tank with Jump Pack that falls off a cliff while moving, **THEN** its cliff-fall damage is 0.
- **GIVEN** two tanks reaching HP 0 in one step, **THEN** they are eliminated in ascending index.
- **GIVEN** a practice match where my tank is hit for 300, **THEN** an event with `dealt` 300 is produced and its HP is unchanged.

**Rules 9, 10a — events and healing**
- **GIVEN** a hit for 300 on a tank with 120 HP, **THEN** the event's `dealt` is 120 and `rawDamage` is the un-judged value.
- **GIVEN** a PERFECT-judged hit of 316 raw, **THEN** `rawDamage` 316, `dealt` 158, grade Perfect.
- **GIVEN** a tank at 1,000/2,125 using Repair Kit, **THEN** it heals 318 to 1,318 at `UseItem` acceptance and a `Heal` event is recorded, with no gauge or delay effect; at 2,000/2,125, it heals to 2,125.
- **GIVEN** Team Repair with an ally 29.9 m and another 30.1 m away, **THEN** only the first ally heals.

**Rules 11–13 — Outcome**
- **GIVEN** 1:1 where A's shot eliminates both A and B, **WHEN** finalized, **THEN** the outcome is `Draw(Elimination)`.
- **GIVEN** 2:2 where A1's shot eliminates A1 and the last B tank while A2 is alive, **THEN** team A wins.
- **GIVEN** the last tank of each team eliminated by fall damage in one turn, **THEN** `Draw(Elimination)`.
- **GIVEN** round 25 completes in 1:1 with HP 900 vs 900 (both standard), **THEN** `Draw(RoundLimit)`; with 900 vs 880 (both standard), the 900 team wins; with heavy 900/2,875 vs light 700/2,125, the light team wins.
- **GIVEN** a 2:2 match with one tank eliminated per team, **WHEN** the round limit decides, **THEN** the eliminated tanks keep their max HP in `teamMax`.
- **GIVEN** a practice exit or tutorial `ScriptEnd`, **THEN** outcome `None`, nothing recorded.
- **GIVEN** any finished match, **WHEN** the results totals are derived from the turn results' event streams, **THEN** they equal the sums of `dealt` by relation and of `Heal` amounts.

**Rule 14**
- **GIVEN** a pending hit before judgement, **WHEN** the view is built, **THEN** no damage number for it is present.

## Open Questions

- **Wreck behaviour** — visual only in MVP; could block shots or be pushable later.
- **Splash in 3D vs height** — splash uses full 3D distance, so a tank on a cliff above a blast takes less; confirm it reads well from the cameras.
- **Draw in ranked play** — rank-point handling owned by Ranking (Alpha).
- **Per-turn team HP record** — Menus 9a graph; derive from the event streams (backlog).
