#!/usr/bin/env python3
"""Report and check the palette roles consumed by each generated output."""

from copy import deepcopy
import json
import sys

if __package__:
    from . import build
else:
    import build


BASELINE = build.ROOT / "palette" / "port-conformance.json"
GROUPS = ("core", "ansi", "ui", "syntax", "status", "tints")


def roles_by_group(palette):
    return {
        group: (
            {str(index) for index in range(len(palette[group]))}
            if group == "ansi" else set(palette[group])
        )
        for group in GROUPS
    }


def measure_coverage(palette, outputs):
    """Measure which individual role changes alter each generator's output."""
    original = deepcopy(build.P)
    coverage = {path: {group: set() for group in GROUPS} for path in outputs}
    try:
        build.set_palette(deepcopy(palette))
        initial = {path: generator() for path, generator in outputs.items()}
        for group, roles in roles_by_group(palette).items():
            for role in sorted(roles):
                modified = deepcopy(palette)
                key = int(role) if group == "ansi" else role
                color = modified[group][key]
                modified[group][key] = "#000000" if color.lower() != "#000000" else "#ffffff"
                build.set_palette(modified)
                for path, generator in outputs.items():
                    if generator() != initial[path]:
                        coverage[path][group].add(role)
    finally:
        build.set_palette(original)
    return coverage


def check_conformance(palette, outputs, baseline):
    """Return a deterministic report and any baseline mismatches."""
    errors = []
    if not isinstance(baseline, dict) or set(baseline) != {"roles", "outputs"}:
        raise ValueError("conformance baseline must contain roles and outputs")
    declarations = baseline["outputs"]
    declared_roles = baseline["roles"]
    if not isinstance(declarations, dict) or not isinstance(declared_roles, dict):
        raise ValueError("conformance roles and outputs must be objects")
    universe = roles_by_group(palette)
    if set(declared_roles) != set(GROUPS):
        errors.append("palette roles: declaration must contain every role group")
    for group in GROUPS:
        value = declared_roles.get(group)
        if not isinstance(value, str) or set(value.split()) != universe[group]:
            errors.append(f"palette roles: {group} does not match the palette schema")
        elif len(value.split()) != len(universe[group]):
            errors.append(f"palette roles: {group} contains duplicate roles")

    actual_paths = set(outputs)
    declared_paths = set(declarations)
    for path in sorted(actual_paths - declared_paths):
        errors.append(f"{path}: missing conformance declaration")
    for path in sorted(declared_paths - actual_paths):
        errors.append(f"{path}: declaration has no generator")

    expected = {}
    for path in sorted(actual_paths & declared_paths):
        declaration = declarations[path]
        if not isinstance(declaration, dict) or set(declaration) != set(GROUPS):
            errors.append(f"{path}: declaration must contain exactly {', '.join(GROUPS)}")
            continue
        expected[path] = {}
        for group in GROUPS:
            value = declaration[group]
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{path}: {group} must list roles or '-'")
                continue
            names = [] if value == "-" else value.split()
            roles = set(names)
            if len(names) != len(roles) or not roles <= universe[group]:
                errors.append(f"{path}: {group} contains duplicate or unknown roles")
                continue
            expected[path][group] = roles

    coverage = measure_coverage(palette, outputs)
    lines = [
        "| Generated output | core | ansi | ui | syntax | status | tints |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    details = []
    for path in sorted(outputs):
        cells = []
        partial_groups = []
        for group in GROUPS:
            observed = coverage[path][group]
            total = len(universe[group])
            if not observed:
                cells.append("N/A")
            elif observed == universe[group]:
                cells.append(f"complete {len(observed)}/{total}")
            else:
                cells.append(f"partial {len(observed)}/{total}")
                partial_groups.append(
                    f"- {group}: observed {', '.join(sorted(observed))}; "
                    f"not observed {', '.join(sorted(universe[group] - observed))}"
                )
            if group in expected.get(path, {}):
                required = expected[path][group]
                missing = required - observed
                added = observed - required
                if missing:
                    errors.append(f"{path}: {group} missing: {', '.join(sorted(missing))}")
                if added:
                    errors.append(f"{path}: {group} undeclared: {', '.join(sorted(added))}")
        lines.append(f"| `{path}` | " + " | ".join(cells) + " |")
        if partial_groups:
            details.extend([f"### `{path}`", *partial_groups, ""])
    lines.extend(["", "## Partial groups", "", *details])
    return "\n".join(lines) + "\n", errors


def main():
    try:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        if not isinstance(baseline, dict):
            raise ValueError("conformance baseline must be an object")
        report, errors = check_conformance(build.P, build.OUTPUTS, baseline)
    except (OSError, ValueError) as error:
        print(f"conformance error: {error}", file=sys.stderr)
        return 1
    print(report, end="")
    if errors:
        print("\nConformance errors:", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
