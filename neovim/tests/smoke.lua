local root = assert(vim.env.HADAL_ROOT, "HADAL_ROOT must point to neovim/")
vim.opt.runtimepath:append(root)

vim.cmd.colorscheme("hadal")

assert(vim.g.colors_name == "hadal", "colors_name must be hadal")
assert(vim.o.termguicolors, "termguicolors must be enabled")

local normal = vim.api.nvim_get_hl(0, { name = "Normal" })
assert(normal.bg ~= nil, "Normal must define a background")
assert(normal.fg ~= nil, "Normal must define a foreground")

local groups = {
  "NormalFloat",
  "CursorLine",
  "LineNr",
  "Visual",
  "Pmenu",
  "PmenuSel",
  "String",
  "Keyword",
  "Function",
  "Type",
  "@function",
  "@keyword",
  "@type",
  "DiagnosticError",
  "DiagnosticWarn",
  "DiagnosticInfo",
  "DiagnosticHint",
  "DiffAdd",
  "DiffChange",
  "DiffDelete",
  "LspReferenceText",
  "LspInlayHint",
}

for _, name in ipairs(groups) do
  local highlight = vim.api.nvim_get_hl(0, { name = name, link = false })
  assert(
    next(highlight) ~= nil,
    ("required highlight group is empty: %s"):format(name)
  )
end

for index = 0, 15 do
  assert(
    vim.g["terminal_color_" .. index] ~= nil,
    ("terminal_color_%d must be defined"):format(index)
  )
end

local spec = dofile(root .. "/lazy.lua")
assert(type(spec) == "table" and #spec == 1, "lazy.lua must return one spec")
local plugin = spec[1]
assert(plugin[1] == "akinsho/bufferline.nvim", "unexpected lazy plugin")
assert(plugin.optional == true, "bufferline spec must remain optional")
assert(type(plugin.opts) == "function", "bufferline spec must expose opts")

local bufferline_opts = {}
plugin.opts(nil, bufferline_opts)
assert(bufferline_opts.highlights ~= nil, "bufferline highlights must be generated")
assert(
  bufferline_opts.highlights.buffer_selected ~= nil,
  "buffer_selected highlight is missing"
)

local direct = require("hadal.bufferline")
assert(type(direct) == "table", "direct bufferline config must be a table")
assert(direct.buffer_selected ~= nil, "direct buffer_selected highlight is missing")

vim.cmd.colorscheme("hadal-high-contrast")
assert(vim.g.colors_name == "hadal-high-contrast", "high contrast colors_name is missing")
local high = require("hadal.palette_high_contrast")
assert(vim.api.nvim_get_hl(0, { name = "Normal" }).fg == tonumber(high.fg:sub(2), 16))
assert(vim.api.nvim_get_hl(0, { name = "Comment" }).fg == tonumber(high.comment:sub(2), 16))
assert(require("hadal.bufferline").buffer_selected.fg == high.fg)
vim.cmd.colorscheme("hadal")
assert(vim.g.colors_name == "hadal", "base colors_name was not restored")
assert(require("hadal.bufferline").buffer_selected.fg == require("hadal.palette").fg)

print("Hadal Neovim smoke test passed")
