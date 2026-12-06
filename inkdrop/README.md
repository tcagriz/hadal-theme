# Hadal for Inkdrop

Hadal is a dark theme for Inkdrop 6. It themes the app UI, Markdown editor and
preview as one package.

The package follows Inkdrop's unified-theme cascade layers and covers dark tags,
note status, task progress, acrylic surfaces, syntax highlighting, Markdown
preview and Mermaid diagrams with one shared Hadal palette.

![Hadal for Inkdrop showing notebook and Mermaid palette coverage](assets/inkdrop-preview.webp)

## Install

Search for **Hadal** in Inkdrop's Plugins view, or install it with the Inkdrop
Plugin Manager:

```sh
npm install -g @inkdropapp/ipm-cli
ipm install hadal
```

Open **Preferences > Themes** and select **Hadal**. Reload Inkdrop if the theme
does not appear immediately.

## Requirements

- Inkdrop 6
- `ipm` only if installing from the command line

## Update and uninstall

```sh
ipm update hadal
ipm uninstall hadal
```

## Development preview

The visual fixture covers notebook labels, dark tags, task progress, editor
syntax, acrylic surfaces and Event Modeling, Wardley and Cynefin Mermaid
diagrams from the current Inkdrop CSS palette:

```sh
npm ci
npx puppeteer browsers install chrome
npx generate-palette
npm run check:coverage
npm run capture-preview
```

`capture-preview` regenerates `assets/inkdrop-preview.webp` from
`fixtures/palette-coverage.html` without external services. Review and commit the
image only when an intended Inkdrop visual change affects it.

## Support and source

Ask installation and usage questions in
[Hadal Discussions](https://github.com/tcagriz/hadal-theme/discussions). Report
reproducible Inkdrop-specific bugs through the
[Hadal issue chooser](https://github.com/tcagriz/hadal-theme/issues/new/choose).
Source changes are made in the
[Hadal Theme Suite](https://github.com/tcagriz/hadal-theme) monorepo and mirrored
here. Suspected vulnerabilities must use the monorepo's
[private security report form](https://github.com/tcagriz/hadal-theme/security/advisories/new).

## License

MIT. The base colors come from the Abyss theme in
[microsoft/vscode](https://github.com/microsoft/vscode); see the
[license notice](LICENSE).
