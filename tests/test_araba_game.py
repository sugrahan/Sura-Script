import os
import unittest
import pygame

# Run in headless mode for automated testing
os.environ["SDL_VIDEODRIVER"] = "dummy"

from surascript.engine.runner import SuraScriptRunner

class TestArabaGame(unittest.TestCase):
    def setUp(self):
        self.project_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "projects", "araba"))
        self.main_ss = os.path.join(self.project_dir, "main.ss")

    def test_araba_script_initialization_and_loop(self):
        """Tests that projects/araba/main.ss loads all assets, sets up hitboxes, and runs frames without error."""
        runner = SuraScriptRunner(enforce_category_order=False)
        runner.context["script_dir"] = self.project_dir
        
        with open(self.main_ss, "r", encoding="utf-8") as f:
            code = f.read()

        # Execute up to game loop setup
        stop_marker = "LABEL oyun_dongusu"
        setup_code = code[:code.find(stop_marker) + len(stop_marker)]
        fast_setup_code = setup_code.replace("SLEEP 1000", "SLEEP 1")
        
        runner.execute_script(fast_setup_code)

        ctx = runner.context
        # Check window/screen init
        self.assertIn("engine2d", ctx)
        e2d = ctx["engine2d"]
        self.assertIsNotNone(e2d)
        self.assertEqual(e2d.virtual_width, 576)
        self.assertEqual(e2d.virtual_height, 576)

        # Check sprites loaded in engine2d
        self.assertIn("harita", e2d.sprites)
        self.assertIn("araba", e2d.sprites)
        self.assertIn("rakip", e2d.sprites)

        # Check placed assets
        placed = ctx.get("placed_assets_dict", {})
        self.assertIn("araba", placed)
        self.assertIn("rakip", placed)
        self.assertIn("duvar_sol", placed)
        self.assertIn("bitis", placed)

        # Check initial positions
        initial_araba_y = placed["araba"]["y"]
        initial_rakip_y = placed["rakip"]["y"]

        # Check physics push moves rakip upwards (y decreases)
        from surascript.engine.commands import cmd_physics_push
        cmd_physics_push(ctx, "rakip", 0, -1, 2)
        self.assertLess(placed["rakip"]["y"], initial_rakip_y)

        # Check key bindings exist
        bindings = ctx.get("key_bindings", {})
        self.assertTrue("w" in bindings or "[w]" in bindings)
        self.assertTrue("s" in bindings or "[s]" in bindings)
        self.assertTrue("a" in bindings or "[a]" in bindings)
        self.assertTrue("d" in bindings or "[d]" in bindings)
        self.assertTrue("n" in bindings or "[n]" in bindings)

        # Check collision pairs and triggers
        collision_pairs = ctx.get("collision_pairs", set())
        self.assertIn(("araba", "duvar_sol"), collision_pairs)
        self.assertIn(("araba", "bitis"), collision_pairs)

        on_hit = ctx.get("on_hit_triggers", {})
        self.assertEqual(on_hit.get(("araba", "bitis")), "oyuncu_kazandi")
        self.assertEqual(on_hit.get(("rakip", "bitis")), "rakip_kazandi")

    def test_araba_collision_trigger(self):
        """Tests that when player reaches bitis sensor, collision trigger jumps to oyuncu_kazandi."""
        runner = SuraScriptRunner(enforce_category_order=False)
        runner.context["script_dir"] = self.project_dir
        with open(self.main_ss, "r", encoding="utf-8") as f:
            code = f.read()

        # Quick script that registers collision and triggers render
        fast_code = code[:code.find("GOTO geri_sayim")]
        runner.execute_script(fast_code)

        # Index labels from the full script so jump_to_label works
        for idx, line in enumerate(code.splitlines()):
            if line.strip().upper().startswith("LABEL "):
                runner.labels[line.strip().split()[1]] = idx
        
        # Position araba directly inside bitis hitbox (105, 100, w=363, h=40)
        runner.context["placed_assets_dict"]["araba"] = {"x": 200, "y": 110, "z": 0}
        
        # Trigger render which checks collisions
        from surascript.engine.commands import cmd_engine_render
        cmd_engine_render(runner.context)

        # Verify runner jumped towards oyuncu_kazandi
        target_idx = runner.labels.get("oyuncu_kazandi")
        self.assertEqual(runner.pc, target_idx)

if __name__ == "__main__":
    unittest.main()
