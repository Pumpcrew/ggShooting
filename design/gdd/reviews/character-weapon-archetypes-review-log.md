# Review Log — character-weapon-archetypes.md

## Review — 2026-11-19 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep, F2 recomputation)
Scope signal: L
Blocking items: 7 | Recommended: 11
Summary: The data-driven archetype structure is the right answer to the 40-character scope risk, but the MVP data and budget break the pillars: Lumen's 2.6 m beam radius equals the tank sphere footprint (2.598 m), so the satellite adds only a 1 s delay (~1/6 of Titan per delay at σ 4 m); Nova and Titan subs are weaker than their mains (Rule 2); F2 ignores falloff, the one-Fire cap and beam-direct-only, and 8 of 12 MVP weapons sit outside ranges said to come from them; pattern lists, Sylva arrow values and satellite ticks/records are undefined; the prototype-comparison AC cannot fail.
Prior verdict resolved: First review
Findings:
- [BLOCKING] F2/Rule 9 budget unusable → integer expected-damage tool, machine-readable budgetException, exact-output AC
- [BLOCKING] Rule 2 violated (Nova sub 48 < 60; Titan sub 0.675 < 0.79); target ranges favour sub/special over main
- [BLOCKING] Lumen degenerate (beam radius ≈ sphere footprint; crater > hit radius contradicts Hit Feel)
- [BLOCKING] MVP data not implementable (per-shell patterns, Sylva speedMul/gMul, beamHitRadius per weapon, count field)
- [BLOCKING] satellite float time → integer ticks; beamHitRadius per-weapon vs hard-coded 2,600² vs DHE constant
- [BLOCKING] satellite undefined cases (TickLimit, atLaunch, SatBeamStrike record, event cap per Fire)
- [BLOCKING] Rule 8 prototype AC cannot fail; no fixture
- [RECOMMENDED] Meteor Rain accuracy inversion (CD: 1:1 all-direct = 840 < cap; cap only with items); frame-class imbalance; shockwave limits; character archetype definition; scope table; CPU difficulty by character; validation table; archetype 5–12 invariants; gauge edge case owner; stale refs; AC precision
- [DECISION 2026-11-19] Lumen: bigger beam radius, visible beam = direct radius = crater (Photon 3.5 / Hyper 4.0 / Prism 3.5 m; B from the tool)
- [DECISION 2026-11-19] slot relation: sub per-shot ≥ main × 1.3, special ≥ × 2.0; efficiency per delay within main ±15% (special up to +25%)
- [DECISION 2026-11-19] budget tool: offline integer Monte Carlo using the real damage rules (1:1, σ 2/4/7 m, fixed seed), golden CSV checked in CI
- [DECISION 2026-11-19] frame class term in the budget target (× 10,000 / hpBp); per-class win rate metric
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md d7803a88a3a6a948b4e3dfee242afa1bf9902d09
Reviewed-Content-Hash: design/registry/entities.yaml 0a90dfdc205b85bbce7db4ec30c829897a1214d3
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Reduced-scope check — 2026-11-19 (systems-designer, qa-lead, lead-programmer) — Verdict: FAIL → fixed → Approved
- All three: budget tool reproduces the F2 table to 2 decimals (seed 7, 20,000 trials); every AC integer reproduced; all 12 weapons meet class targets ±10% and Rule 2; B1–B6 resolved
- FAIL items fixed: Triple Arrow pattern reordered (−20, 0, +20 — lead index 1, matches Ballistics AC 58/60/62); 24-shot golden fixture defined (12 weapons × lead shell × (45°, 60) / (30°, 90), independent float32 reference, ±0.01 m) and the "re-tune record" escape made a failure; Match Setup example (Titan B 20 → 200, 13 hits) and Destructible Terrain (2 hits) old MVP numbers; Rule 5 split into a build-checked two-axis rule (bands defined) and release-roster lint
- Also applied: validation list (beam craterR = beamHitRadius; Big Boom 18 m check marked for archetypes 6–12; per-check error codes; build reads the golden CSV; budgetException.metric/tolerance); F2 notation Δaz/10°, Δpow/10, Δang ignored; atLaunch on a tank → laser below that tank's centre; lastEventTick = max(last terminal, last laser); SatBeamStrike item effects from the Fire; DHE MVP minimum B 8 → 4; Ballistics SAT_BEAM_DELAY_TICKS name; new AC for the two-axis rule
- Backlog: craterR field naming in DHE Rule 2 / Destructible Terrain Rule 5; child flight tick limit "from parent launch" to be written into the Ballistics Rule 13 hook contract; Rule 5/atLaunch/marker-on-tank ACs
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md aa425f83f2ab1846dd6c849e75850b443a42c626
Reviewed-Content-Hash: design/registry/entities.yaml 94dc1629c34b052767cc36501dca1f3a9666073c
