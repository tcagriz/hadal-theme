# Hadal for Inkdrop instructions

## Mirror policy

- This repository is a synchronized mirror of the `inkdrop/` directory in
  [tcagriz/hadal-theme](https://github.com/tcagriz/hadal-theme).
- Make primary source changes in `hadal-theme/inkdrop/`, sync them with
  `scripts/sync.sh inkdrop`, and submit mirror changes through a pull request.
- Never push directly to `main`.
- Bug reports and feature requests belong in the `hadal-theme` monorepo.
  Suspected vulnerabilities must use its private vulnerability report.
- `styles/palette.css` is generated from the monorepo palette. Do not
  hand-edit it; update the source palette and regenerate through the monorepo.
- Hand-written package behavior belongs in `styles/ui.css`,
  `styles/syntax.css`, `styles/preview.css`, `package.json` or the README.

## Development rules

- Preserve Inkdrop 6 compatibility unless an issue explicitly changes the
  supported version.
- Keep the package version, changelog, package files and README consistent.
- Theme the Inkdrop UI, Markdown editor and preview together; avoid changing
  one surface without checking the others.
- Reuse shared palette roles instead of adding isolated color literals.
- Never commit Inkdrop access keys or registry credentials. Credentials must
  be scoped to the protected `production` environment.
- Preserve production approval before registry publication and do not treat
  local publishing as the normal release path.
- Follow `RELEASING.md` for tag-driven package releases. Never add a manual
  publication path or republish by moving/deleting an immutable release tag.

## Validation

Run from the package root:

```sh
python3 tests/publish_workflow_test.py
npm ci
npx puppeteer browsers install chrome
npm run check:publish
npx generate-palette
npm run check:coverage
python3 -m json.tool package.json > /dev/null
npm pack --dry-run
```

Regenerate `assets/inkdrop-preview.webp` with `npm run capture-preview` when
intentional UI or preview mappings change, then review the committed image.

Before publishing, verify that the manifest version, changelog entry and
release tag agree. Review generated files after `npx generate-palette` and do
not commit unexpected output. Convert the immutable npm archive with
`scripts/release.py prepare-inkdrop` and upload the verified result through
`scripts/publish.mjs`; the archive must use a leading `./` package root so the
Inkdrop installer's `strip: 1` extraction preserves `package.json` and `styles/`.
Do not reintroduce the interactive `ipm-cli` keyring flow.
