"""Check the source export without a browser, SSH connection or external packages."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXPORTER = ROOT / "scripts" / "export_core.py"


class ExportTests(unittest.TestCase):
    def test_core_is_standalone(self):
        with tempfile.TemporaryDirectory(prefix="tandem-export-") as tmp:
            work = Path(tmp)
            target = work / "portable source"
            cmd = [sys.executable, "-B", EXPORTER, target]
            subprocess.run(cmd, check=True, cwd=work, capture_output=True, timeout=20)
            self.assertEqual(
                {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()},
                {
                    ".gitignore", "README.md", "SKILL.md", "agents/openai.yaml",
                    "docs/SETUP.md", "docs/PUBLICATION.md", "scripts/terminal.py",
                    "scripts/terminal.ps1", "tests/test_terminal.py", "assets/base.css",
                    "assets/panel.html", "assets/terminal.html", "assets/themes.json",
                    "assets/log.js",
                },
            )
            themes = json.loads((target / "assets/themes.json").read_text(encoding="utf-8"))
            self.assertEqual([theme[0] for theme in themes], ["matrix"])
            readme = (target / "README.md").read_text(encoding="utf-8")
            self.assertIn("| **Commands** |", readme)
            self.assertIn("| **Follow** |", readme)
            self.assertNotIn("docs/screenshots/", readme)
            self.assertNotIn("theme-pack:", readme)
            self.assertNotIn("Save default", readme)

            session = work / "sample"
            env = {k: v for k, v in os.environ.items() if not k.startswith("TANDEM_")}
            env["TANDEM_CONFIG_DIR"] = str(work / "preferences")
            for action in ("start", "finish"):
                subprocess.run(
                    [sys.executable, "-B", target / "scripts/terminal.py", action, session],
                    check=True, env=env, cwd=work, capture_output=True, timeout=20,
                )
            page = (session / "TandemTerminal.html").read_text(encoding="utf-8")
            for expected in ("Content-Security-Policy", "TandemTerminal.js", 'id="copy"', 'id="machine"'):
                self.assertIn(expected, page)
            for excluded in ("@@", "initThemes(", 'id="theme"', "creditsButton", "data:image/", "data:font/"):
                self.assertNotIn(excluded, page)

            # A second invocation must leave a user's edited destination untouched.
            readme = target / "README.md"
            readme.write_text("keep", encoding="utf-8")
            again = subprocess.run(cmd, cwd=work, capture_output=True, timeout=20)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual(readme.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
