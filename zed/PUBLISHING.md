# Publishing Hadal Abyss to the Zed extension registry

This package is intentionally named **Hadal Abyss Theme** and uses the extension
ID `hadal-abyss-theme`. The registry already contains `hadal-theme` from another
repository, so do not submit that ID or a generic Hadal name.

## Before submission

1. Merge the `zed/` package change in `tcagriz/hadal-theme`.
2. Synchronize the package to `tcagriz/hadal-zed` and merge its mirror PR.
3. Keep the published submodule commit on `main`; do not submit a detached
   commit.
4. Run from the `zed/` package root:

   ```sh
   python3 tests/check_extension.py --package /tmp/hadal-abyss-theme.tar.gz
   python3 -m unittest tests/check_extension_test.py
   ```

5. In Zed, use **Extensions → Install Dev Extension**, select the clean
   `hadal-zed` checkout and choose **Hadal Abyss** and **Hadal Abyss High
   Contrast** in the Theme Selector. Verify the editor, UI, terminal, diagnostics
   and Markdown surfaces render without errors.
6. Read Zed's current publishing prerequisites, license requirements,
   contributing guide and AI policy. Confirm `hadal-abyss-theme` is still absent
   from the registry immediately before submission.

The existing `hadal-theme` extension overlaps by subject. The submission must
clearly explain, in your own words, what is distinct about this VS Code
Abyss-derived Hadal palette and why a separate extension is appropriate. If the
reviewers prefer contributing the work to the existing extension, stop the new
submission and follow that path instead.

## Registry submission

Use a personal fork of `zed-industries/extensions` as requested by Zed, then:

```sh
git clone https://github.com/<your-account>/extensions
cd extensions
git submodule update --init
git submodule add https://github.com/tcagriz/hadal-zed.git \
  extensions/hadal-abyss-theme
```

Add this entry to `extensions.toml`:

```toml
[hadal-abyss-theme]
submodule = "extensions/hadal-abyss-theme"
version = "0.2.0"
```

Verify that the submodule commit is reachable from the mirror's `main`, its
`extension.toml` version is still `0.2.0`, and then run:

```sh
pnpm sort-extensions
git diff --check
```

The upstream PR must add or update exactly this one extension. A human contributor
must open the PR, write its description in their own words, explain the extension,
and respond to maintainers. Do not use an autonomous agent to submit or
communicate on the Zed registry PR.

After merge, Zed packages and publishes the extension from the registered
submodule commit.
