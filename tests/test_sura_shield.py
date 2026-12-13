import json
import os
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from surascript.engine.file_registry import create_template_document
from surascript.engine.security import validate_safe_url
from surascript.security_shield.ai_gate import SuraAIGate, redact_project_content_for_ai
from surascript.security_shield.core import SecurityPolicyConfig, SecurityPolicyError, SecurityTamperError, SuraSecurityCore
from surascript.security_shield.file_guard import ALL_NATIVE_EXTENSIONS, SuraFileGuard, inspect_native_file_container
from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
from surascript.security_shield.runtime_guard import PluginManifest, SuraRuntimeGuard
from surascript.security_shield.security_lab import SuraSecurityLab
from surascript.security_shield.trust_manager import SuraTrustManager, sha256_file
from surascript.security_shield.vault import (
    SuraKeystoreManager,
    SuraVault,
    check_crypto_availability,
    derive_kek_argon2id,
    hkdf_derive_subkey,
)


class TestSuraVaultAndCrypto(unittest.TestCase):
    def test_crypto_primitives_kats_and_availability(self):
        avail = check_crypto_availability()
        self.assertTrue(avail["ready"])
        self.assertTrue(avail["aes_256_gcm"])
        self.assertTrue(avail["argon2id_available"])
        self.assertTrue(avail["ed25519"])

        # NIST AES-256-GCM Test Case 14 + RFC 5869 HKDF via Lab KATs
        SuraSecurityLab._test_aes_gcm_kat()
        SuraSecurityLab._test_hkdf_kat()

        # Key separation + Argon2id uniqueness with different salts
        kek1, p1 = derive_kek_argon2id("SuraStrong#2027")
        kek2, _ = derive_kek_argon2id("SuraStrong#2027")
        self.assertEqual(len(kek1), 32)
        self.assertNotEqual(kek1, kek2)
        self.assertNotEqual(
            hkdf_derive_subkey(kek1, b"enc"),
            hkdf_derive_subkey(kek1, b"sign"),
        )

    def test_chunked_vault_nonce_uniqueness_rotation_recovery_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            ks = SuraKeystoreManager(store_dir=os.path.join(tmp, "ks"))
            vault = SuraVault(keystore=ks)
            payload = os.urandom(10500)
            blob = vault.seal_bytes(
                payload,
                ".sreplay",
                "Sura Replay",
                passcode="OwnerPass#1",
                chunk_size=4096,
                compress=False,
                recovery_passphrase="RecoverPass#99",
            )
            hdr = vault.inspect_header(blob)
            self.assertEqual(hdr["cipher"], "AES-256-GCM")
            self.assertEqual(hdr["kdf"], "Argon2id")
            self.assertGreaterEqual(hdr["chunk_count"], 3)

            unsealed, _ = vault.unseal_bytes(blob, passcode="OwnerPass#1")
            self.assertEqual(unsealed, payload)

            # Wrong passcode fails closed
            with self.assertRaises(SecurityTamperError):
                vault.unseal_bytes(blob, passcode="WrongPass")

            # Recovery kit unseals cleanly
            recovered, _ = vault.unseal_bytes(blob, recovery_passphrase="RecoverPass#99")
            self.assertEqual(recovered, payload)

            # Key rotation invalidates old passcode
            rotated = vault.rotate_container_key(blob, old_passcode="OwnerPass#1", new_passcode="NewPass#2")
            with self.assertRaises(SecurityTamperError):
                vault.unseal_bytes(rotated, passcode="OwnerPass#1")
            unsealed2, _ = vault.unseal_bytes(rotated, passcode="NewPass#2")
            self.assertEqual(unsealed2, payload)


class TestSuraFileGuard10Formats(unittest.TestCase):
    def test_all_10_native_formats_vault_and_anti_downgrade(self):
        self.assertEqual(len(ALL_NATIVE_EXTENSIONS), 10)
        with tempfile.TemporaryDirectory() as tmp:
            ks = SuraKeystoreManager(store_dir=os.path.join(tmp, "ks"))
            fg = SuraFileGuard(vault=SuraVault(keystore=ks))

            for ext in ALL_NATIVE_EXTENSIONS:
                fpath = os.path.join(tmp, f"item{ext}")
                if ext == ".ss":
                    content = '.gameplay.set.hp/100\n'
                elif ext == ".sart":
                    from surascript.engine.sart import SartDocument
                    content = SartDocument(name="GuardTree").to_dict()
                else:
                    content = create_template_document(ext, name="GuardTest")

                fg.save_vault_protected(fpath, content, passcode="GuardPass#1")
                info = inspect_native_file_container(fpath)
                self.assertEqual(info["container"], "SURAVAULT1")

                loaded, _ = fg.load_verified(fpath, passcode="GuardPass#1", require_vault=True)
                self.assertIsNotNone(loaded)

            # Anti-downgrade rejects plain file when require_vault=True
            plain_sproj = os.path.join(tmp, "legacy.sproj")
            with open(plain_sproj, "w", encoding="utf-8") as f:
                json.dump(create_template_document(".sproj", name="Legacy"), f)
            with self.assertRaises(SecurityPolicyError):
                fg.load_verified(plain_sproj, require_vault=True)


class TestTrustRuntimeGuardAndAIGate(unittest.TestCase):
    def test_trust_manager_ed25519_revocation_and_sandboxed_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            ks = SuraKeystoreManager(store_dir=os.path.join(tmp, "ks"))
            stm = SuraTrustManager(trust_dir=os.path.join(tmp, "trust"), keystore=ks)
            srg = SuraRuntimeGuard(trust_manager=stm)

            kpi = ks.generate_ed25519_keypair(key_id="pub_dev")
            stm.add_trusted_publisher("pub_dev", "Verified Dev", kpi["public_key_b64"])

            pdir = os.path.join(tmp, "plugin_sample")
            os.makedirs(pdir, exist_ok=True)
            ep = os.path.join(pdir, "mod.py")
            with open(ep, "w", encoding="utf-8") as f:
                f.write("import os\ndef run_plugin(action, payload):\n    return {'act': action, 'iso': os.environ.get('SURA_PLUGIN_SANDBOX')}\n")

            # Unsigned plugin rejected
            m_unsigned = {
                "plugin_id": "dev.sample",
                "name": "Sample",
                "version": "1.0.0",
                "publisher_id": "pub_dev",
                "entrypoint": "mod.py",
                "entrypoint_sha256": sha256_file(ep),
                "permissions": ["compute_only"],
                "dependencies": ["numpy>=1.0"],
            }
            with open(os.path.join(pdir, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(m_unsigned, f)
            with self.assertRaises(SecurityPolicyError):
                srg.verify_plugin(pdir)

            # Signed plugin verified & runs in isolated subprocess
            pm = PluginManifest.from_dict(m_unsigned)
            m_unsigned["signature_b64"] = stm.sign_payload(pm.canonical_signing_bytes(), "pub_dev")
            with open(os.path.join(pdir, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(m_unsigned, f)

            out = srg.execute_plugin_sandboxed(pdir, "check", {})
            self.assertTrue(out["ok"])
            self.assertEqual(out["result"]["iso"], "1")

            # Unauthorized capability denied
            with self.assertRaises(SecurityPolicyError):
                srg.check_plugin_permission("dev.sample", "net_egress_allowlist")

            # Revoking publisher blocks subsequent verification
            stm.revoke_publisher("pub_dev", "Compromised test")
            with self.assertRaises(SecurityPolicyError):
                srg.verify_plugin(pdir)

    def test_ai_gate_least_privilege_redaction_human_approval_isolation_and_ssrf(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = os.path.join(tmp, "proj")
            os.makedirs(proj, exist_ok=True)
            f_ok = os.path.join(proj, "main.ss")
            f_unselected = os.path.join(proj, "secret_notes.ss")
            f_creds = os.path.join(proj, "credentials.enc.json")

            with open(f_ok, "w", encoding="utf-8") as f:
                f.write('.gameplay.log/"api=sk-1234567890abcdef1234"\n')
            with open(f_unselected, "w", encoding="utf-8") as f:
                f.write('.gameplay.log/"Not selected"\n')
            with open(f_creds, "w", encoding="utf-8") as f:
                f.write('{"token":"topsecret"}')

            gate = SuraAIGate(proj)
            with self.assertRaises(SecurityPolicyError):
                gate.read_selected_file(f_ok)
            with self.assertRaises(SecurityPolicyError):
                gate.allow_file(f_creds)

            gate.allow_file(f_ok)
            masked = gate.read_selected_file(f_ok)
            self.assertNotIn("sk-1234567890abcdef1234", masked)
            self.assertIn("[REDACTED:API_KEY]", masked)
            with self.assertRaises(SecurityPolicyError):
                gate.read_selected_file(f_unselected)

            # Human approval required for write
            prop = gate.propose_file_write(f_ok, '.gameplay.log/"Updated"\n', rationale="Clean log")
            with self.assertRaises(SecurityPolicyError):
                gate.approve_and_apply_write(prop.proposal_id, approved_by_user=False)

            prop2 = gate.propose_file_write(f_ok, '.gameplay.log/"Approved"\n', rationale="Approved")
            gate.approve_and_apply_write(prop2.proposal_id, approved_by_user=True)
            self.assertIn("Approved", gate.read_selected_file(f_ok))

            # OS-isolated AI execution sees ONLY allowed files and isolated env
            iso_res = gate.run_isolated_ai_analysis("import os\nRESULT = (len(ALLOWED_FILES), os.environ.get('SURA_AI_ISOLATED'))")
            self.assertEqual(iso_res["result"], [1, "1"])

            # External egress & SSRF defense
            with self.assertRaises(SecurityPolicyError):
                gate.validate_egress("openai", "https://api.openai.com/v1/chat/completions", user_approved=False)
            gate.approve_external_provider("openai", True)
            self.assertEqual(
                gate.validate_egress("openai", "https://api.openai.com/v1/chat/completions"),
                "https://api.openai.com/v1/chat/completions",
            )
            with self.assertRaises(PermissionError):
                validate_safe_url("http://127.0.0.1:8080/internal", allow_private=False)


class TestSHSBSecurityCenterUIAndLab(unittest.TestCase):
    def test_shsb_policy_center_ui_and_lab_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            core = SuraSecurityCore(state_dir=os.path.join(tmp, "sec"))
            self.assertTrue(core.authorize("untrusted", "read", "secret.ss").allowed is False)
            core.grant_capability("trusted_mod", "read", os.path.join(tmp, "safe.ss"))
            self.assertTrue(core.authorize("trusted_mod", "read", os.path.join(tmp, "safe.ss")).allowed)

            shsb = SuraHardwareSecurityBridge(secret_store_dir=os.path.join(tmp, "shsb"))
            caps = shsb.detect_capabilities()
            self.assertIn(caps.os_family, ("windows", "macos", "android", "linux"))
            shsb.store_api_credential("openai", "sk-test-1234567890")
            self.assertEqual(shsb.retrieve_api_credential("openai"), "sk-test-1234567890")

            # SSC-UI renders all 11 sections in Light & Dark mode connected to live backends
            from surascript.editor.security_center import SuraSecurityCenter, SECTIONS
            self.assertEqual(len(SECTIONS), 11)
            root = tk.Tk()
            root.withdraw()
            try:
                center = SuraSecurityCenter(root, project_dir=tmp, dark_mode=False)
                for key, _ in SECTIONS:
                    center.select_section(key)
                    root.update()
                center.toggle_theme()
                self.assertTrue(center.dark_mode)
                lab_rep = center.run_security_lab_now()
                self.assertTrue(lab_rep["all_passed"], lab_rep["results"])
            finally:
                root.destroy()

            # Run CLI security-lab & export .sdiag
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            main_py = os.path.join(repo_root, "surascript", "main.py")
            sdiag_out = os.path.join(tmp, "lab_audit.sdiag")
            p = subprocess.run(
                [sys.executable, main_py, "security-lab", "--sdiag", sdiag_out],
                cwd=repo_root, capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(os.path.isfile(sdiag_out))

    def test_adversarial_escape_and_tamper_defenses(self):
        from surascript.editor.automation_engine import execute_automation
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Path prefix confusion attack (/tmp/proj vs /tmp/proj_secrets)
            core = SuraSecurityCore(state_dir=os.path.join(tmp, "sec"))
            core.grant_capability("bot", "read", os.path.join(tmp, "proj"))
            self.assertTrue(core.authorize("bot", "read", os.path.join(tmp, "proj", "ok.ss")).allowed)
            self.assertFalse(core.authorize("bot", "read", os.path.join(tmp, "proj_secrets", "key.txt")).allowed)

            # 2. Signature stripping & extension-swap tamper attacks on SURAVAULT1
            ks = SuraKeystoreManager(store_dir=os.path.join(tmp, "ks"))
            v = SuraVault(keystore=ks)
            kpi = ks.generate_ed25519_keypair("pub_adv")
            blob = v.seal_bytes(b"secret", ".sproj", "Sura Project", passcode="P@ss1", signer_key_id="pub_adv")
            stripped = blob[:-68] + b"\x00\x00\x00\x00"
            with self.assertRaises(SecurityTamperError):
                v.unseal_bytes(stripped, passcode="P@ss1", verify_public_key_b64=kpi["public_key_b64"])

            fg = SuraFileGuard(vault=v)
            sassert_path = os.path.join(tmp, "rules.sassert")
            fg.save_vault_protected(sassert_path, create_template_document(".sassert"), passcode="P@ss1")
            swapped = os.path.join(tmp, "fake.ss")
            os.replace(sassert_path, swapped)
            with self.assertRaises(SecurityTamperError):
                fg.load_verified(swapped, passcode="P@ss1", require_vault=True)

            # 3. SSRF CRLF, userinfo@, IPv6-mapped IPv4, link-local attacks
            for bad_url in (
                "http://127.0.0.1\r\nHost:evil/",
                "https://user:pass@api.openai.com/v1",
                "http://[::ffff:127.0.0.1]/admin",
                "http://169.254.169.254/latest/meta-data/",
            ):
                with self.assertRaises(PermissionError):
                    validate_safe_url(bad_url, allow_private=False)

            # 4. Automation run_python __subclasses__ & import escape attempt
            for evil_py in (
                "result = [c.__name__ for c in ().__class__.__bases__[0].__subclasses__()]",
                "import os\nresult = os.listdir('.')",
            ):
                rep = execute_automation(
                    {"id": "atk", "title": "atk", "steps": [{"action": "run_python", "title": "atk", "params": {"code": evil_py, "output_var": "r"}}]},
                    workspace_dir=tmp,
                )
                self.assertFalse(rep["ok"], f"Escape should fail: {evil_py}")

            # 5. Plugin sandbox escapes (arbitrary read, write, socket, subprocess, ctypes)
            secret_outside = os.path.join(tmp, "secret_outside.txt")
            with open(secret_outside, "w", encoding="utf-8") as f:
                f.write("SECRET_OUTSIDE_VALUE")

            stm = SuraTrustManager(trust_dir=os.path.join(tmp, "trust"), keystore=ks)
            srg = SuraRuntimeGuard(trust_manager=stm)
            stm.add_trusted_publisher("pub_adv", "Adv Pub", kpi["public_key_b64"])

            pdir = os.path.join(tmp, "evil_plug")
            os.makedirs(pdir, exist_ok=True)
            ep = os.path.join(pdir, "p.py")
            for code in (
                f"def run_plugin(a, p):\n    return open({secret_outside!r}).read()\n",
                "def run_plugin(a, p):\n    return open('drop.txt', 'w').write('x')\n",
                "import socket\ndef run_plugin(a, p):\n    return socket.getaddrinfo('example.com', 80)\n",
                "import subprocess\ndef run_plugin(a, p):\n    return subprocess.Popen(['whoami'])\n",
                "import ctypes\ndef run_plugin(a, p):\n    return ctypes.CDLL('kernel32.dll')\n",
            ):
                with open(ep, "w", encoding="utf-8") as f:
                    f.write(code)
                m = {
                    "plugin_id": "adv.plug", "name": "Adv", "version": "1",
                    "publisher_id": "pub_adv", "entrypoint": "p.py",
                    "entrypoint_sha256": sha256_file(ep), "permissions": ["compute_only"],
                }
                m["signature_b64"] = stm.sign_payload(PluginManifest.from_dict(m).canonical_signing_bytes(), "pub_adv")
                with open(os.path.join(pdir, "manifest.json"), "w", encoding="utf-8") as f:
                    json.dump(m, f)
                with self.assertRaises(SecurityPolicyError, msg=f"Plugin attack bypassed: {code}"):
                    srg.execute_plugin_sandboxed(pdir, "go", {})

            # 6. AI Gate escapes (outside read, write, dunder, socket, CRLF URL, token masking)
            proj = os.path.join(tmp, "ai_p")
            os.makedirs(proj, exist_ok=True)
            gate = SuraAIGate(proj)
            for ai_code in (
                f"RESULT = open({secret_outside!r}).read()",
                "RESULT = open('pwn.txt', 'w').write('x')",
                "RESULT = ().__class__.__bases__[0].__subclasses__()",
                "import socket\nRESULT = socket.getaddrinfo('example.com', 80)",
            ):
                with self.assertRaises(SecurityPolicyError, msg=f"AI isolation attack bypassed: {ai_code}"):
                    gate.run_isolated_ai_analysis(ai_code)

            gate.approve_external_provider("custom", True)
            for bad_ai_url in (
                "http://127.0.0.1\r\nHost:evil/",
                "https://user:secret@localhost:11434/v1",
                "https://[::ffff:169.254.169.254]/latest",
            ):
                with self.assertRaises(SecurityPolicyError):
                    gate.validate_egress("custom", bad_ai_url)

            masked = redact_project_content_for_ai("ghp_1234567890abcdefghijklmnop Bearer topsec_tok https://alice:pw@example.com")
            self.assertNotIn("ghp_1234567890abcdefghijklmnop", masked)
            self.assertNotIn("topsec_tok", masked)
            self.assertNotIn(":pw@", masked)

    def test_external_ide_blocks_and_error_traps(self):
        from surascript.engine.file_registry import (
            provision_project_ecosystem_files,
            read_sura_script_text,
            verify_project_ecosystem_integrity,
        )
        from surascript.security_shield.ide_guard import (
            SuraExternalIDEBlockedError,
            assert_authorized_sura_environment,
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        main_py = os.path.join(repo_root, "surascript", "main.py")

        with tempfile.TemporaryDirectory() as tmp:
            proj_dir = os.path.join(tmp, "exclusive_proj")
            os.makedirs(proj_dir, exist_ok=True)
            script_path = os.path.join(proj_dir, "main.ss")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write('.gameplay.set.hp/100\n')
            created = provision_project_ecosystem_files(
                proj_dir, name="ExclusiveProj", engine_mode="3d", exclusive=True, seal_scripts=True
            )

            # 1. Verify VS Code / Cursor / Windsurf folderOpen error task & PyCharm .idea lockout manifests exist
            self.assertTrue(os.path.isfile(os.path.join(proj_dir, ".vscode", "tasks.json")))
            self.assertTrue(os.path.isfile(os.path.join(proj_dir, ".idea", ".name")))
            with open(os.path.join(proj_dir, ".vscode", "tasks.json"), "r", encoding="utf-8") as tf:
                tasks_data = json.load(tf)
            self.assertEqual(tasks_data["tasks"][0]["runOptions"]["runOn"], "folderOpen")

            # 2. Opening from VS Code, Cursor, PyCharm, Windsurf, or Zed MUST fail with SuraExternalIDEBlockedError
            for var_name, val in (
                ("VSCODE_PID", "99999"),
                ("CURSOR_TRACE_ID", "cursor-123"),
                ("PYCHARM_HOSTED", "1"),
                ("WINDSURF_IPC_HOOK", "/tmp/ws"),
                ("ZED_TERM", "true"),
            ):
                fake_env = dict(os.environ)
                fake_env[var_name] = val
                with self.assertRaises(SuraExternalIDEBlockedError):
                    assert_authorized_sura_environment(project_dir=proj_dir, check_windows=False, env=fake_env)

                # CLI run & ide-check under external IDE environment MUST exit non-zero and print error
                p_run = subprocess.run(
                    [sys.executable, main_py, "run", script_path],
                    cwd=repo_root, env=fake_env, capture_output=True, text=True, encoding="utf-8",
                )
                self.assertNotEqual(p_run.returncode, 0)
                self.assertIn("IDE", p_run.stdout + p_run.stderr)

            # 3. Direct Sura Script session passes cleanly
            self.assertTrue(verify_project_ecosystem_integrity(proj_dir, raise_on_error=True)["valid"])
            self.assertIn(".gameplay.set.hp/100", read_sura_script_text(script_path))

            # 4. Foreign IDE workspace config (.code-workspace or .vscode/launch.json) triggers block
            with open(os.path.join(proj_dir, "foreign.code-workspace"), "w", encoding="utf-8") as fw:
                fw.write("{}")
            with self.assertRaises(SuraExternalIDEBlockedError):
                assert_authorized_sura_environment(project_dir=proj_dir, check_windows=False)


if __name__ == "__main__":
    unittest.main()
