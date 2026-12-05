"""Temporary-file behavior checks for the local dotenv initializer."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.init_env import initialize_env


class InitEnvTests(unittest.TestCase):
    def test_creates_missing_keys(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            added = initialize_env(path)
            self.assertEqual(added, [
                "POSTGRES_PASSWORD", "LOCAL_UID", "LOCAL_GID",
                "METABASE_ADMIN_EMAIL", "METABASE_ADMIN_PASSWORD",
            ])
            values = dict(line.split("=", 1) for line in path.read_text().splitlines())
            self.assertEqual(values["LOCAL_UID"], str(os.getuid()))
            self.assertEqual(values["LOCAL_GID"], str(os.getgid()))
            self.assertEqual(values["METABASE_ADMIN_EMAIL"], "admin@churn.local")
            self.assertRegex(values["POSTGRES_PASSWORD"], r"^[0-9a-f]{64}$")
            self.assertGreaterEqual(len(values["METABASE_ADMIN_PASSWORD"]), 24)
            self.assertRegex(values["METABASE_ADMIN_PASSWORD"], r"[A-Z]")
            self.assertRegex(values["METABASE_ADMIN_PASSWORD"], r"[a-z]")
            self.assertRegex(values["METABASE_ADMIN_PASSWORD"], r"[0-9]")
            self.assertRegex(values["METABASE_ADMIN_PASSWORD"], r"[!@#$%^&*_-]")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_generated_password_is_safe_as_unquoted_dotenv_value(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            with patch("secrets.choice", side_effect=lambda chars: "$" if "$" in chars else chars[0]):
                initialize_env(path)
            password = dict(line.split("=", 1) for line in path.read_text().splitlines())["METABASE_ADMIN_PASSWORD"]
            self.assertTrue(all(c.isalnum() or c in "_-" for c in password))

    def test_partial_file_preserves_existing_bytes_and_export_keys(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            original = b"# owned\r\n  export POSTGRES_PASSWORD  =existing # keep\r\nLOCAL_UID=42\r\n"
            path.write_bytes(original)
            os.chmod(path, 0o644)
            added = initialize_env(path)
            self.assertEqual(added, ["LOCAL_GID", "METABASE_ADMIN_EMAIL", "METABASE_ADMIN_PASSWORD"])
            self.assertTrue(path.read_bytes().startswith(original))
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_rerun_does_not_rotate_or_reformat_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            initialize_env(path)
            original = path.read_bytes()
            self.assertEqual(initialize_env(path), [])
            self.assertEqual(path.read_bytes(), original)

    def test_no_trailing_newline_is_preserved_before_append(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_bytes(b"# comment with no newline")
            initialize_env(path)
            self.assertTrue(path.read_bytes().startswith(b"# comment with no newline\nPOSTGRES_PASSWORD="))

    def test_rejects_symlink_without_modifying_target(self):
        with TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.write_bytes(b"keep")
            path = Path(directory) / ".env"
            path.symlink_to(target)
            with self.assertRaises(OSError):
                initialize_env(path)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_cli_prints_names_only_from_temporary_checkout(self):
        with TemporaryDirectory() as directory:
            scripts = Path(directory) / "scripts"
            scripts.mkdir()
            source = Path(__file__).resolve().parents[1] / "scripts" / "init_env.py"
            script = scripts / "init_env.py"
            script.write_bytes(source.read_bytes())
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
            self.assertIn("Added 5 keys: POSTGRES_PASSWORD, LOCAL_UID, LOCAL_GID, METABASE_ADMIN_EMAIL, METABASE_ADMIN_PASSWORD", result.stdout)
            contents = (Path(directory) / ".env").read_text()
            self.assertNotIn(dict(line.split("=", 1) for line in contents.splitlines())["POSTGRES_PASSWORD"], result.stdout + result.stderr)
            rerun = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
            self.assertEqual(rerun.stdout.strip(), "Added 0 keys: none")


if __name__ == "__main__":
    unittest.main()
