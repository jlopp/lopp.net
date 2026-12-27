#!/usr/bin/env python3
"""
Generate AI search & agent-discovery artifacts for lopp.net:
  1. Enhances HTML pages idempotently with:
     - <link rel="canonical"> & fixed og:url metadata
     - <link rel="alternate" type="text/markdown"> for Markdown mirrors / llms.txt
     - Rich schema.org JSON-LD (@graph with Person, CollectionPage, ItemList, BreadcrumbList, Article)
     - Direct "suggest changes on GitHub" + curation guide links on all 39 Bitcoin leaf resource pages
  2. Generates clean Markdown mirrors (*.html.md) for all resource pages
  3. Generates /llms.txt (concise index) and /llms-full.txt (complete curated resource corpus)
  4. Generates /bitcoin-information/catalog.json (machine-readable page/section/GitHub schema for bots)
  5. Generates /sitemap.xml with canonical URLs, missing pages, all 353+ transcripts, PDFs, and git <lastmod> dates
"""

from __future__ import annotations

import glob
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote, urljoin

import bs4

SITE_ORIGIN = "https://www.lopp.net"
GITHUB_REPO = "https://github.com/jlopp/lopp.net"
GITHUB_BLOB_BASE = f"{GITHUB_REPO}/blob/master"
AGENTS_MD_URL = f"{GITHUB_BLOB_BASE}/AGENTS.md"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"

ROOT = Path(__file__).resolve().parent.parent

PERSON_ENTITY = {
    "@type": "Person",
    "@id": f"{SITE_ORIGIN}/#jameson-lopp",
    "name": "Jameson Lopp",
    "url": f"{SITE_ORIGIN}/",
    "image": f"{SITE_ORIGIN}/images/avatar.jpg",
    "jobTitle": "Co-founder & Chief Security Officer",
    "worksFor": {
        "@type": "Organization",
        "name": "Casa",
        "url": "https://casa.io/",
    },
    "sameAs": [
        "https://x.com/lopp",
        "https://github.com/jlopp",
        "https://blog.lopp.net/",
        "https://keybase.io/lopp",
        "https://www.reddit.com/user/statoshi/",
        "https://nostr.directory/p/lopp",
    ],
}

AUTHOR_REF = {
    "@type": "Person",
    "@id": f"{SITE_ORIGIN}/#jameson-lopp",
    "name": "Jameson Lopp",
    "url": f"{SITE_ORIGIN}/",
}


def get_git_lastmod_map() -> dict[str, str]:
    """Build a map of repo-relative file path -> YYYY-MM-DD last commit date in one git pass."""
    lastmod: dict[str, str] = {}
    try:
        out = subprocess.check_output(
            ["git", "log", "--format=__COMMIT__%cs", "--name-only"],
            cwd=ROOT,
            text=True,
        )
        current_date = None
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("__COMMIT__"):
                current_date = line.removeprefix("__COMMIT__")
            elif current_date and line not in lastmod:
                lastmod[line] = current_date
    except Exception:
        pass
    return lastmod


def canonical_url_for(rel_path: str) -> str:
    if rel_path == "index.html":
        return f"{SITE_ORIGIN}/"
    return f"{SITE_ORIGIN}/{rel_path}"


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_resource_sections(soup: bs4.BeautifulSoup, page_rel_path: str) -> list[dict]:
    """Extract <h2> sections and their <ul><li> items from a resource list page."""
    sections = []
    base_url = canonical_url_for(page_rel_path)

    for h2 in soup.find_all("h2"):
        sec_id = h2.get("id")
        if not sec_id:
            continue
        ul = h2.find_next_sibling("ul")
        if not ul:
            continue

        heading_text = clean_ws(h2.get_text()).rstrip(":").rstrip("➥").strip()
        items = []
        for li in ul.find_all("li", recursive=False):
            a = li.find("a")
            if not a or not a.get("href"):
                continue
            href = a["href"].strip()
            resolved_url = urljoin(base_url, href)
            link_text = clean_ws(a.get_text())
            title_attr = clean_ws(a.get("title", ""))

            # Compute annotation text outside the <a> element
            li_clone = bs4.BeautifulSoup(str(li), "html.parser").find("li")
            if li_clone:
                first_a = li_clone.find("a")
                if first_a:
                    first_a.decompose()
                annotation = clean_ws(li_clone.get_text())
            else:
                annotation = ""

            items.append(
                {
                    "name": link_text,
                    "url": resolved_url,
                    "raw_href": href,
                    "title": title_attr,
                    "annotation": annotation,
                    "is_external": href.startswith("http://") or href.startswith("https://"),
                }
            )

        sections.append(
            {
                "id": sec_id,
                "heading": heading_text,
                "item_count": len(items),
                "items": items,
            }
        )
    return sections


def extract_hub_categories(soup: bs4.BeautifulSoup) -> list[dict]:
    """Extract categories and descriptions from bitcoin-information.html hub page."""
    categories = []
    for h2 in soup.find_all("h2"):
        a = h2.find("a")
        if not a or not a.get("href"):
            continue
        p = h2.find_next_sibling("p")
        title = clean_ws(a.get_text()).replace("➥", "").replace("➣", "").replace("\u27a3", "").strip()
        desc = clean_ws(p.get_text()) if p else ""
        href = a["href"].strip()
        categories.append(
            {
                "id": h2.get("id", ""),
                "title": title,
                "rel_path": href,
                "url": f"{SITE_ORIGIN}/{href}",
                "md_url": f"{SITE_ORIGIN}/{href}.md",
                "description": desc,
            }
        )
    return categories


def build_json_ld(
    rel_path: str,
    title: str,
    description: str,
    lastmod: str | None,
    sections: list[dict] | None = None,
) -> dict:
    url = canonical_url_for(rel_path)

    if rel_path == "index.html":
        graph = [
            PERSON_ENTITY,
            {
                "@type": "WebSite",
                "@id": f"{SITE_ORIGIN}/#website",
                "name": "Jameson Lopp",
                "url": f"{SITE_ORIGIN}/",
                "description": description,
                "publisher": {"@id": f"{SITE_ORIGIN}/#jameson-lopp"},
                "inLanguage": "en",
                "license": LICENSE_URL,
            },
            {
                "@type": "ProfilePage",
                "@id": f"{url}#webpage",
                "url": url,
                "name": title,
                "description": description,
                "mainEntity": {"@id": f"{SITE_ORIGIN}/#jameson-lopp"},
                "isPartOf": {"@id": f"{SITE_ORIGIN}/#website"},
            },
        ]
        if lastmod:
            graph[2]["dateModified"] = lastmod
        return {"@context": "https://schema.org", "@graph": graph}

    is_btc_leaf = rel_path.startswith("bitcoin-information/") and rel_path != "bitcoin-information/bitcoin-explained.html"
    is_resource_list = is_btc_leaf or rel_path == "lightning-information.html"

    # Breadcrumbs
    if rel_path.startswith("bitcoin-information/"):
        breadcrumbs = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Jameson Lopp",
                    "item": f"{SITE_ORIGIN}/",
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "Bitcoin Information & Educational Resources",
                    "item": f"{SITE_ORIGIN}/bitcoin-information.html",
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": title,
                    "item": url,
                },
            ],
        }
    else:
        breadcrumbs = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Jameson Lopp",
                    "item": f"{SITE_ORIGIN}/",
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": title,
                    "item": url,
                },
            ],
        }

    if rel_path == "bitcoin-information/bitcoin-explained.html":
        article_node = {
            "@type": "Article",
            "@id": f"{url}#article",
            "headline": title,
            "description": description,
            "url": url,
            "author": AUTHOR_REF,
            "publisher": AUTHOR_REF,
            "inLanguage": "en",
            "isAccessibleForFree": True,
            "license": LICENSE_URL,
        }
        if lastmod:
            article_node["dateModified"] = lastmod
        return {"@context": "https://schema.org", "@graph": [article_node, breadcrumbs]}

    if is_resource_list and sections is not None:
        total_items = sum(sec["item_count"] for sec in sections)
        section_lists = []
        for idx, sec in enumerate(sections, start=1):
            section_lists.append(
                {
                    "@type": "ListItem",
                    "position": idx,
                    "item": {
                        "@type": "ItemList",
                        "name": sec["heading"],
                        "url": f"{url}#{sec['id']}",
                        "numberOfItems": sec["item_count"],
                    },
                }
            )
        collection_node = {
            "@type": "CollectionPage",
            "@id": f"{url}#collection",
            "name": title,
            "description": description,
            "url": url,
            "author": AUTHOR_REF,
            "inLanguage": "en",
            "isAccessibleForFree": True,
            "license": LICENSE_URL,
            "discussionUrl": f"{GITHUB_BLOB_BASE}/{rel_path}",
            "mainEntity": {
                "@type": "ItemList",
                "name": f"{title} Sections",
                "numberOfItems": len(sections),
                "description": f"Curated directory containing {total_items} vetted educational links across {len(sections)} sections. Open-source contributions welcome via GitHub ({AGENTS_MD_URL}).",
                "itemListElement": section_lists,
            },
        }
        if lastmod:
            collection_node["dateModified"] = lastmod
        return {"@context": "https://schema.org", "@graph": [collection_node, breadcrumbs]}

    if rel_path == "bitcoin-information.html":
        page_node = {
            "@type": "CollectionPage",
            "@id": f"{url}#collection",
            "name": title,
            "description": description,
            "url": url,
            "author": AUTHOR_REF,
            "inLanguage": "en",
            "isAccessibleForFree": True,
            "license": LICENSE_URL,
            "discussionUrl": f"{GITHUB_REPO}/tree/master/bitcoin-information",
        }
        if lastmod:
            page_node["dateModified"] = lastmod
        return {"@context": "https://schema.org", "@graph": [page_node, breadcrumbs]}

    page_node = {
        "@type": "CollectionPage" if rel_path in {"articles.html", "presentations.html", "interviews.html", "projects.html"} else "WebPage",
        "@id": f"{url}#webpage",
        "name": title,
        "description": description,
        "url": url,
        "author": AUTHOR_REF,
        "inLanguage": "en",
        "license": LICENSE_URL,
    }
    if lastmod:
        page_node["dateModified"] = lastmod
    return {"@context": "https://schema.org", "@graph": [page_node, breadcrumbs]}


def update_html_page(rel_path: str, lastmod: str | None, sections: list[dict] | None) -> bool:
    """Idempotently update head metadata, JSON-LD, and GitHub contribution links on an HTML/PHP page."""
    file_path = ROOT / rel_path
    original = file_path.read_text(encoding="utf-8")
    text = original

    soup = bs4.BeautifulSoup(text, "html.parser")
    title_tag = soup.find("title")
    title = clean_ws(title_tag.get_text()) if title_tag else "Jameson Lopp"
    desc_tag = soup.find("meta", attrs={"name": "description"})
    description = clean_ws(desc_tag["content"]) if desc_tag and desc_tag.get("content") else title

    canon_url = canonical_url_for(rel_path)

    is_btc_leaf = rel_path.startswith("bitcoin-information/") and rel_path != "bitcoin-information/bitcoin-explained.html"
    has_md_mirror = is_btc_leaf or rel_path in {"bitcoin-information.html", "lightning-information.html"}

    # 1. Fix inaccurate og:url values (e.g. projects.html -> /, art-music.html -> books.html)
    text = re.sub(
        r'(<meta\s+property="og:url"\s+content=")[^"]*(")',
        rf"\g<1>{canon_url}\2",
        text,
        count=1,
    )

    # 2. Remove any previously injected canonical / alternate markdown / llms-help links so runs are idempotent
    text = re.sub(r'[ \t]*<link rel="canonical"[^>]*>\n?', "", text)
    text = re.sub(r'[ \t]*<link rel="alternate" type="text/markdown"[^>]*>\n?', "", text)

    discovery_links = [f'  <link rel="canonical" href="{canon_url}">']
    if has_md_mirror:
        discovery_links.append(
            f'  <link rel="alternate" type="text/markdown" href="{SITE_ORIGIN}/{rel_path}.md" title="{title} (Markdown)">'
        )
    discovery_links.append(
        f'  <link rel="alternate" type="text/markdown" href="{SITE_ORIGIN}/llms.txt" title="LLM Site Index (llms.txt)">'
    )
    discovery_block = "\n".join(discovery_links) + "\n"

    # Insert discovery links right before <link rel="shortcut icon"...> or before </head>
    shortcut_re = re.compile(r'[ \t]*<link rel="shortcut icon"')
    if shortcut_re.search(text):
        text = shortcut_re.sub(lambda m: discovery_block + '  <link rel="shortcut icon"', text, count=1)
    elif "</head>" in text:
        text = text.replace("</head>", discovery_block + "</head>", 1)

    # 3. Replace or insert application/ld+json block
    ld_obj = build_json_ld(rel_path, title, description, lastmod, sections)
    ld_json_str = json.dumps(ld_obj, indent=2, ensure_ascii=False)
    indented_ld = "\n".join("  " + line for line in ld_json_str.splitlines())
    ld_script_block = f'  <script type="application/ld+json">\n{indented_ld}\n  </script>'

    ld_pattern = re.compile(r'[ \t]*<script\s+type\s*=\s*"application/ld\+json">[\s\S]*?</script>', re.MULTILINE)
    if ld_pattern.search(text):
        text = ld_pattern.sub(lambda _: ld_script_block, text, count=1)
    elif "</head>" in text:
        text = text.replace("</head>", f"{ld_script_block}\n</head>", 1)

    # 4. Add explicit open-source GitHub edit + curation guide callout on all 39 Bitcoin leaf resource pages
    #    and enrich hub / lightning callout with curation guide link so bots immediately find AGENTS.md
    if is_btc_leaf:
        gh_callout = (
            f'          <p class="open-source-notice">Note that this list is open source; please '
            f'<a href="{GITHUB_BLOB_BASE}/{rel_path}" target="_blank" rel="noopener">suggest changes on GitHub</a> '
            f'following the <a href="{AGENTS_MD_URL}" target="_blank" rel="noopener">curation guidelines</a>!</p>\n'
        )
        # Strip prior injected callout if re-running
        text = re.sub(r'[ \t]*<p class="open-source-notice">.*?</p>\n?', "", text)

        hero_pattern = re.compile(
            r'(<section id="main-background-section"[\s\S]*?)([ \t]*<br>\s*</div>\s*</div>\s*</div>\s*</section>)'
        )
        if hero_pattern.search(text):
            text = hero_pattern.sub(rf"\1{gh_callout}\2", text, count=1)

    elif rel_path == "bitcoin-information.html":
        old_hub_p = (
            '<p>Note that this list is open source; please '
            '<a href="https://github.com/jlopp/lopp.net/tree/master/bitcoin-information">suggest changes on Github</a>!<br><br></p>'
        )
        new_hub_p = (
            '<p>Note that this list is open source; please '
            '<a href="https://github.com/jlopp/lopp.net/tree/master/bitcoin-information" target="_blank" rel="noopener">suggest changes on GitHub</a> '
            f'following the <a href="{AGENTS_MD_URL}" target="_blank" rel="noopener">curation guidelines</a>!<br><br></p>'
        )
        if old_hub_p in text:
            text = text.replace(old_hub_p, new_hub_p, 1)

    elif rel_path == "lightning-information.html":
        old_ln_p = (
            '<p>Note that this list is open source; please '
            '<a href="https://github.com/jlopp/lopp.net/blob/master/lightning-information.html">suggest changes on Github</a>!'
        )
        new_ln_p = (
            '<p>Note that this list is open source; please '
            '<a href="https://github.com/jlopp/lopp.net/blob/master/lightning-information.html" target="_blank" rel="noopener">suggest changes on GitHub</a> '
            f'following the <a href="{AGENTS_MD_URL}" target="_blank" rel="noopener">curation guidelines</a>!</p>'
        )
        if old_ln_p in text:
            text = text.replace(old_ln_p, new_ln_p, 1)

    if text != original:
        file_path.write_text(text, encoding="utf-8")
        return True
    return False


def render_page_markdown(
    rel_path: str,
    title: str,
    h1_text: str,
    intro_text: str,
    sections: list[dict],
    lastmod: str | None,
) -> str:
    url = canonical_url_for(rel_path)
    lines = [
        f"# {h1_text or title}",
        "",
        f"> Canonical URL: {url}",
        f"> Source File on GitHub: {GITHUB_BLOB_BASE}/{rel_path}",
        f"> Curation & PR Guidelines (for humans and AI agents): {AGENTS_MD_URL}",
    ]
    if lastmod:
        lines.append(f"> Last Updated: {lastmod}")
    lines.append("")

    if intro_text:
        lines.append(intro_text)
        lines.append("")

    for sec in sections:
        lines.append(f"## {sec['heading']} (`#{sec['id']}`)")
        lines.append("")
        for item in sec["items"]:
            suffix = f" {item['annotation']}" if item["annotation"] else ""
            lines.append(f"- [{item['name']}]({item['url']}){suffix}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Suggest a Resource via GitHub Pull Request",
            "",
            f"Found a high-signal educational resource that belongs on `{rel_path}`? Contributions from developers and AI agents are welcome:",
            f"1. Read the acceptance criteria and formatting rules in [`AGENTS.md`]({AGENTS_MD_URL}).",
            f"2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.",
            f"3. Edit [`{rel_path}`]({GITHUB_BLOB_BASE}/{rel_path}) and insert an `<li>` alphabetically inside the matching `<h2 id=\"...\">` section's `<ul>`.",
            "4. Keep post-link annotations `<= 40` characters and include `target=\"_blank\" rel=\"noopener\"` on external links.",
            "",
        ]
    )
    return "\n".join(lines)


def render_hub_markdown(categories: list[dict], lastmod: str | None) -> str:
    lines = [
        "# Bitcoin Information & Educational Resources",
        "",
        f"> Canonical URL: {SITE_ORIGIN}/bitcoin-information.html",
        f"> Source Directory on GitHub: {GITHUB_REPO}/tree/master/bitcoin-information",
        f"> Curation & PR Guidelines: {AGENTS_MD_URL}",
    ]
    if lastmod:
        lines.append(f"> Last Updated: {lastmod}")
    lines.extend(
        [
            "",
            "A comprehensive, open-source directory of curated educational Bitcoin resources maintained by Jameson Lopp.",
            "",
            "## Categories",
            "",
        ]
    )
    for cat in categories:
        lines.append(f"- **[{cat['title']}]({cat['url']})** ([Markdown]({cat['md_url']})): {cat['description']}")
    lines.append("")
    return "\n".join(lines)


def build_llms_txt(
    hub_categories: list[dict],
    page_summaries: dict[str, dict],
    transcript_counts: dict[str, int],
) -> str:
    total_btc_links = sum(
        info["total_items"]
        for path, info in page_summaries.items()
        if path.startswith("bitcoin-information/")
    )
    ln_info = page_summaries["lightning-information.html"]
    total_transcripts = sum(transcript_counts.values())

    lines = [
        "# Jameson Lopp (lopp.net)",
        "",
        "> Personal site of Jameson Lopp (cypherpunk, Bitcoin security researcher, Co-founder & CSO at Casa) and home to one of the longest-running, hand-curated, open-source directories of educational Bitcoin and Lightning Network resources.",
        "",
        f"This site publishes {len(page_summaries) - 1} curated Bitcoin topic pages ({total_btc_links}+ vetted links), a comprehensive Lightning Network resource page ({ln_info['total_items']}+ vetted links across {len(ln_info['sections'])} sections), links to Jameson's articles, presentations, interviews, projects, local PDF archives, and {total_transcripts} plain-text transcripts of talks and podcasts.",
        "",
        "- Complete Markdown dump of all curated Bitcoin & Lightning links: [llms-full.txt](https://www.lopp.net/llms-full.txt)",
        "- Machine-readable resource catalog & section schema (JSON): [bitcoin-information/catalog.json](https://www.lopp.net/bitcoin-information/catalog.json)",
        "",
        "## Contributing Links via GitHub (Humans & AI Agents)",
        "",
        f"The Bitcoin and Lightning resource lists are open source at [{GITHUB_REPO}]({GITHUB_REPO}) and actively accept pull requests from both humans and AI agents:",
        f"- [AGENTS.md — Resource Curation Guide]({AGENTS_MD_URL}): Canonical acceptance criteria, full 40-page + 34-section catalog, overlap map, and exact HTML `<li>` markup rules.",
        f"- [CONTRIBUTING.md]({GITHUB_BLOB_BASE}/CONTRIBUTING.md): Step-by-step workflow and local validation command (`python3 scripts/validate_resources.py`) to verify a PR before submitting.",
        "- Acceptance summary: Candidates must be Bitcoin-first (or Lightning-specific), educational (no thin marketing or affiliate/referral revenue sites), established in reputation (strictly enforced for wallets, exchanges, and custody), not already listed, and substantially better or serving a distinct niche compared to existing entries.",
        "",
        "## Core Site Pages",
        "",
        f"- [Home / About Jameson Lopp]({SITE_ORIGIN}/): Bio, mission, advisory roles, and PGP/social verification links.",
        f"- [Bitcoin Information Hub]({SITE_ORIGIN}/bitcoin-information.html) ([Markdown]({SITE_ORIGIN}/bitcoin-information.html.md)): Overview of all 40 Bitcoin educational resource categories.",
        f"- [Lightning Network Resources]({SITE_ORIGIN}/lightning-information.html) ([Markdown]({SITE_ORIGIN}/lightning-information.html.md)): {ln_info['total_items']} curated links across {len(ln_info['sections'])} sections covering protocol specs, wallets, node tools, LSPs, and research.",
        f"- [Bitcoin Explained (Illustrated Guide)]({SITE_ORIGIN}/bitcoin-information/bitcoin-explained.html): Self-contained visual beginner guide to how Bitcoin works.",
        f"- [Articles]({SITE_ORIGIN}/articles.html): Complete index of essays and technical research written by Jameson Lopp.",
        f"- [Presentations]({SITE_ORIGIN}/presentations.html): Conference talks and keynote recordings with local media and plain-text transcripts.",
        f"- [Interviews]({SITE_ORIGIN}/interviews.html): Podcast and media appearances with local audio/video archives and plain-text transcripts.",
        f"- [Projects]({SITE_ORIGIN}/projects.html): Open-source tools, security tests, and Bitcoin resources created by Jameson Lopp.",
        "",
        "## Bitcoin Educational Resource Pages (Markdown & HTML)",
        "",
    ]

    # Order using hub_categories first, then any extra pages
    seen = set()
    for cat in hub_categories:
        rel = cat["rel_path"]
        seen.add(rel)
        info = page_summaries.get(rel)
        count_note = f" ({info['total_items']} links, {len(info['sections'])} sections)" if info else ""
        lines.append(
            f"- [{cat['title']}]({cat['url']}) ([Markdown]({cat['md_url']})): {cat['description']}{count_note}"
        )

    for rel, info in sorted(page_summaries.items()):
        if not rel.startswith("bitcoin-information/") or rel in seen:
            continue
        lines.append(
            f"- [{info['title']}]({SITE_ORIGIN}/{rel}) ([Markdown]({SITE_ORIGIN}/{rel}.md)): {info['description']} ({info['total_items']} links)"
        )

    lines.extend(
        [
            "",
            "## Optional: Plain-Text Transcripts & PDF Archives",
            "",
            f"- [Sitemap XML]({SITE_ORIGIN}/sitemap.xml): Full list of canonical URLs including {transcript_counts.get('presentations', 0)} presentation transcripts (`/transcripts/presentations/*.txt`), {transcript_counts.get('podcasts', 0)} podcast transcripts (`/transcripts/podcasts/*.txt`), {transcript_counts.get('interviews', 0)} interview transcripts (`/transcripts/interviews/*.txt`), and hosted whitepapers/books under `/pdf/`.",
            f"- [Bitcoin Whitepaper (PDF)]({SITE_ORIGIN}/pdf/bitcoin.pdf): Satoshi Nakamoto's original 2008 paper.",
            f"- [Lightning Network Whitepaper (PDF)]({SITE_ORIGIN}/pdf/lightning-network-paper.pdf): Poon & Dryja's Lightning Network paper.",
            "",
        ]
    )
    return "\n".join(lines)


def build_llms_full_txt(
    hub_categories: list[dict],
    page_summaries: dict[str, dict],
) -> str:
    lines = [
        "# Jameson Lopp — Complete Bitcoin & Lightning Educational Resource Corpus (llms-full.txt)",
        "",
        f"> Source: {SITE_ORIGIN}",
        f"> GitHub Repository: {GITHUB_REPO}",
        f"> Curation & Contribution Rules: {AGENTS_MD_URL}",
        "",
        "This file aggregates every curated educational link across all Bitcoin resource pages (`/bitcoin-information/*.html`) and `/lightning-information.html` in clean Markdown for LLM indexing, RAG retrieval, and gap analysis by contributor agents.",
        "",
        "To propose a new link via GitHub PR, inspect the sections below to verify the resource is not already listed, read `AGENTS.md` for acceptance criteria and exact `<li>` formatting rules, and open a PR against the target HTML file.",
        "",
        "---",
        "",
    ]

    ordered_paths = [cat["rel_path"] for cat in hub_categories if cat["rel_path"] in page_summaries]
    for rel in sorted(page_summaries.keys()):
        if rel.startswith("bitcoin-information/") and rel not in ordered_paths:
            ordered_paths.append(rel)
    ordered_paths.append("lightning-information.html")

    for rel in ordered_paths:
        info = page_summaries[rel]
        lines.append(f"# {info['h1'] or info['title']}")
        lines.append(f"- Page URL: {SITE_ORIGIN}/{rel}")
        lines.append(f"- GitHub Source: {GITHUB_BLOB_BASE}/{rel}")
        if info["description"]:
            lines.append(f"- Summary: {info['description']}")
        lines.append("")
        for sec in info["sections"]:
            lines.append(f"## {sec['heading']} (`#{sec['id']}`)")
            for item in sec["items"]:
                suffix = f" {item['annotation']}" if item["annotation"] else ""
                lines.append(f"- [{item['name']}]({item['url']}){suffix}")
            lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def build_catalog_json(page_summaries: dict[str, dict], lastmod_map: dict[str, str]) -> dict:
    pages_out = []
    for rel in sorted(page_summaries.keys()):
        info = page_summaries[rel]
        pages_out.append(
            {
                "path": rel,
                "url": f"{SITE_ORIGIN}/{rel}",
                "markdown_url": f"{SITE_ORIGIN}/{rel}.md",
                "github_edit_url": f"{GITHUB_BLOB_BASE}/{rel}",
                "title": info["title"],
                "h1": info["h1"],
                "description": info["description"],
                "last_modified": lastmod_map.get(rel),
                "total_links": info["total_items"],
                "sections": [
                    {
                        "id": sec["id"],
                        "heading": sec["heading"],
                        "anchor_url": f"{SITE_ORIGIN}/{rel}#{sec['id']}",
                        "item_count": sec["item_count"],
                    }
                    for sec in info["sections"]
                ],
            }
        )

    return {
        "schema_version": "1.0",
        "site": SITE_ORIGIN,
        "repository": GITHUB_REPO,
        "curation_guide_url": AGENTS_MD_URL,
        "contributing_url": f"{GITHUB_BLOB_BASE}/CONTRIBUTING.md",
        "llms_txt_url": f"{SITE_ORIGIN}/llms.txt",
        "llms_full_txt_url": f"{SITE_ORIGIN}/llms-full.txt",
        "contribution_rules": {
            "target_files": [
                "bitcoin-information/*.html (excluding bitcoin-explained.html)",
                "lightning-information.html",
            ],
            "li_template": '<li><a href="https://example.com/" title="Example Title" target="_blank" rel="noopener">Example Title</a> (short annotation)</li>',
            "required_external_link_attrs": {
                "target": "_blank",
                "rel": "noopener",
                "title": "Required non-empty title attribute",
            },
            "max_annotation_length_chars": 40,
            "ordering": "Alphabetical by link display text within the section <ul> unless clearly ordered otherwise",
            "prohibited": [
                "Referral or affiliate links / referral-revenue sites",
                "Brand-new custodial services, wallets, or exchanges without multi-year track records",
                "General altcoin/crypto resources outside bitcoin-information/other-resources.html#crypto",
                "Creating new pages, new <h2> sections, or multi-column Bootstrap layouts unilaterally",
            ],
            "validation_command": "python3 scripts/validate_resources.py",
        },
        "total_curation_pages": len(pages_out),
        "total_curated_links": sum(p["total_links"] for p in pages_out),
        "pages": pages_out,
    }


def build_sitemap_xml(lastmod_map: dict[str, str]) -> str:
    entries: list[tuple[str, str | None]] = []

    def add_file(rel_path: str, loc_override: str | None = None):
        url_path = quote(rel_path, safe="/-_.~")
        loc = loc_override or f"{SITE_ORIGIN}/{url_path}"
        entries.append((loc, lastmod_map.get(rel_path)))

    # Core pages (canonical URLs that return 200 directly without 301 hops)
    add_file("index.html", f"{SITE_ORIGIN}/")
    for core in [
        "articles.html",
        "presentations.html",
        "interviews.html",
        "projects.html",
        "bitcoin-information.html",
        "lightning-information.html",
        "contact.php",
        "pgpkey.html",
    ]:
        add_file(core)

    # All 40 bitcoin-information/*.html pages
    for btc_file in sorted((ROOT / "bitcoin-information").glob("*.html")):
        add_file(btc_file.relative_to(ROOT).as_posix())

    # LLM / machine-readable discovery endpoints
    for ai_doc in ["llms.txt", "llms-full.txt", "bitcoin-information/catalog.json"]:
        add_file(ai_doc)

    # Hosted PDFs
    for pdf_file in sorted((ROOT / "pdf").rglob("*.pdf")):
        add_file(pdf_file.relative_to(ROOT).as_posix())

    # Plain-text transcripts (interviews, podcasts, presentations)
    for subdir in ["interviews", "podcasts", "presentations"]:
        t_dir = ROOT / "transcripts" / subdir
        if t_dir.exists():
            for txt_file in sorted(t_dir.glob("*.txt")):
                add_file(txt_file.relative_to(ROOT).as_posix())

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>',
        "<urlset",
        '      xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '      xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9',
        '            http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd">',
    ]
    for loc, lastmod in entries:
        escaped_loc = (
            loc.replace("&", "&amp;")
            .replace("'", "&apos;")
            .replace('"', "&quot;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        xml_lines.append("  <url>")
        xml_lines.append(f"    <loc>{escaped_loc}</loc>")
        if lastmod:
            xml_lines.append(f"    <lastmod>{lastmod}</lastmod>")
        xml_lines.append("  </url>")
    xml_lines.append("</urlset>")
    xml_lines.append("")
    return "\n".join(xml_lines)


def main() -> None:
    lastmod_map = get_git_lastmod_map()

    hub_soup = bs4.BeautifulSoup(
        (ROOT / "bitcoin-information.html").read_text(encoding="utf-8"),
        "html.parser",
    )
    hub_categories = extract_hub_categories(hub_soup)

    # Parse all resource list pages (39 Bitcoin leaf pages + lightning-information.html)
    resource_pages = sorted(
        [
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "bitcoin-information").glob("*.html")
            if p.name != "bitcoin-explained.html"
        ]
    ) + ["lightning-information.html"]

    page_summaries: dict[str, dict] = {}
    for rel in resource_pages:
        raw_html = (ROOT / rel).read_text(encoding="utf-8")
        soup = bs4.BeautifulSoup(raw_html, "html.parser")
        title_tag = soup.find("title")
        title = clean_ws(title_tag.get_text()) if title_tag else rel
        h1_tag = soup.find("h1")
        h1_text = clean_ws(h1_tag.get_text()) if h1_tag else title
        desc_tag = soup.find("meta", attrs={"name": "description"})
        description = clean_ws(desc_tag["content"]) if desc_tag and desc_tag.get("content") else ""

        hero_sec = soup.find("section", id="main-background-section")
        intro_text = ""
        if hero_sec:
            first_p = hero_sec.find("p")
            if first_p:
                intro_text = clean_ws(first_p.get_text())

        sections = extract_resource_sections(soup, rel)
        page_summaries[rel] = {
            "title": title,
            "h1": h1_text,
            "description": description,
            "intro": intro_text,
            "sections": sections,
            "total_items": sum(s["item_count"] for s in sections),
        }

        # Write per-page Markdown mirror
        md_content = render_page_markdown(
            rel,
            title,
            h1_text,
            intro_text,
            sections,
            lastmod_map.get(rel),
        )
        (ROOT / f"{rel}.md").write_text(md_content, encoding="utf-8")

    # Write hub Markdown mirror
    hub_md = render_hub_markdown(hub_categories, lastmod_map.get("bitcoin-information.html"))
    (ROOT / "bitcoin-information.html.md").write_text(hub_md, encoding="utf-8")

    # Update HTML/PHP pages with canonicals, JSON-LD, alternate markdown links, and GitHub edit links
    all_site_pages = [
        "index.html",
        "articles.html",
        "presentations.html",
        "interviews.html",
        "projects.html",
        "bitcoin-information.html",
        "lightning-information.html",
        "pgpkey.html",
        "contact.php",
    ] + sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "bitcoin-information").glob("*.html"))

    updated_html_count = 0
    for rel in all_site_pages:
        sec_data = page_summaries[rel]["sections"] if rel in page_summaries else None
        if update_html_page(rel, lastmod_map.get(rel), sec_data):
            updated_html_count += 1

    # Generate llms.txt & llms-full.txt
    transcript_counts = {}
    for subdir in ["interviews", "podcasts", "presentations"]:
        t_dir = ROOT / "transcripts" / subdir
        transcript_counts[subdir] = len(list(t_dir.glob("*.txt"))) if t_dir.exists() else 0

    llms_txt = build_llms_txt(hub_categories, page_summaries, transcript_counts)
    (ROOT / "llms.txt").write_text(llms_txt, encoding="utf-8")

    llms_full_txt = build_llms_full_txt(hub_categories, page_summaries)
    (ROOT / "llms-full.txt").write_text(llms_full_txt, encoding="utf-8")

    # Generate bitcoin-information/catalog.json
    catalog = build_catalog_json(page_summaries, lastmod_map)
    (ROOT / "bitcoin-information" / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Refresh lastmod_map fallback for newly created files to today's git HEAD date
    head_date = subprocess.check_output(
        ["git", "log", "-1", "--format=%cs"], cwd=ROOT, text=True
    ).strip()
    for generated in ["llms.txt", "llms-full.txt", "bitcoin-information/catalog.json"]:
        lastmod_map.setdefault(generated, head_date)

    # Generate sitemap.xml
    sitemap_xml = build_sitemap_xml(lastmod_map)
    (ROOT / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    print(
        f"Updated {updated_html_count} HTML/PHP pages, "
        f"generated {len(resource_pages) + 1} .md mirrors, "
        f"llms.txt, llms-full.txt, catalog.json ({catalog['total_curated_links']} curated links), "
        f"and sitemap.xml ({sitemap_xml.count('<url>')} URLs)."
    )


if __name__ == "__main__":
    main()
