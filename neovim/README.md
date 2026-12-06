# hadal.nvim

Hadal is a deep blue dark colorscheme for Neovim. It covers the UI, Treesitter,
LSP, diagnostics, diff, terminal colors and popular plugin groups.

## Discover

[View Hadal on Dotfyle](https://dotfyle.com/plugins/tcagriz/hadal.nvim) for
installation examples and Neovim plugin metadata.

## Requirements

- Neovim 0.10 or newer
- A true-color terminal is recommended

CI verifies Neovim 0.10.4 and a pinned stable release from clean checkouts.
Downloaded CI archives are verified against reviewed SHA-256 digests before
execution.

## Install with lazy.nvim

```lua
{
  "tcagriz/hadal.nvim",
  lazy = false,
  priority = 1000,
  config = function()
    vim.cmd.colorscheme("hadal")
  end,
}
```

Restart Neovim or run `:Lazy sync`, then the colorscheme will load automatically.
For the optional variant, use `vim.cmd.colorscheme("hadal-high-contrast")` instead.
Switching colorschemes invalidates the Hadal bufferline palette cache; restart or
reapply bufferline's highlights to update an already running bufferline.

## Development checks

The clean-clone smoke test verifies the colorscheme, core highlight groups and
optional lazy.nvim bufferline integration without installing plugins:

```sh
HADAL_ROOT="$PWD" nvim --headless -u NONE \
  -c 'luafile tests/smoke.lua' \
  -c 'qa'
```

## Other installation methods

Place this repository on Neovim's `runtimepath`, then run:

```vim
:colorscheme hadal
```

From the Hadal monorepo, you can alternatively run `./install.sh neovim`.

## bufferline.nvim

With lazy.nvim, Hadal highlights are merged into an existing
`akinsho/bufferline.nvim` spec automatically. The integration is optional and
does not install bufferline.nvim.

Without lazy.nvim:

```lua
require("bufferline").setup({
  highlights = require("hadal.bufferline"),
})
```

## Supported integrations

The colorscheme includes groups for rainbow-delimiters, indent-blankline,
nvim-tree, telescope, render-markdown, todo-comments, snacks and bufferline.

## Support and source

Ask installation and usage questions in
[Hadal Discussions](https://github.com/tcagriz/hadal-theme/discussions). Report
reproducible Neovim-specific bugs through the
[Hadal issue chooser](https://github.com/tcagriz/hadal-theme/issues/new/choose).
Source changes are made in the
[Hadal Theme Suite](https://github.com/tcagriz/hadal-theme) monorepo and mirrored
here. Suspected vulnerabilities must use the monorepo's
[private security report form](https://github.com/tcagriz/hadal-theme/security/advisories/new).

## License

MIT. The base colors come from the Abyss theme in
[microsoft/vscode](https://github.com/microsoft/vscode); see the
[license notice](LICENSE).
