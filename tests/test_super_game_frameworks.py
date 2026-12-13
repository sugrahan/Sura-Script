# -*- coding: utf-8 -*-
"""
Comprehensive Module & Small-Area Verification Tests for SUPER GAME Master Infrastructure.
Tests all 6 frameworks independently + cross-framework & SuraScript command integration.
"""

import json
import os
import shutil
import tempfile
import unittest

import numpy as np
from PIL import Image

from surascript.engine.commands import commands_hub
from surascript.engine.sura_intelligence import sura_intelligence
from surascript.engine.suragl.suragl_engine import SuraGLFallbackEngine
from surascript.frameworks import FRAMEWORK_MANIFEST
from surascript.frameworks.sura_world import (
    DATA_LICENSES,
    BlenderGISBridge,
    GeoFeature,
    GeoOrigin,
    QGISBridge,
    WorldRegionStreamer,
    build_urban_scene_obj,
    generate_satellite_terrain_texture,
    read_geojson,
    read_geopackage,
    read_geotiff_or_raster,
    wgs84_to_web_mercator,
    web_mercator_to_wgs84,
    write_geojson,
    write_geopackage,
)
from surascript.frameworks.sura_asset_pipeline import (
    AssetLibrary,
    AssetMemoryCache,
    export_procedural_building,
    export_procedural_prop,
    export_procedural_road_module,
    export_procedural_vehicle,
    inspect_supported_3d_formats,
    optimize_model_lods_and_collision,
    resize_texture_to_pot,
    verify_model_transfer,
)
from surascript.frameworks.sura_vehicle import (
    TrafficManager,
    VehicleAudioController,
    VehicleCameraRig,
    VehicleCustomization,
    VehiclePhysicsBody,
    VehicleSpec,
)
from surascript.frameworks.sura_environment import (
    AudioSource3D,
    DayNightCycle,
    DynamicPopulationController,
    DynamicWeatherSystem,
    SpatialAudioEngine,
)
from surascript.frameworks.sura_save import SuraSaveManager
from surascript.frameworks.sura_performance import (
    FPSProfiler,
    LODManager,
    OcclusionAndFrustumCuller,
    RenderableVolume,
    TextureStreamingManager,
)


class TestSuperGameFrameworks(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="sura_supergame_test_")

    def tearDown(self):
        if os.path.isdir(self.tmp_dir):
            shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_1_sura_world_crs_and_open_gis_formats(self):
        self.assertEqual(len(FRAMEWORK_MANIFEST), 6)
        self.assertIn("openstreetmap", DATA_LICENSES)
        self.assertIn("copernicus_dem", DATA_LICENSES)

        # CRS metric tangent-plane roundtrip (Karacabey small test patch)
        origin = GeoOrigin(origin_lat=40.2159844, origin_lon=28.3590588, origin_alt_m=38.0)
        self.assertEqual(origin.utm_zone, "35N")
        self.assertEqual(origin.utm_epsg, 32635)

        lx, ly, lz = origin.latlon_to_local(40.2168844, 28.3602588, 45.5)
        self.assertGreater(lx, 50.0)
        self.assertLess(lz, -50.0)
        self.assertAlmostEqual(ly, 7.5, places=3)
        lat_r, lon_r, alt_r = origin.local_to_latlon(lx, ly, lz)
        self.assertAlmostEqual(lat_r, 40.2168844, places=5)
        self.assertAlmostEqual(lon_r, 28.3602588, places=5)
        self.assertAlmostEqual(alt_r, 45.5, places=2)

        mx, my = wgs84_to_web_mercator(40.2159844, 28.3590588)
        wlat, wlon = web_mercator_to_wgs84(mx, my)
        self.assertAlmostEqual(wlat, 40.2159844, places=5)
        self.assertAlmostEqual(wlon, 28.3590588, places=5)

        # GeoJSON + GeoPackage roundtrips
        feats = [
            GeoFeature("pt_1", "Point", [28.359, 40.216], {"kind": "spawn"}),
            GeoFeature("rd_1", "LineString", [[28.358, 40.216], [28.360, 40.216]], {"highway": "primary"}),
            GeoFeature("bd_1", "Polygon", [[[28.359, 40.2162], [28.3594, 40.2162], [28.3594, 40.2165], [28.359, 40.2165], [28.359, 40.2162]]], {"building": "yes", "building:levels": "4"}),
        ]
        gj_path = write_geojson(os.path.join(self.tmp_dir, "patch.geojson"), feats)
        gj = read_geojson(gj_path)
        self.assertEqual(len(gj["features"]), 3)

        gpkg_path = write_geopackage(os.path.join(self.tmp_dir, "patch.gpkg"), feats, layer_name="karacabey_patch")
        gpkg = read_geopackage(gpkg_path)
        self.assertEqual(gpkg["layer"], "karacabey_patch")
        self.assertEqual(len(gpkg["features"]), 3)
        self.assertEqual(gpkg["features"][2].geometry_type, "Polygon")

        # Synthetic GeoTIFF with GeoTIFF IFD tags (33550 + 33922)
        tif_path = os.path.join(self.tmp_dir, "dem_patch.tif")
        arr = np.arange(16, dtype=np.uint8).reshape((4, 4)) * 10
        img = Image.fromarray(arr, mode="L")
        from PIL.TiffImagePlugin import ImageFileDirectory_v2
        ifd = ImageFileDirectory_v2()
        ifd[33550] = (0.0001, 0.0001, 0.0)
        ifd[33922] = (0.0, 0.0, 0.0, 28.358, 40.217, 0.0)
        img.save(tif_path, tiffinfo=ifd)
        gtiff = read_geotiff_or_raster(tif_path)
        self.assertTrue(gtiff["has_geotiff_tags"])
        self.assertIsNotNone(gtiff["bbox"])
        self.assertEqual(len(gtiff["elevation_grid"]), 4)

    def test_2_sura_world_urban_geometry_bridges_and_streaming(self):
        origin = GeoOrigin(origin_lat=40.2160, origin_lon=28.3590)
        feats = [
            GeoFeature("road_ew", "LineString", [[28.3580, 40.2160], [28.3590, 40.2160], [28.3600, 40.2160]], {"highway": "primary"}),
            GeoFeature("road_ns", "LineString", [[28.3590, 40.2152], [28.3590, 40.2160], [28.3590, 40.2168]], {"highway": "secondary"}),
            GeoFeature("bldg_1", "Polygon", [[[28.3592, 40.2162], [28.3595, 40.2162], [28.3595, 40.2165], [28.3592, 40.2165], [28.3592, 40.2162]]], {"building": "yes", "building:levels": "5"}),
            GeoFeature("park_1", "Polygon", [[[28.3582, 40.2162], [28.3587, 40.2162], [28.3587, 40.2166], [28.3582, 40.2166], [28.3582, 40.2162]]], {"leisure": "park"}),
        ]
        obj_res = build_urban_scene_obj(feats, origin, os.path.join(self.tmp_dir, "urban.obj"))
        self.assertEqual(obj_res["buildings"], 1)
        self.assertEqual(obj_res["road_segments"], 4)
        self.assertEqual(obj_res["sidewalk_segments"], 8)
        self.assertGreaterEqual(obj_res["intersections"], 1)
        self.assertTrue(os.path.isfile(obj_res["obj_path"]))
        self.assertTrue(os.path.isfile(obj_res["mtl_path"]))

        sat_png = generate_satellite_terrain_texture(feats, origin, os.path.join(self.tmp_dir, "sat.png"), span_meters=250.0, resolution=256)
        self.assertTrue(os.path.isfile(sat_png))

        # Regional Streaming
        loaded_log, unloaded_log = [], []
        streamer = WorldRegionStreamer(
            chunk_size_m=128.0,
            active_radius_chunks=1,
            on_chunk_load=lambda c: loaded_log.append(c.chunk_id),
            on_chunk_unload=lambda c: unloaded_log.append(c.chunk_id),
        )
        streamer.register_item(10.0, 10.0, "buildings", "bldg_1")
        streamer.register_item(420.0, 420.0, "buildings", "bldg_far")
        st1 = streamer.update_viewer(10.0, 10.0)
        self.assertIn((0, 0), st1["loaded"])
        st2 = streamer.update_viewer(420.0, 420.0)
        self.assertIn((0, 0), st2["unloaded"])
        self.assertIn((3, 3), st2["loaded"])

        # Honest Bridge Reports (never fake installed if missing)
        bg = BlenderGISBridge()
        qg = QGISBridge()
        b_rep = bg.get_status_report()
        q_rep = qg.get_status_report()
        self.assertIn("blendergis_version_target", b_rep)
        self.assertEqual(q_rep["recommended_ltr"], "3.44.15 'Solothurn'")
        self.assertIn("BLENDERGIS_INSTALLED_OK", bg.build_install_addon_script("C:/tmp/bgis.zip"))

    def test_3_sura_asset_pipeline_procedural_lod_and_cache(self):
        fmts = inspect_supported_3d_formats()
        self.assertIn(".glb", fmts["mesh_loaders"])
        self.assertIn(".blend", fmts["mesh_loaders"])

        asset_dir = os.path.join(self.tmp_dir, "assets")
        b_info = export_procedural_building(asset_dir, "city_apt", floors=4)
        v_info = export_procedural_vehicle(asset_dir, "police_sedan")
        r_info = export_procedural_road_module(asset_dir, "street_10m")
        p_info = export_procedural_prop(asset_dir, "streetlamp")
        for info in (b_info, v_info, r_info, p_info):
            self.assertTrue(os.path.isfile(info["obj_path"]))

        # Verify transfer + LOD + collision generation
        col_path = os.path.join(asset_dir, "city_apt.scol.json")
        xfer = verify_model_transfer(b_info["obj_path"])
        self.assertTrue(xfer["validator_valid"])
        self.assertTrue(xfer["materials_transferred"])
        self.assertGreater(xfer["lod_triangles"]["LOD0"], 0)
        nw, nh = resize_texture_to_pot(b_info["textures"]["diffuse"], max_size=64)
        self.assertEqual((nw, nh), (64, 64))

        # Library & LRU Memory Cache
        lib = AssetLibrary(asset_dir, cache_budget_mb=0.002)
        lib.register_asset("city_apt", "buildings", b_info["obj_path"], tags=["urban", "karacabey"])
        lib.register_asset("police_sedan", "vehicles", v_info["obj_path"], tags=["car"])
        lib.save_catalog()
        lib2 = AssetLibrary(asset_dir)
        self.assertEqual(len(lib2.find(category="vehicles")), 1)

        cache = AssetMemoryCache(max_budget_mb=0.002)  # ~2097 bytes
        cache.put("a", "data_a", size_bytes=1200)
        cache.put("b", "data_b", size_bytes=1200)
        self.assertGreaterEqual(cache.evictions, 1)

    def test_4_sura_vehicle_framework_all_subsystems(self):
        custom = VehicleCustomization(engine_level=3, tire_compound="sport", spoiler_enabled=True)
        car = VehiclePhysicsBody("hero_car", VehicleSpec(), custom)
        self.assertGreater(car.spec.max_engine_force_n, car.base_spec.max_engine_force_n)

        for _ in range(60):
            car.step(dt=1.0 / 60.0, throttle=1.0, steer_input=0.25, surface_grip_mult=0.9)
        self.assertGreater(car.speed_kmh, 15.0)
        self.assertNotEqual(round(car.yaw, 3), 0.0)

        # Structural damage degrades engine power
        dmg_stat = car.damage.apply_impact("front", 30.0)
        self.assertLess(dmg_stat["engine"], 100.0)
        self.assertLess(car.damage.engine_power_multiplier, 1.0)
        car.damage.repair_all()
        self.assertEqual(car.damage.engine, 100.0)

        # Traffic AI on road lane
        tm = TrafficManager(min_safe_gap_m=8.0, signal_cycle_sec=10.0)
        tm.add_lane("main_st", [(0.0, 0.0), (0.0, 200.0)])
        tm.spawn_agent("npc_car_1", "main_st", progress_m=0.0, max_speed_kmh=45.0)
        tm.spawn_agent("npc_car_2", "main_st", progress_m=20.0, max_speed_kmh=45.0)
        t_stat = tm.step(0.5)
        self.assertEqual(t_stat["active_vehicles"], 2)

        # Camera & Audio
        cam = VehicleCameraRig("chase")
        cam_out = cam.update(car.x, car.y, car.z, car.yaw, car.speed_kmh, 0.016)
        self.assertGreater(cam_out["fov"], 65.0)
        av = VehicleAudioController()
        av_out = av.update(car.rpm, car.lateral_slip)
        self.assertGreater(av_out["engine_pitch_hz"], 50.0)

    def test_5_sura_environment_daynight_weather_population_audio(self):
        cycle = DayNightCycle(time_of_day_hours=18.0, time_scale_hours_per_sec=1.0)
        self.assertEqual(cycle.lighting_state()["skybox"], "sunset")
        cycle.step(4.0)
        self.assertEqual(cycle.lighting_state()["skybox"], "night")

        weather = DynamicWeatherSystem("clear")
        weather.set_weather("rain")
        for _ in range(10):
            w_stat = weather.step(0.5)
        self.assertLess(w_stat["road_grip_multiplier"], 0.8)

        sgl = SuraGLFallbackEngine(320, 240)
        weather.sync_to_suragl(sgl, cycle)
        self.assertEqual(sgl.skybox_theme, 2)  # night

        pop = DynamicPopulationController()
        rush_clear = pop.compute_targets(8.5, "clear", current_fps=60.0)
        night_storm = pop.compute_targets(2.0, "storm", current_fps=30.0)
        self.assertGreater(rush_clear["target_npcs"], night_storm["target_npcs"])

        sa = SpatialAudioEngine()
        sa.set_listener((0.0, 0.0, 0.0), yaw_rad=0.0, vel=(0.0, 0.0, 0.0))
        sa.upsert_source(AudioSource3D("siren", position=(15.0, 0.0, 0.0), velocity=(-20.0, 0.0, 0.0)))
        ev = sa.evaluate_source("siren")
        self.assertGreater(ev["right_gain"], ev["left_gain"])  # sound is on +X right side
        self.assertGreater(ev["doppler_pitch"], 1.0)           # approaching listener

    def test_6_sura_save_performance_and_commands(self):
        # Save Framework: backup, gzip, migration & integrity
        saver = SuraSaveManager(self.tmp_dir, project_id="super_game_03")
        saver.save_slot("slot_1", {"player_hp": 95, "money": 500}, compressed=False, schema_version=1)
        saver.save_slot("slot_1", {"player_hp": 100, "money": 750}, compressed=False, schema_version=2)
        loaded = saver.load_slot("slot_1")
        self.assertEqual(loaded["state"]["money"], 750)
        self.assertTrue(os.path.isfile(saver._slot_path("slot_1") + ".bak"))

        gz_path = saver.save_slot("slot_gz", {"city": "Karacabey"}, compressed=True)
        self.assertTrue(os.path.isfile(gz_path))
        self.assertEqual(saver.load_slot("slot_gz", compressed=True)["state"]["city"], "Karacabey")

        # Tamper detection
        raw_path = saver._slot_path("slot_1")
        with open(raw_path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        doc["payload"]["state"]["money"] = 999999
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        with self.assertRaises(ValueError):
            saver.load_slot("slot_1", verify_checksum=True)

        # Performance Tools: LOD, Frustum/Occlusion Culling, Texture Streamer & FPS Profiler
        lod_mgr = LODManager(lod0_max_m=30.0, lod1_max_m=80.0, cull_max_m=200.0)
        self.assertEqual(lod_mgr.select_lod((0, 0, 0), (0, 0, 15)), "LOD0")
        self.assertEqual(lod_mgr.select_lod((0, 0, 0), (0, 0, 50)), "LOD1")
        self.assertEqual(lod_mgr.select_lod((0, 0, 0), (0, 0, 140)), "LOD2")
        self.assertEqual(lod_mgr.select_lod((0, 0, 0), (0, 0, 260)), "CULLED")

        vols = [
            RenderableVolume("near_building", (0.0, 5.0, 20.0), (10.0, 10.0, 4.0), is_occluder=True),
            RenderableVolume("hidden_crate", (0.0, 1.0, 50.0), (1.0, 1.0, 1.0), is_occluder=False),
            RenderableVolume("behind_cam", (0.0, 1.0, -30.0), (1.0, 1.0, 1.0), is_occluder=False),
        ]
        cull_res = OcclusionAndFrustumCuller.cull_scene((0.0, 2.0, 0.0), cam_yaw_rad=0.0, fov_deg=70.0, max_dist_m=150.0, objects=vols)
        self.assertIn("near_building", cull_res["visible"])
        self.assertIn("hidden_crate", cull_res["occluded"])
        self.assertIn("behind_cam", cull_res["frustum_culled"])

        tex_path = os.path.join(self.tmp_dir, "big_tex.png")
        Image.new("RGB", (512, 512), (90, 140, 200)).save(tex_path)
        streamer = TextureStreamingManager(vram_budget_mb=4.0)
        req_far = streamer.request_texture(tex_path, distance_m=150.0)
        req_near = streamer.request_texture(tex_path, distance_m=10.0)
        self.assertEqual(req_far["tier"], "low")
        self.assertEqual(req_near["tier"], "full")

        prof = FPSProfiler(target_fps=60.0)
        for ms in [15.8, 16.2, 16.5, 17.0, 22.0]:
            prof.record_frame(ms)
        prof.begin_scope("physics")
        _ = sum(range(1000))
        prof.end_scope("physics")
        rep_path = prof.export_markdown_report(os.path.join(self.tmp_dir, "perf.md"))
        self.assertTrue(os.path.isfile(rep_path))

        # Official SuraScript .super.* commands & Sura Intelligence validation
        sgl = SuraGLFallbackEngine(320, 240)
        ctx = {"variables": {}, "suragl": sgl}
        script = "\n".join([
            ".super.world.set_origin/40.2159/28.3590/38.0",
            ".super.vehicle.spawn/car_01/0/0/0",
            ".super.env.set_weather/rain/14.5",
            ".super.perf.report/perf_out",
        ])
        analysis = sura_intelligence.analyze(script, use_cache=False)
        self.assertEqual(len(analysis.unknown_commands), 0, f"Unknown commands: {[u.title for u in analysis.unknown_commands]}")
        commands_hub.execute(".super.world.set_origin/40.2159/28.3590/38.0", ctx)
        commands_hub.execute(".super.vehicle.spawn/car_01/0/0/0", ctx)
        commands_hub.execute(".super.env.set_weather/rain/14.5", ctx)
        commands_hub.execute(".super.perf.report/perf_out", ctx)
        self.assertEqual(ctx["super_geo_origin"].utm_zone, "35N")
        self.assertIn("car_01", ctx["super_vehicles"])
        self.assertIn("perf_out", ctx["variables"])


if __name__ == "__main__":
    unittest.main()
