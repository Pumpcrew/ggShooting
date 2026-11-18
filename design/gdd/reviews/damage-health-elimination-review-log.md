# Review Log — damage-health-elimination.md

## Review — 2026-11-18 (first review, full) — Verdict: MAJOR REVISION NEEDED
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: L
Blocking items: 10 | Recommended: 6
Summary: The integer damage formula F2 overflows int64 (numerator ≈ 2.3·10²³, denominator N×10²⁰ alone > int64; Int128/BigInteger unavailable or banned); approved docs are contradicted (Practice beam AC, Items repair vs "HP never regenerates", stale step letters make ACs fail); float enters the HP path; pending-hit, event and results contracts are incomplete; Pillar 5 is unsupported. Spec fixes plus design decisions → MAJOR.
Prior verdict resolved: First review
Findings:
- [BLOCKING] F2 overflow → data rule: every non-falloff bp factor is a multiple of 100; p = B×NUM×falloffBp×(amp/100)×(def/100)×(atk/100)×(idef/100), q = N×10¹²; bound 2p+q ≤ 4.7·10¹⁵ AC; damage range 1–1,170
- [BLOCKING] beam direct: horizontal < beamHitRadius → 10,000, kind Beam; outside → no damage (beam R is crater only); pending hit tick = strikeTick, projectile = marker index, amplified from marker
- [BLOCKING] float in HP path: distances and fall heights quantised to mm (round half up once), integer F1; fall formula stays in Destructible Terrain F3 (integer); AC per core Rule 10 (same runtime/build) + integer unit tests EditMode = dotnet test
- [BLOCKING] Rule 10 vs Items: heal only by items (repair 15% floor, team repair 8% within 30 m 3D, index order), maxHp clamp, on UseItem acceptance outside Finalize, Heal event (no gauge/discount), not for eliminated; anchor/jump pack fall exemptions in 8(c)/8(e); itemAtkBp, itemDefBp (shield snapshot at Fire), Big Boom R in pending hit; delete "Changes elsewhere: none"
- [BLOCKING] stale step letters (States 8d → 8f, Interactions fall 8c → 8e, Edge Cases 8c ×2 → 8e, AC 8d → 8f)
- [BLOCKING] total apply order: pending hit {target, attacker, projectile, tick, base, falloffBp, ampBp, itemAtkBp, itemDefBp, kind}, key (tick, attacker, projectile, target), event order = apply order; 8(e) per tank ascending: recorded cliff falls then settle fall; core Rule 6 points here
- [BLOCKING] Rule 9 event {tick, target, creditTo, projectile?, rawDamage, dealt, kind, relation, grade incl. None, amplified}; Rule 5 no defense phase → 10,000 grade None
- [BLOCKING] Rule 13/States: outcome None; Surrender/PracticeExit/ScriptEnd rows; per-participant totals derived from the event stream outside MatchState (core F6 unchanged)
- [BLOCKING] practice branch (Practice Rule 9: events and gauge, hp unchanged) in 8(a)/(d)/(e); practice return hook (e′) between 8(e) and 8(f)
- [BLOCKING] ranges (teamHp 0–2,875, teamMax 2,124–2,875, R 3–18), dates, Rule 6 "F2" (Field Effects, registry)
- [RULING] OffStage(pos) predicate (outside footprint or over a hole) owned by Destructible Terrain, referenced by 8(d), DT 4a, TM 5(c); move ends immediately, HP/elimination only in 8(d)
- [RECOMMENDED] round-limit UI as team HP ratio %; "900 vs 900" same class; min-1 AC with test weapon B 1; coverage ACs; Player Fantasy; rawDamage to Hit Feel for PERFECT halving
- [BACKLOG] Tuning Knobs; per-turn team HP record for Menus 9a graph; debris collision; ranked draw handling
- [DECISION 2026-11-18] keep Pillar 5 with an invariant: non-RingOut damage of one Fire ≤ 50% of the lowest maxHp (data validation on worst combinations); Self damage gets no delay discount (Ally keeps −10%); damage measured from the tank hit-sphere surface — the visible explosion radius R touching the sphere deals damage, no inner plateau (INNER_FULL removed), examples and ACs recomputed
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 88774f221bf78eed92832f729420de308ea32f74
Reviewed-Content-Hash: design/registry/entities.yaml a08966e237223f6b95c1946ed2721b9aebf73400
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
