# Changelog

All notable changes to this project appear in this file.

## [Unreleased] - 2026-12-11

### Added
- Add standard-library `unittest` suite in `tests/test_scripts.py` for `links.py`, `quotes.py`, and `viz.py`.
- Detect Spanish negation words (`nunca`, `jamás`, `nada`, `nadie`, `ningún`/`ninguno`/`ninguna`, `ni`, `tampoco`, `sin`, `apenas`) dropped inside quote cuts in `scripts/quotes.py`.

### Changed
- Replace external `cdn.jsdelivr.net` dependencies (`cytoscape` and `marked`) in `scripts/viz.py` with an inline, offline-capable `<svg>` graph viewer and Markdown renderer.
- Require an empty `git status --porcelain` check (or explicit backup confirmation) and a case-folded sibling collision check in `SKILL.md` (`Restructure` Step 6) before file moves.
- Document `tests/` and updated `links.py` skip rules in `README.md` and `scripts/links.py`.

### Fixed
- Exit with non-zero status in `scripts/links.py` and `scripts/quotes.py` when `ROOT` does not exist.
- Skip `.gitignore` paths in `scripts/links.py` via `git check-ignore --stdin -z` when `git` is available.
- Skip `templates/` directories in `scripts/links.py` so placeholder links in `assets/templates/` do not fail repository checks.
- Normalize Unicode (`NFKC`) and preserve accented characters (`[\W_]+`) in `scripts/quotes.py`.
- Fall back to `file://` URIs instead of crashing with `ValueError` when `scripts/viz.py` writes output to another Windows drive.
