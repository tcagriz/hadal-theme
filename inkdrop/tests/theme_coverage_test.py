#!/usr/bin/env python3
"""Regression coverage for Inkdrop UI and preview palette tokens."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "styles" / "ui.css").read_text()
SYNTAX = (ROOT / "styles" / "syntax.css").read_text()
PREVIEW = (ROOT / "styles" / "preview.css").read_text()
FIXTURE = (ROOT / "fixtures" / "palette-coverage.html").read_text()
FIXTURE_CSS = (ROOT / "fixtures" / "palette-coverage.css").read_text()
README = (ROOT / "README.md").read_text()
MANIFEST = json.loads((ROOT / "package.json").read_text())
VARIABLE_MANIFEST = json.loads(
    (
        ROOT
        / "node_modules"
        / "@inkdropapp"
        / "css"
        / "variables.json"
    ).read_text()
)
SYNTAX_FALLBACKS = {
    "--editor-gutter-border-right-color",
    "--editor-tooltip-box-shadow",
    "--editor-tooltip-autocomplete-section-border-color",
    "--syntax-name-standard-color",
    "--syntax-variable-name-constant-color",
    "--syntax-variable-name-standard-color",
    "--syntax-property-name-constant-color",
    "--syntax-property-name-standard-color",
    "--syntax-property-name-function-color",
    "--syntax-literal-color",
    "--syntax-integer-color",
    "--syntax-float-color",
    "--syntax-unit-color",
    "--syntax-operator-keyword-color",
    "--syntax-control-keyword-color",
    "--syntax-definition-keyword-color",
    "--syntax-module-keyword-color",
    "--syntax-angle-bracket-color",
    "--syntax-square-bracket-color",
    "--syntax-paren-color",
    "--syntax-brace-color",
}
PREVIEW_FALLBACKS = {
    "--mde-preview-footnote-highlight-border-color",
    "--mde-preview-codeblock-border-color",
    "--mde-preview-metadata-section-background-color",
}
ACRYLIC_TOKENS = {
    "--page-background",
    "--editor-background",
    "--editor-drawer-background",
    "--note-list-bar-background",
    "--sidebar-background",
    "--inline-dropdown-menu-background",
}
REQUIRED_PREVIEW_ROLES = {
    "--mermaid-node-shadow": {"--hadal-bg"},
    "--mermaid-em-processor-background-color": {
        "--hadal-bg",
        "--hadal-syn-builtin",
    },
    "--mermaid-em-processor-border-color": {"--hadal-syn-builtin"},
    "--mermaid-em-read-model-background-color": {"--hadal-tint-hint-bg"},
    "--mermaid-em-read-model-border-color": {"--hadal-syn-string"},
    "--mermaid-em-command-background-color": {"--hadal-tint-info-bg"},
    "--mermaid-em-command-border-color": {"--hadal-ui-accent"},
    "--mermaid-em-event-background-color": {"--hadal-tint-warn-bg"},
    "--mermaid-em-event-border-color": {"--hadal-syn-orange"},
    "--mermaid-wardley-evolution-color": {"--hadal-syn-error"},
    "--mermaid-cynefin-cliff-color": {"--hadal-syn-error"},
    "--mermaid-cynefin-complex-background-color": {"--hadal-tint-hint-bg"},
    "--mermaid-cynefin-complicated-background-color": {"--hadal-tint-info-bg"},
    "--mermaid-cynefin-chaotic-background-color": {"--hadal-tint-error-bg"},
    "--mermaid-cynefin-clear-background-color": {"--hadal-tint-warn-bg"},
    "--mermaid-cynefin-confusion-background-color": {
        "--hadal-bg",
        "--hadal-syn-builtin",
    },
}
REQUIRED_PROBES = {
    "em-command",
    "em-event",
    "em-processor",
    "em-read-model",
    "wardley-evolution",
    "cynefin-complex",
    "cynefin-complicated",
    "cynefin-chaotic",
    "cynefin-clear",
    "cynefin-confusion",
    "tag-red",
    "tag-yellow",
    "tag-blue",
    "tag-violet",
    "task-progress",
}


def declaration(text: str, token: str) -> str:
    match = re.search(
        rf"(?<![-\w]){re.escape(token)}\s*:\s*([^;]+);",
        text,
        flags=re.MULTILINE,
    )
    if not match:
        raise AssertionError(f"missing declaration for {token}")
    return match.group(1).strip()


def webp_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP" or data[12:16] != b"VP8X":
        raise AssertionError("preview image must be an extended WebP file")
    width = int.from_bytes(data[24:27], "little") + 1
    height = int.from_bytes(data[27:30], "little") + 1
    return width, height


class ThemeCoverageTest(unittest.TestCase):
    def test_manifest_follows_the_unified_theme_guide(self):
        self.assertIs(MANIFEST["theme"], True)
        self.assertEqual(MANIFEST["themeAppearance"], "dark")
        self.assertEqual(
            MANIFEST["styleSheets"],
            ["palette.css", "ui.css", "syntax.css", "preview.css"],
        )
        for text, layer in (
            (UI, "theme.ui"),
            (SYNTAX, "theme.syntax"),
            (PREVIEW, "theme.preview"),
        ):
            with self.subTest(layer=layer):
                self.assertTrue(text.startswith(f"@layer {layer} {{"))

    def test_notebook_color_uses_shared_palette_role(self):
        value = declaration(UI, "--note-list-view-item-notebook-color")
        self.assertEqual(value, "var(--hadal-ui-dim)")

    def test_new_mermaid_surfaces_use_only_shared_palette_roles(self):
        for token, roles in REQUIRED_PREVIEW_ROLES.items():
            with self.subTest(token=token):
                value = declaration(PREVIEW, token)
                self.assertEqual(set(re.findall(r"--hadal-[a-z0-9-]+", value)), roles)
                self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}|\bhsl\(|\brgb\(")

    def test_guide_ui_categories_use_shared_palette_roles(self):
        dark_tags = {
            token
            for token in VARIABLE_MANIFEST["tags"]
            if token.startswith("--tag-dark-")
        }
        self.assertEqual(len(dark_tags), 112)
        tokens = {
            *dark_tags,
            *VARIABLE_MANIFEST["status"],
            *VARIABLE_MANIFEST["task-progress"],
        }
        for token in tokens:
            with self.subTest(token=token):
                value = declaration(UI, token)
                self.assertRegex(value, r"--hadal-[a-z0-9-]+")
                self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}|\bhsl\(|\brgb\(")

        self.assertIn(":root:has(body.acrylic-window)", UI)
        self.assertIn(":root:has(body.acrylic-window.platform-win32)", UI)
        for token in ACRYLIC_TOKENS:
            with self.subTest(token=token):
                self.assertIn(token, UI)

    def test_guide_editor_and_preview_fallbacks_use_shared_roles(self):
        for text, tokens in (
            (SYNTAX, SYNTAX_FALLBACKS),
            (PREVIEW, PREVIEW_FALLBACKS),
        ):
            for token in tokens:
                with self.subTest(token=token):
                    value = declaration(text, token)
                    self.assertRegex(value, r"--hadal-[a-z0-9-]+")
                    self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}|\bhsl\(|\brgb\(")

    def test_generated_palette_resolves_new_tokens_without_hsl(self):
        palette_path = ROOT / "palette.json"
        self.assertTrue(
            palette_path.is_file(),
            "run `npx generate-palette` before theme coverage checks",
        )
        palette = json.loads(palette_path.read_text())
        tokens = {
            "--note-list-view-item-notebook-color",
            *REQUIRED_PREVIEW_ROLES,
            *SYNTAX_FALLBACKS,
            *PREVIEW_FALLBACKS,
            *VARIABLE_MANIFEST["status"],
            *VARIABLE_MANIFEST["task-progress"],
            *(
                token
                for token in VARIABLE_MANIFEST["tags"]
                if token.startswith("--tag-dark-")
            ),
        }
        tokens.update(
            token
            for token in palette
            if token.startswith(
                (
                    "--mermaid-em-",
                    "--mermaid-wardley-",
                    "--mermaid-cynefin-",
                )
            )
        )
        for token in tokens:
            with self.subTest(token=token):
                self.assertIn(token, palette)
                self.assertNotIn("hsl(", str(palette[token]))

    def test_visual_fixture_covers_every_new_surface(self):
        probes = set(re.findall(r'data-palette-probe="([^"]+)"', FIXTURE))
        self.assertEqual(probes, REQUIRED_PROBES)
        for token in {
            "--note-list-view-item-notebook-color",
            *REQUIRED_PREVIEW_ROLES,
        }:
            with self.subTest(token=token):
                self.assertIn(token, FIXTURE_CSS)
        self.assertIn("data-notebook-label", FIXTURE)
        self.assertIn("acrylic-window", FIXTURE)
        self.assertIn("--tag-dark-blue-background-color", FIXTURE_CSS)
        self.assertIn("--task-progress-view-completed-color", FIXTURE_CSS)
        self.assertIn("--syntax-keyword-color", FIXTURE_CSS)

    def test_preview_asset_is_optimized_and_packaged(self):
        image = ROOT / "assets" / "inkdrop-preview.webp"
        self.assertTrue(image.is_file())
        self.assertEqual(webp_dimensions(image), (1440, 960))
        self.assertLess(image.stat().st_size, 100_000)
        self.assertIn("assets", MANIFEST["files"])
        self.assertEqual(
            MANIFEST["scripts"]["capture-preview"],
            "node scripts/capture-preview.mjs",
        )
        self.assertIn(
            "(assets/inkdrop-preview.webp)",
            README,
        )
        self.assertIn("npm run capture-preview", README)


if __name__ == "__main__":
    unittest.main()
