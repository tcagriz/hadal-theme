#!/usr/bin/env python3
"""Install a VSIX with the VS Code CLI using temporary user and extension data."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile


def extension_identity(vsix: Path) -> tuple[str, str]:
    try:
        with zipfile.ZipFile(vsix) as archive:
            manifest = json.loads(archive.read("extension/package.json"))
    except (
        OSError,
        KeyError,
        json.JSONDecodeError,
        zipfile.BadZipFile,
    ) as error:
        message = f"cannot read extension/package.json from {vsix}: {error}"
        raise ValueError(message) from error
    if not isinstance(manifest, dict):
        raise ValueError("VSIX extension/package.json must contain an object")

    publisher = manifest.get("publisher")
    name = manifest.get("name")
    version = manifest.get("version")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (publisher, name, version)
    ):
        raise ValueError("VSIX manifest must define publisher, name and version")
    return f"{publisher}.{name}", version


def run_code(code: str, *args: str) -> str:
    try:
        result = subprocess.run(
            [code, *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"VS Code CLI failed: {error}") from error
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        message = detail or f"VS Code CLI exited with status {result.returncode}"
        raise RuntimeError(message)
    return result.stdout.strip()


def verify_install(code: str, vsix: Path) -> tuple[str, str]:
    if not vsix.is_file():
        raise ValueError(f"VSIX does not exist: {vsix}")
    identifier, version = extension_identity(vsix)
    version_output = run_code(code, "--version")
    if not version_output:
        raise RuntimeError("VS Code CLI returned no version")
    code_version = version_output.splitlines()[0]

    with tempfile.TemporaryDirectory(prefix="hadal-vscode-smoke-") as directory:
        root = Path(directory)
        user_data = root / "user-data"
        extensions = root / "extensions"
        common = (
            "--user-data-dir",
            str(user_data),
            "--extensions-dir",
            str(extensions),
        )
        run_code(code, *common, "--install-extension", str(vsix.resolve()))
        installed = run_code(code, *common, "--list-extensions", "--show-versions")

    expected = f"{identifier}@{version}".casefold()
    if expected not in {line.casefold() for line in installed.splitlines()}:
        raise RuntimeError(f"VS Code did not report the expected installation: {expected}")
    return code_version, f"{identifier}@{version}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vsix", required=True, type=Path)
    parser.add_argument("--code", default=shutil.which("code"))
    args = parser.parse_args()
    if not args.code:
        parser.error("VS Code CLI not found; pass its path with --code")
    try:
        code_version, extension = verify_install(args.code, args.vsix)
    except (RuntimeError, ValueError) as error:
        parser.error(str(error))
    print(f"VS Code {code_version}: installed {extension} in a temporary profile")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
