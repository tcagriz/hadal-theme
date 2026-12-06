# Application verification

This matrix separates package validation from evidence that an application
installed, loaded, selected and rendered a Hadal theme. Record the application
version, OS and result for every manual run; a package build or synthetic browser
fixture is not a real-application result.

## Evidence recorded for issue #49

These are observed results from 2026-12-06, not claims about other machines or
supported-version guarantees:

| OS | Application/version | Check | Result and boundary |
| --- | --- | --- | --- |
| macOS 27.2.1 arm64 | VS Code 1.149.0 | Built the VSIX and installed/listed it through the CLI using temporary user-data and extension directories. | Passed. GUI launch, theme selection and rendering were not checked. |
| macOS 27.2.1 arm64 | Neovim 0.12.7 | Existing isolated-profile mapping tests and headless colorscheme smoke test. | Passed. GUI rendering was not checked. |
| macOS 27.2.1 arm64 | Zed 1.31.0 | Version detected; no dev extension was installed or selected in the GUI. | Not run. |
| macOS 27.2.1 arm64 | Inkdrop | The desktop app was not installed. IPM 1.0.6 started its account-key setup flow when asked to link the local package; no key was entered. | Not run. Use the disposable-account instructions below; do not treat package or fixture checks as application coverage. |
| macOS 27.2.1 arm64 | Ghostty | CLI not installed. | Not run. |

## Editor and note applications

| Target | Automated evidence | Real application verification | OS and version coverage |
| --- | --- | --- | --- |
| VS Code | The root CI packages the VSIX on Linux, macOS and Windows. `scripts/vscode_install_smoke.py` installs a built VSIX with the VS Code CLI into temporary user-data and extension directories and confirms the exact extension ID/version. | Launch with the same temporary directories, select **Hadal** in Color Theme, and check editor, workbench and terminal colors. The CLI smoke test does not launch a GUI or prove rendering. | Manifest supports VS Code 1.80+. CI packages on Linux/macOS/Windows; actual VS Code install and GUI rendering are not part of CI. Record the tested VS Code version and OS. |
| Inkdrop | CI checks the Inkdrop 6 package, CSS mappings, generated palette and synthetic browser preview fixture. None loads the theme in Inkdrop. | Use a disposable OS account. Link `inkdrop/` into that account's documented `dev/packages/` directory, restart or reload Inkdrop, select **Hadal** in Preferences > Themes, and inspect the app UI, Markdown editor and preview. Do not use `ipm configure` or an unauthenticated `ipm link`: the CLI can start an account-key setup flow. | Package targets Inkdrop 6. Inkdrop supports macOS, Windows and Linux; real-app verification is not currently automated. Record the installed app version and OS. |
| Zed | CI validates the extension manifest/theme schema and packages the extension on Ubuntu. This does not load it in Zed. | Start a separate profile with `zed --user-data-dir <temporary-directory>`, install the dev extension from `zed/` using **Extensions > Install Dev Extension**, select **Hadal Abyss** in the Theme Selector, inspect editor, UI and terminal, then restart and confirm selection persists. | The theme is manually installable on macOS, Linux and Windows. CI schema/package validation is on Ubuntu; app loading and rendering are manual. Record Zed version and OS. |
| Neovim | CI headless-loads the colorscheme and checks required groups on Linux with Neovim 0.10.4 and 0.12.7. The root manual-mapping test also runs with temporary HOME/XDG directories when Neovim is installed. | `python3 -m unittest tests.manual_mappings_test.NeovimMappingTest` loads the real colorscheme headlessly and checks palette-backed highlights without loading user configuration. For visual confirmation, use a temporary Neovim config and select `hadal`. | Supported from Neovim 0.10. Linux CI versions are 0.10.4 and 0.12.7. Other OS/version combinations are not covered by the headless workflow; record any manual run. |

### Isolated VS Code install

Build and install into temporary data directories. These commands do not touch
the default VS Code profile:

```sh
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
npx --yes @vscode/vsce@4.1.1 package --out "$tmp/hadal-theme.vsix"
python3 scripts/vscode_install_smoke.py --vsix "$tmp/hadal-theme.vsix"
```

For GUI selection and rendering, install and launch using the same temporary
directories:

```sh
code --user-data-dir "$tmp/user-data" --extensions-dir "$tmp/extensions" \
  --install-extension "$tmp/hadal-theme.vsix"
code --user-data-dir "$tmp/user-data" --extensions-dir "$tmp/extensions" \
  --new-window --wait "$PWD"
```

Select **Hadal** from **Preferences: Color Theme**. The command waits for the
window to close before the shell removes the temporary profile.

On Windows PowerShell, use a unique directory under `$env:TEMP` and remove it
only after closing the temporary VS Code window:

```powershell
$tmp = Join-Path $env:TEMP ("hadal-vscode-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null
$vsix = Join-Path $tmp "hadal-theme.vsix"
npx --yes @vscode/vsce@4.1.1 package --out $vsix
python scripts/vscode_install_smoke.py --vsix $vsix
$userData = Join-Path $tmp "user-data"
$extensions = Join-Path $tmp "extensions"
code --user-data-dir $userData --extensions-dir $extensions --install-extension $vsix
code --user-data-dir $userData --extensions-dir $extensions --new-window --wait $PWD
# The command returns after the temporary VS Code window closes:
Remove-Item -LiteralPath $tmp -Recurse -Force
```

### Isolated Inkdrop development link

Inkdrop documents `dev/packages/` under its user-data directory for local
development packages. Use a disposable OS account so its app profile and
configuration are separate from personal data. Make a checkout or copy of
`inkdrop/` readable by that account; do not link to a private path it cannot
access. Do not run `ipm configure` or enter an account key for this check.

Find that account's user-data directory in Inkdrop under **Preferences >
General > Open Config Folder**, then create the development link:

```sh
mkdir -p "/path/to/disposable-inkdrop-profile/dev/packages"
ln -s "$PWD/inkdrop" \
  "/path/to/disposable-inkdrop-profile/dev/packages/hadal"
```

On Windows, create a directory junction named `hadal` at the equivalent
`dev/packages/` path, targeting this checkout's `inkdrop` directory. Restart
Inkdrop or use its reload command, select **Hadal** in **Preferences > Themes**,
and verify the application UI, Markdown editor and preview. Record the Inkdrop
version and OS. Remove the link and disposable profile after the check.

For example, in the disposable Windows account:

```powershell
$packages = Join-Path $env:APPDATA "inkdrop\dev\packages"
New-Item -ItemType Directory -Force -Path $packages | Out-Null
New-Item -ItemType Junction -Path (Join-Path $packages "hadal") `
  -Target (Resolve-Path .\inkdrop)
```

### Isolated Zed development extension

Create a temporary profile directory, then launch Zed with it:

```sh
zed --user-data-dir /path/to/temporary-zed-profile --wait
```

In that window, install the dev extension from the checkout's `zed/` directory,
select **Hadal Abyss**, and inspect the editor, workbench and terminal. Restart
Zed with the same profile to check that the theme remains selectable. Close Zed
before removing the temporary directory.

## Terminal and CLI ports

The root generator tests and installer tests verify files and installation
behavior; they do not prove application rendering. The generated outputs are
checked in Linux, macOS and Windows CI. Installer tests use temporary HOME and
XDG directories on Linux and macOS.

| Target | Applicable OS | Repeatable real-app check | Current evidence and gaps |
| --- | --- | --- | --- |
| herdr-app | App support not specified in this repository. | Install into a disposable profile, select `hadal` in the app's theme settings, and inspect its chrome and editor surfaces. | JSON/generator and installer checks only; GUI rendering is not automated. |
| Ghostty | macOS and Linux; not listed for Windows in this repository. | Install into a disposable config, set `theme = hadal`, reload, and inspect the terminal background, foreground and ANSI palette. | File generation only. Ghostty is not installed in the current validation environment. |
| cmux | macOS only. | Merge generated chrome settings into a disposable `cmux.json`, run `cmux config check`, reload, and inspect workspace, pane and sidebar colors. Also select the Hadal Ghostty theme for terminal colors. | JSON and installer checks only; app rendering is not automated. |
| opencode 2.x and 1.x | Not specified in this repository; verify on each app-supported OS. | Use a disposable XDG config, select the matching generated theme format, start the corresponding TUI version and inspect UI, syntax and status colors. | JSON generation only. README format references are not live-rendering evidence. |
| lsd | macOS, Linux and Windows are listed for this port. | Use a disposable XDG config with `color.theme: custom`; run `lsd --color always` in a directory containing varied file types and inspect the output. | Generated YAML and installer checks only; actual output colors are not asserted in CI. |
| zsh | macOS and Linux shell environments; Windows/WSL is not verified here. | Source the installed Hadal snippet after the relevant highlighting plugins in a disposable HOME; check command, path and autosuggestion styles in a new interactive shell. | Generated snippet and installer checks only; rendering depends on separately installed plugins. |
| tmux | macOS, Linux and Windows are listed for this port. | Load Hadal before TPM/plugin initialization in a disposable HOME and tmux socket; inspect status, pane borders and message colors in a terminal. | Generated config and installer checks only; no live terminal rendering in CI. |
| WezTerm | macOS, Linux and Windows. | Import the generated palette in a disposable WezTerm config, start a new window, and inspect text, selection, cursor and ANSI colors. | Lua generation and installer checks only; actual rendering is not automated. |
| lazygit | macOS, Linux and Windows. | Use a disposable config directory, load `gui.theme` and open a temporary Git repository; inspect selected, staging and status colors. | YAML generation and installer checks only; actual TUI rendering is not automated. |
| starship | macOS, Linux and Windows. | Put the generated palette table in a disposable `starship.toml`; render a representative prompt with `starship prompt` and inspect its color roles. | TOML generation and installer checks only; shell prompt rendering is not covered in CI. |
| Herdr TUI | App support not specified in this repository. | Use a disposable config, apply the generated `[theme.custom]` table and reload the app; inspect prompt, selection and status colors. | TOML generation and installer checks only; live TUI rendering is not automated. |

For every manual run, add an evidence record to the pull request or issue using:

```text
Target and version:
OS and version:
Install/load method:
Selection and surfaces checked:
Result: passed / failed / not run
Notes:
```

Do not label a target verified when it was unavailable, only packaged, or checked
through a synthetic preview. Report missing tools and unsupported platforms as
**not run**, with the reason.

The application-specific instructions follow the [Inkdrop user-data directory](https://docs.inkdrop.app/reference/user-data-directory)
and [theme development](https://developers.inkdrop.app/guides/create-a-theme),
[Zed dev-extension](https://zed.dev/docs/extensions/developing-extensions)
and [VS Code CLI](https://code.visualstudio.com/docs/configure/command-line)
documentation. Follow the target application's own documented support matrix;
the OS entries above reflect this repository's current claims, not new support
promises.

## Existing automated checks and boundaries

| Command or workflow | What it proves | What it does not prove |
| --- | --- | --- |
| `python3 -m unittest tests.manual_mappings_test` | Inkdrop CSS role references and a real headless Neovim colorscheme load, with temporary HOME/XDG data. | Inkdrop application load/rendering or Neovim GUI appearance. |
| `python3 tests/vscode_install_smoke.py --vsix <file>` | VS Code CLI installs the exact VSIX into temporary user-data and extension directories. | GUI activation, theme selection or rendered colors. |
| `python3 zed/tests/check_extension.py --package <file>` | Zed theme schema and package contents are valid. | Zed application load or rendering. |
| Inkdrop `npm run check:coverage` | Palette references, representative mappings and a synthetic browser preview fixture. | Inkdrop application load or rendering. |
| `python3 scripts/build.py --check` | Generated files match the source palette. | Installation or target application behavior. |
