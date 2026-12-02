# Agent & Workflow Instructions: static_website_builder

## Project Architecture & Directory Layout
- **`static_website_builder`**: Public codebase for the static site generator engine (`aqui_brain_dump` Python package).
- **`aquiles.me`** (Sibling directory: `../aquiles.me`): Contains the actual digital garden content files (`content/`), HTML templates (`templates/`), static assets (`static/`), and compiled site output (`output/`).

## Virtual Environment & Tooling
- Python virtual environment is managed using **`uv`**.
- Dependencies and scripts should be executed using `uv run` (e.g., `uv run brain_dump`, `uv run python -m ...`, `uv run pytest`).

## Execution & Garden Building
- To compile the digital garden (`aquiles.me`):
  - Working directory: `/Users/aquiles/Documents/Web/aquiles.me`
  - Command: `uv run --project ../static_website_builder brain_dump` (or `uv run brain_dump` if editable install is active in `aquiles.me`).
- Main entry points defined in `pyproject.toml`:
  - `brain_dump`: `aqui_brain_dump.__main__:main`
  - `garden_tools`: `aqui_brain_dump.garden_tools:main`

## Autonomous & Interaction Rules
1. **Separation of Concerns**: Do not store garden content files inside `static_website_builder`. Code belongs here; content belongs in `../aquiles.me`.
2. **Environment**: Always use `uv` for python commands in this project.
3. **Verification**: When editing engine logic, verify changes by compiling the garden in `../aquiles.me` using `uv run` and testing/inspecting the resulting HTML/XML output.
4. **Session Startup Directive**: At the start of any new coding session or before making changes, ask the user if they want to pull the latest changes from git (`git pull`).

## Owner Decisions (2026-12-02; full log in `../DECISIONS.md`)
- **The builder must never rewrite note source files.** Anything that cleans up output (stripping template blocks, `noindex`, redirects, sitemap filtering) happens at render time, never by editing `../notes.aquiles.me/content`.
- **D4: AI crawlers allowed.** Generated robots.txt and llms.txt must not disallow AI search or training bots.
- **D1/D6** (no links out to Venturi Labs or Solbion; LinkedIn is the only social profile) apply to the templates in `../notes.aquiles.me`.
