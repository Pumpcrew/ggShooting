# Technical Preferences

<!-- project.yaml at the repo root is the machine-readable source of truth for
     engine, specialists, naming, performance, platform, and testing.framework.
     This file is the human-readable LEGACY FALLBACK: agents and skills resolve
     each key from project.yaml first and fall back here only when the
     project.yaml key is absent. /setup-engine dual-writes both.
     Forbidden patterns and allowed libraries are NOT migrated — they live only
     in this file. Populated by /setup-engine; updated as decisions are made. -->

## Engine & Language

- **Engine**: Unity 6000.6.4f1 (Unity 6.6)
- **Language**: C#
- **Rendering**: URP (Web: WebGPU 우선, WebGL 2 폴백)
- **Physics**: PhysX — 단, 탄도·바람·회오리·증폭·데미지 판정은 엔진 물리를 쓰지 않는 결정론적 순수 C# 시뮬레이션(서버·클라이언트 동일 결과, 엔진 교체 대비)

## Input & Platform

<!-- Written by /setup-engine. Read by /ux-design, /ux-review, /test-setup, /team-ui, and /dev-story -->
<!-- to scope interaction specs, test helpers, and implementation to the correct input methods. -->

- **Target Platforms**: Web 브라우저(1차, 데스크톱·모바일), PC(2차, Steam 등)
- **Input Methods**: Keyboard/Mouse, Touch, Gamepad(부분)
- **Primary Input**: Keyboard/Mouse
- **Gamepad Support**: Partial
- **Touch Support**: Full (모바일 웹)
- **Platform Notes**: 모바일은 가로 모드 고정(세로 시 회전 안내). hover 전용 UI 금지. 상황별 HUD(내 턴/피격/관전) — 프로토타입에서 UI 과밀 확인. 줌=스크롤/핀치, 회전=우클릭/세 손가락.

## Naming Conventions

- **Classes**: PascalCase (e.g., `PlayerController`)
- **Variables**: public 필드/프로퍼티 PascalCase (`MoveSpeed`), private 필드 _camelCase (`_moveSpeed`), 지역변수 camelCase
- **Signals/Events**: PascalCase `On<Event>` (e.g., `OnTurnEnded`)
- **Files**: PascalCase, 클래스명과 일치 (`PlayerController.cs`)
- **Scenes/Prefabs**: PascalCase
- **Constants**: PascalCase 또는 UPPER_SNAKE_CASE (project.yaml naming.constants 미확정 — 코딩 표준에서 결정)

## Performance Budgets

- **Target Framerate**: 60 fps
- **Frame Budget**: 16.67 ms
- **Draw Calls**: 300 (Web 기준; Unity 6.6에서 동적 배칭 폐지 — SRP Batcher/GPU Resident Drawer 사용)
- **Memory Ceiling**: 1024 MB (Web)

## Testing

- **Framework**: NUnit (Unity Test Framework) — EditMode(Assets/Tests/EditMode), PlayMode(Assets/Tests/PlayMode)
- **Minimum Coverage**: 탄도·턴 딜레이·데미지·판정 공식 100% (순수 C# 규칙 코드), 그 외 [TO BE CONFIGURED]
- **Required Tests**: Balance formulas, gameplay systems, networking (if applicable)

## Forbidden Patterns

<!-- Add patterns that should never appear in this project's codebase -->
- [None configured yet — add as architectural decisions are made]

## Allowed Libraries / Addons

<!-- Add approved third-party dependencies here -->
- [None configured yet — add as dependencies are approved]

## Architecture Decisions Log

<!-- Quick reference linking to full ADRs in docs/architecture/ -->
- [No ADRs yet — use /architecture-decision to create one]

## Engine Specialists

<!-- Written by /setup-engine when engine is configured. -->
<!-- Read by /code-review, /architecture-decision, /architecture-review, and team skills -->
<!-- to know which specialist to spawn for engine-specific validation. -->

- **Primary**: unity-specialist
- **Language/Code Specialist**: unity-specialist (C# review — primary covers it)
- **Shader Specialist**: unity-shader-specialist (Shader Graph, HLSL, URP/HDRP materials)
- **UI Specialist**: unity-ui-specialist (UI Toolkit UXML/USS, UGUI Canvas, runtime UI)
- **Additional Specialists**: unity-dots-specialist (ECS, Jobs system, Burst compiler), unity-addressables-specialist (asset loading, memory management, content catalogs)
- **Routing Notes**: Invoke primary for architecture and general C# code review. Invoke DOTS specialist for any ECS/Jobs/Burst code. Invoke shader specialist for rendering and visual effects. Invoke UI specialist for all interface implementation. Invoke Addressables specialist for asset management systems.

### File Extension Routing

<!-- Skills use this table to select the right specialist per file type. -->
<!-- If a row says [TO BE CONFIGURED], fall back to Primary for that file type. -->

| File Extension / Type | Specialist to Spawn |
|-----------------------|---------------------|
| Game code (.cs files) | unity-specialist |
| Shader / material files (.shader, .shadergraph, .mat) | unity-shader-specialist |
| UI / screen files (.uxml, .uss, Canvas prefabs) | unity-ui-specialist |
| Scene / prefab / level files (.unity, .prefab) | unity-specialist |
| Native extension / plugin files (.dll, native plugins) | unity-specialist |
| General architecture review | unity-specialist |
