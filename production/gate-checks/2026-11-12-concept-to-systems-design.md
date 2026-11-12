# Gate Check: Concept → Systems Design

**Date**: 2026-11-12
**Checked by**: gate-check skill (workflow: standard, review: lean)

### Required Artifacts: 1/1 present
- [x] design/gdd/game-concept.md — exists, 25KB (v2.1)
- [x] (recommended) Game pillars — 5 pillars + 5 anti-pillars
- [x] (recommended) Visual Identity Anchor — one-line rule + 3 principles (draft, confirm in /art-bible)
- [x] (recommended) prototypes/vector-duel-concept/REPORT.md — PROCEED

### Quality Checks: 4/4 passing
- [x] Concept reviewed — /design-review NEEDS REVISION → revised → APPROVED (2026-11-12)
- [x] Core loop described (30s / 5–15min / session / long-term), validated by prototype playtest
- [x] Target audience identified
- [x] Visual Identity Anchor has one-line rule + ≥2 principles

### Director Panel Assessment
Panel: 2 of 4 (`workflow: standard`). Creative and Art perspectives not consulted. Raise `modes.rigor` to `full` for the complete panel.

Technical Director: CONCERNS
  - Group ballistics/wind/tornado/amplifier/satellite into one deterministic Foundation system (fixed timestep, seeded RNG, no PhysX for judgement). Float parity server(.NET) vs Web(IL2CPP/wasm) not guaranteed → fixed-point vs server-authoritative is an ADR candidate.
  - 8-player turn sync as server-authoritative state machine; "command input → simulation" structure from the start; pre-aim during others' turns is local-only state.
  - Remote defense judgement windows (±70/±160ms) are narrower than RTT → server-announced impact time + client timestamp + server validation (anti-cheat).
  - Web constraints (mobile memory vs 1024MB, load size via Addressables/Progressive Asset Loading, WebGL 2 fallback, gesture conflicts, landscape lock limits) and 8-player draw-call budget → technical spikes.
  - Data-driven weapon archetypes for 120 weapons; plan 6.6 → 6.7 LTS migration.
  - Stale "stays on 6.3 LTS" text in VERSION.md — fixed during this gate.
Producer: CONCERNS
  - 40 characters at launch / solo / first game / 48–72 months is high schedule risk. Mitigate: character & weapon archetype GDD first, per-character add cost as success criterion, re-decide scope at Vertical Slice end with measured cost.
  - MVP 16–24 weeks optimistic; re-estimate (/scope-check, /estimate) before Pre-Production gate.
  - Art tooling (Craft MCP) not connected; no human-pilot modelling tool → resolve in /art-bible in parallel.
  - Suggested GDD order: Tier 1 ballistics/determinism → turn delay → camera/aim → defense judgement → character/weapon archetypes → field effects → contextual HUD; Tier 2 CPU AI, tutorial; Tier 3 account, matchmaking, rank, replay, pass (interfaces only).
  - (Producer noted "engine undecided" from a stale concept-doc cell; the engine is set to Unity 6.6.)

### Blockers
None.

### Recommendations
1. /map-systems with the Tier 1/2/3 order; put determinism and command→simulation contracts in Tier 1 GDDs.
2. Character/weapon archetype GDD success criterion: per-character add cost.
3. /art-bible + Craft MCP connection in parallel; decide pilot representation.
4. Update concept doc engine cell ("미정" → Unity 6.6) and Next Steps checkboxes at next revision.

### Verdict: CONCERNS

Chain-of-Verification: 5 questions checked — verdict unchanged.

### Accepted Risks
- All Technical Director and Producer concerns above — accepted by the user, 2026-11-12.
