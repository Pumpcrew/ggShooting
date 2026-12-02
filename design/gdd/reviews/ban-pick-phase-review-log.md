# Ban/Pick Phase — Review Log

## Review — 2026-12-02 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: network-programmer, ux-designer, systems-designer, qa-lead
Creative director verdict: NEEDS REVISION (not MAJOR — 20 s simultaneous flow, irreversible Ready, no duplicates, map ban + host pick stay; spec gaps plus one contradiction with Items Rule 16)
Blocking items: 7 | Recommended: 8

Blocking (merged): B1 time/authority + message protocol; B2 leave vs disconnect; B3 index used before Setup; B4 randomness (Arena F4→F3, modulo bias, resolve order); B5 visibility vs Items Rule 16 / Match Setup Rule 12; B6 tutorial lesson F local script mode unspecified; B7 UX (ban/pick input, phone grid, single-tap irreversible Ready).

- [DECISION 2026-12-02] Ready is confirmed by holding 0.5 s (progress ring); label shows "Ready(밴 없음)" when the ban is unused
- [DECISION 2026-12-02] Disconnect: reconnect within 5 s continues, longer → match cancelled (explicit leave / tab close cancels at once)
- [DECISION 2026-12-02] A character that is only claimed (not Ready) can be banned; the claimer's pick is released; Ready characters cannot be banned
- Claude defaults: select then [Pick]/[Ban ✕] buttons; F1 ban cap C − N; pre-queue preferred characters → Open Question; lesson F timeout = failure with an auto-Ready note.

### Revision (2026-12-02)
- [FIXED] Rule 1a slot order instead of index; Rule 2a server deadline / receive-time / serial queue; Rule 3 pending state, claimed-ban, hold Ready; Rules 4–7 map list (Training excluded), duplicate map ban; Rule 10 resolve order + logging; Rule 11 leave / 5 s disconnect / friendly room / host; Rule 12 result field sources + SetupRejected; Rule 13 Public / Team table; Rule 14 lesson F local mode; F0 reducer + rejection codes + clientSeq / phaseRev / snapshot; F1 C − N cap; F2 IBanPickPicker rejection sampling; F3 Arena F3; States; Player Fantasy; Tuning Knobs; V/A shapes; UI (phone, keyboard); ACs; PROVISIONAL marks.
- Cascades: Tutorial lesson F row reference; registry banpick_* constants.
- Round 1 (network-programmer, ux-designer, systems-designer (fresh agent — original lost after a session restart), qa-lead): network, systems, qa PASS; ux FAIL — lesson F success condition differed from Tutorial; 6 s demo condition contradictory; Enter used for both pick and Ready.
- [FIXED] Rule 14 + Tutorial lesson F row: pick + Ready within 20 s, ban optional; demo only for a highlighted-not-picked character (ACs); keyboard Ready = hold R 0.5 s (Enter only on the Ready button), repeat ignored (AC); phone 800×360 / textScale 150% AC; "Ready(밴 없음)" only when a ban is possible; Leave not guaranteed on tab close → 5 s rule; Resolving waits for a disconnected participant's window (AC); 8,000 ms exact AC.
- Round 2: ux PASS. All four PASS.
- Verdict: APPROVED 2026-12-02.

- Commit: a3957ef
