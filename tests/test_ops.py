import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from killshot_ops import CredentialProfile, CredentialStore, OpsError, ProfileStore, SliverOrchestrator, TargetProfile
from killshot_modules import get_module


class ProfileTests(unittest.TestCase):
    def test_profile_store_never_contains_password_or_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ProfileStore(Path(tmp))
            store.save(TargetProfile(name="lab", host="192.0.2.10", username="tester",
                                     auth="prompt", authorized=True))
            text = store.path.read_text()
            self.assertNotIn("password", text.lower())
            self.assertNotIn("ntlm", text.lower())
            loaded = store.load_all()["lab"]
            self.assertEqual(loaded.host, "192.0.2.10")

    def test_profile_can_be_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ProfileStore(Path(tmp))
            store.save(TargetProfile(name="lab", host="192.0.2.10", username="tester",
                                     auth="prompt", authorized=True))
            self.assertTrue(store.delete("lab"))
            self.assertEqual(store.load_all(), {})

    def test_password_vault_encrypts_and_resolves_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = CredentialStore(Path(tmp))
            store.save(CredentialProfile(name="admin", username="operator"), "not-plaintext")
            self.assertNotIn("not-plaintext", store.path.read_text())
            profile, password = store.resolve("admin")
            self.assertEqual(profile.username, "operator")
            self.assertEqual(password, "not-plaintext")
            self.assertEqual(store.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(store.key_path.stat().st_mode & 0o777, 0o600)

    def test_unauthorized_profile_cannot_create_orchestrator(self):
        profile = TargetProfile(name="lab", host="192.0.2.10", username="tester",
                                auth="prompt", authorized=False)
        with self.assertRaises(OpsError):
            SliverOrchestrator(profile)


class CacheTests(unittest.TestCase):
    def test_cache_key_changes_with_callback(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = Path(tmp) / "server"
            server.write_bytes(b"server")
            base = TargetProfile(name="lab", host="192.0.2.10", username="tester", auth="prompt",
                                 authorized=True, server_binary=str(server), callback="127.0.0.1")
            changed = TargetProfile(**{**base.__dict__, "callback": "192.0.2.20"})
            first = SliverOrchestrator(base, state_dir=Path(tmp)).cache_key()
            second = SliverOrchestrator(changed, state_dir=Path(tmp)).cache_key()
            self.assertNotEqual(first, second)

    def test_cache_key_changes_with_mtls_server_certificate(self):
        from contextlib import closing
        import sqlite3

        with tempfile.TemporaryDirectory() as tmp:
            server = Path(tmp) / "server"
            server.write_bytes(b"server")
            config = Path(tmp) / "sliver"
            config.mkdir()
            database_path = config / "sliver.db"
            with closing(sqlite3.connect(database_path)) as database:
                database.execute(
                    "CREATE TABLE certificate_authorities (ca_type TEXT, certificate_pem TEXT)"
                )
                database.execute(
                    "INSERT INTO certificate_authorities VALUES ('mtls-server', 'first-certificate')"
                )
                database.commit()
            profile = TargetProfile(
                name="lab", host="192.0.2.10", username="tester", auth="prompt",
                authorized=True, server_binary=str(server), callback="127.0.0.1",
            )
            with patch.dict("os.environ", {"SLIVER_CONFIG_DIR": str(config)}):
                ops = SliverOrchestrator(profile, state_dir=Path(tmp))
                first = ops.cache_key()
                with closing(sqlite3.connect(database_path)) as database:
                    database.execute(
                        "UPDATE certificate_authorities SET certificate_pem = 'second-certificate'"
                    )
                    database.commit()
                second = ops.cache_key()
            self.assertNotEqual(first, second)

    def test_tampered_cached_payload_is_not_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = Path(tmp) / "server"; server.write_bytes(b"server")
            profile = TargetProfile(name="lab", host="192.0.2.10", username="tester", auth="prompt",
                                    authorized=True, server_binary=str(server))
            ops = SliverOrchestrator(profile, state_dir=Path(tmp))
            ops.payload_dir.mkdir(parents=True)
            key = ops.cache_key()
            (ops.payload_dir / f"{key}.enc").write_bytes(b"tampered")
            (ops.payload_dir / f"{key}.json").write_text(json.dumps({
                "sha256": "0" * 64, "session_name": "cached"
            }))
            self.assertIsNone(ops._cached_payload())

    def test_valid_cached_payload_is_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = Path(tmp) / "server"; server.write_bytes(b"server")
            profile = TargetProfile(name="lab", host="192.0.2.10", username="tester", auth="prompt",
                                    authorized=True, server_binary=str(server))
            ops = SliverOrchestrator(profile, state_dir=Path(tmp))
            ops.payload_dir.mkdir(parents=True)
            key = ops.cache_key()
            encoded = ops.payload_dir / f"{key}.enc"
            encoded.write_bytes(b"valid")
            import hashlib
            digest = hashlib.sha256(b"valid").hexdigest()
            (ops.payload_dir / f"{key}.json").write_text(json.dumps({
                "sha256": digest, "session_name": "cached"
            }))
            self.assertEqual(ops._cached_payload(), (encoded, digest, "cached"))


class SessionDetectionTests(unittest.TestCase):
    def _ops(self):
        profile = TargetProfile(
            name="lab", host="192.0.2.10", username="tester", auth="prompt", authorized=True,
        )
        return SliverOrchestrator(profile)

    def test_newly_registered_session_does_not_require_alive_marker(self):
        ops = self._ops()
        row = "4e1a5c8d   expected-session   mtls   127.0.0.1:51960"
        with patch.object(ops, "_console", return_value=row):
            self.assertTrue(ops.session_present("expected-session"))

    def test_explicitly_dead_session_is_not_present(self):
        ops = self._ops()
        row = "4e1a5c8d   expected-session   mtls   127.0.0.1:51960   [DEAD]"
        with patch.object(ops, "_console", return_value=row):
            self.assertFalse(ops.session_present("expected-session"))


class ModulePolicyTests(unittest.TestCase):
    def test_credential_and_ticket_modules_are_not_executable(self):
        for name in ("mimikatz", "rubeus"):
            module = get_module(name)
            self.assertTrue(module.actions)
            self.assertTrue(all(not action.executable for action in module.actions))

    def test_sa_actions_are_executable_and_read_only(self):
        module = get_module("situational-awareness")
        self.assertEqual(module.category, "read-only")
        self.assertTrue(all(action.executable for action in module.actions))


if __name__ == "__main__":
    unittest.main()
