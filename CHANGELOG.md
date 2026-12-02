# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Completion after `.` and `->` offers the members of the variable's struct or union: `opt.` in `opts opt = default_options();`, `p->`, chains like `w.o[0].in.`, through typedefs, for local variables, parameters and globals. Hover and go to definition work on members too. Basilisk's `vector`, `tensor` and `coord` get their members from `common.h`; names whose type can't be found still get `x`, `y`, `z`.
- Scalars (`f.`, `u.x.`) get their attributes: those of `common.h` (`name`, `v`, `boundary`…) and those of the `attribute { }` blocks in the file and the headers it includes, such as `inverse` from `vof.h` or `sigma` from `tension.h`.

### Fixed
- Member completion offered `x`, `y`, `z` for every local variable, and nothing for global struct variables.
- Completion, hover and go to definition know every variable of a declaration (`unsigned int NGS, NSS;`) and of each declaration on a line (`double TS0 = 300.; double TG0 = 300.;`), not only the first; each gets its own signature.
- Functions whose name is indented under the return type (`int\n  name (...);`, as in OpenSMOKE's headers) are found.

## [0.2.0] - 2026-11-25

### Added
- The language server uses the `-I`, `-D`, `-U`, `-grid=` and `-disable-dimensions` flags from `CFLAGS` in the case's `Makefile`, so headers from a sandbox or other include directories are found without a `.basilisk-lsp.json`. Flags inside `ifdef`/`ifeq` blocks, or that can't be expanded, are left out and shown by `--config`. New setting `useMakefile` (default `true`) turns this off.

## [0.1.0] - 2026-11-24

First version.

### Language server (`bin/basilisk-lsp`)
- Diagnostics from `qcc -fsyntax-only`, on the unsaved buffer, while typing (`onChange`, default), on save, or off.
  - Errors gcc reports inside code expanded from `foreach` bodies are moved back to the user's line.
  - Errors without a location (e.g. `cannot parse input`) are shown on the first line.
  - A failing qcc is never reported as a clean file.
- Headers are checked in context, through a `.c` file that includes them; on their own, through a wrapper; or, when neither is possible, with a single explanatory note.
- Completion (Basilisk keywords and snippets, symbols from the included headers, `#include` paths, `.x`/`.y`/`.z`), hover with the literate `/** */` documentation, go to definition, document symbols.
- Per-project settings in `.basilisk-lsp.json`, read by every editor and by `--lint`.
- Basilisk found from the project file, `$BASILISK`, `qcc` on `PATH`, or common locations; `--config FILE` shows the settings in effect.
- Python 3.8+, standard library only.

### Editors
- **vim/neovim:** the repository is a plugin.
  - Content-based detection of Basilisk `.c`/`.h` files, syntax with highlighted literate comments, and `:make` via qcc.
  - The language server is enabled automatically in neovim ≥ 0.11, vim-lsp and ALE.
- **Emacs ≥ 29:** `basilisk-editor.el`, with `basilisk-c-mode`, content-based detection, eglot (default) or lsp-mode, and `M-x compile`.
- **VS Code (also VSCodium and Cursor):** extension with highlighting, detection, and the language server.
- **nano:** syntax, and the linter (`^T ^Y`).
- **Helix, Sublime Text, Kate, coc.nvim:** configuration files in `editors/` (untested in those editors).

### Project
- `spec/language.json` is the single source of keywords, file detection and built-in documentation, generated into every editor's files by `tools/generate.py`.
- Test suite, with CI on Python 3.8/3.13, Linux and macOS, neovim 0.11/stable, and the official VS Code packager. Release workflow for `v*` tags.

[Unreleased]: https://github.com/Riccaraccio/basilisk-editor/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Riccaraccio/basilisk-editor/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Riccaraccio/basilisk-editor/releases/tag/v0.1.0
