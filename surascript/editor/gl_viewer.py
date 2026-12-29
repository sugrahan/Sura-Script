"""
SuraGL Standalone Hardware-Accelerated OpenGL 3D Model Viewer.
Launched from SuraScript Model Studio for silky smooth 60-144+ FPS preview.
"""

import os
import sys
import math
import numpy as np

def run_gl_viewer(model_path: str):
    try:
        import pyglet
        pyglet.options['shadow_window'] = False
        from pyglet import gl
        from pyglet.window import key, mouse
    except ImportError:
        print("Pyglet is not installed.")
        return

    from surascript.engine.suragl.model_loader import load_model

    model = load_model(model_path)
    if not model:
        print(f"Could not load model: {model_path}")
        return

    window = pyglet.window.Window(
        width=1000,
        height=750,
        caption=f"✨ SuraGL 3D Önizleme (Sura Frost) — {os.path.basename(model_path)}",
        resizable=True,
        vsync=True
    )

    # Orbit Camera
    yaw = 0.65
    pitch = 0.35
    b_min = np.nan_to_num(model.bounds_min, nan=-1.0)
    b_max = np.nan_to_num(model.bounds_max, nan=1.0)
    center = (b_min + b_max) * 0.5
    size = float(np.linalg.norm(b_max - b_min))
    cam_dist = max(3.0, size * 1.5) if size > 1e-3 else 5.0
    cam_target = center

    # Setup basic lighting & depth
    @window.event
    def on_resize(width, height):
        gl.glViewport(0, 0, width, height)
        return pyglet.event.EVENT_HANDLED

    last_x, last_y = 0, 0
    dragging = False

    @window.event
    def on_mouse_press(x, y, button, modifiers):
        nonlocal last_x, last_y, dragging
        dragging = True
        last_x, last_y = x, y

    @window.event
    def on_mouse_release(x, y, button, modifiers):
        nonlocal dragging
        dragging = False

    @window.event
    def on_mouse_drag(x, y, dx, dy, buttons, modifiers):
        nonlocal yaw, pitch
        yaw += dx * 0.01
        pitch = max(-1.45, min(1.45, pitch + dy * 0.01))

    @window.event
    def on_mouse_scroll(x, y, scroll_x, scroll_y):
        nonlocal cam_dist
        if scroll_y > 0:
            cam_dist = max(0.5, cam_dist * 0.9)
        else:
            cam_dist = min(500.0, cam_dist * 1.1)

    fps_display = pyglet.window.FPSDisplay(window=window)

    @window.event
    def on_draw():
        window.clear()
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glClearColor(0.08, 0.08, 0.1, 1.0)
        # Advance model animation if available
        if model.is_playing:
            model.update(1.0 / 60.0)

        fps_display.draw()

    pyglet.app.run()


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "hero"
    run_gl_viewer(path)
