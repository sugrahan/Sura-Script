"""
SuraGL 3D & Hybrid Cinematic Demo.
Interactive demonstration of:
- 3D Procedural Dungeon Geometry (Raymarching & SDF)
- Dynamic Flickering Torches & Glowing Floating Crystal
- Physically Based Rendering (Cook-Torrance PBR)
- Screen Space Ambient Occlusion (SSAO)
- Volumetric God Rays
- Multi-pass HDR Bloom
- ACES Filmic Tone Mapping
- Dynamic LUT Themes (1-6 keys)
- Hybrid ASCII Shading vs Photorealistic 3D (TAB key)
- 6DOF WASD + Mouse Free Camera Navigation
"""

import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from surascript.engine.suragl import SuraGLEngine


def main():
    print("=" * 60)
    print("  SuraGL: Yeni Nesil 3D / Hibrit Donanim Hizlandirmali Render Motoru")
    print("=" * 60)
    print("Kontroller:")
    print("  [W, A, S, D]        : 3D Dunyada Hareket Et")
    print("  [Space / Shift]     : Yukari / Asagi Uc")
    print("  [Fare Surukle]      : Etrafa Bak (Kamera Acisi)")
    print("  [TAB]               : Hibrit ASCII <-> 3D PBR Modu Degistir")
    print("  [1 - 6]             : Sinematik LUT Renk Paleti Sec:")
    print("                        1: Natural, 2: Cyberpunk, 3: Matrix Green,")
    print("                        4: Noir Siyah/Beyaz, 5: Dungeon Amber, 6: Blood Boss")
    print("  [B]                 : HDR Bloom Ac/Kapat")
    print("  [G]                 : Volumetric God Rays (Isik Suzulmesi) Ac/Kapat")
    print("  [O]                 : SSAO (Ortam Karartmasi) Ac/Kapat")
    print("  [ESC]               : Cikis")
    print("=" * 60)

    engine = SuraGLEngine(
        width=1280,
        height=720,
        title="SuraGL v2.0 - 3D / Hybrid Cinematic Showcase",
        vsync=True
    )
    engine.set_quality("high")

    try:
        from pyglet.window import key as pkey
        orig_press = engine.window._event_handlers if hasattr(engine.window, "_event_handlers") else None

        @engine.window.event
        def on_key_press(symbol, modifiers):
            engine.keys_down.add(symbol)
            if symbol == pkey.ESCAPE:
                engine.window.close()
            elif symbol == pkey.TAB:
                engine.enable_ascii_hybrid = not engine.enable_ascii_hybrid
            elif symbol == pkey.F1:
                engine.set_scene_mode("dungeon")
            elif symbol == pkey.F2:
                engine.set_scene_mode("cyberpunk")
            elif symbol == pkey.F3:
                engine.set_scene_mode("infinite_world")
            elif symbol == pkey.F4:
                engine.set_scene_mode("blank")
            elif symbol == pkey._7:
                engine.set_skybox("day")
            elif symbol == pkey._8:
                engine.set_skybox("sunset")
            elif symbol == pkey._9:
                engine.set_skybox("night")
            elif symbol == pkey._0:
                engine.set_skybox("cyberpunk")
            elif symbol == pkey._1:
                engine.lut_theme = 0
            elif symbol == pkey._2:
                engine.lut_theme = 1
            elif symbol == pkey._3:
                engine.lut_theme = 2
            elif symbol == pkey._4:
                engine.lut_theme = 3
            elif symbol == pkey._5:
                engine.lut_theme = 4
            elif symbol == pkey._6:
                engine.lut_theme = 5
            elif symbol == pkey.B:
                engine.enable_bloom = not engine.enable_bloom
            elif symbol == pkey.G:
                engine.enable_godrays = not engine.enable_godrays
            elif symbol == pkey.O:
                engine.enable_ssao = not engine.enable_ssao
    except Exception:
        pass

    engine.run()


if __name__ == "__main__":
    main()
