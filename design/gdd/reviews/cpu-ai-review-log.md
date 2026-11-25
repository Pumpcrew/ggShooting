# CPU AI — Review Log

## Review — 2026-11-25 — Verdict: NEEDS REVISION
Scope signal: L
Specialists: game-designer, systems-designer, lead-programmer, qa-lead, creative-director
Blocking items: 13 | Recommended: 9
Summary: Fairness skeleton (ViewFor, private stream, same commands) sound; DTJ tier values verified. Blocking: wall-clock think time made decisions device-dependent; no turnTick stamping or deadline; no movement prediction API; item decision order vs trial-with-item; integer rounding of tier params; trials smaller than the fixed grid; aim error had no units and produced tiers 1–4 dummies / tier 8 aimbot (≤3 m: 9%…99%); F3 missing terms; movement and wind ACs unpassable; statistical ACs lacked seeds/fixtures; practice solver mode only an Open Question; ally penalty written three ways; Rule 17 AC tier 1 only.
Prior verdict resolved: First review
- [DECISION 2026-11-25] Aim error defined in landing space σLand 9.0 → 2.0 m (gamma 1.5), aligned with the Archetypes budget tool; aim parameters back-solved
- [DECISION 2026-11-25] Fixed search budget for all tiers (2,270 trials ≤ F7 2,800); difficulty from error, knowledge, correction
- [DECISION 2026-11-25] Miss correction by tier (0.30 → 0.90) from own previous public landing; reset on wind change / movement
- [DECISION 2026-11-25] Hide/hug exploits: dig the line of fire before skipping, SKIP_MAX 2; self/ally penalty as expected damage exchange

## Review — 2026-11-25 — Verdict: APPROVED (reduced-scope checks, 3 rounds, fixes applied)
Scope signal: L
Specialists: systems-designer, lead-programmer, qa-lead
Blocking items: round 1 — 7 (direct-hit tie, unpassable statistical ACs, teleport/one-item flow, trial output contract, correction feedback, …); round 2 — 4 (azimuth window vs crosswind, TrialOutcome cap 16 < P_max 24, replay position/crater, mobility-item prediction); round 3 — 0
Summary: Deterministic pure-function CPU (fixed trial count, authority waits at planned ticks, fixed stream draw table); landing-space σLand 9 → 2 m (gamma 1.5); fixed budget 2,292 trials with integer-tenth grids and per-angle wind-corrected azimuth window; core TrialOutcome (≤ 24 terminal records, flags) with CPU-side damage; model-residual miss correction from previous launch position with descending-plane termination, cumulative 1 − (1 − c)^(k+1); one item per turn, teleport as fire replacement, position swap excluded; dig line of fire + SKIP_MAX 2; exchange-based self/ally penalty; solver mode 14b for practice/tutorial. Cascades: core Rules 1 (ln), 4a, 9, 13, F7, interactions; Practice 15; registry.
Carried to Items review: Position Swap UseItem target field; Earth Wall barrel azimuth not in MatchState; teleport landing OffStage check.
Reviewed-Content-Hash: design/gdd/cpu-ai.md 91059f788f3178bb4b2829008fb58e71cbb002fb
Reviewed-Content-Hash: design/registry/entities.yaml 02201c454f518b1c08d977ba2096d5b0a5780a5b
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
