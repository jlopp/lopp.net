# lopp.net

Source repository for [lopp.net](https://www.lopp.net), Jameson Lopp's personal site and curated directories of educational [Bitcoin](https://www.lopp.net/bitcoin-information.html) and [Lightning Network](https://www.lopp.net/lightning-information.html) resources.

## Contributing Educational Resources (Humans & AI Agents)

Pull requests are welcome! Most contributors modify files in `/bitcoin-information/*.html` or `/lightning-information.html`.

Before opening a pull request, read:

* **[`AGENTS.md`](AGENTS.md)** — Canonical resource curation guide, acceptance rules, full page/section catalog, overlap map, and exact HTML `<li>` conventions.
* **[`CONTRIBUTING.md`](CONTRIBUTING.md)** — Quick submission checklist and local validation script (`python3 scripts/validate_resources.py`).

### Core Curation Principles

Judgement criteria for submission of new resources is ultimately Jameson's call, but in general:

* **Substantially better:** Resources highly similar to existing entries must be concretely better (more accurate, more current, more comprehensive, or serving a distinct niche).
* **No referral/affiliate schemes:** Resources built primarily as referral-revenue mechanisms will be rejected.
* **Proven reputation:** Brand-new services—especially wallets, exchanges, lending platforms, or anything holding user funds—are held indefinitely until they have proven their reputation.
* **Educational & Bitcoin-first:** Marketing landing pages, thin content, and general altcoin sites (outside explicit sections) do not qualify.

## LLM & Machine-Readable Endpoints

* [`/llms.txt`](https://www.lopp.net/llms.txt) — Concise Markdown site index for AI search engines and LLM agents.
* [`/llms-full.txt`](https://www.lopp.net/llms-full.txt) — Complete plain-Markdown corpus of all curated Bitcoin & Lightning links.
* [`/bitcoin-information/catalog.json`](https://www.lopp.net/bitcoin-information/catalog.json) — Structured JSON catalog of all resource pages, `snake_case` section IDs, and contribution metadata.
* `*.html.md` — Clean Markdown mirror alongside every resource page (e.g., `/bitcoin-information/getting-started.html.md`).

After adding or removing links, regenerate the Markdown mirrors, `llms.txt`, `catalog.json`, and `sitemap.xml` with:

```bash
python3 scripts/generate_ai_index.py
```

Install the repo pre-commit hook once per clone to run that generator and `scripts/validate_resources.py` automatically on each commit:

```bash
./scripts/install_hooks.sh
```

<img src="/images/resources.png" alt="Bitcoin Resources Overview">
