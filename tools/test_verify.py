"""Offline regression tests for publication review."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import verify


class MarkdownTests(unittest.TestCase):
    def test_invalid_links_have_line_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            doc = root / "README.md"
            for target in ("", "   ", "<missing", "%00", "missing.md", "../outside.md", "http://["):
                with self.subTest(target=target):
                    doc.write_text(f"# Title\n[guide]({target})\n", encoding="utf-8")
                    with self.assertRaisesRegex(verify.ReviewError, "README.md:2"):
                        verify.check_markdown(root, doc)

    def test_examples_and_encoded_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            doc = root / "a b.md"
            doc.write_text("[self](a%20b.md#title) and `[example](missing)`\n"
                           "~~~bash\nexit 1\n~~~\n", encoding="utf-8")
            verify.check_markdown(root, doc)


class HistoryTests(unittest.TestCase):
    def test_trusted_scan_redacts_deleted_and_current_paths(self):
        script = Path(verify.__file__).resolve()
        policy = script.parents[1] / ".gitleaks.toml"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Fixture",
                                "-c", "user.email=fixture@example.invalid", *args],
                               cwd=root, check=True, capture_output=True)

            git("init", "-q")
            marker = "fixture-sensitive-name"
            path = root / marker
            path.write_text(verify.CANARY, encoding="utf-8")
            git("add", marker)
            git("commit", "-qm", "Synthetic fixture")
            for deleted in (False, True):
                if deleted:
                    git("rm", marker)
                    git("commit", "-qm", "Remove fixture")
                result = subprocess.run(
                    [sys.executable, str(script), "--scan-only", "--gitleaks-config", str(policy)],
                    cwd=root, text=True, capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn("hts-login-field", result.stderr)
                self.assertNotIn(marker, result.stderr)
                self.assertNotIn(verify.CANARY.strip(), result.stderr)


if __name__ == "__main__":
    unittest.main()
