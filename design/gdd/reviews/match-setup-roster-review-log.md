# Review Log — match-setup-roster.md

## Review — 2026-11-12 — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: M
Specialists: none (lean)
Blocking items: 3 | Recommended: 4
Summary: 인원 비례 수치(HP·피해 배율·턴 제한)는 레지스트리와 일치하고 계산으로 확인되었다. lastActedTurn 초기값이 Turn Delay Economy와 충돌하고, 뒤에 추가된 loadout·guideMode·cpuTier에 검증 규칙과 AC가 없으며, 시작 높이가 높이맵 이전 기준이다.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Rules 6·11: lastActedTurn = 0 vs Turn Delay Economy Rule 2 = −1
- [BLOCKING] Rules 1–2 / AC: loadout·guideMode·cpuTier·로컬 매치 Local 슬롯 수 검증과 AC 없음
- [BLOCKING] Formulas spawn_candidate: y = arena floor — 높이맵 지형 높이여야 함
- [RECOMMENDED] Rules 8: 참조 번호 오류(Core Rule 10 → 이 문서 Rule 10, Core Rule 9 → Arena 데이터)
- [RECOMMENDED] Rule 9: 초기 파워 60은 충전식 조준(Aiming)과 맞지 않음
- [RECOMMENDED] AC Rule 7: 경량·중량 기체 사례 없음
- [RECOMMENDED] AC Rule 13: "mode 필드"가 코어 F6 정규 바이트에 없음
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 57804e51b024a2c504816fa5d3cf4548ce9716fa
Reviewed-Content-Hash: design/registry/entities.yaml 2d77adf93e0163887add91f41bbf4ae69a2e9b80
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 31ff61b0909928cf16262ab3cd57a88b807f552e
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 241cc21328bc812ce84ff074e9b3a29798881d76
Reviewed-Content-Hash: design/gdd/arena-level.md b05362ae05bc9afaff6d2f091ab6435aba9f70bb
Reviewed-Content-Hash: design/gdd/aiming.md 803b722f07b36ead407978c7d2cbfab2e620b234
Reviewed-Content-Hash: design/gdd/information-visibility.md 1722afaad757f90ba1a189eaa6399c73d4baac22

## Revision — 2026-11-12 — blockers addressed (awaiting re-review)
- [FIXED] lastActedTurn = −1 (Turn Delay Economy Rule 2와 일치)
- [FIXED] Rule 1 itemsEnabled 추가, Rule 2 검증에 loadout·cpuTier·guideMode·Remote/Local 슬롯 규칙과 AC 추가
- [FIXED] 시작 y = 지형 높이 H(x, z)
- [FIXED] 참조 번호, 초기 파워 삭제(충전식), 경량·중량 AC, AC Rule 13(mode는 해시 제외)

## Review — 2026-11-12 (re-review) — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: M
Specialists: none (lean)
Blocking items: 1 | Recommended: 4
Summary: 지난 블로킹 3건은 모두 해결되었고 수치(531/718, 833/708/958, 턴 제한)는 계산과 레지스트리로 확인되었다. 그러나 MVP 사격장·튜토리얼이 쓰는 practice 설정(나 1 + 표적 1–4)과 튜토리얼 단계 6의 턴 제한 20을 이 문서의 설정·검증으로 만들 수 없다.
Prior verdict resolved: Yes
Findings:
- [BLOCKING] Rules 1–2, 7: practice 설정(팀 인원 불일치·Target 슬롯)과 턴 제한 지정을 표현할 필드 없음(Menus Rule 18, Tutorial Rule 9)
- [RECOMMENDED] Rule 2: 온라인 캐릭터 중복 거부가 검증 목록에 없음(Rule 3·AC에만 있음)
- [RECOMMENDED] Rules 1–2 / AC: 매칭과 친선전을 구분할 필드가 없어 guideMode 검증 불가
- [RECOMMENDED] Rule 10 / AC Rule 10: 초기 바람 2회 추첨(Field Effects Rule 16) 미명시
- [RECOMMENDED] Rules 9, 11 / AC Rule 9: 초기 포신 방향 저장 위치 미정, 0.01° 허용치가 0.1° 양자화와 불일치
(해시 미기록 — 리뷰한 문서를 같은 세션에서 바로 수정했으므로 다음 /design-review는 전체 재리뷰를 수행해야 함)

## Revision — 2026-11-12 (after re-review) — blockers addressed (awaiting re-review)
- [FIXED] Rule 1: `queue`·`practice`·`turnLimitOverride`·controller `Target` 추가; Rule 2 검증 확장(온라인 중복 캐릭터 포함)
- [FIXED] Rule 7: 사용자 결정 — 로컬 전용 `turnLimitOverride`(10–200), 튜토리얼 단계 6 = 20; 레지스트리 turn_limit 메모 갱신
- [FIXED] Rule 14 신설: practice 설정(Local 1 + Target 1–4, N = 2 기준 수치 — Claude 기본값, Open Question), AC Rule 14
- [FIXED] Rule 10 초기 바람 명시, Rules 9·11 초기 포신 방향 = presentation-sync 저장소(0.1°), AC 갱신

## Review — 2026-11-13 (re-review 2) — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: M
Specialists: none (lean)
Blocking items: 1 | Recommended: 1
Summary: 11-12 재리뷰의 블로킹(practice 설정·턴 제한 지정)은 해결되었다. 다만 새 Rule 14에서 내 탱크가 무작위 위치에 놓이는데 표적은 "정면 60 m" 같은 상대 거리로 지정되어(Tutorial Rule 4, Menus Rule 16), 제출 전에 표적 좌표를 정할 수 없고 표적 간격 검증도 없다.
Prior verdict resolved: Yes
Findings:
- [BLOCKING] Rule 14: 무작위 스폰 + 설정에 표적 절대 좌표 → 거리 프리셋을 좌표로 바꿀 수 없음; 표적 위치 검증(영역 안, 최소 간격) 없음
- [RECOMMENDED] Rules 7, 14: 배율용 N의 저장 위치(코어 F6) 미명시
(해시 미기록 — 리뷰한 문서를 같은 세션에서 바로 수정했으므로 다음 /design-review는 전체 재리뷰를 수행해야 함)

## Revision — 2026-11-13 — blockers addressed (awaiting re-review)
- [FIXED] Rule 14: practice에서 내 탱크는 팀 A 대체 시작 위치 0(고정점), 스폰 추첨 없음(Rule 10 (1)·(3) 생략); 표적 좌표 검증(높이맵 영역 안, 서로·나와 10 m 이상); AC 갱신
- [FIXED] Rule 7·14: `scalingN`(코어 F6) 명시

## Review — 2026-11-13 (re-review 3, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Scope signal: M (공정성 결정 Q6–Q8 모두 채택 시 L)
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior)
Blocking items: 5 | Recommended: 8
Summary: 일반 매치 경로(검증·스케일·추첨 순서)는 건전하고 수치는 레지스트리·검산과 일치한다. 블로킹은 국소적이며 대부분 practice 구성과 대체 시작 위치에 있다. 스폰 공정성·초기 딜레이는 리뷰 수정이 아닌 사용자 방향 결정으로 분리.
Prior verdict resolved: Yes (practice 내 탱크 고정점·표적 좌표 검증)
Findings:
- [BLOCKING] Rule 8 / Edge Case 1: 대체 시작 위치를 이미 배치된 아군과 대조하지 않음(10 m 미만 시작 → 영구 이동 불가), AC가 위반 상태를 통과
- [BLOCKING] Rule 14 / Interactions: 튜토리얼 5단계·강좌 C 표현 불가(초기 딜레이·게이지·선공 지정 필드 없음)
- [BLOCKING] Rules 8·14: field exclusion footprint 정의 없음, practice 프리셋→좌표 변환(정면 축·다중 표적 배치·무작위 범위·RNG·훈련장 기준점) 없음
- [BLOCKING] Rule 1 / Rule 12: 슬롯에 표시 이름·표적 position 필드 없음
- [BLOCKING] Rule 2 / AC Rule 14: 거부 사유 코드·검사 순서 없음 → Rule 14 AC가 Rule 2와 충돌
- [RECOMMENDED] Summary: "비슷한 시간에 끝남"(50–110턴), "격파 타수 일정"(±1) 정정
- [RECOMMENDED] initial_delay: "차이 1은 첫 라운드 뒤 무관" 주장이 거짓(반례 있음)
- [RECOMMENDED] Formulas: N vs scalingN, 턴 제한 10–200 반영
- [RECOMMENDED] Rule 10(2): 셋업 시 필드 배치 실패 동작 미정 → 추첨 수 계산 불가
- [RECOMMENDED] AC: 50% ± 1.5% 고정 시드, Rule 10 AC 독립 오라클, Rule 13 AC 재작성
- [RECOMMENDED] 예시 구역 값·Arena 규칙 번호 정정
- [RECOMMENDED] practice turn_limit 값, practice + turnLimitOverride 조합 정의
- [RECOMMENDED] CPU만 있는 Local 매치의 종료·시점 주체
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a3b3764a027fa350f6e7ff4e8a7797309a8a979
Reviewed-Content-Hash: design/registry/entities.yaml fb40b56c9fdbe0cb8b1aff60ee6008cc3ea6112a
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md d87b242ca5ecfab5da4b4889bcfb16cc2aaa06f1
Reviewed-Content-Hash: design/gdd/arena-level.md b05362ae05bc9afaff6d2f091ab6435aba9f70bb
Reviewed-Content-Hash: design/gdd/field-effects.md 5601ca94de0be703ec1bfa1e564a56e7e8c50e20
Reviewed-Content-Hash: design/gdd/tutorial.md 07cfb9a6189574492ead243ff825a1f827276e7c
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md 9d97aa64ddb230559a7b723a3a70ab72dac7bb8c
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 241cc21328bc812ce84ff074e9b3a29798881d76
Reviewed-Content-Hash: design/gdd/tank-movement.md 3c21c3151a7e14e131c42f6058b631495435caa9
Reviewed-Content-Hash: design/gdd/information-visibility.md 0ec19b09105984eaa4d11582d93e374246b34118
Reviewed-Content-Hash: design/gdd/ban-pick-phase.md 588a00b975d60332cdc3dfe58ce87b2f8eb50585
Reviewed-Content-Hash: design/gdd/aiming.md 803b722f07b36ead407978c7d2cbfab2e620b234
Reviewed-Content-Hash: design/gdd/character-weapon-archetypes.md d30cabfbf601475ed807450695a9f21581bc0106
Reviewed-Content-Hash: design/gdd/game-concept.md f1b8d8c8c364f94b1ef19b3e7d76a70e7fc16f23

## Revision — 2026-11-16 — blockers addressed (awaiting re-review)
- [FIXED] Rule 8 fallback: first slot from fallback[slotIndex] ≥ 10 m from every placed tank; Arena fallback slots ≥ 20 m apart (Arena Rule 9, registry fallback_slot_min_gap)
- [FIXED] Tutorial step 5 / lesson C: Local-only firstTeamOverride, initialDelayOverride[], initialGaugeOverride[]
- [FIXED] Practice placement contract and footprint: footprint = r + TANK_CLEARANCE (Rule 8, spawn formula); preset → coordinates, validation, origin in Practice Mode (Rule 14 now a short contract)
- [FIXED] Slot schema: displayName, position (Target), Online human slots are Remote, MatchState stores Human/Cpu/Target
- [FIXED] Rule 2: 16 reason codes in check order; ACs one case per code, order test, boundary passes
- [FIXED] User decisions: delay 0 for all (Rule 6, initial_delay), round limit ceil((50 + 10(N−2))/N) = 25/18/15/14 (Rule 7, round_limit), roundLimitOverride 5–100 (tutorial step 6 = 10)
- [FIXED] Recommended: Summary wording, hits-to-eliminate ±1, scalingN in formulas, setup field placement failure → Dormant (Field Effects Rule 6), fixed-seed ACs, independent golden-value oracle, Rule 13 AC rewritten, MVP example zone, CPU-only Local match stop action, Online "Local" slot
- [DEFERRED → Open Questions] playerRef identity, seed source ADR, spawn fairness after playtests, controller change after setup

## Review — 2026-11-16 (re-review 4, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: S
Blocking items: 5 | Recommended: 5
Summary: All five prior blockers resolved in the rules (fallback vs allies proven geometrically; 16 codes in order). Remaining: first actor undefined with delay overrides, ViewFor name split, a stale "= index" line, the fallback guarantee ignores enemies, and an unsatisfiable small-zone AC.
Prior verdict resolved: Yes (rules); ACs partially
Findings:
- [BLOCKING] Rules 6/11: first actor with initialDelayOverride undefined — apply Turn Delay next-actor selection to the initial state, then normalize
- [BLOCKING] Rule 12 / AC Rule 12: names in ViewFor → roster projection (with core)
- [BLOCKING] Interactions table (and Turn Delay table): stale "starting delays (= index)"
- [BLOCKING] Rule 8 / Arena Rule 9: free-fallback guarantee ignores enemy tanks — fallback slots > MIN_SPAWN_GAP from the opposing zone
- [BLOCKING] AC Rule 8: 12 × 30 m test zone cannot hold 4 fallback slots 20 m apart; fallback AC vacuous — allow out-of-zone slots, forced scenarios
- [RECOMMENDED] "at least as many turns" wording false after eliminations; missing checks (position/cpuTier on wrong kinds, practiceOrigin); Arena footprint reference; projection inclusion list + selfIndex; baseline configs and order-pair ACs
- [DEFERRED] first-mover ≤ 53% → playtest metric, compensation knob reserved
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 8bc1c3ad33ba0789b6981316efa0c04ccdb23701
Reviewed-Content-Hash: design/registry/entities.yaml f2ef72f2e1038e756683c23918f485272c0922c7
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 7ff34caeca99d1557be3c52be5d2c42f3e1d9efc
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
- [FIXED] Rule 6: first actor = Turn Delay next-actor selection on the initial state, then normalization; AC for overrides 60/0
- [FIXED] Rule 12: roster projection (inclusion list, selfIndex, no seed / enemy loadout / enemy cpuTier, CPU names hide tier); AC Rule 12 on the projection
- [FIXED] Interactions table (and Turn Delay table): stale "= index"
- [FIXED] Rule 8 + Arena Rule 9: fallback slots > MIN_SPAWN_GAP from the opposing zone and slots, may lie outside the zone; footprint measured from the field zone rectangle
- [FIXED] AC Rule 8: forced-fallback arena with cycling (fallback[2], [3], [0])
- [FIXED] Recommended: round-limit wording (eliminations shorten rounds — accepted), missing slot-field checks under ControllerNotAllowed, draw-log ACs, approved golden values

## Review — 2026-11-16 (re-review 5, full) — Verdict: APPROVED
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, network-programmer, performance-analyst, unity-specialist, level-designer, creative-director (senior) — fresh agents; main review did mechanical checks only
Scope signal: S
Blocking items: 0 | Recommended: 5
Summary: All five re-review-4 blockers resolved and no reviewer raised a new blocker. The forced-fallback test arena failing Arena build validation (LD) was ruled a recommended item: test fixtures skip release-arena validation. Recommended items are applied as errata without re-review.
Prior verdict resolved: Yes
Findings:
- [RECOMMENDED] AC Rule 8: test arena loaded by the test fixture loader (skips Arena Rules 5–8)
- [RECOMMENDED] AC Rule 8 (10,000 seeds): "inside its zone or on a fallback slot"
- [RECOMMENDED] override AC by slot, exercising normalization (100/40), equal overrides stored as 0/0
- [RECOMMENDED] announce the first actor's team when overrides change it
- [RECOMMENDED] squared-distance compare in double for spawn/fallback; roster projection gains mode, queue, practice, scalingN
- [BACKLOG] PracticeShape for initialGaugeOverride on targets, untested validation sub-cases, projection AC detail, Debris Basin rock positions, fallback range/line-of-sight checks
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a20c7672bb325c818ce9376d0726f3ea7915e0a
Reviewed-Content-Hash: design/registry/entities.yaml 4541885050240cbb3940e54a49cf3c40de8b6e2e
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 9d54b3947e782989c004335b0fb42540dcceb5c0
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

## Errata — 2026-11-16 (after APPROVED re-review 5; no re-review required)
- AC Rule 8: test arena via the core's test fixture loader; 10,000-seed AC allows fallback slots
- AC Rules 4–6: override by slot (100/40 → 60/0), equal overrides stored as 0/0
- Rule 6: UI announces the first actor's team; Rule 8: squared distances in double
- Rule 12: projection gains mode, queue, practice, scalingN
