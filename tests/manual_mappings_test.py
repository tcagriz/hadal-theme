#!/usr/bin/env python3
"""Regression checks for hand-maintained theme mappings."""

import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
STYLES = ROOT / "inkdrop" / "styles"
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla)\(")
HADAL_REFERENCE = re.compile(r"var\(\s*(--hadal-[a-z0-9-]+)\b")
HADAL_DEFINITION = re.compile(r"(--hadal-[a-z0-9-]+)\s*:")


def css_source(name):
    text = (STYLES / name).read_text(encoding="utf-8")
    return re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)


class InkdropMappingTest(unittest.TestCase):
    def test_hadal_references_resolve_to_generated_palette(self):
        palette = css_source("palette.css")
        defined = set(HADAL_DEFINITION.findall(palette))
        for name in ("ui.css", "syntax.css", "preview.css"):
            with self.subTest(stylesheet=name):
                text = css_source(name)
                references = set(HADAL_REFERENCE.findall(text))
                self.assertTrue(references, "stylesheet must use Hadal palette roles")
                self.assertEqual(references - defined, set())
                self.assertNotRegex(text, COLOR)

    def test_representative_states_use_expected_roles(self):
        states = {
            "ui.css": {
                "--page-background": "--hadal-bg",
                "--text-color": "--hadal-fg",
                "--input-error-background-color": "--hadal-tint-error-bg",
                "--warning-background-color": "--hadal-tint-warn-bg",
                "--success-background-color": "--hadal-tint-hint-bg",
                "--sidebar-background": "--hadal-ui-side",
            },
            "syntax.css": {
                "--editor-foreground-color": "--hadal-fg",
                "--editor-background-color": "--hadal-bg",
                "--editor-caret-color": "--hadal-cursor",
                "--editor-selection-background": "--hadal-selection",
                "--syntax-comment-color": "--hadal-ui-comment",
                "--syntax-string-color": "--hadal-syn-string",
                "--syntax-keyword-color": "--hadal-syn-keyword",
                "--syntax-invalid-color": "--hadal-syn-invalid",
            },
            "preview.css": {
                "--mde-preview-link-color": "--hadal-ui-accent",
                "--mde-preview-heading-color": "--hadal-syn-func",
                "--mde-preview-codeblock-background-color": "--hadal-ui-line",
                "--mermaid-node-background-color": "--hadal-ui-raised",
                "--mermaid-error-background-color": "--hadal-tint-error-bg",
            },
        }
        for filename, declarations in states.items():
            text = css_source(filename)
            for token, role in declarations.items():
                with self.subTest(stylesheet=filename, token=token):
                    match = re.search(
                        rf"(?<![-\w]){re.escape(token)}\s*:\s*([^;]+);", text
                    )
                    self.assertIsNotNone(match, f"missing {token}")
                    self.assertEqual(match.group(1).strip(), f"var({role})")


class NeovimMappingTest(unittest.TestCase):
    def test_headless_mappings_in_isolated_profile(self):
        nvim = shutil.which("nvim")
        if not nvim:
            if os.environ.get("HADAL_REQUIRE_NVIM") == "1":
                self.fail("Neovim is required for this check")
            self.skipTest("Neovim is not installed")

        with TemporaryDirectory(prefix="hadal-nvim-test-") as directory:
            profile = Path(directory)
            runtime = profile / "runtime"
            runtime.mkdir(mode=0o700)
            env = os.environ.copy()
            env.update({
                "HOME": str(profile),
                "XDG_CONFIG_HOME": str(profile / "config"),
                "XDG_DATA_HOME": str(profile / "data"),
                "XDG_STATE_HOME": str(profile / "state"),
                "XDG_CACHE_HOME": str(profile / "cache"),
                "XDG_RUNTIME_DIR": str(runtime),
                "NVIM_LOG_FILE": str(profile / "nvim.log"),
                "HADAL_ROOT": str(ROOT / "neovim"),
            })
            for script in (ROOT / "tests" / "manual_mappings.lua",
                           ROOT / "neovim" / "tests" / "smoke.lua"):
                with self.subTest(script=script.name):
                    result = subprocess.run(
                        [nvim, "--headless", "-u", "NONE", "-l", str(script)],
                        cwd=ROOT, env=env, text=True, capture_output=True, timeout=60,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
