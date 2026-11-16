# Review Log — practice-mode.md

## Review — 2026-11-16 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 8 | Recommended: 5
Summary: Same-code principle and honest feedback (Pillars 1, 4) are sound, but the deferred/inactive target state is undefined and the defense-practice shot has no attacker (it would be a self-hit), so defense practice cannot work yet. Solve cost and slicing belong to CPU AI / performance ADR.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Rule 10: deferred/inactive target state not in F6 (7), recheck timing, order (Local before targets), not-hittable rule in Damage
- [BLOCKING] Rule 15: TargetFire attacker = the shooting target; source = authority
- [BLOCKING] Rule 15: lock the player's action commands and PracticeSet while a target shot is pending
- [BLOCKING] Rule 7: clamp at 36,000 freezes movement — turn restart at the cap, ticks above rejected; AC rewritten
- [BLOCKING] Rule 14: rejected field on/re-draw leaves the match stream advanced — roll back
- [BLOCKING] Rule 14: wind pin never writes the pinned value; rename "every shot" → "every turn end"
- [BLOCKING] AC: 12-shot total 3,000 impossible with real data (test weapon data); default shooter tie-break
- [BLOCKING] Menus "damage 0" and "dummy that never shoots" contradict Rules 9, 15
- [RECOMMENDED] F1 retry by d ± 10 m; lateral term L and script d range 20–180 (tutorial steps 1–2); hole mask instead of H > 0; seedable random preset with integer degrees; registry (round_limit refs, TANK_CLEARANCE, EDGE_WARN_M, one gap constant)
- [DEFERRED] ring-out gauge farm (NICE), terrain-restore mesh rebuild (performance ADR), target-shot variety (OQ)
Reviewed-Content-Hash: design/gdd/practice-mode.md 5711558ca563dc41f74fb4019b84623234d85160
Reviewed-Content-Hash: design/registry/entities.yaml f2ef72f2e1038e756683c23918f485272c0922c7
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 7ff34caeca99d1557be3c52be5d2c42f3e1d9efc
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 8bc1c3ad33ba0789b6981316efa0c04ccdb23701
Reviewed-Content-Hash: design/gdd/information-visibility.md 3c20b1e6048f91d55ed5e0095c3b7a0eecf42951
Reviewed-Content-Hash: design/gdd/tank-movement.md 44d08efdbd09d168010413aa4c986af4684e748a
Reviewed-Content-Hash: design/gdd/items.md a7d9090293a85bd0fb866cba4a365287560322d0
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/field-effects.md b7f1c489b43f290c7d8c24261f54318d0dde36aa
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md 3a81350f913621ebe2de6b4f6e908742a0aad145
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 9e73cd2c5103f152f76a876b6a7a33c5fcf3862a
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 77b27fb35d284375622eed8a66e90aff4aa1dd7d
Reviewed-Content-Hash: design/gdd/tutorial.md cd470df0684c5fe763ae38c01f65a8c5e3b84a48
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md 0335836deb44db0903751990bcb003b4739969cc
Reviewed-Content-Hash: design/gdd/cpu-ai.md bf73068f6855ffd64925b0e1844942b1b99a71d1
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md 97482a125c103c0ecf4baa6d9289c6f291f7f8de
Reviewed-Content-Hash: design/gdd/ballistics.md 49b51bab03fab5498092da1d686463b2fd1a22c5
Reviewed-Content-Hash: design/gdd/special-gauge.md 0e989e329811fbaa550956eda048fcee98039c22
Reviewed-Content-Hash: design/gdd/arena-level.md 5b366d54f0d6dfc12253b10cb31211897a420e45
Reviewed-Content-Hash: design/gdd/aiming.md f71a6234cc716e2d2286f681f31c71086cb1bc2b
Reviewed-Content-Hash: design/gdd/ban-pick-phase.md 5d28eb9f2b7941cc3d3c9be67ac18f4590cf8b55
Reviewed-Content-Hash: design/gdd/game-concept.md 77c20805e574eb054b40d6082fa1227c2e19c639

## Revision — 2026-11-16 (after first review) — blockers addressed (awaiting re-review)
Decisions 2026-11-16: practice defers defensive-item expiry to after the target shot; lesson C crisis boost moves to tutorial step 5; practice rhythm difference documented only; round-limit late compression accepted (wording fixed).
- [FIXED] Rule 10: Local returns first, target states AtPoint/Displaced/Deferred/Inactive (core F6 (7)), recheck at damage-step end and turn start, Inactive not hittable (Damage Rule 2)
- [FIXED] Rule 15: authority-issued, attacker = shooting target; input lock while a target shot is pending; no hash, not a turn boundary
- [FIXED] Rule 7: reject above cap + TurnRestart before the cap
- [FIXED] Rule 14: rollback on rejected draws; wind pin writes the value; "every turn end"; field on/unpin details; default shooter tie-break fixed at switch-on
- [FIXED] ACs: test weapon data for 3,000; TurnRestart; attacker; default shooter; shield in defense practice; input lock; Deferred/Inactive; rollback
- [FIXED] Menus Rules 15–16 and Tutorial step 4 wording; F1 lateral term L, d retry −10 m, script range 20–180, seedable random preset, hole mask
- [DEFERRED] target-shot solve budget → CPU AI practice-shooter OQ; terrain-restore mesh rebuild → performance ADR

## Review — 2026-11-16 (re-review 5, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents; main review did mechanical checks only
Scope signal: M
Blocking items: 5 | Recommended: 5
Summary: Attacker, wind pin, rollback and the impossible ACs are fixed and defense practice now works end to end, but the input lock collides with the tick rule (six reviewers), TurnRestart does not reset the tick watermark, the hole mask has no data field, Rule 10 order and the Inactive state are not carried into the other systems, and the defensive-expiry fallback is ambiguous.
Prior verdict resolved: Partially
Findings:
- [BLOCKING] Rule 15: freeze the turn clock while a target shot is pending; TargetFire at tick 0; held commands restamped at release
- [BLOCKING] Rule 7: TurnRestart resets the watermark; keeps item-used and "no action yet"
- [BLOCKING] Rule 5(b): holeMask field in Arena Rule 1; Arena Rule 4 rewritten
- [BLOCKING] Rule 10: processing order, blocked set point, Inactive position, one "Inactive is not an entity" clause referenced by Ballistics / Tank Movement / Field Effects / Damage; displacement ACs via a test injection hook (no push weapon in MVP)
- [BLOCKING] Rule 13: defensive expiry = after the next turn's target shot or before its first action command; F6 ends = 1
- [RECOMMENDED] Inactive shooter → "cannot fire"; TargetFire tagged actor 0; Player Fantasy lists the real differences; origin crater digging; tutorial step 4 stall; F1 retry details
- Tutorial (cross-doc): crisis boost cannot occur in step 5 (user decision: highlight the gauge with a one-line explanation before ScriptEnd, hint at the first crisis in step 6)
Reviewed-Content-Hash: design/gdd/practice-mode.md 6860444004a7a798a7a97c266ec13bdc5ac6bdbf
Reviewed-Content-Hash: design/registry/entities.yaml 4541885050240cbb3940e54a49cf3c40de8b6e2e
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 9d54b3947e782989c004335b0fb42540dcceb5c0
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a20c7672bb325c818ce9376d0726f3ea7915e0a
Reviewed-Content-Hash: design/gdd/information-visibility.md 3c20b1e6048f91d55ed5e0095c3b7a0eecf42951
Reviewed-Content-Hash: design/gdd/tank-movement.md 44d08efdbd09d168010413aa4c986af4684e748a
Reviewed-Content-Hash: design/gdd/items.md a7dddbd78df55d0e3ed53d95e058b310e46b5483
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/field-effects.md b7f1c489b43f290c7d8c24261f54318d0dde36aa
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md 6781baf1f5ee2403815c56c0c97b6483f301b44c
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 94b2132a33ecebe000a5aa09c70432cc02d54a18
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 87854b3f21bf41536859ef986dd9ce2247b41905
Reviewed-Content-Hash: design/gdd/tutorial.md 2f032968c736529871fa66d2e098468260a9e6f7
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md fedb0c17704aa4a5a27dcb772eac28a90fa4f6fc
Reviewed-Content-Hash: design/gdd/cpu-ai.md 1c3147af982f63bcfe82f0b3a62516ec4af1ad88
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md 97482a125c103c0ecf4baa6d9289c6f291f7f8de
Reviewed-Content-Hash: design/gdd/ballistics.md 49b51bab03fab5498092da1d686463b2fd1a22c5
Reviewed-Content-Hash: design/gdd/special-gauge.md 0e989e329811fbaa550956eda048fcee98039c22
Reviewed-Content-Hash: design/gdd/arena-level.md 66559ad4d30b9fa940eb9716ecebad4d9a163086
Reviewed-Content-Hash: design/gdd/aiming.md f71a6234cc716e2d2286f681f31c71086cb1bc2b
Reviewed-Content-Hash: design/gdd/ban-pick-phase.md 5d28eb9f2b7941cc3d3c9be67ac18f4590cf8b55
Reviewed-Content-Hash: design/gdd/game-concept.md 77c20805e574eb054b40d6082fa1227c2e19c639

## Revision — 2026-11-16 (after re-review 5) — blockers addressed (awaiting re-review)
User decisions: ScriptEnd allowed in practice; tutorial crisis boost = highlight + one-line explanation before ScriptEnd, hint again at the first crisis in step 6.
- [FIXED] Rule 15: clock frozen while a target shot is pending, TargetFire at tick 0, held commands restamped at release; actor-tagged, Inactive shooter → "cannot fire"; Surrender/pause not locked
- [FIXED] Rule 7: TurnRestart resets the watermark, keeps item-used and "no action yet"
- [FIXED] Rule 5(b) + Arena Rules 1, 4: holeMask field; height 0 is bedrock, not a hole
- [FIXED] Rule 10: Local first, targets by index ascending, blocked origin return → Inactive, stored states AtPoint/Deferred/Inactive, single "Inactive is not an entity" clause referenced by Ballistics 5, Tank Movement 5(b), Field Effects 10, Damage 2 and 8(e); displacement ACs via a test injection hook
- [FIXED] Rule 13 / Items Rule 2: defensive expiry in the next turn after its target shot or before its first action command; new UseItem applied after expiry
- [FIXED] Rule 8 ScriptEnd; Player Fantasy lists real differences; ACs (NoValidPosition, TurnRestart watermark, restamped MoveInput, shield without defense practice, ScriptEnd in practice)

## Review — 2026-11-16 (re-review 6, full, reduced panel) — Verdict: APPROVED
Review mode: full · Workflow: standard
Scope signal: S
Specialists: qa-lead, systems-designer, network-programmer, creative-director (senior)
Blocking items: 1 (one-line erratum, applied) | Recommended: 11
Summary: All five re-review-5 blockers resolved. The only blocker — the States table Ended row still said "only by Surrender" despite the ScriptEnd decision — was approved conditional on a one-line erratum, applied together with five more wording errata (shock-wave mention removed, WrongPhase code in AC, "< MIN_TANK_GAP", Damage 8(e) skips ring-outs in practice, lock released after the target-shot presentation with only the latest held move kept). No seventh review.
Prior verdict resolved: Yes
Findings:
- [ERRATUM, applied] States table Ended row: Surrender (PracticeExit) or ScriptEnd (tutorial steps 1–4)
- [BACKLOG] define the test displacement/explosion injection hook in core Test fixtures
- [BACKLOG] target coordinate range |x|,|z| ≤ 128 and ValueOutOfRange/NoValidPosition order AC (fields Dormant fixture)
- [BACKLOG] TurnRestart fake-clock fixture; Inactive-shooter AC; same-pass recheck of a target made Inactive in ① (new rule — backlog); missing state-table transitions
Reviewed-Content-Hash: design/gdd/practice-mode.md 01eb950809f399b8ad42aa020f694bffa60c492d
Reviewed-Content-Hash: design/registry/entities.yaml 13d3c0ff572cf8e6d58c76f8d40e55b7ec9c0d02
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 7101339e6019009359aaf55ded28463e3bc36cf4
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 267876ff2db0cef90248d460a2824ff4740bdb4b
Reviewed-Content-Hash: design/gdd/information-visibility.md bf8acc9d6e0fc77dc213a0b0bec8d397809315af
Reviewed-Content-Hash: design/gdd/tank-movement.md 3c49af4eb486daa9e4dd2ec6fdadc587541e8783
Reviewed-Content-Hash: design/gdd/items.md b57fa0bdc4b9c16977a8eda04fb65831f57f5de5
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/field-effects.md 4f8f7dddc28aac43dbf7455a580a2d3ea90ecd93
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md 6781baf1f5ee2403815c56c0c97b6483f301b44c
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 453c5cfc0ed6b4d04bcb7eb3256c504388ae6463
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 87854b3f21bf41536859ef986dd9ce2247b41905
Reviewed-Content-Hash: design/gdd/tutorial.md 40c0d3ae2ad6f447af9c46c9aa2141c5eaa58568
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md fedb0c17704aa4a5a27dcb772eac28a90fa4f6fc
Reviewed-Content-Hash: design/gdd/cpu-ai.md 1c3147af982f63bcfe82f0b3a62516ec4af1ad88
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md 97482a125c103c0ecf4baa6d9289c6f291f7f8de
Reviewed-Content-Hash: design/gdd/ballistics.md 26a105e8c01cc0fa060b744504daba1aad159061
Reviewed-Content-Hash: design/gdd/special-gauge.md 0e989e329811fbaa550956eda048fcee98039c22
Reviewed-Content-Hash: design/gdd/arena-level.md 5b17a465b2a62f1e3e5ebb664252f65df3bf0f27
Reviewed-Content-Hash: design/gdd/aiming.md f71a6234cc716e2d2286f681f31c71086cb1bc2b
Reviewed-Content-Hash: design/gdd/game-concept.md 77c20805e574eb054b40d6082fa1227c2e19c639
