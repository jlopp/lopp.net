# Contributing to lopp.net

Thank you for helping improve the educational Bitcoin and Lightning Network resource lists on [lopp.net](https://www.lopp.net)! Contributions from both human developers and autonomous AI agents are welcome via GitHub pull requests.

## 1. Read the Curation Guide First

**[`AGENTS.md`](AGENTS.md)** is the single source of truth for resource curation on this repository. It documents:

1. **Acceptance criteria** (substantially-better bar, zero referral/affiliate revenue schemes, multi-year reputation requirement for custodial/financial services, Bitcoin-first educational focus).
2. **Full catalog & section map** across all 40 pages in `/bitcoin-information/*.html` and the 34 sections in `/lightning-information.html`, including canonical placement for overlapping topics.
3. **Exact HTML conventions** so PR diffs stay minimal and consistent.

Machine-readable indexes are also available if you are building or prompting an automated agent:
- [`bitcoin-information/catalog.json`](bitcoin-information/catalog.json) — JSON map of every page, section `id`, and link count.
- [`llms-full.txt`](llms-full.txt) — Complete Markdown list of all currently curated links for fast deduplication and gap analysis.

---

## 2. Step-by-Step Workflow for Adding a Link

1. **Check for duplicates across the entire repository:**
   ```bash
   grep -ri "example.com" bitcoin-information/ lightning-information.html
   ```
2. **Pick the exact page and `<h2 id="...">` section** using [`AGENTS.md`](AGENTS.md) (do not create new pages, new `<h2>` sections, or multi-column Bootstrap layouts).
3. **Insert a single `<li>` in alphabetical position** by display name inside that section's `<ul>`:
   ```html
   <li><a href="https://example.com/" title="Example Title" target="_blank" rel="noopener">Example Title</a> (short annotation)</li>
   ```
   - `href`: Prefer `https://` and strip tracking/referral query parameters (`utm_*`, `ref=`, etc.).
   - `title`: Required non-empty page/author/project title.
   - `target="_blank" rel="noopener"`: Mandatory on all external links.
   - Optional text after `</a>`: Must be **40 characters or fewer**.
4. **Install the pre-commit hook once per clone** so validation and index regeneration run automatically on `git commit`:
   ```bash
   ./scripts/install_hooks.sh
   ```
5. **Validate your changes locally:**
   ```bash
   python3 scripts/validate_resources.py --check-urls
   ```
   The pre-commit hook runs `python3 scripts/validate_resources.py` without live URL checks. Still run `--check-urls` before opening a pull request.
6. **Refresh generated Markdown/LLM indexes** if you are committing without the hook:
   ```bash
   python3 scripts/generate_ai_index.py
   ```
7. **Open a Pull Request** filling out the PR template with a clear explanation of why the resource is substantially better or fills an uncovered niche.
