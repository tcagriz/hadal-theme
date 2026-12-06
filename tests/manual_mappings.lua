local root = assert(vim.env.HADAL_ROOT, "HADAL_ROOT must point to neovim/")
dofile(root .. "/tests/smoke.lua")

local c = require("hadal.palette")
local function rgb(color)
  return tonumber(color:sub(2), 16)
end

local function check_highlight(name, expected)
  local actual = vim.api.nvim_get_hl(0, { name = name, link = false })
  for field, value in pairs(expected) do
    local wanted = (field == "fg" or field == "bg" or field == "sp") and rgb(value) or value
    assert(actual[field] == wanted, ("%s.%s: expected %s, got %s"):format(
      name, field, tostring(wanted), tostring(actual[field])
    ))
  end
end

local groups = {
  Normal = { fg = c.fg, bg = c.bg },
  NormalFloat = { fg = c.fg, bg = c.float },
  Visual = { bg = c.sel },
  PmenuSel = { bg = c.active },
  Comment = { fg = c.comment, italic = true },
  String = { fg = c.string },
  Keyword = { fg = c.keyword },
  ["@function"] = { fg = c.func },
  ["@keyword"] = { fg = c.keyword },
  DiagnosticError = { fg = c.err },
  DiagnosticWarn = { fg = c.warn },
  DiagnosticInfo = { fg = c.info },
  DiagnosticHint = { fg = c.hint },
  DiagnosticUnderlineError = { sp = c.err, undercurl = true },
  DiagnosticVirtualTextError = { fg = c.err, bg = c.error_bg },
  DiagnosticVirtualTextWarn = { fg = c.warn, bg = c.warn_bg },
  DiagnosticVirtualTextInfo = { fg = c.info, bg = c.info_bg },
  DiagnosticVirtualTextHint = { fg = c.hint, bg = c.hint_bg },
  DiffAdd = { bg = c.diff_add },
  DiffChange = { bg = c.diff_change },
  DiffDelete = { fg = c.err, bg = c.diff_delete },
  DiffText = { bg = c.diff_text },
  NvimTreeGitDirtyIcon = { fg = c.change },
  TelescopeSelection = { fg = c.fg, bg = c.active },
  RenderMarkdownCode = { bg = c.line },
  SnacksNotifierBorderError = { fg = c.err, bg = c.float },
}
for name, expected in pairs(groups) do
  check_highlight(name, expected)
end

for index, color in ipairs(c.ansi) do
  assert(vim.g["terminal_color_" .. (index - 1)] == color, "terminal color mismatch")
end

local highlights = require("hadal.bufferline")
local states = {
  error = c.err, warning = c.warn, info = c.info, hint = c.hint,
}
for severity, color in pairs(states) do
  for _, suffix in ipairs({ "", "_visible", "_selected", "_diagnostic",
                           "_diagnostic_visible", "_diagnostic_selected" }) do
    local name = severity .. suffix
    local highlight = assert(highlights[name], "missing bufferline highlight " .. name)
    local selected = suffix:match("_selected$") ~= nil
    assert(highlight.fg == color, name .. " foreground mismatch")
    assert(highlight.bg == (selected and c.bg or c.line), name .. " background mismatch")
    if selected then assert(highlight.bold == true, name .. " must be bold") end
  end
end
assert(highlights.buffer_selected.fg == c.fg and highlights.buffer_selected.bg == c.bg)
assert(highlights.indicator_selected.fg == c.param)

assert(package.loaded["bufferline"] == nil, "bufferline plugin must not be required")
local spec = dofile(root .. "/lazy.lua")[1]
local options = { highlights = { custom = { fg = c.cursor } }, numbers = "ordinal" }
spec.opts(nil, options)
assert(options.highlights.custom.fg == c.cursor, "custom highlights must be preserved")
assert(options.highlights.buffer_selected.fg == c.fg, "Hadal highlights must be merged")
assert(options.numbers == "ordinal", "unrelated bufferline options must be preserved")
assert(package.loaded["bufferline"] == nil, "bufferline plugin must remain optional")

print("Hadal hand-maintained mapping checks passed")
