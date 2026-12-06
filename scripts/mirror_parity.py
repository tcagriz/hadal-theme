#!/usr/bin/env python3
"""Compare committed default-branch trees with the public Hadal mirrors."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import tempfile


SOURCE = "https://github.com/tcagriz/hadal-theme.git"
MIRRORS = {
    "vscode": "https://github.com/tcagriz/hadal-vscode.git",
    "inkdrop": "https://github.com/tcagriz/hadal-inkdrop.git",
    "zed": "https://github.com/tcagriz/hadal-zed.git",
    "neovim": "https://github.com/tcagriz/hadal.nvim.git",
}


@dataclass(frozen=True)
class Snapshot:
    path: Path
    branch: str
    commit: str
    object_format: str


def git(*args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    })
    try:
        result = subprocess.run(
            ["git", *map(str, args)], env=env, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=90, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"Git failed: {error}") from error
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="backslashreplace").strip()
        raise RuntimeError(message or f"Git exited with status {result.returncode}")
    return result.stdout


def snapshot(url, path):
    git("clone", "--quiet", "--bare", "--no-tags", "--depth=1", "--", url, path)
    branch = git("-C", path, "symbolic-ref", "--short", "HEAD").decode(
        "utf-8", errors="backslashreplace"
    ).strip()
    commit = git("-C", path, "rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()
    object_format = git("-C", path, "rev-parse", "--show-object-format").decode("ascii").strip()
    return Snapshot(path, branch, commit, object_format)


def tree_entries(repo, tree):
    entries = {}
    for entry in git("-C", repo, "ls-tree", "-r", "-z", "--full-tree", tree).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split(b" ", 2)
        entries[name] = (mode.decode("ascii"), kind.decode("ascii"), oid.decode("ascii"))
    return entries


def package_tree(source, package):
    entries = git("-C", source.path, "ls-tree", "-z", source.commit, "--", package)
    if not entries:
        return None
    metadata, name = entries.rstrip(b"\0").split(b"\t", 1)
    mode, kind, oid = metadata.split(b" ", 2)
    if name != package.encode("utf-8") or mode != b"040000" or kind != b"tree":
        return None
    return oid.decode("ascii")


def describe_path(path):
    return json.dumps(os.fsdecode(path), ensure_ascii=True).replace("`", "\\u0060")


def compare_trees(source, mirror, package):
    if source.object_format != mirror.object_format:
        raise RuntimeError("source and mirror Git object formats differ")
    tree = package_tree(source, package)
    if tree is None:
        return [f"Source package directory {package}/ is missing or is not a directory."]
    mirror_tree = git(
        "-C", mirror.path, "rev-parse", "--verify", f"{mirror.commit}^{{tree}}"
    ).decode("ascii").strip()
    if tree == mirror_tree:
        return []

    source_files = tree_entries(source.path, tree)
    mirror_files = tree_entries(mirror.path, mirror_tree)
    differences = []
    for path in sorted(source_files.keys() | mirror_files.keys()):
        left, right = source_files.get(path), mirror_files.get(path)
        if left == right:
            continue
        if left is None:
            detail = f"mirror only: {right[0]} {right[1]} {right[2]}"
        elif right is None:
            detail = f"source only: {left[0]} {left[1]} {left[2]}"
        else:
            detail = (
                f"source {left[0]} {left[1]} {left[2]}; "
                f"mirror {right[0]} {right[1]} {right[2]}"
            )
        differences.append(f"{describe_path(path)} - {detail}")
    if not differences:
        raise RuntimeError("tree hashes differ but no tracked file differences were found")
    return differences


def collect(source_url=SOURCE, mirrors=None):
    if mirrors is None:
        mirrors = MIRRORS
    with tempfile.TemporaryDirectory(prefix="hadal-mirror-parity-") as directory:
        root = Path(directory)
        source = None
        source_error = None
        try:
            source = snapshot(source_url, root / "source")
        except RuntimeError as error:
            source_error = str(error)

        results = []
        for index, (package, url) in enumerate(mirrors.items()):
            mirror = None
            errors = []
            if source_error:
                errors.append(f"Source unavailable: {source_error}")
            try:
                mirror = snapshot(url, root / f"mirror-{index}")
            except RuntimeError as error:
                errors.append(f"Mirror unavailable: {error}")
            differences = []
            if not errors:
                try:
                    differences = compare_trees(source, mirror, package)
                except RuntimeError as error:
                    errors.append(f"Comparison failed: {error}")
            results.append({
                "package": package,
                "url": url,
                "source": source,
                "mirror": mirror,
                "status": "error" if errors else "different" if differences else "match",
                "details": errors or differences,
            })
        return results


def report(results):
    lines = ["# Hadal mirror parity", ""]
    for result in results:
        lines.extend([f"## {result['package']} - {result['status']}", ""])
        lines.append(f"Mirror: {result['url']}")
        for name in ("source", "mirror"):
            snapshot_value = result[name]
            if snapshot_value:
                branch = snapshot_value.branch.replace("`", "\\u0060")
                lines.append(
                    f"{name.title()}: `{branch}` "
                    f"`{snapshot_value.commit}`"
                )
            else:
                lines.append(f"{name.title()}: unavailable")
        if result["details"]:
            lines.extend(["", "```text"])
            for detail in result["details"]:
                lines.append(detail.replace("`", "\\u0060").replace("\r", "\\r").replace("\n", "\\n"))
            lines.append("```")
        lines.append("")
    return "\n".join(lines)


def exit_code(results):
    if any(result["status"] == "error" for result in results):
        return 2
    if any(result["status"] == "different" for result in results):
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-summary", action="store_true")
    args = parser.parse_args()
    results = collect()
    text = report(results)
    print(text)
    if args.github_summary:
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if not summary:
            parser.error("--github-summary requires GITHUB_STEP_SUMMARY")
        with Path(summary).open("a", encoding="utf-8") as output:
            output.write(text + "\n")
    return exit_code(results)


if __name__ == "__main__":
    raise SystemExit(main())
