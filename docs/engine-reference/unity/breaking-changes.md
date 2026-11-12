# Unity 6.3 LTS — Breaking Changes

**Last verified:** 2026-02-13

This document tracks breaking API changes and behavioral differences between Unity 2022 LTS
(likely in model training) and Unity 6.3 LTS (current version). Organized by risk level.

## HIGH RISK — Will Break Existing Code

### Entities/DOTS API Complete Overhaul
**Versions:** Entities 1.0+ (Unity 6.0+)

```csharp
// ❌ OLD (pre-Unity 6, GameObjectEntity pattern)
public class HealthComponent : ComponentData {
    public float Value;
}

// ✅ NEW (Unity 6+, IComponentData)
public struct HealthComponent : IComponentData {
    public float Value;
}

// ❌ OLD: ComponentSystem
public class DamageSystem : ComponentSystem { }

// ✅ NEW: ISystem (unmanaged, Burst-compatible)
public partial struct DamageSystem : ISystem {
    public void OnCreate(ref SystemState state) { }
    public void OnUpdate(ref SystemState state) { }
}
```

**Migration:** Follow Unity's ECS migration guide. Major architectural changes required.

---

### Input System — Legacy Input Deprecated
**Versions:** Unity 6.0+

```csharp
// ❌ OLD: Input class (deprecated)
if (Input.GetKeyDown(KeyCode.Space)) { }

// ✅ NEW: Input System package
using UnityEngine.InputSystem;
if (Keyboard.current.spaceKey.wasPressedThisFrame) { }
```

**Migration:** Install Input System package, replace all `Input.*` calls with new API.

---

### URP/HDRP Renderer Feature API Changes
**Versions:** Unity 6.0+

```csharp
// ❌ OLD: ScriptableRenderPass.Execute signature
public override void Execute(ScriptableRenderContext context, ref RenderingData data)

// ✅ NEW: Uses RenderGraph API
public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
```

**Migration:** Update custom render passes to use RenderGraph API.

---

## MEDIUM RISK — Behavioral Changes

### Addressables — Asset Loading Returns
**Versions:** Unity 6.2+

Asset loading failures now throw exceptions by default instead of returning null.
Add proper exception handling or use `TryLoad` variants.

```csharp
// ❌ OLD: Silent null on failure
var handle = Addressables.LoadAssetAsync<Sprite>("key");
var sprite = handle.Result; // null if failed

// ✅ NEW: Throws on failure, use try/catch or TryLoad
try {
    var handle = Addressables.LoadAssetAsync<Sprite>("key");
    var sprite = await handle.Task;
} catch (Exception e) {
    Debug.LogError($"Failed to load: {e}");
}
```

---

### Physics — Default Solver Iterations Changed
**Versions:** Unity 6.0+

Default solver iterations increased for better stability.
Check `Physics.defaultSolverIterations` if you rely on old behavior.

---

## LOW RISK — Deprecations (Still Functional)

### UGUI (Legacy UI)
**Status:** Deprecated but supported
**Replacement:** UI Toolkit

UGUI still works but UI Toolkit is recommended for new projects.

---

### Legacy Particle System
**Status:** Deprecated
**Replacement:** Visual Effect Graph (VFX Graph)

---

### Old Animation System
**Status:** Deprecated
**Replacement:** Animator Controller (Mecanim)

---

## Platform-Specific Breaking Changes

### WebGL
- **Unity 6.0+**: WebGPU is now the default (WebGL 2.0 fallback available)
- Update shaders for WebGPU compatibility

### Android
- **Unity 6.0+**: Minimum API level raised to 24 (Android 7.0)

### iOS
- **Unity 6.0+**: Minimum deployment target raised to iOS 13

---

## Migration Checklist

When upgrading from 2022 LTS to Unity 6.3 LTS:

- [ ] Audit all DOTS/ECS code (complete rewrite likely needed)
- [ ] Replace `Input` class with Input System package
- [ ] Update custom render passes to RenderGraph API
- [ ] Add exception handling to Addressables calls
- [ ] Test physics behavior (solver iterations changed)
- [ ] Consider migrating UGUI to UI Toolkit for new UI
- [ ] Update WebGL shaders for WebGPU
- [ ] Verify minimum platform versions (Android/iOS)

---

**Sources:**
- https://docs.unity3d.com/6000.0/Documentation/Manual/upgrade-guides.html
- https://docs.unity3d.com/Packages/com.unity.entities@1.3/manual/upgrade-guide.html

---

## 6.3 LTS → 6.6

**Added:** 2026-11-12 by `/setup-engine` (pin moved to 6000.6.4f1). Sources: Unity upgrade guides
https://docs.unity.com/en-us/engine/6000.6/manual/upgrade-guides/upgrade-guide-unity64.md ,
https://docs.unity.com/en-us/engine/6000.5/manual/upgrade-guides/upgrade-guide-unity65.md ,
https://docs.unity.com/en-us/engine/6000.6/manual/upgrade-guides/upgrade-guide-unity66.md .
Only items stated in those guides are listed. Platform items irrelevant to Web/PC (Android, iOS, XR) are summarised in one line each.

### 6.4 (from 6.3)
- **Asset Database:** artifact dependencies reimport dependents only when the dependency's *import result* changes. `ScriptedImporter`/`AssetPostprocessor` that relied on extra reimports must declare `AssetImportContext.DependsOnSourceAsset` / `DependsOnArtifact`.
- **`Object.Destroy`** now invokes `OnDisable` on the whole descendant hierarchy (same as `DestroyImmediate`). Remove manual propagation workarounds — they now double-call.
- **URP Compatibility Mode removed** (incl. `URP_COMPATIBILITY_MODE` define). Custom render passes must use the **Render Graph** API.
- SRP Core → Physics is now a soft dependency; disabling `com.unity.modules.physics` breaks local volumes. `IVolume` removed → `VolumeGizmoDrawer`.
- `LightShadowCasterMode`: `NonLightmappedOnly` → `ShadowMask`, `Everything` → `DistanceShadowMask` (auto-updated).
- Project Auditor is built into the Editor; `CodeModuleInstructionAnalyzer`, `InstructionAnalysisContext` are internal.
- iOS runtime libs moved into `UnityRuntime.framework`; HoloLens 2 deprecated.

### 6.5 (from 6.4)
- **`InstanceID` → `EntityId`** (obsolete APIs error). `EntityId` is **8 bytes** — never store it in an `int`; `GetInstanceID()` → `GetEntityId()`; don't key dictionaries by `EntityId.GetHashCode()`.
- **Built-In Render Pipeline deprecated** (supported through 6.7 LTS). Use URP.
- Removed obsolete `GameObject`/`Component` shortcut properties (`.rigidbody`, `.renderer`, `.collider`, `.camera`, `AddComponent(string)` …) → `GetComponent<T>()` / `AddComponent<T>()`.
- Removed `Entities.ForEach`, `Job.WithCode`, `IAspect` → `IJobEntity` + `SystemAPI.Query`, `IJob`, component/`EntityQuery` APIs.
- `ModelImporter` obsolete APIs now error (`optimizeMesh` → `optimizeMeshPolygons`/`optimizeMeshVertices`, `importNormals`, `importTangents`, `useFileScale`, `resampleCurves`).
- Render Pipeline Core no longer depends on `com.unity.ugui` — add it explicitly if UGUI is used. Legacy Render Graph compiler obsolete. Reflection Probe Shader Graph node deprecated.
- **Editor log is project-local** by default (`<Project>/Logs/Editor.log`) — CI should pass `-logFile`.
- BCL now ships `System.Text.Json`, `System.Collections.Immutable`, `System.Reflection.Metadata`, `System.Runtime.CompilerServices.Unsafe`; user copies are dropped.
- 2D low-level physics renamed `PhysicsCore2D` (`Unity.U2D.Physics`). Android min API 26, x86-64 removed; ReplayKit obsolete; VR module removed.

### 6.6 (from 6.5)
- **Cinemachine 3 is a core package**; Cinemachine 2 projects are auto-upgraded (different API and data format).
- **Dynamic batching removed/obsolete** — use other draw-call optimisation methods (SRP Batcher, GPU Resident Drawer, instancing).
- **`DEVELOPMENT_BUILD` and `UNITY_64` defines deprecated** (analyzer warnings `UAC0009`/`UAC0008`; removed in 6.8). Use `UNITY_ENABLE_CHECKS` (checks/asserts), `UNITY_INCLUDE_INSTRUMENTATION` (profiling/logging), runtime `Debug.isDebugBuild`, `IntPtr.Size`. New per-platform **Managed Code Variant** setting (Release/Checked/Instrumented/Debug); `BuildOptions.ForceEnableAssertions` obsolete → `PlayerSettings.SetManagedCodeVariant(namedBuildTarget, ManagedCodeVariant.Checked)`. SRP debug overlays/Render Graph Viewer now follow the variant, not the Development Build flag.
- **Rendering Debugger legacy state removed** — `DebugState`, `DebugState<T>`, legacy `DebugUIDrawer`, `DebugStateAttribute`, `LegacyStyles` no longer compile → `ISerializedDebugDisplaySettings`, `DebugUI.Widget.Create()`.
- **UI Toolkit:** UXML Factory/Traits removed → `[UxmlElement]` / `[UxmlAttribute]`. `DefaultEventSystem.LegacyInputProcessor` removed; `UIToolkitInputConfiguration.SetRuntimeInputBackend` now a compile error (delete the call).
- **Dictionary serialization:** `[SerializeField] Dictionary<TKey,TValue>` fields are serialized natively. Existing wrapper solutions keep working; migrating data is manual.
- YAML: word wrapping disabled, "Reduce Version Control Noise" removed (`serializeInlineMappingsOnOneLine` is a no-op) — expect unrelated YAML diffs; consider `AssetDatabase.ForceReserializeAssets`.
- Render Pipeline Core no longer depends on Terrain. Progressive CPU Lightmapper deprecated → GPU Lightmapper / Unity Compute Light Baker. Performance testing package is core.
- Android: min GLES 3.1, Legacy/Round icons removed, `-androidChainedSignalHandlerBehavior legacy` removed.

### Web platform notes (6.6 announcement, https://discussions.unity.com/t/unity-6-6-is-now-available/1735357)
- WebGPU is production-ready for Web builds (URP 2D/3D, Forward+, Deferred, SRP Batcher, DOTS, BatchRendererGroup, compute, GPU skinning, VFX Graph). **WebGL 2 remains the default**; opt in by disabling Auto Graphics API and placing WebGPU above WebGL 2. Falls back to WebGL 2 on unsupported browsers. New WebGPU Device Filter asset.
- Progressive Asset Loading (per-scene asset delivery). WebAssembly64 (up to 16 GB) needs Chrome/Edge 128+ or Firefox 129+; **Safari does not support it**.
- NOT SOURCEABLE — default memory limits, build size impact and mobile-browser WebGPU coverage for 6.6, not stated in the sources above.
- Command-line builds (https://docs.unity.com/en-us/engine/6000.0/manual/building-and-publishing/build-command-line): `-build` with `-buildTarget` or `-activeBuildProfile`, or `-executeMethod` with a build script. NOT SOURCEABLE — the exact `-buildTarget` value for Web, not stated on that page (verify before writing `commands.build`).
