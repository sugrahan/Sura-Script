"""
SuraScript 3D Model, Multi-Texture & Animation Studio.
Provides an interactive 3D viewport, multi-texture slot manager (diffuse, normal,
roughness, metallic, ao, emission, height, opacity, custom), PBR material controls,
companion animation timeline scrubber, and 1-click export to SuraScript code.
"""

import os
import sys
import math
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser, simpledialog
from typing import Dict, List, Optional, Callable, Any, Tuple, Set
import numpy as np
from PIL import Image, ImageTk

from surascript.engine.suragl.model_loader import (
    load_model, load_blend, load_obj, load_gltf, load_s3d, save_s3d, create_procedural_character,
    scan_directory_for_textures, scan_directory_for_animations,
    Model3D, AnimatedModel3D, AnimationClip, AnimationChannel, MeshMaterial, SubMesh
)
from surascript.editor.assets_loader import apply_window_icon
from surascript.editor.sculpt_engine import (
    BRUSH_DRAW, BRUSH_DRAW_SHARP, BRUSH_CLAY, BRUSH_CLAY_STRIPS, BRUSH_INFLATE,
    BRUSH_BLOB, BRUSH_CREASE, BRUSH_PINCH, BRUSH_GRAB, BRUSH_MOVE, BRUSH_SMOOTH,
    BRUSH_FLATTEN, BRUSH_SCRAPE, BRUSH_MASK, BRUSH_CLEAR_MASK,
    BRUSH_PUSH_PULL, BRUSH_SNAKE_HOOK, BRUSH_TWIST, BRUSH_THUMB,
    FALLOFF_SMOOTH, FALLOFF_SHARP, FALLOFF_LINEAR, FALLOFF_CONSTANT, FALLOFF_SPHERE,
    STROKE_CONTINUOUS, STROKE_DOTTED, STROKE_DRAG_DOT, STROKE_CURVE,
    WORKFLOW_PRIMARY, WORKFLOW_SECONDARY, WORKFLOW_TERTIARY, WORKFLOW_POLISH,
    ALPHA_NONE, ALPHA_NOISE, ALPHA_SCALES, ALPHA_SKIN_PORES, ALPHA_CLOTH,
    apply_sculpt_brush, create_primitive_mesh, create_primitive_cube,
    create_primitive_quad_sphere, create_primitive_uv_sphere, create_primitive_cylinder,
    create_primitive_torus, create_primitive_cone, create_primitive_plane,
    create_primitive_humanoid_base, create_primitive_creature_head,
    subdivide_mesh_linear, subdivide_mesh_smooth, decimate_mesh_fast,
    regularize_mesh_topology, invert_vertex_mask, smooth_vertex_mask,
    validate_and_clean_mesh, voxel_remesh, apply_dyntopo,
    recompute_normals_area_weighted, FastSpatialHash, LazyMouseStabilizer,
    MultiresManager, SculptHistoryManager
)
from surascript.editor.texture_paint_engine import (
    SubstancePainterEngine, TexturePaintCanvas, TexturePaintLayer,
    TOOL_BRUSH, TOOL_ERASER, TOOL_SMUDGE, TOOL_CLONE, TOOL_BUCKET_FILL, TOOL_EYEDROPPER,
    BLEND_NORMAL, BLEND_MULTIPLY, BLEND_SCREEN, BLEND_ADD, BLEND_OVERLAY,
    BLEND_DARKEN, BLEND_LIGHTEN, BLEND_COLOR_DODGE,
    PRESET_SOFT_ROUND, PRESET_HARD_ROUND, PRESET_AIRBRUSH, PRESET_CHALK, PRESET_INK, PRESET_GRUNGE
)
from surascript.editor.rigging_engine import (
    Bone, Skeleton, create_auto_rig_biped, create_auto_rig_quadruped,
    compute_auto_skin_weights, deform_mesh_linear_blend, POSE_PRESETS
)
from surascript.editor.animation_modes import (
    AnimationStudioController, MODE_TIMELINE, MODE_DRAW_CARTOONS, MODE_FRAME_BY_FRAME, ANIMATION_MODES
)
from surascript.editor.prisma_modeling_engine import (
    PrismaModelingState, SELECT_OBJECT, SELECT_VERTEX, SELECT_EDGE, SELECT_FACE,
    GIZMO_TRANSLATE, GIZMO_ROTATE, GIZMO_SCALE,
    extrude_selected_faces, inset_selected_faces, subdivide_selected_faces,
    delete_selected_faces, merge_vertices_by_distance, flip_selected_normals,
    transform_selected_geometry
)

STANDARD_TEXTURE_SLOTS = [
    ("diffuse", "Ana Renk / Albedo Dokusu", "#4ec9b0"),
    ("normal", "Normal / Kabartma (Bump) Haritası", "#569cd6"),
    ("roughness", "Pürüzlülük (Roughness) Haritası", "#ce9178"),
    ("metallic", "Metaliklik / Yansıma (Metallic)", "#dcdcaa"),
    ("ao", "Ortam Kapatma (Ambient Occlusion)", "#c586c0"),
    ("emission", "Işıma / Kor Parıltısı (Emission)", "#ff79c6"),
    ("height", "Yükseklik / Deplasman (Height)", "#f1fa8c"),
    ("opacity", "Saydamlık / Alfa Maskesi (Opacity)", "#8be9fd"),
]


class SuraScriptModelEditor:
    """
    Enterprise Interactive 3D Model, Texture & Animation Studio.
    Supports OBJ, glTF, GLB, Blender (.blend), and SuraScript 3D native formats.
    """

    def __init__(
        self,
        parent: tk.Tk,
        model_path: Optional[str] = None,
        on_apply: Optional[Callable[[str], None]] = None
    ):
        self.parent = parent
        self.on_apply = on_apply
        self.current_model_path = model_path

        # Create dedicated Toplevel window
        self.win = tk.Toplevel(parent)
        apply_window_icon(self.win)
        self.win.title("🧊 SuraScript 3D Model, Doku & Animasyon Stüdyosu")
        self.win.geometry("1440x900")
        self.win.minsize(1020, 680)

        # macOS Tahoe Theme Colors
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        configure_apple_ttk_styles(self.win)
        self.bg_main = pal["bg_primary"]
        self.bg_panel = pal["bg_sidebar"]
        self.bg_header = pal["bg_secondary"]
        self.bg_card = pal["glass_surface"]
        self.fg_text = pal["text_primary"]
        self.fg_sub = pal["text_secondary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_green = pal["success"]
        self.accent_purple = pal["accent_primary"]
        self.accent_cyan = pal["teal"]
        self.border_col = pal["border"]
        self.win.configure(bg=self.bg_main)

        # 3D Viewport Orbit Camera State
        self.yaw = 0.65       # radians
        self.pitch = 0.35     # radians
        self.cam_dist = 5.0   # distance from center
        self.cam_target = np.array([0.0, 0.8, 0.0], dtype=np.float32)
        self.pan_offset = [0.0, 0.0]
        self.mouse_dragging = False
        self.drag_button = 1
        self.last_mouse_x = 0
        self.last_mouse_y = 0

        # Viewport Display Settings
        self.render_mode = "shaded"   # "shaded", "wireframe", "normals", "points"
        self.show_grid = True
        self.show_axes = True
        self.show_bounds = True
        self.light_dir = np.array([0.577, 0.577, 0.577], dtype=np.float32)

        # Model & Animation State
        self.model: Optional[Model3D] = None
        self.model_instance_id = tk.StringVar(value="hero1")
        self.is_playing = False
        self.playback_speed = 1.0
        self.is_looping = tk.BooleanVar(value=True)
        self.active_animation_name = ""
        self.playback_time = 0.0
        self.clip_duration = 1.0
        self.scrubbing_timeline = False

        # Texture Slot Variables (slot_name -> StringVar)
        self.slot_vars: Dict[str, tk.StringVar] = {}
        self.slot_rows: Dict[str, tk.Frame] = {}

        # Submesh Inspector & Selection State
        self.selected_submesh_name: Optional[str] = None
        self.tree_submeshes = None
        self.lbl_selected_submesh_info = None
        self.lbl_selected_submesh_tex = None

        # Material Properties State
        self.diffuse_color = [0.8, 0.8, 0.8]
        self.metallic_val = tk.DoubleVar(value=0.0)
        self.roughness_val = tk.DoubleVar(value=0.55)
        self.emission_val = tk.DoubleVar(value=0.0)

        # Viewport Active Interaction Tool ("orbit", "sculpt", "paint", "pose_dc2")
        self.active_tool = "orbit"
        self.tool_buttons = {}

        # 3D Sculpting Engine State
        self.sculpt_history = SculptHistoryManager(max_history=32)
        self.sculpt_brush_type = BRUSH_DRAW
        self.sculpt_radius = tk.DoubleVar(value=0.5)
        self.sculpt_strength = tk.DoubleVar(value=0.35)
        self.sculpt_hardness = tk.DoubleVar(value=0.0)
        self.sculpt_spacing = tk.DoubleVar(value=0.1)
        self.sculpt_front_face_only = tk.BooleanVar(value=False)
        self.sculpt_backface_masking = tk.BooleanVar(value=False)
        self.sculpt_backface_angle = tk.DoubleVar(value=85.0)
        self.sculpt_mirror_x = tk.BooleanVar(value=True)
        self.sculpt_mirror_y = tk.BooleanVar(value=False)
        self.sculpt_mirror_z = tk.BooleanVar(value=False)
        self.sculpt_radial_sym = tk.IntVar(value=1)
        self.sculpt_radial_axis = tk.StringVar(value="y")
        self.sculpt_falloff = tk.StringVar(value="smooth")
        self.sculpt_stroke_mode = tk.StringVar(value=STROKE_CONTINUOUS)
        self.sculpt_alpha_type = tk.StringVar(value=ALPHA_NONE)
        self.sculpt_alpha_scale = tk.DoubleVar(value=12.0)
        self.sculpt_direction = 1.0  # +1.0 for push, -1.0 for pull
        self.sculpt_vertex_mask: Optional[np.ndarray] = None
        self.sculpt_decimate_factor = tk.DoubleVar(value=0.5)
        self.sculpt_shading_mode = tk.StringVar(value="clay_red")  # "clay_red", "clay_grey", "clay_green", "pbr", "normals"
        self.sculpt_show_wireframe_overlay = tk.BooleanVar(value=False)
        self.sculpt_brush_buttons: Dict[str, tk.Button] = {}
        self.sculpt_temp_brush_before_shift: Optional[str] = None
        self.brush_cursor_pos: Optional[Tuple[int, int]] = None
        self.last_sculpt_screen_pos: Optional[Tuple[int, int]] = None

        # LazyMouse & Dynamic Topology & Multiresolution State
        self.sculpt_lazy_stabilize = tk.BooleanVar(value=True)
        self.sculpt_lazy_radius = tk.DoubleVar(value=25.0)
        self.sculpt_lazy_factor = tk.DoubleVar(value=0.5)
        self.lazy_mouse = LazyMouseStabilizer(leash_radius=25.0, smooth_factor=0.5)
        self.sculpt_dyntopo_enabled = tk.BooleanVar(value=False)
        self.sculpt_dyntopo_detail = tk.DoubleVar(value=0.25)
        self.sculpt_voxel_size = tk.DoubleVar(value=0.08)
        self.sculpt_workflow_stage = tk.StringVar(value=WORKFLOW_PRIMARY)
        self.multires_manager = MultiresManager()
        self.bottom_sculpt_dock_visible = False

        # Prisma 3D Geometric Modeling Engine State
        self.prisma_state = PrismaModelingState()
        self.prisma_extrude_dist = tk.DoubleVar(value=0.35)
        self.prisma_inset_scale = tk.DoubleVar(value=0.25)
        self.prisma_weld_thresh = tk.DoubleVar(value=0.08)
        self.prisma_nudge_step = tk.DoubleVar(value=0.25)
        self.prisma_select_buttons: Dict[str, tk.Button] = {}
        self.prisma_gizmo_buttons: Dict[str, tk.Button] = {}

        # Substance 3D Texture Painting Engine State
        self.painter_engine = SubstancePainterEngine(1024, 1024)
        self.paint_brush_size = tk.IntVar(value=28)
        self.paint_brush_hardness = tk.DoubleVar(value=0.5)
        self.paint_brush_opacity = tk.DoubleVar(value=0.9)
        self.paint_brush_flow = tk.DoubleVar(value=0.85)
        self.paint_brush_spacing = tk.DoubleVar(value=0.15)
        self.paint_brush_preset = tk.StringVar(value=PRESET_SOFT_ROUND)
        self.paint_color_hex = "#e74c3c"
        self.paint_color_rgba = (231, 76, 60, 255)
        self.paint_active_channel = "albedo"
        self.paint_roughness_val = tk.DoubleVar(value=0.45)
        self.paint_metallic_val = tk.DoubleVar(value=0.05)
        self.paint_height_val = tk.DoubleVar(value=0.50)
        self.paint_chan_albedo = tk.BooleanVar(value=True)
        self.paint_chan_rough = tk.BooleanVar(value=True)
        self.paint_chan_metal = tk.BooleanVar(value=True)
        self.paint_chan_norm = tk.BooleanVar(value=False)
        self.paint_chan_height = tk.BooleanVar(value=False)
        self.paint_chan_emiss = tk.BooleanVar(value=False)
        self.paint_layer_opacity = tk.DoubleVar(value=1.0)
        self.paint_tex_res_var = tk.StringVar(value="1024x1024")
        self.paint_target_mode = tk.StringVar(value="color")  # "color" or "mask"
        self.paint_show_uv_wireframe = tk.BooleanVar(value=True)
        self.paint_emissive_hex = "#000000"
        self.paint_clone_source_uv = None
        self.uv_canvas_photo = None
        self.uv_dock_canvas_photo = None
        self.canvas_uv = None
        self.canvas_uv_dock = None
        self.bottom_uv_dock_visible = False
        self.paint_tool_buttons: Dict[str, tk.Button] = {}

        # 1-Click Rigging & Skeletal Deformation State
        self.skeleton: Optional[Skeleton] = None
        self.skin_bone_indices: Optional[np.ndarray] = None
        self.skin_bone_weights: Optional[np.ndarray] = None
        self.base_vertices_cache: Optional[np.ndarray] = None
        self.base_normals_cache: Optional[np.ndarray] = None
        self.show_skeleton = tk.BooleanVar(value=True)
        self.active_drag_joint: Optional[str] = None
        self.hovered_joint: Optional[str] = None

        # 3-Mode Animation Studio Controller
        self.anim_controller = AnimationStudioController(self._on_anim_pose_evaluated)
        self.animation_mode_var = tk.StringVar(value=MODE_TIMELINE)

        # Control & State Flags
        self._closed = False
        self.render_timer_id = None
        self.suppress_dialogs = False
        self.needs_redraw = True

        # Build UI Structure
        self._create_top_bar()
        self._create_main_layout()
        self._init_viewport_events()

        # Load initial model (passed or procedural hero fallback)
        init_path = model_path or "hero"
        self.load_model_file(init_path)

        # Start 3D Render Loop (approx. 40 FPS)
        self._render_loop()

        self.win.protocol("WM_DELETE_WINDOW", self._on_close)

    def _show_info(self, title: str, message: str):
        if not getattr(self, "suppress_dialogs", False):
            try:
                messagebox.showinfo(title, message, parent=self.win)
            except Exception:
                pass

    def _show_error(self, title: str, message: str):
        if not getattr(self, "suppress_dialogs", False):
            try:
                messagebox.showerror(title, message, parent=self.win)
            except Exception:
                pass

    # ==========================================================================
    # 1. UI CREATION & LAYOUT
    # ==========================================================================

    def _create_top_bar(self):
        """Top action bar with file selector, model info, render modes, and quick actions."""
        top_bar = tk.Frame(self.win, bg=self.bg_header, height=44)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        btn_open = tk.Button(
            top_bar, text="📂 Model Aç (.blend / .obj / .gltf)", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4,
            command=self.browse_and_open_model
        )
        btn_open.pack(side=tk.LEFT, padx=8, pady=6)

        btn_procedural = tk.Button(
            top_bar, text="👤 Karakter Yükle", bg="#3c3c3c", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=lambda: self.load_model_file("hero")
        )
        btn_procedural.pack(side=tk.LEFT, padx=4, pady=6)

        btn_gpu = tk.Button(
            top_bar, text="🚀 3D GPU Canlı Önizleme (OpenGL)", bg=self.accent_purple, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4,
            command=self.launch_gpu_preview
        )
        btn_gpu.pack(side=tk.LEFT, padx=6, pady=6)

        # Shading Mode Selector
        tk.Label(top_bar, text="Mod:", bg=self.bg_header, fg=self.fg_sub, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(12, 2))
        self.combo_mode = ttk.Combobox(
            top_bar, values=["PBR Shaded", "Tel Kafes (Wireframe)", "Yüzey Normalleri", "Noktalar (Points)"],
            state="readonly", width=18
        )
        self.combo_mode.set("PBR Shaded")
        self.combo_mode.bind("<<ComboboxSelected>>", self._on_mode_change)
        self.combo_mode.pack(side=tk.LEFT, padx=4, pady=6)

        # Display Toggles
        self.chk_grid = tk.Checkbutton(
            top_bar, text="Izgara", bg=self.bg_header, fg=self.fg_text, selectcolor=self.bg_main,
            activebackground=self.bg_header, activeforeground="white", command=self._toggle_grid
        )
        self.chk_grid.select()
        self.chk_grid.pack(side=tk.LEFT, padx=6)

        self.chk_bounds = tk.Checkbutton(
            top_bar, text="Kutu (AABB)", bg=self.bg_header, fg=self.fg_text, selectcolor=self.bg_main,
            activebackground=self.bg_header, activeforeground="white", command=self._toggle_bounds
        )
        self.chk_bounds.select()
        self.chk_bounds.pack(side=tk.LEFT, padx=6)

        btn_reset_cam = tk.Button(
            top_bar, text="↺ Kamera Sıfırla", bg="#3c3c3c", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=self.reset_camera
        )
        btn_reset_cam.pack(side=tk.LEFT, padx=6)

        # Right Action: Apply to Editor / Copy
        btn_apply = tk.Button(
            top_bar, text="⚡ Editördeki Koda Uygula", bg=self.accent_green, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=14, pady=4,
            command=self.apply_to_editor_code
        )
        btn_apply.pack(side=tk.RIGHT, padx=10, pady=6)

        # Prominent Undo / Redo Global Buttons
        btn_top_redo = tk.Button(
            top_bar, text="↪️ Yinele (Ctrl+Y)", bg="#2d3748", fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4,
            command=self.sculpt_redo
        )
        btn_top_redo.pack(side=tk.RIGHT, padx=4, pady=6)

        btn_top_undo = tk.Button(
            top_bar, text="↩️ Geri Al (Ctrl+Z)", bg="#2d3748", fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4,
            command=self.sculpt_undo
        )
        btn_top_undo.pack(side=tk.RIGHT, padx=4, pady=6)

    def _create_main_layout(self):
        """Split window: Left (Interactive 3D Viewport) | Right (Studio Controls Notebook)."""
        paned = tk.PanedWindow(self.win, orient=tk.HORIZONTAL, bg="#333333", sashwidth=5)
        paned.pack(fill=tk.BOTH, expand=True)

        # 1. LEFT: 3D Viewport Canvas Container
        viewport_container = tk.Frame(paned, bg=self.bg_main)
        paned.add(viewport_container, width=680)

        # Mode Selection Bar above Viewport
        self.mode_bar = tk.Frame(viewport_container, bg=self.bg_header, height=34)
        self.mode_bar.pack(side=tk.TOP, fill=tk.X)

        tk.Label(self.mode_bar, text="Mod:", bg=self.bg_header, fg=self.fg_sub, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(8, 4), pady=4)

        self.tool_buttons["orbit"] = tk.Button(
            self.mode_bar, text="🔄 Kamera (Gezinme)", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2,
            command=lambda: self.set_active_tool("orbit")
        )
        self.tool_buttons["orbit"].pack(side=tk.LEFT, padx=2, pady=4)

        self.tool_buttons["sculpt"] = tk.Button(
            self.mode_bar, text="🗿 Heykeltıraş (Sculpt)", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=2,
            command=lambda: self.set_active_tool("sculpt")
        )
        self.tool_buttons["sculpt"].pack(side=tk.LEFT, padx=2, pady=4)

        self.tool_buttons["model_edit"] = tk.Button(
            self.mode_bar, text="📐 SuraMesh 3D Modelleme", bg="#333333", fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2,
            command=lambda: self.set_active_tool("model_edit")
        )
        self.tool_buttons["model_edit"].pack(side=tk.LEFT, padx=2, pady=4)

        self.tool_buttons["paint"] = tk.Button(
            self.mode_bar, text="🎨 3D Doku Boya", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=2,
            command=lambda: self.set_active_tool("paint")
        )
        self.tool_buttons["paint"].pack(side=tk.LEFT, padx=2, pady=4)

        self.tool_buttons["pose_dc2"] = tk.Button(
            self.mode_bar, text="🎭 İskelet Kukla Pozlama", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=2,
            command=lambda: self.set_active_tool("pose_dc2")
        )
        self.tool_buttons["pose_dc2"].pack(side=tk.LEFT, padx=2, pady=4)

        # Bottom UV Dock Toggle Button
        self.btn_toggle_uv = tk.Button(
            self.mode_bar, text="🗺️ UV & Doku Paneli", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.toggle_bottom_uv_dock
        )
        self.btn_toggle_uv.pack(side=tk.LEFT, padx=2, pady=4)

        # Bottom Sculpt History & Topology Dock Toggle Button
        self.btn_toggle_sculpt_dock = tk.Button(
            self.mode_bar, text="📜 Heykel & Topoloji Paneli", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.toggle_bottom_sculpt_dock
        )
        self.btn_toggle_sculpt_dock.pack(side=tk.LEFT, padx=2, pady=4)

        # Quick Save Model Button
        self.btn_save_model = tk.Button(
            self.mode_bar, text="💾 Modeli Kaydet", bg=self.accent_green, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2,
            command=self.save_model_file
        )
        self.btn_save_model.pack(side=tk.LEFT, padx=(6, 2), pady=4)

        # Quick Open Model Button
        self.btn_open_model = tk.Button(
            self.mode_bar, text="📂 Model Aç", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.browse_and_open_model
        )
        self.btn_open_model.pack(side=tk.LEFT, padx=2, pady=4)

        # Quick Viewport Undo / Redo buttons
        tk.Button(
            self.mode_bar, text="↪️ Yinele", bg="#2a2a2a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.sculpt_redo
        ).pack(side=tk.RIGHT, padx=4, pady=4)

        tk.Button(
            self.mode_bar, text="↩️ Geri Al", bg="#2a2a2a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.sculpt_undo
        ).pack(side=tk.RIGHT, padx=2, pady=4)

        self.canvas_3d = tk.Canvas(viewport_container, bg="#121214", highlightthickness=0)
        self.canvas_3d.pack(fill=tk.BOTH, expand=True)

        # Alt Panel: Texture ve Canlı UV Haritası Dock (Substance 3D 4-Panel Layout)
        self.bottom_uv_frame = tk.Frame(viewport_container, bg="#161618", height=190)
        self.bottom_uv_dock_visible = False
        self._build_bottom_uv_dock(self.bottom_uv_frame)

        # Alt Panel: Heykel İşlem Geçmişi & Topoloji Dock (ZBrush / Blender 4-Panel Layout)
        self.bottom_sculpt_frame = tk.Frame(viewport_container, bg="#161618", height=190)
        self.bottom_sculpt_dock_visible = False
        self._build_bottom_sculpt_dock(self.bottom_sculpt_frame)

        # Viewport Status HUD Overlay
        self.lbl_hud = tk.Label(
            viewport_container,
            text="Sol Tık: Döndür  |  Sağ Tık: Kaydır  |  Tekerlek: Yakınlaş/Uzaklaş",
            bg="#161616", fg="#7a7a7a", font=("Segoe UI", 8), anchor="w", padx=10, pady=4
        )
        self.lbl_hud.pack(side=tk.BOTTOM, fill=tk.X)

        # 2. RIGHT: Studio Control Notebook (Dokular, Animasyonlar, Materyal, Kod)
        control_container = tk.Frame(paned, bg=self.bg_panel)
        paned.add(control_container, width=540)

        # Notebook tabs
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=self.bg_panel, borderwidth=0)
        style.configure("TNotebook.Tab", background="#333333", foreground="#cccccc", padding=[10, 5], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", self.accent_blue)], foreground=[("selected", "white")])

        self.notebook = ttk.Notebook(control_container)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # TAB 1: 🗿 Heykeltıraş
        self.tab_sculpt = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_sculpt, text="🗿 Heykel")
        self._build_sculpt_tab(self.tab_sculpt)

        # TAB 2: 📐 SuraMesh 3D Poligon Modelleme
        self.tab_prisma = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_prisma, text="📐 SuraMesh Modelleme")
        self._build_prisma_modeling_tab(self.tab_prisma)

        # TAB 3: 🎨 SuraPaint 3D Doku Boyama
        self.tab_paint = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_paint, text="🎨 Doku Boya")
        self._build_texture_paint_tab(self.tab_paint)

        # TAB 3: 🦴 1-Tık Kolay Rigleme
        self.tab_rigging = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_rigging, text="🦴 Rigleme")
        self._build_rigging_tab(self.tab_rigging)

        # TAB 4: 🎬 Animasyon Stüdyosu (3 Mod Seçenekli)
        self.tab_animations = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_animations, text="🎬 Animasyon (3 Mod)")
        self._build_animations_tab_v2(self.tab_animations)

        # TAB 5: Parçalar & Dokular (Submesh Textures & Materials Inspector)
        self.tab_submesh_textures = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_submesh_textures, text="🧩 Parçalar")
        self._build_submesh_textures_tab(self.tab_submesh_textures)

        # TAB 6: Model PBR Yuvaları (Global Slots)
        self.tab_textures = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_textures, text="🎨 PBR Yuvaları")
        self._build_textures_tab(self.tab_textures)

        # TAB 7: PBR Materyal & Renk
        self.tab_materials = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_materials, text="✨ Materyal")
        self._build_materials_tab(self.tab_materials)

        # TAB 8: SuraScript Kod Üretici
        self.tab_code = tk.Frame(self.notebook, bg=self.bg_panel)
        self.notebook.add(self.tab_code, text="💻 Kod")
        self._build_code_tab(self.tab_code)

        # Synchronize viewport mode whenever notebook tab is clicked
        self.notebook.bind("<<NotebookTabChanged>>", self._on_notebook_tab_changed)

    def _on_notebook_tab_changed(self, event=None):
        """Automatically synchronizes 3D viewport tool mode when switching notebook tabs."""
        try:
            selected_tab = self.notebook.select()
            if not selected_tab:
                return
            tab_widget = self.notebook.nametowidget(selected_tab)
            if tab_widget == self.tab_prisma:
                if self.active_tool != "model_edit":
                    self.set_active_tool("model_edit")
            elif tab_widget == self.tab_sculpt:
                if self.active_tool != "sculpt":
                    self.set_active_tool("sculpt")
            elif tab_widget == self.tab_paint:
                if self.active_tool != "paint":
                    self.set_active_tool("paint")
            elif tab_widget in (self.tab_animations, self.tab_rigging):
                if self.active_tool != "pose_dc2":
                    self.set_active_tool("pose_dc2")
        except Exception:
            pass

    def set_active_tool(self, tool_name: str):
        """Switches active 3D viewport interaction mode between Orbit, Sculpt, Paint, and Pose."""
        self.active_tool = tool_name
        for name, btn in self.tool_buttons.items():
            if name == tool_name:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            else:
                btn.config(bg="#333333", font=("Segoe UI", 8))

        if tool_name == "sculpt":
            self.notebook.select(self.tab_sculpt)
            self.lbl_hud.config(text="🗿 Heykeltıraş Modu: Sol tıkla model yüzeyini çekin/kabartın. Sağ tık: Sahneyi kaydır.")
        elif tool_name == "model_edit":
            self.notebook.select(self.tab_prisma)
            if self.model and len(self.model.submeshes) > 0:
                sub = self.model.submeshes[0]
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
            self.lbl_hud.config(text="📐 SuraMesh 3D Modelleme: Sol tıkla yüzey/nokta seçin veya gizmo eksenini sürükleyin. Shift: Çoklu seçim.")
        elif tool_name == "paint":
            self.notebook.select(self.tab_paint)
            self.toggle_bottom_uv_dock(force_show=True)
            self._refresh_uv_canvas()
            self.lbl_hud.config(text="🎨 3D Doku Boyama: Model yüzeyine doğrudan boyayın veya alt UV haritasında çizin.")
        elif tool_name == "pose_dc2":
            self.notebook.select(self.tab_animations)
            if self.anim_controller.mode not in (MODE_DRAW_CARTOONS, MODE_FRAME_BY_FRAME):
                self.anim_controller.set_mode(MODE_DRAW_CARTOONS)
                self.animation_mode_var.set(MODE_DRAW_CARTOONS)
            self._update_anim_subpanels()
            self.lbl_hud.config(text="🎭 İskelet Kukla Pozlama: Eklem halkalarını sol tıkla tutup sürükleyerek poz verin!")
        else:
            self.lbl_hud.config(text="🔄 Kamera Modu: Sol Tık: Döndür  |  Sağ Tık: Kaydır  |  Tekerlek: Yakınlaş/Uzaklaş")

        self.needs_redraw = True

    # ==========================================================================
    # SCULPTING & PRIMITIVES TAB
    # ==========================================================================

    def _build_sculpt_tab(self, parent):
        """Builds 3D Sculpting and Primitive Modeling tools with 4-Panel Workflow."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=(8, 4))

        tk.Label(
            hdr, text="🗿 3D Dijital Heykeltıraş (Clay Sculpting)",
            font=("Segoe UI", 10, "bold"), fg="#e06c75", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        # Undo / Redo / Reset Action Bar
        act_bar = tk.Frame(hdr, bg=self.bg_panel)
        act_bar.pack(side=tk.RIGHT)

        tk.Button(
            act_bar, text="↩️ Geri Al", bg="#2a2a2a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.sculpt_undo
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            act_bar, text="↪️ Yinele", bg="#2a2a2a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.sculpt_redo
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            act_bar, text="↺ Sıfırla", bg="#4a2020", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.reset_mesh_sculpt
        ).pack(side=tk.LEFT, padx=2)

        # Scrollable container for sculpt tools
        sculpt_canvas = tk.Canvas(parent, bg=self.bg_panel, highlightthickness=0)
        sculpt_scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=sculpt_canvas.yview)
        sculpt_body = tk.Frame(sculpt_canvas, bg=self.bg_panel)
        sculpt_body.bind("<Configure>", lambda e: sculpt_canvas.configure(scrollregion=sculpt_canvas.bbox("all")))
        sculpt_canvas.create_window((0, 0), window=sculpt_body, anchor="nw")
        sculpt_canvas.configure(yscrollcommand=sculpt_scroll.set)
        sculpt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0))
        sculpt_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 0. Aşamalı Heykel İş Akışı (Sculpt Workflow Stages)
        stage_card = tk.LabelFrame(sculpt_body, text=" 🧭 Heykel Aşamaları (Guided Workflow) ", bg=self.bg_card, fg="#e5c07b", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        stage_card.pack(fill=tk.X, padx=8, pady=(0, 6))

        stages_row = tk.Frame(stage_card, bg=self.bg_card)
        stages_row.pack(fill=tk.X)

        self.sculpt_stage_buttons = {}
        stages_def = [
            (WORKFLOW_PRIMARY, "1. Ana Form", "Büyük silüet ve ana kütleler (Grab/Move/Clay)"),
            (WORKFLOW_SECONDARY, "2. İkincil Form", "Kaslar, kemikler ve ana detaylar (Draw/Strips/Inflate)"),
            (WORKFLOW_TERTIARY, "3. İnce Detay", "Kırışıklıklar, gözenekler, yarıklar (Draw Sharp/Crease)"),
            (WORKFLOW_POLISH, "4. Yüzey Cilası", "Pürüzsüzleştirme ve düzlem façataları (Smooth/Flatten/Scrape)")
        ]
        for s_key, s_title, s_desc in stages_def:
            btn_s = tk.Button(
                stages_row, text=s_title,
                bg=self.accent_blue if s_key == self.sculpt_workflow_stage.get() else "#2d2d30",
                fg="white", font=("Segoe UI", 7, "bold" if s_key == self.sculpt_workflow_stage.get() else "normal"),
                relief=tk.FLAT, padx=4, pady=3,
                command=lambda k=s_key: self._set_sculpt_workflow_stage(k)
            )
            btn_s.pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
            self.sculpt_stage_buttons[s_key] = btn_s

        # 1. Hazır Şekiller Kütüphanesi (Primitives Generator)
        prim_card = tk.LabelFrame(sculpt_body, text=" 📦 Hazır İlkel Şekil Kütüphanesi ", bg=self.bg_card, fg="#dcdcaa", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        prim_card.pack(fill=tk.X, padx=8, pady=4)

        p_row1 = tk.Frame(prim_card, bg=self.bg_card)
        p_row1.pack(fill=tk.X, pady=1)
        tk.Button(p_row1, text="📦 Küp", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("cube")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row1, text="🌐 Quad Küre", bg=self.accent_blue, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("quad_sphere")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row1, text="🌍 UV Küre", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("sphere")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

        p_row2 = tk.Frame(prim_card, bg=self.bg_card)
        p_row2.pack(fill=tk.X, pady=2)
        tk.Button(p_row2, text="🛢️ Silindir", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("cylinder")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row2, text="🍩 Torus (Halka)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("torus")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row2, text="🔺 Koni", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("cone")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row2, text="🟩 Zemin", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("plane")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

        p_row3 = tk.Frame(prim_card, bg=self.bg_card)
        p_row3.pack(fill=tk.X, pady=2)
        tk.Button(p_row3, text="👤 İnsansı Gövde (Biped Base)", bg="#2e5b88", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("humanoid")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(p_row3, text="🐲 Yaratık Kafası (Dragon/Creature)", bg="#843b62", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=lambda: self.create_primitive("creature_head")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

        # 2. 14 Profesyonel Kil Fırçası (Core Sculpt Brushes)
        brush_card = tk.LabelFrame(sculpt_body, text=" 🖐️ 14 Profesyonel Heykel Fırçası (SuraSculpt 3D) ", bg=self.bg_card, fg="#4ec9b0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        brush_card.pack(fill=tk.X, padx=8, pady=4)

        b_grid = tk.Frame(brush_card, bg=self.bg_card)
        b_grid.pack(fill=tk.X)

        brushes_def = [
            (BRUSH_DRAW, "🖐️ Draw (İt/Çek)", "Normal doğrultusunda kabartma/oyma", 0, 0),
            (BRUSH_DRAW_SHARP, "🗡️ Draw Sharp", "Keskin hat ve çatlak çizimi", 0, 1),
            (BRUSH_CLAY, "🧱 Clay (Kil)", "Katmanlı düz kil kütlesi ekleme", 0, 2),

            (BRUSH_CLAY_STRIPS, "🥖 Clay Strips", "Katmanlı kil şeritleri halinde örme", 1, 0),
            (BRUSH_INFLATE, "🎈 Inflate (Şişir)", "Hacimsel radyal şişirme", 1, 1),
            (BRUSH_BLOB, "💧 Blob (Damla)", "Küresel damlacık hacim yığma", 1, 2),

            (BRUSH_CREASE, "⚡ Crease (Kırışık)", "Derin yarık ve çift taraflı kıstırma", 2, 0),
            (BRUSH_PINCH, "🤏 Pinch (Kıstır)", "Yüzeyi merkeze doğru daraltma", 2, 1),
            (BRUSH_GRAB, "✊ Grab (Yakala)", "Doğrudan fare yönünde çekme", 2, 2),

            (BRUSH_MOVE, "🏹 Move Elastic", "Geniş silüet elastik biçimlendirme", 3, 0),
            (BRUSH_SMOOTH, "🌊 Smooth [Shift]", "Yüzeyi pürüzsüzleştirme", 3, 1),
            (BRUSH_FLATTEN, "🧊 Flatten (Düzle)", "Teğet düzlem üzerine cilalama", 3, 2),

            (BRUSH_SCRAPE, "🪓 Scrape (Kazı)", "TrimDynamic ile tepe noktaları yontma", 4, 0),
            (BRUSH_MASK, "🎭 Mask (Maskele)", "Bölgeyi dondurma ve koruma", 4, 1),
            (BRUSH_SNAKE_HOOK, "🐍 Snake Hook", "Organik boynuz/saç uzatma", 4, 2)
        ]

        self.sculpt_brush_buttons = {}
        for b_type, b_title, b_desc, r, c in brushes_def:
            btn = tk.Button(
                b_grid, text=b_title, bg=self.accent_blue if b_type == self.sculpt_brush_type else "#333333",
                fg="white", font=("Segoe UI", 7, "bold" if b_type == self.sculpt_brush_type else "normal"),
                relief=tk.FLAT, padx=3, pady=3,
                command=lambda bt=b_type: self._set_sculpt_brush(bt)
            )
            btn.grid(row=r, column=c, padx=2, pady=2, sticky="ew")
            self.sculpt_brush_buttons[b_type] = btn

        for c_i in range(3):
            b_grid.columnconfigure(c_i, weight=1)

        # Mask Utilities
        mask_row = tk.Frame(brush_card, bg=self.bg_card)
        mask_row.pack(fill=tk.X, pady=(4, 0))
        tk.Button(mask_row, text="🧼 Maskeyi Temizle", bg="#3a3a3a", fg="#9cdcfe", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.clear_sculpt_mask).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(mask_row, text="🔄 Maskeyi Ters Çevir", bg="#3a3a3a", fg="#9cdcfe", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.invert_sculpt_mask).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(mask_row, text="🌊 Maskeyi Yumuşat", bg="#3a3a3a", fg="#9cdcfe", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_smooth_mask).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        tk.Label(brush_card, text="💡 Shift basılı tutarak anında Yumuşatın! [ ve ] tuşları ile yarıçapı büyütüp küçültün.", font=("Segoe UI", 7, "italic"), fg="#888888", bg=self.bg_card, justify=tk.LEFT).pack(anchor="w", padx=2, pady=(4, 2))

        # 3. Fırça Parametreleri & Alfa Şablonu
        params_card = tk.LabelFrame(sculpt_body, text=" ⚙️ Fırça Dinamikleri & Düşüş (Falloff) ", bg=self.bg_card, fg="#9cdcfe", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        params_card.pack(fill=tk.X, padx=8, pady=4)

        # Radius Slider
        r_row = tk.Frame(params_card, bg=self.bg_card)
        r_row.pack(fill=tk.X, pady=2)
        tk.Label(r_row, text="Yarıçap (Radius [ / ]):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(r_row, from_=0.05, to=2.5, resolution=0.05, orient=tk.HORIZONTAL, variable=self.sculpt_radius, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=160).pack(side=tk.RIGHT)

        # Strength Slider
        s_row = tk.Frame(params_card, bg=self.bg_card)
        s_row.pack(fill=tk.X, pady=2)
        tk.Label(s_row, text="Kuvvet (Strength):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(s_row, from_=0.05, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.sculpt_strength, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=160).pack(side=tk.RIGHT)

        # Hardness Slider
        h_row = tk.Frame(params_card, bg=self.bg_card)
        h_row.pack(fill=tk.X, pady=2)
        tk.Label(h_row, text="Sertlik Çekirdeği (Hardness):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(h_row, from_=0.0, to=0.95, resolution=0.05, orient=tk.HORIZONTAL, variable=self.sculpt_hardness, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=160).pack(side=tk.RIGHT)

        # Spacing Slider
        sp_row = tk.Frame(params_card, bg=self.bg_card)
        sp_row.pack(fill=tk.X, pady=2)
        tk.Label(sp_row, text="Adım Aralığı (Spacing):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(sp_row, from_=0.02, to=0.5, resolution=0.02, orient=tk.HORIZONTAL, variable=self.sculpt_spacing, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=160).pack(side=tk.RIGHT)

        # Direction Toggle (Push / Pull)
        d_row = tk.Frame(params_card, bg=self.bg_card)
        d_row.pack(fill=tk.X, pady=3)
        self.btn_dir_push = tk.Button(d_row, text="➕ Kabart (Push)", bg=self.accent_green, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=2, command=lambda: self._set_sculpt_dir(1.0))
        self.btn_dir_push.pack(side=tk.LEFT, padx=2)
        self.btn_dir_pull = tk.Button(d_row, text="➖ Oy (Pull)", bg="#333333", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self._set_sculpt_dir(-1.0))
        self.btn_dir_pull.pack(side=tk.LEFT, padx=2)

        # Falloff Curve Selector
        falloff_row = tk.Frame(params_card, bg=self.bg_card)
        falloff_row.pack(fill=tk.X, pady=3)
        tk.Label(falloff_row, text="Düşüş Eğrisi (Falloff):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        falloff_cb = ttk.Combobox(falloff_row, textvariable=self.sculpt_falloff, values=["smooth", "sharp", "linear", "constant", "sphere", "gaussian"], state="readonly", width=14)
        falloff_cb.pack(side=tk.RIGHT)

        # Alpha Stencil Selector
        alpha_row = tk.Frame(params_card, bg=self.bg_card)
        alpha_row.pack(fill=tk.X, pady=3)
        tk.Label(alpha_row, text="Alfa Deseni (Stencil):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        alpha_cb = ttk.Combobox(alpha_row, textvariable=self.sculpt_alpha_type, values=[ALPHA_NONE, ALPHA_NOISE, ALPHA_SCALES, ALPHA_SKIN_PORES, ALPHA_CLOTH], state="readonly", width=14)
        alpha_cb.pack(side=tk.RIGHT)

        # Alpha Scale Slider
        ascale_row = tk.Frame(params_card, bg=self.bg_card)
        ascale_row.pack(fill=tk.X, pady=2)
        tk.Label(ascale_row, text="Alfa Ölçeği (Scale):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(ascale_row, from_=2.0, to=32.0, resolution=1.0, orient=tk.HORIZONTAL, variable=self.sculpt_alpha_scale, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=160).pack(side=tk.RIGHT)

        # 4. Gelişmiş Dinamikler & Titreme Önleme (LazyMouse & Advanced Controls)
        adv_card = tk.LabelFrame(sculpt_body, text=" 🎯 Titreme Önleme & Gelişmiş Kontroller ", bg=self.bg_card, fg="#61afef", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        adv_card.pack(fill=tk.X, padx=8, pady=4)

        # LazyMouse Stabilizer
        tk.Checkbutton(
            adv_card, text="🎯 LazyMouse Titreme Önleyici (Stabilizer)",
            variable=self.sculpt_lazy_stabilize, bg=self.bg_card, fg="#61afef",
            font=("Segoe UI", 8, "bold"), selectcolor="#181818"
        ).pack(anchor="w", padx=2, pady=1)

        leash_row = tk.Frame(adv_card, bg=self.bg_card)
        leash_row.pack(fill=tk.X, pady=1)
        tk.Label(leash_row, text="Tasma Yarıçapı (Leash):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(leash_row, from_=5.0, to=80.0, resolution=5.0, orient=tk.HORIZONTAL, variable=self.sculpt_lazy_radius, bg=self.bg_card, fg="#61afef", highlightthickness=0, length=150).pack(side=tk.RIGHT)

        # Front Face Only
        tk.Checkbutton(
            adv_card, text="👁️ Yalnızca Ön Yüzey (Front Face Only)",
            variable=self.sculpt_front_face_only, bg=self.bg_card, fg=self.fg_text,
            selectcolor="#181818"
        ).pack(anchor="w", padx=2, pady=2)

        # Backface Masking
        tk.Checkbutton(
            adv_card, text="🛡️ Ters Yüzey Koruması (Backface Masking)",
            variable=self.sculpt_backface_masking, bg=self.bg_card, fg=self.fg_text,
            selectcolor="#181818"
        ).pack(anchor="w", padx=2, pady=1)

        bma_row = tk.Frame(adv_card, bg=self.bg_card)
        bma_row.pack(fill=tk.X, pady=1)
        tk.Label(bma_row, text="Açı Eşiği (Threshold):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(bma_row, from_=30.0, to=120.0, resolution=5.0, orient=tk.HORIZONTAL, variable=self.sculpt_backface_angle, bg=self.bg_card, fg="#61afef", highlightthickness=0, length=150).pack(side=tk.RIGHT)

        # Stroke Mode Combobox
        sm_row = tk.Frame(adv_card, bg=self.bg_card)
        sm_row.pack(fill=tk.X, pady=3)
        tk.Label(sm_row, text="Vuruş Modu (Stroke):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        sm_cb = ttk.Combobox(sm_row, textvariable=self.sculpt_stroke_mode, values=[STROKE_CONTINUOUS, STROKE_DOTTED, STROKE_DRAG_DOT, STROKE_CURVE], state="readonly", width=14)
        sm_cb.pack(side=tk.RIGHT)

        # 5. Aynalama & Çok Eksenli / Radyal Simetri
        sym_card = tk.LabelFrame(sculpt_body, text=" 🪞 Aynalama & Radyal Simetri ", bg=self.bg_card, fg="#e5c07b", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        sym_card.pack(fill=tk.X, padx=8, pady=4)

        sym_row = tk.Frame(sym_card, bg=self.bg_card)
        sym_row.pack(fill=tk.X)
        tk.Checkbutton(sym_row, text="X Aynala", variable=self.sculpt_mirror_x, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818").pack(side=tk.LEFT, padx=3)
        tk.Checkbutton(sym_row, text="Y Aynala", variable=self.sculpt_mirror_y, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818").pack(side=tk.LEFT, padx=3)
        tk.Checkbutton(sym_row, text="Z Aynala", variable=self.sculpt_mirror_z, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818").pack(side=tk.LEFT, padx=3)
        tk.Button(sym_row, text="🔲 Aç/Kapat", bg="#3a3a3a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=1, command=self.toggle_all_symmetry).pack(side=tk.RIGHT, padx=2)

        rad_row = tk.Frame(sym_card, bg=self.bg_card)
        rad_row.pack(fill=tk.X, pady=(4, 0))
        tk.Label(rad_row, text="Radyal:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(rad_row, from_=1, to=32, resolution=1, orient=tk.HORIZONTAL, variable=self.sculpt_radial_sym, bg=self.bg_card, fg="#e5c07b", highlightthickness=0, length=120).pack(side=tk.LEFT, padx=4)
        tk.Label(rad_row, text="Eksen:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        ttk.Combobox(rad_row, textvariable=self.sculpt_radial_axis, values=["y", "x", "z"], state="readonly", width=4).pack(side=tk.RIGHT)

        # 6. Topoloji Yönetimi & Multiresolution
        topo_card = tk.LabelFrame(sculpt_body, text=" ⚡ Topoloji Yönetimi & Multiresolution ", bg=self.bg_card, fg="#c678dd", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        topo_card.pack(fill=tk.X, padx=8, pady=4)

        # 1-Click Voxel Remesh
        vr_row = tk.Frame(topo_card, bg=self.bg_card)
        vr_row.pack(fill=tk.X, pady=2)
        tk.Button(vr_row, text="🧱 1-Tık Voxel Remesh (Ağı Yeniden Ör)", bg="#4b3552", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=self.sculpt_voxel_remesh).pack(side=tk.LEFT, expand=True, fill=tk.X)

        vrs_row = tk.Frame(topo_card, bg=self.bg_card)
        vrs_row.pack(fill=tk.X, pady=1)
        tk.Label(vrs_row, text="Voxel Boyutu:", font=("Segoe UI", 7), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(vrs_row, from_=0.02, to=0.3, resolution=0.01, orient=tk.HORIZONTAL, variable=self.sculpt_voxel_size, bg=self.bg_card, fg="#c678dd", highlightthickness=0, length=150).pack(side=tk.RIGHT)

        # Dyntopo Toggle
        dyn_row = tk.Frame(topo_card, bg=self.bg_card)
        dyn_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(dyn_row, text="⚡ Dinamik Topoloji (Dyntopo)", variable=self.sculpt_dyntopo_enabled, bg=self.bg_card, fg="#c678dd", font=("Segoe UI", 8, "bold"), selectcolor="#181818").pack(side=tk.LEFT)

        dyns_row = tk.Frame(topo_card, bg=self.bg_card)
        dyns_row.pack(fill=tk.X, pady=1)
        tk.Label(dyns_row, text="Detay Boyutu:", font=("Segoe UI", 7), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(dyns_row, from_=0.05, to=0.5, resolution=0.02, orient=tk.HORIZONTAL, variable=self.sculpt_dyntopo_detail, bg=self.bg_card, fg="#c678dd", highlightthickness=0, length=150).pack(side=tk.RIGHT)

        # Multiresolution Bar
        mr_card = tk.Frame(topo_card, bg="#201c24", padx=4, pady=4)
        mr_card.pack(fill=tk.X, pady=4)
        self.lbl_multires_status = tk.Label(mr_card, text="Multires: LOD 0 (Temel)", font=("Segoe UI", 7, "bold"), fg="#c678dd", bg="#201c24")
        self.lbl_multires_status.pack(anchor="w", padx=2, pady=1)

        mr_btns = tk.Frame(mr_card, bg="#201c24")
        mr_btns.pack(fill=tk.X, pady=1)
        tk.Button(mr_btns, text="⬆️ Seviye Yükselt", bg="#3e3852", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.sculpt_multires_up(smooth=True)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(mr_btns, text="⬇️ Seviye Düşür", bg="#2d2d30", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_multires_down).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(mr_btns, text="➡️ Seviye İleri", bg="#2d2d30", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_multires_step_up).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        # Mesh Validation & Cleanup
        tk.Button(topo_card, text="🧹 Tel Kafesi Doğrula ve Temizle (Validate)", bg="#2c4f54", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=self.sculpt_validate_and_clean).pack(fill=tk.X, padx=2, pady=2)

        # Standard Subdivisions & LOD
        t_row1 = tk.Frame(topo_card, bg=self.bg_card)
        t_row1.pack(fill=tk.X, pady=2)
        tk.Button(t_row1, text="➕ 4x Alt Böl (Linear)", bg="#2d2d30", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_subdivide_linear).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(t_row1, text="🌊 Yumuşak Alt Böl", bg="#2d2d30", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_subdivide_smooth).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(t_row1, text="🔄 Tel Kafes Eşitle", bg="#2d2d30", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_regularize_topology).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        dec_row = tk.Frame(topo_card, bg=self.bg_card)
        dec_row.pack(fill=tk.X, pady=(4, 1))
        tk.Label(dec_row, text="LOD Oranı:", font=("Segoe UI", 7), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(dec_row, from_=0.1, to=0.85, resolution=0.05, orient=tk.HORIZONTAL, variable=self.sculpt_decimate_factor, bg=self.bg_card, fg="#c678dd", highlightthickness=0, length=120).pack(side=tk.RIGHT)
        tk.Button(topo_card, text="📉 LOD Decimate ile Optimize Et", bg="#3a3a3a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self.sculpt_decimate_lod).pack(fill=tk.X, padx=2, pady=1)

        # 7. Heykel Görünüm & Matcap Shading
        mat_card = tk.LabelFrame(sculpt_body, text=" 🎭 Heykel Gölgelendirmesi (Matcap Shading) ", bg=self.bg_card, fg="#61afef", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        mat_card.pack(fill=tk.X, padx=8, pady=4)

        m_row = tk.Frame(mat_card, bg=self.bg_card)
        m_row.pack(fill=tk.X)
        tk.Label(m_row, text="Matcap Modu:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        matcap_cb = ttk.Combobox(
            m_row, textvariable=self.sculpt_shading_mode,
            values=["clay_red", "clay_grey", "clay_green", "normals", "pbr"],
            state="readonly", width=14
        )
        matcap_cb.pack(side=tk.RIGHT)
        matcap_cb.bind("<<ComboboxSelected>>", lambda e: setattr(self, "needs_redraw", True))

        tk.Checkbutton(
            mat_card, text="🔲 Tel Kafes Kaplaması (Wireframe Overlay)",
            variable=self.sculpt_show_wireframe_overlay,
            command=lambda: setattr(self, "needs_redraw", True),
            bg=self.bg_card, fg=self.fg_text, selectcolor="#181818"
        ).pack(anchor="w", padx=4, pady=(4, 0))

        # 8. Alt Dock Paneli Açma Kısayolu
        tk.Button(
            sculpt_body, text="📜 Alt Heykel & Topoloji Panelini Aç / Kapat",
            bg="#2e5b88", fg="white", font=("Segoe UI", 8, "bold"),
            relief=tk.FLAT, padx=6, pady=4,
            command=self.toggle_bottom_sculpt_dock
        ).pack(fill=tk.X, padx=8, pady=(4, 12))

    def _set_sculpt_brush(self, brush_type: str, remember: bool = True):
        self.sculpt_brush_type = brush_type
        if remember:
            self.sculpt_temp_brush_before_shift = None
        for bt, btn in self.sculpt_brush_buttons.items():
            if bt == brush_type:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 7, "bold"))
            else:
                btn.config(bg="#333333", font=("Segoe UI", 7))
        self.set_active_tool("sculpt")
        self._update_topology_info()
        self.needs_redraw = True

    def _set_sculpt_dir(self, direction: float):
        self.sculpt_direction = direction
        if direction > 0:
            self.btn_dir_push.config(bg=self.accent_green)
            self.btn_dir_pull.config(bg="#333333")
        else:
            self.btn_dir_push.config(bg="#333333")
            self.btn_dir_pull.config(bg="#d32f2f")
        self.needs_redraw = True

    def _set_sculpt_workflow_stage(self, stage: str):
        """Sets sculpt workflow stage and selects optimal tools & brush parameters."""
        self.sculpt_workflow_stage.set(stage)
        for s_key, btn in getattr(self, "sculpt_stage_buttons", {}).items():
            if s_key == stage:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 7, "bold"))
            else:
                btn.config(bg="#2d2d30", font=("Segoe UI", 7))

        if stage == WORKFLOW_PRIMARY:
            self._set_sculpt_brush(BRUSH_GRAB)
            self.sculpt_radius.set(0.8)
            self.sculpt_strength.set(0.6)
            self.sculpt_falloff.set("smooth")
            self.sculpt_hardness.set(0.0)
        elif stage == WORKFLOW_SECONDARY:
            self._set_sculpt_brush(BRUSH_DRAW)
            self.sculpt_radius.set(0.45)
            self.sculpt_strength.set(0.45)
            self.sculpt_falloff.set("smooth")
            self.sculpt_hardness.set(0.2)
        elif stage == WORKFLOW_TERTIARY:
            self._set_sculpt_brush(BRUSH_CREASE)
            self.sculpt_radius.set(0.2)
            self.sculpt_strength.set(0.7)
            self.sculpt_falloff.set("sharp")
            self.sculpt_hardness.set(0.5)
        elif stage == WORKFLOW_POLISH:
            self._set_sculpt_brush(BRUSH_SMOOTH)
            self.sculpt_radius.set(0.5)
            self.sculpt_strength.set(0.4)
            self.sculpt_falloff.set("smooth")
            self.sculpt_hardness.set(0.0)
        self.needs_redraw = True

    def toggle_all_symmetry(self):
        """Toggles all symmetry mirroring axes on or off in 1 click."""
        any_active = self.sculpt_mirror_x.get() or self.sculpt_mirror_y.get() or self.sculpt_mirror_z.get() or (self.sculpt_radial_sym.get() > 1)
        if any_active:
            self.sculpt_mirror_x.set(False)
            self.sculpt_mirror_y.set(False)
            self.sculpt_mirror_z.set(False)
            self.sculpt_radial_sym.set(1)
        else:
            self.sculpt_mirror_x.set(True)
        self.needs_redraw = True

    def sculpt_undo(self, event=None):
        """Restores previous sculpt or modeling mesh, or texture paint stroke."""
        if self.active_tool == "paint":
            if self.painter_engine.undo():
                self._refresh_paint_layers_list()
                self._refresh_uv_canvas()
                self.needs_redraw = True
            return

        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        res = self.sculpt_history.undo(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        if res:
            if len(res) == 5:
                sub.vertices, sub.normals, self.sculpt_vertex_mask, prev_idx, prev_uv = res
                if prev_idx is not None:
                    sub.indices = prev_idx
                if prev_uv is not None:
                    sub.uvs = prev_uv
            elif len(res) == 3:
                sub.vertices, sub.normals, self.sculpt_vertex_mask = res
            else:
                sub.vertices, sub.normals = res
            self.base_vertices_cache = sub.vertices.copy()
            self.base_normals_cache = sub.normals.copy()
            if hasattr(self, 'prisma_state'):
                self.prisma_state.clear_selection()
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
            if self.skeleton and self.skin_bone_indices is not None:
                self.auto_skin_mesh()
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def sculpt_redo(self, event=None):
        """Re-applies previously undone sculpt snapshot or texture paint stroke."""
        if self.active_tool == "paint":
            if self.painter_engine.redo():
                self._refresh_paint_layers_list()
                self._refresh_uv_canvas()
                self.needs_redraw = True
            return

        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        res = self.sculpt_history.redo(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        if res:
            if len(res) == 5:
                sub.vertices, sub.normals, self.sculpt_vertex_mask, prev_idx, prev_uv = res
                if prev_idx is not None:
                    sub.indices = prev_idx
                if prev_uv is not None:
                    sub.uvs = prev_uv
            elif len(res) == 3:
                sub.vertices, sub.normals, self.sculpt_vertex_mask = res
            else:
                sub.vertices, sub.normals = res
            self.base_vertices_cache = sub.vertices.copy()
            self.base_normals_cache = sub.normals.copy()
            if hasattr(self, 'prisma_state'):
                self.prisma_state.clear_selection()
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
            if self.skeleton and self.skin_bone_indices is not None:
                self.auto_skin_mesh()
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def create_primitive(self, primitive_type: str):
        """Generates procedural 3D primitive and sets it as the active model."""
        v, n, uv, idx = create_primitive_mesh(primitive_type)
        mat = MeshMaterial(name=f"{primitive_type}_mat", diffuse_color=(0.8, 0.8, 0.8))
        sub = SubMesh(name=f"{primitive_type.capitalize()}_Submesh", vertices=v, normals=n, uvs=uv, indices=idx, material=mat)
        self.model = Model3D(primitive_type.capitalize(), f"primitive_{primitive_type}.s3d")
        self.model.submeshes = [sub]
        self.model.calculate_bounds()
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.sculpt_history.clear()
        self.current_model_path = f"primitive_{primitive_type}.s3d"
        self.model_instance_id.set(f"{primitive_type}1")
        self._sync_submeshes_from_model()
        self._sync_materials_from_model()
        self.reset_camera()
        self.update_code_preview()

        if primitive_type in ("humanoid", "character", "biped"):
            self.auto_rig_biped(show_dialog=False)
        else:
            self.skeleton = None

        if hasattr(self, "multires_manager"):
            self.multires_manager.init_with_mesh(v, n, uv, idx)
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def reset_mesh_sculpt(self):
        """Reverts the sculpted mesh back to its reference rest pose."""
        if self.model and len(self.model.submeshes) > 0 and self.base_vertices_cache is not None:
            sub = self.model.submeshes[0]
            self.sculpt_history.push_state(
                sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                label="Mesh Reset Rest"
            )
            sub.vertices = self.base_vertices_cache.copy()
            if self.base_normals_cache is not None:
                sub.normals = self.base_normals_cache.copy()
            self.sculpt_vertex_mask = np.zeros(len(sub.vertices), dtype=np.float32)
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def clear_sculpt_mask(self):
        """Unfreezes all vertices, clearing the sculpt protection mask."""
        if self.model and len(self.model.submeshes) > 0:
            sub = self.model.submeshes[0]
            self.sculpt_history.push_state(
                sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                label="Clear Mask"
            )
            self.sculpt_vertex_mask = np.zeros(len(sub.vertices), dtype=np.float32)
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def invert_sculpt_mask(self):
        """Inverts the vertex protection mask."""
        if self.sculpt_vertex_mask is not None and len(self.sculpt_vertex_mask) > 0:
            if self.model and len(self.model.submeshes) > 0:
                sub = self.model.submeshes[0]
                self.sculpt_history.push_state(
                    sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                    label="Invert Mask"
                )
            self.sculpt_vertex_mask = invert_vertex_mask(self.sculpt_vertex_mask)
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def sculpt_smooth_mask(self):
        """Smooths mask boundary transitions across neighboring vertices."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if self.sculpt_vertex_mask is not None and len(self.sculpt_vertex_mask) > 0:
            self.sculpt_history.push_state(
                sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                label="Smooth Mask"
            )
            self.sculpt_vertex_mask = smooth_vertex_mask(self.sculpt_vertex_mask, sub.indices, iterations=2)
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def sculpt_voxel_remesh(self):
        """1-Click Uniform 3D Voxel Remeshing: reconstructs clean manifold surface."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label="Voxel Remesh"
        )
        voxel_sz = float(self.sculpt_voxel_size.get())
        v, n, uv, idx = voxel_remesh(sub.vertices, sub.indices, voxel_size=voxel_sz, smooth_iterations=2)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def sculpt_validate_and_clean(self):
        """Validates mesh topology, removes degenerate/zero-area triangles and unreferenced vertices."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label="Validate & Clean Mesh"
        )
        v, n, uv, idx, stats = validate_and_clean_mesh(sub.vertices, sub.normals, sub.uvs, sub.indices)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True
        msg = f"Topoloji Doğrulama Tamamlandı:\n- Silinen Hatalı Üçgen: {stats['removed_tris']}\n- Silinen Artık Köşe: {stats['removed_verts']}\n- Manifold Durumu: {'✅ Manifold (Kapalı)' if stats['manifold'] else '⚠️ Non-Manifold (Açık Kenarlar Var)'}\n- Toplam Köşe: {stats['total_vertices']} | Üçgen: {stats['total_triangles']}"
        messagebox.showinfo("Topoloji Doğrulama Raporu", msg, parent=self.win)

    def sculpt_multires_up(self, smooth: bool = True):
        """Advances to higher resolution multiresolution level."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if not self.multires_manager.levels:
            self.multires_manager.init_with_mesh(sub.vertices, sub.normals, sub.uvs, sub.indices)
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label=f"Multires Subdivide LOD {self.multires_manager.current_level + 1}"
        )
        v, n, uv, idx = self.multires_manager.subdivide_up(smooth=smooth)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        if hasattr(self, "lbl_multires_status"):
            self.lbl_multires_status.config(text=f"Multires: LOD {self.multires_manager.current_level} (Detay {self.multires_manager.current_level})")
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def sculpt_multires_down(self):
        """Steps down to a lower resolution multires level."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        res = self.multires_manager.step_down()
        if res:
            v, n, uv, idx = res
            self.sculpt_history.push_state(
                sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                label=f"Multires Step Down LOD {self.multires_manager.current_level}"
            )
            sub.vertices = v
            sub.normals = n
            sub.uvs = uv
            sub.indices = idx
            self.base_vertices_cache = v.copy()
            self.base_normals_cache = n.copy()
            self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
            self.model.calculate_bounds()
            if hasattr(self, "lbl_multires_status"):
                self.lbl_multires_status.config(text=f"Multires: LOD {self.multires_manager.current_level} ({'Temel' if self.multires_manager.current_level == 0 else f'Detay {self.multires_manager.current_level}'})")
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def sculpt_multires_step_up(self):
        """Steps up to an existing higher resolution multires level."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        res = self.multires_manager.step_up()
        if res:
            v, n, uv, idx = res
            self.sculpt_history.push_state(
                sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                label=f"Multires Step Up LOD {self.multires_manager.current_level}"
            )
            sub.vertices = v
            sub.normals = n
            sub.uvs = uv
            sub.indices = idx
            self.base_vertices_cache = v.copy()
            self.base_normals_cache = n.copy()
            self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
            self.model.calculate_bounds()
            if hasattr(self, "lbl_multires_status"):
                self.lbl_multires_status.config(text=f"Multires: LOD {self.multires_manager.current_level} (Detay {self.multires_manager.current_level})")
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def sculpt_subdivide_linear(self):
        """Multiplies triangle count by 4x for high-frequency fine detail sculpting."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label="Linear Subdivide 4x"
        )
        v, n, uv, idx = subdivide_mesh_linear(sub.vertices, sub.normals, sub.uvs, sub.indices)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def sculpt_subdivide_smooth(self):
        """Applies Catmull-Clark / Loop style smoothing subdivision."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label="Smooth Subdivide"
        )
        v, n, uv, idx = subdivide_mesh_smooth(sub.vertices, sub.normals, sub.uvs, sub.indices, iterations=1)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def sculpt_decimate_lod(self):
        """Spatial Voxel Clustering: Reduces mesh density into an optimized game LOD."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label=f"LOD Decimate ({int(float(self.sculpt_decimate_factor.get())*100)}%)"
        )
        factor = float(self.sculpt_decimate_factor.get())
        v, n, uv, idx = decimate_mesh_fast(sub.vertices, sub.normals, sub.uvs, sub.indices, target_reduction=factor)
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.sculpt_vertex_mask = np.zeros(len(v), dtype=np.float32)
        self.model.calculate_bounds()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def sculpt_regularize_topology(self):
        """Tangential mesh relaxation: heals stretched triangles and equalizes wireframe."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(
            sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
            label="Regularize Topology"
        )
        v, n = regularize_mesh_topology(sub.vertices, sub.normals, sub.indices, iterations=4, relax_factor=0.35)
        sub.vertices = v
        sub.normals = n
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self._refresh_sculpt_history_list()
        self.needs_redraw = True

    def toggle_bottom_sculpt_dock(self, force_show: Optional[bool] = None):
        """Toggles the bottom sculpt history & topology dock visible / hidden."""
        if force_show is not None:
            self.bottom_sculpt_dock_visible = force_show
        else:
            self.bottom_sculpt_dock_visible = not self.bottom_sculpt_dock_visible

        if self.bottom_sculpt_dock_visible:
            if self.bottom_uv_dock_visible:
                self.toggle_bottom_uv_dock(force_show=False)
            self.bottom_sculpt_frame.pack(side=tk.BOTTOM, fill=tk.X, before=self.lbl_hud, pady=(0, 2))
            if hasattr(self, "btn_toggle_sculpt_dock"):
                self.btn_toggle_sculpt_dock.config(bg=self.accent_blue)
            self._refresh_sculpt_history_list()
            self._update_topology_info()
        else:
            self.bottom_sculpt_frame.pack_forget()
            if hasattr(self, "btn_toggle_sculpt_dock"):
                self.btn_toggle_sculpt_dock.config(bg="#333333")

    def _build_bottom_sculpt_dock(self, parent):
        """Builds bottom dock showing stroke history and topology stats."""
        hdr = tk.Frame(parent, bg="#202024", height=24)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr, text="📜 Heykel İşlem Geçmişi & Topoloji Bilgisi",
            font=("Segoe UI", 8, "bold"), fg="#e06c75", bg="#202024"
        ).pack(side=tk.LEFT, padx=8, pady=2)

        tk.Button(hdr, text="↩️ Geri Al", bg="#2a2a2a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=6, pady=1, command=self.sculpt_undo).pack(side=tk.LEFT, padx=2)
        tk.Button(hdr, text="↪️ Yinele", bg="#2a2a2a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=6, pady=1, command=self.sculpt_redo).pack(side=tk.LEFT, padx=2)
        tk.Button(hdr, text="🧱 1-Tık Voxel Remesh", bg="#4b3552", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=self.sculpt_voxel_remesh).pack(side=tk.LEFT, padx=4)
        tk.Button(hdr, text="🧹 Topolojiyi Doğrula", bg="#2c4f54", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=6, pady=1, command=self.sculpt_validate_and_clean).pack(side=tk.LEFT, padx=2)

        # Close button
        tk.Button(hdr, text="✕", bg="#333333", fg="#aaaaaa", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=lambda: self.toggle_bottom_sculpt_dock(force_show=False)).pack(side=tk.RIGHT, padx=4)

        # Body
        body = tk.Frame(parent, bg="#111113", height=160)
        body.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

        # Left Column: Stroke History Timeline Listbox
        hist_frame = tk.Frame(body, bg="#141416", width=380)
        hist_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 4))

        hist_hdr = tk.Frame(hist_frame, bg="#18181c")
        hist_hdr.pack(fill=tk.X)
        tk.Label(hist_hdr, text="Zaman Tüneli (Stroke Timeline):", font=("Segoe UI", 8, "bold"), fg="#9cdcfe", bg="#18181c").pack(side=tk.LEFT, padx=4, pady=2)
        tk.Button(hist_hdr, text="⏩ Seçilen Adıma Git", bg="#2e5b88", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=self.sculpt_jump_to_history_step).pack(side=tk.RIGHT, padx=4, pady=2)

        hist_scroll = ttk.Scrollbar(hist_frame, orient=tk.VERTICAL)
        self.sculpt_history_listbox = tk.Listbox(
            hist_frame, bg="#0d0d0f", fg="#cccccc", selectbackground=self.accent_blue,
            selectforeground="white", font=("Consolas", 8), highlightthickness=1,
            highlightbackground="#2d2d30", yscrollcommand=hist_scroll.set
        )
        hist_scroll.config(command=self.sculpt_history_listbox.yview)
        self.sculpt_history_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        hist_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.sculpt_history_listbox.bind("<Double-Button-1>", lambda e: self.sculpt_jump_to_history_step())

        # Right Column: Live Topology Info Card
        topo_frame = tk.Frame(body, bg="#18181c", width=320)
        topo_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(4, 0))

        tk.Label(topo_frame, text="📊 Canlı Topoloji & Mesh Durumu", font=("Segoe UI", 8, "bold"), fg="#e5c07b", bg="#18181c").pack(anchor="w", padx=6, pady=(4, 2))

        self.lbl_topo_verts = tk.Label(topo_frame, text="• Toplam Köşe (Vertices): 0", font=("Segoe UI", 8), fg="#dddddd", bg="#18181c")
        self.lbl_topo_verts.pack(anchor="w", padx=8, pady=1)

        self.lbl_topo_tris = tk.Label(topo_frame, text="• Toplam Üçgen (Triangles): 0", font=("Segoe UI", 8), fg="#dddddd", bg="#18181c")
        self.lbl_topo_tris.pack(anchor="w", padx=8, pady=1)

        self.lbl_topo_manifold = tk.Label(topo_frame, text="• Manifold Durumu: ✅ Manifold", font=("Segoe UI", 8), fg="#4ec9b0", bg="#18181c")
        self.lbl_topo_manifold.pack(anchor="w", padx=8, pady=1)

        self.lbl_topo_multires = tk.Label(topo_frame, text="• Multires Seviyesi: LOD 0 (Temel)", font=("Segoe UI", 8), fg="#c678dd", bg="#18181c")
        self.lbl_topo_multires.pack(anchor="w", padx=8, pady=1)

        self.lbl_topo_brush = tk.Label(topo_frame, text="• Aktif Fırça: Draw", font=("Segoe UI", 8), fg="#61afef", bg="#18181c")
        self.lbl_topo_brush.pack(anchor="w", padx=8, pady=1)

        self.lbl_topo_lazy = tk.Label(topo_frame, text="• LazyMouse Titreme Önleyici: Açık (25px)", font=("Segoe UI", 8), fg="#e06c75", bg="#18181c")
        self.lbl_topo_lazy.pack(anchor="w", padx=8, pady=1)

    def _refresh_sculpt_history_list(self):
        """Refreshes the sculpt history timeline listbox."""
        if not hasattr(self, "sculpt_history_listbox") or not self.sculpt_history_listbox:
            return
        self.sculpt_history_listbox.delete(0, tk.END)
        items = self.sculpt_history.get_history_list()
        for it in items:
            prefix = "✔ " if it["type"] == "undo" else ("▶ " if it["type"] == "current" else "↷ ")
            self.sculpt_history_listbox.insert(tk.END, f"{prefix}{it['label']}")
            if it["type"] == "current":
                idx = self.sculpt_history_listbox.size() - 1
                self.sculpt_history_listbox.itemconfig(idx, fg="#e5c07b")
                self.sculpt_history_listbox.see(idx)

    def sculpt_jump_to_history_step(self):
        """Jumps directly to selected step in the history listbox."""
        if not hasattr(self, "sculpt_history_listbox"):
            return
        sel = self.sculpt_history_listbox.curselection()
        if not sel or not self.model or len(self.model.submeshes) == 0:
            return
        target_idx = sel[0]
        sub = self.model.submeshes[0]
        res = self.sculpt_history.jump_to_step(
            target_idx, sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs
        )
        if res:
            if len(res) == 5:
                sub.vertices, sub.normals, self.sculpt_vertex_mask, prev_idx, prev_uv = res
                if prev_idx is not None:
                    sub.indices = prev_idx
                if prev_uv is not None:
                    sub.uvs = prev_uv
            elif len(res) == 3:
                sub.vertices, sub.normals, self.sculpt_vertex_mask = res
            else:
                sub.vertices, sub.normals = res
            self.base_vertices_cache = sub.vertices.copy()
            self.base_normals_cache = sub.normals.copy()
            self._update_topology_info()
            self._refresh_sculpt_history_list()
            self.needs_redraw = True

    def _update_topology_info(self):
        """Updates live topology and mesh HUD labels."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        num_v = len(sub.vertices)
        num_t = len(sub.indices) // 3 if sub.indices is not None else 0

        if hasattr(self, "lbl_topo_verts"):
            self.lbl_topo_verts.config(text=f"• Toplam Köşe (Vertices): {num_v:,}")
        if hasattr(self, "lbl_topo_tris"):
            self.lbl_topo_tris.config(text=f"• Toplam Üçgen (Triangles): {num_t:,}")
        if hasattr(self, "lbl_topo_multires"):
            lvl = self.multires_manager.current_level if hasattr(self, "multires_manager") else 0
            self.lbl_topo_multires.config(text=f"• Multires Seviyesi: LOD {lvl} ({'Temel' if lvl == 0 else f'Detay {lvl}'})")
        if hasattr(self, "lbl_topo_brush"):
            self.lbl_topo_brush.config(text=f"• Aktif Fırça: {self.sculpt_brush_type.title()}")
        if hasattr(self, "lbl_topo_lazy"):
            lz = "Açık" if self.sculpt_lazy_stabilize.get() else "Kapalı"
            self.lbl_topo_lazy.config(text=f"• LazyMouse Titreme Önleyici: {lz} ({int(self.sculpt_lazy_radius.get())}px)")

    # ==========================================================================
    # PRISMA 3D GEOMETRIC MODELING TAB & OPERATORS
    # ==========================================================================

    def _build_prisma_modeling_tab(self, parent):
        """Builds Prisma 3D style polygon modeling interface."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=(8, 4))

        tk.Label(
            hdr, text="📐 SuraMesh 3D Poligon Modelleme",
            font=("Segoe UI", 10, "bold"), fg="#4ec9b0", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        act_bar = tk.Frame(hdr, bg=self.bg_panel)
        act_bar.pack(side=tk.RIGHT)
        tk.Button(act_bar, text="↩️ Geri Al", bg="#2a2a2a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self.sculpt_undo).pack(side=tk.LEFT, padx=2)
        tk.Button(act_bar, text="↪️ Yinele", bg="#2a2a2a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self.sculpt_redo).pack(side=tk.LEFT, padx=2)

        # Scrollable container for prisma tools
        p_canvas = tk.Canvas(parent, bg=self.bg_panel, highlightthickness=0)
        p_scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=p_canvas.yview)
        p_body = tk.Frame(p_canvas, bg=self.bg_panel)
        p_body.bind("<Configure>", lambda e: p_canvas.configure(scrollregion=p_canvas.bbox("all")))
        p_canvas.create_window((0, 0), window=p_body, anchor="nw")
        p_canvas.configure(yscrollcommand=p_scroll.set)
        p_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0))
        p_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 1. SuraMesh 3D Seçim Modları (Selection Modes)
        sel_card = tk.LabelFrame(p_body, text=" 🎯 SuraMesh 3D Seçim Modu ", bg=self.bg_card, fg="#dcdcaa", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        sel_card.pack(fill=tk.X, padx=8, pady=(0, 6))

        sel_row = tk.Frame(sel_card, bg=self.bg_card)
        sel_row.pack(fill=tk.X)

        self.prisma_select_buttons = {}
        modes = [
            (SELECT_FACE, "🔷 Yüzey (Face)"),
            (SELECT_EDGE, "📏 Kenar (Edge)"),
            (SELECT_VERTEX, "🔵 Nokta (Vertex)"),
            (SELECT_OBJECT, "📦 Nesne (Object)")
        ]
        for sm, s_title in modes:
            btn = tk.Button(
                sel_row, text=s_title, bg=self.accent_blue if sm == self.prisma_state.select_mode else "#333333",
                fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=3,
                command=lambda m=sm: self.prisma_set_select_mode(m)
            )
            btn.pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
            self.prisma_select_buttons[sm] = btn

        sel_act_row = tk.Frame(sel_card, bg=self.bg_card)
        sel_act_row.pack(fill=tk.X, pady=(4, 0))
        tk.Button(sel_act_row, text="✨ Tümünü Seç", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=2, command=self.prisma_select_all).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(sel_act_row, text="🔄 Seçimi Ters Çevir", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=2, command=self.prisma_invert_selection).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(sel_act_row, text="🧼 Temizle", bg="#4a2020", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=2, command=self.prisma_clear_selection).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

        # 2. 3D Manipülatör Gizmosu (Transform Gizmo)
        gizmo_card = tk.LabelFrame(p_body, text=" 🏹 3D Manipülatör Gizmosu (Transform) ", bg=self.bg_card, fg="#569cd6", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        gizmo_card.pack(fill=tk.X, padx=8, pady=4)

        g_row = tk.Frame(gizmo_card, bg=self.bg_card)
        g_row.pack(fill=tk.X)

        self.prisma_gizmo_buttons = {}
        g_modes = [
            (GIZMO_TRANSLATE, "🏹 Taşı (Move)"),
            (GIZMO_ROTATE, "🔄 Döndür (Rotate)"),
            (GIZMO_SCALE, "📐 Ölçekle (Scale)")
        ]
        for gm, g_title in g_modes:
            btn = tk.Button(
                g_row, text=g_title, bg=self.accent_blue if gm == self.prisma_state.gizmo_mode else "#333333",
                fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=3,
                command=lambda m=gm: self.prisma_set_gizmo_mode(m)
            )
            btn.pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
            self.prisma_gizmo_buttons[gm] = btn

        # Quick Axis Nudge Controls (1-Tık Hassas Eksen Kaydırma)
        nudge_card = tk.Frame(gizmo_card, bg=self.bg_card)
        nudge_card.pack(fill=tk.X, pady=(6, 2))
        tk.Label(nudge_card, text="Hassas İlerleme (Adım):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(nudge_card, from_=0.05, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.prisma_nudge_step, bg=self.bg_card, fg="#569cd6", highlightthickness=0, length=140).pack(side=tk.RIGHT)

        nudge_btn_row = tk.Frame(gizmo_card, bg=self.bg_card)
        nudge_btn_row.pack(fill=tk.X, pady=(2, 0))
        tk.Button(nudge_btn_row, text="-X", bg="#8b0000", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("x", -1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(nudge_btn_row, text="+X", bg="#cc0000", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("x", 1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(nudge_btn_row, text="-Y", bg="#006400", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("y", -1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(nudge_btn_row, text="+Y", bg="#00aa00", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("y", 1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(nudge_btn_row, text="-Z", bg="#00008b", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("z", -1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(nudge_btn_row, text="+Z", bg="#0055ff", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2, command=lambda: self.prisma_nudge_selection("z", 1.0)).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        # 3. SuraMesh 3D Geometrik Modelleme Araçları (Mesh Operators)
        ops_card = tk.LabelFrame(p_body, text=" 🛠️ SuraMesh 3D Modelleme Araçları ", bg=self.bg_card, fg="#4ec9b0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        ops_card.pack(fill=tk.X, padx=8, pady=4)

        # Extrude Row
        ext_row = tk.Frame(ops_card, bg=self.bg_card)
        ext_row.pack(fill=tk.X, pady=2)
        tk.Button(ext_row, text="🚀 Yüzeyi Uzat (Extrude)", bg=self.accent_blue, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_extrude_faces).pack(side=tk.LEFT, padx=2)
        tk.Label(ext_row, text="Mesafe:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT, padx=(6, 2))
        tk.Scale(ext_row, from_=0.05, to=1.5, resolution=0.05, orient=tk.HORIZONTAL, variable=self.prisma_extrude_dist, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=120).pack(side=tk.RIGHT)

        # Inset Row
        ins_row = tk.Frame(ops_card, bg=self.bg_card)
        ins_row.pack(fill=tk.X, pady=2)
        tk.Button(ins_row, text="🔲 İç Yüzey Yap (Inset)", bg="#2e5b88", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_inset_faces).pack(side=tk.LEFT, padx=2)
        tk.Label(ins_row, text="Oran:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT, padx=(6, 2))
        tk.Scale(ins_row, from_=0.05, to=0.5, resolution=0.05, orient=tk.HORIZONTAL, variable=self.prisma_inset_scale, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=120).pack(side=tk.RIGHT)

        # Subdivide & Bevel Row
        sub_row = tk.Frame(ops_card, bg=self.bg_card)
        sub_row.pack(fill=tk.X, pady=2)
        tk.Button(sub_row, text="🪚 Seçiliyi Alt Böl (Subdivide)", bg="#3e3852", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_subdivide_faces).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(sub_row, text="🔄 Normalleri Ters Çevir", bg="#333333", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_flip_normals).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

        # Weld / Merge Row
        weld_row = tk.Frame(ops_card, bg=self.bg_card)
        weld_row.pack(fill=tk.X, pady=2)
        tk.Button(weld_row, text="🔗 Noktaları Kaynakla (Weld)", bg="#2c4f54", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_weld_vertices).pack(side=tk.LEFT, padx=2)
        tk.Label(weld_row, text="Eşik:", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT, padx=(6, 2))
        tk.Scale(weld_row, from_=0.01, to=0.3, resolution=0.01, orient=tk.HORIZONTAL, variable=self.prisma_weld_thresh, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=120).pack(side=tk.RIGHT)

        # Delete Button
        tk.Button(ops_card, text="🗑️ Seçili Geometriyi Sil (Delete Face/Vertex)", bg="#5a2020", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3, command=self.prisma_delete_selection).pack(fill=tk.X, padx=2, pady=4)

        # 4. Hızlı İlkel Şekil Ekleme
        add_card = tk.LabelFrame(p_body, text=" 📦 Hızlı Şekil Ekle & Başla ", bg=self.bg_card, fg="#ce9178", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        add_card.pack(fill=tk.X, padx=8, pady=(4, 12))

        ar_row = tk.Frame(add_card, bg=self.bg_card)
        ar_row.pack(fill=tk.X)
        tk.Button(ar_row, text="📦 Küp", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.create_primitive("cube")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(ar_row, text="🛢️ Silindir", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.create_primitive("cylinder")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(ar_row, text="🍩 Halka", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.create_primitive("torus")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        tk.Button(ar_row, text="🟩 Zemin", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.create_primitive("plane")).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)

    def prisma_set_select_mode(self, mode: str):
        self.prisma_state.select_mode = mode
        for m, btn in self.prisma_select_buttons.items():
            if m == mode:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            else:
                btn.config(bg="#333333", font=("Segoe UI", 8))
        self.set_active_tool("model_edit")
        self.needs_redraw = True

    def prisma_set_gizmo_mode(self, mode: str):
        self.prisma_state.gizmo_mode = mode
        for m, btn in self.prisma_gizmo_buttons.items():
            if m == mode:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            else:
                btn.config(bg="#333333", font=("Segoe UI", 8))
        self.set_active_tool("model_edit")
        self.needs_redraw = True

    def prisma_select_all(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if self.prisma_state.select_mode == SELECT_FACE:
            self.prisma_state.selected_faces = set(range(len(sub.indices) // 3))
        elif self.prisma_state.select_mode == SELECT_VERTEX:
            self.prisma_state.selected_verts = set(range(sub.vertex_count))
        self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
        self.set_active_tool("model_edit")
        self.needs_redraw = True

    def prisma_clear_selection(self):
        self.prisma_state.clear_selection()
        if self.model and len(self.model.submeshes) > 0:
            sub = self.model.submeshes[0]
            self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
        self.needs_redraw = True

    def prisma_invert_selection(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if self.prisma_state.select_mode == SELECT_FACE:
            all_faces = set(range(len(sub.indices) // 3))
            self.prisma_state.selected_faces = all_faces - self.prisma_state.selected_faces
        elif self.prisma_state.select_mode == SELECT_VERTEX:
            all_verts = set(range(sub.vertex_count))
            self.prisma_state.selected_verts = all_verts - self.prisma_state.selected_verts
        self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
        self.needs_redraw = True

    def _ensure_prisma_face_selection(self, sub) -> Set[int]:
        """Ensures at least one valid face is selected for modeling operations."""
        if self.prisma_state.selected_faces:
            return self.prisma_state.selected_faces

        # Convert vertex selection to faces if any
        if self.prisma_state.selected_verts:
            v_set = self.prisma_state.selected_verts
            num_tris = len(sub.indices) // 3
            for t in range(num_tris):
                i0 = int(sub.indices[t * 3])
                i1 = int(sub.indices[t * 3 + 1])
                i2 = int(sub.indices[t * 3 + 2])
                if i0 in v_set or i1 in v_set or i2 in v_set:
                    self.prisma_state.selected_faces.add(t)
            if self.prisma_state.selected_faces:
                return self.prisma_state.selected_faces

        # Convert edge selection to faces if any
        if self.prisma_state.selected_edges:
            num_tris = len(sub.indices) // 3
            for t in range(num_tris):
                i0 = int(sub.indices[t * 3])
                i1 = int(sub.indices[t * 3 + 1])
                i2 = int(sub.indices[t * 3 + 2])
                for ea, eb in [(i0, i1), (i1, i2), (i2, i0)]:
                    if (min(ea, eb), max(ea, eb)) in self.prisma_state.selected_edges:
                        self.prisma_state.selected_faces.add(t)
            if self.prisma_state.selected_faces:
                return self.prisma_state.selected_faces

        # Auto-pick the front-most facing face closest to screen center
        w = max(100, self.canvas_3d.winfo_width())
        h = max(100, self.canvas_3d.winfo_height())
        proj = self._project_points(sub.vertices, w, h)
        center_x, center_y = w * 0.5, h * 0.5
        best_t = 0
        best_d = 1e9
        num_tris = len(sub.indices) // 3
        for t in range(num_tris):
            p0 = proj[int(sub.indices[t * 3])]
            p1 = proj[int(sub.indices[t * 3 + 1])]
            p2 = proj[int(sub.indices[t * 3 + 2])]
            if p0[2] > 0.2 and p1[2] > 0.2 and p2[2] > 0.2:
                tx = (p0[0] + p1[0] + p2[0]) / 3.0
                ty = (p0[1] + p1[1] + p2[1]) / 3.0
                d = (tx - center_x) ** 2 + (ty - center_y) ** 2
                if d < best_d:
                    best_d = d
                    best_t = t
        self.prisma_state.selected_faces = {best_t}
        return self.prisma_state.selected_faces

    def prisma_extrude_faces(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self._ensure_prisma_face_selection(sub)
        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n, uv, idx, sel = extrude_selected_faces(
            sub.vertices, sub.normals, sub.uvs, sub.indices,
            self.prisma_state.selected_faces, distance=float(self.prisma_extrude_dist.get())
        )
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.prisma_state.selected_faces = sel
        self.prisma_state.update_gizmo_center(v, idx)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.model.calculate_bounds()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text=f"🚀 Extrude uygulandı: {len(sel)} yüzey uzatıldı. 3D Gizmo ile dilediğiniz yöne çekebilirsiniz!")
        self.needs_redraw = True

    def prisma_inset_faces(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self._ensure_prisma_face_selection(sub)
        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n, uv, idx, sel = inset_selected_faces(
            sub.vertices, sub.normals, sub.uvs, sub.indices,
            self.prisma_state.selected_faces, inset_scale=float(self.prisma_inset_scale.get())
        )
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.prisma_state.selected_faces = sel
        self.prisma_state.update_gizmo_center(v, idx)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.model.calculate_bounds()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text=f"🔲 Inset uygulandı: {len(sel)} iç yüzey oluşturuldu.")
        self.needs_redraw = True

    def prisma_subdivide_faces(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self._ensure_prisma_face_selection(sub)
        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n, uv, idx, sel = subdivide_selected_faces(
            sub.vertices, sub.normals, sub.uvs, sub.indices, self.prisma_state.selected_faces
        )
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.prisma_state.selected_faces = sel
        self.prisma_state.update_gizmo_center(v, idx)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.model.calculate_bounds()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text=f"🪚 Subdivide uygulandı: Seçili yüzeyler 4'er parçaya bölündü.")
        self.needs_redraw = True

    def prisma_delete_selection(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if not self.prisma_state.selected_faces and not self.prisma_state.selected_verts:
            return
        # If vertices selected, convert to faces
        if not self.prisma_state.selected_faces and self.prisma_state.selected_verts:
            v_set = self.prisma_state.selected_verts
            for t in range(len(sub.indices) // 3):
                if sub.indices[t * 3] in v_set or sub.indices[t * 3 + 1] in v_set or sub.indices[t * 3 + 2] in v_set:
                    self.prisma_state.selected_faces.add(t)

        if not self.prisma_state.selected_faces:
            return

        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n, uv, idx = delete_selected_faces(
            sub.vertices, sub.normals, sub.uvs, sub.indices, self.prisma_state.selected_faces
        )
        if len(v) == 0 or len(idx) == 0:
            return
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.prisma_state.clear_selection()
        self.prisma_state.update_gizmo_center(v, idx)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.model.calculate_bounds()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text="🗑️ Seçili geometri başarıyla silindi.")
        self.needs_redraw = True

    def prisma_weld_vertices(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n, uv, idx = merge_vertices_by_distance(
            sub.vertices, sub.normals, sub.uvs, sub.indices, threshold=float(self.prisma_weld_thresh.get())
        )
        sub.vertices = v
        sub.normals = n
        sub.uvs = uv
        sub.indices = idx
        self.prisma_state.clear_selection()
        self.prisma_state.update_gizmo_center(v, idx)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.model.calculate_bounds()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text="🔗 Yakın noktalar tek noktada birleştirildi (Weld).")
        self.needs_redraw = True

    def prisma_flip_normals(self):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        if not self.prisma_state.selected_faces:
            self.prisma_state.selected_faces = set(range(len(sub.indices) // 3))
        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        sub.indices = flip_selected_normals(sub.indices, self.prisma_state.selected_faces)
        sub.normals = sub._calculate_normals(sub.vertices, sub.indices)
        self.base_normals_cache = sub.normals.copy()
        self.set_active_tool("model_edit")
        self.lbl_hud.config(text="🔄 Seçili yüzeylerin normalleri ters çevrildi.")
        self.needs_redraw = True

    def prisma_nudge_selection(self, axis: str, sign: float):
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        step = float(self.prisma_nudge_step.get()) * sign
        delta_t = np.zeros(3, dtype=np.float32)
        if axis == "x":
            delta_t[0] = step
        elif axis == "y":
            delta_t[1] = step
        elif axis == "z":
            delta_t[2] = step

        self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
        v, n = transform_selected_geometry(
            sub.vertices, sub.normals, sub.indices, self.prisma_state,
            delta_translate=delta_t, delta_rotate_euler=np.zeros(3), delta_scale=np.ones(3)
        )
        sub.vertices = v
        sub.normals = n
        self.prisma_state.update_gizmo_center(v, sub.indices)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.needs_redraw = True

    def _hit_test_prisma_gizmo(self, screen_x: int, screen_y: int) -> Optional[str]:
        """Checks if screen click hits any RGB transform arrow (shaft or tip) or center of the 3D gizmo."""
        if not self.model or len(self.model.submeshes) == 0:
            return None
        w = self.canvas_3d.winfo_width()
        h = self.canvas_3d.winfo_height()
        if w < 10 or h < 10:
            w = 680
            h = 600

        c = self.prisma_state.gizmo_center
        gizmo_len = 1.0  # Prominent 3D gizmo axis reach
        gizmo_pts = np.array([
            c,
            c + np.array([gizmo_len, 0.0, 0.0], dtype=np.float32),  # X (Red)
            c + np.array([0.0, gizmo_len, 0.0], dtype=np.float32),  # Y (Green)
            c + np.array([0.0, 0.0, gizmo_len], dtype=np.float32),  # Z (Blue)
        ], dtype=np.float32)

        proj = self._project_points(gizmo_pts, w, h)
        if proj[0, 2] < 0.2:
            return None

        p = np.array([float(screen_x), float(screen_y)], dtype=np.float32)
        c_2d = proj[0, :2]

        # Center hit test (uniform move/scale)
        if float(np.linalg.norm(p - c_2d)) <= 16.0:
            return "all"

        def dist_to_segment(pt: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
            ab = b - a
            l2 = float(np.dot(ab, ab))
            if l2 < 1e-4:
                return float(np.linalg.norm(pt - a))
            t = max(0.0, min(1.0, float(np.dot(pt - a, ab)) / l2))
            proj_pt = a + t * ab
            return float(np.linalg.norm(pt - proj_pt))

        d_x = dist_to_segment(p, c_2d, proj[1, :2])
        d_y = dist_to_segment(p, c_2d, proj[2, :2])
        d_z = dist_to_segment(p, c_2d, proj[3, :2])

        min_d = min(d_x, d_y, d_z)
        if min_d <= 20.0:
            if min_d == d_x:
                return "x"
            elif min_d == d_y:
                return "y"
            else:
                return "z"
        return None

    def _drag_prisma_gizmo(self, dx: int, dy: int):
        """Transforms selected geometry along active 3D gizmo axis using screen mouse projection."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]

        axis = self.prisma_state.active_axis
        mode = self.prisma_state.gizmo_mode

        w = max(10, self.canvas_3d.winfo_width())
        h = max(10, self.canvas_3d.winfo_height())

        c_3d = self.prisma_state.gizmo_center
        gizmo_pts = np.array([
            c_3d,
            c_3d + np.array([1.0, 0.0, 0.0], dtype=np.float32),  # X
            c_3d + np.array([0.0, 1.0, 0.0], dtype=np.float32),  # Y
            c_3d + np.array([0.0, 0.0, 1.0], dtype=np.float32),  # Z
        ], dtype=np.float32)
        proj_g = self._project_points(gizmo_pts, w, h)

        delta_t = np.zeros(3, dtype=np.float32)
        delta_r = np.zeros(3, dtype=np.float32)
        delta_s = np.ones(3, dtype=np.float32)

        cam_right = np.array([math.cos(self.yaw), 0.0, -math.sin(self.yaw)], dtype=np.float32)
        cam_up = np.array([-math.sin(self.yaw) * math.sin(self.pitch), math.cos(self.pitch), -math.cos(self.yaw) * math.sin(self.pitch)], dtype=np.float32)
        scale_rate = max(0.003, self.cam_dist * 0.0018)

        if mode == GIZMO_TRANSLATE:
            if axis == "all":
                delta_t = (dx * scale_rate) * cam_right - (dy * scale_rate) * cam_up
            else:
                axis_idx = 1 if axis == "x" else (2 if axis == "y" else 3)
                dir_2d = proj_g[axis_idx, :2] - proj_g[0, :2]
                len_2d = float(np.linalg.norm(dir_2d))
                if len_2d > 1e-3:
                    u_2d = dir_2d / len_2d
                    drag_amt = float(dx * u_2d[0] + dy * u_2d[1])
                    world_step = drag_amt * scale_rate
                    if axis == "x":
                        delta_t[0] = world_step
                    elif axis == "y":
                        delta_t[1] = world_step
                    elif axis == "z":
                        delta_t[2] = world_step

        elif mode == GIZMO_SCALE:
            if axis == "all":
                sf = max(0.01, 1.0 + (dx - dy) * 0.01)
                delta_s = np.array([sf, sf, sf], dtype=np.float32)
            else:
                axis_idx = 1 if axis == "x" else (2 if axis == "y" else 3)
                dir_2d = proj_g[axis_idx, :2] - proj_g[0, :2]
                len_2d = float(np.linalg.norm(dir_2d))
                drag_amt = float(dx - dy) if len_2d < 1e-3 else float(dx * (dir_2d[0] / len_2d) + dy * (dir_2d[1] / len_2d))
                sf = max(0.01, 1.0 + drag_amt * 0.01)
                if axis == "x":
                    delta_s[0] = sf
                elif axis == "y":
                    delta_s[1] = sf
                elif axis == "z":
                    delta_s[2] = sf

        elif mode == GIZMO_ROTATE:
            angle = (dx + dy) * 0.02
            if axis == "x":
                delta_r[0] = angle
            elif axis == "y":
                delta_r[1] = angle
            elif axis == "z":
                delta_r[2] = angle
            elif axis == "all":
                delta_r[1] = angle

        v, n = transform_selected_geometry(
            sub.vertices, sub.normals, sub.indices, self.prisma_state,
            delta_translate=delta_t, delta_rotate_euler=delta_r, delta_scale=delta_s
        )
        sub.vertices = v
        sub.normals = n
        self.prisma_state.update_gizmo_center(v, sub.indices)
        self.base_vertices_cache = v.copy()
        self.base_normals_cache = n.copy()
        self.needs_redraw = True

    def _pick_prisma_element(self, screen_x: int, screen_y: int, toggle: bool = False, clear_on_miss: bool = False) -> bool:
        """Ray-picks a triangle face, edge, vertex, or object in screen space. Returns True if hit."""
        if not self.model or len(self.model.submeshes) == 0:
            return False
        sub = self.model.submeshes[0]
        w = self.canvas_3d.winfo_width()
        h = self.canvas_3d.winfo_height()
        if w < 10 or h < 10:
            w = 680
            h = 600
        if sub.vertex_count == 0:
            return False

        proj = self._project_points(sub.vertices, w, h)

        if self.prisma_state.select_mode == SELECT_VERTEX:
            dx = proj[:, 0] - screen_x
            dy = proj[:, 1] - screen_y
            dists = dx * dx + dy * dy
            closest_idx = int(np.argmin(dists))
            if dists[closest_idx] <= 576:  # within 24px
                if toggle:
                    if closest_idx in self.prisma_state.selected_verts:
                        self.prisma_state.selected_verts.remove(closest_idx)
                    else:
                        self.prisma_state.selected_verts.add(closest_idx)
                else:
                    self.prisma_state.selected_verts = {closest_idx}
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
                return True
            elif clear_on_miss and not toggle:
                self.prisma_state.clear_selection()
            return False

        elif self.prisma_state.select_mode == SELECT_EDGE:
            num_tris = len(sub.indices) // 3
            best_edge = None
            best_d = 18.0
            p_click = np.array([float(screen_x), float(screen_y)], dtype=np.float32)

            def seg_dist(p, a, b):
                ab = b - a
                l2 = float(np.dot(ab, ab))
                if l2 < 1e-4:
                    return float(np.linalg.norm(p - a))
                t = max(0.0, min(1.0, float(np.dot(p - a, ab)) / l2))
                return float(np.linalg.norm(p - (a + t * ab)))

            for t in range(num_tris):
                i0 = int(sub.indices[t * 3])
                i1 = int(sub.indices[t * 3 + 1])
                i2 = int(sub.indices[t * 3 + 2])
                for ea, eb in [(i0, i1), (i1, i2), (i2, i0)]:
                    if proj[ea, 2] > 0.2 and proj[eb, 2] > 0.2:
                        d = seg_dist(p_click, proj[ea, :2], proj[eb, :2])
                        if d < best_d:
                            best_d = d
                            best_edge = (min(ea, eb), max(ea, eb))

            if best_edge is not None:
                if toggle:
                    if best_edge in self.prisma_state.selected_edges:
                        self.prisma_state.selected_edges.remove(best_edge)
                    else:
                        self.prisma_state.selected_edges.add(best_edge)
                else:
                    self.prisma_state.selected_edges = {best_edge}
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
                return True
            elif clear_on_miss and not toggle:
                self.prisma_state.clear_selection()
            return False

        elif self.prisma_state.select_mode in (SELECT_FACE, SELECT_OBJECT):
            num_tris = len(sub.indices) // 3
            best_tri = None
            best_depth = 999999.0

            for t in range(num_tris):
                i0 = int(sub.indices[t * 3])
                i1 = int(sub.indices[t * 3 + 1])
                i2 = int(sub.indices[t * 3 + 2])
                p0, p1, p2 = proj[i0], proj[i1], proj[i2]
                if p0[2] < 0.2 or p1[2] < 0.2 or p2[2] < 0.2:
                    continue

                avg_depth = float((p0[2] + p1[2] + p2[2]) / 3.0)
                if avg_depth >= best_depth:
                    continue

                d1 = (screen_x - p1[0]) * (p0[1] - p1[1]) - (p0[0] - p1[0]) * (screen_y - p1[1])
                d2 = (screen_x - p2[0]) * (p1[1] - p2[1]) - (p1[0] - p2[0]) * (screen_y - p2[1])
                d3 = (screen_x - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (screen_y - p0[1])
                has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
                has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
                if not (has_neg and has_pos):
                    best_tri = t
                    best_depth = avg_depth

            if best_tri is not None:
                if self.prisma_state.select_mode == SELECT_OBJECT:
                    self.prisma_state.selected_faces = set(range(num_tris))
                else:
                    if toggle:
                        if best_tri in self.prisma_state.selected_faces:
                            self.prisma_state.selected_faces.remove(best_tri)
                        else:
                            self.prisma_state.selected_faces.add(best_tri)
                    else:
                        self.prisma_state.selected_faces = {best_tri}
                self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
                return True
            elif clear_on_miss and not toggle:
                self.prisma_state.clear_selection()
            return False

    # ==========================================================================
    # SUBSTANCE 3D TEXTURE PAINTING TAB
    # ==========================================================================

    def _build_texture_paint_tab(self, parent):
        """Builds Substance 3D Painter-style multi-layer texture painting studio interface."""
        canvas_scroll = tk.Canvas(parent, bg=self.bg_panel, highlightthickness=0)
        v_scroll = ttk.Scrollbar(parent, orient="vertical", command=canvas_scroll.yview)
        scroll_content = tk.Frame(canvas_scroll, bg=self.bg_panel)

        scroll_content.bind(
            "<Configure>",
            lambda e: canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all"))
        )
        canvas_scroll.create_window((0, 0), window=scroll_content, anchor="nw")
        canvas_scroll.configure(yscrollcommand=v_scroll.set)

        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        canvas_scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 0. HEADER & PBR ACTIONS
        hdr = tk.Frame(scroll_content, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=(6, 4))

        tk.Label(
            hdr, text="🎨 SuraPaint 3D PBR Doku Boyama",
            font=("Segoe UI", 10, "bold"), fg="#ce9178", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        btn_export_pbr = tk.Button(
            hdr, text="💾 1-Tık PBR Kaydet", bg=self.accent_green, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3,
            command=self.export_pbr_textures
        )
        btn_export_pbr.pack(side=tk.RIGHT)

        btn_import_tex = tk.Button(
            hdr, text="📂 Doku Yükle", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3,
            command=self._import_paint_texture
        )
        btn_import_tex.pack(side=tk.RIGHT, padx=4)

        # 1. ARAÇLAR VE FIRÇA HAZIR AYARLARI (TOOLS & PRESETS)
        tools_card = tk.LabelFrame(scroll_content, text=" 🖌️ Boyama Araçları & Hazır Ayarlar ", bg=self.bg_card, fg="#dcdcaa", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        tools_card.pack(fill=tk.X, padx=10, pady=4)

        t_row = tk.Frame(tools_card, bg=self.bg_card)
        t_row.pack(fill=tk.X, pady=2)

        self.paint_tool_buttons = {}
        tool_defs = [
            (TOOL_BRUSH, "🖌️ Fırça"),
            (TOOL_ERASER, "🧹 Silgi"),
            (TOOL_SMUDGE, "💨 Yayma"),
            (TOOL_CLONE, "🎯 Klon"),
            (TOOL_BUCKET_FILL, "🪣 Kova"),
            (TOOL_EYEDROPPER, "💧 Damlalık")
        ]
        for t_id, t_lbl in tool_defs:
            btn = tk.Button(
                t_row, text=t_lbl, bg=self.accent_blue if t_id == TOOL_BRUSH else "#333333",
                fg="white", font=("Segoe UI", 8, "bold" if t_id == TOOL_BRUSH else "normal"),
                relief=tk.FLAT, padx=4, pady=3,
                command=lambda tid=t_id: self._set_paint_tool(tid)
            )
            btn.pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
            self.paint_tool_buttons[t_id] = btn

        preset_row = tk.Frame(tools_card, bg=self.bg_card)
        preset_row.pack(fill=tk.X, pady=(6, 2))
        tk.Label(preset_row, text="Hazır Ayar (Preset):", bg=self.bg_card, fg=self.fg_sub, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self.combo_presets = ttk.Combobox(
            preset_row,
            values=[PRESET_SOFT_ROUND, PRESET_HARD_ROUND, PRESET_AIRBRUSH, PRESET_CHALK, PRESET_INK, PRESET_GRUNGE],
            textvariable=self.paint_brush_preset,
            state="readonly", width=18
        )
        self.combo_presets.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))
        self.combo_presets.bind("<<ComboboxSelected>>", self._on_paint_preset_change)

        # 2. FIRÇA DİNAMİKLERİ (BRUSH DYNAMICS)
        dyn_card = tk.LabelFrame(scroll_content, text=" ⚙️ Fırça Dinamikleri ", bg=self.bg_card, fg="#4ec9b0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        dyn_card.pack(fill=tk.X, padx=10, pady=4)

        # Boyut (Size)
        sz_row = tk.Frame(dyn_card, bg=self.bg_card)
        sz_row.pack(fill=tk.X, pady=1)
        tk.Label(sz_row, text="Boyut (px):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(sz_row, from_=2, to=256, orient=tk.HORIZONTAL, variable=self.paint_brush_size, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=200).pack(side=tk.RIGHT)

        # Sertlik (Hardness)
        hd_row = tk.Frame(dyn_card, bg=self.bg_card)
        hd_row.pack(fill=tk.X, pady=1)
        tk.Label(hd_row, text="Sertlik (Hardness):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(hd_row, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_brush_hardness, bg=self.bg_card, fg="#ce9178", highlightthickness=0, length=200).pack(side=tk.RIGHT)

        # Opaklık (Opacity)
        op_row = tk.Frame(dyn_card, bg=self.bg_card)
        op_row.pack(fill=tk.X, pady=1)
        tk.Label(op_row, text="Opaklık (Opacity):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(op_row, from_=0.05, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_brush_opacity, bg=self.bg_card, fg="#dcdcaa", highlightthickness=0, length=200).pack(side=tk.RIGHT)

        # Akış (Flow)
        fl_row = tk.Frame(dyn_card, bg=self.bg_card)
        fl_row.pack(fill=tk.X, pady=1)
        tk.Label(fl_row, text="Akış (Flow):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(fl_row, from_=0.05, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_brush_flow, bg=self.bg_card, fg="#569cd6", highlightthickness=0, length=200).pack(side=tk.RIGHT)

        # Boşluk / Aralık (Spacing)
        sp_row = tk.Frame(dyn_card, bg=self.bg_card)
        sp_row.pack(fill=tk.X, pady=1)
        tk.Label(sp_row, text="Aralık (Spacing):", font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        tk.Scale(sp_row, from_=0.05, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_brush_spacing, bg=self.bg_card, fg="#b5cea8", highlightthickness=0, length=200).pack(side=tk.RIGHT)

        # 3. PBR MALZEME KANALLARI (MATERIAL CHANNELS)
        chan_card = tk.LabelFrame(scroll_content, text=" 🧪 PBR Malzeme Kanalları ", bg=self.bg_card, fg="#c586c0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        chan_card.pack(fill=tk.X, padx=10, pady=4)

        # Base Color Row
        bc_row = tk.Frame(chan_card, bg=self.bg_card)
        bc_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(bc_row, text="Temel Renk (Base Color):", variable=self.paint_chan_albedo, bg=self.bg_card, fg="white", selectcolor="#202020", font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        self.lbl_paint_color_box = tk.Label(bc_row, text="      ", bg=self.paint_color_hex, relief=tk.SOLID, bd=1)
        self.lbl_paint_color_box.pack(side=tk.LEFT, padx=6)
        tk.Button(bc_row, text="🎨 Renk Seç...", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=1, command=self._pick_paint_color).pack(side=tk.LEFT, padx=2)

        # Roughness Row
        ro_row = tk.Frame(chan_card, bg=self.bg_card)
        ro_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(ro_row, text="Pürüzlülük (Roughness):", variable=self.paint_chan_rough, bg=self.bg_card, fg=self.fg_sub, selectcolor="#202020", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Scale(ro_row, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_roughness_val, bg=self.bg_card, fg="#ce9178", highlightthickness=0, length=170).pack(side=tk.RIGHT)

        # Metallic Row
        me_row = tk.Frame(chan_card, bg=self.bg_card)
        me_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(me_row, text="Metaliklik (Metallic):", variable=self.paint_chan_metal, bg=self.bg_card, fg=self.fg_sub, selectcolor="#202020", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Scale(me_row, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_metallic_val, bg=self.bg_card, fg="#4fc1ff", highlightthickness=0, length=170).pack(side=tk.RIGHT)

        # Height Row
        ht_row = tk.Frame(chan_card, bg=self.bg_card)
        ht_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(ht_row, text="Yükseklik / Bump (Height):", variable=self.paint_chan_height, bg=self.bg_card, fg=self.fg_sub, selectcolor="#202020", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Scale(ht_row, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_height_val, bg=self.bg_card, fg="#dcdcaa", highlightthickness=0, length=170).pack(side=tk.RIGHT)

        # Emissive & Normal Row
        em_row = tk.Frame(chan_card, bg=self.bg_card)
        em_row.pack(fill=tk.X, pady=2)
        tk.Checkbutton(em_row, text="Normal Haritası", variable=self.paint_chan_norm, bg=self.bg_card, fg=self.fg_sub, selectcolor="#202020", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Checkbutton(em_row, text="Işıma (Emissive)", variable=self.paint_chan_emiss, bg=self.bg_card, fg=self.fg_sub, selectcolor="#202020", font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=6)
        self.lbl_emiss_box = tk.Label(em_row, text="   ", bg=self.paint_emissive_hex, relief=tk.SOLID, bd=1)
        self.lbl_emiss_box.pack(side=tk.LEFT, padx=2)
        tk.Button(em_row, text="✨", bg="#3a3a3a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=1, command=self._pick_emissive_color).pack(side=tk.LEFT)

        # 4. KATMAN YIĞINI (LAYER STACK)
        layer_card = tk.LabelFrame(scroll_content, text=" 📑 Katman Yığını (Layer Stack) ", bg=self.bg_card, fg="#4ec9b0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        layer_card.pack(fill=tk.X, padx=10, pady=4)

        # Layers Treeview
        self.tree_layers = ttk.Treeview(layer_card, columns=("blend", "opacity", "mask", "visible"), selectmode="browse", height=5)
        self.tree_layers.heading("#0", text="Katman Adı")
        self.tree_layers.heading("blend", text="Karışım")
        self.tree_layers.heading("opacity", text="Opaklık")
        self.tree_layers.heading("mask", text="Maske")
        self.tree_layers.heading("visible", text="Göz")
        self.tree_layers.column("#0", width=130)
        self.tree_layers.column("blend", width=70)
        self.tree_layers.column("opacity", width=50)
        self.tree_layers.column("mask", width=45)
        self.tree_layers.column("visible", width=35)
        self.tree_layers.pack(fill=tk.BOTH, expand=True, pady=2)
        self.tree_layers.bind("<<TreeviewSelect>>", self._on_paint_layer_select)

        # Layer Stack Action Buttons Row 1
        l_btn_row1 = tk.Frame(layer_card, bg=self.bg_card)
        l_btn_row1.pack(fill=tk.X, pady=2)
        tk.Button(l_btn_row1, text="➕ Ekle", bg=self.accent_blue, fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=5, pady=2, command=self._add_paint_layer).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(l_btn_row1, text="📋 Çoğalt", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=5, pady=2, command=self._duplicate_paint_layer).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(l_btn_row1, text="⬇️ Birleştir", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=5, pady=2, command=self._merge_down_paint_layer).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(l_btn_row1, text="🗑️ Sil", bg="#4a2020", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=5, pady=2, command=self._remove_paint_layer).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        # Layer Stack Action Buttons Row 2
        l_btn_row2 = tk.Frame(layer_card, bg=self.bg_card)
        l_btn_row2.pack(fill=tk.X, pady=2)
        self.btn_layer_mask = tk.Button(l_btn_row2, text="🎭 Maske Ekle", bg="#264f78", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self._toggle_layer_mask)
        self.btn_layer_mask.pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(l_btn_row2, text="👁️ Görünür", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self._toggle_layer_visibility).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        tk.Button(l_btn_row2, text="✏️ Yeniden Adlandır", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=4, pady=2, command=self._rename_paint_layer).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        self.btn_paint_target = tk.Button(l_btn_row2, text="🎯 Hedef: Doku", bg="#3a3a3a", fg="#4ec9b0", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=4, pady=2, command=self._toggle_paint_target)
        self.btn_paint_target.pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        # Blending & Opacity Row
        l_prop_row = tk.Frame(layer_card, bg=self.bg_card)
        l_prop_row.pack(fill=tk.X, pady=(4, 2))
        tk.Label(l_prop_row, text="Karışım:", bg=self.bg_card, fg=self.fg_sub, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(2, 2))
        self.combo_blend = ttk.Combobox(
            l_prop_row,
            values=[BLEND_NORMAL, BLEND_MULTIPLY, BLEND_SCREEN, BLEND_ADD, BLEND_OVERLAY, BLEND_DARKEN, BLEND_LIGHTEN, BLEND_COLOR_DODGE],
            state="readonly", width=10
        )
        self.combo_blend.set(BLEND_NORMAL)
        self.combo_blend.bind("<<ComboboxSelected>>", self._on_paint_blend_change)
        self.combo_blend.pack(side=tk.LEFT, padx=2)

        tk.Label(l_prop_row, text="Opaklık:", bg=self.bg_card, fg=self.fg_sub, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(6, 2))
        self.scale_layer_opacity = tk.Scale(l_prop_row, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, variable=self.paint_layer_opacity, bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, length=120, command=self._on_layer_opacity_change)
        self.scale_layer_opacity.pack(side=tk.RIGHT, fill=tk.X, expand=True)

        # 5. 2D DOKU VE UV HARİTASI İNCELEYİCİSİ (2D TEXTURE & UV VIEW)
        uv_card = tk.LabelFrame(scroll_content, text=" 🗺️ 2D Doku & UV Haritası ", bg=self.bg_card, fg="#569cd6", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        uv_card.pack(fill=tk.X, padx=10, pady=4)

        uv_ctrl_row = tk.Frame(uv_card, bg=self.bg_card)
        uv_ctrl_row.pack(fill=tk.X, pady=2)

        tk.Checkbutton(uv_ctrl_row, text="UV Tel Kafes", variable=self.paint_show_uv_wireframe, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818", font=("Segoe UI", 7), command=self._refresh_uv_canvas).pack(side=tk.LEFT)
        tk.Button(uv_ctrl_row, text="🌊 Seam Genişlet", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=5, pady=1, command=self._apply_paint_seam_dilation).pack(side=tk.LEFT, padx=2)
        tk.Button(uv_ctrl_row, text="🖼️ Yenile", bg="#333333", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=5, pady=1, command=self._refresh_uv_canvas).pack(side=tk.LEFT, padx=2)
        tk.Button(uv_ctrl_row, text="🗺️ Alt UV Aç", bg=self.accent_blue, fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=lambda: self.toggle_bottom_uv_dock(force_show=True)).pack(side=tk.RIGHT)

        # 2D UV Canvas in tab
        self.canvas_uv_tab = tk.Canvas(uv_card, bg="#0d0d0f", height=180, highlightthickness=1, highlightbackground="#2d2d30")
        self.canvas_uv_tab.pack(fill=tk.X, expand=True, pady=4)
        self.canvas_uv_tab.bind("<Button-1>", self._on_uv_canvas_mouse_down)
        self.canvas_uv_tab.bind("<B1-Motion>", self._on_uv_canvas_mouse_drag)
        self.canvas_uv_tab.bind("<ButtonRelease-1>", self._on_uv_canvas_mouse_up)

        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()

    def _set_paint_tool(self, tool_name: str):
        """Sets active painting tool (Brush, Eraser, Smudge, Clone, Bucket, Eyedropper)."""
        self.paint_tool = tool_name
        self.painter_engine.tool = tool_name
        self.set_active_tool("paint")
        for tid, btn in self.paint_tool_buttons.items():
            if tid == tool_name:
                btn.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            else:
                btn.config(bg="#333333", font=("Segoe UI", 8))

    def _on_paint_preset_change(self, event=None):
        preset = self.combo_presets.get()
        self.painter_engine.set_brush_preset(preset)
        self.paint_brush_size.set(int(self.painter_engine.brush_size))
        self.paint_brush_hardness.set(float(self.painter_engine.brush_hardness))
        self.paint_brush_opacity.set(float(self.painter_engine.brush_opacity))
        self.paint_brush_flow.set(float(self.painter_engine.brush_flow))
        self.paint_brush_spacing.set(float(self.painter_engine.brush_spacing))

    def _on_paint_res_change(self, event=None):
        res_str = self.paint_tex_res_var.get()
        try:
            w, h = [int(p) for p in res_str.split("x")]
            self.painter_engine.set_resolution(w, h)
            self._refresh_uv_canvas()
            self.needs_redraw = True
        except Exception as e:
            print(f"[ModelEditor] Resolution change error: {e}")

    def _refresh_paint_layers_list(self):
        """Refreshes layer stack treeview with current layers, visibility, masks, and opacities."""
        if not hasattr(self, "tree_layers") or not self.tree_layers:
            return
        for item in self.tree_layers.get_children():
            self.tree_layers.delete(item)
        for i, layer in enumerate(self.painter_engine.layers):
            mask_status = "🎭 Var" if layer.mask is not None else "-"
            vis_status = "👁️" if layer.visible else "❌"
            self.tree_layers.insert(
                "", "end", iid=str(i), text=layer.name,
                values=(layer.blend_mode, f"{int(layer.opacity * 100)}%", mask_status, vis_status)
            )
        if self.painter_engine.layers:
            idx = min(self.painter_engine.active_layer_idx, len(self.painter_engine.layers) - 1)
            self.tree_layers.selection_set(str(idx))
            active_l = self.painter_engine.active_layer
            if hasattr(self, "btn_layer_mask"):
                self.btn_layer_mask.config(text="🎭 Maske Kaldır" if active_l.mask is not None else "🎭 Maske Ekle")

    def _add_paint_layer(self):
        self.painter_engine.add_layer()
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _remove_paint_layer(self):
        idx = self.painter_engine.active_layer_idx
        if self.painter_engine.remove_layer(idx):
            self._refresh_paint_layers_list()
            self._refresh_uv_canvas()
            self.needs_redraw = True

    def _duplicate_paint_layer(self):
        self.painter_engine.duplicate_layer()
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _merge_down_paint_layer(self):
        self.painter_engine.merge_down()
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _toggle_layer_mask(self):
        layer = self.painter_engine.active_layer
        if layer.mask is not None:
            self.painter_engine.remove_layer_mask(apply_mask=True)
        else:
            self.painter_engine.add_layer_mask()
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _toggle_layer_visibility(self):
        idx = self.painter_engine.active_layer_idx
        self.painter_engine.toggle_layer_visibility(idx)
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _rename_paint_layer(self):
        layer = self.painter_engine.active_layer
        new_name = simpledialog.askstring("Katmanı Yeniden Adlandır", "Yeni katman adı:", initialvalue=layer.name, parent=self.win)
        if new_name and new_name.strip():
            self.painter_engine.rename_layer(self.painter_engine.active_layer_idx, new_name.strip())
            self._refresh_paint_layers_list()

    def _toggle_paint_target(self):
        curr = self.paint_target_mode.get()
        if curr == "color":
            self.paint_target_mode.set("mask")
            self.painter_engine.paint_target_mask = True
            self.btn_paint_target.config(text="🎯 Hedef: Maske", fg="#e5c07b")
        else:
            self.paint_target_mode.set("color")
            self.painter_engine.paint_target_mask = False
            self.btn_paint_target.config(text="🎯 Hedef: Doku", fg="#4ec9b0")

    def _on_paint_layer_select(self, event=None):
        sel = self.tree_layers.selection()
        if sel:
            idx = int(sel[0])
            self.painter_engine.active_layer_idx = idx
            layer = self.painter_engine.active_layer
            self.combo_blend.set(layer.blend_mode)
            self.paint_layer_opacity.set(layer.opacity)
            if hasattr(self, "btn_layer_mask"):
                self.btn_layer_mask.config(text="🎭 Maske Kaldır" if layer.mask is not None else "🎭 Maske Ekle")

    def _on_paint_blend_change(self, event=None):
        mode = self.combo_blend.get()
        self.painter_engine.active_layer.blend_mode = mode
        self.painter_engine._needs_recomposite = True
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _on_layer_opacity_change(self, val=None):
        op = float(self.paint_layer_opacity.get())
        self.painter_engine.active_layer.opacity = op
        self.painter_engine._needs_recomposite = True
        self._refresh_paint_layers_list()
        self._refresh_uv_canvas()
        self.needs_redraw = True

    def _pick_paint_color(self):
        col = colorchooser.askcolor(color=self.paint_color_hex, title="Fırça Rengi Seç", parent=self.win)
        if col and col[1]:
            self.paint_color_hex = col[1]
            r, g, b = col[0]
            self.paint_color_rgba = (int(r), int(g), int(b), 255)
            self.painter_engine.color = self.paint_color_rgba
            self.lbl_paint_color_box.config(bg=self.paint_color_hex)

    def _pick_emissive_color(self):
        col = colorchooser.askcolor(color=self.paint_emissive_hex, title="Işıma (Emissive) Rengi Seç", parent=self.win)
        if col and col[1]:
            self.paint_emissive_hex = col[1]
            r, g, b = col[0]
            self.painter_engine.emission_col = (int(r), int(g), int(b), 255)
            self.lbl_emiss_box.config(bg=self.paint_emissive_hex)

    def _apply_paint_seam_dilation(self):
        self.painter_engine.apply_seam_dilation(padding_px=4)
        self._refresh_uv_canvas()
        self.needs_redraw = True
        self._show_info("UV Seam Genişletildi", "UV sınırlarının dışına renk taşması (dilation) başarıyla uygulandı!")

    def _import_paint_texture(self):
        path = filedialog.askopenfilename(
            title="Doku İçe Aktar",
            filetypes=[("Görüntü Dosyaları", "*.png *.tga *.jpg *.jpeg *.bmp"), ("Tüm Dosyalar", "*.*")],
            parent=self.win
        )
        if path:
            if self.painter_engine.import_texture_to_layer(path, channel="albedo"):
                self._refresh_paint_layers_list()
                self._refresh_uv_canvas()
                self.needs_redraw = True
                self._show_info("Doku İçe Aktarıldı", f"Doku başarıyla yüklendi:\n{os.path.basename(path)}")

    def export_pbr_textures(self):
        """Exports full set of PBR texture maps (Albedo, Normal, Roughness, Metallic, Height, Emissive) in PNG and TGA."""
        target_dir = filedialog.askdirectory(title="PBR Dokularının Kaydedileceği Klasör", parent=self.win)
        if target_dir:
            base_name = self.model_instance_id.get().strip() or "character"
            results_png = self.painter_engine.export_pbr_maps(target_dir, base_name, format_ext="PNG")
            results_tga = self.painter_engine.export_pbr_maps(target_dir, base_name, format_ext="TGA")
            if "albedo" in results_png and self.model and len(self.model.submeshes) > 0:
                self.model.submeshes[0].material.set_texture("diffuse", results_png["albedo"])
            self._show_info(
                "PBR Doku Başarılı",
                f"PBR Haritaları hem PNG hem TGA olarak başarıyla dışa aktarıldı:\n"
                + "\n".join(f"• {k.upper()}: {os.path.basename(v)}" for k, v in results_png.items())
            )
            self.needs_redraw = True

    def _refresh_uv_canvas(self):
        """Draws current texture composite with optional UV wireframe overlay on all active 2D UV canvases."""
        canvases = []
        if hasattr(self, "canvas_uv_tab") and self.canvas_uv_tab:
            canvases.append((self.canvas_uv_tab, "tab"))
        if hasattr(self, "canvas_uv") and self.canvas_uv and self.bottom_uv_dock_visible:
            canvases.append((self.canvas_uv, "dock"))

        if not canvases:
            return

        sub = self.model.submeshes[0] if (self.model and len(self.model.submeshes) > 0) else None
        show_wire = getattr(self, "paint_show_uv_wireframe", None)
        wire_enabled = show_wire.get() if show_wire else True

        for canvas, role in canvases:
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w < 20 or h < 20:
                w, h = (260, 180) if role == "tab" else (300, 150)

            if wire_enabled and sub is not None:
                pil_img = self.painter_engine.generate_uv_wireframe_image(sub, image_size=(w, h))
            else:
                comp = self.painter_engine.get_composite_albedo()
                pil_img = comp.resize((w, h), Image.Resampling.BILINEAR)

            photo = ImageTk.PhotoImage(pil_img)
            if role == "tab":
                self.uv_canvas_photo = photo
            else:
                self.uv_dock_canvas_photo = photo

            canvas.delete("all")
            canvas.create_image(0, 0, anchor=tk.NW, image=photo)

    def _on_uv_canvas_mouse_down(self, event):
        canvas = event.widget
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 10:
            return
        u = float(event.x) / float(w)
        v = 1.0 - (float(event.y) / float(h))
        self.painter_engine.paint_stroke_start(u, v)
        self.needs_redraw = True
        self._refresh_uv_canvas()

    def _on_uv_canvas_mouse_drag(self, event):
        canvas = event.widget
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 10:
            return
        u = float(event.x) / float(w)
        v = 1.0 - (float(event.y) / float(h))
        self.painter_engine.paint_stroke_to(u, v)
        self.needs_redraw = True
        self._refresh_uv_canvas()

    def _on_uv_canvas_mouse_up(self, event):
        self.painter_engine.paint_stroke_end()
        self.needs_redraw = True
        self._refresh_uv_canvas()

    def toggle_bottom_uv_dock(self, force_show: Optional[bool] = None):
        """Shows or hides the bottom 2D UV & Texture painting dock."""
        if force_show is not None:
            self.bottom_uv_dock_visible = force_show
        else:
            self.bottom_uv_dock_visible = not self.bottom_uv_dock_visible

        if self.bottom_uv_dock_visible:
            self.bottom_uv_frame.pack(side=tk.BOTTOM, fill=tk.X, before=self.lbl_hud, pady=(0, 2))
            if hasattr(self, "btn_toggle_uv"):
                self.btn_toggle_uv.config(bg=self.accent_blue)
            self._refresh_uv_canvas()
        else:
            self.bottom_uv_frame.pack_forget()
            if hasattr(self, "btn_toggle_uv"):
                self.btn_toggle_uv.config(bg="#333333")

    def _build_bottom_uv_dock(self, parent):
        """Builds bottom 2D UV Viewport for texture painting, resolution selection, and seam dilation."""
        hdr = tk.Frame(parent, bg="#202024", height=24)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr, text="🗺️ 2D Texture & UV Haritası (Doğrudan Çizim)",
            font=("Segoe UI", 8, "bold"), fg="#4ec9b0", bg="#202024"
        ).pack(side=tk.LEFT, padx=8, pady=2)

        # Resolution combobox
        tk.Label(hdr, text="Çözünürlük:", bg="#202024", fg="#aaaaaa", font=("Segoe UI", 7)).pack(side=tk.LEFT, padx=(12, 2))
        combo_res = ttk.Combobox(hdr, values=["512x512", "1024x1024", "2048x2048", "4096x4096"], textvariable=self.paint_tex_res_var, state="readonly", width=10)
        combo_res.pack(side=tk.LEFT, padx=2)
        combo_res.bind("<<ComboboxSelected>>", self._on_paint_res_change)

        # Wireframe checkbox
        cb_wire = tk.Checkbutton(hdr, text="UV Tel Kafes", variable=self.paint_show_uv_wireframe, bg="#202024", fg="#dddddd", selectcolor="#111111", font=("Segoe UI", 7), command=self._refresh_uv_canvas)
        cb_wire.pack(side=tk.LEFT, padx=6)

        # Seam dilation button
        tk.Button(hdr, text="🌊 Seam Genişlet", bg="#3a3a3a", fg="white", font=("Segoe UI", 7), relief=tk.FLAT, padx=6, pady=1, command=self._apply_paint_seam_dilation).pack(side=tk.LEFT, padx=2)

        # Export PBR button
        tk.Button(hdr, text="💾 PBR Dışa Aktar", bg=self.accent_green, fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=self.export_pbr_textures).pack(side=tk.LEFT, padx=4)

        # Close button
        tk.Button(hdr, text="✕", bg="#333333", fg="#aaaaaa", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=1, command=lambda: self.toggle_bottom_uv_dock(force_show=False)).pack(side=tk.RIGHT, padx=4)

        # Body: 2D UV Canvas
        body = tk.Frame(parent, bg="#111113", height=160)
        body.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

        self.canvas_uv = tk.Canvas(body, bg="#0d0d0f", height=155, highlightthickness=1, highlightbackground="#2d2d30")
        self.canvas_uv.pack(fill=tk.BOTH, expand=True)

        self.canvas_uv.bind("<Button-1>", self._on_uv_canvas_mouse_down)
        self.canvas_uv.bind("<B1-Motion>", self._on_uv_canvas_mouse_drag)
        self.canvas_uv.bind("<ButtonRelease-1>", self._on_uv_canvas_mouse_up)

    def save_model_file(self, filepath: Optional[str] = None) -> str:
        """
        Saves current 3D model, its geometric submeshes, and painted texture layers to native .s3d format.
        Preserves non-destructive layer stack, PBR maps, and geometry.
        """
        if not self.model or len(self.model.submeshes) == 0:
            self._show_error("Kayıt Hatası", "Kaydedilecek geçerli bir 3D model bulunamadı.")
            return ""

        target_path = filepath or self.current_model_path
        if not target_path or target_path.startswith("primitive_"):
            target_path = filedialog.asksaveasfilename(
                title="Modeli .s3d Olarak Kaydet",
                defaultextension=".s3d",
                filetypes=[("SuraScript 3D Model (*.s3d)", "*.s3d"), ("Tüm Dosyalar", "*.*")],
                initialfile=f"{self.model_instance_id.get().strip() or 'model'}.s3d",
                parent=self.win
            )
            if not target_path:
                return ""

        saved_path = save_s3d(self.model, target_path, self.painter_engine)
        self.current_model_path = saved_path
        self._show_info("Model Kaydedildi", f"Model ve tüm doku katmanları başarıyla kaydedildi:\n{os.path.basename(saved_path)}")
        return saved_path

    def browse_and_save_model(self):
        """Opens file dialog and saves active model as .s3d."""
        self.save_model_file(filepath=None)

    # ==========================================================================
    # 1-CLICK EASY RIGGING TAB
    # ==========================================================================

    def _build_rigging_tab(self, parent):
        """Builds 1-Click Easy Rigging & Automated Skinning tools."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(
            hdr, text="🦴 1-Tık Kolay Rigleme & Kemik Ciltleme",
            font=("Segoe UI", 10, "bold"), fg="#569cd6", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        # 1. 1-Tık Otomatik İskelet Kartı
        rig_card = tk.LabelFrame(parent, text=" ⚡ 1-Tık Otomatik Rigleme (Auto-Rig) ", bg=self.bg_card, fg="#4ec9b0", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        rig_card.pack(fill=tk.X, padx=10, pady=(0, 4))

        r_btns = tk.Frame(rig_card, bg=self.bg_card)
        r_btns.pack(fill=tk.X)

        tk.Button(r_btns, text="🧍 1-Tık İnsansı (Biped) Rig", bg=self.accent_green, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=self.auto_rig_biped).pack(side=tk.LEFT, padx=2)
        tk.Button(r_btns, text="🐕 1-Tık Dört Ayaklı (Quadruped)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3, command=self.auto_rig_quadruped).pack(side=tk.LEFT, padx=2)
        tk.Button(r_btns, text="🪄 Otomatik Ciltle (Auto-Skin)", bg=self.accent_purple, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=self.auto_skin_mesh).pack(side=tk.LEFT, padx=2)

        tk.Label(rig_card, text="Manuel ağırlık boyamaya gerek yok! Kemikler modele otomatik bağlanır.", font=("Segoe UI", 7), fg=self.fg_sub, bg=self.bg_card).pack(anchor="w", pady=(3, 0))

        # 2. Hazır Duruş Kütüphanesi (Pose Presets)
        pose_card = tk.LabelFrame(parent, text=" 🎭 Hazır Duruş Kütüphanesi (Pose Presets) ", bg=self.bg_card, fg="#dcdcaa", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        pose_card.pack(fill=tk.X, padx=10, pady=4)

        p_row1 = tk.Frame(pose_card, bg=self.bg_card)
        p_row1.pack(fill=tk.X, pady=2)
        tk.Button(p_row1, text="T-Pose (Rest)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("T-Pose (Dinlenme)")).pack(side=tk.LEFT, padx=2)
        tk.Button(p_row1, text="🚶 Yürüyüş (Walk)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("Yürüyüş (Walk Contact)")).pack(side=tk.LEFT, padx=2)
        tk.Button(p_row1, text="🏃 Koşu (Run)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("Koşu (Run Sprint)")).pack(side=tk.LEFT, padx=2)

        p_row2 = tk.Frame(pose_card, bg=self.bg_card)
        p_row2.pack(fill=tk.X, pady=2)
        tk.Button(p_row2, text="⚔️ Saldırı (Attack)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("Saldırı / Kılıç Vuruşu (Attack Slash)")).pack(side=tk.LEFT, padx=2)
        tk.Button(p_row2, text="🛡️ Savunma (Defend)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("Savunma / Siper (Shield Defend)")).pack(side=tk.LEFT, padx=2)
        tk.Button(p_row2, text="🦘 Zıplama (Jump)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=lambda: self.apply_pose_preset("Zıplama (Air Jump)")).pack(side=tk.LEFT, padx=2)

        # 3. Kemik ve Eklem Ağacı
        bones_card = tk.LabelFrame(parent, text=" 🦴 İskelet Eklemleri ", bg=self.bg_card, fg="#9cdcfe", font=("Segoe UI", 8, "bold"), padx=6, pady=6)
        bones_card.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        b_top = tk.Frame(bones_card, bg=self.bg_card)
        b_top.pack(fill=tk.X, pady=(0, 4))
        chk_skel = tk.Checkbutton(b_top, text="3D Ekranda Kemikleri Göster", variable=self.show_skeleton, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818", command=lambda: setattr(self, "needs_redraw", True))
        chk_skel.pack(side=tk.LEFT)

        self.tree_bones = ttk.Treeview(bones_card, columns=("parent", "rot"), selectmode="browse", height=5)
        self.tree_bones.heading("#0", text="Kemik Adı")
        self.tree_bones.heading("parent", text="Üst Kemik")
        self.tree_bones.heading("rot", text="Rotasyon (X, Y, Z)")
        self.tree_bones.column("#0", width=130)
        self.tree_bones.column("parent", width=90)
        self.tree_bones.column("rot", width=120)
        self.tree_bones.pack(fill=tk.BOTH, expand=True)
        self.tree_bones.bind("<<TreeviewSelect>>", self._on_bone_tree_select)

    def auto_rig_biped(self, show_dialog: bool = True):
        """Constructs complete Humanoid Biped skeleton fitted to current model."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        b_min = np.nan_to_num(self.model.bounds_min, nan=-1.0)
        b_max = np.nan_to_num(self.model.bounds_max, nan=1.0)
        self.skeleton = create_auto_rig_biped(b_min, b_max)
        self.base_vertices_cache = sub.vertices.copy()
        self.base_normals_cache = sub.normals.copy()
        self.auto_skin_mesh()
        self._refresh_bones_tree()
        self.needs_redraw = True
        if show_dialog:
            self._show_info("1-Tık Auto-Rig", f"İnsansı iskelet ({len(self.skeleton.bones)} kemik) başarıyla oluşturuldu ve modele ciltlendi!")

    def auto_rig_quadruped(self, show_dialog: bool = True):
        """Constructs 4-legged quadruped skeleton fitted to current model."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        b_min = np.nan_to_num(self.model.bounds_min, nan=-1.0)
        b_max = np.nan_to_num(self.model.bounds_max, nan=1.0)
        self.skeleton = create_auto_rig_quadruped(b_min, b_max)
        self.base_vertices_cache = sub.vertices.copy()
        self.base_normals_cache = sub.normals.copy()
        self.auto_skin_mesh()
        self._refresh_bones_tree()
        self.needs_redraw = True
        if show_dialog:
            self._show_info("1-Tık Auto-Rig", f"Dört ayaklı iskelet ({len(self.skeleton.bones)} kemik) başarıyla oluşturuldu ve modele ciltlendi!")

    def auto_skin_mesh(self):
        """Computes Euclidean distance heat diffusion bone weights for each vertex."""
        if not self.model or not self.skeleton or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        self.skin_bone_indices, self.skin_bone_weights = compute_auto_skin_weights(
            sub.vertices, self.skeleton, max_influences=4
        )
        self.base_vertices_cache = sub.vertices.copy()
        self.base_normals_cache = sub.normals.copy()

    def apply_pose_preset(self, pose_name: str):
        """Applies a preset pose from library to skeleton and deforms the mesh."""
        if not self.skeleton or pose_name not in POSE_PRESETS:
            return
        pose = POSE_PRESETS[pose_name]
        self.skeleton.apply_pose_dict(pose)

        if self.model and len(self.model.submeshes) > 0 and self.skin_bone_indices is not None:
            sub = self.model.submeshes[0]
            new_v = deform_mesh_linear_blend(self.base_vertices_cache, self.skin_bone_indices, self.skin_bone_weights, self.skeleton)
            sub.vertices = new_v
            sub.normals = sub._calculate_normals(new_v, sub.indices)

        self._refresh_bones_tree()
        self.needs_redraw = True

    def reset_skeleton_pose(self):
        if self.skeleton:
            self.skeleton.reset_pose()
            if self.model and len(self.model.submeshes) > 0 and self.base_vertices_cache is not None:
                sub = self.model.submeshes[0]
                sub.vertices = self.base_vertices_cache.copy()
            self._refresh_bones_tree()
            self.needs_redraw = True

    def _refresh_bones_tree(self):
        if not hasattr(self, "tree_bones") or not self.skeleton:
            return
        for item in self.tree_bones.get_children():
            self.tree_bones.delete(item)
        for name, bone in self.skeleton.bones.items():
            r = bone.rotation_euler
            rot_str = f"({math.degrees(r[0]):.0f}°, {math.degrees(r[1]):.0f}°, {math.degrees(r[2]):.0f}°)"
            self.tree_bones.insert("", "end", iid=name, text=name, values=(bone.parent_name or "-", rot_str))

    def _on_bone_tree_select(self, event=None):
        sel = self.tree_bones.selection()
        if sel and self.skeleton:
            b_name = sel[0]
            self.skeleton.active_bone_name = b_name
            self.needs_redraw = True

    # ==========================================================================
    # 2. PARÇALAR & DOKULAR (Submesh Textures & Materials Inspector)
    # ==========================================================================

    def _build_submesh_textures_tab(self, parent):
        """Constructs dedicated Submesh & Material Texture Inspector table."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(
            hdr, text="Parça Bazlı Doku & Materyal Denetleyicisi",
            font=("Segoe UI", 10, "bold"), fg="#4ec9b0", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        # Top Action Bar inside Tab 1
        btn_bar = tk.Frame(parent, bg=self.bg_panel)
        btn_bar.pack(fill=tk.X, padx=10, pady=(0, 6))

        btn_auto_match = tk.Button(
            btn_bar, text="🪄 Akıllı Otomatik Eşle (1-Tık)", bg=self.accent_green, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4,
            command=self.smart_auto_match_submesh_textures
        )
        btn_auto_match.pack(side=tk.LEFT, padx=(0, 4))

        btn_assign_tex = tk.Button(
            btn_bar, text="📁 Doku Ata...", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=self.browse_texture_for_selected_submesh
        )
        btn_assign_tex.pack(side=tk.LEFT, padx=4)

        btn_clear_tex = tk.Button(
            btn_bar, text="❌ Kaldır", bg="#4a2020", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=self.clear_selected_submesh_texture
        )
        btn_clear_tex.pack(side=tk.LEFT, padx=4)

        btn_sub_col = tk.Button(
            btn_bar, text="🎨 Parça Rengi...", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=self.pick_selected_submesh_color
        )
        btn_sub_col.pack(side=tk.LEFT, padx=4)

        desc = (
            "Modelin tüm parçaları aşağıda listelenmiştir. Bir parçaya tıklayarak 3D sahnede\n"
            "altın sarısı renkle vurgulayabilir ve doğrudan doku/renk atayabilirsiniz."
        )
        tk.Label(parent, text=desc, bg=self.bg_panel, fg=self.fg_sub, font=("Segoe UI", 8), justify=tk.LEFT).pack(anchor="w", padx=10, pady=(0, 6))

        # Treeview Container
        tree_frame = tk.Frame(parent, bg=self.bg_panel)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))

        columns = ("name", "mat", "tex", "status")
        self.tree_submeshes = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        self.tree_submeshes.heading("name", text="Parça Adı (Submesh)")
        self.tree_submeshes.heading("mat", text="Materyal")
        self.tree_submeshes.heading("tex", text="Atanan Doku (Dosya)")
        self.tree_submeshes.heading("status", text="Üçgen / Durum")

        self.tree_submeshes.column("name", width=140, anchor="w")
        self.tree_submeshes.column("mat", width=100, anchor="w")
        self.tree_submeshes.column("tex", width=180, anchor="w")
        self.tree_submeshes.column("status", width=90, anchor="center")

        tree_sb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree_submeshes.yview)
        self.tree_submeshes.configure(yscrollcommand=tree_sb.set)
        self.tree_submeshes.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree_submeshes.bind("<<TreeviewSelect>>", self._on_submesh_select)

        # Bottom Selected Submesh Card
        card = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=8, pady=6)
        card.pack(fill=tk.X, padx=10, pady=8)

        self.lbl_selected_submesh_info = tk.Label(
            card, text="Seçili Parça: (Yok)", font=("Segoe UI", 9, "bold"), fg="#ffd700", bg=self.bg_card
        )
        self.lbl_selected_submesh_info.pack(anchor="w")

        self.lbl_selected_submesh_tex = tk.Label(
            card, text="Aktif Doku: (Yok - Düz Renk)", font=("Consolas", 8), fg=self.fg_sub, bg=self.bg_card
        )
        self.lbl_selected_submesh_tex.pack(anchor="w", pady=(2, 4))

        quick_btns = tk.Frame(card, bg=self.bg_card)
        quick_btns.pack(fill=tk.X)

        tk.Button(
            quick_btns, text="📁 Doku Değiştir...", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.browse_texture_for_selected_submesh
        ).pack(side=tk.LEFT, padx=(0, 4))

        tk.Button(
            quick_btns, text="❌ Dokuyu Kaldır", bg="#4a2020", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.clear_selected_submesh_texture
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            quick_btns, text="🎨 Rengi Ayarla...", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=self.pick_selected_submesh_color
        ).pack(side=tk.LEFT, padx=4)

    # ==========================================================================
    # 3. DOKULAR & ÇOKLU TEXTURE YÖNETİCİSİ (Tab 2)
    # ==========================================================================

    def _build_textures_tab(self, parent):
        """Constructs the dedicated Multi-Texture manager for diffuse, normal, rough, metal, etc."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(
            hdr, text="Çoklu Doku ve Kaplama Yuvaları (PBR Slots)",
            font=("Segoe UI", 10, "bold"), fg="#4ec9b0", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        # 1-Click Auto Scan Button
        btn_scan = tk.Button(
            hdr, text="🔍 Klasördeki Tüm Dokuları Tara & Bağla", bg=self.accent_purple, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4,
            command=self.auto_scan_all_textures
        )
        btn_scan.pack(side=tk.RIGHT)

        desc = (
            "Modelinizin PBR yuvalarına (Ana Renk, Normal, Pürüzlülük, Metaliklik, AO, vb.) görsel atayın.\n"
            "Tüm dokular 3D sahneye ve SuraScript koduna otomatik olarak bağlanır."
        )
        tk.Label(parent, text=desc, bg=self.bg_panel, fg=self.fg_sub, font=("Segoe UI", 8), justify=tk.LEFT).pack(anchor="w", padx=10, pady=(0, 6))

        # Scrollable Slots Container
        canvas_slots = tk.Canvas(parent, bg=self.bg_panel, highlightthickness=0)
        scroll = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas_slots.yview)
        self.slots_inner_frame = tk.Frame(canvas_slots, bg=self.bg_panel)

        self.slots_inner_frame.bind(
            "<Configure>", lambda e: canvas_slots.configure(scrollregion=canvas_slots.bbox("all"))
        )
        canvas_slots.create_window((0, 0), window=self.slots_inner_frame, anchor="nw", width=500)
        canvas_slots.configure(yscrollcommand=scroll.set)

        canvas_slots.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0), pady=4)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=4)

        # Build Standard 8 PBR Slot Rows
        for slot_key, slot_label, slot_col in STANDARD_TEXTURE_SLOTS:
            self._create_texture_slot_row(self.slots_inner_frame, slot_key, slot_label, slot_col)

        # Footer Button to add Custom Slots
        ftr = tk.Frame(self.slots_inner_frame, bg=self.bg_panel)
        ftr.pack(fill=tk.X, padx=4, pady=10)

        btn_add_slot = tk.Button(
            ftr, text="➕ Özel Doku Yuvası Ekle (Slot_N / Detail)...", bg="#3c3c3c", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=4,
            command=self.add_custom_texture_slot_dialog
        )
        btn_add_slot.pack(side=tk.LEFT)

    def _create_texture_slot_row(self, parent, slot_key: str, slot_label: str, tag_color: str):
        """Creates a dedicated visual card for assigning and viewing an individual texture slot."""
        var = tk.StringVar(value="")
        self.slot_vars[slot_key] = var

        card = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID)
        card.pack(fill=tk.X, padx=4, pady=4)
        self.slot_rows[slot_key] = card

        # Left tag indicator
        tag = tk.Label(card, text="  ", bg=tag_color, width=2)
        tag.pack(side=tk.LEFT, fill=tk.Y)

        body = tk.Frame(card, bg=self.bg_card, padx=6, pady=4)
        body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        top_line = tk.Frame(body, bg=self.bg_card)
        top_line.pack(fill=tk.X)

        tk.Label(
            top_line, text=slot_key.upper(), font=("Consolas", 9, "bold"), fg=tag_color, bg=self.bg_card
        ).pack(side=tk.LEFT)

        tk.Label(
            top_line, text=f"• {slot_label}", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card
        ).pack(side=tk.LEFT, padx=6)

        # Path display and browse buttons
        bot_line = tk.Frame(body, bg=self.bg_card)
        bot_line.pack(fill=tk.X, pady=(3, 0))

        ent = tk.Entry(
            bot_line, textvariable=var, font=("Consolas", 8), bg="#181818", fg="#d4d4d4",
            insertbackground="white", relief=tk.FLAT
        )
        ent.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ent.bind("<FocusOut>", lambda e, k=slot_key: self._on_texture_manual_change(k))

        btn_browse = tk.Button(
            bot_line, text="Gözat...", bg="#3a3a3a", fg="white", font=("Segoe UI", 8),
            relief=tk.FLAT, padx=6, pady=1, command=lambda k=slot_key: self.browse_texture_for_slot(k)
        )
        btn_browse.pack(side=tk.LEFT, padx=2)

        btn_clear = tk.Button(
            bot_line, text="✕", bg="#4a2020", fg="white", font=("Segoe UI", 8),
            relief=tk.FLAT, padx=6, pady=1, command=lambda k=slot_key: self.clear_texture_slot(k)
        )
        btn_clear.pack(side=tk.LEFT, padx=2)

    # ==========================================================================
    # 3. ANİMASYONLAR VE ZAMAN ÇİZELGESİ (Tab 2)
    # ==========================================================================

    def _build_animations_tab_v2(self, parent):
        """Constructs Enterprise Multi-Mode Animation Studio (Timeline, Draw Cartoons 2, Frame by Frame)."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(
            hdr, text="🎬 Animasyon Stüdyosu (3 Farklı Çalışma Modu)",
            font=("Segoe UI", 10, "bold"), fg="#ff79c6", bg=self.bg_panel
        ).pack(side=tk.LEFT)

        # Mode Selection Bar
        mode_frame = tk.LabelFrame(parent, text=" 🎛️ Animasyon Çalışma Modu ", bg=self.bg_card, fg="#9cdcfe", font=("Segoe UI", 8, "bold"), padx=6, pady=4)
        mode_frame.pack(fill=tk.X, padx=10, pady=(0, 4))

        m_row = tk.Frame(mode_frame, bg=self.bg_card)
        m_row.pack(fill=tk.X)

        self.btn_mode_tl = tk.Button(
            m_row, text="⏱️ 1. Timeline & Keyframe", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=3,
            command=lambda: self._switch_anim_mode(MODE_TIMELINE)
        )
        self.btn_mode_tl.pack(side=tk.LEFT, padx=2)

        self.btn_mode_dc2 = tk.Button(
            m_row, text="🎭 2. Kukla İskelet (SuraPose)", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3,
            command=lambda: self._switch_anim_mode(MODE_DRAW_CARTOONS)
        )
        self.btn_mode_dc2.pack(side=tk.LEFT, padx=2)

        self.btn_mode_fbf = tk.Button(
            m_row, text="🎞️ 3. Kare Kare (Frame by Frame)", bg="#333333", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=3,
            command=lambda: self._switch_anim_mode(MODE_FRAME_BY_FRAME)
        )
        self.btn_mode_fbf.pack(side=tk.LEFT, padx=2)

        # Transport & Onion Skinning Bar
        ctrl_card = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=8, pady=6)
        ctrl_card.pack(fill=tk.X, padx=10, pady=4)

        t_row = tk.Frame(ctrl_card, bg=self.bg_card)
        t_row.pack(fill=tk.X)

        self.btn_play = tk.Button(t_row, text="▶ Oynat", bg=self.accent_green, fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=2, command=self.play_animation)
        self.btn_play.pack(side=tk.LEFT, padx=2)

        self.btn_pause = tk.Button(t_row, text="⏸ Duraklat", bg="#d39e00", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=8, pady=2, command=self.pause_animation)
        self.btn_pause.pack(side=tk.LEFT, padx=2)

        self.btn_stop = tk.Button(t_row, text="⏹ Durdur", bg="#c62828", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=8, pady=2, command=self.stop_animation)
        self.btn_stop.pack(side=tk.LEFT, padx=2)

        chk_loop = tk.Checkbutton(t_row, text="Döngü (Loop)", variable=self.is_looping, bg=self.bg_card, fg=self.fg_text, selectcolor="#181818")
        chk_loop.pack(side=tk.LEFT, padx=8)

        self.chk_onion = tk.Checkbutton(t_row, text="👻 Hayalet Katman (Onion Skin)", bg=self.bg_card, fg="#4ec9b0", selectcolor="#181818", command=self._toggle_onion_skin)
        self.chk_onion.select()
        self.chk_onion.pack(side=tk.LEFT, padx=6)

        # Subpanels Container
        self.subpanel_container = tk.Frame(parent, bg=self.bg_panel)
        self.subpanel_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        # SUBPANEL 1: TIMELINE & KEYFRAME
        self.panel_timeline = tk.Frame(self.subpanel_container, bg=self.bg_panel)

        scrub_frame = tk.Frame(self.panel_timeline, bg=self.bg_card, padx=6, pady=6)
        scrub_frame.pack(fill=tk.X, pady=2)

        s_top = tk.Frame(scrub_frame, bg=self.bg_card)
        s_top.pack(fill=tk.X)
        tk.Label(s_top, text="Zaman Çizelgesi & İlerleme:", font=("Segoe UI", 8, "bold"), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)
        self.lbl_time_status = tk.Label(s_top, text="0.00s / 3.00s", font=("Consolas", 8), fg="#4ec9b0", bg=self.bg_card)
        self.lbl_time_status.pack(side=tk.RIGHT)

        self.scale_timeline = tk.Scale(
            scrub_frame, from_=0.0, to=3.0, resolution=0.01, orient=tk.HORIZONTAL,
            bg=self.bg_card, fg="#4ec9b0", highlightthickness=0, showvalue=False,
            command=self._on_timeline_scrub
        )
        self.scale_timeline.pack(fill=tk.X, pady=(2, 0))
        self.scale_timeline.bind("<Button-1>", lambda e: setattr(self, "scrubbing_timeline", True))
        self.scale_timeline.bind("<ButtonRelease-1>", lambda e: setattr(self, "scrubbing_timeline", False))

        # Model Animation Clips (glTF, FBX, Companion .anim)
        tk.Label(self.panel_timeline, text="Model Animasyon Klipleri (glTF / .anim):", font=("Segoe UI", 8, "bold"), fg=self.fg_text, bg=self.bg_panel).pack(anchor="w", pady=(4, 1))

        self.tree_anims = ttk.Treeview(self.panel_timeline, columns=("duration", "channels"), selectmode="browse", height=3)
        self.tree_anims.heading("#0", text="Klip Adı")
        self.tree_anims.heading("duration", text="Süre")
        self.tree_anims.heading("channels", text="Kanal Sayısı")
        self.tree_anims.column("#0", width=160)
        self.tree_anims.column("duration", width=80)
        self.tree_anims.column("channels", width=80)
        self.tree_anims.pack(fill=tk.BOTH, expand=True, pady=2)
        self.tree_anims.bind("<<TreeviewSelect>>", self._on_anim_select)

        tl_btn_row = tk.Frame(self.panel_timeline, bg=self.bg_panel)
        tl_btn_row.pack(fill=tk.X, pady=4)
        tk.Button(tl_btn_row, text="➕ Anahtar Kare Ekle", bg=self.accent_blue, fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._add_timeline_keyframe).pack(side=tk.LEFT, padx=2)
        tk.Button(tl_btn_row, text="🗑️ Kare Sil", bg="#4a2020", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._remove_timeline_keyframe).pack(side=tk.LEFT, padx=2)

        self.tree_keyframes = ttk.Treeview(self.panel_timeline, columns=("time", "easing"), selectmode="browse", height=3)
        self.tree_keyframes.heading("#0", text="Kare ID")
        self.tree_keyframes.heading("time", text="Zaman (s)")
        self.tree_keyframes.heading("easing", text="Yumuşatma (Easing)")
        self.tree_keyframes.column("#0", width=80)
        self.tree_keyframes.column("time", width=80)
        self.tree_keyframes.column("easing", width=120)
        self.tree_keyframes.pack(fill=tk.BOTH, expand=True, pady=2)

        # SUBPANEL 2: DRAW CARTOONS 2 POSE REEL
        self.panel_dc2 = tk.Frame(self.subpanel_container, bg=self.bg_panel)

        dc2_info = (
            "🎭 SuraPose Kukla Mantığı: Ekranda kemik eklemlerini tutup sürükleyerek\n"
            "karakteri pozlayın. Poz kartları otomatik ara kareler (Auto-Tweening) ile yumuşakça birleşir!"
        )
        tk.Label(self.panel_dc2, text=dc2_info, bg=self.bg_panel, fg=self.fg_sub, font=("Segoe UI", 8), justify=tk.LEFT).pack(anchor="w", pady=(0, 4))

        dc2_ctrl = tk.Frame(self.panel_dc2, bg=self.bg_panel)
        dc2_ctrl.pack(fill=tk.X, pady=2)
        tk.Button(dc2_ctrl, text="➕ Yeni Poz Kartı", bg=self.accent_blue, fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=2, command=self._add_dc2_pose).pack(side=tk.LEFT, padx=2)
        tk.Button(dc2_ctrl, text="📋 Mevcut Pozu Kaydet", bg=self.accent_green, fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._save_active_dc2_pose).pack(side=tk.LEFT, padx=2)
        tk.Button(dc2_ctrl, text="🗑️ Poz Sil", bg="#4a2020", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._delete_dc2_pose).pack(side=tk.LEFT, padx=2)

        self.tree_dc2 = ttk.Treeview(self.panel_dc2, columns=("hold", "trans"), selectmode="browse", height=5)
        self.tree_dc2.heading("#0", text="Poz Adı")
        self.tree_dc2.heading("hold", text="Bekleme (Hold)")
        self.tree_dc2.heading("trans", text="Geçiş (Tween)")
        self.tree_dc2.column("#0", width=150)
        self.tree_dc2.column("hold", width=80)
        self.tree_dc2.column("trans", width=80)
        self.tree_dc2.pack(fill=tk.BOTH, expand=True, pady=2)
        self.tree_dc2.bind("<<TreeviewSelect>>", self._on_dc2_select)

        # SUBPANEL 3: FRAME BY FRAME REEL
        self.panel_fbf = tk.Frame(self.subpanel_container, bg=self.bg_panel)

        fbf_info = "🎞️ Geleneksel Kare Kare Çizim Şeridi (Stop-Motion Frame Reel)"
        tk.Label(self.panel_fbf, text=fbf_info, bg=self.bg_panel, fg=self.fg_sub, font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 4))

        fbf_ctrl = tk.Frame(self.panel_fbf, bg=self.bg_panel)
        fbf_ctrl.pack(fill=tk.X, pady=2)
        tk.Button(fbf_ctrl, text="➕ Yeni Kare", bg=self.accent_blue, fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._add_fbf_frame).pack(side=tk.LEFT, padx=2)
        tk.Button(fbf_ctrl, text="📄 Kopyala (Dup)", bg="#3a3a3a", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._duplicate_fbf_frame).pack(side=tk.LEFT, padx=2)
        tk.Button(fbf_ctrl, text="🗑️ Sil", bg="#4a2020", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self._delete_fbf_frame).pack(side=tk.LEFT, padx=2)

        tk.Label(fbf_ctrl, text="FPS:", bg=self.bg_panel, fg=self.fg_sub, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(6, 2))
        self.combo_fbf_fps = ttk.Combobox(fbf_ctrl, values=["8", "12", "24", "30", "60"], state="readonly", width=5)
        self.combo_fbf_fps.set("12")
        self.combo_fbf_fps.bind("<<ComboboxSelected>>", self._on_fbf_fps_change)
        self.combo_fbf_fps.pack(side=tk.LEFT, padx=2)

        self.tree_fbf = ttk.Treeview(self.panel_fbf, columns=("idx", "status"), selectmode="browse", height=5)
        self.tree_fbf.heading("#0", text="Kare Adı")
        self.tree_fbf.heading("idx", text="Sıra")
        self.tree_fbf.heading("status", text="Durum")
        self.tree_fbf.column("#0", width=140)
        self.tree_fbf.column("idx", width=60)
        self.tree_fbf.column("status", width=90)
        self.tree_fbf.pack(fill=tk.BOTH, expand=True, pady=2)
        self.tree_fbf.bind("<<TreeviewSelect>>", self._on_fbf_select)

        # Show initially selected subpanel
        self._update_anim_subpanels()
        self._refresh_timeline_tree()
        self._refresh_dc2_tree()
        self._refresh_fbf_tree()

    def _switch_anim_mode(self, mode: str):
        self.anim_controller.set_mode(mode)
        self.animation_mode_var.set(mode)
        if mode == MODE_TIMELINE:
            self.btn_mode_tl.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            self.btn_mode_dc2.config(bg="#333333", font=("Segoe UI", 8))
            self.btn_mode_fbf.config(bg="#333333", font=("Segoe UI", 8))
            self.set_active_tool("orbit")
        elif mode == MODE_DRAW_CARTOONS:
            self.btn_mode_tl.config(bg="#333333", font=("Segoe UI", 8))
            self.btn_mode_dc2.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            self.btn_mode_fbf.config(bg="#333333", font=("Segoe UI", 8))
            self.set_active_tool("pose_dc2")
        elif mode == MODE_FRAME_BY_FRAME:
            self.btn_mode_tl.config(bg="#333333", font=("Segoe UI", 8))
            self.btn_mode_dc2.config(bg="#333333", font=("Segoe UI", 8))
            self.btn_mode_fbf.config(bg=self.accent_blue, font=("Segoe UI", 8, "bold"))
            self.set_active_tool("pose_dc2")

        self._update_anim_subpanels()
        self.needs_redraw = True

    def _update_anim_subpanels(self):
        mode = self.anim_controller.mode
        self.panel_timeline.pack_forget()
        self.panel_dc2.pack_forget()
        self.panel_fbf.pack_forget()

        if mode == MODE_TIMELINE:
            self.panel_timeline.pack(fill=tk.BOTH, expand=True)
        elif mode == MODE_DRAW_CARTOONS:
            self.panel_dc2.pack(fill=tk.BOTH, expand=True)
        elif mode == MODE_FRAME_BY_FRAME:
            self.panel_fbf.pack(fill=tk.BOTH, expand=True)

    def _toggle_onion_skin(self):
        self.anim_controller.onion_skin_enabled = not self.anim_controller.onion_skin_enabled
        self.needs_redraw = True

    def _refresh_timeline_tree(self):
        if not hasattr(self, "tree_keyframes"):
            return
        for item in self.tree_keyframes.get_children():
            self.tree_keyframes.delete(item)
        for i, kf in enumerate(self.anim_controller.keyframes):
            self.tree_keyframes.insert("", "end", iid=str(i), text=f"Kare #{i+1}", values=(f"{kf.time_sec:.2f}s", kf.easing))

    def _add_timeline_keyframe(self):
        pose = self.skeleton.get_pose_dict() if self.skeleton else {}
        t = self.playback_time
        self.anim_controller.add_timeline_keyframe(t, pose)
        self._refresh_timeline_tree()

    def _remove_timeline_keyframe(self):
        sel = self.tree_keyframes.selection()
        if sel:
            idx = int(sel[0])
            self.anim_controller.remove_timeline_keyframe(idx)
            self._refresh_timeline_tree()

    def _refresh_dc2_tree(self):
        if not hasattr(self, "tree_dc2"):
            return
        for item in self.tree_dc2.get_children():
            self.tree_dc2.delete(item)
        for i, node in enumerate(self.anim_controller.dc2_poses):
            self.tree_dc2.insert("", "end", iid=str(i), text=node.name, values=(f"{node.hold_duration:.2f}s", f"{node.transition_duration:.2f}s"))
        if self.anim_controller.dc2_poses:
            self.tree_dc2.selection_set(str(self.anim_controller.active_dc2_index))

    def _add_dc2_pose(self):
        pose = self.skeleton.get_pose_dict() if self.skeleton else {}
        idx = len(self.anim_controller.dc2_poses) + 1
        self.anim_controller.add_dc2_pose(f"Poz {idx}", pose)
        self._refresh_dc2_tree()

    def _save_active_dc2_pose(self):
        if self.skeleton:
            self.anim_controller.update_active_dc2_pose(self.skeleton.get_pose_dict())
            self._refresh_dc2_tree()

    def _delete_dc2_pose(self):
        self.anim_controller.delete_active_dc2_pose()
        self._refresh_dc2_tree()

    def _on_dc2_select(self, event=None):
        sel = self.tree_dc2.selection()
        if sel:
            idx = int(sel[0])
            self.anim_controller.active_dc2_index = idx
            if self.skeleton and 0 <= idx < len(self.anim_controller.dc2_poses):
                node = self.anim_controller.dc2_poses[idx]
                self.skeleton.apply_pose_dict(node.pose)
                self._apply_skeleton_to_mesh()
                self._refresh_bones_tree()
                self.needs_redraw = True

    def _refresh_fbf_tree(self):
        if not hasattr(self, "tree_fbf"):
            return
        for item in self.tree_fbf.get_children():
            self.tree_fbf.delete(item)
        for i, frame in enumerate(self.anim_controller.fbf_frames):
            self.tree_fbf.insert("", "end", iid=str(i), text=frame.label, values=(str(i + 1), "Aktif" if i == self.anim_controller.active_fbf_index else "-"))
        if self.anim_controller.fbf_frames:
            self.tree_fbf.selection_set(str(self.anim_controller.active_fbf_index))

    def _add_fbf_frame(self):
        pose = self.skeleton.get_pose_dict() if self.skeleton else {}
        self.anim_controller.add_fbf_frame(pose)
        self._refresh_fbf_tree()

    def _duplicate_fbf_frame(self):
        self.anim_controller.duplicate_active_fbf_frame()
        self._refresh_fbf_tree()

    def _delete_fbf_frame(self):
        self.anim_controller.delete_active_fbf_frame()
        self._refresh_fbf_tree()

    def _on_fbf_select(self, event=None):
        sel = self.tree_fbf.selection()
        if sel:
            idx = int(sel[0])
            self.anim_controller.active_fbf_index = idx
            if self.skeleton and 0 <= idx < len(self.anim_controller.fbf_frames):
                frame = self.anim_controller.fbf_frames[idx]
                self.skeleton.apply_pose_dict(frame.pose)
                self._apply_skeleton_to_mesh()
                self._refresh_bones_tree()
                self.needs_redraw = True

    def _on_fbf_fps_change(self, event=None):
        try:
            self.anim_controller.fbf_fps = int(self.combo_fbf_fps.get())
        except ValueError:
            self.anim_controller.fbf_fps = 12

    def _on_anim_pose_evaluated(self, pose):
        """Callback invoked when continuous playback evaluates a new pose."""
        if self.skeleton and pose:
            self.skeleton.apply_pose_dict(pose)
            self._apply_skeleton_to_mesh()
            self.needs_redraw = True

    # ==========================================================================
    # 4. PBR MATERYAL & RENK (Tab 3)
    # ==========================================================================

    def _build_materials_tab(self, parent):
        """PBR physical material properties (Diffuse Color, Roughness, Metallic, Emission)."""
        card = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=14, pady=12)
        card.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(card, text="PBR Fiziksel Yüzey & Işık Özellikleri", font=("Segoe UI", 10, "bold"), fg="#9cdcfe", bg=self.bg_card).pack(anchor="w", pady=(0, 10))

        # Diffuse Color
        c_row = tk.Frame(card, bg=self.bg_card)
        c_row.pack(fill=tk.X, pady=6)
        tk.Label(c_row, text="Temel Renk (Diffuse Color):", font=("Segoe UI", 9), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)

        self.color_swatch = tk.Label(c_row, text="       ", bg="#cccccc", relief=tk.RIDGE, bd=2)
        self.color_swatch.pack(side=tk.LEFT, padx=10)

        btn_pick_col = tk.Button(
            c_row, text="🎨 Renk Paletinden Seç...", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=2, command=self.pick_diffuse_color
        )
        btn_pick_col.pack(side=tk.LEFT)

        # Metallic Slider
        tk.Label(card, text="Metaliklik (Metallic) - [0.0 = Yalıtkan / Mat, 1.0 = Saf Metal]:", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(anchor="w", pady=(10, 0))
        s_met = tk.Scale(
            card, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL,
            variable=self.metallic_val, bg=self.bg_card, fg=self.fg_text, highlightthickness=0,
            command=lambda v: self._on_material_slider_change()
        )
        s_met.pack(fill=tk.X, pady=2)

        # Roughness Slider
        tk.Label(card, text="Pürüzlülük (Roughness) - [0.0 = Ayna Gibi Parlak, 1.0 = Tamamen Pürüzlü]:", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(anchor="w", pady=(10, 0))
        s_rou = tk.Scale(
            card, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL,
            variable=self.roughness_val, bg=self.bg_card, fg=self.fg_text, highlightthickness=0,
            command=lambda v: self._on_material_slider_change()
        )
        s_rou.pack(fill=tk.X, pady=2)

        # Emission Slider
        tk.Label(card, text="Işıma / Kendi Kendine Parlama (Emission Intensity):", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(anchor="w", pady=(10, 0))
        s_emi = tk.Scale(
            card, from_=0.0, to=5.0, resolution=0.1, orient=tk.HORIZONTAL,
            variable=self.emission_val, bg=self.bg_card, fg=self.fg_text, highlightthickness=0,
            command=lambda v: self._on_material_slider_change()
        )
        s_emi.pack(fill=tk.X, pady=2)

    # ==========================================================================
    # 5. SURASCRIPT KOD ÜRETİCİ (Tab 4)
    # ==========================================================================

    def _build_code_tab(self, parent):
        """Displays real-time generated production SuraScript code."""
        hdr = tk.Frame(parent, bg=self.bg_panel)
        hdr.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(hdr, text="Oluşturulan Canlı SuraScript Kodu", font=("Segoe UI", 9, "bold"), fg="#4ec9b0", bg=self.bg_panel).pack(side=tk.LEFT)

        btn_copy = tk.Button(
            hdr, text="📋 Kodu Kopyala", bg="#3a3a3a", fg="white", font=("Segoe UI", 8),
            relief=tk.FLAT, padx=8, pady=2, command=self.copy_generated_code
        )
        btn_copy.pack(side=tk.RIGHT)

        txt_frame = tk.Frame(parent, bg=self.bg_panel)
        txt_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.txt_code = tk.Text(
            txt_frame, bg="#141414", fg="#4ec9b0", font=("Consolas", 10),
            insertbackground="white", bd=0, padx=10, pady=10
        )
        self.txt_code.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(txt_frame, command=self.txt_code.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_code.config(yscrollcommand=sb.set)

    # ==========================================================================
    # 6. MODEL YÜKLEME & METADATA İŞLEME
    # ==========================================================================

    def load_model_file(self, filepath_or_keyword: str):
        """Loads 3D model (OBJ, GLTF, GLB, BLEND, S3D) and updates all studio inspectors."""
        try:
            self.model = load_model(filepath_or_keyword)
            self.current_model_path = filepath_or_keyword

            # Update Model Instance ID
            base_name = os.path.splitext(os.path.basename(filepath_or_keyword))[0]
            if base_name in ("hero", "karakter", "dummy"):
                base_name = "hero1"
            self.model_instance_id.set(base_name)

            # Update Submeshes and Textures from Model
            self._sync_submeshes_from_model()
            self._sync_textures_from_model()

            # Restore Substance Painter Session if companion session JSON exists
            base_dir = os.path.dirname(os.path.abspath(filepath_or_keyword)) if os.path.exists(filepath_or_keyword) else ""
            session_candidates = [
                os.path.join(base_dir, f"{base_name}_painter_session.json"),
                os.path.join(base_dir, f"{self.model.model_id}_painter_session.json")
            ]
            loaded_session = False
            for sc in session_candidates:
                if os.path.isfile(sc):
                    if self.painter_engine.load_session(sc):
                        loaded_session = True
                        self._refresh_paint_layers_list()
                        self._refresh_uv_canvas()
                        break

            if not loaded_session and self.model and len(self.model.submeshes) > 0:
                diffuse_tex = self.model.submeshes[0].material.get_texture("diffuse")
                if diffuse_tex and os.path.isfile(diffuse_tex):
                    self.painter_engine.import_texture_to_layer(diffuse_tex, "albedo", 0)
                    self._refresh_paint_layers_list()
                    self._refresh_uv_canvas()

            # Cache base rest vertices for sculpting & LBS deformation
            if self.model and len(self.model.submeshes) > 0:
                sub = self.model.submeshes[0]
                self.base_vertices_cache = sub.vertices.copy()
                self.base_normals_cache = sub.normals.copy()
                # Auto-rig initial character or if skeleton not yet created
                if not self.skeleton or any(k in filepath_or_keyword.lower() for k in ("hero", "karakter", "character", "dummy", "humanoid")):
                    b_min = np.nan_to_num(self.model.bounds_min, nan=-1.0)
                    b_max = np.nan_to_num(self.model.bounds_max, nan=1.0)
                    self.skeleton = create_auto_rig_biped(b_min, b_max)
                    self.auto_skin_mesh()
                    self._refresh_bones_tree()

            # Update Materials from Model
            self._sync_materials_from_model()

            # Update Animations from Model
            self._sync_animations_from_model()

            # Frame camera automatically to fit bounding box
            self.reset_camera()

            # Refresh Code Generator
            self.update_code_preview()

            # Update HUD
            v_count = self.model.get_total_vertex_count()
            t_count = self.model.get_total_triangle_count()
            self.win.title(f"🧊 SuraScript 3D Model Stüdyosu — {os.path.basename(filepath_or_keyword)} ({v_count} köşe, {t_count} üçgen)")
            self.lbl_hud.config(
                text=f"Model: {base_name}  |  Köşeler: {v_count}  |  Üçgenler: {t_count}  |  Dokular: {self.model.get_texture_count()}  |  Animasyonlar: {self.model.get_animation_count()}"
            )
        except Exception as e:
            self._show_error("Model Yükleme Hatası", f"Model dosyası açılamadı:\n{e}")

    def browse_and_open_model(self):
        """File open dialog supporting all 3D formats (.blend, .obj, .gltf, .glb, .s3d)."""
        path = filedialog.askopenfilename(
            title="3D Model Seç",
            filetypes=[
                ("Tüm 3D Modeller", "*.blend *.obj *.gltf *.glb *.s3d *.json"),
                ("Blender Projeleri (*.blend)", "*.blend"),
                ("Wavefront OBJ (*.obj)", "*.obj"),
                ("glTF / GLB (*.gltf, *.glb)", "*.gltf *.glb"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if path:
            self.load_model_file(path)

    def _sync_submeshes_from_model(self):
        """Populates the submesh inspector treeview from active model."""
        if not getattr(self, "tree_submeshes", None):
            return
        self.tree_submeshes.delete(*self.tree_submeshes.get_children())
        if not self.model or not self.model.submeshes:
            return

        to_select = None
        for i, s in enumerate(self.model.submeshes):
            sm_name = s.name
            mat_name = s.material.name if s.material else "default"
            tex_path = s.material.get_texture("diffuse") if s.material else None
            if not tex_path and s.material and s.material.textures:
                tex_path = next(iter(s.material.textures.values()), None)
            tex_display = os.path.basename(tex_path) if tex_path else "(Yok)"
            t_count = len(s.indices) // 3
            status = f"{t_count} ucgen  [Doku Var]" if tex_path else f"{t_count} ucgen"

            item_id = self.tree_submeshes.insert("", tk.END, values=(sm_name, mat_name, tex_display, status))
            if self.selected_submesh_name and sm_name.lower() == self.selected_submesh_name.lower():
                to_select = item_id
            elif i == 0 and to_select is None:
                to_select = item_id

        if to_select:
            self.tree_submeshes.selection_set(to_select)
            self._on_submesh_select()

    def _on_submesh_select(self, event=None):
        if not self.tree_submeshes:
            return
        selected = self.tree_submeshes.selection()
        if not selected:
            return
        item_vals = self.tree_submeshes.item(selected[0])["values"]
        if not item_vals:
            return
        sub_name = str(item_vals[0])
        self.selected_submesh_name = sub_name

        mat_name = str(item_vals[1])
        tex_file = str(item_vals[2])
        status = str(item_vals[3])

        if self.lbl_selected_submesh_info:
            self.lbl_selected_submesh_info.config(
                text=f"Seçili Parça: {sub_name}  |  Materyal: {mat_name}  ({status})"
            )
        if self.lbl_selected_submesh_tex:
            self.lbl_selected_submesh_tex.config(
                text=f"Aktif Doku: {tex_file}"
            )

        self.needs_redraw = True

    def browse_texture_for_selected_submesh(self):
        """Browse texture and set on selected submesh."""
        if not self.selected_submesh_name:
            self._show_info("Parça Seçin", "Lütfen önce tablodan doku atamak istediğiniz bir parça seçin.")
            return
        path = filedialog.askopenfilename(
            title=f"'{self.selected_submesh_name}' Parçası İçin Doku Seç",
            filetypes=[
                ("Görsel & Dokular", "*.png *.jpg *.jpeg *.bmp *.tga *.dds *.webp *.tif"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if path and self.model:
            self.model.set_submesh_texture(self.selected_submesh_name, "diffuse", path)
            self._sync_submeshes_from_model()
            self._sync_textures_from_model()
            self.update_code_preview()
            self.needs_redraw = True

    def clear_selected_submesh_texture(self):
        """Clears texture from selected submesh."""
        if not self.selected_submesh_name or not self.model:
            return
        for s in self.model.submeshes:
            if s.name.lower() == self.selected_submesh_name.lower() and s.material:
                if "diffuse" in s.material.textures:
                    del s.material.textures["diffuse"]
        self._sync_submeshes_from_model()
        self.update_code_preview()
        self.needs_redraw = True

    def pick_selected_submesh_color(self):
        """Pick diffuse color tint for selected submesh."""
        if not self.selected_submesh_name or not self.model:
            return
        for s in self.model.submeshes:
            if s.name.lower() == self.selected_submesh_name.lower():
                curr_col = s.material.diffuse_color if s.material else (0.8, 0.8, 0.8)
                hex_c = f"#{int(curr_col[0]*255):02x}{int(curr_col[1]*255):02x}{int(curr_col[2]*255):02x}"
                col = colorchooser.askcolor(hex_c, title=f"'{s.name}' Parça Rengini Seç", parent=self.win)
                if col and col[0]:
                    r, g, b = [c / 255.0 for c in col[0]]
                    if not s.material:
                        s.material = MeshMaterial(f"{s.name}_mat")
                    s.material.diffuse_color = np.array([r, g, b], dtype=np.float32)
                    self._sync_submeshes_from_model()
                    self.update_code_preview()
                    self.needs_redraw = True
                break

    def smart_auto_match_submesh_textures(self):
        """Automatically matches submeshes to real textures on disk using intelligent semantic heuristics."""
        if not self.model or not self.current_model_path:
            self._show_info("Uyarı", "Lütfen önce bir model dosyası açın.")
            return

        base_dir = os.path.dirname(os.path.abspath(self.current_model_path))
        search_dirs = [
            base_dir,
            os.path.join(base_dir, "textures"),
            os.path.join(base_dir, "materials"),
        ]
        parent_dir = os.path.dirname(base_dir)
        if os.path.basename(base_dir).lower() in ("source", "src", "raw", "model"):
            search_dirs.extend([
                parent_dir,
                os.path.join(parent_dir, "textures"),
                os.path.join(parent_dir, "materials")
            ])

        real_tex = {}
        for d in search_dirs:
            if os.path.exists(d):
                for root, _, files in os.walk(d):
                    for f in files:
                        ext = os.path.splitext(f)[1].lower()
                        if ext in (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".dds", ".webp", ".tif"):
                            stem = os.path.splitext(f)[0].lower()
                            real_tex.setdefault(stem, os.path.join(root, f))
                            real_tex.setdefault(f.lower(), os.path.join(root, f))

        if not real_tex:
            self._show_info("Doku Bulunamadı", "Model klasöründe veya alt dizinlerde doku dosyası bulunamadı.")
            return

        rules = [
            (('nose', 'endo', 'ring', 'shadeless', 'darkeye', 'black'), ('black', 'fnaf1wirebump')),
            (('jaw', 'mouth', 'tongue', 'inner'), ('jaw_inner', 'jaw')),
            (('teeth', 'tooth'), ('fnaf1teeth', 'teeth')),
            (('wire', 'cord', 'joint'), ('fnaf1wirebump', 'wire')),
            (('bow', 'tie'), ('bowtie', 'bow')),
            (('eye', 'iris', 'pupil', 'glow'), ('eye', 'darkeye')),
            (('suit', 'arm', 'leg', 'ear', 'mask', 'pelvis', 'foot', 'hand', 'spine', 'body'), ('suit_dark', 'suit', 'body'))
        ]

        matched_count = 0
        for s in self.model.submeshes:
            name_l = s.name.lower()
            mat_l = s.material.name.lower() if s.material else ""
            combo = f"{name_l}_{mat_l}"

            matched_path = None
            for stem, path in real_tex.items():
                if stem in name_l or stem in mat_l or any(p == stem for p in name_l.split("_")):
                    matched_path = path
                    break

            if not matched_path:
                for kw_list, target_stems in rules:
                    if any(k in combo for k in kw_list):
                        for ts in target_stems:
                            if ts in real_tex:
                                matched_path = real_tex[ts]
                                break
                            if f"{ts}.png" in real_tex:
                                matched_path = real_tex[f"{ts}.png"]
                                break
                    if matched_path:
                        break

            if matched_path:
                if not s.material:
                    s.material = MeshMaterial(f"{s.name}_mat")
                s.material.set_texture("diffuse", matched_path)
                matched_count += 1

        self._sync_submeshes_from_model()
        self._sync_textures_from_model()
        self.update_code_preview()
        self.needs_redraw = True
        self._show_info(
            "Akıllı Eşleme Tamamlandı",
            f"Toplam {matched_count} parçanın dokusu klasördeki görsellerle otomatik ve hatasız eşleştirildi!"
        )

    def launch_gpu_preview(self):
        """Launches standalone hardware-accelerated OpenGL preview window."""
        import subprocess
        if not self.current_model_path:
            self._show_info("Uyarı", "Lütfen önce bir model dosyası açın.")
            return
        try:
            viewer_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gl_viewer.py")
            subprocess.Popen([sys.executable, viewer_script, self.current_model_path])
        except Exception as e:
            self._show_error("GPU Önizleme Hatası", f"Donanım hızlandırmalı OpenGL penceresi açılamadı:\n{e}")

    def _sync_textures_from_model(self):
        """Synchronizes texture slots from active model into UI."""
        if not self.model:
            return
        m_textures = self.model.get_textures()
        for slot, var in self.slot_vars.items():
            var.set(m_textures.get(slot, ""))

        # Also add any custom slots found in model
        for slot, path in m_textures.items():
            if slot not in self.slot_vars:
                self._create_texture_slot_row(self.slots_inner_frame, slot, f"Özel Slot ({slot})", "#e5c07b")
                self.slot_vars[slot].set(path)

    def _sync_materials_from_model(self):
        """Synchronizes material properties from model into sliders."""
        if not self.model:
            return
        mat = next((m for m in self.model.materials.values()), None)
        if mat:
            col = mat.diffuse_color
            hex_c = f"#{int(col[0]*255):02x}{int(col[1]*255):02x}{int(col[2]*255):02x}"
            self.color_swatch.config(bg=hex_c)
            self.diffuse_color = [float(col[0]), float(col[1]), float(col[2])]
            self.metallic_val.set(mat.metallic)
            self.roughness_val.set(mat.roughness)
            self.emission_val.set(mat.emission)

    def _sync_animations_from_model(self):
        """Synchronizes animations into the treeview."""
        self.tree_anims.delete(*self.tree_anims.get_children())
        if not self.model:
            return
        for name, clip in self.model.animations.items():
            dur_str = f"{clip.duration:.2f}s"
            ch_count = len(clip.channels)
            self.tree_anims.insert("", tk.END, text=name, values=(dur_str, ch_count))

        # Select first animation if present
        children = self.tree_anims.get_children()
        if children:
            self.tree_anims.selection_set(children[0])
            first_name = self.tree_anims.item(children[0])["text"]
            self._select_animation(first_name)

    # ==========================================================================
    # 7. DOKU İŞLEMLERİ (Multi-Texture Operations)
    # ==========================================================================

    def browse_texture_for_slot(self, slot_key: str):
        """Selects an image for a specific PBR texture slot."""
        path = filedialog.askopenfilename(
            title=f"'{slot_key.upper()}' İçin Doku Seç",
            filetypes=[
                ("Görsel & Dokular", "*.png *.jpg *.jpeg *.bmp *.tga *.dds *.webp *.tif"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if path:
            self.slot_vars[slot_key].set(path)
            if self.model:
                self.model.add_texture(slot_key, path)
            self.update_code_preview()

    def clear_texture_slot(self, slot_key: str):
        """Clears a texture slot."""
        self.slot_vars[slot_key].set("")
        if self.model and slot_key in self.model.textures:
            del self.model.textures[slot_key]
        self.update_code_preview()

    def _on_texture_manual_change(self, slot_key: str):
        val = self.slot_vars[slot_key].get().strip()
        if self.model and val:
            self.model.add_texture(slot_key, val)
        self.update_code_preview()

    def auto_scan_all_textures(self):
        """Scans the model's directory and assigns all discovered companion textures."""
        if not self.model or not self.current_model_path:
            self._show_info("Tarama", "Önce bir model dosyası açmalısınız.")
            return

        base_dir = os.path.dirname(os.path.abspath(self.current_model_path))
        attached = self.model.scan_and_attach_textures(base_dir)
        self._sync_textures_from_model()
        self.update_code_preview()
        self._show_info(
            "Doku Taraması Başarılı",
            f"Model klasörü tarandı!\nToplam {len(attached)} adet PBR dokusu otomatik bağlandı."
        )

    def add_custom_texture_slot_dialog(self):
        """Prompts for custom slot name."""
        import tkinter.simpledialog as simpledialog
        slot_name = simpledialog.askstring("Yeni Doku Slotu", "Özel doku slot adını girin (Örn: lightmap, mask_1):", parent=self.win)
        if slot_name:
            clean = slot_name.strip().lower()
            if clean not in self.slot_vars:
                self._create_texture_slot_row(self.slots_inner_frame, clean, f"Özel Slot ({clean})", "#e5c07b")

    def pick_diffuse_color(self):
        """Color picker for model diffuse tint."""
        curr_hex = self.color_swatch.cget("bg")
        col = colorchooser.askcolor(curr_hex, title="3D Model Ana Rengini Seç", parent=self.win)
        if col and col[0]:
            r, g, b = [c / 255.0 for c in col[0]]
            self.diffuse_color = [r, g, b]
            self.color_swatch.config(bg=col[1])
            if self.model:
                self.model.set_color(r, g, b)
            self.update_code_preview()

    def _on_material_slider_change(self):
        """Updates PBR material values on model."""
        if not self.model:
            return
        self.model.set_material_pbr(
            metallic=self.metallic_val.get(),
            roughness=self.roughness_val.get(),
            emission=self.emission_val.get()
        )
        self.update_code_preview()

    # ==========================================================================
    # 8. ANİMASYON OYNATMA & ZAMAN ÇİZELGESİ
    # ==========================================================================

    def _on_anim_select(self, event=None):
        selected = self.tree_anims.selection()
        if not selected:
            return
        anim_name = self.tree_anims.item(selected[0])["text"]
        self._select_animation(anim_name)

    def _select_animation(self, anim_name: str):
        if not self.model:
            return
        clip = self.model.animations.get(anim_name)
        if clip:
            self.active_animation_name = anim_name
            self.clip_duration = max(0.05, clip.duration)
            self.scale_timeline.config(to=self.clip_duration)
            self.playback_time = 0.0
            self.model.playback_time = 0.0
            self.model.current_animation = anim_name
            self.lbl_time_status.config(text=f"0.00s / {self.clip_duration:.2f}s")
            self.update_code_preview()

    def play_animation(self):
        if self.model and (self.active_animation_name or getattr(self.model, "animations", None)):
            if not self.active_animation_name and self.model.animations:
                first_name = next(iter(self.model.animations.keys()))
                self._select_animation(first_name)
            self.is_playing = True
            self.model.is_playing = True
            self.model.loop = self.is_looping.get()
            self.model.speed = self.playback_speed
            self.btn_play.config(bg="#1e7e34")
        elif self.skeleton or self.anim_controller:
            self.is_playing = True
            self.btn_play.config(bg="#1e7e34")

    def pause_animation(self):
        self.is_playing = False
        if self.model:
            self.model.is_playing = False
        self.btn_play.config(bg=self.accent_green)

    def stop_animation(self):
        self.is_playing = False
        self.playback_time = 0.0
        if self.model:
            self.model.stop()
            self.model.playback_time = 0.0
        if getattr(self, "anim_controller", None):
            self.anim_controller.playback_time = 0.0
        if hasattr(self, "scale_timeline"):
            self.scale_timeline.set(0.0)
        if hasattr(self, "lbl_time_status"):
            self.lbl_time_status.config(text=f"0.00s / {self.clip_duration:.2f}s")
        self.btn_play.config(bg=self.accent_green)
        self.needs_redraw = True

    def _on_speed_change(self, val):
        self.playback_speed = float(val)
        if self.model:
            self.model.speed = self.playback_speed

    def _on_timeline_scrub(self, val):
        if not self.model or not self.active_animation_name:
            return
        t = float(val)
        self.playback_time = t
        self.model.playback_time = t
        self.lbl_time_status.config(text=f"{t:.2f}s / {self.clip_duration:.2f}s")
        # Evaluate pose at scrubbed time
        clip = self.model.animations.get(self.active_animation_name)
        if clip:
            self.model.current_node_transforms = clip.evaluate(t)

    def auto_scan_companion_animations(self):
        """Scans model directory for companion .anim, .json, .bvh, .gltf files."""
        if not self.model or not self.current_model_path:
            return
        base_dir = os.path.dirname(os.path.abspath(self.current_model_path))
        attached = self.model.scan_and_attach_animations(base_dir)
        self._sync_animations_from_model()
        self.update_code_preview()
        self._show_info("Animasyon Taraması", f"Model dizini tarandı!\nToplam {len(attached)} adet animasyon klibi bağlandı.")

    def import_animation_file(self):
        """Manually loads an external animation file into the active model."""
        path = filedialog.askopenfilename(
            title="Animasyon Dosyası Seç",
            filetypes=[
                ("Animasyon Dosyaları", "*.anim *.json *.bvh *.gltf *.glb"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if path and self.model:
            from surascript.engine.suragl.model_loader import load_companion_animation_file
            clips = load_companion_animation_file(path)
            for c in clips:
                self.model.add_animation(c)
            self._sync_animations_from_model()
            self.update_code_preview()
            self._show_info("Başarılı", f"{len(clips)} adet animasyon eklendi.")

    # ==========================================================================
    # 9. 3D VIEWPORT RENDERING & ORBIT CONTROLS
    # ==========================================================================

    def _init_viewport_events(self):
        self.canvas_3d.bind("<Button-1>", self._on_mouse_down_left)
        self.canvas_3d.bind("<Button-3>", self._on_mouse_down_right)
        self.canvas_3d.bind("<B1-Motion>", self._on_mouse_drag_left)
        self.canvas_3d.bind("<B3-Motion>", self._on_mouse_drag_right)
        self.canvas_3d.bind("<ButtonRelease-1>", self._on_mouse_release)
        self.canvas_3d.bind("<ButtonRelease-3>", self._on_mouse_release)
        self.canvas_3d.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas_3d.bind("<Motion>", self._on_mouse_motion)
        self.canvas_3d.bind("<Configure>", lambda e: setattr(self, "needs_redraw", True))

        # Industry-Standard Sculpting Shortcuts (Blender / ZBrush style)
        self.win.bind("<KeyPress-Shift_L>", self._on_shift_press)
        self.win.bind("<KeyPress-Shift_R>", self._on_shift_press)
        self.win.bind("<KeyRelease-Shift_L>", self._on_shift_release)
        self.win.bind("<KeyRelease-Shift_R>", self._on_shift_release)
        self.win.bind("<bracketleft>", lambda e: self._adjust_sculpt_radius(-0.05))
        self.win.bind("<bracketright>", lambda e: self._adjust_sculpt_radius(0.05))
        self.win.bind("<Control-z>", self.sculpt_undo)
        self.win.bind("<Control-Z>", self.sculpt_undo)
        self.win.bind("<Control-y>", self.sculpt_redo)
        self.win.bind("<Control-Y>", self.sculpt_redo)

        # Prisma 3D Modeling Shortcuts (Extrude: E, Inset: I, Delete: Del, Gizmo: W/R/S)
        self.win.bind("<e>", lambda e: self._on_prisma_shortcut("extrude"))
        self.win.bind("<E>", lambda e: self._on_prisma_shortcut("extrude"))
        self.win.bind("<i>", lambda e: self._on_prisma_shortcut("inset"))
        self.win.bind("<I>", lambda e: self._on_prisma_shortcut("inset"))
        self.win.bind("<Delete>", lambda e: self._on_prisma_shortcut("delete"))
        self.win.bind("<w>", lambda e: self._on_prisma_shortcut("translate"))
        self.win.bind("<W>", lambda e: self._on_prisma_shortcut("translate"))
        self.win.bind("<r>", lambda e: self._on_prisma_shortcut("rotate"))
        self.win.bind("<R>", lambda e: self._on_prisma_shortcut("rotate"))
        self.win.bind("<s>", lambda e: self._on_prisma_shortcut("scale"))
        self.win.bind("<S>", lambda e: self._on_prisma_shortcut("scale"))

    def _on_prisma_shortcut(self, action: str):
        """Executes Prisma 3D hotkey action if not focused on text inputs."""
        focus = self.win.focus_get()
        if isinstance(focus, (tk.Entry, ttk.Entry, tk.Text)):
            return
        if self.active_tool == "model_edit":
            if action == "extrude":
                self.prisma_extrude_faces()
            elif action == "inset":
                self.prisma_inset_faces()
            elif action == "delete":
                self.prisma_delete_selection()
            elif action == "translate":
                self.prisma_set_gizmo_mode(GIZMO_TRANSLATE)
            elif action == "rotate":
                self.prisma_set_gizmo_mode(GIZMO_ROTATE)
            elif action == "scale":
                self.prisma_set_gizmo_mode(GIZMO_SCALE)

    def _on_shift_press(self, event=None):
        if self.active_tool == "sculpt" and self.sculpt_brush_type != BRUSH_SMOOTH:
            self.sculpt_temp_brush_before_shift = self.sculpt_brush_type
            self._set_sculpt_brush(BRUSH_SMOOTH, remember=False)
            self.needs_redraw = True

    def _on_shift_release(self, event=None):
        if self.sculpt_temp_brush_before_shift is not None:
            self._set_sculpt_brush(self.sculpt_temp_brush_before_shift, remember=False)
            self.sculpt_temp_brush_before_shift = None
            self.needs_redraw = True

    def _adjust_sculpt_radius(self, delta: float):
        curr = self.sculpt_radius.get()
        new_val = max(0.05, min(3.0, round(curr + delta, 2)))
        self.sculpt_radius.set(new_val)
        self.needs_redraw = True

    def _on_mouse_motion(self, event):
        self.brush_cursor_pos = (event.x, event.y)
        if self.active_tool in ("sculpt", "paint"):
            self.needs_redraw = True
        elif self.active_tool == "pose_dc2":
            new_hover = self._find_joint_at_screen(event.x, event.y)
            if new_hover != self.hovered_joint:
                self.hovered_joint = new_hover
                self.needs_redraw = True

    def _on_mouse_release(self, event=None):
        if self.active_tool == "sculpt":
            if getattr(self, "lazy_mouse", None):
                self.lazy_mouse.end_stroke()
            self.last_sculpt_screen_pos = None
            self._update_topology_info()
            self._refresh_sculpt_history_list()
        elif self.active_tool == "model_edit" and not getattr(self, "prisma_dragged_axis", False):
            if event and hasattr(self, "mouse_down_pos"):
                dx = abs(event.x - self.mouse_down_pos[0])
                dy = abs(event.y - self.mouse_down_pos[1])
                # Only clear selection if mouse click was released in empty space without camera drag
                if dx < 5 and dy < 5 and not getattr(self, "prisma_hit_on_down", False):
                    shift_held = bool(event.state & 0x0001) if hasattr(event, "state") else False
                    if not shift_held:
                        self.prisma_state.clear_selection()
                        if self.model and len(self.model.submeshes) > 0:
                            sub = self.model.submeshes[0]
                            self.prisma_state.update_gizmo_center(sub.vertices, sub.indices)
        elif self.active_tool == "paint":
            self.painter_engine.paint_stroke_end()
            self._refresh_uv_canvas()

        self.mouse_dragging = False
        self.active_drag_joint = None
        self.prisma_state.active_axis = None
        self.prisma_dragged_axis = False
        self.needs_redraw = True

    def _on_mouse_down_left(self, event):
        self.mouse_dragging = True
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y
        self.mouse_down_pos = (event.x, event.y)
        self.prisma_dragged_axis = False

        if self.active_tool == "sculpt":
            if self.model and len(self.model.submeshes) > 0:
                sub = self.model.submeshes[0]
                label_name = f"{self.sculpt_brush_type.title()} Dab"
                self.sculpt_history.push_state(
                    sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs,
                    label=label_name
                )
            if self.sculpt_lazy_stabilize.get():
                self.lazy_mouse.leash_radius = float(self.sculpt_lazy_radius.get())
                self.lazy_mouse.smooth_factor = float(self.sculpt_lazy_factor.get())
                self.lazy_mouse.start_stroke(event.x, event.y)
            self.apply_sculpt_stroke(event.x, event.y, is_drag=False)
            self._refresh_sculpt_history_list()
        elif self.active_tool == "model_edit":
            # Check if clicked on 3D gizmo axis first
            axis = self._hit_test_prisma_gizmo(event.x, event.y)
            if axis:
                self.prisma_state.active_axis = axis
                self.prisma_dragged_axis = True
                if self.model and len(self.model.submeshes) > 0:
                    sub = self.model.submeshes[0]
                    self.sculpt_history.push_state(sub.vertices, sub.normals, self.sculpt_vertex_mask, sub.indices, sub.uvs)
            else:
                self.prisma_state.active_axis = None
                shift_held = bool(event.state & 0x0001)
                hit = self._pick_prisma_element(event.x, event.y, toggle=shift_held, clear_on_miss=False)
                self.prisma_hit_on_down = hit
            self.needs_redraw = True
        elif self.active_tool == "paint":
            self.apply_paint_stroke(event.x, event.y, is_drag=False)
        elif self.active_tool == "pose_dc2":
            hit_bone = self._find_joint_at_screen(event.x, event.y)
            if hit_bone:
                self.active_drag_joint = hit_bone
                if self.skeleton:
                    self.skeleton.active_bone_name = hit_bone
                self.needs_redraw = True
            else:
                self.active_drag_joint = None

    def _on_mouse_down_right(self, event):
        self.mouse_dragging = True
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y

    def _on_mouse_drag_left(self, event):
        dx = event.x - self.last_mouse_x
        dy = event.y - self.last_mouse_y

        if self.active_tool == "sculpt":
            if self.sculpt_lazy_stabilize.get() and self.lazy_mouse.is_active:
                bpos, moved = self.lazy_mouse.update_cursor(event.x, event.y)
                if moved:
                    self.apply_sculpt_stroke(int(bpos[0]), int(bpos[1]), is_drag=True)
            else:
                self.apply_sculpt_stroke(event.x, event.y, is_drag=True)
        elif self.active_tool == "model_edit":
            if self.prisma_state.active_axis:
                self._drag_prisma_gizmo(dx, dy)
            else:
                self.yaw += dx * 0.012
                self.pitch = max(-1.45, min(1.45, self.pitch + dy * 0.012))
            self.needs_redraw = True
        elif self.active_tool == "paint":
            self.apply_paint_stroke(event.x, event.y, is_drag=True)
        elif self.active_tool == "pose_dc2" and self.active_drag_joint and self.skeleton:
            bone = self.skeleton.bones.get(self.active_drag_joint)
            if bone:
                bone.rotation_euler[0] += dy * 0.02
                bone.rotation_euler[1] += dx * 0.02
                self.skeleton.update_fk_matrices()
                self._apply_skeleton_to_mesh()

                # Sync with active animation mode
                if self.anim_controller.mode == MODE_DRAW_CARTOONS:
                    self.anim_controller.update_active_dc2_pose(self.skeleton.get_pose_dict())
                elif self.anim_controller.mode == MODE_FRAME_BY_FRAME:
                    if 0 <= self.anim_controller.active_fbf_index < len(self.anim_controller.fbf_frames):
                        self.anim_controller.fbf_frames[self.anim_controller.active_fbf_index].pose = self.skeleton.get_pose_dict()

                self._refresh_bones_tree()
                self.needs_redraw = True
        else:
            # Default Camera Orbit
            self.yaw += dx * 0.012
            self.pitch = max(-1.45, min(1.45, self.pitch + dy * 0.012))
            self.needs_redraw = True

        self.last_mouse_x = event.x
        self.last_mouse_y = event.y

    def _find_joint_at_screen(self, screen_x: int, screen_y: int, radius: float = 14.0) -> Optional[str]:
        """Finds the bone joint closest to screen_x, screen_y within pixel radius."""
        if not self.skeleton:
            return None
        w = self.canvas_3d.winfo_width()
        h = self.canvas_3d.winfo_height()
        if w < 10 or h < 10:
            return None

        joint_positions = self.skeleton.get_current_joint_positions()
        closest_bone = None
        closest_d_sq = radius * radius

        for b_name, (h_pos, t_pos) in joint_positions.items():
            pts = np.array([h_pos, t_pos], dtype=np.float32)
            proj = self._project_points(pts, w, h)
            # Check tail first (the control handle), then head
            for p in [proj[1], proj[0]]:
                if p[2] > 0.2:
                    dx = p[0] - screen_x
                    dy = p[1] - screen_y
                    d_sq = dx * dx + dy * dy
                    if d_sq < closest_d_sq:
                        closest_d_sq = d_sq
                        closest_bone = b_name

        return closest_bone

    def _apply_skeleton_to_mesh(self):
        """Applies current skeleton pose to mesh via Linear Blend Skinning (LBS)."""
        if (
            self.model
            and len(self.model.submeshes) > 0
            and self.skeleton
            and self.base_vertices_cache is not None
            and self.skin_bone_indices is not None
        ):
            sub = self.model.submeshes[0]
            new_v = deform_mesh_linear_blend(
                self.base_vertices_cache,
                self.skin_bone_indices,
                self.skin_bone_weights,
                self.skeleton
            )
            sub.vertices = new_v
            sub.normals = sub._calculate_normals(new_v, sub.indices)

    def apply_sculpt_stroke(self, screen_x: int, screen_y: int, is_drag: bool = False):
        """Applies sculpting deformation brush centered at the vertex closest to screen click."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        w = self.canvas_3d.winfo_width()
        h = self.canvas_3d.winfo_height()
        if w < 10 or h < 10 or sub.vertex_count == 0:
            return

        # Spacing check for smooth continuous drag strokes
        if is_drag and self.last_sculpt_screen_pos is not None:
            prev_x, prev_y = self.last_sculpt_screen_pos
            dist_mouse = math.hypot(screen_x - prev_x, screen_y - prev_y)
            r_px = max(8, int(self.sculpt_radius.get() * 70.0 / max(0.5, self.cam_dist * 0.3)))
            min_spacing = max(4.0, r_px * float(self.sculpt_spacing.get()))
            if dist_mouse < min_spacing:
                return

        proj = self._project_points(sub.vertices, w, h)
        dx = proj[:, 0] - screen_x
        dy = proj[:, 1] - screen_y
        dist_sq = dx * dx + dy * dy
        closest_idx = int(np.argmin(dist_sq))

        if dist_sq[closest_idx] > 6400:  # Distance > 80px from mesh
            return

        hit_point = sub.vertices[closest_idx]
        self.last_sculpt_screen_pos = (screen_x, screen_y)

        # Dynamic Topology (Dyntopo) execution if enabled
        if self.sculpt_dyntopo_enabled.get() and sub.indices is not None and len(sub.indices) >= 3:
            dv, dn, du, di = apply_dyntopo(
                sub.vertices, sub.normals, sub.uvs, sub.indices,
                hit_point=hit_point,
                radius=self.sculpt_radius.get(),
                detail_size=self.sculpt_dyntopo_detail.get()
            )
            sub.vertices = dv
            sub.normals = dn
            sub.uvs = du
            sub.indices = di
            if self.sculpt_vertex_mask is None or len(self.sculpt_vertex_mask) != len(dv):
                self.sculpt_vertex_mask = np.zeros(len(dv), dtype=np.float32)

        # Calculate 3D drag vector from camera orientation for Snake Hook, Grab, Move & Thumb
        drag_3d = None
        if is_drag:
            mouse_dx = screen_x - self.last_mouse_x
            mouse_dy = screen_y - self.last_mouse_y
            cam_right = np.array([math.cos(self.yaw), 0.0, -math.sin(self.yaw)], dtype=np.float32)
            cam_up = np.array([-math.sin(self.yaw) * math.sin(self.pitch), math.cos(self.pitch), -math.cos(self.yaw) * math.sin(self.pitch)], dtype=np.float32)
            drag_3d = (mouse_dx * 0.015) * cam_right - (mouse_dy * 0.015) * cam_up

        # View direction for Front Face Only
        cam_forward = np.array([
            -math.sin(self.yaw) * math.cos(self.pitch),
            -math.sin(self.pitch),
            -math.cos(self.yaw) * math.cos(self.pitch)
        ], dtype=np.float32)

        # Ensure vertex mask array matches current vertex count
        if self.sculpt_vertex_mask is None or len(self.sculpt_vertex_mask) != sub.vertex_count:
            self.sculpt_vertex_mask = np.zeros(sub.vertex_count, dtype=np.float32)

        res = apply_sculpt_brush(
            vertices=sub.vertices,
            normals=sub.normals,
            hit_point=hit_point,
            brush_type=self.sculpt_brush_type,
            radius=self.sculpt_radius.get(),
            strength=self.sculpt_strength.get(),
            direction=self.sculpt_direction,
            falloff_type=self.sculpt_falloff.get(),
            hardness=self.sculpt_hardness.get(),
            front_face_only=self.sculpt_front_face_only.get(),
            view_direction=cam_forward,
            backface_masking=self.sculpt_backface_masking.get(),
            backface_angle_threshold=self.sculpt_backface_angle.get(),
            mirror_x=self.sculpt_mirror_x.get(),
            mirror_y=self.sculpt_mirror_y.get(),
            mirror_z=self.sculpt_mirror_z.get(),
            radial_symmetry=self.sculpt_radial_sym.get(),
            radial_axis=self.sculpt_radial_axis.get(),
            drag_vector=drag_3d,
            alpha_type=self.sculpt_alpha_type.get(),
            alpha_scale=self.sculpt_alpha_scale.get(),
            vertex_mask=self.sculpt_vertex_mask,
            return_mask=True,
            indices=sub.indices
        )

        if len(res) == 3:
            new_v, new_n, new_mask = res
            self.sculpt_vertex_mask = new_mask
        else:
            new_v, new_n = res

        sub.vertices = new_v
        sub.normals = new_n
        self.base_vertices_cache = new_v.copy()
        self.base_normals_cache = new_n.copy()
        if self.skeleton and self.skin_bone_indices is not None:
            self.auto_skin_mesh()
        self._update_topology_info()
        self.needs_redraw = True

    def apply_paint_stroke(self, screen_x: int, screen_y: int, is_drag: bool = False):
        """Paints directly onto 3D model surface using exact barycentric ray-casting."""
        if not self.model or len(self.model.submeshes) == 0:
            return
        sub = self.model.submeshes[0]
        w = self.canvas_3d.winfo_width()
        h = self.canvas_3d.winfo_height()
        if w < 10 or h < 10 or sub.vertex_count == 0 or len(sub.indices) < 3:
            return

        # Synchronize brush parameters from UI to painter engine
        self.painter_engine.color = self.paint_color_rgba
        self.painter_engine.brush_size = float(self.paint_brush_size.get())
        self.painter_engine.brush_hardness = float(self.paint_brush_hardness.get())
        self.painter_engine.brush_opacity = float(self.paint_brush_opacity.get())
        self.painter_engine.brush_flow = float(self.paint_brush_flow.get())
        self.painter_engine.brush_spacing = float(self.paint_brush_spacing.get())
        self.painter_engine.roughness_val = float(self.paint_roughness_val.get())
        self.painter_engine.metallic_val = float(self.paint_metallic_val.get())
        self.painter_engine.height_val = float(self.paint_height_val.get())
        self.painter_engine.channel_albedo = self.paint_chan_albedo.get()
        self.painter_engine.channel_roughness = self.paint_chan_rough.get()
        self.painter_engine.channel_metallic = self.paint_chan_metal.get()
        self.painter_engine.channel_normal = self.paint_chan_norm.get()
        self.painter_engine.channel_height = self.paint_chan_height.get()
        self.painter_engine.channel_emission = self.paint_chan_emiss.get()
        self.painter_engine.paint_target_mask = (self.paint_target_mode.get() == "mask")

        # 1. Project all vertices to screen space
        verts = sub.vertices
        if self.skeleton and self.skin_bone_indices is not None and self.base_vertices_cache is not None:
            # If rigged/posed, use current deformed vertices
            verts = deform_mesh_linear_blend(self.base_vertices_cache, self.skin_bone_indices, self.skin_bone_weights, self.skeleton)

        proj = self._project_points(verts, w, h)
        indices = sub.indices.reshape(-1, 3)
        uvs = sub.uvs

        p0 = proj[indices[:, 0]]
        p1 = proj[indices[:, 1]]
        p2 = proj[indices[:, 2]]

        # Screen bounding box candidate filter with slight pixel padding
        pad = max(4.0, self.paint_brush_size.get() * 0.25)
        min_x = np.minimum(p0[:, 0], np.minimum(p1[:, 0], p2[:, 0])) - pad
        max_x = np.maximum(p0[:, 0], np.maximum(p1[:, 0], p2[:, 0])) + pad
        min_y = np.minimum(p0[:, 1], np.minimum(p1[:, 1], p2[:, 1])) - pad
        max_y = np.maximum(p0[:, 1], np.maximum(p1[:, 1], p2[:, 1])) + pad

        cand_indices = np.where((screen_x >= min_x) & (screen_x <= max_x) & (screen_y >= min_y) & (screen_y <= max_y))[0]

        hit_u, hit_v = None, None

        if len(cand_indices) > 0:
            x0, y0 = p0[cand_indices, 0], p0[cand_indices, 1]
            x1, y1 = p1[cand_indices, 0], p1[cand_indices, 1]
            x2, y2 = p2[cand_indices, 0], p2[cand_indices, 1]

            # 2D cross product to discard backfacing triangles
            cross_z = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
            front_facing = cross_z > -1e-4

            denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            valid_denom = np.abs(denom) > 1e-6
            safe_denom = np.where(valid_denom, denom, 1.0)

            w0 = ((y1 - y2) * (screen_x - x2) + (x2 - x1) * (screen_y - y2)) / safe_denom
            w1 = ((y2 - y0) * (screen_x - x2) + (x0 - x2) * (screen_y - y2)) / safe_denom
            w2 = 1.0 - w0 - w1

            tol = -0.04
            in_tri = valid_denom & front_facing & (w0 >= tol) & (w1 >= tol) & (w2 >= tol)
            hit_sub = np.where(in_tri)[0]

            if len(hit_sub) > 0:
                actual_cands = cand_indices[hit_sub]
                sw0 = np.clip(w0[hit_sub], 0.0, 1.0)
                sw1 = np.clip(w1[hit_sub], 0.0, 1.0)
                sw2 = np.clip(w2[hit_sub], 0.0, 1.0)
                s_sum = sw0 + sw1 + sw2
                s_sum[s_sum < 1e-6] = 1.0
                sw0 /= s_sum
                sw1 /= s_sum
                sw2 /= s_sum

                depths = sw0 * p0[actual_cands, 2] + sw1 * p1[actual_cands, 2] + sw2 * p2[actual_cands, 2]
                best_k = int(np.argmin(depths))
                best_tri = actual_cands[best_k]

                bw0, bw1, bw2 = float(sw0[best_k]), float(sw1[best_k]), float(sw2[best_k])
                idx0, idx1, idx2 = indices[best_tri]

                if idx0 < len(uvs) and idx1 < len(uvs) and idx2 < len(uvs):
                    u0, u1, u2 = uvs[idx0], uvs[idx1], uvs[idx2]
                    hit_u = float(bw0 * u0[0] + bw1 * u1[0] + bw2 * u2[0]) % 1.0
                    hit_v = float(bw0 * u0[1] + bw1 * u1[1] + bw2 * u2[1]) % 1.0

        # Fallback to nearest vertex if barycentric hit missed slightly at silhouette
        if hit_u is None:
            dx = proj[:, 0] - screen_x
            dy = proj[:, 1] - screen_y
            dist_sq = dx * dx + dy * dy
            closest_idx = int(np.argmin(dist_sq))
            if dist_sq[closest_idx] < 2500 and closest_idx < len(uvs):
                hit_u = float(uvs[closest_idx, 0]) % 1.0
                hit_v = float(uvs[closest_idx, 1]) % 1.0

        if hit_u is not None and hit_v is not None:
            # Eyedropper mode
            if self.painter_engine.tool == TOOL_EYEDROPPER:
                sampled = self.painter_engine.sample_color_at(hit_u, hit_v)
                self.paint_color_rgba = sampled
                self.paint_color_hex = f"#{sampled[0]:02x}{sampled[1]:02x}{sampled[2]:02x}"
                if hasattr(self, "lbl_paint_color_box"):
                    self.lbl_paint_color_box.config(bg=self.paint_color_hex)
                return

            # Apply stroke
            if is_drag:
                self.painter_engine.paint_stroke_to(hit_u, hit_v)
            else:
                self.painter_engine.paint_stroke_start(hit_u, hit_v)

            self.needs_redraw = True
            if hasattr(self, "_refresh_uv_canvas"):
                self._refresh_uv_canvas()

    def _on_mouse_drag_right(self, event):
        dx = event.x - self.last_mouse_x
        dy = event.y - self.last_mouse_y
        scale = max(0.005, self.cam_dist * 0.002)
        self.pan_offset[0] += dx * scale
        self.pan_offset[1] -= dy * scale
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y
        self.needs_redraw = True

    def _on_mouse_wheel(self, event):
        if event.delta > 0:
            self.cam_dist = max(0.5, self.cam_dist * 0.88)
        else:
            self.cam_dist = min(2000.0, self.cam_dist * 1.14)
        self.needs_redraw = True

    def reset_camera(self):
        """Frames model automatically at the center of view."""
        self.yaw = 0.65
        self.pitch = 0.35
        self.pan_offset = [0.0, 0.0]
        if self.model and len(self.model.submeshes) > 0:
            b_min = np.nan_to_num(self.model.bounds_min, nan=0.0)
            b_max = np.nan_to_num(self.model.bounds_max, nan=1.0)
            center = (b_min + b_max) * 0.5
            size = float(np.linalg.norm(b_max - b_min))
            if math.isnan(size) or size < 1e-4:
                size = 2.0
                center = np.array([0.0, 0.8, 0.0], dtype=np.float32)
            self.cam_target = center
            self.cam_dist = max(2.5, min(250.0, size * 1.6))
        else:
            self.cam_target = np.array([0.0, 0.8, 0.0], dtype=np.float32)
            self.cam_dist = 4.5
        self.needs_redraw = True

    def _toggle_grid(self):
        self.show_grid = not self.show_grid
        self.needs_redraw = True

    def _toggle_bounds(self):
        self.show_bounds = not self.show_bounds
        self.needs_redraw = True

    def _on_mode_change(self, event=None):
        val = self.combo_mode.get()
        if "Wireframe" in val:
            self.render_mode = "wireframe"
        elif "Normaller" in val:
            self.render_mode = "normals"
        elif "Noktalar" in val:
            self.render_mode = "points"
        else:
            self.render_mode = "shaded"
        self.needs_redraw = True

    def _project_points(self, points: np.ndarray, w: int, h: int) -> np.ndarray:
        """Transforms 3D world coordinates into screen pixel coordinates."""
        # Translate to camera target + pan
        safe_pts = np.nan_to_num(points, nan=0.0)
        safe_tgt = np.nan_to_num(self.cam_target, nan=0.0)
        rel = safe_pts - safe_tgt
        rel[:, 0] -= self.pan_offset[0]
        rel[:, 1] -= self.pan_offset[1]

        cyaw, syaw = math.cos(self.yaw), math.sin(self.yaw)
        cpitch, spitch = math.cos(self.pitch), math.sin(self.pitch)

        # Orbit Yaw (Y axis)
        x1 = rel[:, 0] * cyaw + rel[:, 2] * syaw
        y1 = rel[:, 1]
        z1 = -rel[:, 0] * syaw + rel[:, 2] * cyaw

        # Orbit Pitch (X axis)
        x2 = x1
        y2 = y1 * cpitch - z1 * spitch
        z2 = y1 * spitch + z1 * cpitch + self.cam_dist

        # Protect against clipping through camera plane
        z_safe = np.maximum(z2, 0.1)
        fov_factor = min(w, h) * 0.95

        sx = w * 0.5 + (x2 / z_safe) * fov_factor
        sy = h * 0.5 - (y2 / z_safe) * fov_factor
        sx = np.nan_to_num(sx, nan=w * 0.5)
        sy = np.nan_to_num(sy, nan=h * 0.5)
        z_safe = np.nan_to_num(z_safe, nan=1.0)
        return np.column_stack([sx, sy, z_safe])

    def _render_loop(self):
        """Real-time 3D Viewport Drawing and Animation Advance."""
        if getattr(self, "_closed", False):
            return
        if not getattr(self, "win", None):
            return
        try:
            if not self.win.winfo_exists():
                return
        except Exception:
            return

        dt = 0.033
        if self.is_playing:
            if self.anim_controller and self.skeleton:
                self.anim_controller.playback_time += dt * self.playback_speed
                cur_pose, ghosts = self.anim_controller.get_current_evaluated_pose()
                if cur_pose:
                    self.skeleton.apply_pose_dict(cur_pose)
                    self._apply_skeleton_to_mesh()
                self.playback_time = self.anim_controller.playback_time
                if hasattr(self, "scale_timeline") and not self.scrubbing_timeline:
                    self.scale_timeline.set(self.playback_time % (self.clip_duration or 3.0))
                    self.lbl_time_status.config(text=f"{self.playback_time:.2f}s")
                self.needs_redraw = True

            if self.model and self.active_animation_name:
                self.model.loop = self.is_looping.get()
                self.model.speed = self.playback_speed
                self.model.update(dt)
                self.playback_time = self.model.playback_time
                if not self.scrubbing_timeline and hasattr(self, "scale_timeline"):
                    self.scale_timeline.set(self.playback_time)
                    self.lbl_time_status.config(text=f"{self.playback_time:.2f}s / {self.clip_duration:.2f}s")
                self.needs_redraw = True

        if getattr(self, "needs_redraw", True):
            self._draw_viewport()
            self.needs_redraw = False

        if not getattr(self, "_closed", False):
            try:
                self.render_timer_id = self.win.after(33, self._render_loop)
            except Exception:
                pass

    def _draw_viewport(self):
        """Renders 3D grid, axes, submesh polygons with PBR shading, and bounding boxes."""
        canvas = self.canvas_3d
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 10:
            return

        canvas.delete("all")

        # 1. Ground Grid
        if self.show_grid:
            grid_lines = []
            grid_extent = 4.0
            step = 1.0
            x_vals = np.arange(-grid_extent, grid_extent + 0.1, step)
            for x in x_vals:
                grid_lines.extend([[x, 0.0, -grid_extent], [x, 0.0, grid_extent]])
            for z in x_vals:
                grid_lines.extend([[-grid_extent, 0.0, z], [grid_extent, 0.0, z]])

            grid_arr = np.array(grid_lines, dtype=np.float32)
            proj_grid = self._project_points(grid_arr, w, h)
            for i in range(0, len(proj_grid), 2):
                if proj_grid[i, 2] > 0.2 and proj_grid[i + 1, 2] > 0.2:
                    canvas.create_line(
                        proj_grid[i, 0], proj_grid[i, 1],
                        proj_grid[i + 1, 0], proj_grid[i + 1, 1],
                        fill="#26262a"
                    )

        # 2. Coordinate Tripod Axes (RGB: X=Red, Y=Green, Z=Blue)
        if self.show_axes:
            axes_pts = np.array([
                [0.0, 0.0, 0.0], [1.2, 0.0, 0.0],  # X (Red)
                [0.0, 0.0, 0.0], [0.0, 1.2, 0.0],  # Y (Green)
                [0.0, 0.0, 0.0], [0.0, 0.0, 1.2],  # Z (Blue)
            ], dtype=np.float32)
            proj_axes = self._project_points(axes_pts, w, h)
            # X
            canvas.create_line(proj_axes[0, 0], proj_axes[0, 1], proj_axes[1, 0], proj_axes[1, 1], fill="#e06c75", width=2)
            canvas.create_text(proj_axes[1, 0] + 6, proj_axes[1, 1], text="X", fill="#e06c75", font=("Segoe UI", 7, "bold"))
            # Y
            canvas.create_line(proj_axes[2, 0], proj_axes[2, 1], proj_axes[3, 0], proj_axes[3, 1], fill="#98c379", width=2)
            canvas.create_text(proj_axes[3, 0], proj_axes[3, 1] - 8, text="Y", fill="#98c379", font=("Segoe UI", 7, "bold"))
            # Z
            canvas.create_line(proj_axes[4, 0], proj_axes[4, 1], proj_axes[5, 0], proj_axes[5, 1], fill="#61afef", width=2)
            canvas.create_text(proj_axes[5, 0] + 6, proj_axes[5, 1], text="Z", fill="#61afef", font=("Segoe UI", 7, "bold"))

        if not self.model or len(self.model.submeshes) == 0:
            return

        # 2.5 Onion Skinning Ghost Meshes (Draw Cartoons 2 & Frame by Frame)
        if (
            self.anim_controller.onion_skin_enabled
            and self.model
            and len(self.model.submeshes) > 0
            and self.skeleton
            and self.base_vertices_cache is not None
            and self.skin_bone_indices is not None
        ):
            _, ghosts = self.anim_controller.get_current_evaluated_pose()
            if ghosts:
                orig_pose = self.skeleton.get_pose_dict()
                ghost_colors = [self.anim_controller.onion_skin_prev_color, self.anim_controller.onion_skin_next_color]
                for g_idx, g_pose in enumerate(ghosts):
                    if not g_pose:
                        continue
                    g_col = ghost_colors[g_idx % len(ghost_colors)]
                    self.skeleton.apply_pose_dict(g_pose)
                    ghost_verts = deform_mesh_linear_blend(self.base_vertices_cache, self.skin_bone_indices, self.skin_bone_weights, self.skeleton)
                    proj_g = self._project_points(ghost_verts, w, h)
                    sub = self.model.submeshes[0]
                    indices_g = sub.indices
                    num_tris_g = len(indices_g) // 3
                    g_step = max(1, num_tris_g // 300)
                    for ti in range(0, num_tris_g, g_step):
                        i0, i1, i2 = int(indices_g[ti*3]), int(indices_g[ti*3+1]), int(indices_g[ti*3+2])
                        if i0 < len(proj_g) and i1 < len(proj_g) and i2 < len(proj_g):
                            p0, p1, p2 = proj_g[i0], proj_g[i1], proj_g[i2]
                            if p0[2] > 0.2 and p1[2] > 0.2 and p2[2] > 0.2:
                                canvas.create_polygon(
                                    [p0[0], p0[1], p1[0], p1[1], p2[0], p2[1]],
                                    fill="", outline=g_col, width=1, dash=(2, 2)
                                )
                # Restore original pose
                self.skeleton.apply_pose_dict(orig_pose)
                self._apply_skeleton_to_mesh()

        # 3. Model Submeshes Rendering
        active_transforms = self.model.current_node_transforms if self.model.is_playing else {}
        triangles_to_draw = []

        total_tris = self.model.get_total_triangle_count()
        # Adaptive tri budget for silky smooth 60 FPS while dragging and high-detail when stationary
        tri_budget = 650 if self.mouse_dragging else 1800
        tri_step = max(1, total_tris // tri_budget) if total_tris > tri_budget else 1

        for submesh in self.model.submeshes:
            if submesh.vertex_count == 0 or len(submesh.indices) < 3:
                continue

            verts = submesh.vertices
            # Apply skeletal/node animated transformation if available
            node_key = submesh.node_name or submesh.name
            if node_key in active_transforms:
                trans_map = active_transforms[node_key]
                if "translation" in trans_map:
                    verts = verts + trans_map["translation"]

            proj = self._project_points(verts, w, h)
            indices = submesh.indices
            normals = submesh.normals
            mat = submesh.material or MeshMaterial()
            mat_col = mat.diffuse_color

            is_selected = (
                self.selected_submesh_name is not None
                and submesh.name.lower() == self.selected_submesh_name.lower()
            )

            # Process Triangles with adaptive step for silky-smooth 60 FPS
            num_tris = len(indices) // 3
            for ti in range(0, num_tris, tri_step):
                idx0 = int(indices[ti * 3])
                idx1 = int(indices[ti * 3 + 1])
                idx2 = int(indices[ti * 3 + 2])

                if idx0 >= len(proj) or idx1 >= len(proj) or idx2 >= len(proj):
                    continue

                p0 = proj[idx0]
                p1 = proj[idx1]
                p2 = proj[idx2]

                # Backface & depth culling
                avg_depth = float((p0[2] + p1[2] + p2[2]) / 3.0)
                if avg_depth < 0.2:
                    continue

                # 2D cross product for winding / front-facing check
                e1x, e1y = p1[0] - p0[0], p1[1] - p0[1]
                e2x, e2y = p2[0] - p0[0], p2[1] - p0[1]
                cross_z = e1x * e2y - e1y * e2x

                # Precalculated normal for fast lighting
                if idx0 < len(normals):
                    norm = normals[idx0]
                else:
                    norm = np.array([0.0, 1.0, 0.0], dtype=np.float32)

                uv_center = None
                if submesh.uvs is not None and len(submesh.uvs) > max(idx0, idx1, idx2):
                    uv0 = submesh.uvs[idx0]
                    uv1 = submesh.uvs[idx1]
                    uv2 = submesh.uvs[idx2]
                    uv_center = (
                        (float(uv0[0]) + float(uv1[0]) + float(uv2[0])) / 3.0,
                        (float(uv0[1]) + float(uv1[1]) + float(uv2[1])) / 3.0
                    )

                triangles_to_draw.append({
                    "depth": avg_depth,
                    "cross": cross_z,
                    "pts": [(float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1]))],
                    "norm": norm,
                    "col": mat_col,
                    "uv": uv_center,
                    "tri_index": ti,
                    "indices": (idx0, idx1, idx2),
                    "has_texture": mat.has_texture("diffuse"),
                    "is_selected": is_selected
                })

        # Texture Composite Cache for Real-Time 3D Viewport Rendering
        tex_arr = None
        tex_h, tex_w = 0, 0
        if hasattr(self, "painter_engine") and self.painter_engine and self.painter_engine.layers:
            tex_arr = self.painter_engine.get_composite_numpy()
            if tex_arr is not None and len(tex_arr.shape) == 3:
                tex_h, tex_w = tex_arr.shape[0], tex_arr.shape[1]

        # Depth Sort (Painter's Algorithm: Furthest first)
        triangles_to_draw.sort(key=lambda t: t["depth"], reverse=True)

        for tri in triangles_to_draw:
            pts = tri["pts"]
            poly_coords = [pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1]]
            if any(math.isnan(c) or math.isinf(c) for c in poly_coords):
                continue

            is_sel = tri.get("is_selected", False)
            ti_idx = tri.get("tri_index", -1)
            is_prisma_face_sel = (self.active_tool == "model_edit" and ti_idx in self.prisma_state.selected_faces)
            if is_prisma_face_sel:
                # Radiant cyan highlight for Prisma 3D selected face
                canvas.create_polygon(poly_coords, fill="#00d2ff", outline="#ffffff", width=2)
                continue
            if self.render_mode == "wireframe":
                outline_c = "#ffd700" if is_sel else "#4ec9b0"
                width_c = 2 if is_sel else 1
                canvas.create_polygon(poly_coords, fill="", outline=outline_c, width=width_c)
            elif self.render_mode == "points":
                fill_c = "#ffd700" if is_sel else "#4ec9b0"
                for px, py in pts:
                    canvas.create_oval(px - 1, py - 1, px + 1, py + 1, fill=fill_c, outline="")
            elif self.render_mode == "normals" or (self.active_tool == "sculpt" and self.sculpt_shading_mode.get() == "normals"):
                n = tri["norm"]
                nr = int((n[0] * 0.5 + 0.5) * 255)
                ng = int((n[1] * 0.5 + 0.5) * 255)
                nb = int((n[2] * 0.5 + 0.5) * 255)
                hex_n = f"#{nr:02x}{ng:02x}{nb:02x}"
                edge_n = "#ffd700" if is_sel else ("#111111" if not self.sculpt_show_wireframe_overlay.get() else "#000000")
                canvas.create_polygon(poly_coords, fill=hex_n, outline=edge_n, width=2 if is_sel else 1)
            else:
                # Shaded Mode (Matcaps or PBR)
                n = tri["norm"]
                diff = max(0.0, float(np.dot(n, self.light_dir)))

                # Determine base clay color from sculpt matcap shading mode
                if self.active_tool == "sculpt":
                    sm = self.sculpt_shading_mode.get()
                    if sm == "clay_red":
                        # Classic Terracotta / Red Wax Matcap (ZBrush default)
                        col = [0.74, 0.30, 0.23]
                        ambient = 0.32
                        intensity = min(1.0, ambient + diff * 0.68)
                    elif sm == "clay_grey":
                        # Studio Matte Grey Clay (Blender sculpt default)
                        col = [0.58, 0.58, 0.60]
                        ambient = 0.28
                        intensity = min(1.0, ambient + diff * 0.72)
                    elif sm == "clay_green":
                        # Jade / Green Wax
                        col = [0.26, 0.55, 0.44]
                        ambient = 0.30
                        intensity = min(1.0, ambient + diff * 0.70)
                    else:
                        col = tri["col"]
                        ambient = 0.28
                        intensity = min(1.0, ambient + diff * 0.72)
                else:
                    col = tri["col"]
                    ambient = 0.28
                    intensity = min(1.0, ambient + diff * 0.72)

                # Substance 3D Texture sampling from UV coordinates
                if tex_arr is not None and tri.get("uv") is not None and self.active_tool != "sculpt":
                    u_c, v_c = tri["uv"]
                    u_clamped = max(0.0, min(1.0, float(u_c) % 1.0))
                    v_clamped = max(0.0, min(1.0, float(v_c) % 1.0))
                    tx = int(u_clamped * (tex_w - 1))
                    ty = int((1.0 - v_clamped) * (tex_h - 1))
                    if 0 <= ty < tex_h and 0 <= tx < tex_w:
                        px_samp = tex_arr[ty, tx]
                        alpha_f = float(px_samp[3]) / 255.0
                        if alpha_f > 0.01:
                            col_tex = px_samp[:3] / 255.0
                            col = col_tex * alpha_f + np.array(col, dtype=np.float32) * (1.0 - alpha_f)

                cr = int(col[0] * intensity * 255)
                cg = int(col[1] * intensity * 255)
                cb = int(col[2] * intensity * 255)

                # Check for vertex mask freeze tinting
                if self.active_tool == "sculpt" and self.sculpt_vertex_mask is not None and "indices" in tri:
                    i0, i1, i2 = tri["indices"]
                    if i0 < len(self.sculpt_vertex_mask) and i1 < len(self.sculpt_vertex_mask) and i2 < len(self.sculpt_vertex_mask):
                        avg_mask = float((self.sculpt_vertex_mask[i0] + self.sculpt_vertex_mask[i1] + self.sculpt_vertex_mask[i2]) / 3.0)
                        if avg_mask > 0.05:
                            # Dark frozen purple / charcoal tint
                            mf = min(1.0, avg_mask * 1.3)
                            cr = int(cr * (1.0 - mf * 0.75) + 35 * mf)
                            cg = int(cg * (1.0 - mf * 0.75) + 25 * mf)
                            cb = int(cb * (1.0 - mf * 0.75) + 48 * mf)

                if is_sel:
                    # Highlight selected submesh with radiant golden border & warm tint
                    cr = min(255, max(0, int(cr * 0.85 + 40)))
                    cg = min(255, max(0, int(cg * 0.85 + 30)))
                    cb = min(255, max(0, int(cb * 0.85)))
                    hex_fill = f"#{cr:02x}{cg:02x}{cb:02x}"
                    edge_col = "#ffd700"
                    canvas.create_polygon(poly_coords, fill=hex_fill, outline=edge_col, width=2)
                else:
                    hex_fill = f"#{min(255, max(0, cr)):02x}{min(255, max(0, cg)):02x}{min(255, max(0, cb)):02x}"
                    if self.sculpt_show_wireframe_overlay.get():
                        edge_col = "#151515"
                    else:
                        edge_col = f"#{max(0, cr - 35):02x}{max(0, cg - 35):02x}{max(0, cb - 35):02x}"
                    canvas.create_polygon(poly_coords, fill=hex_fill, outline=edge_col, width=1)

        # 4. Bounding Box AABB
        if self.show_bounds and self.model:
            b_min = np.nan_to_num(self.model.bounds_min, nan=0.0)
            b_max = np.nan_to_num(self.model.bounds_max, nan=1.0)
            corners = np.array([
                [b_min[0], b_min[1], b_min[2]], [b_max[0], b_min[1], b_min[2]],
                [b_max[0], b_max[1], b_min[2]], [b_min[0], b_max[1], b_min[2]],
                [b_min[0], b_min[1], b_max[2]], [b_max[0], b_min[1], b_max[2]],
                [b_max[0], b_max[1], b_max[2]], [b_min[0], b_max[1], b_max[2]],
            ], dtype=np.float32)
            pc = self._project_points(corners, w, h)
            edges = [
                (0, 1), (1, 2), (2, 3), (3, 0),
                (4, 5), (5, 6), (6, 7), (7, 4),
                (0, 4), (1, 5), (2, 6), (3, 7)
            ]
            for e0, e1 in edges:
                if pc[e0, 2] > 0.2 and pc[e1, 2] > 0.2:
                    canvas.create_line(pc[e0, 0], pc[e0, 1], pc[e1, 0], pc[e1, 1], fill="#e5c07b", dash=(3, 3))

        # 5. Skeletal Bones & Joint Control Handles Rendering
        if self.show_skeleton.get() and self.skeleton:
            joint_pos = self.skeleton.get_current_joint_positions()
            for b_name, (h_pos, t_pos) in joint_pos.items():
                pts = np.array([h_pos, t_pos], dtype=np.float32)
                proj = self._project_points(pts, w, h)
                if proj[0, 2] > 0.2 and proj[1, 2] > 0.2:
                    bone = self.skeleton.bones.get(b_name)
                    is_active = (b_name == self.skeleton.active_bone_name or b_name == self.active_drag_joint)
                    is_hovered = (b_name == self.hovered_joint)

                    line_c = "#ffeb3b" if is_active else ("#00e676" if is_hovered else (bone.color if bone else "#4ec9b0"))
                    line_w = 4 if is_active else (3 if is_hovered else 2)

                    # Bone spine line
                    canvas.create_line(proj[0, 0], proj[0, 1], proj[1, 0], proj[1, 1], fill=line_c, width=line_w)

                    # Tail Joint Control Handle (circle)
                    r_tail = 8 if is_active else (7 if is_hovered else 5)
                    fill_tail = "#ffeb3b" if is_active else ("#ff9800" if is_hovered else "#29b6f6")
                    canvas.create_oval(
                        proj[1, 0] - r_tail, proj[1, 1] - r_tail,
                        proj[1, 0] + r_tail, proj[1, 1] + r_tail,
                        fill=fill_tail, outline="#ffffff", width=1
                    )

                    # Head Joint pivot (small circle)
                    r_head = 4
                    canvas.create_oval(
                        proj[0, 0] - r_head, proj[0, 1] - r_head,
                        proj[0, 0] + r_head, proj[0, 1] + r_head,
                        fill="#00e676", outline="#ffffff", width=1
                    )

        # 5.5 Prisma 3D Selection Overlay & 3D RGB Transform Gizmo
        if self.active_tool == "model_edit" and self.model and len(self.model.submeshes) > 0:
            sub = self.model.submeshes[0]
            # Draw glowing vertices in vertex selection mode
            if self.prisma_state.select_mode == SELECT_VERTEX:
                proj_v = self._project_points(sub.vertices, w, h)
                for vi in range(len(proj_v)):
                    if proj_v[vi, 2] > 0.2:
                        vx, vy = proj_v[vi, 0], proj_v[vi, 1]
                        if vi in self.prisma_state.selected_verts:
                            canvas.create_oval(vx - 5, vy - 5, vx + 5, vy + 5, fill="#ffd700", outline="#ffffff", width=2)
                        else:
                            canvas.create_oval(vx - 2, vy - 2, vx + 2, vy + 2, fill="#00e5ff", outline="")

            # Draw highlighted edges in edge selection mode
            elif self.prisma_state.select_mode == SELECT_EDGE and self.prisma_state.selected_edges:
                proj_v = self._project_points(sub.vertices, w, h)
                for ea, eb in self.prisma_state.selected_edges:
                    if ea < len(proj_v) and eb < len(proj_v):
                        if proj_v[ea, 2] > 0.2 and proj_v[eb, 2] > 0.2:
                            canvas.create_line(
                                proj_v[ea, 0], proj_v[ea, 1], proj_v[eb, 0], proj_v[eb, 1],
                                fill="#ffd700", width=4
                            )

            # Draw 3D Transform Gizmo at selection center
            c_3d = self.prisma_state.gizmo_center
            gizmo_len = 1.0
            gizmo_pts = np.array([
                c_3d,
                c_3d + np.array([gizmo_len, 0.0, 0.0], dtype=np.float32),  # X
                c_3d + np.array([0.0, gizmo_len, 0.0], dtype=np.float32),  # Y
                c_3d + np.array([0.0, 0.0, gizmo_len], dtype=np.float32),  # Z
            ], dtype=np.float32)
            proj_g = self._project_points(gizmo_pts, w, h)
            if proj_g[0, 2] > 0.2:
                gcx, gcy = proj_g[0, 0], proj_g[0, 1]
                act = self.prisma_state.active_axis

                # X Axis (Red or Glowing Gold if active)
                col_x = "#ffd700" if act == "x" else "#ff4444"
                w_x = 5 if act == "x" else 3
                if proj_g[1, 2] > 0.2:
                    canvas.create_line(gcx, gcy, proj_g[1, 0], proj_g[1, 1], fill=col_x, width=w_x, arrow=tk.LAST)
                    canvas.create_text(proj_g[1, 0] + 10, proj_g[1, 1], text="X", fill=col_x, font=("Segoe UI", 9, "bold"))

                # Y Axis (Green or Glowing Gold if active)
                col_y = "#ffd700" if act == "y" else "#00e676"
                w_y = 5 if act == "y" else 3
                if proj_g[2, 2] > 0.2:
                    canvas.create_line(gcx, gcy, proj_g[2, 0], proj_g[2, 1], fill=col_y, width=w_y, arrow=tk.LAST)
                    canvas.create_text(proj_g[2, 0], proj_g[2, 1] - 12, text="Y", fill=col_y, font=("Segoe UI", 9, "bold"))

                # Z Axis (Blue or Glowing Gold if active)
                col_z = "#ffd700" if act == "z" else "#2979ff"
                w_z = 5 if act == "z" else 3
                if proj_g[3, 2] > 0.2:
                    canvas.create_line(gcx, gcy, proj_g[3, 0], proj_g[3, 1], fill=col_z, width=w_z, arrow=tk.LAST)
                    canvas.create_text(proj_g[3, 0] + 10, proj_g[3, 1], text="Z", fill=col_z, font=("Segoe UI", 9, "bold"))

                # Center pivot
                col_c = "#ffffff" if act == "all" else "#ffd700"
                r_c = 7 if act == "all" else 5
                canvas.create_oval(gcx - r_c, gcy - r_c, gcx + r_c, gcy + r_c, fill=col_c, outline="#ffffff", width=1)

            # Prisma HUD
            sel_count = len(self.prisma_state.selected_faces) if self.prisma_state.select_mode in (SELECT_FACE, SELECT_OBJECT) else (
                len(self.prisma_state.selected_edges) if self.prisma_state.select_mode == SELECT_EDGE else len(self.prisma_state.selected_verts)
            )
            hud_p = f"📐 SuraMesh 3D  |  Mod: {self.prisma_state.select_mode.upper()} ({sel_count} seçili)  |  Gizmo: {self.prisma_state.gizmo_mode.upper()}  |  [E: Extrude] [I: Inset] [Del: Sil] [W/R/S: Mod]"
            canvas.create_text(16, 18, text=hud_p, anchor="nw", fill="#4ec9b0", font=("Segoe UI", 9, "bold"))

        # 6. Brush Cursor & Sculpt HUD
        if self.active_tool == "sculpt":
            # HUD overlay on top-left of canvas
            brush_names = {
                BRUSH_PUSH_PULL: "🖐️ İt/Çek (Clay)", BRUSH_CLAY_STRIPS: "🥖 Kil Şeritleri",
                BRUSH_GRAB: "✊ Yakala (Grab)", BRUSH_SMOOTH: "🌊 Yumuşat (Smooth)",
                BRUSH_INFLATE: "🎈 Şişir (Inflate)", BRUSH_FLATTEN: "🧊 Düzleştir (Flatten)",
                BRUSH_PINCH: "🤏 Kıstır (Pinch)", BRUSH_CREASE: "⚡ Kırışık (Crease)",
                BRUSH_SNAKE_HOOK: "🐍 Yılan Kancası", BRUSH_TWIST: "🌀 Girdap (Twist)",
                BRUSH_THUMB: "🧽 Başparmak", BRUSH_MASK: "🎭 Maskele",
            }
            b_name = brush_names.get(self.sculpt_brush_type, self.sculpt_brush_type)
            dir_str = "Kabart (+)" if self.sculpt_direction > 0 else "Oy (-)"
            hud_text = f"🗿 {b_name} [{dir_str}]  |  R: {self.sculpt_radius.get():.2f}  |  S: {self.sculpt_strength.get():.2f}"
            if self.sculpt_mirror_x.get():
                hud_text += "  |  Ayna: X"
            if self.sculpt_radial_sym.get() > 1:
                hud_text += f" (Radyal {self.sculpt_radial_sym.get()}x)"
            if self.sculpt_temp_brush_before_shift:
                hud_text += "  |  🌊 [SHIFT: YUMUŞATMA AKTİF]"
            canvas.create_text(16, 18, text=hud_text, anchor="nw", fill="#e5c07b", font=("Segoe UI", 9, "bold"))

        if self.brush_cursor_pos and self.active_tool in ("sculpt", "paint"):
            cx, cy = self.brush_cursor_pos
            if self.active_tool == "sculpt":
                r_px = max(10, min(150, int(self.sculpt_radius.get() * 70.0 / max(0.5, self.cam_dist * 0.3))))
                c_col = "#e06c75" if self.sculpt_direction > 0 else "#61afef"
                if self.sculpt_brush_type == BRUSH_MASK:
                    c_col = "#c678dd"
                elif self.sculpt_brush_type == BRUSH_SMOOTH:
                    c_col = "#98c379"

                # LazyMouse leash tether line & anchor drawing
                if getattr(self, "sculpt_lazy_stabilize", None) and self.sculpt_lazy_stabilize.get() and getattr(self, "lazy_mouse", None) and self.lazy_mouse.is_active:
                    bx, by = int(self.lazy_mouse.brush_pos[0]), int(self.lazy_mouse.brush_pos[1])
                    # Draw elastic tether line from cursor to trailing brush center
                    canvas.create_line(cx, cy, bx, by, fill="#e06c75", width=2, dash=(4, 3))
                    # Draw leash lead cursor dot
                    canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#e5c07b", outline="white")
                    # Draw primary brush circle centered at lazy brush position
                    canvas.create_oval(bx - r_px, by - r_px, bx + r_px, by + r_px, outline=c_col, width=2)
                    # Hardness inner circle if hardness > 0
                    if float(self.sculpt_hardness.get()) > 0.05:
                        hr_px = max(4, int(r_px * float(self.sculpt_hardness.get())))
                        canvas.create_oval(bx - hr_px, by - hr_px, bx + hr_px, by + hr_px, outline=c_col, width=1, dash=(2, 2))
                    # Mirrored circle
                    if self.sculpt_mirror_x.get():
                        sym_bx = w - bx
                        canvas.create_oval(sym_bx - r_px, by - r_px, sym_bx + r_px, by + r_px, outline="#e5c07b", width=1, dash=(2, 2))
                else:
                    # Standard primary brush circle
                    canvas.create_oval(cx - r_px, cy - r_px, cx + r_px, cy + r_px, outline=c_col, width=2, dash=(3, 2))
                    # Hardness inner circle if hardness > 0
                    if float(self.sculpt_hardness.get()) > 0.05:
                        hr_px = max(4, int(r_px * float(self.sculpt_hardness.get())))
                        canvas.create_oval(cx - hr_px, cy - hr_px, cx + hr_px, cy + hr_px, outline=c_col, width=1, dash=(2, 2))
                    # Symmetry Mirror Indicator Circle if mirror_x is enabled
                    if self.sculpt_mirror_x.get():
                        sym_cx = w - cx
                        canvas.create_oval(sym_cx - r_px, cy - r_px, sym_cx + r_px, cy + r_px, outline="#e5c07b", width=1, dash=(2, 2))
            else:
                r_px = max(4, int(self.paint_brush_size.get() * 0.75))
                c_col = self.paint_color_hex
                canvas.create_oval(cx - r_px, cy - r_px, cx + r_px, cy + r_px, outline=c_col, width=2, dash=(3, 2))

    # ==========================================================================
    # 10. KOD ÜRETİMİ VE EDİTÖRE AKTARIM
    # ==========================================================================

    def generate_surascript_code(self) -> str:
        """Generates production-ready SuraScript code based on active model, textures, and animations."""
        if not self.model:
            return "// Model seçilmedi."

        m_id = self.model_instance_id.get().strip() or "hero1"
        rel_path = self.current_model_path or "assets/models/character.blend"
        clean_path = rel_path.replace("\\", "/")

        lines = [
            f"// ==================================================================",
            f"// SURASCRIPT 3D MODEL, ÇOKLU DOKU VE ANİMASYON YAPILANDIRMASI",
            f"// Model ID: {m_id} | Dosya: {os.path.basename(clean_path)}",
            f"// ==================================================================",
            f".model.spawn/{m_id}/{clean_path}/0/0/0"
        ]

        # Textures
        textures = self.model.get_textures()
        if textures:
            lines.append("// PBR Doku Haritaları (Multi-Texture Slots)")
            for slot, path in sorted(textures.items()):
                clean_tex = path.replace("\\", "/")
                lines.append(f".model.texture.set/{m_id}/{slot}/{clean_tex}")

        # Submesh Textures
        submesh_tex_lines = []
        if self.model and self.model.submeshes:
            for s in self.model.submeshes:
                if s.material and s.material.textures:
                    for slot, path in sorted(s.material.textures.items()):
                        clean_tex = path.replace("\\", "/")
                        submesh_tex_lines.append(f".model.submesh.texture/{m_id}/{s.name}/{slot}/{clean_tex}")
        if submesh_tex_lines:
            lines.append("// Parça Bazlı Özel Doku Tanımlamaları (Submesh Textures)")
            lines.extend(submesh_tex_lines)

        # PBR Material
        met = self.metallic_val.get()
        rou = self.roughness_val.get()
        emi = self.emission_val.get()
        lines.append(f".model.set.material/{m_id}/{met:.2f}/{rou:.2f}/{emi:.2f}")

        # Animations
        if self.active_animation_name:
            speed = self.playback_speed
            loop_str = "true" if self.is_looping.get() else "false"
            lines.append(f".model.anim.play/{m_id}/{self.active_animation_name}/{loop_str}/{speed:.1f}")

        return "\n".join(lines) + "\n"

    def update_code_preview(self):
        """Refreshes text area in Code Output tab."""
        code = self.generate_surascript_code()
        self.txt_code.delete("1.0", tk.END)
        self.txt_code.insert("1.0", code)

    def copy_generated_code(self):
        """Copies generated code to Windows clipboard."""
        code = self.generate_surascript_code()
        self.win.clipboard_clear()
        self.win.clipboard_append(code)
        self._show_info("Kopyalandı", "SuraScript kodu panoya kopyalandı!")

    def apply_to_editor_code(self):
        """Directly inserts the generated code snippet into the active SuraScript code editor."""
        code = self.generate_surascript_code()
        if self.on_apply:
            self.on_apply(code)
            self._show_info("Başarılı", "3D Model, Doku ve Animasyon konfigürasyonu ana editör koduna eklendi!")
        else:
            self.copy_generated_code()

    def _on_close(self):
        """Cleans up render timer and closes window."""
        self._closed = True
        if getattr(self, "render_timer_id", None):
            try:
                self.win.after_cancel(self.render_timer_id)
            except Exception:
                pass
            self.render_timer_id = None
        try:
            self.win.destroy()
        except Exception:
            pass


def launch_standalone():
    """Standalone launcher for testing 3D Model Studio independently."""
    root = tk.Tk()
    root.withdraw()
    app = SuraScriptModelEditor(root)
    root.mainloop()


if __name__ == "__main__":
    launch_standalone()
