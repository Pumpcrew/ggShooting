# Game Concept: VECTOR DUEL

*Created: 2026-10-29*
*Updated: 2026-11-12 — v2: 컨셉 프로토타입(PROCEED) 결과 반영*
*Status: Draft*

---

## Elevator Pitch

> 먼 미래의 3D 아레나에서 최대 4 대 4 팀이 턴을 주고받으며, 시점을 바꿔가며 정밀하게 포격하고
> 날아오는 탄은 타이밍을 맞춰 피해를 줄이는 **턴제 3D 포격 팀 대전** 게임이다.
> 바람과 필드를 읽는 눈, 한 방을 꽂는 손, 그리고 턴 딜레이를 아끼는 운영이 승부를 정한다.

---

## Core Identity

| Aspect | Detail |
| ---- | ---- |
| **Genre** | 턴제 포격(Artillery) 팀 대전 + 격투게임식 심리전 / 타이밍 판정 + 포트리스식 턴 딜레이 운영 |
| **Platform** | Web 브라우저 1차 출시 → PC(Steam 등) 2차 출시. 마우스·터치 입력 지원, **모바일은 가로 모드 고정** |
| **Target Audience** | 경쟁·숙달 지향 미드코어 (아래 Target Player Profile 참조) |
| **Player Count** | 1 대 1 ~ 4 대 4 팀전(양 팀 동일 인원). 리그 오브 레전드식 매칭 큐, 최대 1분 검색 후 부족 인원은 랭크 티어에 맞춘 CPU로 채움 |
| **Session Length** | 매치 1판 약 10~30분(인원에 비례), 일반 세션 30~90분 |
| **Monetization** | F2P + 시즌 패스(외형 스킨 등 코스메틱 전용, 게임 밸런스 영향 없음) |
| **Estimated Scope** | Large (48–72 months, solo) — 출시 캐릭터 40명 + 온라인 매칭·랭크 포함 기준 (Scope Tiers 참조) |
| **Comparable Titles** | 포트리스2 / 건바운드, Worms 시리즈, 철권·스트리트 파이터 6(랭크·리플레이 문화), 리그 오브 레전드(매칭 큐·랭크 티어) |

---

## Core Fantasy

날아오는 미사일을 마지막 순간에 흘려내고, 곧바로 바람과 회오리를 계산해 휘어 들어가는 한 방을
꽂는 **미래의 탑승형 포격 파일럿**. 탄이 날아가는 그 몇 초 동안 "맞을 것 같다", "증폭장을
지나 추가 피해가 들어가겠다"는 기대가 차오르고, 그 기대가 현실이 되는 순간 — 그리고 딜레이를
아껴 연속 턴을 잡아 진 판을 뒤집는 수 싸움 — 이것이 이 게임의 약속이다.

*(프로토타입 검증: 가장 좋았던 순간 = "맞출 수 있을 것 같다 싶을 때와 데미지가 추가로 들어갈 것 같다 싶을 때")*

---

## Unique Hook

**"포트리스 같은데, 3D로 조준하고, 상대 턴에도 할 일이 있다."**
상대의 탄이 나에게 날아오는 동안 착탄 직전 방어 입력을 하고, 리듬게임식 판정(Perfect / Great /
Miss)에 따라 피해가 일부 감소한다. 3D 다중 시점 조준(탱크·전체·X/Y/Z 축 즉시 전환·자유 시점)과
포트리스식 턴 딜레이(무기가 강할수록 다음 턴이 늦어지고, 명중하면 딜레이가 줄어 연속 턴을
노릴 수 있음)가 더해져, 턴제 포격의 "계산", 격투게임의 "반응·심리전", 턴 경제의 "운영"이 한
판 안에 공존한다.

---

## Player Experience Analysis (MDA Framework)

### Target Aesthetics (What the player FEELS)

| Aesthetic | Priority | How We Deliver It |
| ---- | ---- | ---- |
| **Challenge** (obstacle course, mastery) | 1 | 정밀 조준·바람 읽기·방어 판정·턴 딜레이 운영의 높은 스킬 천장, 실력 기반 랭크 |
| **Sensation** (sensory pleasure) | 2 | 탄 비행 중 기대감(추적 카메라·궤적), 격투게임급 타격감(히트스톱·흔들림·슬로모션) |
| **Fellowship** (social connection) | 3 | 최대 4 대 4 팀전, 팀 체력 합계 판정, 매칭 큐 |
| **Discovery** (exploration, secrets) | 4 | 바람·회오리·증폭을 활용한 궤적 발견, 40명 캐릭터 조합 |
| **Expression** (self-expression, creativity) | 5 | 캐릭터 선택·플레이 스타일, 코스메틱 스킨 |
| **Fantasy** (make-believe, role-playing) | 6 | 먼 미래 세계의 탑승형 파일럿 |
| **Narrative** (drama, story arc) | N/A | 스토리 중심 아님 (캐릭터 설정 수준) |
| **Submission** (relaxation, comfort zone) | N/A | 이완형 플레이는 목표 아님 |

### Key Dynamics (Emergent player behaviors)

- 시점 버튼(X/Y/Z, 전체)을 오가며 각도·방위·파워를 교차 검증하는 자기만의 조준 루틴을 만든다.
- 바람·회오리·증폭 영역을 "장애물"이 아니라 "무기"로 쓰는 우회 궤적을 연구하고 공유한다.
- 무기 선택이 "피해량 vs 턴 순서"의 거래가 된다: 가벼운 주무기로 연속 턴을 노릴지, 강한 보조무기·필살기로 한 방을 노릴지. *(프로토타입에서 발생한 창발 다이내믹)*
- 이동만 하고 턴을 넘겨(딜레이 20) 위치를 잡는 운영이 생긴다.
- 팀원끼리 오폭을 피하는 위치 선정과 포격 순서를 맞춘다.
- 필살기 게이지를 언제 쓰느냐를 두고 상대 게이지까지 읽는 수 싸움이 생긴다.
- 패배 후 리플레이를 보고 원인을 분석해 다시 도전한다.

### Core Mechanics (Systems we build)

1. **3D 탄도 포격** — 각도·방위·파워 입력, 결정론적 탄도 물리, 바람(수평 가속), 무기별 탄 패턴(다연발/강력 단발/위성 레이저/화살 등)
2. **다중 카메라 조준 시스템** — 탱크 시점, 전체 시점, X/Y/Z 축 즉시 전환(직교 투영), 자유 시점; 줌(스크롤/핀치), 회전(우클릭/세 손가락)
3. **턴 딜레이 경제** — 이동·주무기·보조무기·필살기·턴 넘기기의 딜레이 누적, 최저 딜레이 참가자가 다음 행동(연속 턴), 명중 할인
4. **방어 타이밍 판정** — 피격 직전 입력, Perfect/Great/Miss에 따른 피해 일부 감소(보조 비중), 판정 주체 분리(본인/CPU/원격 사용자)
5. **캐릭터 무기 키트 + 필살기 게이지** — 주무기·보조무기·전용 필살기, 상대 최대체력 대비 피해 비율로 게이지 충전
6. **필드 효과** — 바람(턴 종료 시 랜덤 변경), 회오리(상승 후 사출), 증폭 등 버프/너프 영역; 모든 탄에 적용

---

## Combat Rules (Prototype-Validated Baseline)

프로토타입 v7에서 플레이로 확인한 규칙이다. 수치는 모두 임시값이며 각 시스템 GDD의 Tuning Knobs로 옮긴다.

| 규칙 | 값 / 동작 |
|---|---|
| 개인 체력 | **5000 ÷ 참가 인원**(CPU 포함). 1:1 = 2500, 4:4 = 625 |
| 무기 피해 배율 | 기본 피해 × 10 (체력 상향에 맞춤 — 1:1 기준 강타형 약 9발 KO) |
| 턴 제한 시간 | 내 턴 30초. 초과 시 대기 처리(딜레이 50) |
| 총 턴 수 | **인원 비례: 1인당 25턴 × 참가 인원**(1:1 = 50턴, 4:4 = 200턴). 종료 시 **팀 체력 합계**로 승패, 동률은 무승부 |
| 이동 | 방향키(시점 기준) / 모바일 D-pad, 턴당 20m, 상대와 최소 10m |
| 턴 딜레이 | 이동 1/m < 주무기 60 < 보조무기 80 < 필살기 110. 턴 넘기기 20, 시간초과 50 |
| 다음 행동 | 누적 딜레이가 가장 낮은 참가자. 동률이면 더 오래전에 행동한 쪽. 매 턴 최솟값으로 정규화 |
| 명중 할인 | 상대 명중 시 이번 턴 딜레이 −20%. 상대는 못 맞히고 자신·아군만 맞히면 −10% |
| 오폭 | 모든 탄은 자신·아군도 피해를 입힌다 |
| 방어 판정 | Perfect ±70ms → 피해 −50%, Great ±160ms → −25%, Miss → 0%. 성공 시 게이지 소량(+8/+4) |
| 판정 주체 | 내 캐릭터 = 직접 입력(나에게 피해가 올 때만 창이 열림), CPU = 랜덤 자동, 다른 사용자 = 본인 기기에서 직접 |
| 필살기 게이지 | 상대 최대체력 1% 피해당 1.2 |
| 바람 | 0~10단계, 단계당 수평 가속 0.6 m/s², 방향 랜덤. **턴 종료 시 45% 확률로 변경** |
| 회오리 | 진입 시 나선 상승 → 꼭대기에서 마지막 회전 방향으로 사출. **⚠ 탄이 너무 멀리 감 — 탈출 높이·속도 조정 필요** |
| 증폭 영역 | 통과한 탄 피해 ×1.5 |
| 위성 레이저 | 표식탄(포물선, 바람·필드 영향) 착탄 → 상공에 위성 도착 → 1초 후 수직 레이저 |

---

## Player Motivation Profile

### Primary Psychological Needs Served

| Need | How This Game Satisfies It | Strength |
| ---- | ---- | ---- |
| **Autonomy** (freedom, meaningful choice) | 캐릭터 40명·무기·시점·궤적 선택, 딜레이 운영, 필살기 사용 시점 | Supporting |
| **Competence** (mastery, skill growth) | 명중·판정 피드백, 실력 기반 랭크 티어, 리플레이 분석 | Core |
| **Relatedness** (connection, belonging) | 팀전, 매칭 큐, 리플레이·명장면 공유 | Supporting |

### Player Type Appeal (Bartle Taxonomy)

- [x] **Achievers** — How: 랭크 티어 상승, 캐릭터별 숙련도, Perfect 판정 기록
- [x] **Explorers** — How: 바람·필드를 이용한 궤적 연구, 40명 캐릭터 조합
- [x] **Socializers** — How: 팀전 협동, 리플레이 공유 (부차적)
- [x] **Killers/Competitors** — How: 랭크 대전, 역전승, 상대를 압도하는 운영

### Flow State Design

- **Onboarding curve**: 첫 10분 튜토리얼 — (1) 탱크 시점 정지 표적 → (2) X/Y/Z·전체 시점으로 궤적 보정 → (3) 바람 읽기 → (4) 방어 타이밍 → (5) 턴 딜레이·연속 턴 → (6) 쉬운 CPU와 1:1. *(프로토타입 첫 명중 3~4턴 = 기준선 경계 → 조준 학습 지원 필요)*
- **Difficulty scaling**: 랭크 티어 기반 매칭, CPU 난이도도 티어에 맞춤.
- **Feedback clarity**: 명중 거리·판정 등급 즉시 표시, 다음 턴 예측(딜레이), 매치 후 명중률·Perfect 비율 요약.
- **Recovery from failure**: 즉시 재매칭, 리플레이로 원인 학습.

---

## Core Loop

### Moment-to-Moment (30 seconds)

- **내 턴(30초)**: 시점을 전환하며 필드(바람·회오리·증폭)와 적·아군 위치를 읽고 → 필요하면 이동 → 무기(주/보조/필살)를
  딜레이와 저울질해 선택 → 각도·방위·파워 결정 후 발사(또는 턴 넘기기) → 탄 추적 카메라 속 기대감 → 명중 타격감.
- **다른 참가자의 턴**: 날아오는 탄이 나에게 피해를 줄 때 착탄 직전 방어 입력 → 판정 → 피해 감소 연출. 그 외에는 다음 턴 순서와 바람 변화를 지켜본다.

### Short-Term (5-15 minutes)

HP를 주고받으며 게이지가 차고, 바람이 바뀌고, 딜레이 순서가 흔들린다. 연속 턴 한 번이 판을 뒤집을 수 있다.

### Session-Level (30-90 minutes)

매칭 큐 → 매치 여러 판. 매치 사이가 자연스러운 정지점이며, 리플레이로 명장면·패배 원인을 확인한다.

### Long-Term Progression

랭크 티어, 캐릭터별 숙련도, 코스메틱 해금(패스). **능력치 성장·판매 없음.** 최종 목표: 최고 티어, 40명 캐릭터 마스터.

### Retention Hooks

- **Curiosity**: 새 맵·새 필드 효과·시즌 스킨
- **Investment**: 랭크 티어, 캐릭터 숙련도, 보유 스킨
- **Social**: 팀 매칭, 라이벌 재대전
- **Mastery**: Perfect 판정률, 명중률, 티어 상승

---

## Game Pillars

### Pillar 1: 실력이 곧 결과 (Skill Decides)
승패는 플레이어의 판단과 조작이 정한다.

*Design test*: "랜덤 요소 vs 예측 가능"에서 고민되면 예측 가능한 쪽을 택한다 — 바람·필드 효과는 미리 보이고 결정론적으로 작동한다(바람 변경 자체는 랜덤이지만, 변경된 값은 쏘기 전에 항상 공개).

### Pillar 2: 빈 턴은 없다 (No Idle Turn)
다른 참가자의 턴에도 플레이어에게 의미 있는 판단과 입력이 있다.

*Design test*: "대기 연출 vs 플레이어 입력"에서 고민되면 입력을 택한다.

### Pillar 3: 한 방은 묵직하게 (Every Hit Lands Hard)
명중과 회피 모두 격투게임급 타격감으로 전달한다.

*Design test*: "깔끔한 정보 표시 vs 연출"에서 고민되면 연출을 먼저 보여주되, 결과 수치는 즉시 함께 표시한다.

### Pillar 4: 읽을 수 있는 변수 (Readable Chaos)
판마다 필드가 달라 늘 새롭지만, 읽는 사람이 이긴다.

*Design test*: "새로운 변수 추가 vs 기존 변수 명확화"에서 고민되면 명확화를 택한다.

### Pillar 5: 끝까지 모른다 (Comeback Window)
지고 있는 쪽에도 실력으로 뒤집을 수단이 남아 있다.

*Design test*: "앞선 쪽 보상 강화 vs 뒤진 쪽 기회"에서 고민되면 기회를 택한다.

### Anti-Pillars (What This Game Is NOT)

- **NOT Pay-to-Win**: 능력치·유리함을 판매하지 않는다 — Skill Decides를 무너뜨린다.
- **NOT 숨겨진 랜덤**: 랜덤 치명타·피해 편차를 넣지 않는다 — Skill Decides와 Readable Chaos를 훼손한다.
- **NOT 실시간 액션 게임**: 방어만으로 이길 수 있게 하지 않는다 — 방어 판정은 피해 일부 감소의 보조 수단이다.
- **NOT 스킵 불가 장연출**: 긴 컷신·필살기 연출을 강제하지 않는다 — No Idle Turn과 충돌한다.
- **NOT 한 화면에 모든 정보**: 상황에 필요한 UI만 보여준다 — 프로토타입에서 모바일 UI 과밀이 확인됨(Readable Chaos).

---

## Visual Identity Anchor

*(Lean 리뷰 모드로 art-director 게이트를 건너뛰어 아래는 초안 제안이며, `/art-bible`에서 확정한다.)*

**Direction: "Neon Hard-Light Arena"** — 어두운 미래 아레나 위에 탄도·영역·판정이 빛으로 또렷하게 떠오른다.

**Visual rule (one line)**: *게임 플레이에 영향을 주는 모든 것은 빛나고, 장식은 빛나지 않는다.*

**Supporting principles**:
1. **궤적이 주인공** — 탄 궤적·조준 가이드·바람·회오리·증폭 영역은 고채도 발광, 배경은 저채도. *Design test*: 배경 디테일 vs 궤적 가독성이면 가독성.
2. **판정은 색으로 즉시 읽힌다** — Perfect/Great/Miss, 버프/너프 영역, 아군/적군이 색과 형태로 구분(색약 대응 형태 병기). *Design test*: 새 효과가 기존 색 언어와 겹치면 형태로 구분하거나 추가하지 않는다.
3. **묵직한 금속 기체 + 사람 파일럿** — 캐릭터는 탑승한 사람이 보이는 실루엣, 무기 타입이 실루엣만으로 구분되게. *Design test*: 디테일 vs 실루엣 구분이면 실루엣.

**Colour philosophy**: 남색·차콜 무대 위에 아군 시안, 적군 마젠타, 버프 그린, 너프 앰버, Perfect 화이트-골드. 웹 성능을 고려해 고비용 후처리보다 발광 머티리얼과 블룸 최소 사용.

---

## Inspiration and References

| Reference | What We Take From It | What We Do Differently | Why It Matters |
| ---- | ---- | ---- | ---- |
| 포트리스2 / 건바운드 | 턴제 각도·파워 포격, 바람·회오리, 턴 딜레이·연속 턴, 위성 레이저, 팀전 | 3D 공간 + 다중 시점 조준, 피격 시 방어 판정, 사람 탑승 캐릭터 | 장르의 핵심 재미가 검증되어 있음 |
| Worms 시리즈 | 다양한 무기와 지형 변수의 턴제 대전 | 실력 대전과 타격감 중심, 하드한 미래 톤 | 턴제 포격이 장수 IP가 될 수 있음 |
| 철권 / 스트리트 파이터 6 | 심리전, 게이지 운영, 랭크·리플레이 문화, 타격감 | 턴제 구조 안에 반응·심리전을 이식 | 실력 기반 경쟁 커뮤니티의 지속성 |
| 리그 오브 레전드 | 매칭 큐, 동일 인원 팀전, 랭크 티어 | 검색 1분 후 티어 맞춤 CPU로 빈자리 채움 | 대기 없는 매칭과 티어 기반 동기 |
| DJMAX | Perfect/Great 판정의 쾌감 | 방어 입력에 판정 적용(피해 감소 보조) | 타이밍 판정 자체가 강한 동기 |
| Rocket League | 실력으로만 이기고 외형만 파는 F2P | 동일 원칙 채택 | 공정 과금 모델의 상업적 가능성 |

**Non-game inspirations**: 하드 SF 영화·애니메이션의 메카/탑승형 기체 연출, 격투 스포츠 중계의 슬로모션 리플레이, 레이싱 기록 도전의 고스트·타임어택 문화.

---

## Target Player Profile

| Attribute | Detail |
| ---- | ---- |
| **Age range** | 18–40 (포트리스 세대 30대 + 경쟁 게임 20대) |
| **Gaming experience** | Mid-core ~ Hardcore |
| **Time availability** | 평일 짧은 세션(1:1·2:2), 주말 긴 세션(4:4) |
| **Platform preference** | 설치 없이 바로 하는 웹 → 본격적인 PC |
| **Current games they play** | 철권 8, 리그 오브 레전드, 스트리트 파이터 6 |
| **What they're looking for** | 과금 없이 실력으로만 겨루는, 짧고 굵은 수 싸움 팀 대전 |
| **What would turn them away** | Pay-to-win, 운으로 결정되는 판, 긴 매칭 대기, 스킵 불가 연출, 복잡한 UI |

---

## Technical Considerations

| Consideration | Assessment |
| ---- | ---- |
| **Recommended Engine** | 미정 — `/setup-engine`에서 결정. 조건: 웹(WebGL/WebGPU) 빌드 품질·용량, 이후 PC 빌드, 첫 게임 학습 곡선, 엔진 교체 가능성 대비(게임 규칙 로직을 엔진 의존 코드와 분리). 프로토타입은 three.js로 웹 3D 성능 문제 없이 동작 |
| **Key Technical Challenges** | 결정론적 3D 탄도(바람·회오리·증폭) — 서버·클라이언트 동일 결과 필요, 최대 8인 턴 동기화, 매칭 큐 + 티어 맞춤 CPU 채움, 원격 방어 판정 입력의 시간 검증(치트 방지), 다중 카메라와 마우스·터치 제스처 통합, 웹 성능·로딩 용량 |
| **Art Style** | 3D stylized (Neon Hard-Light, 초안) |
| **Art Pipeline Complexity** | High (custom 3D) — 캐릭터 40명. 공통 기체 + 파일럿·무기 모듈 조합으로 제작량을 줄이는 구조가 필수 |
| **Audio Needs** | Moderate — 타격·판정 사운드가 핵심, 음악은 아레나 테마 소수 |
| **Networking** | Client-Server: 계정/인증(SNS 로그인·탈퇴), 매칭 큐(최대 1분), 랭크 티어, 턴 동기화(턴제라 지연 허용폭 큼, 방어 판정 창만 시간 민감), CPU 대체 |
| **Content Volume** | 출시: 캐릭터 40명(각 주무기·보조무기·필살기), 맵 3~5, 필드 효과 3~4종(바람·회오리·증폭 + α) |
| **Procedural Systems** | 필드 배치·바람의 제한적 랜덤(쏘기 전 항상 공개, 이후 결정론적) |

---

## Risks and Open Questions

### Design Risks
- 다른 참가자의 턴이 많은 4:4에서 "빈 턴"이 늘어날 수 있다(내가 피격 대상이 아닐 때 할 일이 적음).
- 방어 판정이 보조라 체감 가치가 낮으면 No Idle Turn이 형식적이 될 수 있다.
- 바람·회오리·증폭이 겹치면 운으로 느껴질 수 있다(Readable Chaos와 충돌).
- 회오리 탈출 거리 과다(프로토타입 확인).
- 3D 조준 학습 곡선 — 첫 명중 3~4턴(기준선 경계).
- 캐릭터 40명의 밸런스: 무기 키트 120종(40 × 3)과 딜레이 경제의 상호작용.

### Technical Risks
- 웹 브라우저 3D 성능·용량, 모바일 브라우저 가로 고정·세 손가락 제스처 충돌.
- 결정론적 물리의 서버·클라이언트 일치(부동소수점 차이).
- 첫 게임에서 매칭·랭크·계정 백엔드 구축.
- 원격 방어 판정의 지연·조작 문제.
- 엔진 변경 가능성 — 게임 규칙 로직의 엔진 독립성.
- *TD-FEASIBILITY: Lean 모드로 미평가(NOT ASSESSED).*

### Market Risks
- 턴제 포격은 니치 장르이며, 3D화가 기존 팬의 기대와 다를 수 있다.
- 동시접속이 적으면 매칭이 CPU 위주가 되어 경쟁 경험이 약해진다.
- 코스메틱 전용 F2P는 높은 동시접속 규모가 있어야 지속 가능하다.

### Scope Risks
- **출시 캐릭터 40명이 가장 큰 범위 위험이다.** 캐릭터 1명당 3D 모델·리깅·무기 3종·이펙트·밸런스를 1인 개발로 약 2~3주로 잡으면 캐릭터만 80~120주다. 완화책: 공통 기체 + 파일럿·무기 모듈 조합, 무기를 데이터로 정의하는 아키타입 시스템, 에셋 스토어 활용.
- 온라인 매칭·랭크·계정·패스 결제 등 라이브 운영 기능.
- *PR-SCOPE: Lean 모드로 미평가(NOT ASSESSED).*

### Open Questions
- 4:4에서 피격 대상이 아닌 턴에 무엇을 하게 할 것인가? → 시스템 설계 단계에서 결정(예: 다음 턴 조준 준비, 관전 예측).
- 회오리 탈출 높이·속도·회오리 높이의 적정값은? → 회오리 GDD Tuning Knobs + 스파이크.
- 40명 캐릭터를 몇 개 무기 아키타입으로 구성할 것인가? → 캐릭터 시스템 GDD.
- 티어별 CPU 난이도(조준 오차·판정 확률)는? → CPU AI GDD.
- 웹 목표 성능(예: 중급 노트북 60fps)이 8인 매치에서 가능한가? → `/setup-engine` 후 기술 스파이크.

---

## MVP Definition

**Core hypothesis**: 3D 다중 시점 조준·피격 시 방어 판정·턴 딜레이 운영이 들어간 팀 턴제 포격전이
CPU 상대로도 30분 이상 "한 판 더"를 부를 만큼 재미있다. *(컨셉 프로토타입에서 1차 확인 — MVP는 실제 엔진·실제 아트 방향으로 재검증)*

**Required for MVP**:
1. 3D 아레나 맵 1개, 결정론적 탄도(바람 포함)
2. 다중 카메라(탱크·전체·X/Y/Z·자유) + 줌/회전(마우스·터치), 모바일 가로 고정
3. 턴 딜레이 경제(이동·무기별 딜레이, 연속 턴, 명중 할인, 턴 넘기기, 30초 제한, 인원 비례 턴 수)
4. 방어 타이밍 판정(본인 입력 / CPU 랜덤)
5. 무기 아키타입 4종(다연발·강타·위성 레이저·화살)의 캐릭터 4명 — 각 주무기·보조무기·필살기
6. 필드 효과: 바람, 회오리(조정판), 증폭
7. 1:1 ~ 4:4 로컬 매치(빈자리는 CPU, 난이도 선택) — 이후 매칭 큐의 "CPU 채움" 경로와 같은 로직
8. 상황별 HUD(내 턴/피격/관전) — 프로토타입 UI 과밀 해결
9. 타격감 기본(히트스톱·흔들림·판정 이펙트)

**Explicitly NOT in MVP** (defer to later):
- 회원가입·SNS 로그인·탈퇴, 온라인 매칭 큐, 랭크 티어
- 캐릭터 5~40번째, 추가 맵
- 리플레이, 패스·스킨 결제
- PC 빌드

### Scope Tiers (if budget/time shrinks)

| Tier | Content | Features | Timeline |
| ---- | ---- | ---- | ---- |
| **MVP** | 맵 1, 캐릭터 4(아키타입 4), 필드 효과 3 | 핵심 루프 + 턴 딜레이 + 로컬 팀전(CPU) | 16–24 weeks |
| **Vertical Slice** | 맵 1(완성 품질), 캐릭터 6 | + 튜토리얼, 최종 품질 아트·사운드 1세트, 캐릭터 제작 파이프라인 확립 | +20–28 weeks |
| **Alpha** | 맵 3, 캐릭터 16 | + 회원제·SNS 로그인·탈퇴, 온라인 매칭 큐(1분 → 티어 맞춤 CPU 채움), 리플레이 | +40–56 weeks |
| **Full Vision (출시)** | 맵 3~5, **캐릭터 40** | + 랭크 티어, 시즌 패스(코스메틱), 웹 출시 → PC 출시, 폴리싱 | 총 208–312 weeks (48–72 months, solo) |

시간이 부족할 경우의 대안(사용자 결정 사항): 캐릭터 수를 줄여 먼저 웹 출시하고 시즌마다 추가하면 출시를 약 1~2년 앞당길 수 있다. 현재 결정은 **출시부터 40명**.

---

## Prototype Findings

- 리포트: `prototypes/vector-duel-concept/REPORT.md` — 가설 CONFIRMED, 판정 **PROCEED** (2026-11-11)
- 바뀐 전제: 1:1 → 최대 4:4 팀전, 직선 레이저 → 위성 레이저, 모바일 세로 → 가로 고정
- 해결할 문제: 회오리 탈출 거리, 모바일 UI 과밀, 조준 학습 곡선(첫 명중 3~4턴)
- 창발 다이내믹: 턴 딜레이로 무기 선택이 턴 경제 문제가 됨
- 테스터 1명(개발자 본인) → Vertical Slice에서 외부 플레이테스트 필수

---

## Next Steps

- [ ] Fill in CLAUDE.md technology stack based on engine choice (`/setup-engine`)
- [ ] Validate concept (`/design-review design/gdd/game-concept.md`)
- [ ] Stage gate (`/gate-check`)
- [ ] Visual identity (`/art-bible`)
- [x] **Prototype core idea** — PROCEED (2026-11-11)
- [ ] Decompose concept into systems (`/map-systems`)
- [ ] Design each system (`/design-system [system-name]`) — use prototype learnings in Tuning Knobs and Formulas sections
- [ ] Build vertical slice in Pre-Production (`/vertical-slice`) — external playtest
- [ ] Validate core loop with playtest (`/playtest-report`)
- [ ] Plan first milestone (`/sprint-plan new`)
