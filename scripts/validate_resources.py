#!/usr/bin/env python3
"""
Validate resource list changes against AGENTS.md technical & curation rules.

Designed for both:
  - Local pre-PR checks by humans and AI coding agents:
      python3 scripts/validate_resources.py --check-urls
  - Automated GitHub Actions PR CI checks:
      python3 scripts/validate_resources.py --base origin/master --check-urls

Checks enforced on newly added lines / modified resource files:
  1. bitcoin-explained.html is not modified as a link list (out of scope per AGENTS.md).
  2. No new resource HTML pages created unilaterally in bitcoin-information/.
  3. No multi-column Bootstrap layout classes (col-sm-6, col-md-6, col-lg-6) reintroduced in content rows.
  4. No new <h2> sections added unilaterally, and each section links to its own ID.
  5. Every newly added <li> resource entry has:
     - valid <a> with non-empty href and non-empty title attribute
     - target="_blank" and rel="noopener" on external http(s) links
     - HTTPS preferred (warns/errors on plain http:// unless web.archive.org or .onion)
     - no affiliate/referral/UTM tracking parameters (ref=, affiliate, aff=, utm_*, tag=, r=)
     - post-link description/annotation length <= 40 characters
     - no exact URL duplication already present elsewhere (unless on an allowed overlap pair)
  6. Optional live HTTP reachability check (--check-urls) on newly added external URLs.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import bs4

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_OVERLAP_PAIRS = [
    {"bitcoin-information/careers.html", "bitcoin-information/charity.html"},
    {"bitcoin-information/recommended-wallets.html", "bitcoin-information/security.html"},
    {"bitcoin-information/books.html", "bitcoin-information/technical-resources.html"},
    {"bitcoin-information/books.html", "bitcoin-information/economics.html"},
    {"bitcoin-information/books.html", "bitcoin-information/history.html"},
    {"bitcoin-information/technical-resources.html", "bitcoin-information/developer-tools.html"},
    {"bitcoin-information/statistics-metrics.html", "bitcoin-information/full-node.html"},
    {"bitcoin-information/exchange-data.html", "bitcoin-information/trading.html"},
    {"lightning-information.html"},  # Desktop + Mobile Wallets or Earn + Gaming cross-listings on LN page
]

SUSPICIOUS_QUERY_KEYS = {
    "ref",
    "referral",
    "aff",
    "affiliate",
    "tag",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "via",
    "promo",
    "code",
}


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    netloc = parsed.netloc.lower().removeprefix("www.")
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{netloc}{path}{query}"


def is_resource_file(rel_path: str) -> bool:
    if rel_path == "lightning-information.html":
        return True
    if rel_path.startswith("bitcoin-information/") and rel_path.endswith(".html"):
        # Exclude Bitcoin-Explained_files assets
        return rel_path.count("/") == 1
    return False


def git_diff_added_lines(base_ref: str | None) -> dict[str, list[tuple[int, str]]]:
    """Return map of changed resource file -> list of (line_no, added_line_text)."""
    cmd = ["git", "diff", "--unified=0", f"{base_ref}...HEAD" if base_ref else "HEAD"]
    cmd.extend(["--", "bitcoin-information/*.html", "lightning-information.html"])

    out = subprocess.check_output(cmd, cwd=ROOT, text=True)
    added_by_file: dict[str, list[tuple[int, str]]] = {}
    current_file: str | None = None
    current_line = 0

    for raw_line in out.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line.removeprefix("+++ b/").strip()
            added_by_file.setdefault(current_file, [])
        elif raw_line.startswith("@@ "):
            m = re.search(r"\+(\d+)", raw_line)
            if m:
                current_line = int(m.group(1))
        elif raw_line.startswith("+") and not raw_line.startswith("+++"):
            if current_file and is_resource_file(current_file):
                added_by_file[current_file].append((current_line, raw_line[1:]))
                current_line += 1
    return added_by_file


def get_base_file_content(base_ref: str | None, rel_path: str) -> str | None:
    ref = base_ref or "HEAD"
    try:
        return subprocess.check_output(
            ["git", "show", f"{ref}:{rel_path}"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except subprocess.CalledProcessError:
        return None


def collect_base_urls_for_file(base_content: str) -> set[str]:
    """Return normalized URLs present in a single resource file at the base ref."""
    urls: set[str] = set()
    soup = bs4.BeautifulSoup(base_content, "html.parser")
    for h2 in soup.find_all("h2"):
        ul = h2.find_next_sibling("ul")
        if not ul:
            continue
        for a in ul.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith("http://") or href.startswith("https://"):
                urls.add(normalize_url(href))
    return urls


def collect_existing_urls() -> dict[str, list[str]]:
    """Map normalized URL -> list of resource files where it currently appears."""
    url_locations: dict[str, list[str]] = {}
    files = sorted((ROOT / "bitcoin-information").glob("*.html")) + [ROOT / "lightning-information.html"]
    for f in files:
        if f.name == "bitcoin-explained.html":
            continue
        rel = f.relative_to(ROOT).as_posix()
        soup = bs4.BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
        for h2 in soup.find_all("h2"):
            ul = h2.find_next_sibling("ul")
            if not ul:
                continue
            for a in ul.find_all("a", href=True):
                href = a["href"].strip()
                if href.startswith("http://") or href.startswith("https://"):
                    norm = normalize_url(href)
                    url_locations.setdefault(norm, []).append(rel)
    return url_locations


def overlap_allowed(files: set[str]) -> bool:
    for allowed in ALLOWED_OVERLAP_PAIRS:
        if files.issubset(allowed):
            return True
    return False


def check_live_url(url: str) -> str | None:
    """Return error message if URL clearly fails to resolve, or None if reachable/bot-challenged."""
    if ".onion" in url:
        return None
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if resp.status >= 400 and resp.status not in {401, 403, 429}:
                return f"HTTP {resp.status}"
            return None
    except urllib.error.HTTPError as e:
        # Many Cloudflare-protected sites return 403/429 to automated runners; flag real 404/410/5xx
        if e.code in {401, 403, 429}:
            return None
        return f"HTTP {e.code}"
    except Exception as e:
        return f"Connection failed ({e})"


def validate(base_ref: str | None, check_urls: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    added_by_file = git_diff_added_lines(base_ref)
    if not added_by_file:
        print("No resource list changes detected in diff.")
        return errors, warnings

    existing_urls = collect_existing_urls()
    checked_live_urls: set[str] = set()

    for rel_path, added_lines in sorted(added_by_file.items()):
        if not added_lines:
            continue

        base_content = get_base_file_content(base_ref, rel_path)
        if base_content is None:
            errors.append(
                f"{rel_path}: Do not create new resource HTML pages unilaterally (see AGENTS.md §2)."
            )
            continue

        if rel_path == "bitcoin-information/bitcoin-explained.html":
            # Allow head metadata, navbar, and internal navigation updates; forbid external resource <li> additions
            if any(
                re.search(r"<li[\s>]", line) and re.search(r'href="https?://', line)
                for _, line in added_lines
            ):
                errors.append(
                    f"{rel_path}: Out of scope for link additions (self-contained guide; see AGENTS.md §3)."
                )
            continue

        current_text = (ROOT / rel_path).read_text(encoding="utf-8")
        current_soup = bs4.BeautifulSoup(current_text, "html.parser")
        base_soup = bs4.BeautifulSoup(base_content, "html.parser")
        base_urls_in_file = collect_base_urls_for_file(base_content)

        # Check 1: Preserve section IDs and their permalinks
        base_h2_ids = {h2.get("id") for h2 in base_soup.find_all("h2") if h2.get("id")}
        curr_h2_ids = {h2.get("id") for h2 in current_soup.find_all("h2") if h2.get("id")}
        new_h2 = curr_h2_ids - base_h2_ids
        if new_h2:
            errors.append(
                f"{rel_path}: New <h2> section(s) {sorted(new_h2)} added. Do not create new sections unilaterally (AGENTS.md §2)."
            )

        for heading in current_soup.select("h2[id]"):
            fragment = f"#{heading['id']}"
            if not heading.find("a", href=fragment):
                errors.append(
                    f"{rel_path}:{heading.sourceline}: Section heading must link to {fragment} (AGENTS.md §2)."
                )

        # Check 2: No side-by-side column classes introduced in content sections
        for line_no, line in added_lines:
            if "open-source-notice" in line or ".col-sm-6{" in line:
                continue
            if re.search(r"\bcol-(sm|md|lg)-6\b", line):
                errors.append(
                    f"{rel_path}:{line_no}: Multi-column Bootstrap class detected (`{line.strip()}`). Keep single-column `col-xs-12` layout (AGENTS.md §2)."
                )

            # Check 3: Validate newly added <li> entries
            if not re.search(r"<li[\s>]", line) or "</li>" not in line:
                continue
            # Ignore navbar <li> lines, TOC rail-list items, and related-resources module items
            if (
                'href="../' in line
                or 'class="active"' in line
                or "toggle-input" in line
                or 'href="#' in line
                or 'class="related-resource-item"' in line
            ):
                continue

            frag = bs4.BeautifulSoup(line, "html.parser")
            li = frag.find("li")
            if not li:
                continue
            a = li.find("a")
            if not a:
                errors.append(f"{rel_path}:{line_no}: `<li>` is missing an `<a>` tag.")
                continue

            href = (a.get("href") or "").strip()
            if not href:
                errors.append(f"{rel_path}:{line_no}: `<a>` is missing a non-empty `href`.")
                continue

            title_attr = clean_ws(a.get("title") or "")
            if not title_attr:
                errors.append(
                    f"{rel_path}:{line_no}: `<a>` for `{href}` is missing a non-empty `title=\"...\"` attribute (AGENTS.md §2)."
                )

            is_ext = href.startswith("http://") or href.startswith("https://")
            if is_ext:
                if a.get("target") != "_blank":
                    errors.append(
                        f"{rel_path}:{line_no}: External link `{href}` must include `target=\"_blank\"` (AGENTS.md §2)."
                    )
                rel_tokens = a.get("rel") or []
                if isinstance(rel_tokens, str):
                    rel_tokens = rel_tokens.split()
                if "noopener" not in rel_tokens:
                    errors.append(
                        f"{rel_path}:{line_no}: External link `{href}` must include `rel=\"noopener\"` (AGENTS.md §2)."
                    )

                if href.startswith("http://") and "web.archive.org" not in href and ".onion" not in href:
                    warnings.append(
                        f"{rel_path}:{line_no}: `{href}` uses plain `http://` — prefer `https://` if supported (AGENTS.md §1)."
                    )

                parsed = urlparse(href)
                q_keys = {k.lower() for k in parse_qs(parsed.query).keys()}
                bad_keys = q_keys & SUSPICIOUS_QUERY_KEYS
                if bad_keys:
                    errors.append(
                        f"{rel_path}:{line_no}: `{href}` contains referral/tracking query parameter(s) {sorted(bad_keys)} (AGENTS.md §1)."
                    )

                # Deduplication check across repo (only for newly added URLs, unless pre-existing)
                norm = normalize_url(href)
                locs = existing_urls.get(norm, [])
                if len(locs) > 1 and norm not in base_urls_in_file:
                    loc_set = set(locs)
                    if len(loc_set) == 1 and rel_path != "lightning-information.html":
                        errors.append(
                            f"{rel_path}:{line_no}: Duplicate URL `{href}` appears multiple times in `{rel_path}`."
                        )
                    elif not overlap_allowed(loc_set):
                        # Also skip if it was merely a typo fix of an entry whose display text already existed in base
                        base_link_texts = {clean_ws(x.get_text()) for x in base_soup.select("h2 ~ ul li a")}
                        if clean_ws(a.get_text()) not in base_link_texts:
                            errors.append(
                                f"{rel_path}:{line_no}: Duplicate URL `{href}` is already listed in {sorted(loc_set - {rel_path})} (check AGENTS.md §5 overlap map)."
                            )
                    else:
                        warnings.append(
                            f"{rel_path}:{line_no}: Note: `{href}` is cross-listed across allowed overlap pages {sorted(loc_set)}."
                        )

                if check_urls and href not in checked_live_urls:
                    checked_live_urls.add(href)
                    err = check_live_url(href)
                    if err:
                        errors.append(f"{rel_path}:{line_no}: Live URL check failed for `{href}`: {err}")

            # Check post-link description length <= 40 characters
            li_copy = bs4.BeautifulSoup(str(li), "html.parser").find("li")
            if li_copy:
                first_a = li_copy.find("a")
                if first_a:
                    first_a.decompose()
                desc_after = clean_ws(li_copy.get_text())
                if len(desc_after) > 40:
                    errors.append(
                        f"{rel_path}:{line_no}: Post-link description `{desc_after}` is {len(desc_after)} chars (max 40 chars per AGENTS.md §2)."
                    )

        # Check 4: Alphabetical ordering warning for sections modified in this file
        added_hrefs_in_file = set()
        for _, line in added_lines:
            if re.search(r"<li[\s>]", line) and "open-source-notice" not in line:
                m = re.search(r'href="([^"]+)"', line)
                if m:
                    added_hrefs_in_file.add(m.group(1))

        if added_hrefs_in_file:
            for h2 in current_soup.find_all("h2"):
                ul = h2.find_next_sibling("ul")
                if not ul:
                    continue
                lis = ul.find_all("li", recursive=False)
                section_has_added = any(
                    (li.find("a") and li.find("a").get("href") in added_hrefs_in_file) for li in lis
                )
                if not section_has_added or len(lis) < 3:
                    continue

                # Check if existing neighbors around newly added entry are roughly alphabetical
                names = [clean_ws(li.find("a").get_text()) for li in lis if li.find("a")]
                for li in lis:
                    a = li.find("a")
                    if not a or a.get("href") not in added_hrefs_in_file:
                        continue
                    idx = [i for i, x in enumerate(lis) if x is li][0]
                    cur_key = re.sub(r"^the\s+", "", clean_ws(a.get_text()).lower())
                    if idx > 0 and lis[idx - 1].find("a"):
                        prev_name = clean_ws(lis[idx - 1].find("a").get_text())
                        prev_key = re.sub(r"^the\s+", "", prev_name.lower())
                        if cur_key < prev_key:
                            warnings.append(
                                f"{rel_path}#{h2.get('id')}: `{clean_ws(a.get_text())}` appears after `{prev_name}` — verify alphabetical ordering (AGENTS.md §2)."
                            )

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate lopp.net resource list changes against AGENTS.md rules.")
    parser.add_argument(
        "--base",
        default=None,
        help="Git base ref to diff against (e.g. origin/master). Defaults to uncommitted working tree diff against HEAD.",
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Perform live HTTP reachability check on newly added external URLs.",
    )
    args = parser.parse_args()

    errors, warnings = validate(args.base, args.check_urls)

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"\nValidation failed with {len(errors)} error(s) and {len(warnings)} warning(s).")
        return 1

    print(f"Validation passed ({len(warnings)} warning(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
