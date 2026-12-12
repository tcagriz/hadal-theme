local previous = vim.g.hadal_loading_high_contrast
vim.g.hadal_loading_high_contrast = true
local directory = vim.fn.fnamemodify(debug.getinfo(1, "S").source:sub(2), ":h")
local ok, err = pcall(dofile, directory .. "/hadal.lua")
vim.g.hadal_loading_high_contrast = previous
if not ok then error(err) end
