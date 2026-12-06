# Contributing to Hadal

Make source changes in this repository. `hadal-vscode`, `hadal-inkdrop`,
`hadal-zed` and `hadal.nvim` are synchronized mirrors and are not the source of
truth.

## Protected branch policy

The `main` branch is protected in all five repositories.

- Every change to `main` must come through a pull request; direct pushes are
  blocked.
- Pull requests from contributors require one approval from `@tcagriz`, the code
  owner, and all required checks must pass.
- Pull requests opened by `@tcagriz` may use the repository ruleset's
  **pull request only** bypass. This keeps the pull request and audit trail
  without requiring `@tcagriz` to approve their own pull request.
- The Marketplace and Inkdrop publish jobs target the protected `production`
  environment. They cannot publish until `@tcagriz` approves the deployment.

## Roadmap

Track planned work in the public
[Hadal Roadmap](https://github.com/users/tcagriz/projects/3). Issues remain the
source of truth and should live in this monorepo even when the work later changes a
standalone package mirror.

- Use the **Roadmap task** issue form for proposed work.
- Add priority, area, package and release-impact metadata before work starts.
- Link pull requests with `Closes #<issue-number>`.
- Move mirror-specific bug reports into the monorepo and link the original report.
- Keep implementation checklists on the linked issue instead of duplicating them
  in multiple README or project files.

## AI-assisted contributions

AI-assisted work is welcome. The contributor opening the pull request remains
responsible for every changed line, including generated output.

- Do not send credentials, registry keys, personal configuration or other
  confidential data to an AI tool.
- Review the complete diff. Do not accept generated code, commands, package
  versions or license claims without checking them.
- Verify behavior with the relevant local checks and report the commands you
  actually ran in the pull request.
- Follow the palette and generated-file rules below. Never hand-edit generated
  output as a substitute for changing its source.
- Keep contributions licensed compatibly with this repository and do not add
  copied code without preserving required attribution and license notices.
- AI use does not bypass code-owner review, protected branches, required checks
  or deployment approvals.

## Development

`palette/palette.json` is the single source of truth for colors. These files are
generated from it and must not be edited by hand:

- `herdr-app/hadal.json`
- `herdr-tui/theme.toml`
- `wezterm/hadal.lua`
- `ghostty/hadal`
- `cmux/hadal.json`
- `opencode/hadal.json`
- `opencode/v1/hadal.json`
- `tmux/hadal.conf`
- `starship/hadal.toml`
- `zsh/hadal.zsh`
- `lsd/colors.yaml`
- `lazygit/config.yml`
- `zed/themes/hadal.json`
- `neovim/lua/hadal/palette.lua`
- `inkdrop/styles/palette.css`
- `vscode/themes/hadal-color-theme.json`

Regenerate and verify them with Python 3:

```sh
python3 scripts/build.py
python3 scripts/build.py --check
python3 scripts/port_conformance.py
python3 -m unittest tests/build_test.py tests/port_conformance_test.py
```

The test suite validates the complete palette schema, every generator in
`scripts/build.py::OUTPUTS`, deterministic byte output from an in-memory fixture
and equality with the generated files. It also checks generated JSON syntax;
package-specific schema and application checks remain separate. When changing a
color, commit both the palette and every regenerated file.

The conformance report measures whether changing each individual palette role
changes a generator's output. `palette/port-conformance.json` records the
reviewed role baseline for the palette and for every output and group:
whitespace-separated role names (ANSI indices are zero-based), or `-` for a
group not directly consumed by that output. CI fails if the palette roles
change without review, an output has no declaration, a declared role stops
affecting the output, or a new role appears without an updated declaration.
Review and update the baseline deliberately when adding ports or changing
mappings; a missing group is an approved exception only for that output, not a
claim that the application lacks those features.

The report labels groups **complete** when all palette roles in that group are
consumed, **partial** when some are consumed, and **N/A** when none are.
Partial or N/A can be intentional: for example, cmux's generated file themes
its chrome while Ghostty supplies terminal colors; a port may also express
status colors using syntax or UI roles instead of the `status` group. The
report lists observed and unobserved roles for each partial group. These
labels describe sensitivity to the tested palette values, not semantic
correctness, application support, contrast, or real installation.
Hand-written mappings are outside this report.

The following hand-written files contain mappings or tool-specific settings rather
than generated color data:

- `neovim/colors/hadal.lua`
- `neovim/lua/hadal/bufferline.lua`
- `neovim/lazy.lua`
- `inkdrop/package.json` and `inkdrop/styles/{ui,syntax,preview}.css`
- `vscode/package.json`
- `zed/extension.toml`
- `lsd/config.yaml`
- `install.sh` and `scripts/build.py`

### Hand-maintained theme mappings

| Mapping | Representative coverage and intentional boundaries |
| --- | --- |
| Inkdrop `styles/ui.css`, `syntax.css`, `preview.css` | UI, editor, syntax, Markdown and Mermaid roles use the generated palette. `tests/manual_mappings_test.py` checks references and representative states; `inkdrop/tests/theme_coverage_test.py` additionally covers tags, status, task progress and preview fallbacks. Acrylic overrides and `transparent` values are intentional. |
| Neovim `colors/hadal.lua` | Core UI, syntax, diagnostics, diff, terminal and selected plugin groups are checked against palette roles in headless Neovim. Plugin highlight definitions do not require or verify the plugins themselves. |
| Neovim `lua/hadal/bufferline.lua`, `lazy.lua` | Buffer and diagnostic states are tested without installing bufferline.nvim; custom options remain intact. The optional lazy spec is integration configuration, not a separate palette. |
| Inkdrop `fixtures/palette-coverage.css` | A synthetic preview fixture, not a shipped theme mapping. Existing Inkdrop coverage and browser fixture checks validate its selected probes; real application rendering is tracked in #49. |
| `lsd/config.yaml`, package manifests, installer scripts | Configuration and metadata rather than handwritten color mappings; lsd colors and editor theme data are generated. Format and installation checks remain separate. |

Run `python3 -m unittest tests/manual_mappings_test.py` to check representative
Inkdrop mappings and run the existing Neovim smoke test plus palette-role
assertions in a temporary HOME/XDG profile. Neovim 0.10+ is required for the
headless portion; it is skipped if unavailable locally and required in CI.
These checks do not prove contrast or real Inkdrop/plugin rendering.

## Validation

Run the smallest relevant checks before committing:

```sh
python3 scripts/build.py --check
python3 -m unittest tests/build_test.py
python3 -m unittest tests/actions_policy_test.py
python3 -m json.tool palette/palette.json > /dev/null
python3 -m json.tool zed/themes/hadal.json > /dev/null
python3 -m json.tool vscode/themes/hadal-color-theme.json > /dev/null
```

The `vscode/` and `inkdrop/` package directories also have their own CI workflows.
Run the mirror synchronization regression tests when `scripts/sync.sh` changes:

```sh
bash tests/sync_test.sh
```

For installer or shell-script changes, run ShellCheck and the isolated installer
suite:

```sh
shellcheck install.sh scripts/sync.sh tests/install_test.sh tests/sync_test.sh
bash tests/install_test.sh
```

Installer fixtures set a temporary `HOME` and `XDG_CONFIG_HOME`; never run them
against the real home directory.

GitHub Actions references must be pinned to the full reviewed commit SHA and
include the corresponding version as a comment. Keep the root
`.github/dependabot.yml` plus the four package-local configs aligned when
adding or removing a supported dependency ecosystem.

## Bug and security reports

Use the issue forms in this repository for bugs and planned work, including bugs
that affect a standalone package mirror. Do not split implementation discussion
between the monorepo and mirror issue trackers.

Do not open public issues for suspected vulnerabilities or credential exposure.
Follow [SECURITY.md](SECURITY.md) and use private vulnerability reporting.

## Standalone mirrors

After the package change is committed in `hadal-theme`, synchronize the dedicated
repository from a clean monorepo:

1. Update the mirror's local `main` branch without making package changes in it.
2. Create a feature branch whose name identifies the source commit.
3. Run `scripts/sync.sh` from the monorepo.

For example, for VS Code:

```sh
source_sha="$(git rev-parse --short=12 HEAD)"
git -C ../hadal-vscode switch main
git -C ../hadal-vscode pull --ff-only
git -C ../hadal-vscode switch -c "sync/vscode-$source_sha"
scripts/sync.sh vscode ../hadal-vscode
```

Use the same flow for `inkdrop` at `../hadal-inkdrop`, `zed` at `../hadal-zed`
and `nvim` at `../hadal.nvim`.

`sync.sh` requires both worktrees to be clean. It refuses to run on a mirror's
`main` or other default branch, requires the feature branch to contain the current
local mirror `main`, and verifies that the mirror's current tree corresponds to
the prior source subtree history. It then creates a deterministic, fast-forward
sync commit on the current feature branch and reports the full monorepo source
commit. The script never pushes.

Push the branch with the command printed by the script, then open a pull request
to the mirror's `main` branch:

```sh
gh pr create --repo tcagriz/hadal-vscode --base main --head "sync/vscode-$source_sha"
```

Use the mirror's `gh` pull-request template. In **Source change**, link the
monorepo pull request or commit so both reviews remain connected. To update an
existing mirror PR after another source commit, keep the same feature branch,
rerun `scripts/sync.sh`, then push that branch again. Direct pushes to `main` are
not part of the sync workflow.

## Publishing

Do not commit access tokens or other credentials.

- **Versioned packages:** update the package `package.json`, `CHANGELOG.md` and
  release automation together. Merge the monorepo pull request, synchronize the
  package mirror and release only from that mirror's clean `main` branch. Version
  tags must have the exact form `vX.Y.Z`, match `package.json` and have a matching
  changelog heading. Never move, delete or force-push a release tag.
- **VS Code:** follow [`vscode/RELEASING.md`](vscode/RELEASING.md). The tag starts
  a credential-free build and immutable release-asset job, followed by the
  protected `production` approval and VS Code trusted publishing from that exact
  VSIX. A rerun compares the Marketplace VSIX SHA-256 before skipping an
  existing version; VSCE's `--skip-duplicate` closes only a concurrent-publish
  race.
- **Inkdrop:** follow [`inkdrop/RELEASING.md`](inkdrop/RELEASING.md). Run
  `npm run check:publish`, `npx generate-palette` and `npm run check:coverage`,
  then build one release tarball before the protected `production` approval.
  The publish job safely repacks that immutable tarball with a leading `./`
  package root for Inkdrop's `strip: 1` installer, uploads it headlessly, then
  retries a registry check and exits successfully only when the published file
  manifest is identical to the original release asset.

  `INKDROP_ACCESS_KEY_ID` and `INKDROP_SECRET_ACCESS_KEY` must exist only as
  `production` environment secrets in `hadal-inkdrop`. Do not store them as
  repository secrets or expose them to pull-request check jobs. After a
  suspected exposure, revoke or rotate both values with the registry first,
  remove any stale repository-level copies, replace the two environment
  secrets, review registry publication logs, and run only the credential-free
  package validation before re-enabling a guarded production deployment. Keep
  the old values out of issues, logs, commit messages and secret-management
  commands shown to other people.

  Local `ipm publish` is a recovery path for a GitHub Actions outage, not the
  normal release path. Use temporary credentials from an approved secret store,
  package from a clean checkout, run the dry-run first, and remove the temporary
  environment variables when finished.

  Normal Inkdrop publication starts only from an annotated `vX.Y.Z` tag. The
  workflow has no `workflow_dispatch` publication path.
- **Zed:** not published yet. The extension ID and registry name must be resolved
  before submitting to the Zed registry.

## Roadmap source of truth

Do not add a second long-lived TODO list here. The roadmap project and its linked
issues contain the current priorities, milestones, acceptance criteria and status.
