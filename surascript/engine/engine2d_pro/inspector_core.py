"""
SuraScript 2D Engine 2.0 — Runtime Inspector & Debugger Overlay
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers an interactive in-game developer overlay:
  • Real-Time FPS and Frame-Time Bar Graph
  • Live Subsystem Timing Breakdown (Render, Physics, Update)
  • Active Rigid Body & Collider Inspector
  • Collision Shape & Wireframe Visualizer
  • Memory & Draw Call Monitor
"""

import time
from typing import Dict, List, Tuple, Optional, Any
import pygame


class RuntimeInspector2D:
    """In-game diagnostic overlay toggled via F1/F3 or API."""

    def __init__(self):
        self.visible = False
        self.show_colliders = False
        self.show_hierarchy = False
        self.font: Optional[pygame.font.Font] = None
        self.frame_history: List[float] = []

    def _ensure_font(self) -> None:
        if self.font is None:
            try:
                self.font = pygame.font.SysFont("Consolas, monospace", 12)
            except Exception:
                self.font = pygame.font.Font(None, 14)

    def toggle(self) -> bool:
        self.visible = not self.visible
        return self.visible

    def render(self, target: pygame.Surface, profiler: Any, physics_core: Optional[Any] = None,
               extra_info: Optional[Dict[str, Any]] = None) -> None:
        if not self.visible:
            return

        self._ensure_font()
        w = target.get_width()

        # Update frame time history
        if profiler:
            self.frame_history.append(profiler.frame_time * 1000.0)
            if len(self.frame_history) > 60:
                self.frame_history.pop(0)

        # Draw semi-transparent background panel
        panel_w = min(360, w - 20)
        panel_h = 240
        panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel_surf.fill((10, 15, 25, 230))
        pygame.draw.rect(panel_surf, (0, 229, 255), (0, 0, panel_w, panel_h), width=1, border_radius=6)

        # Header Title
        title_surf = self.font.render("★ Sura 2D Engine Inspector ★", True, (0, 229, 255))
        panel_surf.blit(title_surf, (10, 8))

        # FPS & Frame Time
        fps_val = profiler.fps if profiler else 60.0
        ft_val = profiler.frame_time * 1000.0 if profiler else 16.6
        fps_col = (50, 255, 100) if fps_val >= 55.0 else ((255, 200, 40) if fps_val >= 35.0 else (255, 60, 60))
        fps_text = self.font.render(f"FPS: {fps_val:.1f}  |  Frame: {ft_val:.2f} ms", True, fps_col)
        panel_surf.blit(fps_text, (10, 28))

        # Frame time mini graph
        graph_x = 10
        graph_y = 50
        graph_w = panel_w - 20
        graph_h = 32
        pygame.draw.rect(panel_surf, (20, 30, 45), (graph_x, graph_y, graph_w, graph_h))
        pygame.draw.line(panel_surf, (80, 100, 120), (graph_x, graph_y + graph_h // 2), (graph_x + graph_w, graph_y + graph_h // 2), 1)

        if self.frame_history:
            bar_w = max(2, graph_w // len(self.frame_history))
            for i, ms in enumerate(self.frame_history):
                bar_h = min(graph_h, int((ms / 33.3) * graph_h))
                bx = graph_x + i * bar_w
                by = graph_y + graph_h - bar_h
                b_col = (50, 220, 100) if ms <= 16.7 else ((255, 180, 40) if ms <= 33.3 else (255, 50, 50))
                pygame.draw.rect(panel_surf, b_col, (bx, by, bar_w - 1, bar_h))

        # Subsystem timings
        curr_y = 92
        if profiler and hasattr(profiler, "section_times"):
            for sec, ms in profiler.section_times.items():
                sec_text = self.font.render(f"• {sec.capitalize()}: {ms:.2f} ms", True, (200, 215, 230))
                panel_surf.blit(sec_text, (10, curr_y))
                curr_y += 16

        # Physics Body Count
        if physics_core and hasattr(physics_core, "bodies"):
            body_count = len(physics_core.bodies)
            area_count = len(physics_core.areas)
            p_text = self.font.render(f"Bodies: {body_count}  |  Sensors: {area_count}", True, (255, 220, 100))
            panel_surf.blit(p_text, (10, curr_y))
            curr_y += 16

        # Extra Info (e.g. Draw Calls, Sprites)
        if extra_info:
            for k, v in extra_info.items():
                e_text = self.font.render(f"{k}: {v}", True, (160, 200, 255))
                panel_surf.blit(e_text, (10, curr_y))
                curr_y += 16

        target.blit(panel_surf, (10, 10))

        # Also draw wireframe colliders if enabled
        if self.show_colliders and physics_core and hasattr(physics_core, "render_debug"):
            physics_core.render_debug(target)
