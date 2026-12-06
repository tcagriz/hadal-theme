#!/usr/bin/env python3
"""Tests for WCAG contrast reporting and reviewed regression baselines."""

from copy import deepcopy
from io import StringIO
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import build, contrast_audit as audit


class ContrastAuditTest(unittest.TestCase):
    def setUp(self):
        self.palette = deepcopy(build.P)
        self.baseline = json.loads(audit.BASELINE.read_text(encoding="utf-8"))

    def test_wcag_contrast_vectors_and_symmetry(self):
        self.assertAlmostEqual(audit.contrast("#000000", "#ffffff"), 21.0)
        self.assertAlmostEqual(audit.contrast("#777777", "#ffffff"), 4.478089, places=5)
        self.assertEqual(audit.contrast("#123456", "#123456"), 1.0)
        self.assertEqual(
            audit.contrast("#abcdef", "#123456"), audit.contrast("#123456", "#abcdef")
        )

    def test_report_contains_known_low_contrast_and_decorative_roles(self):
        rows, errors = audit.audit(self.palette, self.baseline)
        self.assertEqual(errors, [])
        by_name = {row[0]: row for row in rows}
        self.assertEqual(by_name["Comments"][-1], "below target")
        self.assertEqual(by_name["Keywords"][-1], "below target")
        self.assertEqual(by_name["Decorative divider"][-1], "N/A")
        report = audit.report(rows, errors)
        self.assertIn("ui.comment", report)
        self.assertIn("syntax.keyword", report)
        self.assertIn("Selected text", report)
        self.assertIn("Error diagnostic", report)

    def test_regression_fails_even_for_already_low_contrast_roles(self):
        self.palette["ui"]["comment"] = self.palette["core"]["bg"]
        rows, errors = audit.audit(self.palette, self.baseline)
        self.assertTrue(any(error.startswith("Comments:") for error in errors))
        self.assertIn("below baseline", audit.report(rows, errors))

    def test_compliance_threshold_is_not_rounded(self):
        with patch.object(audit, "CASES", (("Test", "core.fg", "core.bg", "text"),)), \
                patch.object(audit, "contrast", return_value=4.499):
            rows, errors = audit.audit(self.palette, {"Test": 4.0})
        self.assertEqual(errors, [])
        self.assertEqual(rows[0][-1], "below target")

    def test_missing_and_invalid_baseline_entries_are_rejected(self):
        baseline = deepcopy(self.baseline)
        del baseline["Comments"]
        with self.assertRaisesRegex(ValueError, "exactly the audited states"):
            audit.audit(self.palette, baseline)
        baseline = deepcopy(self.baseline)
        baseline["Comments"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            audit.audit(self.palette, baseline)

    def test_missing_baseline_is_an_error(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            with patch.object(audit, "BASELINE", path), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(audit.main(), 1)

    def test_high_contrast_meets_representative_targets_and_detects_regression(self):
        rows, failures = audit.audit_high_contrast(self.palette)
        self.assertEqual(failures, [])
        self.assertTrue(all(row[-1] in ("pass", "N/A") for row in rows))
        self.palette["variants"]["high_contrast"]["ui"]["comment"] = self.palette["core"]["bg"]
        _, failures = audit.audit_high_contrast(self.palette)
        self.assertTrue(any(failure.startswith("Comments:") for failure in failures))

    def test_vscode_high_contrast_badges_and_status_text(self):
        theme = json.loads(build.VARIANT_OUTPUTS[
            "vscode/themes/hadal-high-contrast-color-theme.json"
        ]())
        colors = theme["colors"]
        for prefix in ("badge", "activityBarBadge", "statusBar.debugging", "statusBarItem.remote"):
            with self.subTest(prefix=prefix):
                self.assertGreaterEqual(
                    audit.contrast(colors[prefix + "Foreground" if "." in prefix else prefix + ".foreground"],
                                   colors[prefix + "Background" if "." in prefix else prefix + ".background"]),
                    4.5,
                )


if __name__ == "__main__":
    unittest.main()
