# Review Log — deterministic-simulation-core.md

## Review — 2026-11-12 — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: XL
Specialists: none (lean)
Blocking items: 5 | Recommended: 1
Summary: 구조(선계산 타임라인·서버 권위·스트림 분리)는 견고하고 PCG32·SplitMix64·FNV 기준값은 계산으로 확인되었다. 다만 뒤에 작성된 GDD(이동·아이템·지형·필드·기체 등급)의 결정이 반영되지 않아 명령 집합, 정규 바이트, maxHp, Finalize 순서가 어긋나고 통과할 수 없는 AC가 2건 있다.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Core Rules 2·4 / AC Rule 4: 명령 집합 "정확히 5개"가 Tank Movement MoveInput(tick), Items UseItem·Fire.itemSlot, Menus 항복과 불일치
- [BLOCKING] F6: 정규 바이트에 지형 높이맵·필드 수명·아이템·남은 이동량·모드 없음(≈511 B vs Rule 10 ≈130 KB)
- [BLOCKING] Core Rule 14 / Dependencies: maxHp = floor(5000/N)이 레지스트리 max_hp_per_participant(hpBp 포함)와 불일치
- [BLOCKING] Core Rule 8 / States / AC Rule 9: Finalize 순서에 필드 수명 추첨 없음, 이동 중 장외·항복 전이 없음
- [BLOCKING] AC F5 · AC Rule 11: 12.3455 m(float32)는 12,345로 양자화됨(문서 12,346); 적 뷰 "모델·위치·포신·체력만"이 Info Visibility 표와 불일치
- [RECOMMENDED] Edge Cases: 방어 마감 여유 소유자가 Network Turn Sync로 표기(실제 Defense Timing, 2,000 ms)
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 31ff61b0909928cf16262ab3cd57a88b807f552e
Reviewed-Content-Hash: design/registry/entities.yaml 2d77adf93e0163887add91f41bbf4ae69a2e9b80
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 57804e51b024a2c504816fa5d3cf4548ce9716fa
Reviewed-Content-Hash: design/gdd/information-visibility.md 1722afaad757f90ba1a189eaa6399c73d4baac22
Reviewed-Content-Hash: design/gdd/tank-movement.md 3c21c3151a7e14e131c42f6058b631495435caa9
Reviewed-Content-Hash: design/gdd/items.md b3fcca9458ad8daa4bb0cd58ee2b2e43d02ad59f
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/field-effects.md 5601ca94de0be703ec1bfa1e564a56e7e8c50e20
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md c6e4576cb1685dab7a229556b0b9daf29c1ee91f
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 11d42d1de495c3cf1dbebcf3dc40d89337aecbe4

## Revision — 2026-11-12 — blockers addressed (awaiting re-review)
- [FIXED] 명령 집합: MoveInput(turnTick) · Fire(itemSlot, ×10 정수) · UseItem · SkipTurn · Timeout · DefenseResults · Surrender; Rule 2에 턴 tick 추가
- [FIXED] F6 정규 바이트: 필드 수명, 이동 거리·아이템, 지형 높이맵(132,098 B) 추가 — ≈133 KB, mode·guideMode는 해시 제외
- [FIXED] maxHp = floor(5000 × hpBp / (N × 10000)) (Rule 14, Dependencies, AC Rule 14: 833/708/958)
- [FIXED] Finalize 순서에 필드 수명 단계, 이동 중 장외 → Finalizing, Surrender → Ended (Rule 8, 상태 표, AC)
- [FIXED] AC F5 12.3455 → 12,345; AC Rule 11을 Info Visibility Rule 3 Public 행 기준으로
- [FIXED] 방어 마감 여유 소유자 → Defense Timing Judgement (2,000 ms)

## Review — 2026-11-12 (re-review) — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: XL
Specialists: none (lean)
Blocking items: 2 | Recommended: 4
Summary: 지난 블로킹 5건은 모두 해결되었다. 다만 Rule 10(클라이언트가 권위 상태 전체를 채택)이 Rule 11·Information Visibility Rule 6(ViewFor만 전송)·Destructible Terrain Rule 10과 모순되어 AC Rule 10이 온라인에서 통과할 수 없고, MVP인 사격장·튜토리얼의 practice 규칙(Menus Rule 18)이 코어에 없다.
Prior verdict resolved: Yes
Findings:
- [BLOCKING] Core Rules 10–11 / AC Rule 10: 턴별 전송 내용 모순(전체 상태 vs ViewFor), 클라이언트는 서버와 같은 바이트를 가질 수 없음
- [BLOCKING] Core Rules 3–4, 8 / States: practice 규칙(종료·딜레이 끔, 표적 체력 무한, 바람 지정, 지형 복구, 이동 무제한) 없음
- [RECOMMENDED] Summary: 명령 목록이 옛 5개
- [RECOMMENDED] Rule 10 vs F6: 상태 크기 ≈130 KB vs ≈133 KB
- [RECOMMENDED] Rule 5 / Edge Cases / AC Rule 5: Fire 값은 정수 ×10인데 NaN/∞ 사례가 남음
- [RECOMMENDED] Rule 9 / AC Rule 9: 설정 단계 추첨 소유자를 Arena & Level로 표기(실제 Match Setup Rule 10)
(해시 미기록 — 리뷰한 문서를 같은 세션에서 바로 수정했으므로 다음 /design-review는 전체 재리뷰를 수행해야 함)

## Revision — 2026-11-12 (after re-review) — blockers addressed (awaiting re-review)
- [FIXED] Rule 10: 사용자 결정 — 클라이언트는 뷰 상태만 보유, 서버는 수신자별 ViewFor + 뷰 해시 + 지형 해시 + 턴 이벤트 전송, 전체 상태·해시는 권위 전용. Rule 12에 뷰 정규 형식, AC Rule 10 4건으로 교체, Edge Case·상호작용 표 갱신
- [FIXED] Rule 15 신설: 사용자 결정 — practice 규칙을 코어에서 처리. `PracticeSet` 명령(Rule 4), 상태 표, F6 (9), AC Rule 15 5건. 세부 스위치 (a)–(g)는 Claude 기본값 → Open Question
- [FIXED] Summary 명령 목록, 상태 크기 표기, 정수 범위 검증(NaN 사례 제거), 설정 추첨 순서 소유자 = Match Setup Rule 10

## Review — 2026-11-13 (re-review 2) — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: XL
Specialists: none (lean)
Blocking items: 1 | Recommended: 4
Summary: 11-12 재리뷰의 블로킹 2건(턴별 동기화 모순, practice 규칙 부재)은 해결되었다. 새로 넣은 practice 규칙에서 Match Setup Rule 14의 "수치는 N = 2 기준"을 담을 상태 필드가 없어 표적이 2개 이상이면 피해 배율이 달라지는 구멍이 남았다. 리뷰와 수정을 같은 세션이 했으므로 독립 검증(새 세션 또는 full 모드)이 필요하다.
Prior verdict resolved: Yes
Findings:
- [BLOCKING] Rule 3 / F6 / Rule 15: 피해·체력 배율용 N을 저장하는 필드 없음(헤더는 participant_count뿐, Damage F2는 참가 인원 사용) — practice의 N = 2와 충돌
- [RECOMMENDED] Rule 10: FlightTimeline 전송 시점을 Finalize 뒤로 서술(방어 판정은 발사 직후 타임라인이 필요)
- [RECOMMENDED] Rule 15 (c)(d): 표적의 방어 판정 주체, 표적 사격이 턴 종료로 처리되는지 미정
- [RECOMMENDED] AC Rule 11: "Public 행과 정확히 같다"의 목록에 lastActedTurn·아이템 사용 플래그 없음
- [RECOMMENDED] Summary: "서버 상태 채택" 표현이 Rule 10(뷰 상태)과 다름
(해시 미기록 — 리뷰한 문서를 같은 세션에서 바로 수정했으므로 다음 /design-review는 전체 재리뷰를 수행해야 함)

## Revision — 2026-11-13 — blockers addressed (awaiting re-review)
- [FIXED] `scalingN` 추가(Rule 3, F6 헤더 scaling_n u8, Rule 15 (g)), Damage F2 변수 표 갱신
- [FIXED] Rule 10: 발사 직후 FlightTimeline 전송, Finalize 뒤에는 턴 결과 + 뷰; 클라이언트의 크레이터 적용 예외 명시
- [FIXED] Rule 15: 표적에는 방어 단계 없음(피해 감소 없이 적용), 표적 사격은 일반 Finalize로 종료; AC 1건 추가(280 피해, maxHp 2,500)
- [FIXED] AC Rule 11 목록, Summary 문구

## Review — 2026-11-13 (re-review 3, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Scope signal: L (practice 규칙 분리 시 M)
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior)
Blocking items: 7 | Recommended: 8
Summary: 틱·RNG·해시·수식의 뼈대는 독립 검산(SD·QA)으로 확인되었고 예시 값은 모두 맞다(F6 "≈0.6 KB"만 ≈0.8 KB). 결함은 최근 덧붙인 practice 규칙과 미작성 온라인 계약에 몰려 있으며, 턴 tick 계약과 CPU RNG 소유권은 "같은 입력 → 같은 결과"(Pillar 1)의 전제라 구현 전에 닫아야 한다. 온라인 세부(뷰 해시·시드 비밀성·float 불일치·버전 핸드셰이크)는 Network Turn Sync/ADR로 연기.
Prior verdict resolved: Yes (scalingN)
Findings:
- [BLOCKING] Rule 15 / PracticeSet: Local 사망·낙하·장외 시 진행 불능, 표적 사격(무기·조준 주체·간격·상태 전이·턴 소비) 미정, 고정 시 match stream 추첨 소비·필드 재추첨 순서 미정, 표적 이동 검증 없음
- [BLOCKING] Rule 15 ↔ Tutorial Rule 5·9: 튜토리얼 5단계(CPU·유리한 딜레이·연속 턴)를 practice로 표현 불가
- [BLOCKING] Rules 2·4: turnTick이 MoveInput에만 있어 Fire/UseItem/SkipTurn/Timeout 시점의 이동량이 명령 로그로 재현 불가, 상한·역행 검증 없음
- [BLOCKING] Rules 9·11 / F6(5): CPU 비공개 스트림이 해시 대상인데 추첨 주체·API 없음, 연출(생각 시간)이 같은 스트림 사용
- [BLOCKING] Rule 3 / F6: controller 종류, 가변 필드 슬롯 수, practice turn_limit 값이 상태에 없음; 스냅샷 범위(턴 경계) 미명시
- [BLOCKING] Rule 1 / Rule 10 / Overview / Interactions: 결정론 범위 3가지 서술, 리플레이 "seed + 명령만" vs "발산 턴 스냅샷"(기록 시점에 판별 불가)
- [BLOCKING] AC Rule 10·13 / F7: 온라인 AC는 Alpha 전 실행 불가, AC 13 기기·빌드 미지정·8 ms vs 10 ms, N_trials 1,000 vs CPU AI 격자 1,058(≈2,724)
- [RECOMMENDED] Rule 15(c): 표적 HP는 깎지 않기(피해 숫자 잘림 방지)
- [RECOMMENDED] Rule 8: 턴 시작 단계(이동·아이템 플래그 초기화, 아이템 만료) 추가
- [RECOMMENDED] F7: P_max = 24(듀얼 샷) → 최악 5.4 ms
- [RECOMMENDED] AC: Rule 15 AC(타이탄 2,875), Rule 8 AC1(공격자 2명 불가), Timeout AC, 통계 AC 고정 시드
- [RECOMMENDED] Field Effects와 바람 방향 타입·rand_chance/rand_bp 명칭 통일
- [RECOMMENDED] AC Rule 1 정적 스캔 보강(MathF, Sqrt, Dictionary 순회, static 가변, 불안정 정렬)
- [RECOMMENDED] 크레이터 정수 연산 ADR 후보(Destructible Terrain Rule 1과 충돌)
- [RECOMMENDED] 존재하지 않는 .claude/docs/technical-preferences.md 참조 제거
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md d87b242ca5ecfab5da4b4889bcfb16cc2aaa06f1
Reviewed-Content-Hash: design/registry/entities.yaml fb40b56c9fdbe0cb8b1aff60ee6008cc3ea6112a
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a3b3764a027fa350f6e7ff4e8a7797309a8a979
Reviewed-Content-Hash: design/gdd/information-visibility.md 0ec19b09105984eaa4d11582d93e374246b34118
Reviewed-Content-Hash: design/gdd/tank-movement.md 3c21c3151a7e14e131c42f6058b631495435caa9
Reviewed-Content-Hash: design/gdd/items.md b3fcca9458ad8daa4bb0cd58ee2b2e43d02ad59f
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/field-effects.md 5601ca94de0be703ec1bfa1e564a56e7e8c50e20
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md c6e4576cb1685dab7a229556b0b9daf29c1ee91f
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md eaf4f1335cbc4b6ccf95dd94b91487f86abff263
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 241cc21328bc812ce84ff074e9b3a29798881d76
Reviewed-Content-Hash: design/gdd/tutorial.md 07cfb9a6189574492ead243ff825a1f827276e7c
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md 9d97aa64ddb230559a7b723a3a70ab72dac7bb8c
Reviewed-Content-Hash: design/gdd/cpu-ai.md fe3a6e63cb94b94f812e3e4ff85f8a2982125be3
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md d30cabfbf601475ed807450695a9f21581bc0106
Reviewed-Content-Hash: design/gdd/ballistics.md 49b51bab03fab5498092da1d686463b2fd1a22c5
Reviewed-Content-Hash: design/gdd/special-gauge.md 8e98520314f3b98b0723c1a4be60d39aaa094280
Reviewed-Content-Hash: design/gdd/game-concept.md f1b8d8c8c364f94b1ef19b3e7d76a70e7fc16f23

## Revision — 2026-11-16 — blockers addressed (awaiting re-review)
User decisions 2026-11-13: practice rules split into `practice-mode.md`; Local tank invulnerable + returns to origin in practice; defense-practice target shot uses no turn (one shot after each own Fire); tutorial step 5 = normal Local 1:1 with initial overrides; initial delay 0 for all; round limit replaces turn limit; spawns stay independent random with a 10 m gap.
- [FIXED] Rule 15 / PracticeSet: Rule 15 reduced to switches (a)–(i); details, validation, draws, target shot and ACs moved to Practice Mode
- [FIXED] Tutorial step 5: now a normal Local match (Match Setup initial overrides)
- [FIXED] Turn tick: Rule 4a — every AwaitingCommand command carries turnTick, movement stepped up to t−1 before applying, non-decreasing, cap TURN_TICK_MAX 1,800, Timeout stamped at the cap; authority-issued commands named
- [FIXED] CPU streams: out of MatchState and hash, owned by CPU controllers; results enter only as commands (Rule 9, F4, F6 (5), AC Rule 9 + command-log replay AC)
- [FIXED] Rule 3 / F6: controller kind, acted-this-round, rounds completed / round limit, variable field slots, integer wind dir; turn-boundary-only state; display names / cpuTier outside; fields ≈0.8 KB
- [FIXED] Determinism unit (one runtime + build; same Web build in every browser) in Rules 1/10, Overview, Interactions; replay format → Replay (PROVISIONAL); online parts of Rule 10/12 marked PROVISIONAL
- [FIXED] AC: Rule 10 → in-process loopback harness (+ Chrome/Firefox replay equality), Rule 13 with reference scenario/device and 8 ms caller slicing, N_trials cap 2,800, P_max 24 (5.4 ms, AC ≤ 6 ms), Timeout + turn-tick ACs, Rule 5 split, Rule 8 projectile tie-break, fixed-seed statistics, flight-termination ACs rewritten, banned-API analyzer
- [FIXED] Rule 8: round step + round-limit check, turn-start step
- [NOT APPLIED] "technical-preferences.md does not exist" — the file exists

## Review — 2026-11-16 (re-review 4, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 7 | Recommended: 5
Summary: CPU streams, determinism unit, turn-boundary state and tutorial setup resolved; every documented example recomputed and matched. One mechanism hole remains — the turn tick only advances on a command, so ring-out while moving is detected late and a command-log replay breaks (Pillar 1). The rest are table/AC corrections. Trial API shape → ADR.
Prior verdict resolved: Partially (turnTick, practice, ACs)
Findings:
- [BLOCKING] Rules 4a/8: no way to advance the turn tick without a command — needs authority AdvanceTo(t), "validate → catch up → apply; drop on TurnEnded", read-only mid-turn query
- [BLOCKING] Rule 4a vs 15(a): above-cap ticks rejected vs clamped — rule: reject
- [BLOCKING] Rule 11 / AC Rule 11: display name and ally cpuTier required in ViewFor but live in the roster — split into a roster projection (Match Setup)
- [BLOCKING] Rule 5 / AC Rule 5: no core rejection code table or check order
- [BLOCKING] F6 (6): item field widths delegated to Items, which defines none
- [BLOCKING] Rule 8 / Damage Rule 13: no end reason for the tutorial script (ScriptEnd)
- [BLOCKING] AC: CPU AI AC 10 ms vs 8 ms; 2,800-trial cap needs a test override; "exactly N draws" breaks on rand_range rejection; worst-Fire AC cannot reach the limit with real data; Dual Shot second shell can end at spawn + limit
- [RECOMMENDED] command source table (Actor / AnyHuman / Authority); reduced Finalize hash/tick; Surrender tick and Ended hash; result fields and dormant/none encodings in F6; stale "in MatchState, hashed" wording; replay corpus from the same Web build
- [DEFERRED] trial API shape → ADR (GDD keeps a one-sentence contract)
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 7ff34caeca99d1557be3c52be5d2c42f3e1d9efc
Reviewed-Content-Hash: design/registry/entities.yaml f2ef72f2e1038e756683c23918f485272c0922c7
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 8bc1c3ad33ba0789b6981316efa0c04ccdb23701
Reviewed-Content-Hash: design/gdd/practice-mode.md 5711558ca563dc41f74fb4019b84623234d85160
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

## Revision — 2026-11-16 (after re-review 4) — blockers addressed (awaiting re-review)
Decisions 2026-11-16: practice defers defensive-item expiry to after the target shot; lesson C crisis boost moves to tutorial step 5; practice rhythm difference documented only; round-limit late compression accepted (wording fixed).
- [FIXED] Rule 4a: authority-only AdvanceTo(t), validate → catch up → apply, TurnEnded drop, Advance(t) logged, read-only mid-turn query, local clock (details → ADR); command source table
- [FIXED] Rule 4a/15: above-cap ticks always rejected; practice uses TurnRestart
- [FIXED] Rule 11 / AC Rule 11: names and cpuTier via Match Setup roster projection
- [FIXED] Rule 5: 10 rejection codes in check order; AC Rule 5 expects codes
- [FIXED] F6 (6): item widths (23 bytes per participant); header gains outcome / winner / end_reason; practice target state
- [FIXED] ScriptEnd command and end reason (Local tutorial)
- [FIXED] ACs: CPU AI slice 8 ms, 2,800 trials by test override, draw counts = rand calls (F3), worst-Fire test data, termination per spawn tick; ring-out AdvanceTo + TurnEnded ACs
- [FIXED] Recommended: Ended hash, reduced practice finalize has no hash, F1 ranges, F3 stream wording, P_max definition, replay-corpus OQ
- [DEFERRED] trial-context API shape and local clock → ADR (contract sentence in Rule 13)

## Review — 2026-11-16 (re-review 5, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents; main review did mechanical checks only
Scope signal: M
Blocking items: 6 | Recommended: 5
Summary: Most re-review-4 blockers resolved; all documented numbers recomputed and matched (F6 687 B / 132,785 B). Remaining defects sit in one place — the turn-tick and command-log contract (Ended hash mid-move, Advance value off by one, watermark, unmapped codes) — plus the Information Visibility roster split, a stale registry note, the Web turn-clock sentence and result enums. Scope frozen: one contract table, no new rules.
Prior verdict resolved: Partially
Findings:
- [BLOCKING] Rule 4a: Surrender/ScriptEnd mid-move → Ended hash not reproducible; Advance(t) value off by one and catch-up logging undefined; TickBackwards ignores how far AdvanceTo has stepped (watermark); AdvanceTo contract — rewrite as one contract table
- [BLOCKING] Rule 5: unmapped failures (Timeout in practice, runtime target move, no valid position, TargetFire after an action, Inactive shooter)
- [BLOCKING] Information Visibility (Approved) Rule 2/3/AC still put names and ally cpuTier in ViewFor
- [BLOCKING] registry practice_turn_tick_max note says "clamped"
- [BLOCKING] Rule 4a local clock: counts frames (2× fast at 120/144 Hz), no start point
- [BLOCKING] F6 outcome/winner/end_reason values (winner 0 = team A); ScriptEnd in practice contradicts Rule 15(b) (user decision: allow)
- [RECOMMENDED] state table transitions; turn-start practice exceptions; CPU solve finishes by trial count; test fixture loader + TickLimit; numeric ACs; MAX_TICKS_PER_FRAME in registry
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 9d54b3947e782989c004335b0fb42540dcceb5c0
Reviewed-Content-Hash: design/registry/entities.yaml 4541885050240cbb3940e54a49cf3c40de8b6e2e
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a20c7672bb325c818ce9376d0726f3ea7915e0a
Reviewed-Content-Hash: design/gdd/practice-mode.md 6860444004a7a798a7a97c266ec13bdc5ac6bdbf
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
Scope frozen (no new rules). User decision: ScriptEnd also allowed in practice.
- [FIXED] Rule 4a: one "turn-tick and command-log contract" table — watermark W, AdvanceTo semantics, TickBackwards against W, Advance(k + 1) logged in both ring-out paths, dropped commands not logged, Advance(W) before Surrender/ScriptEnd, sources, TargetFire/TurnRestart tagging
- [FIXED] Rule 5: NoValidPosition + practice mapping (Timeout, late TargetFire, Inactive shooter, target move)
- [FIXED] Information Visibility Rule 2 and AC: ViewFor + roster projection
- [FIXED] registry practice_turn_tick_max note; MAX_TICKS_PER_FRAME registered
- [FIXED] local turn clock: unscaled real time × 60, ≤ 4 ticks/frame, starts after the turn-start presentation, local authority only
- [FIXED] F6 enums (outcome, winner = team + 1, end_reason) and layout constant 132,171 + 71P + 23S; ends = 1 definition; target state AtPoint/Deferred/Inactive
- [FIXED] ScriptEnd in practice (Rule 4, 15(b), States); test fixture loader + TickLimit edge case; new ACs (Advance(51), TickBackwards vs AdvanceTo, Surrender replay with 3 AdvanceTo patterns)

## Review — 2026-11-16 (re-review 6, full, reduced panel) — Verdict: APPROVED
Review mode: full · Workflow: standard
Scope signal: S
Specialists: qa-lead, systems-designer, network-programmer, creative-director (senior) — fresh agents; blocking limited to unfixed prior blockers or contract/AC/cross-doc breaks
Blocking items: 0 | Recommended: 12
Summary: Every re-review-5 blocker resolved; network-programmer walked every turn-ending path and seed + setup + log reproduces every hash including Ended; F6 layout constant recomputed by all three. Five wording errata applied before approval (Timeout row, TargetFire/TurnRestart rows split, accumulator clock reset by TurnRestart, Ended-by-Surrender canonical values, Rule 4 AC "below W").
Prior verdict resolved: Yes
Findings:
- [BACKLOG] numeric codes for remaining enums (phase, controller, field state, telegraph, pin modes, target state)
- [BACKLOG] Rule 5 order AC; injected-clock AC; Surrender-replay AC wording; TurnEnded carries k
- [BACKLOG] Information Visibility rows for the mid-turn query and acted_this_round
- [BACKLOG → Network Turn Sync] online watermark constraint (PROVISIONAL)
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 7101339e6019009359aaf55ded28463e3bc36cf4
Reviewed-Content-Hash: design/registry/entities.yaml 13d3c0ff572cf8e6d58c76f8d40e55b7ec9c0d02
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 267876ff2db0cef90248d460a2824ff4740bdb4b
Reviewed-Content-Hash: design/gdd/practice-mode.md 01eb950809f399b8ad42aa020f694bffa60c492d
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
