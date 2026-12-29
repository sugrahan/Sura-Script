"""
SuraGL Next-Generation 3D / Hybrid Hardware-Accelerated Rendering Engine.
Built on Pyglet and modern OpenGL (GLSL 330 Core Profile).
Features:
- Deferred Rendering with G-Buffer (Albedo, Normal, Position/Depth, PBR Material)
- Raymarching & SDF 3D procedural geometry
- Physically Based Rendering (Cook-Torrance BRDF)
- Dynamic point lights with realistic torch flicker and soft distance falloff
- Screen-Space Ambient Occlusion (SSAO)
- Volumetric God Rays (Radial Light Scatter)
- Multi-pass HDR Bloom
- ACES Filmic Tone Mapping
- Dynamic LUT Color Grading (Cyberpunk, Matrix, Noir, Dungeon Amber, Blood Boss)
- Hybrid ASCII Shading Mode (Maps 3D lighting into an interactive ASCII matrix)
"""

import sys
import time
import math
import ctypes
from typing import Optional, Tuple, Dict, List, Union
import numpy as np

import pyglet
pyglet.options['shadow_window'] = False
from pyglet import gl
from pyglet.window import key, mouse

from .camera import Camera3D
from .lighting import LightingEnvironment, PointLight
from .gbuffer import GBuffer, HDRBuffer
from .gl_shaders import SuraGLShaderSuite
from surascript.engine.sura_logger import sura_logger


def patch_pyglet_wgl():
    """
    Applies safety patches to Pyglet's Windows WGL layer to prevent
    MissingFunctionException when wglChoosePixelFormatARB is not exported by the driver,
    and prevents context sharing failures from crashing window creation.
    """
    if sys.platform != 'win32':
        return

    # 1. Safe wrapper for wglext_arb.wglChoosePixelFormatARB
    try:
        import pyglet.gl.wglext_arb as wglext_arb
        from pyglet.gl.lib import MissingFunctionException
        orig_func = getattr(wglext_arb, 'wglChoosePixelFormatARB', None)
        if orig_func and not getattr(wglext_arb, '_surascript_safe_arb', False):
            def _safe_wglChoosePixelFormatARB(*args, **kwargs):
                try:
                    return orig_func(*args, **kwargs)
                except MissingFunctionException:
                    if len(args) >= 6 and hasattr(args[5], 'value'):
                        args[5].value = 0
                    return 0
            wglext_arb.wglChoosePixelFormatARB = _safe_wglChoosePixelFormatARB
            wglext_arb._surascript_safe_arb = True
    except Exception:
        pass

    # 2. Patch Win32Config.match to fall back gracefully to GDI PIXELFORMATDESCRIPTOR
    try:
        import pyglet.gl.win32 as pwin32
        if not getattr(pwin32, '_surascript_patched', False):
            def safe_match(self, canvas):
                try:
                    if gl.gl_info.have_context() and gl.wgl_info.have_extension('WGL_ARB_pixel_format'):
                        res = self._get_arb_pixel_format_matching_configs(canvas)
                        if res:
                            return res
                except Exception:
                    pass
                return self._get_pixel_format_descriptor_matching_configs(canvas)
            pwin32.Win32Config.match = safe_match
            pwin32._surascript_patched = True
    except Exception:
        pass

    # 3. Patch Win32Context.attach and Win32ARBContext.attach to handle "Unable to share contexts"
    try:
        import pyglet.gl.win32 as pwin32
        if not getattr(pwin32, '_surascript_attach_patched', False):
            orig_attach = pwin32.Win32Context.attach
            def safe_attach(self, canvas):
                try:
                    orig_attach(self, canvas)
                except gl.ContextException as e:
                    if "Unable to share contexts" in str(e):
                        self.context_share = None
                        if not self._context:
                            self.config._set_pixel_format(canvas)
                            self._context = pwin32.wgl.wglCreateContext(canvas.hdc)
                    else:
                        raise
            pwin32.Win32Context.attach = safe_attach

            orig_arb_attach = pwin32.Win32ARBContext.attach
            def safe_arb_attach(self, canvas):
                try:
                    orig_arb_attach(self, canvas)
                except gl.ContextException as e:
                    if "Unable to share contexts" in str(e):
                        self.context_share = None
                        orig_arb_attach(self, canvas)
                    else:
                        raise
            pwin32.Win32ARBContext.attach = safe_arb_attach
            pwin32._surascript_attach_patched = True
    except Exception:
        pass


patch_pyglet_wgl()


class SuraGLEngine:
    """
    Complete hardware-accelerated 3D & Hybrid render engine.
    Can be run as an interactive window or called frame-by-frame by SuraScript.
    """

    def __init__(
        self,
        width: int = 1280,
        height: int = 720,
        title: str = "SuraGL Next-Gen 3D & Hybrid Render Engine",
        vsync: bool = True,
        visible: bool = True
    ):
        patch_pyglet_wgl()

        self.width = width
        self.height = height
        self.title = title
        self.running = False
        self.time_elapsed = 0.0

        # Post-processing and render options (Soft, Eye-Friendly Default Settings)
        self.enable_bloom = True
        self.enable_godrays = True
        self.enable_ssao = True
        self.enable_ascii_hybrid = False  # Clean, pristine 3D PBR mode (no eye-straining ASCII text matrix by default)
        self.lut_theme = 0  # Default: 0 = Natural / Soft Cozy Meadow (Eye-friendly palette)
        self.scene_mode = 0  # 0: Dungeon, 1: Cyberpunk, 2: Infinite Chunks (Mountains & Trees), 3: Blank (Skybox Only)
        self.skybox_theme = 0  # 0: Day, 1: Sunset, 2: Night & Stars, 3: Cyberpunk Synthwave

        # Advanced SuraGL AAA Rendering & Simulation State
        self.pbr_materials: Dict[str, dict] = {}
        self.enable_gi: bool = True
        self.gi_bounces: int = 2
        self.enable_ssr: bool = True
        self.ssr_quality: float = 1.0
        self.shadow_softness: Dict[str, float] = {}

        # Volumetrics & Fluids
        self.fog_color: List[float] = [0.1, 0.15, 0.2]
        self.fog_density: float = 0.0
        self.fog_interactive: bool = True
        self.volumetric_lights: Dict[str, dict] = {}
        self.blood_pools: List[dict] = []

        # Custom Shader Injection & ASCII Mode
        self.custom_shaders: Dict[str, str] = {}
        self.ascii_charset: str = "@%#*+=-:. "

        # Cinematic Camera & Post V2 (VHS Glitch, Lens Flare, DoF)
        self.vhs_glitch: float = 0.0
        self.vhs_rgb_shift: float = 1.0
        self.vhs_scratches: float = 0.5
        self.dof_amount: float = 0.0
        self.dof_focal_dist: float = 6.0
        self.lens_flare_intensity: float = 0.0

        # 3D Entities, Models & Chunks
        self.world_objects: Dict[str, dict] = {}
        self.world_obj_uniforms: List[Dict[str, object]] = []
        self.custom_terrain_tex: int = 0
        self.custom_terrain_bounds: Tuple[float, float, float, float] = (120.0, 120.0, -100.0, 0.0)
        self.chunks: Dict[str, dict] = {}
        self.camera_target: Optional[str] = None
        self.chunk_biome: int = 0  # 0: Meadow, 1: Alpine, 2: Autumn, 3: Canyon
        self.chunk_render_dist: float = 90.0
        self.chunk_water_level: float = 0.0
        sura_logger.info("SURAGL", f"SuraGLEngine init ({width}x{height}, visible={visible})")

        # Clamp dimensions to screen bounds so desktop workspace is not exceeded
        try:
            display = pyglet.display.get_display()
            screen = display.get_default_screen()
            if screen:
                max_w = max(400, screen.width - 40)
                max_h = max(300, screen.height - 80)
                width = min(int(width), max_w)
                height = min(int(height), max_h)
        except Exception:
            pass
        self.width = width
        self.height = height

        # 1. Multi-stage resilient Window Creation
        self.window = None
        configs_to_try = [
            gl.Config(major_version=3, minor_version=3, double_buffer=True, depth_size=24),
            gl.Config(major_version=3, minor_version=0, double_buffer=True, depth_size=24),
            gl.Config(double_buffer=True, depth_size=24),
            gl.Config(double_buffer=True, depth_size=16),
            gl.Config(double_buffer=True),
            gl.Config(),
            None
        ]

        for cfg in configs_to_try:
            try:
                if cfg is not None:
                    self.window = pyglet.window.Window(
                        width=width,
                        height=height,
                        caption=title,
                        resizable=True,
                        vsync=vsync,
                        config=cfg,
                        visible=visible
                    )
                else:
                    self.window = pyglet.window.Window(
                        width=width,
                        height=height,
                        caption=title,
                        resizable=True,
                        vsync=vsync,
                        visible=visible
                    )
                break
            except Exception:
                continue

        if self.window is None:
            for v_opt in [vsync, False]:
                try:
                    self.window = pyglet.window.Window(width=width, height=height, caption=title, vsync=v_opt, visible=visible)
                    break
                except Exception:
                    pass

        # 2. Camera Setup
        self.camera = Camera3D(
            position=(0.0, 1.8, 6.5),
            pitch=-4.0,
            yaw=-90.0,
            fov=65.0,
            aspect_ratio=float(width) / float(height)
        )
        self.keys_down = set()
        self.mouse_captured = False

        # 3. Dynamic Lighting Environment
        self.lighting = LightingEnvironment()
        self._init_default_lights()

        # 4. Initialize G-Buffer, Quad, and Shaders with hardware / fallback detection
        self.hardware_accelerated = True
        self.fallback_label = None

        try:
            if not self.window:
                raise RuntimeError("Display window unavailable")

            # Dynamic Resolution Scaling & Performance Management (85% default on HD+ viewports; 1.0 for compact/test windows)
            self.render_scale = 0.85 if width > 640 else 1.0
            self.render_w = max(160, int(width * self.render_scale))
            self.render_h = max(120, int(height * self.render_scale))

            # G-Buffer and Intermediate HDR Buffers (Scaled for 60+ FPS performance)
            self.gbuffer = GBuffer(self.render_w, self.render_h)
            self.hdr_scene = HDRBuffer(self.render_w, self.render_h)
            self.hdr_ssao = HDRBuffer(self.render_w // 2, self.render_h // 2)  # Half-res for high performance
            self.hdr_godrays = HDRBuffer(self.render_w // 2, self.render_h // 2)
            self.hdr_bloom_bright = HDRBuffer(self.render_w // 2, self.render_h // 2)
            self.hdr_bloom_blur_a = HDRBuffer(self.render_w // 2, self.render_h // 2)
            self.hdr_bloom_blur_b = HDRBuffer(self.render_w // 2, self.render_h // 2)

            # Fullscreen Quad VAO & VBO
            self._setup_fullscreen_quad()

            # GLSL 330 Shader Suite
            self.shaders = SuraGLShaderSuite()

            # Register Window Event Handlers
            self._bind_events()
        except Exception as e:
            self.hardware_accelerated = False
            self._setup_software_fallback(title, str(e))

    def _init_default_lights(self):
        """Populates the 3D scene with atmospheric dungeon lights."""
        self.lighting.clear_lights()

        # Central Floating Magic Crystal (Cyan / Electric Blue)
        self.lighting.add_point_light(PointLight(
            light_id="crystal_core",
            position=(0.0, 1.8, 0.0),
            color=(0.15, 0.85, 1.0),
            intensity=5.0,
            radius=14.0,
            flicker=False
        ))

        # Left Wall Torch (Warm Orange/Amber flicker)
        self.lighting.add_point_light(PointLight(
            light_id="torch_left",
            position=(-5.5, 2.3, 0.0),
            color=(1.0, 0.55, 0.15),
            intensity=3.5,
            radius=12.0,
            flicker=True
        ))

        # Right Wall Torch (Warm Orange/Amber flicker)
        self.lighting.add_point_light(PointLight(
            light_id="torch_right",
            position=(5.5, 2.3, 0.0),
            color=(1.0, 0.55, 0.15),
            intensity=3.5,
            radius=12.0,
            flicker=True
        ))

        # Entrance Torch
        self.lighting.add_point_light(PointLight(
            light_id="torch_back",
            position=(0.0, 2.2, 8.0),
            color=(1.0, 0.6, 0.2),
            intensity=3.0,
            radius=10.0,
            flicker=True
        ))

    def _setup_software_fallback(self, title: str, reason: str = ""):
        """Configures safe 2D/Hybrid fallback when OpenGL 3.3 hardware is not fully supported."""
        print(f"[SuraGL Bilgi] OpenGL 3.3 donanım boru hattı başlatılamadı ({reason}). SuraGL 2D/Hibrit moduna geçildi.", file=sys.stderr)
        self.hardware_accelerated = False
        if self.window:
            try:
                self.fallback_label = pyglet.text.Label(
                    f"{title}\n[SuraGL 2D / ASCII Hibrit Modu]\n(OpenGL 3.3 Donanım Hızlandırma Devre Dışı)\n\n"
                    f"W/A/S/D ile hareket edin | ESC ile çıkış",
                    font_name="Consolas",
                    font_size=13,
                    x=self.window.width // 2,
                    y=self.window.height // 2,
                    anchor_x="center",
                    anchor_y="center",
                    multiline=True,
                    width=max(200, self.window.width - 60),
                    color=(146, 191, 243, 255)
                )

                @self.window.event
                def on_draw():
                    self.window.clear()
                    if self.fallback_label:
                        self.fallback_label.draw()

                @self.window.event
                def on_key_press(symbol, modifiers):
                    if symbol == key.ESCAPE:
                        self.window.close()
            except Exception:
                pass

    def _setup_fullscreen_quad(self):
        """Builds a single VAO/VBO for rendering fullscreen quads."""
        quad_vertices = np.array([
            # pos(x, y),  uv(u, v)
            -1.0,  1.0,  0.0, 1.0,
            -1.0, -1.0,  0.0, 0.0,
             1.0, -1.0,  1.0, 0.0,

            -1.0,  1.0,  0.0, 1.0,
             1.0, -1.0,  1.0, 0.0,
             1.0,  1.0,  1.0, 1.0,
        ], dtype=np.float32)

        self.quad_vao = gl.GLuint()
        self.quad_vbo = gl.GLuint()
        gl.glGenVertexArrays(1, ctypes.byref(self.quad_vao))
        gl.glGenBuffers(1, ctypes.byref(self.quad_vbo))

        gl.glBindVertexArray(self.quad_vao)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.quad_vbo)
        gl.glBufferData(
            gl.GL_ARRAY_BUFFER,
            quad_vertices.nbytes,
            quad_vertices.ctypes.data_as(ctypes.c_void_p),
            gl.GL_STATIC_DRAW
        )

        # Attribute 0: vec2 aPos
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 2, gl.GL_FLOAT, gl.GL_FALSE, 4 * 4, ctypes.c_void_p(0))

        # Attribute 1: vec2 aTexCoords
        gl.glEnableVertexAttribArray(1)
        gl.glVertexAttribPointer(1, 2, gl.GL_FLOAT, gl.GL_FALSE, 4 * 4, ctypes.c_void_p(2 * 4))

        gl.glBindVertexArray(0)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, 0)

    def _realloc_buffers(self):
        """Reallocates G-Buffer and HDR buffers according to current window size and render scale."""
        self.render_w = max(160, int(self.width * self.render_scale))
        self.render_h = max(120, int(self.height * self.render_scale))
        rw, rh = self.render_w, self.render_h
        if hasattr(self, 'gbuffer') and self.gbuffer:
            self.gbuffer.resize(rw, rh)
            self.hdr_scene.resize(rw, rh)
            self.hdr_ssao.resize(rw // 2, rh // 2)
            self.hdr_godrays.resize(rw // 2, rh // 2)
            self.hdr_bloom_bright.resize(rw // 2, rh // 2)
            self.hdr_bloom_blur_a.resize(rw // 2, rh // 2)
            self.hdr_bloom_blur_b.resize(rw // 2, rh // 2)

    def _bind_events(self):
        @self.window.event
        def on_resize(w, h):
            self.width = max(1, w)
            self.height = max(1, h)
            self.camera.set_aspect_ratio(self.width, self.height)
            self._realloc_buffers()

        @self.window.event
        def on_key_press(symbol, modifiers):
            self.keys_down.add(symbol)
            if symbol == key.ESCAPE:
                self.window.close()
            elif symbol == key.TAB:
                # Toggle Hybrid ASCII vs 3D PBR
                self.enable_ascii_hybrid = not self.enable_ascii_hybrid
                mode_name = "HİBRİT SİNEMATİK ASCII" if self.enable_ascii_hybrid else "3D PBR FOTOREALİSTİK"
                self.window.set_caption(f"{self.title} - [Mod: {mode_name}]")
            elif symbol == key._1:
                self.lut_theme = 0  # Natural
            elif symbol == key._2:
                self.lut_theme = 1  # Cyberpunk
            elif symbol == key._3:
                self.lut_theme = 2  # Matrix
            elif symbol == key._4:
                self.lut_theme = 3  # Noir
            elif symbol == key._5:
                self.lut_theme = 4  # Dungeon Amber
            elif symbol == key._6:
                self.lut_theme = 5  # Blood Boss
            elif symbol == key.B:
                self.enable_bloom = not self.enable_bloom
            elif symbol == key.G:
                self.enable_godrays = not self.enable_godrays
            elif symbol == key.O:
                self.enable_ssao = not self.enable_ssao
            elif symbol == key.P:
                # Toggle Performance Mode (High Quality vs Fast 60+ FPS Turbo)
                if self.render_scale >= 0.80:
                    self.set_quality("fast")
                else:
                    self.set_quality("high")
                if self.window:
                    mode_lbl = "HIZLI MOD (60+ FPS)" if self.render_scale < 0.8 else "YÜKSEK KALİTE"
                    self.window.set_caption(f"{self.title} - [{mode_lbl} | %{int(self.render_scale*100)} Çözünürlük]")

        @self.window.event
        def on_key_release(symbol, modifiers):
            self.keys_down.discard(symbol)

        @self.window.event
        def on_mouse_drag(x, y, dx, dy, buttons, modifiers):
            if buttons & mouse.LEFT or buttons & mouse.RIGHT:
                self.camera.rotate(dx, dy)

        @self.window.event
        def on_draw():
            self.render_frame()

    def update(self, dt: float):
        """Updates camera movement, lighting flickers, and animations."""
        dt = max(0.0, min(0.05, float(dt)))
        self.time_elapsed += dt
        if not self.hardware_accelerated:
            return

        # Camera Movement
        shift_boost = 2.2 if key.LSHIFT in self.keys_down else 1.0
        if key.W in self.keys_down or key.UP in self.keys_down:
            self.camera.move_forward(dt, shift_boost)
        if key.S in self.keys_down or key.DOWN in self.keys_down:
            self.camera.move_backward(dt, shift_boost)
        if key.A in self.keys_down or key.LEFT in self.keys_down:
            self.camera.move_left(dt, shift_boost)
        if key.D in self.keys_down or key.RIGHT in self.keys_down:
            self.camera.move_right(dt, shift_boost)
        if key.SPACE in self.keys_down:
            self.camera.move_up(dt, shift_boost)
        if key.C in self.keys_down or key.LCTRL in self.keys_down:
            self.camera.move_down(dt, shift_boost)

        # Update dynamic light positions and flickers
        self.lighting.update(self.time_elapsed, dt)

        # Update all active 3D models and skeletal/keyframe animations
        from .model_loader import model_manager
        model_manager.update(dt)

    @staticmethod
    def _set_uniform(prog, name: str, val):
        if name in prog._uniforms:
            prog[name] = val

    def render_frame(self):
        """Executes the complete SuraGL deferred pipeline and post-processing filters."""
        if not self.hardware_accelerated:
            if self.window:
                self.window.dispatch_events()
                self.window.clear()
                if self.fallback_label:
                    self.fallback_label.draw()
                self.window.flip()
            return

        gl.glBindVertexArray(self.quad_vao)

        # ----------------------------------------------------------------------
        # PASS 1: Geometry Pass (Raymarch SDF -> MRT G-Buffer)
        # ----------------------------------------------------------------------
        self.gbuffer.bind_for_writing()
        prog_geo = self.shaders.get('raymarch_geometry')
        prog_geo.use()
        self._set_uniform(prog_geo, 'uCameraPos', tuple(self.camera.position))
        self._set_uniform(prog_geo, 'uCamFront', tuple(self.camera.front))
        self._set_uniform(prog_geo, 'uCamRight', tuple(self.camera.right))
        self._set_uniform(prog_geo, 'uCamUp', tuple(self.camera.up))
        self._set_uniform(prog_geo, 'uFov', float(self.camera.fov))
        self._set_uniform(prog_geo, 'uAspect', float(self.camera.aspect_ratio))
        self._set_uniform(prog_geo, 'uTime', float(self.time_elapsed))
        self._set_uniform(prog_geo, 'uSceneMode', int(self.scene_mode))
        self._set_uniform(prog_geo, 'uSkyboxTheme', int(self.skybox_theme))
        self._set_uniform(prog_geo, 'uSunDir', tuple(self.lighting.sun.direction))
        self._set_uniform(prog_geo, 'uChunkBiome', int(self.chunk_biome))

        # Bind Custom World Terrain & Placed Objects for uSceneMode == 4
        gl.glActiveTexture(gl.GL_TEXTURE8)
        gl.glBindTexture(gl.GL_TEXTURE_2D, int(self.custom_terrain_tex))
        self._set_uniform(prog_geo, 'uCustomTerrainTex', 8)
        self._set_uniform(prog_geo, 'uTerrainBounds', self.custom_terrain_bounds)
        objs = self.world_obj_uniforms[:64]
        self._set_uniform(prog_geo, 'uWorldObjCount', len(objs))
        if objs:
            pos_arr = np.zeros((64, 4), dtype=np.float32)
            size_arr = np.zeros((64, 4), dtype=np.float32)
            col_arr = np.zeros((64, 4), dtype=np.float32)
            for idx, ob in enumerate(objs):
                pos_arr[idx] = ob["pos"]
                size_arr[idx] = ob["size"]
                col_arr[idx] = ob["color"]
            loc_p = gl.glGetUniformLocation(prog_geo.id, b"uWorldObjPos")
            loc_s = gl.glGetUniformLocation(prog_geo.id, b"uWorldObjSize")
            loc_c = gl.glGetUniformLocation(prog_geo.id, b"uWorldObjColor")
            if loc_p != -1:
                gl.glUniform4fv(loc_p, len(objs), pos_arr.ctypes.data_as(ctypes.POINTER(gl.GLfloat)))
            if loc_s != -1:
                gl.glUniform4fv(loc_s, len(objs), size_arr.ctypes.data_as(ctypes.POINTER(gl.GLfloat)))
            if loc_c != -1:
                gl.glUniform4fv(loc_c, len(objs), col_arr.ctypes.data_as(ctypes.POINTER(gl.GLfloat)))

        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        # ----------------------------------------------------------------------
        # PASS 2: SSAO Pass (GBuffer -> Half-Res SSAO Buffer)
        # ----------------------------------------------------------------------
        if self.enable_ssao:
            self.hdr_ssao.bind_for_writing()
            prog_ssao = self.shaders.get('ssao')
            prog_ssao.use()
            # Bind G-Buffer textures
            gl.glActiveTexture(gl.GL_TEXTURE0)
            gl.glBindTexture(gl.GL_TEXTURE_2D, self.gbuffer.textures[1]) # Normal
            self._set_uniform(prog_ssao, 'gNormal', 0)
            gl.glActiveTexture(gl.GL_TEXTURE1)
            gl.glBindTexture(gl.GL_TEXTURE_2D, self.gbuffer.textures[2]) # Position/Depth
            self._set_uniform(prog_ssao, 'gPosition', 1)
            self._set_uniform(prog_ssao, 'uResolution', (float(self.hdr_ssao.width), float(self.hdr_ssao.height)))

            gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        # ----------------------------------------------------------------------
        # PASS 3: Deferred PBR Lighting Pass (GBuffer + SSAO -> HDR Scene Buffer)
        # ----------------------------------------------------------------------
        self.hdr_scene.bind_for_writing()
        prog_light = self.shaders.get('deferred_lighting')
        prog_light.use()

        # Bind G-Buffer sampler uniforms
        for i in range(4):
            gl.glActiveTexture(gl.GL_TEXTURE0 + i)
            gl.glBindTexture(gl.GL_TEXTURE_2D, self.gbuffer.textures[i])
        self._set_uniform(prog_light, 'gAlbedo', 0)
        self._set_uniform(prog_light, 'gNormal', 1)
        self._set_uniform(prog_light, 'gPosition', 2)
        self._set_uniform(prog_light, 'gMaterial', 3)

        # SSAO texture binding
        gl.glActiveTexture(gl.GL_TEXTURE4)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.hdr_ssao.texture if self.enable_ssao else 0)
        self._set_uniform(prog_light, 'uSSAO', 4)
        self._set_uniform(prog_light, 'uUseSSAO', self.enable_ssao)

        self._set_uniform(prog_light, 'uCameraPos', tuple(self.camera.position))
        self._set_uniform(prog_light, 'uTime', float(self.time_elapsed))
        self._set_uniform(prog_light, 'uSceneMode', int(self.scene_mode))
        self._set_uniform(prog_light, 'uSkyboxTheme', int(self.skybox_theme))

        # Pack lighting data
        pos_arr, col_arr, rad_arr, light_count = self.lighting.pack_uniform_data(16)
        self._set_uniform(prog_light, 'uPointLightCount', light_count)
        if 'uPointLightPos' in prog_light._uniforms:
            for i in range(light_count):
                prog_light['uPointLightPos'][i] = tuple(pos_arr[i])
                prog_light['uPointLightColor'][i] = tuple(col_arr[i])
                prog_light['uPointLightRadius'][i] = float(rad_arr[i])

        self._set_uniform(prog_light, 'uSunDir', tuple(self.lighting.sun.direction))
        self._set_uniform(prog_light, 'uSunColor', tuple(self.lighting.sun.color))
        self._set_uniform(prog_light, 'uSunIntensity', float(self.lighting.sun.intensity))
        self._set_uniform(prog_light, 'uAmbientColor', tuple(self.lighting.ambient_color))
        self._set_uniform(prog_light, 'uAmbientIntensity', float(self.lighting.ambient_intensity))
        self._set_uniform(prog_light, 'uVxgiBounceColor', tuple(self.lighting.vxgi_bounce_color))
        self._set_uniform(prog_light, 'uFogColor', tuple(self.fog_color[:3]))
        self._set_uniform(prog_light, 'uFogDensity', float(self.fog_density))

        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        # ----------------------------------------------------------------------
        # PASS 4: Volumetric God Rays Pass (HDR Scene -> God Rays Buffer)
        # ----------------------------------------------------------------------
        if self.enable_godrays:
            self.hdr_godrays.bind_for_writing()
            prog_rays = self.shaders.get('godrays')
            prog_rays.use()

            self.hdr_scene.bind_texture(0)
            self._set_uniform(prog_rays, 'uSceneTexture', 0)

            # Project light to screen space coordinates
            if self.scene_mode in (2, 3, 4):
                # Sun position for outdoor terrain, custom_world (city/map), or blank skybox
                s_dir = self.lighting.sun.direction
                light_pos = np.array([-s_dir[0] * 50.0, -s_dir[1] * 50.0, -s_dir[2] * 50.0, 1.0], dtype=np.float32)
            else:
                light_pos = np.array([0.0, 1.8, 0.0, 1.0], dtype=np.float32)

            vp = np.matmul(self.camera.get_projection_matrix(), self.camera.get_view_matrix())
            clip = np.matmul(vp, light_pos)
            if clip[3] > 0.0:
                ndc = clip[0:2] / clip[3]
                screen_uv = ndc * 0.5 + 0.5
            else:
                screen_uv = np.array([0.5, 0.5], dtype=np.float32)

            self._set_uniform(prog_rays, 'uLightScreenPos', tuple(screen_uv))
            self._set_uniform(prog_rays, 'uDensity', 0.82)
            self._set_uniform(prog_rays, 'uWeight', 0.16 if self.scene_mode == 4 else 0.22)
            self._set_uniform(prog_rays, 'uDecay', 0.94)
            self._set_uniform(prog_rays, 'uExposure', 0.24 if self.scene_mode == 4 else 0.55)

            gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        # ----------------------------------------------------------------------
        # PASS 5: HDR Bloom Pass (Bright-pass extraction + Two-Pass Gaussian Blur)
        # ----------------------------------------------------------------------
        if self.enable_bloom:
            # 5a. Bright-Pass
            self.hdr_bloom_bright.bind_for_writing()
            prog_bright = self.shaders.get('bloom_bright')
            prog_bright.use()
            self.hdr_scene.bind_texture(0)
            self._set_uniform(prog_bright, 'uSceneTexture', 0)
            self._set_uniform(prog_bright, 'uThreshold', 1.65)  # Extracts gentle highlight glow (sun, glints)

            gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

            # 5b. Horizontal Blur
            self.hdr_bloom_blur_a.bind_for_writing()
            prog_blur = self.shaders.get('bloom_blur')
            prog_blur.use()
            self.hdr_bloom_bright.bind_texture(0)
            self._set_uniform(prog_blur, 'uImage', 0)
            self._set_uniform(prog_blur, 'uHorizontal', True)
            self._set_uniform(prog_blur, 'uResolution', (float(self.hdr_bloom_blur_a.width), float(self.hdr_bloom_blur_a.height)))

            gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

            # 5c. Vertical Blur
            self.hdr_bloom_blur_b.bind_for_writing()
            prog_blur.use()
            self.hdr_bloom_blur_a.bind_texture(0)
            self._set_uniform(prog_blur, 'uImage', 0)
            self._set_uniform(prog_blur, 'uHorizontal', False)
            self._set_uniform(prog_blur, 'uResolution', (float(self.hdr_bloom_blur_b.width), float(self.hdr_bloom_blur_b.height)))

            gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        # ----------------------------------------------------------------------
        # PASS 6: Final Composite, ACES Tone Mapping, LUT & Hybrid ASCII Pass
        # Renders directly to default screen framebuffer (0)!
        # ----------------------------------------------------------------------
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
        gl.glViewport(0, 0, self.width, self.height)
        gl.glClearColor(0.0, 0.0, 0.0, 1.0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)

        prog_post = self.shaders.get('post_processing')
        prog_post.use()

        self.hdr_scene.bind_texture(0)
        self._set_uniform(prog_post, 'uSceneTexture', 0)

        gl.glActiveTexture(gl.GL_TEXTURE1)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.hdr_bloom_blur_b.texture if self.enable_bloom else 0)
        self._set_uniform(prog_post, 'uBloomTexture', 1)

        gl.glActiveTexture(gl.GL_TEXTURE2)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.hdr_godrays.texture if self.enable_godrays else 0)
        self._set_uniform(prog_post, 'uGodRaysTexture', 2)

        self._set_uniform(prog_post, 'uEnableBloom', self.enable_bloom)
        self._set_uniform(prog_post, 'uEnableGodRays', self.enable_godrays)
        self._set_uniform(prog_post, 'uLutTheme', self.lut_theme)
        self._set_uniform(prog_post, 'uAsciiHybrid', self.enable_ascii_hybrid)
        self._set_uniform(prog_post, 'uResolution', (float(self.width), float(self.height)))
        self._set_uniform(prog_post, 'uTime', float(self.time_elapsed))

        # Cinematic Post V2 uniforms
        self._set_uniform(prog_post, 'uVhsGlitch', float(self.vhs_glitch))
        self._set_uniform(prog_post, 'uVhsRgbShift', float(self.vhs_rgb_shift))
        self._set_uniform(prog_post, 'uVhsScratches', float(self.vhs_scratches))
        self._set_uniform(prog_post, 'uDoFAmount', float(self.dof_amount))
        self._set_uniform(prog_post, 'uDoFFocalDist', float(self.dof_focal_dist))
        self._set_uniform(prog_post, 'uLensFlareIntensity', float(self.lens_flare_intensity))

        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 6)

        gl.glBindVertexArray(0)

    def set_custom_terrain(
        self,
        cols: int,
        rows: int,
        heights: List[float],
        splats: List[int],
        world_width: float = 120.0,
        world_depth: float = 120.0,
        water_level: float = -100.0,
    ) -> None:
        """Uploads a custom WorldBuilder/OSM 2D heightmap + splat grid to SuraGL GPU texture."""
        self.custom_terrain_bounds = (float(world_width), float(world_depth), float(water_level), 1.0)
        sura_logger.info("SURAGL", f"Özel 3D arazi yüklendi ({cols}x{rows}, {world_width}x{world_depth}m)")
        if not self.hardware_accelerated or not self.window:
            return
        c = max(2, int(cols))
        r = max(2, int(rows))
        rgba = np.zeros((r, c, 4), dtype=np.uint8)
        for z in range(r):
            for x in range(c):
                idx = z * c + x
                h = float(heights[idx]) if idx < len(heights) else 0.0
                norm = max(0.0, min(0.9999, (h + 20.0) / 120.0))
                scaled = norm * 255.0
                hi = int(scaled)
                lo = int((scaled - hi) * 255.0)
                sp = int(splats[idx]) if idx < len(splats) else 0
                rgba[z, x, 0] = max(0, min(255, hi))
                rgba[z, x, 1] = max(0, min(255, lo))
                rgba[z, x, 2] = max(0, min(255, int(sp * 25.5)))
                rgba[z, x, 3] = 255

        tex_id = gl.GLuint(self.custom_terrain_tex or 0)
        if not tex_id.value:
            gl.glGenTextures(1, ctypes.byref(tex_id))
            self.custom_terrain_tex = int(tex_id.value)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.custom_terrain_tex)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
        gl.glTexImage2D(
            gl.GL_TEXTURE_2D, 0, gl.GL_RGBA8, c, r, 0,
            gl.GL_RGBA, gl.GL_UNSIGNED_BYTE,
            rgba.ctypes.data_as(ctypes.c_void_p)
        )

    def add_world_object(
        self,
        obj_id: str,
        kind: str,
        x: float,
        y: float,
        z: float,
        scale: float = 1.0,
        yaw_deg: float = 0.0,
        color_rgb: Optional[Tuple[float, float, float]] = None,
    ) -> None:
        """Registers a placed/OSM 3D object for custom_world GPU SDF rendering."""
        k = str(kind).lower()
        sx, sy, sz, kind_num = 1.5, 2.0, 1.5, 0.0
        col = color_rgb or (0.72, 0.74, 0.78)
        emissive = 0.0
        if any(w in k for w in ("building", "tower", "house", "skyscraper")):
            bh = 5.5 if "tower" in k else (3.6 if "building" in k else 2.2)
            bw = 2.0 if "building" in k else 1.7
            sx, sy, sz = bw, bh, bw
            # Diverse urban facade palette so town buildings don't merge into flat tan blocks
            urban_palette = [
                (0.84, 0.80, 0.72),  # Warm limestone
                (0.76, 0.64, 0.52),  # Terracotta cream
                (0.68, 0.74, 0.82),  # Modern slate stucco
                (0.82, 0.74, 0.62),  # Sandstone
            ]
            col = color_rgb or urban_palette[sum(ord(ch) for ch in str(obj_id)) % len(urban_palette)]
        elif any(w in k for w in ("tree", "pine", "oak")):
            sx, sy, sz, kind_num = 1.0, 2.8, 1.0, 2.0
            col = color_rgb or (0.18, 0.52, 0.24)
        elif "rock" in k:
            sx, sy, sz = 1.5, 1.0, 1.3
            col = color_rgb or (0.45, 0.45, 0.48)
        elif "road" in k:
            sx, sy, sz = 3.0, 0.15, 3.0
            col = color_rgb or (0.28, 0.30, 0.34)
        elif "light" in k or "lamp" in k:
            sx, sy, sz, kind_num, emissive = 0.35, 2.4, 0.35, 2.0, 2.4
            col = color_rgb or (1.0, 0.85, 0.45)

        sc = max(0.2, float(scale))
        entry = {
            "id": str(obj_id),
            "pos": [float(x), float(y) + sy * sc, float(z), kind_num],
            "size": [sx * sc, sy * sc, sz * sc, math.radians(float(yaw_deg))],
            "color": [float(col[0]), float(col[1]), float(col[2]), emissive],
        }
        for i, existing in enumerate(self.world_obj_uniforms):
            if existing["id"] == str(obj_id):
                self.world_obj_uniforms[i] = entry
                return
        if len(self.world_obj_uniforms) < 64:
            self.world_obj_uniforms.append(entry)

    def set_scene_mode(self, mode: Union[int, str]):
        """Sets the 3D scene geometry mode:
        0 / 'dungeon'        : SuraGL 3D PBR Stone Dungeon Room
        1 / 'cyberpunk'      : Cyberpunk Interior Room (Reflective metal, neon stripes, holo-core)
        2 / 'infinite_world' : Infinite Chunks with Procedural Mountains & Pine Trees
        3 / 'blank'          : Completely Empty 3D Scene (0 geometry, ONLY 360-degree Skybox)
        4 / 'custom_world'   : Custom World Builder / OSM City Terrain + Placed Objects
        """
        if isinstance(mode, str):
            m = mode.strip().lower()
            if m in ("custom_world", "custom", "world_builder", "city", "harita", "ozel_dunya", "özel_dünya"):
                self.scene_mode = 4
            elif m in ("blank", "empty", "bos", "boş", "skybox_only", "haritasiz", "haritasız", "sadece_skybox"):
                self.scene_mode = 3
            elif m in ("infinite_world", "chunk", "chunks", "sonsuz", "mountain", "mountains", "trees", "daglar", "dağlar", "agaclar", "ağaçlar", "terrain", "dunya", "dünya"):
                self.scene_mode = 2
            elif m in ("cyberpunk", "cyber", "neon", "sci_fi"):
                self.scene_mode = 1
            elif m in ("dungeon", "zindan", "pbr", "oda", "room"):
                self.scene_mode = 0
            else:
                try:
                    self.scene_mode = int(m)
                except ValueError:
                    self.scene_mode = 0
        else:
            self.scene_mode = int(mode)

        sura_logger.info("SURAGL", f"Sahne modu değişti -> {self.scene_mode} ({mode})")
        if self.scene_mode in (2, 3, 4):
            # Outdoor / Custom World / Skybox: eye-friendly soft natural palette & clean PBR
            if self.lut_theme == 4:
                self.lut_theme = 0
            self.enable_ascii_hybrid = False

    def set_skybox(self, theme: Union[int, str]):
        """Sets the procedural 360-degree skybox theme:
        0 / 'day'       : Natural Daylight (Azure blue, sun disc, haze, clouds)
        1 / 'sunset'    : Golden Sunset (Twilight violet, crimson, amber glow)
        2 / 'night'     : Deep Night & Starfield (Glittering stars, silver moon)
        3 / 'cyberpunk' : Cyberpunk Synthwave (Neon purple/magenta, retro striped sun)
        """
        if isinstance(theme, str):
            t = theme.strip().lower()
            if t in ("day", "gun", "gündüz", "gunduz", "clear", "natural", "blue"):
                self.skybox_theme = 0
            elif t in ("sunset", "gunbatimi", "günbatımı", "golden", "twilight", "amber", "aksam", "akşam"):
                self.skybox_theme = 1
            elif t in ("night", "gece", "space", "uzay", "stars", "yildizlar", "yıldızlar", "moon"):
                self.skybox_theme = 2
            elif t in ("cyberpunk", "synthwave", "neon", "retro", "magenta"):
                self.skybox_theme = 3
            else:
                try:
                    self.skybox_theme = int(t)
                except ValueError:
                    self.skybox_theme = 0
        else:
            self.skybox_theme = int(theme)

    def set_chunk_biome(self, biome: Union[int, str]):
        """Sets procedural chunk terrain biome:
        0 / 'meadow' : Lush Green Meadows, rolling hills, winding river, oak & birch trees, wildflowers
        1 / 'alpine' : Alpine Mountain Peaks, snowy summits, tall spruce pine forests
        2 / 'autumn' : Autumn Valley, golden amber foliage, birch trees, pebble shores
        3 / 'canyon' : Desert Canyon & Mesa, terraced stone plateaus
        """
        if isinstance(biome, str):
            b = biome.strip().lower()
            if b in ("meadow", "cayir", "çayır", "yesil", "yeşil", "forest", "orman", "plain", "ova"):
                self.chunk_biome = 0
            elif b in ("alpine", "dag", "dağ", "alp", "snow", "kar", "zirve", "mountain"):
                self.chunk_biome = 1
            elif b in ("autumn", "sonbahar", "guz", "güz", "amber", "golden", "fall"):
                self.chunk_biome = 2
            elif b in ("canyon", "kanyon", "col", "çöl", "desert", "mesa"):
                self.chunk_biome = 3
            else:
                try:
                    self.chunk_biome = int(b)
                except ValueError:
                    self.chunk_biome = 0
        else:
            self.chunk_biome = int(biome)

    def set_chunk_render_distance(self, dist: Union[int, float]):
        """Sets render distance for chunk world (e.g. 32, 64, 90)."""
        self.chunk_render_dist = float(dist)

    def set_chunk_water_level(self, level: Union[int, float]):
        """Sets water level for chunk world rivers and lakes (default 0.0)."""
        self.chunk_water_level = float(level)

    def set_quality(self, preset: Union[str, int]):
        """Sets performance and visual quality preset:
        'ultra'   : 100% native render scale, full SSAO, Godrays, Bloom
        'high'    : 85% render scale, full SSAO, Godrays, Bloom (Recommended 60+ FPS)
        'medium'  : 75% render scale, SSAO, Bloom, Godrays off (High FPS)
        'fast'    : 60% render scale, SSAO off, Godrays off, Bloom off (Maximum FPS / Low-end GPU)
        """
        p = str(preset).strip().lower()
        if p in ("ultra", "4", "maximum", "max"):
            self.render_scale = 1.0
            self.enable_ssao = True
            self.enable_godrays = True
            self.enable_bloom = True
        elif p in ("high", "yuksek", "yüksek", "3", "default"):
            self.render_scale = 0.85
            self.enable_ssao = True
            self.enable_godrays = True
            self.enable_bloom = True
        elif p in ("medium", "orta", "2", "balanced"):
            self.render_scale = 0.75
            self.enable_ssao = True
            self.enable_godrays = False
            self.enable_bloom = True
        elif p in ("fast", "hizli", "hızlı", "performance", "performans", "potato", "low", "dusuk", "düşük", "1", "0"):
            self.render_scale = 0.60
            self.enable_ssao = False
            self.enable_godrays = False
            self.enable_bloom = False
        if self.hardware_accelerated and self.window:
            self._realloc_buffers()

    def set_render_scale(self, scale: Union[float, int, str]):
        """Sets custom internal render scaling factor (0.4 to 1.5)."""
        try:
            s = float(scale)
            self.render_scale = max(0.4, min(1.5, s))
            if self.hardware_accelerated and self.window:
                self._realloc_buffers()
        except ValueError:
            pass

    def run(self):
        """Starts 60+ FPS interactive game/render loop."""
        self.running = True
        if self.window:
            pyglet.clock.schedule_interval(self.update, 1.0 / 60.0)
            pyglet.app.run()
        else:
            print(f"[SuraGL] '{self.title}' penceresi açılamadı, etkileşimli mod sonlandırıldı.")


class SuraGLFallbackEngine:
    """Headless and Pure-Python fallback for environments where Pyglet cannot open an OpenGL 3.3 window."""

    def __init__(self, width: int = 1280, height: int = 720, title: str = "SuraGL Fallback"):
        self.width = width
        self.height = height
        self.title = title
        self.hardware_accelerated = False
        self.running = False
        self.time_elapsed = 0.0
        self.window = None

        self.camera = Camera3D(
            position=(0.0, 1.8, 6.5),
            pitch=-4.0,
            yaw=-90.0,
            fov=65.0,
            aspect_ratio=float(width) / float(max(1, height))
        )
        self.lighting = LightingEnvironment()
        self.pbr_materials: Dict[str, dict] = {}
        self.enable_gi: bool = True
        self.gi_bounces: int = 2
        self.enable_ssr: bool = True
        self.ssr_quality: float = 1.0
        self.shadow_softness: Dict[str, float] = {}
        self.fog_color: List[float] = [0.1, 0.15, 0.2]
        self.fog_density: float = 0.0
        self.fog_interactive: bool = True
        self.volumetric_lights: Dict[str, dict] = {}
        self.blood_pools: List[dict] = []
        self.custom_shaders: Dict[str, str] = {}
        self.ascii_charset: str = "@%#*+=-:. "
        self.vhs_glitch: float = 0.0
        self.vhs_rgb_shift: float = 1.0
        self.vhs_scratches: float = 0.5
        self.dof_amount: float = 0.0
        self.dof_focal_dist: float = 6.0
        self.lens_flare_intensity: float = 0.0
        self.world_objects: Dict[str, dict] = {}
        self.world_obj_uniforms: List[Dict[str, object]] = []
        self.custom_terrain_bounds: Tuple[float, float, float, float] = (120.0, 120.0, -100.0, 0.0)
        self.chunks: Dict[str, dict] = {}
        self.camera_target: Optional[str] = None
        self.chunk_biome: int = 0
        self.chunk_render_dist: float = 90.0
        self.chunk_water_level: float = 0.0
        self.enable_bloom: bool = True
        self.enable_godrays: bool = True
        self.enable_ssao: bool = True
        self.enable_ascii_hybrid: bool = True
        self.lut_theme: int = 4
        self.scene_mode: int = 0
        self.skybox_theme: int = 0
        self.render_scale: float = 1.0

    def set_quality(self, preset: Union[str, int]):
        p = str(preset).strip().lower()
        if p in ("ultra", "4", "maximum", "max"):
            self.render_scale = 1.0
            self.enable_ssao = True
            self.enable_godrays = True
            self.enable_bloom = True
        elif p in ("high", "yuksek", "yüksek", "3", "default"):
            self.render_scale = 0.85
            self.enable_ssao = True
            self.enable_godrays = True
            self.enable_bloom = True
        elif p in ("medium", "orta", "2", "balanced"):
            self.render_scale = 0.75
            self.enable_ssao = True
            self.enable_godrays = False
            self.enable_bloom = True
        elif p in ("fast", "hizli", "hızlı", "performance", "performans", "potato", "low", "dusuk", "düşük", "1", "0"):
            self.render_scale = 0.60
            self.enable_ssao = False
            self.enable_godrays = False
            self.enable_bloom = False

    def set_render_scale(self, scale: Union[float, int, str]):
        try:
            s = float(scale)
            self.render_scale = max(0.4, min(1.5, s))
        except ValueError:
            pass

    def set_custom_terrain(self, cols: int, rows: int, heights: List[float], splats: List[int],
                           world_width: float = 120.0, world_depth: float = 120.0, water_level: float = -100.0) -> None:
        self.custom_terrain_bounds = (float(world_width), float(world_depth), float(water_level), 1.0)

    def add_world_object(self, obj_id: str, kind: str, x: float, y: float, z: float,
                         scale: float = 1.0, yaw_deg: float = 0.0,
                         color_rgb: Optional[Tuple[float, float, float]] = None) -> None:
        self.world_obj_uniforms.append({"id": str(obj_id), "kind": str(kind), "pos": [x, y, z, 0.0]})

    def set_scene_mode(self, mode: Union[int, str]):
        if isinstance(mode, str):
            m = mode.strip().lower()
            if m in ("custom_world", "custom", "world_builder", "city", "harita", "ozel_dunya", "özel_dünya"):
                self.scene_mode = 4
            elif m in ("blank", "empty", "bos", "boş", "skybox_only", "haritasiz", "haritasız", "sadece_skybox"):
                self.scene_mode = 3
            elif m in ("infinite_world", "chunk", "chunks", "sonsuz", "mountain", "mountains", "trees", "daglar", "dağlar", "agaclar", "ağaçlar", "terrain", "dunya", "dünya"):
                self.scene_mode = 2
            elif m in ("cyberpunk", "cyber", "neon", "sci_fi"):
                self.scene_mode = 1
            else:
                self.scene_mode = 0
        else:
            self.scene_mode = int(mode)

    def set_skybox(self, theme: Union[int, str]):
        if isinstance(theme, str):
            t = theme.strip().lower()
            if t in ("day", "gun", "gündüz", "gunduz", "clear", "natural", "blue"):
                self.skybox_theme = 0
            elif t in ("sunset", "gunbatimi", "günbatımı", "golden", "twilight", "amber", "aksam", "akşam"):
                self.skybox_theme = 1
            elif t in ("night", "gece", "space", "uzay", "stars", "yildizlar", "yıldızlar", "moon"):
                self.skybox_theme = 2
            elif t in ("cyberpunk", "synthwave", "neon", "retro", "magenta"):
                self.skybox_theme = 3
            else:
                self.skybox_theme = 0
        else:
            self.skybox_theme = int(theme)

    def set_chunk_biome(self, biome: Union[int, str]):
        if isinstance(biome, str):
            b = biome.strip().lower()
            if b in ("meadow", "cayir", "çayır", "yesil", "yeşil", "forest", "orman", "plain", "ova"):
                self.chunk_biome = 0
            elif b in ("alpine", "dag", "dağ", "alp", "snow", "kar", "zirve", "mountain"):
                self.chunk_biome = 1
            elif b in ("autumn", "sonbahar", "guz", "güz", "amber", "golden", "fall"):
                self.chunk_biome = 2
            elif b in ("canyon", "kanyon", "col", "çöl", "desert", "mesa"):
                self.chunk_biome = 3
            else:
                try:
                    self.chunk_biome = int(b)
                except ValueError:
                    self.chunk_biome = 0
        else:
            self.chunk_biome = int(biome)

    def set_chunk_render_distance(self, dist: Union[int, float]):
        self.chunk_render_dist = float(dist)

    def set_chunk_water_level(self, level: Union[int, float]):
        self.chunk_water_level = float(level)

    def update(self, dt: float):
        self.time_elapsed += dt
        from .model_loader import model_manager
        model_manager.update(dt)

    def render_frame(self):
        pass

    def run(self):
        print(f"[SuraGL] '{self.title}' 2D/Hibrit modunda çalıştırıldı.")


def launch_suragl_demo():
    """Entry point for launching the SuraGL interactive showcase."""
    engine = SuraGLEngine(
        width=1280,
        height=720,
        title="SuraGL v1.0 Next-Gen 3D & Hybrid Engine"
    )
    engine.run()


if __name__ == "__main__":
    launch_suragl_demo()
