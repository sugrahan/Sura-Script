"""
SuraScript 2D Engine 2.0 (Engine2D Pro)
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides complete, modular 2D gaming infrastructure:
  • Sura Render Core (SpriteBatch, Lighting2DPro, PostProcessing, Parallax)
  • Sura Physics Core (RigidBody2D, Collider2D, Raycasting, Joints, PlatformerController)
  • Sura Animation Core (FrameAnimator, Skeleton2D, 2-Bone IK, StateMachine)
  • Sura World Core (ChunkManager2D, Autotiling, Caves & Dungeons, Pathfinding, Transitions)
  • Sura Optimization Core (SpatialHashGrid, ObjectPool, BottleneckProfiler, DynamicResolution)
  • Unified Input Core (ActionMapping, VirtualJoystick, Gamepad, TouchGestures)
  • Smart Asset Core (Validation, Fallbacks, RecoverySnapshots)
  • Runtime Inspector (In-game live HUD & Profiler overlay)
  • Benchmark Center (10 empirical stress tests)
  • Diagnostic Center (Centralized audit & BugEngine healing)
  • Hot Reload System (Live script, texture, and shader updating)
"""

from surascript.engine.engine2d_pro.render_core import (
    SpriteBatch, TextureAtlas, Light2DPro, Lighting2DProManager,
    BloomPass, MotionBlurPass, ColorGradingPass, VignettePass,
    ChromaticAberrationPass, CRTRetroPass, ScreenFlashPass, PostProcessPipeline,
    TrailRenderer2D, NinePatchUI2D,
    ParallaxBackground, ParallaxLayer, ShaderCompatibilityChecker
)
from surascript.engine.engine2d_pro.physics_core import (
    PhysicsCore2D, RigidBody2D, Collider2D, BoxCollider2D, CircleCollider2D,
    PolygonCollider2D, RaycastHit, Area2D, DistanceJoint2D, SpringJoint2D, PinJoint2D,
    PlatformerController2D
)
from surascript.engine.engine2d_pro.scene_core import (
    Easing2D, Tween2D, TweenManager2D, TimeController2D, Entity2D, Scene2D
)
from surascript.engine.engine2d_pro.animation_core import (
    FrameAnimator2D, AnimationClip2D, AnimationKeyframe,
    Bone2D, Skeleton2D, AnimationStateMachine, SpringFloat, SquashAndStretch
)
from surascript.engine.engine2d_pro.world_core import (
    BitmaskAutotiler, TileChunk2D, ChunkManager2D,
    CellularAutomataCave, BSPDungeonGenerator,
    Pathfinding2D, Flowfield2D, SceneTransitionManager
)
from surascript.engine.engine2d_pro.opt_core import (
    SpatialHashGrid2D, ObjectPool, PerformanceProfiler2D, DynamicResolutionScaler
)
from surascript.engine.engine2d_pro.input_core import (
    UnifiedInputManager, InputAction
)
from surascript.engine.engine2d_pro.asset_core import (
    SmartAssetManager2D, SceneRecoverySystem
)
from surascript.engine.engine2d_pro.inspector_core import (
    RuntimeInspector2D
)
from surascript.engine.engine2d_pro.benchmark_core import (
    BenchmarkCenter2D, BenchmarkResult
)
from surascript.engine.engine2d_pro.diagnostic_core import (
    DiagnosticCenter2D, DiagnosticIssue2D
)
from surascript.engine.engine2d_pro.hot_reload import (
    HotReload2D
)

__all__ = [
    # Render Core
    "SpriteBatch", "TextureAtlas", "Light2DPro", "Lighting2DProManager",
    "BloomPass", "MotionBlurPass", "ColorGradingPass", "VignettePass",
    "ChromaticAberrationPass", "CRTRetroPass", "ScreenFlashPass", "PostProcessPipeline",
    "TrailRenderer2D", "NinePatchUI2D",
    "ParallaxBackground", "ParallaxLayer", "ShaderCompatibilityChecker",
    # Physics Core
    "PhysicsCore2D", "RigidBody2D", "Collider2D", "BoxCollider2D", "CircleCollider2D",
    "PolygonCollider2D", "RaycastHit", "Area2D", "DistanceJoint2D", "SpringJoint2D", "PinJoint2D",
    "PlatformerController2D",
    # Scene, Tween & Time Core
    "Easing2D", "Tween2D", "TweenManager2D", "TimeController2D", "Entity2D", "Scene2D",
    # Animation Core
    "FrameAnimator2D", "AnimationClip2D", "AnimationKeyframe",
    "Bone2D", "Skeleton2D", "AnimationStateMachine", "SpringFloat", "SquashAndStretch",
    # World Core
    "BitmaskAutotiler", "TileChunk2D", "ChunkManager2D",
    "CellularAutomataCave", "BSPDungeonGenerator",
    "Pathfinding2D", "Flowfield2D", "SceneTransitionManager",
    # Optimization Core
    "SpatialHashGrid2D", "ObjectPool", "PerformanceProfiler2D", "DynamicResolutionScaler",
    # Input Core
    "UnifiedInputManager", "InputAction",
    # Asset Core
    "SmartAssetManager2D", "SceneRecoverySystem",
    # Inspector & Tools
    "RuntimeInspector2D", "BenchmarkCenter2D", "BenchmarkResult",
    "DiagnosticCenter2D", "DiagnosticIssue2D", "HotReload2D"
]
