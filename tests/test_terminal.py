"""Offline checks for the TandemTerminal launcher and session files."""

import json
import importlib.util
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "terminal.py"
SHELL = "sh"
if os.name == "nt":
    SHELL = "pwsh" if shutil.which("pwsh") else "powershell"
HAS_SHELL = shutil.which(SHELL) is not None
PREFIX = "window.receiveVM("
SPEC = importlib.util.spec_from_file_location("tandem_writer", CLI)
writer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(writer)

# Guard this negative test even if a regression bypasses host validation.
NO_LAUNCH = """
import runpy, sys
def guard(event, args):
    if event in ('subprocess.Popen', 'os.system', 'socket.connect'):
        sys.exit('unexpected launch during input validation')
sys.addaudithook(guard)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""


class TerminalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="tandem-test-")
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.session = self.work / "session with spaces"
        self.html = self.session / "TandemTerminal.html"
        self.log = self.session / "TandemTerminal.js"
        self.config = self.work / "preferences"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("TANDEM_")}
        self.env.update(
            TANDEM_CONFIG_DIR=str(self.config),
            HOME=str(self.work), USERPROFILE=str(self.work),
            LOCALAPPDATA=str(self.work / "local"), XDG_CONFIG_HOME=str(self.work / "xdg"),
            PYTHONUTF8="1",
        )

    def cli(self, *args, expected=0, wrapper=False, **env):
        if wrapper:
            env["TANDEM_PYTHON"] = sys.executable
            launch = ["pwsh", "-NoProfile", "-NonInteractive", "-File", CLI.with_suffix(".ps1")]
        else:
            guard = ["-c", NO_LAUNCH] if args[0] == "guest" else []
            launch = [sys.executable, "-B", *guard, CLI]
        result = subprocess.run(
            [*launch, *args],
            cwd=self.work, env={**self.env, **env}, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=30,
        )
        output = result.stdout + result.stderr
        self.assertNotIn("unexpected launch during input validation", output)
        if expected is None:
            self.assertNotEqual(result.returncode, 0, output)
        else:
            self.assertEqual(result.returncode, expected, output)
        return output.strip()

    def snapshot(self, path=None):
        raw = (path or self.log).read_text(encoding="utf-8")
        self.assertTrue(raw.startswith(PREFIX) and raw.endswith(");\n"))
        return json.loads(raw[len(PREFIX):-3])

    @unittest.skipUnless(HAS_SHELL, f"requires {SHELL}")
    def test_local_session(self):
        self.cli("doctor")
        self.cli("start", self.session, "Build check")
        page = self.html.read_text(encoding="utf-8")
        self.assertIn("TandemTerminal.js", page)
        self.assertIn("Content-Security-Policy", page)
        self.assertIn('id="theme"', page)
        self.assertIn('id="copy"', page)
        self.assertIn('id="machine"', page)
        self.assertNotIn("@@FILE:", page)
        self.assertFalse(self.snapshot()["done"])
        self.cli("section", self.session, "Résumé </script>")
        self.assertNotIn("</script>", self.log.read_text(encoding="utf-8"))
        message = self.cli("local", self.session, "echo 'portable hello'")
        self.assertIn("portable hello", message)
        self.cli("local", self.session, "exit 7", expected=7, TANDEM_SHELL=SHELL)
        self.cli("finish", self.session)
        data = self.snapshot()
        self.assertTrue(data["done"])
        self.assertIn("Résumé </script>", [row[4] for row in data["entries"]])
        self.assertIn("portable hello", [row[4] for row in data["entries"]])
        self.assertTrue(any(row[3] == "err" and "7" in row[4] for row in data["entries"]))
        for stamp, detail, *_ in data["entries"]:
            self.assertRegex(stamp, r"^\d{2}:\d{2}:\d{2}\.\d{3}$")
            self.assertIn(stamp, detail)
        saved = self.log.read_bytes()
        self.cli("section", self.session, "too late", expected=None)
        self.cli("start", self.session, "do not overwrite", expected=None)
        self.assertEqual(self.log.read_bytes(), saved)
        self.assertEqual(self.html.read_text(encoding="utf-8"), page)

    @unittest.skipUnless(HAS_SHELL, f"requires {SHELL}")
    def test_redacts_commands_and_output(self):
        self.cli("start", self.session)
        command = "\n".join([
            "echo 'password=sample-credential'",
            "echo '-----BEGIN PRIVATE KEY-----'",
            "echo 'sample-block-payload'",
            "echo '-----END PRIVATE KEY-----'",
            "echo 'public output'",
        ])
        output = self.cli("local", self.session, command)
        entries = self.snapshot()["entries"]
        for text in (output, json.dumps(entries)):
            self.assertNotIn("sample-credential", text)
            self.assertNotIn("sample-block-payload", text)
            self.assertIn("public output", text)
        self.assertTrue(any(row[3] == "cmd" for row in entries))

    def test_invalid_guest_alias_fails_before_connecting(self):
        self.cli("start", self.session)
        before = self.log.read_bytes()
        self.cli("guest", self.session, "echo offline", expected=None, TANDEM_SSH_HOST="")
        result = self.cli("guest", self.session, "echo offline", expected=None,
                          TANDEM_SSH_HOST="-invalid")
        self.assertRegex(result.lower(), "host|alias")
        self.assertEqual(self.log.read_bytes(), before)
        self.cli("finish", self.session)

    def test_guest_protocol_without_network(self):
        self.session.mkdir()
        with patch.dict(os.environ, TANDEM_SSH_HOST="lab-box"), patch.object(
            writer, "executable", return_value="ssh"
        ):
            argv, payload = writer.command_for("guest", "echo hello\r\nexit 0")
        self.assertEqual(argv[-2:], ["lab-box", "bash -s"])
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn("BatchMode=yes", argv)
        self.assertTrue(payload.endswith(b"echo hello\nexit 0\n"))
        sample = [b"__VM_ADDRESS__192.0.2.1 4042 192.0.2.2 22\n", b"hello\n"]
        session = writer.Session(self.log, {"entries": []})
        self.assertEqual(list(session.output(sample, True)), ["hello"])
        self.assertEqual(self.snapshot()["guest"], "bash@192.0.2.2")

    def test_only_one_writer(self):
        self.cli("start", self.session)
        before = self.log.read_bytes()
        with writer.writer_lock(self.session):
            result = self.cli("section", self.session, "blocked", expected=None)
            self.assertIn("active", result)
        self.assertEqual(self.log.read_bytes(), before)
        self.cli("finish", self.session)

    @unittest.skipUnless(shutil.which("pwsh"), "optional PowerShell 7 wrapper")
    def test_wrapper_and_python_share_a_session(self):
        self.cli("start", self.session.name, "From PowerShell", wrapper=True)
        self.cli("section", self.session, "From Python")
        self.cli("local", self.session.name, "exit 8", wrapper=True, expected=8)
        self.cli("finish", self.session)
        data = self.snapshot()
        self.assertTrue(data["done"])
        self.assertEqual([row[4] for row in data["entries"][:2]],
                         ["From PowerShell", "From Python"])

    def test_config_isolation(self):
        self.assertEqual(self.cli("theme", "get"), "gnome")
        themes = json.loads((ROOT / "assets" / "themes.json").read_text(encoding="utf-8"))
        self.assertIn("gnome", [theme[0] for theme in themes])
        choice = "matrix"
        self.cli("theme", choice)
        self.cli("theme", "not-a-theme", expected=None)
        self.assertEqual(self.cli("theme", "get"), choice)
        self.assertEqual((self.config / "theme.txt").read_text(encoding="utf-8").strip(), choice)
        self.assertEqual(self.cli("theme", "get", TANDEM_CONFIG_DIR=str(self.work / "other")),
                         "gnome")

    def test_workflow_index_is_private_and_readding_is_read_only(self):
        self.cli("start", self.session, "Build website")
        second = self.work / "another session"
        self.cli("start", second, "Private task", TANDEM_HISTORY="off")
        self.cli("finish", self.session)
        page = self.html.read_bytes()
        log = self.log.read_bytes()
        self.assertNotIn(b"Private task", page + log)
        self.assertNotIn(b"wfSwitch", page)
        self.assertIn(b"connect-src 'none'", page)
        self.assertNotIn(b"@@FILE:", page)
        db = sqlite3.connect(self.config / "workflows.sqlite3")
        self.addCleanup(db.close)
        query = "SELECT title,done FROM sessions ORDER BY title"
        self.assertEqual(db.execute(query).fetchall(), [("Build website", 1)])
        self.cli("add", self.session)
        self.cli("add", second)
        self.assertEqual(db.execute(query).fetchall(), [("Build website", 1), ("Private task", 0)])
        self.assertEqual((self.html.read_bytes(), self.log.read_bytes()), (page, log))
        self.assertEqual(writer.read_workflow(self.session), self.snapshot())
        self.cli("add", self.work, expected=None)

    def test_unavailable_history_does_not_break_normal_logs(self):
        self.config.write_text("not a folder", encoding="utf-8")
        self.cli("start", self.session, "Test")
        self.cli("finish", self.session)
        self.assertTrue(self.snapshot()["done"])

    def test_continue_legacy_session_in_place(self):
        self.session.mkdir()
        page = self.session / "Ubuntu VM Live.html"
        log = self.session / "Ubuntu VM log.js"
        page.write_text("old offline page", encoding="utf-8")
        first = ["12:34:56.789", "2025-01-01 12:34:56.789 +0000", "win", "mark", "old", "live"]
        data = {"entries": [first], "done": False, "guest": "bash"}
        log.write_text(PREFIX + json.dumps(data) + ");\n", encoding="utf-8")
        original = log.read_bytes()
        self.cli("add", self.session)
        self.assertEqual(log.read_bytes(), original)
        self.assertEqual(writer.read_workflow(self.session)["entries"], [first])
        self.cli("section", self.session, "continued")
        self.cli("finish", self.session)
        saved = self.snapshot(log)
        self.assertTrue(saved["done"])
        self.assertEqual([row[4] for row in saved["entries"][:2]], ["old", "continued"])
        self.assertEqual(page.read_text(encoding="utf-8"), "old offline page")
        self.assertFalse(self.html.exists() or self.log.exists())


if __name__ == "__main__":
    unittest.main()
