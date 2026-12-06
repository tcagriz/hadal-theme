#!/usr/bin/env python3
"""Tests for the isolated VS Code extension installation smoke check."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import vscode_install_smoke


class VSCodeInstallSmokeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hadal-vscode-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.vsix = self.root / "hadal.vsix"
        with zipfile.ZipFile(self.vsix, "w") as archive:
            archive.writestr(
                "extension/package.json",
                '{"publisher":"tcagriz","name":"hadal-theme","version":"0.1.3"}',
            )

    def test_installs_and_verifies_exact_extension_in_a_temporary_profile(self):
        def fake_run(command, **kwargs):
            if command[-1] == "--version":
                output = "1.149.0\ncommit\narm64\n"
            elif "--install-extension" in command:
                output = "installed"
            else:
                output = "tcagriz.hadal-theme@0.1.3\n"
            return subprocess.CompletedProcess(command, 0, output, "")

        with patch.object(
            vscode_install_smoke.subprocess, "run", side_effect=fake_run
        ) as run:
            version, extension = vscode_install_smoke.verify_install("code", self.vsix)

        self.assertEqual(
            (version, extension),
            ("1.149.0", "tcagriz.hadal-theme@0.1.3"),
        )
        calls = [call.args[0] for call in run.call_args_list]
        self.assertEqual(len(calls), 3)
        user_dirs = []
        extension_dirs = []
        for command in calls[1:]:
            user_dirs.append(Path(command[command.index("--user-data-dir") + 1]))
            extension_dirs.append(Path(command[command.index("--extensions-dir") + 1]))
        self.assertEqual(user_dirs[0], user_dirs[1])
        self.assertEqual(extension_dirs[0], extension_dirs[1])
        self.assertNotEqual(user_dirs[0], extension_dirs[0])
        self.assertEqual(user_dirs[0].parent, extension_dirs[0].parent)
        self.assertTrue(user_dirs[0].parent.name.startswith("hadal-vscode-smoke-"))

    def test_missing_installation_is_not_reported_as_success(self):
        def fake_run(command, **kwargs):
            output = "1.149.0" if command[-1] == "--version" else ""
            return subprocess.CompletedProcess(command, 0, output, "")

        with patch.object(vscode_install_smoke.subprocess, "run", side_effect=fake_run):
            message = "did not report the expected installation"
            with self.assertRaisesRegex(RuntimeError, message):
                vscode_install_smoke.verify_install("code", self.vsix)

    def test_invalid_vsix_manifest_fails_explicitly(self):
        with zipfile.ZipFile(self.vsix, "w") as archive:
            archive.writestr("extension/package.json", '{"name":"missing-publisher"}')
        with self.assertRaisesRegex(ValueError, "publisher, name and version"):
            vscode_install_smoke.extension_identity(self.vsix)


if __name__ == "__main__":
    unittest.main()
