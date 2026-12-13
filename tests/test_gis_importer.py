# -*- coding: utf-8 -*-
"""
Unit & Integration Tests for SuraScript GIS Importer & 3D Playtest Fixes.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import json
import unittest
from unittest.mock import MagicMock, patch
import tkinter as tk

from surascript.engine.gis_importer import (
    geocode_city,
    fetch_osm_data,
    fetch_elevations,
    build_world2d_from_osm,
    build_world3d_from_osm,
    import_city,
)
from surascript.engine.world_builder_core import World2DProject, World3DProject
from surascript.engine.sura_intelligence import sura_intelligence
from surascript.engine.commands import commands_hub
from surascript.engine.asset_engine import AssetEngine
from surascript.engine.gameplay_engine import GameplayEngine
from surascript.engine.suragl.suragl_engine import SuraGLFallbackEngine
from surascript.editor.world_builder_studio import SuraWorldBuilderStudio
from surascript.editor.code_editor import SuraScriptCodeEditor


FAKE_OSM_KARACABEY = {
    "lat": 40.2159844,
    "lon": 28.3590588,
    "radius_km": 0.5,
    "bbox": (40.2115, 28.3532, 40.2205, 28.3649),
    "elements": [
        {
            "type": "way",
            "id": 101,
            "tags": {"highway": "primary", "name": "Bursa Caddesi"},
            "geometry": [
                {"lat": 40.2160, "lon": 28.3540},
                {"lat": 40.2160, "lon": 28.3640},
            ],
        },
        {
            "type": "way",
            "id": 102,
            "tags": {"building": "yes", "building:levels": "3"},
            "geometry": [
                {"lat": 40.2175, "lon": 28.3575},
                {"lat": 40.2175, "lon": 28.3585},
                {"lat": 40.2182, "lon": 28.3585},
                {"lat": 40.2182, "lon": 28.3575},
            ],
        },
        {
            "type": "way",
            "id": 103,
            "tags": {"building": "apartments", "building:levels": "6"},
            "geometry": [
                {"lat": 40.2135, "lon": 28.3600},
                {"lat": 40.2135, "lon": 28.3610},
                {"lat": 40.2142, "lon": 28.3610},
                {"lat": 40.2142, "lon": 28.3600},
            ],
        },
        {
            "type": "way",
            "id": 104,
            "tags": {"leisure": "park", "name": "Atatürk Parkı"},
            "geometry": [
                {"lat": 40.2188, "lon": 28.3612},
                {"lat": 40.2188, "lon": 28.3624},
                {"lat": 40.2195, "lon": 28.3624},
                {"lat": 40.2195, "lon": 28.3612},
            ],
        },
        {
            "type": "way",
            "id": 105,
            "tags": {"waterway": "stream"},
            "geometry": [
                {"lat": 40.2122, "lon": 28.3545},
                {"lat": 40.2125, "lon": 28.3635},
            ],
        },
    ],
}


class _FakeHttpResponse:
    def __init__(self, payload: object):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestGISImporter(unittest.TestCase):

    def test_1_geocode_and_fetch_osm_and_elevations_offline_mock(self):
        nominatim_payload = [
            {
                "lat": "40.2159844",
                "lon": "28.3590588",
                "display_name": "Karacabey, Bursa, Türkiye",
                "boundingbox": ["40.19", "40.24", "28.33", "28.39"],
            }
        ]
        overpass_payload = {"elements": FAKE_OSM_KARACABEY["elements"]}
        osm06_payload = {
            "elements": [
                {"type": "node", "id": 1, "lat": 40.2160, "lon": 28.3540},
                {"type": "node", "id": 2, "lat": 40.2160, "lon": 28.3640},
                {"type": "way", "id": 101, "nodes": [1, 2], "tags": {"highway": "primary"}},
            ]
        }
        elevation_payload = {"elevation": [38.0, 41.5, 45.0, 39.0]}

        def _mock_urlopen(req, timeout=15.0):
            url = req.full_url
            if "nominatim" in url:
                return _FakeHttpResponse(nominatim_payload)
            if "api.openstreetmap.org/api/0.6/map.json" in url:
                return _FakeHttpResponse(osm06_payload)
            if "overpass" in url:
                return _FakeHttpResponse(overpass_payload)
            if "open-meteo" in url:
                return _FakeHttpResponse(elevation_payload)
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("urllib.request.urlopen", side_effect=_mock_urlopen):
            geo = geocode_city("Karacabey, Bursa")
            self.assertAlmostEqual(geo["lat"], 40.2159844, places=4)
            self.assertAlmostEqual(geo["lon"], 28.3590588, places=4)
            self.assertEqual(len(geo["bbox"]), 4)

            osm = fetch_osm_data(geo["lat"], geo["lon"], radius_km=0.5, use_cache=False)
            self.assertEqual(len(osm["elements"]), 5)
            self.assertGreaterEqual(len(osm["elements"][0]["geometry"]), 2)

            # Verify OSM API 0.6 fallback normalization directly
            from surascript.engine.gis_importer import _normalize_osm06_elements
            norm06 = _normalize_osm06_elements(osm06_payload["elements"])
            self.assertEqual(len(norm06), 1)
            self.assertEqual(len(norm06[0]["geometry"]), 2)

            elevs = fetch_elevations([40.21, 40.22, 40.215, 40.218], [28.35, 28.36, 28.355, 28.358])
            self.assertEqual(elevs, [38.0, 41.5, 45.0, 39.0])

    def test_2_build_world2d_from_osm_and_valid_surascript(self):
        proj = build_world2d_from_osm(FAKE_OSM_KARACABEY, proj_name="Karacabey, Bursa")
        self.assertIsInstance(proj, World2DProject)
        lvl = proj.active_level

        ground = lvl.get_layer("Ground")
        walls = lvl.get_layer("Walls")
        # Roads (8), parks (3), water (4), and building walls (12) present
        ground_vals = set(ground.grid.values())
        wall_vals = set(walls.grid.values())
        self.assertIn(8, ground_vals)
        self.assertIn(4, ground_vals)
        self.assertIn(3, ground_vals)
        self.assertIn(12, wall_vals)

        # PlayerStart safely placed on non-solid tile
        player = next((e for e in lvl.entities if e.kind == "PlayerStart"), None)
        self.assertIsNotNone(player)
        self.assertFalse(lvl.is_solid_at(player.col, player.row))

        code = proj.export_surascript()
        analysis = sura_intelligence.analyze(code, use_cache=False)
        self.assertEqual(len(analysis.unknown_commands), 0, f"Unknown: {[u.title for u in analysis.unknown_commands]}")

    def test_3_build_world3d_from_osm_with_elevations_and_valid_surascript(self):
        # 8x8 sample elevations with hills
        elevs = [20.0 + (i % 8) * 3.0 + (i // 8) * 2.0 for i in range(64)]
        proj = build_world3d_from_osm(
            FAKE_OSM_KARACABEY, elevations=elevs, proj_name="Karacabey 3D", sample_grid_size=8
        )
        self.assertIsInstance(proj, World3DProject)
        max_h = max(h for row in proj.terrain.heights for h in row)
        self.assertGreater(max_h, 0.0)

        kinds = {o.kind for o in proj.objects}
        self.assertIn("player_spawn", kinds)
        self.assertIn("house", kinds)
        self.assertIn("tower", kinds)

        code = proj.export_surascript()
        analysis = sura_intelligence.analyze(code, use_cache=False)
        self.assertEqual(len(analysis.unknown_commands), 0, f"Unknown: {[u.title for u in analysis.unknown_commands]}")

    def test_4_world_import_city_command_and_intelligence_keywords(self):
        w2d = build_world2d_from_osm(FAKE_OSM_KARACABEY, proj_name="Karacabey, Bursa")
        w3d = build_world3d_from_osm(FAKE_OSM_KARACABEY, elevations=[38.0] * 64, proj_name="Karacabey, Bursa")

        ctx = {
            "assets": AssetEngine(),
            "gameplay": GameplayEngine(),
            "suragl": SuraGLFallbackEngine(320, 240),
            "world_grid": {},
            "solid_tiles": set(),
            "variables": {},
        }

        with patch("surascript.engine.gis_importer.import_city", side_effect=[w2d, w3d]):
            res2 = commands_hub.execute('.world.import.city/"Karacabey, Bursa"/0.5/2d', ctx)
            self.assertEqual(res2, "Karacabey, Bursa")
            self.assertGreater(len(ctx["world_grid"]), 0)

            res3 = commands_hub.execute('.world.import.city/"Karacabey, Bursa"/0.5/3d', ctx)
            self.assertEqual(res3, "Karacabey, Bursa")
            self.assertIn("world3d_project", ctx)

        sura_intelligence.kb.ensure_fresh()
        results = sura_intelligence.kb.keyword_search("şehir", limit=10)
        cmd_names = [r.name for r in results]
        self.assertIn(".world.import.city", cmd_names)

    def test_5_world_builder_city_import_ui_and_3d_playtest_fix(self):
        import os
        w2d = build_world2d_from_osm(FAKE_OSM_KARACABEY, proj_name="Karacabey, Bursa")
        w3d = build_world3d_from_osm(FAKE_OSM_KARACABEY, elevations=[35.0] * 64, proj_name="Karacabey, Bursa")

        root = tk.Tk()
        root.withdraw()
        tmp_files = []
        try:
            with patch("surascript.editor.world_builder_studio.messagebox") as mock_mb, \
                 patch("surascript.engine.gis_importer.import_city", side_effect=[w2d, w3d]), \
                 patch("surascript.editor.world_builder_studio.subprocess.Popen") as mock_popen:

                studio = SuraWorldBuilderStudio(parent=root, initial_mode="2d")
                studio.city_entry_var.set("Karacabey, Bursa")
                studio._on_import_city(sync=True)
                self.assertEqual(studio.world2d.name, "Karacabey, Bursa")

                studio._switch_workspace_mode("3d")
                studio.active_mode_var.set("3d")
                studio._on_import_city(sync=True)
                self.assertEqual(studio.world3d.name, "Karacabey, Bursa")
                self.assertTrue(mock_mb.showinfo.called)

                # Playtesting in 3D standalone mode MUST launch main.py play <temp.ss>
                studio._on_playtest_world()
                self.assertEqual(mock_popen.call_count, 1)
                popen_args = mock_popen.call_args[0][0]
                self.assertIn("play", popen_args)
                tmp_files.append(popen_args[-1])
                with open(popen_args[-1], "r", encoding="utf-8") as f:
                    launched_code = f.read()
                self.assertIn(".suragl.init", launched_code)
                studio.root.destroy()

            # Code editor's _run_world_code must NOT pollute editor.text_area!
            editor = SuraScriptCodeEditor(root)
            editor.text_area.delete("1.0", tk.END)
            editor.text_area.insert("1.0", '// existing script\n.gameplay.log/"stay clean"')
            with patch("surascript.editor.code_editor.subprocess.Popen") as mock_ed_popen:
                with patch("surascript.editor.world_builder_studio.SuraWorldBuilderStudio") as mock_wb_cls:
                    editor.open_world_builder(initial_mode="3d")
                    on_run_cb = mock_wb_cls.call_args[1]["on_run_code"]
                    on_run_cb('.suragl.init/1280/720/"Test3D"\n.suragl.run.loop')
                    self.assertEqual(mock_ed_popen.call_count, 1)
                    ed_args = mock_ed_popen.call_args[0][0]
                    tmp_files.append(ed_args[-1])
                    self.assertNotIn(".suragl.init", editor.text_area.get("1.0", tk.END))
        finally:
            for p in tmp_files:
                if p and os.path.isfile(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
            root.destroy()


if __name__ == "__main__":
    unittest.main()
