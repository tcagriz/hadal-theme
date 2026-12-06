#!/usr/bin/env python3
"""Exercise mirror parity using isolated local Git repositories."""

import os
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import mirror_parity


class MirrorParityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hadal-parity-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        self.env.update({
            "HOME": str(self.root),
            "XDG_CONFIG_HOME": str(self.root / "config"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
        })
        self.source = self.root / "source"
        self.init(self.source)
        self.mirrors = {}
        for package in mirror_parity.MIRRORS:
            directory = self.source / package
            directory.mkdir()
            (directory / "theme.txt").write_text(f"{package}\n", encoding="utf-8")
            (directory / "missing.txt").write_text("keep\n", encoding="utf-8")
            (directory / "mode.sh").write_text("echo hadal\n", encoding="utf-8")
            mirror = self.root / f"{package}-mirror"
            self.init(mirror)
            for path in directory.iterdir():
                shutil.copyfile(path, mirror / path.name)
            self.commit(mirror)
            self.mirrors[package] = str(mirror)
        self.commit(self.source)

    def git(self, *args):
        return subprocess.run(
            ["git", *map(str, args)], env=self.env, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.decode("ascii").strip()

    def init(self, path):
        self.git("init", "-q", "-b", "main", path)

    def commit(self, path):
        self.git("-C", path, "add", "--all")
        self.git(
            "-C", path, "-c", "user.name=Hadal Test",
            "-c", "user.email=hadal-test@example.invalid", "commit", "-qm", "Fixture",
        )

    def collect(self, source=None):
        with patch.dict(os.environ, self.env, clear=True):
            return mirror_parity.collect(str(source or self.source), self.mirrors)

    def test_all_mirrors_match_committed_trees_not_dirty_worktrees(self):
        (self.source / "vscode" / "theme.txt").write_text("uncommitted\n")
        (self.root / "inkdrop-mirror" / "untracked.txt").write_text("ignored\n")
        results = self.collect()
        self.assertEqual(len(results), 4)
        self.assertEqual({result["status"] for result in results}, {"match"})
        self.assertEqual(mirror_parity.exit_code(results), 0)
        source_sha = self.git("-C", self.source, "rev-parse", "HEAD")
        for result in results:
            with self.subTest(package=result["package"]):
                mirror = self.mirrors[result["package"]]
                self.assertEqual(result["source"].commit, source_sha)
                self.assertEqual(result["source"].branch, "main")
                self.assertEqual(result["mirror"].commit, self.git("-C", mirror, "rev-parse", "HEAD"))

    def test_reports_changed_missing_extra_and_file_mode(self):
        mirror = self.root / "vscode-mirror"
        (mirror / "theme.txt").write_text("changed\n")
        (mirror / "missing.txt").unlink()
        (mirror / "extra.txt").write_text("extra\n")
        self.git("-C", mirror, "add", "--all")
        self.git("-C", mirror, "update-index", "--chmod=+x", "mode.sh")
        self.git(
            "-C", mirror, "-c", "user.name=Hadal Test",
            "-c", "user.email=hadal-test@example.invalid", "commit", "-qm", "Change",
        )
        results = self.collect()
        changed = results[0]
        self.assertEqual(changed["status"], "different")
        self.assertEqual(mirror_parity.exit_code(results), 1)
        details = "\n".join(changed["details"])
        self.assertIn('"theme.txt" - source 100644 blob', details)
        self.assertIn('"missing.txt" - source only:', details)
        self.assertIn('"extra.txt" - mirror only:', details)
        self.assertIn('"mode.sh" - source 100644 blob', details)
        self.assertIn("mirror 100755 blob", details)
        self.assertTrue(all(result["status"] == "match" for result in results[1:]))

    def test_unavailable_mirror_and_source_are_errors(self):
        self.mirrors["zed"] = str(self.root / "missing-mirror")
        results = self.collect()
        self.assertEqual(results[2]["status"], "error")
        self.assertIn("Mirror unavailable:", results[2]["details"][0])
        self.assertEqual(mirror_parity.exit_code(results), 2)
        self.assertEqual(results[0]["status"], "match")

        results = self.collect(self.root / "missing-source")
        self.assertTrue(all(result["status"] == "error" for result in results))
        self.assertIsNotNone(results[0]["mirror"])
        self.assertIn("Source unavailable:", results[0]["details"][0])

    def test_comparison_failure_is_an_error(self):
        with patch.object(mirror_parity, "compare_trees", side_effect=RuntimeError("failed")):
            results = self.collect()
        self.assertTrue(all(result["status"] == "error" for result in results))
        self.assertIn("Comparison failed: failed", results[0]["details"])
        self.assertEqual(mirror_parity.exit_code(results), 2)

    def test_incompatible_object_formats_cannot_match(self):
        source = self.collect()[0]["source"]
        mirror = replace(source, object_format="different-format")
        with self.assertRaisesRegex(RuntimeError, "object formats differ"):
            mirror_parity.compare_trees(source, mirror, "vscode")

    def test_missing_source_package_is_a_difference(self):
        for path in (self.source / "neovim").iterdir():
            path.unlink()
        (self.source / "neovim").rmdir()
        self.commit(self.source)
        result = self.collect()[3]
        self.assertEqual(result["status"], "different")
        self.assertIn("neovim/ is missing", result["details"][0])

    def test_report_escapes_untrusted_file_names(self):
        name = b"file`\n::warning::not-a-command"
        detail = f"{mirror_parity.describe_path(name)} - source only"
        result = {
            "package": "vscode", "url": "https://example.invalid",
            "source": None, "mirror": None, "status": "different", "details": [detail],
        }
        text = mirror_parity.report([result])
        self.assertIn("\\u0060", text)
        self.assertIn("\\n::warning::not-a-command", text)
        self.assertNotIn("\n::warning::not-a-command", text)

    def test_github_summary_contains_report_and_preserves_exit_code(self):
        results = self.collect()
        summary = self.root / "summary"
        with patch.object(mirror_parity, "collect", return_value=results), \
                patch("sys.argv", ["mirror_parity.py", "--github-summary"]), \
                patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}), \
                redirect_stdout(StringIO()) as output:
            self.assertEqual(mirror_parity.main(), 0)
        self.assertEqual(summary.read_text(encoding="utf-8"), output.getvalue())
        self.assertIn(results[0]["source"].commit, output.getvalue())


if __name__ == "__main__":
    unittest.main()
