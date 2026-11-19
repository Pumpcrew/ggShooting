# Review Log — turn-delay-economy.md

## Review — 2026-11-19 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 7 | Recommended: 11
Summary: The core loop (accumulate, lowest acts, lexicographic tie, normalize) is sound and matches core Rule 8, but numbers and ACs contradict approved docs (self-hit discount residue; F1 lacks the item surcharge; ranges ignore light 24 m × Booster, delayCost 45–125, initialDelayOverride 200); hashed state is undefined for eliminated actors, lastActedTurn and practice; teleport action cost and moveMm scope are undefined; defensive item + skip is degenerate (Repair Kit 21 delay for 375 HP); "current delay" is always 0 on my turn; privacy leaks through normalization while players get no planning information; Pillar 5 is unsupported.
Prior verdict resolved: First review
Findings:
- [BLOCKING] self-hit discount residue (AC +72 → +80, F2 bp row, Rule 12, UI, HUD Rule 9 / AC); relation names Enemy/Ally/Self
- [BLOCKING] one canonical integer formula rhu(n,d) = (2n+d) div 2d: moveCost → turnCost → extra → total → net; ranges moveMm 0–48,000, actionCost 20–125, turnCost 20–173, total ≤ 199, discount 0–40, normalized ≤ 200; Items F, Match Setup "≥ 16"
- [BLOCKING] teleport turn action cost; moveMm counts MoveInput only
- [BLOCKING] actor eliminated in its own turn (and movement ring-out): finalize normally, delay and lastActedTurn updated, excluded from selection/normalization
- [BLOCKING] lastActedTurn = turn_counter before +1; practice keeps delay 0 and lastActedTurn −1
- [BLOCKING] defensive item + skip degenerate → surcharge base max(turnCost, COST_MAIN)
- [BLOCKING] HUD "current delay" always 0 on my turn; define display semantics
- [RECOMMENDED] privacy leak via normalization / no planning info; Pillar 5; ally discount; move-skip kiting; skip rerolls wind; ending and practice paths; online data contract; registry + Tuning Knobs; AC coverage; turn-order readability
- [DECISION 2026-11-19] expected rank shown as ghost portraits on the turn-order bar (Self, server-computed); formula and constants stay private; IV Rule 5 "size not inferable" corrected
- [DECISION 2026-11-19] Pillar 5 removed from the header; comeback is Special Gauge's; prototype metric HP-leading team turn share ≤ 55%
- [DECISION 2026-11-19] ally-only hit discount 0% (HIT_DISCOUNT_ALLY_BP 0); HUD expected values: miss / enemy hit
- [DECISION 2026-11-19] item surcharge base = max(turnCost, COST_MAIN); Repair Kit amount re-checked in Items, watched in prototype
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md be7a9c231ab83f16e67745924a4c65bf8ba3a175
Reviewed-Content-Hash: design/registry/entities.yaml 35d30f89fccdcc96797d901cbfc41544ce825410
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Reduced-scope check — 2026-11-19 (lead-programmer, qa-lead, systems-designer) — Verdict: PASS after one-line fix → Approved
- B1–B7 resolved by all three; every number/AC reproduced with exact-integer python; 600k-turn random sim: normalized max ≤ 200, order preserved except the actor, F4 rank = actual order
- Shared FAIL fixed: cpu-ai Rule 12a listed ally delay as Team info → removed (delay is Self)
- Also applied: Rule 4a wording (surcharge floor only stops the skip-turn shrink; defensive efficiency ~2.8× main hit stays → Items metrics); Rule 12 teleport/selected Fire item preview (main delayCost, hit = miss), practice hides the delay area and skips F1; DelayPreview{participant, missNet, hitNet, missRank, hitRank} Self message (offline from the local core); delayCost sent with defaults substituted; Output Range "default values" + knob note; COST_SKIP knob text; test-data note on the 48 m + 125 AC; new ACs (power-up 79/63, teleport 83/83, practice no preview); Match Setup Rule 6 reference; Tank Movement Rule 6 and Items Rule 3 old wording; registry cost_timeout referenced_by + item_extra_*_bp
- Backlog: IV "?" for enemy gauge/delay vs HUD "no element" (pre-existing); tutorial step 5 could mention the ghost portraits; Repair Kit efficiency in Items
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md fc6eb824160394d6c1fcad6b4d3f8bf07e89ef2a
Reviewed-Content-Hash: design/registry/entities.yaml 0a90dfdc205b85bbce7db4ec30c829897a1214d3
