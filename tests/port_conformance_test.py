#!/usr/bin/env python3
"""Tests for generated-port palette role conformance."""

from copy import deepcopy
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import port_conformance as conformance


class PortConformanceTest(unittest.TestCase):
    def setUp(self):
        self.palette = deepcopy(conformance.build.P)
        self.baseline = json.loads(conformance.BASELINE.read_text(encoding="utf-8"))

    def declarations(self, outputs):
        return {"roles": self.baseline["roles"], "outputs": outputs}

    def test_current_baseline_is_deterministic(self):
        report, errors = conformance.check_conformance(
            self.palette, conformance.build.OUTPUTS, self.baseline
        )
        self.assertEqual(errors, [])
        self.assertIn("| `ghostty/hadal` | complete 4/4 | complete 16/16 | N/A", report)
        self.assertEqual(
            (report, errors),
            conformance.check_conformance(
                self.palette, conformance.build.OUTPUTS, self.baseline
            ),
        )

    def test_missing_and_new_roles_are_reported(self):
        baseline = self.declarations({
            "example": {
                "core": "bg fg", "ansi": "-", "ui": "-", "syntax": "-",
                "status": "-", "tints": "-",
            }
        })
        outputs = {
            "example": lambda: conformance.build.core["bg"] + conformance.build.ui["dim"]
        }
        report, errors = conformance.check_conformance(self.palette, outputs, baseline)
        self.assertIn("example: core missing: fg", errors)
        self.assertIn("example: ui undeclared: dim", errors)
        self.assertIn("core: observed bg; not observed cursor, fg, selection", report)

    def test_existing_generator_losing_a_role_fails(self):
        path = "ghostty/hadal"

        def without_background_role():
            return conformance.build.ghostty().replace(conformance.build.BG, "#123456")

        baseline = self.declarations({path: self.baseline["outputs"][path]})
        _, errors = conformance.check_conformance(
            self.palette, {path: without_background_role}, baseline
        )
        self.assertIn(f"{path}: core missing: bg", errors)

    def test_undeclared_outputs_and_obsolete_declarations_fail(self):
        declaration = {group: "-" for group in conformance.GROUPS}
        _, errors = conformance.check_conformance(
            self.palette, {"new": lambda: ""}, self.declarations({"old": declaration})
        )
        self.assertIn("new: missing conformance declaration", errors)
        self.assertIn("old: declaration has no generator", errors)

    def test_roles_with_identical_colors_and_rgb_output_are_distinct(self):
        self.palette["core"]["fg"] = self.palette["ui"]["dim"]
        outputs = {
            "example": lambda: (
                conformance.build.core["fg"]
                + conformance.build.rgb(conformance.build.ui["dim"])
            )
        }
        actual = conformance.measure_coverage(self.palette, outputs)["example"]
        self.assertEqual(actual["core"], {"fg"})
        self.assertEqual(actual["ui"], {"dim"})

    def test_invalid_baseline_role_fails(self):
        declaration = {group: "-" for group in conformance.GROUPS}
        declaration["core"] = "bg nonexistent"
        _, errors = conformance.check_conformance(
            self.palette, {"example": lambda: ""}, self.declarations({"example": declaration})
        )
        self.assertIn("example: core contains duplicate or unknown roles", errors)

    def test_new_palette_role_requires_baseline_review(self):
        baseline = deepcopy(self.baseline)
        baseline["roles"]["core"] = "bg fg cursor"
        _, errors = conformance.check_conformance(self.palette, {}, {
            "roles": baseline["roles"], "outputs": {}
        })
        self.assertIn("palette roles: core does not match the palette schema", errors)

    def test_command_fails_when_output_is_undeclared(self):
        baseline = {"roles": self.baseline["roles"], "outputs": {}}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(baseline), encoding="utf-8")
            output, errors = StringIO(), StringIO()
            with patch.object(conformance, "BASELINE", path), \
                    redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(conformance.main(), 1)
            self.assertIn("ghostty/hadal: missing conformance declaration", errors.getvalue())

    def test_palette_is_restored_if_generator_fails(self):
        original = deepcopy(conformance.build.P)
        calls = 0

        def generator():
            nonlocal calls
            calls += 1
            if calls > 1:
                raise RuntimeError("generator failed")
            return ""

        with self.assertRaisesRegex(RuntimeError, "generator failed"):
            conformance.measure_coverage(self.palette, {"example": generator})
        self.assertEqual(conformance.build.P, original)


if __name__ == "__main__":
    unittest.main()
