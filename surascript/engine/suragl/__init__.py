"""
SuraGL Next-Generation 3D & Hybrid Hardware-Accelerated Rendering Engine.
Built on Pyglet and OpenGL 3.3+ (GLSL 330 Core Profile).
"""

from .camera import Camera3D, matrix_look_at, matrix_perspective
from .lighting import LightingEnvironment, PointLight, DirectionalLight
from .gbuffer import GBuffer, HDRBuffer
from .gl_shaders import SuraGLShaderSuite
from .suragl_engine import SuraGLEngine, SuraGLFallbackEngine, launch_suragl_demo, patch_pyglet_wgl
from .model_loader import (
    Model3D,
    AnimatedModel3D,
    AnimationClip,
    AnimationChannel,
    SubMesh,
    MeshMaterial,
    ModelManager,
    model_manager,
    load_model,
    load_obj,
    load_gltf,
    load_glb,
    create_procedural_character
)

patch_pyglet_wgl()

__all__ = [
    "Camera3D",
    "matrix_look_at",
    "matrix_perspective",
    "LightingEnvironment",
    "PointLight",
    "DirectionalLight",
    "GBuffer",
    "HDRBuffer",
    "SuraGLShaderSuite",
    "SuraGLEngine",
    "SuraGLFallbackEngine",
    "launch_suragl_demo",
    "patch_pyglet_wgl",
    "Model3D",
    "AnimatedModel3D",
    "AnimationClip",
    "AnimationChannel",
    "SubMesh",
    "MeshMaterial",
    "ModelManager",
    "model_manager",
    "load_model",
    "load_obj",
    "load_gltf",
    "load_glb",
    "create_procedural_character",
]
