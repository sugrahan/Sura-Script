import json
import os
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from surascript.engine.file_registry import (
    BINARY_PREFERRED_EXTENSIONS,
    ECOSYSTEM_TREE,
    ENGINE_NAME,
    ENGINE_VERSION,
    FORMAT_REGISTRY,
    FORMAT_VERSION,
    build_common_header,
    capture_project_snapshot,
    convert_sura_storage,
    create_template_document,
    decode_sura_binary,
    encode_sura_binary,
    ensure_common_header,
    evaluate_assertions,
    get_ecosystem_tree,
    inspect_binary_header,
    is_binary_sura_bytes,
    list_registered_formats,
    load_sura_file,
    save_sura_file,
    scan_project_to_sproj,
    scan_sura_directory,
    validate_document,
)
from surascript.editor.file_studio import SuraFileStudio


EXPECTED_FORMATS = {
    ".sproj": "Sura Project",
    ".sreplay": "Sura Replay",
    ".sprof": "Sura Profiler",
    ".strace": "Sura Trace",
    ".sdiag": "Sura Diagnostics",
    ".sbench": "Sura Benchmark",
    ".sassert": "Sura Assertions",
    ".ssnap": "Sura Snapshot",
}


class TestSuraFileRegistry(unittest.TestCase):
    def test_all_8_formats_and_ecosystem_tree(self):
        specs = list_registered_formats()
        self.assertEqual(len(specs), 8)
        self.assertEqual({s.extension: s.official_name for s in specs}, EXPECTED_FORMATS)
        self.assertEqual(BINARY_PREFERRED_EXTENSIONS, frozenset({".sreplay", ".ssnap", ".sprof"}))

        tree = get_ecosystem_tree()
        self.assertEqual(tree["DEVELOPMENT"], [".ss", ".sart", ".sproj"])
        self.assertEqual(
            tree["DEBUGGING & ANALYSIS"],
            [".sreplay", ".sprof", ".strace", ".sdiag", ".sbench", ".sassert", ".ssnap"],
        )
        self.assertEqual(tree["EXPORT"], ["Windows EXE", "Android APK"])

    def test_common_header_and_all_templates_validate(self):
        for ext, official_name in EXPECTED_FORMATS.items():
            hdr = build_common_header(ext)
            self.assertEqual(
                hdr,
                {
                    "format": official_name,
                    "extension": ext,
                    "format_version": FORMAT_VERSION,
                    "engine": ENGINE_NAME,
                    "engine_version": ENGINE_VERSION,
                },
            )
            doc = create_template_document(ext, name="TestUnit")
            res = validate_document(doc, expected_extension=ext)
            self.assertTrue(res.valid, f"{ext} template validation failed: {res.errors}")
            self.assertEqual(res.extension, ext)

    def test_schema_validators_detect_invalid_fields_and_repair(self):
        bad_sproj = {"extension": ".sproj", "project": {"name": "", "mode": "4d", "entry_script": ""}}
        res = validate_document(bad_sproj, expected_extension=".sproj")
        self.assertFalse(res.valid)
        self.assertTrue(any("format" in e for e in res.errors))
        self.assertTrue(any("project.mode" in e for e in res.errors))

        repaired = ensure_common_header({"project": {"name": "Fixed", "mode": "2d", "entry_script": "main.ss"}}, ".sproj")
        rep_res = validate_document(repaired, expected_extension=".sproj")
        self.assertTrue(rep_res.valid, rep_res.errors)

        bad_prof = create_template_document(".sprof")
        bad_prof["samples"].append({"frame": 99, "frame_ms": -5.0})
        self.assertFalse(validate_document(bad_prof, ".sprof").valid)

        bad_assert = create_template_document(".sassert")
        bad_assert["rules"].append(dict(bad_assert["rules"][0]))
        self.assertFalse(validate_document(bad_assert, ".sassert").valid)

    def test_large_chunked_binary_container_roundtrip_and_tamper_detection(self):
        # Generate a multi-chunk replay > 30 KB with 4 KB chunk size
        replay = create_template_document(".sreplay", name="LargeReplay")
        replay["frames"] = [
            {
                "tick": i,
                "dt": 0.0167,
                "inputs": ["W", "SHIFT"] if i % 2 == 0 else ["A"],
                "entities": [{"id": "player", "pos": [float(i), 0.0, -float(i) * 0.5]}],
            }
            for i in range(600)
        ]

        raw_bin = encode_sura_binary(replay, extension=".sreplay", chunk_size=4096)
        self.assertTrue(is_binary_sura_bytes(raw_bin))

        hdr = inspect_binary_header(raw_bin)
        self.assertEqual(hdr["format"], "Sura Replay")
        self.assertEqual(hdr["extension"], ".sreplay")
        self.assertGreater(hdr["chunk_count"], 2)

        decoded, _ = decode_sura_binary(raw_bin)
        self.assertEqual(len(decoded["frames"]), 600)
        self.assertEqual(decoded["frames"][-1]["tick"], 599)
        self.assertTrue(validate_document(decoded, ".sreplay").valid)

        # Flip 1 byte in the payload tail to verify CRC32 / SHA256 catches corruption
        tampered = bytearray(raw_bin)
        tampered[-5] ^= 0xFF
        with self.assertRaises(Exception):
            decode_sura_binary(bytes(tampered))

    def test_json_binary_conversion_project_scanner_snapshot_and_assertions(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj_dir = os.path.join(tmp, "demo_game")
            os.makedirs(proj_dir, exist_ok=True)
            with open(os.path.join(proj_dir, "main.ss"), "w", encoding="utf-8") as f:
                f.write('.app.window.title/"Demo"\n.suragl.scene.init/800/600/Demo\n')
            with open(os.path.join(proj_dir, "project.json"), "w", encoding="utf-8") as f:
                json.dump({"name": "DemoGame", "engine_mode": "3d", "entry": "main.ss"}, f)

            sproj = scan_project_to_sproj(proj_dir)
            self.assertTrue(validate_document(sproj, ".sproj").valid)
            self.assertIn("main.ss", sproj["files"]["scripts"])
            sproj_path = os.path.join(proj_dir, "demo_game.sproj")
            save_sura_file(sproj_path, sproj, binary=False)

            snap = capture_project_snapshot(proj_dir, label="Checkpoint1")
            self.assertTrue(validate_document(snap, ".ssnap").valid)
            self.assertIn("main.ss", snap["project_state"]["checksums"])
            snap_path = os.path.join(proj_dir, "cp1.ssnap")
            save_info = save_sura_file(snap_path, snap, binary=True)
            self.assertEqual(save_info["encoding"], "SURABIN1")

            loaded_snap, meta = load_sura_file(snap_path)
            self.assertEqual(meta["encoding"], "SURABIN1")
            self.assertEqual(loaded_snap["snapshot"]["label"], "Checkpoint1")

            # Convert binary snapshot -> JSON and back
            conv_json = convert_sura_storage(snap_path, to_binary=False)
            self.assertEqual(conv_json["encoding"], "JSON")
            conv_bin = convert_sura_storage(snap_path, to_binary=True)
            self.assertEqual(conv_bin["encoding"], "SURABIN1")

            # Assertions evaluation
            sassert = create_template_document(".sassert", name="Gate")
            eval_res = evaluate_assertions(sassert, sproj)
            self.assertTrue(eval_res["all_passed"])
            self.assertEqual(eval_res["passed"], 3)

            scanned = scan_sura_directory(proj_dir)
            exts = {item["extension"] for item in scanned}
            self.assertEqual(exts, {".ss", ".sproj", ".ssnap"})


class TestSuraFileStudioAndCLI(unittest.TestCase):
    def test_file_studio_gui_all_8_formats_convert_and_validate(self):
        root = tk.Tk()
        root.withdraw()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                studio = SuraFileStudio(root, initial_dir=tmp)
                for ext in EXPECTED_FORMATS:
                    studio.new_document(ext, name=f"Studio_{ext[1:]}")
                    root.update()
                    val = studio.validate_current()
                    self.assertTrue(val.valid, f"Studio validation failed for {ext}: {val.errors}")

                # Test editor JSON modification + storage conversion inside studio
                studio.new_document(".sprof", name="PerfCap")
                prof_path = os.path.join(tmp, "perf.sprof")
                studio.current_path = prof_path
                studio.save_current_file()
                self.assertTrue(os.path.isfile(prof_path))

                studio.convert_active_storage(to_binary=True)
                self.assertEqual(studio.current_meta["encoding"], "SURABIN1")
                loaded, meta = load_sura_file(prof_path)
                self.assertEqual(meta["encoding"], "SURABIN1")
                self.assertEqual(loaded["extension"], ".sprof")

                # Test validation engine button flow headless
                studio.new_document(".sassert", name="Gate")
                studio.run_assertions_against_sample_sproj()
                self.assertTrue(studio.current_doc["last_run"]["all_passed"])
        finally:
            root.destroy()

    def test_cli_validate_and_convert(self):
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        main_py = os.path.join(repo_root, "surascript", "main.py")
        with tempfile.TemporaryDirectory() as tmp:
            diag_path = os.path.join(tmp, "health.sdiag")
            save_sura_file(diag_path, create_template_document(".sdiag", name="CliDiag"), binary=False)

            p_val = subprocess.run(
                [sys.executable, main_py, "file-validate", diag_path],
                cwd=repo_root, capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_val.returncode, 0, p_val.stdout + p_val.stderr)
            self.assertIn("GECERLI (PASS)", p_val.stdout)

            p_conv = subprocess.run(
                [sys.executable, main_py, "file-convert", diag_path, "--binary"],
                cwd=repo_root, capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_conv.returncode, 0, p_conv.stdout + p_conv.stderr)
            self.assertIn("JSON -> SURABIN1", p_conv.stdout)

    def test_2d_and_3d_exclusive_provisioning_missing_format_blocks_and_ide_lockout(self):
        from surascript.engine.file_registry import (
            EXCLUSIVE_LOCK_FILENAME,
            REQUIRED_PROJECT_FORMATS,
            SuraProjectIntegrityError,
            is_exclusive_file,
            provision_project_ecosystem_files,
            read_sura_script_text,
            verify_project_ecosystem_integrity,
        )
        from surascript.engine.runner import SuraScriptRunner

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        main_py = os.path.join(repo_root, "surascript", "main.py")

        with tempfile.TemporaryDirectory() as tmp:
            for mode in ("2d", "3d"):
                proj_dir = os.path.join(tmp, f"proj_{mode}")
                os.makedirs(proj_dir, exist_ok=True)
                with open(os.path.join(proj_dir, "project.json"), "w", encoding="utf-8") as f:
                    json.dump({"name": f"proj_{mode}", "title": f"Proj {mode}", "engine_type": mode, "main_script": "main.ss"}, f)
                script_path = os.path.join(proj_dir, "main.ss")
                with open(script_path, "w", encoding="utf-8") as f:
                    f.write('.gameplay.set.hp/100\n.gameplay.log/"Exclusive OK"\n')

                created = provision_project_ecosystem_files(
                    proj_dir, name=f"Proj_{mode}", engine_mode=mode, exclusive=True, seal_scripts=True
                )
                # 1. All 8 formats created regardless of 2D or 3D
                self.assertEqual(set(created.keys()), set(REQUIRED_PROJECT_FORMATS))
                for ext, fpath in created.items():
                    self.assertTrue(os.path.isfile(fpath), f"Missing {ext} in {mode} project")
                    # External IDEs / JSON parsers cannot read raw file on disk
                    self.assertTrue(is_exclusive_file(fpath), f"{ext} must be sealed with SURAEXCL1")
                    with open(fpath, "rb") as rf:
                        raw = rf.read()
                    with self.assertRaises(Exception):
                        json.loads(raw.decode("utf-8"))

                # 2. main.ss sealed against external IDEs, only readable via Sura Script
                self.assertTrue(is_exclusive_file(script_path))
                with open(script_path, "rb") as rf:
                    raw_ss = rf.read()
                self.assertNotIn(b".gameplay.set.hp", raw_ss)
                self.assertIn(".gameplay.set.hp/100", read_sura_script_text(script_path))
                self.assertTrue(os.path.isfile(os.path.join(proj_dir, EXCLUSIVE_LOCK_FILENAME)))
                self.assertTrue(os.path.isfile(os.path.join(proj_dir, ".vscode", "settings.json")))

                # 3. Passes integrity & runs cleanly via SuraScriptRunner
                self.assertTrue(verify_project_ecosystem_integrity(proj_dir)["valid"])
                runner = SuraScriptRunner(enforce_category_order=False)
                runner.run_file(script_path)
                self.assertEqual(runner.gameplay.hp, 100)

                # 4. Delete ONE format (.sdiag) -> MUST FAIL & REFUSE TO RUN
                os.remove(created[".sdiag"])
                integrity_fail = verify_project_ecosystem_integrity(proj_dir, raise_on_error=False)
                self.assertFalse(integrity_fail["valid"])
                self.assertIn(".sdiag", integrity_fail["missing_formats"])

                with self.assertRaises(SuraProjectIntegrityError):
                    SuraScriptRunner(enforce_category_order=False).run_file(script_path)

                p_cli = subprocess.run(
                    [sys.executable, main_py, "run", script_path],
                    cwd=repo_root, capture_output=True, text=True, encoding="utf-8",
                )
                self.assertNotEqual(p_cli.returncode, 0)
                self.assertIn(".sdiag", p_cli.stdout + p_cli.stderr)


if __name__ == "__main__":
    unittest.main()
