# SEO recommendations: static_website_builder (generator for notes.aquiles.me)

*Generator-side half of the notes.aquiles.me plan. The site-level plan (hosting, templates, manual steps) is in [`../notes.aquiles.me/SEO_RECOMMENDATIONS.md`](../notes.aquiles.me/SEO_RECOMMENDATIONS.md). Evidence: [`../seo-reports/notes.md`](../seo-reports/notes.md).*

> The builder must never rewrite note source files. Every clean-up below happens at render time.

## High priority

- [x] **Deduplicate the sitemap.** *Done: `util.sitemap_notes` lists each note once, drops literature notes (`@…`, `/lit_note/`) and notes with under 500 characters of text (5,433 → 1,045 entries).*
  - **Problem:** `Note.notes` stores each note under both its URL and its lowercased file path (`note.py:247-248`), and `sitemap.xml` loops over `notes.items()`. The result is 5,307 entries for 2,734 URLs, which is probably the source of the 11 GSC warnings.
  - **Fix:** iterate over unique notes (`{n.url: n for n in notes.values()}`) and skip keys that are file paths (`__main__.py:214`). *S, M–H.*
- [ ] **Thin and auto-generated pages:** add a `note.indexable` flag that is false for:
  - `/lit_note/@key/` pages;
  - literature notes with a body under ~80 words, or still containing `{{title}}`;
  - `404`, `Untitled`, `/templates/`, `/images/`;
  - notes with frontmatter `publish: false` or `noindex: true` (e.g. the LinkedIn drafts).
  
  Leave non-indexable pages out of the sitemap and expose the flag to templates for `noindex,follow`. Decide whether `publish: false` skips the build entirely. *M, H.*
- [ ] **Strip `<!-- START_TEMPLATE -->…<!-- END_TEMPLATE -->` blocks at render time** in `note.py` `parse_file`. Today a literal `# {{title}}` shows on 1,268 pages. *S, M.*
- [ ] **Real `lastmod`:** `update_git_information` falls back to `date.today()` when git info is missing (`note.py:258-270`), and auto-generated pages always get "now". Use the git date or omit `lastmod`; never "today". *S, M.*

## Medium priority

- [ ] **Generate a `_redirects` file** (Cloudflare Workers static assets format):
  - `/lit_note/@x/` → `/literature/@x/` (161 pairs);
  - root ↔ `/essays/` duplicates → the URL Aquiles picks;
  - uppercase, space and accented folder paths → lowercase underscore URLs. `path_to_url` only lowercases the file stem (`util.py:21`).
  - Force a trailing slash. *M, M.*
- [ ] **Description fallback:** when `meta.description` is missing, generate one from the first paragraph (~155 characters) and expose it to templates. *S, M.*
- [ ] **Literature page titles:** "Notes on {title} ({authors}, {year})" from frontmatter, so the page isn't a duplicate of the publisher's title in search results. *S, L–M.*
- [ ] **Topic hub pages:** give the 10–15 strongest tags a real index page that lists notes with their descriptions, include them in the sitemap, and link them from the homepage. This rebuilds the internal links to formerly ranking notes. *M, M–H.*
- [ ] **Private-note stubs:** check that wikilinks from public notes to `_private` notes don't create public stub pages (`create_from_url`) that leak their titles. *S, L.*

## AI crawlability (D4: allow all AI bots)

- [ ] **`llms.txt`:**
  - Start with a site summary and the author (link to `https://www.aquiles.me/`).
  - Then sections (Essays, Tech notes, Entrepreneurship/Scipreneurs, Science) listing the best 100–200 notes, ranked by the network priority already computed in `__main__.py:198-212`.
  - Exclude literature stubs.
  - Add `llms-full.txt` with the curated notes' markdown. *M, M.*
- [ ] **Markdown endpoints:**
  - Write `/<slug>/index.md` next to each `index.html`.
  - Content: the source markdown with wikilinks resolved to absolute URLs, frontmatter (title, url, updated, tags), and `_private` links stripped.
  - Templates add `<link rel="alternate" type="text/markdown">`. *M, L–M.*
- [ ] **robots.txt:** keep allow-all with the `Sitemap:` line. Never disallow AI bots.

## Build hygiene

- [ ] The Cloudflare Workers build installs the generator from GitHub HEAD. Pin it to a tag in `../notes.aquiles.me/requirements.txt`. Make `requires-python` in `pyproject.toml` (now `>=3.9`, but networkx and numpy need ≥3.11) match the Python version the build uses. *S, L.*
