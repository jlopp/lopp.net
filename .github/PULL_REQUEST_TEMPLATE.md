## Summary

<!-- Briefly describe the resource(s) added, updated, or removed. -->

- **Target file & section ID:** `bitcoin-information/<page>.html#<section_id>` (or `lightning-information.html#<section_id>`)
- **Resource URL:** 
- **Why it belongs (substantially-better / niche rationale):** 

## Curation Checklist (`AGENTS.md`)

- [ ] Read [`AGENTS.md`](../AGENTS.md) and verified this is the most specific matching page and section (and checked the overlap map, e.g., Developer Grants go on both `careers.html` and `charity.html`).
- [ ] Checked for duplicates across `bitcoin-information/` and `lightning-information.html` (`grep -ri "domain.com" bitcoin-information/ lightning-information.html`).
- [ ] Confirmed the resource is **educational**, **Bitcoin-first** (or Lightning-specific), has **no referral/affiliate revenue model**, and—if custodial or handling user funds—has an **established multi-year reputation**.
- [ ] Formatted the `<li>` alphabetically with `title="..."`, `target="_blank" rel="noopener"`, HTTPS URL (no `utm_*` / `ref=` params), and post-link description `<= 40` characters.
- [ ] Ran `python3 scripts/validate_resources.py --check-urls` with zero errors.
