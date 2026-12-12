#!/usr/bin/env python3
"""Report representative palette contrast and detect regressions."""

import json
import math
import sys
from pathlib import Path

if __package__:
    from . import build
else:
    import build


BASELINE = build.ROOT / "palette" / "contrast-baseline.json"

# Pairs reflect representative mappings, not every rendered state in every port.
# Each entry is (name, foreground role, background role, category).
CASES = (
    ("Editor text", "core.fg", "core.bg", "text"),
    ("Sidebar text", "core.fg", "ui.side", "text"),
    ("Status line text", "core.fg", "ui.line", "text"),
    ("Popup text", "core.fg", "ui.popover", "text"),
    ("Input text", "core.fg", "ui.input", "text"),
    ("Selected text", "core.fg", "core.selection", "text"),
    ("Selected completion", "syntax.fg_bright", "ui.active", "text"),
    ("Comments", "ui.comment", "core.bg", "text"),
    ("Folded comments", "ui.comment", "ui.line", "text"),
    ("Muted text", "ui.dim", "core.bg", "text"),
    ("Keywords", "syntax.keyword", "core.bg", "text"),
    ("Strings", "syntax.string", "core.bg", "text"),
    ("Numbers", "syntax.number", "core.bg", "text"),
    ("Builtins", "syntax.builtin", "core.bg", "text"),
    ("Functions", "syntax.func", "core.bg", "text"),
    ("Types", "syntax.type", "core.bg", "text"),
    ("Errors", "syntax.error", "core.bg", "text"),
    ("Changed syntax", "syntax.orange", "core.bg", "text"),
    ("Invalid syntax", "syntax.invalid", "core.bg", "text"),
    ("Added syntax", "syntax.add", "core.bg", "text"),
    ("Error diagnostic", "syntax.error", "tints.error_bg", "text"),
    ("Warning diagnostic", "syntax.orange", "tints.warn_bg", "text"),
    ("Info diagnostic", "ui.accent", "tints.info_bg", "text"),
    ("Hint diagnostic", "syntax.string", "tints.hint_bg", "text"),
    ("Deleted diff text", "syntax.error", "tints.diff_delete", "text"),
    ("Selection indicator", "core.selection", "core.bg", "non-text"),
    ("Focus indicator", "ui.focus", "core.bg", "non-text"),
    ("Decorative divider", "ui.border", "core.bg", "decorative"),
)
TARGETS = {"text": 4.5, "non-text": 3.0, "decorative": None}


def luminance(color):
    build.validate_color("contrast color", color)
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground, background):
    left, right = sorted((luminance(foreground), luminance(background)))
    return (right + 0.05) / (left + 0.05)


def color(palette, role):
    group, key = role.split(".", 1)
    return palette[group][key]


def audit(palette, baseline):
    build.validate_palette(palette)
    names = {case[0] for case in CASES}
    if not isinstance(baseline, dict) or set(baseline) != names:
        raise ValueError("contrast baseline must contain exactly the audited states")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not math.isfinite(value) or not 1 <= value <= 21
        for value in baseline.values()
    ):
        raise ValueError("contrast baseline ratios must be finite numbers from 1 to 21")
    rows = []
    regressions = []
    for name, foreground, background, category in CASES:
        fg, bg = color(palette, foreground), color(palette, background)
        ratio = contrast(fg, bg)
        minimum = baseline[name]
        target = TARGETS[category]
        result = "N/A" if target is None else "pass" if ratio >= target else "below target"
        if ratio + 1e-12 < minimum:
            regressions.append(f"{name}: {ratio:.6f}:1 below baseline {minimum:.6f}:1")
        rows.append((name, foreground, fg, background, bg, category, ratio, target, result))
    return rows, regressions


def audit_high_contrast(palette):
    baseline = {case[0]: 1.0 for case in CASES}
    rows, _ = audit(build.high_contrast_palette(palette), baseline)
    failures = [
        f"{name}: {ratio:.6f}:1 below target {target:.1f}:1"
        for name, _, _, _, _, _, ratio, target, result in rows
        if result == "below target"
    ]
    return rows, failures


def report(rows, regressions, high_contrast=False):
    lines = [
        "# Hadal High Contrast audit" if high_contrast else "# Hadal contrast audit",
        "",
        "Representative opaque palette pairs; not an application-wide WCAG audit.",
        "Threshold comparisons use unrounded ratios; displayed ratios are rounded.",
        "",
        "| State | Foreground | Background | Category | Ratio | Target | Result |",
        "| --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for name, fg_role, fg, bg_role, bg, category, ratio, target, result in rows:
        target_text = f"{target:.1f}:1" if target is not None else "none"
        lines.append(
            f"| {name} | `{fg_role}` {fg} | `{bg_role}` {bg} | {category} | "
            f"{ratio:.2f}:1 | {target_text} | {result} |"
        )
    lines.extend(["", "## Target check" if high_contrast else "## Regression check", ""])
    lines.extend(f"- {error}" for error in regressions)
    if not regressions:
        lines.append(
            "All representative non-decorative pairs meet their reference targets."
            if high_contrast else
            "No representative pair is below the reviewed baseline."
        )
    return "\n".join(lines) + "\n"


def main():
    try:
        baseline = json.loads(Path(BASELINE).read_text(encoding="utf-8"))
        rows, regressions = audit(build.P, baseline)
        high_rows, failures = audit_high_contrast(build.P)
    except (OSError, ValueError, KeyError) as error:
        print(f"contrast audit error: {error}", file=sys.stderr)
        return 1
    print(report(rows, regressions), end="")
    print("\n" + report(high_rows, failures, high_contrast=True), end="")
    return 1 if regressions or failures else 0


if __name__ == "__main__":
    sys.exit(main())
