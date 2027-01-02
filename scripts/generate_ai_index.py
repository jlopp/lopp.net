#!/usr/bin/env python3
"""
Generate AI search, SEO, & agent-discovery artifacts for lopp.net:
  1. Enhances HTML pages idempotently with:
     - <meta charset="utf-8"> & Robots max-image-preview:large, max-snippet:-1
     - Keyword-optimized <title> & ~155-char <meta name="description"> (from seo_config.py)
     - 1200x630 Open Graph & Twitter summary_large_image cards (/images/og/*.png)
     - <link rel="canonical"> & <link rel="alternate" type="text/markdown">
     - Pre-rendered zero-CLS static navigation (.page-sticky-bar, .page-layout, .section-rail)
     - Visible HTML breadcrumbs (.resource-breadcrumb)
     - Frequently Asked Questions (<section class="resource-faq">) & FAQPage JSON-LD
     - Rich schema.org JSON-LD (@graph with Person, CollectionPage, populated ItemList, BreadcrumbList, FAQPage)
     - Direct "suggest changes on GitHub" + curation guide links on all 39 Bitcoin leaf resource pages
  2. Generates semantic HTML pages (/transcripts/<category>/<slug>.html) for all 348 plain-text
     transcripts with unique <title>, <meta name="description">, breadcrumbs, embedded media players,
     raw .txt links, 4 topic-matched Bitcoin/Lightning resource guide cards, and VideoObject /
     PodcastEpisode / Article JSON-LD, and updates transcript links on interviews.html & presentations.html
  3. Generates clean Markdown mirrors (*.html.md) for all resource pages
  4. Generates /llms.txt (concise index) and /llms-full.txt (complete curated resource corpus)
  5. Generates /bitcoin-information/catalog.json (machine-readable page/section/GitHub schema for bots)
  6. Generates clean /sitemap.xml with content-aware <lastmod> dates focused strictly on canonical,
     original HTML pages (core pages, 40 Bitcoin resource pages, and 348 HTML transcript pages)
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urljoin

import bs4

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.seo_config import (  # noqa: E402
    GUIDE_CARD_INFO,
    PAGE_FAQS,
    SEO_META_OVERRIDES,
    select_related_guides_for_transcript,
)

SITE_ORIGIN = "https://www.lopp.net"
GITHUB_REPO = "https://github.com/jlopp/lopp.net"
GITHUB_BLOB_BASE = f"{GITHUB_REPO}/blob/master"
AGENTS_MD_URL = f"{GITHUB_BLOB_BASE}/AGENTS.md"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"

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

SPEAKER_PREFIX_RE = re.compile(
    r"^([A-Z][A-Za-z0-9.'-]{1,22}(?:\s+[A-Z][A-Za-z0-9.'-]{1,22}){0,2}):\s+(.+)$",
    re.DOTALL,
)
NON_SPEAKER_LABELS = {
    "Note",
    "Question",
    "Answer",
    "Example",
    "Summary",
    "Source",
    "Rule",
    "First",
    "Second",
    "Third",
    "Point",
    "Issue",
    "Topic",
    "Update",
    "Warning",
    "Disclaimer",
}


LD_JSON_SCRIPT_RE = re.compile(
    r'<script\s+type\s*=\s*"application/ld\+json">[\s\S]*?</script>',
    re.IGNORECASE,
)
_GIT_BLOB_CACHE: dict[tuple[str, str], str | None] = {}


def prefetch_git_blobs(revisions: list[str], paths: list[str]) -> None:
    """Warm the lastmod cache once per commit, retaining git show as a fallback."""
    keys = [(rev, path) for path in paths for rev in revisions
            if (rev, path) not in _GIT_BLOB_CACHE and "\n" not in path]
    if len(keys) < 2:
        return
    # --batch frames each blob by its byte count, even for multiline UTF-8.
    requests = "".join(f"{rev}:{path}\n" for rev, path in keys)
    try:
        data = subprocess.check_output(
            ["git", "cat-file", "--batch"], cwd=ROOT, input=requests.encode("utf-8"),
            stderr=subprocess.DEVNULL,
        )
        offset = 0
        for key in keys:
            end = data.index(b"\n", offset)
            header = data[offset:end]
            offset = end + 1
            if header.endswith(b" missing"):
                _GIT_BLOB_CACHE[key] = None
                continue
            _, kind, size = header.split()
            end = offset + int(size)
            if data[end:end + 1] != b"\n":
                return
            if kind == b"blob":
                try:
                    _GIT_BLOB_CACHE[key] = data[offset:end].decode("utf-8")
                except UnicodeDecodeError:
                    _GIT_BLOB_CACHE[key] = None
            offset = end + 1
    except (subprocess.CalledProcessError, ValueError):
        # Uncached entries will still use the existing single-file reader.
        return


def git_blob_text(rev: str, rel_path: str) -> str | None:
    """Return UTF-8 file contents at a git revision, or None if the path is absent."""
    key = (rev, rel_path)
    if key in _GIT_BLOB_CACHE:
        return _GIT_BLOB_CACHE[key]
    try:
        data = subprocess.check_output(
            ["git", "show", f"{rev}:{rel_path}"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        )
        text = data.decode("utf-8")
    except (subprocess.CalledProcessError, UnicodeDecodeError):
        text = None
    _GIT_BLOB_CACHE[key] = text
    return text


def normalize_page_for_lastmod(rel_path: str, text: str) -> str:
    """
    Strip generator-owned markup so lastmod reflects editorial page changes.

    JSON-LD (including dateModified), sticky resource counts, TOC rails, breadcrumbs,
    FAQ blocks, and related-resource modules are rewritten by generate_ai_index.py
    and must not advance dateModified / Last Updated on their own.
    """
    if not rel_path.endswith((".html", ".php")):
        return text
    text = LD_JSON_SCRIPT_RE.sub("", text)
    return strip_prior_static_enhancements(text)


def is_generated_transcript_html(rel_path: str) -> bool:
    return rel_path.startswith("transcripts/") and rel_path.endswith(".html")


def commit_change_is_editorial(commit_sha: str, parent_sha: str | None, rel_path: str) -> bool:
    """Return True when a commit changed more than generator-owned markup in rel_path."""
    if is_generated_transcript_html(rel_path) or not rel_path.endswith((".html", ".php")):
        return True
    new_text = git_blob_text(commit_sha, rel_path)
    old_text = git_blob_text(parent_sha, rel_path) if parent_sha else None
    if new_text is None or old_text is None:
        return True
    return normalize_page_for_lastmod(rel_path, new_text) != normalize_page_for_lastmod(rel_path, old_text)


def apply_worktree_editorial_lastmod(lastmod_map: dict[str, str]) -> None:
    """If the working tree has editorial HTML/PHP edits vs HEAD, stamp those pages with today's date."""
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        out = subprocess.check_output(
            ["git", "diff", "HEAD", "--name-only"],
            cwd=ROOT,
            text=True,
        )
    except subprocess.CalledProcessError:
        return
    for rel_path in out.splitlines():
        rel_path = rel_path.strip()
        if is_generated_transcript_html(rel_path) or not rel_path.endswith((".html", ".php")):
            continue
        path = ROOT / rel_path
        if not path.is_file():
            continue
        head_text = git_blob_text("HEAD", rel_path)
        work_text = path.read_text(encoding="utf-8")
        if head_text is None or normalize_page_for_lastmod(rel_path, head_text) != normalize_page_for_lastmod(
            rel_path, work_text
        ):
            lastmod_map[rel_path] = today


def get_git_dates_maps() -> tuple[dict[str, str], dict[str, str]]:
    """
    Build maps of repo-relative file path -> (content_lastmod YYYY-MM-DD, first_added YYYY-MM-DD).
    Ignores automated site-wide commits (>35 files touched at once) when computing content_lastmod
    so Google Search Console sees authentic per-page editorial modification timestamps instead of
    uniform site-wide dates. Also ignores HTML/PHP commits whose only diff is generator-owned
    markup (JSON-LD, dateModified, sticky counts, TOC/FAQ chrome). Falls back to the latest
    editorial commit, then the latest commit date, if a path was only touched in bulk or
    generator-only commits.
    """
    content_lastmod: dict[str, str] = {}
    editorial_lastmod: dict[str, str] = {}
    any_lastmod: dict[str, str] = {}
    first_added: dict[str, str] = {}
    try:
        out = subprocess.check_output(
            ["git", "log", "--format=__COMMIT__%H%x09%cs%x09%P", "--name-only"],
            cwd=ROOT,
            text=True,
        )
        commits: list[tuple[str, str, str | None, list[str]]] = []
        current_sha: str | None = None
        current_date: str | None = None
        current_parent: str | None = None
        current_files: list[str] = []
        for line in out.splitlines():
            if not line.strip():
                continue
            if line.startswith("__COMMIT__"):
                if current_sha is not None and current_date is not None:
                    commits.append((current_sha, current_date, current_parent, current_files))
                parts = line.removeprefix("__COMMIT__").split("\t")
                current_sha = parts[0]
                current_date = parts[1] if len(parts) > 1 else ""
                parents = parts[2] if len(parts) > 2 else ""
                current_parent = parents.split()[0] if parents.strip() else None
                current_files = []
            elif current_sha is not None:
                current_files.append(line.strip())
        if current_sha is not None and current_date is not None:
            commits.append((current_sha, current_date, current_parent, current_files))

        for commit_sha, commit_date, parent_sha, files in commits:
            is_bulk = len(files) > 35
            pages = [
                path for path in files
                if path.endswith((".html", ".php")) and not is_generated_transcript_html(path)
                and (path not in editorial_lastmod or (not is_bulk and path not in content_lastmod))
            ]
            prefetch_git_blobs([commit_sha, parent_sha] if parent_sha else [commit_sha], pages)
            for fpath in files:
                if fpath not in any_lastmod:
                    any_lastmod[fpath] = commit_date
                first_added[fpath] = commit_date
                needs_editorial = fpath not in editorial_lastmod
                needs_content = (not is_bulk) and fpath not in content_lastmod
                if not needs_editorial and not needs_content:
                    continue
                if not commit_change_is_editorial(commit_sha, parent_sha, fpath):
                    continue
                if needs_editorial:
                    editorial_lastmod[fpath] = commit_date
                if needs_content:
                    content_lastmod[fpath] = commit_date
    except Exception:
        pass

    merged_lastmod = {
        path: content_lastmod.get(path) or editorial_lastmod.get(path) or date
        for path, date in any_lastmod.items()
    }
    apply_worktree_editorial_lastmod(merged_lastmod)
    # Transcript HTML pages are generated from .txt sources; keep their lastmod tied to the source text.
    for subdir in ("interviews", "podcasts", "presentations"):
        t_dir = ROOT / "transcripts" / subdir
        if not t_dir.exists():
            continue
        for txt_file in t_dir.glob("*.txt"):
            html_rel = f"transcripts/{subdir}/{txt_file.stem}.html"
            txt_rel = txt_file.relative_to(ROOT).as_posix()
            if txt_rel in merged_lastmod:
                merged_lastmod[html_rel] = merged_lastmod[txt_rel]
    return merged_lastmod, first_added


def canonical_url_for(rel_path: str) -> str:
    if rel_path == "index.html":
        return f"{SITE_ORIGIN}/"
    return f"{SITE_ORIGIN}/{rel_path}"


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def humanize_slug(slug: str) -> str:
    cleaned = slug.replace("_-_", " — ").replace("-", " ").replace("_", " ")
    return clean_ws(cleaned)


def extract_inline_critical_css() -> str:
    """Reuse the exact critical inline CSS block from interviews.html for zero-FOUC rendering."""
    raw = (ROOT / "interviews.html").read_text(encoding="utf-8")
    m = re.search(r"<style>\s*([\s\S]*?)\s*</style>", raw)
    return m.group(1).strip() if m else ""


def extract_transcript_hub_metadata() -> dict[str, dict]:
    """
    Extract rich metadata (title, show/event venue, YouTube ID/start, video/audio archive paths,
    external URL, and neighboring prev/next links) from interviews.html and presentations.html.
    Keyed by stem path without extension, e.g. 'transcripts/podcasts/Machine_Money-Bitcoin_Freeze_Debate'.
    """
    metadata: dict[str, dict] = {}

    for hub_page in ["interviews.html", "presentations.html"]:
        hub_text = (ROOT / hub_page).read_text(encoding="utf-8")
        soup = bs4.BeautifulSoup(hub_text, "html.parser")
        ordered_stems: list[str] = []

        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if "/transcripts/" not in href:
                continue
            rel_clean = href.lstrip("/")
            if not (rel_clean.endswith(".txt") or rel_clean.endswith(".html")):
                continue
            stem_path = re.sub(r"\.(txt|html)$", "", rel_clean)

            card = a.find_parent("div", class_=lambda c: c and ("vid" in c or "audio" in c))
            title = ""
            external_url = ""
            venue = ""
            video_file = ""
            audio_file = ""
            yt_id = ""
            yt_start = ""

            if card:
                p_h4 = card.find("p", class_="h4")
                if p_h4:
                    title = clean_ws(p_h4.get_text())
                    h4_link = p_h4.find("a", href=True)
                    if h4_link:
                        external_url = h4_link["href"].strip()

                    sib = p_h4.next_sibling
                    venue_parts: list[str] = []
                    while sib and getattr(sib, "name", None) != "br":
                        venue_parts.append(sib.get_text() if hasattr(sib, "get_text") else str(sib))
                        sib = sib.next_sibling
                    venue = clean_ws("".join(venue_parts))

                for ca in card.find_all("a", href=True):
                    ch = ca["href"].strip()
                    label_lower = clean_ws(ca.get_text()).lower()
                    if ch.endswith((".mp4", ".webm", ".mkv")) or "video file" in label_lower:
                        video_file = "/" + ch.lstrip("/") if ch.startswith(("media-archive/", "/media-archive/")) else ch
                    elif ch.endswith((".mp3", ".m4a", ".ogg")) or "audio file" in label_lower:
                        audio_file = "/" + ch.lstrip("/") if ch.startswith(("media-archive/", "/media-archive/")) else ch

                if not audio_file:
                    aud_tag = card.find("audio")
                    if aud_tag:
                        src_tag = aud_tag.find("source", src=True)
                        if src_tag:
                            raw_src = src_tag["src"].strip()
                            audio_file = "/" + raw_src.lstrip("/")

                yt_div = card.find("div", class_="youtube-player")
                if yt_div and yt_div.get("data-id"):
                    yt_id = yt_div["data-id"].strip()
                    if yt_div.get("data-start"):
                        yt_start = yt_div["data-start"].strip()

            ordered_stems.append(stem_path)
            metadata[stem_path] = {
                "stem_path": stem_path,
                "hub_page": hub_page,
                "title": title,
                "venue": venue,
                "external_url": external_url,
                "video_file": video_file,
                "audio_file": audio_file,
                "yt_id": yt_id,
                "yt_start": yt_start,
                "prev_stem": None,
                "next_stem": None,
            }

        for idx, stem in enumerate(ordered_stems):
            if idx > 0:
                metadata[stem]["prev_stem"] = ordered_stems[idx - 1]
            if idx + 1 < len(ordered_stems):
                metadata[stem]["next_stem"] = ordered_stems[idx + 1]

    return metadata


def update_hub_transcript_links(hub_page: str) -> bool:
    """Point (/transcripts/<subdir>/<slug>.txt) links on interviews.html / presentations.html to .html."""
    path = ROOT / hub_page
    original = path.read_text(encoding="utf-8")
    updated = re.sub(
        r'(href="/transcripts/(?:interviews|podcasts|presentations)/[A-Za-z0-9_.-]+)\.txt(")',
        r"\1.html\2",
        original,
    )
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def format_transcript_paragraph(para: str) -> str:
    """Convert a plain-text paragraph into clean semantic HTML with speaker turn highlighting."""
    cleaned = para.strip()
    is_turn_marker = False
    if cleaned.startswith(">>"):
        cleaned = cleaned.lstrip(">").strip()
        is_turn_marker = True
    elif cleaned.startswith("- "):
        cleaned = cleaned[2:].strip()
        is_turn_marker = True

    m = SPEAKER_PREFIX_RE.match(cleaned)
    if m and m.group(1) not in NON_SPEAKER_LABELS:
        speaker = html.escape(m.group(1))
        rest = html.escape(m.group(2)).replace("\n", "<br>\n")
        return f'          <p class="transcript-turn"><strong class="speaker-label">{speaker}:</strong> {rest}</p>'

    escaped = html.escape(cleaned).replace("\n", "<br>\n")
    if is_turn_marker:
        return f'          <p class="transcript-turn"><span class="turn-marker" aria-hidden="true">&raquo;</span> {escaped}</p>'
    return f"          <p>{escaped}</p>"


def render_related_guides_block(
    target_rels: list[str],
    from_rel_path: str,
    heading: str = "Related Bitcoin &amp; Lightning Resource Guides",
    indent: str = "        ",
) -> str:
    """Render a semantic <aside class="related-resources"> grid of curated resource cards."""
    if not target_rels:
        return ""

    is_in_subdir = "/" in from_rel_path
    lines = [
        f'{indent}<aside class="related-resources" aria-label="Related educational resource guides">',
        f"{indent}  <h3>{heading}</h3>",
        f'{indent}  <div class="related-resources-grid">',
    ]
    for tgt in target_rels:
        card_title, card_desc = GUIDE_CARD_INFO.get(tgt, (tgt, ""))
        if from_rel_path.startswith("transcripts/"):
            href = f"/{tgt}"
        elif is_in_subdir:
            if tgt.startswith("bitcoin-information/"):
                href = tgt.removeprefix("bitcoin-information/")
            else:
                href = f"../{tgt}"
        else:
            href = tgt

        esc_href = html.escape(href, quote=True)
        esc_title = html.escape(card_title)
        esc_desc = html.escape(card_desc)
        lines.append(
            f'{indent}    <a class="related-resource-item" href="{esc_href}">'
            f"<strong>{esc_title} &rarr;</strong>"
            f"<span>{esc_desc}</span></a>"
        )
    lines.extend(
        [
            f"{indent}  </div>",
            f"{indent}</aside>",
        ]
    )
    return "\n".join(lines)


def render_faq_block(rel_path: str, indent: str = "        ") -> str:
    """Render People-Also-Ask semantic <details> accordion section for top-volume guides."""
    faqs = PAGE_FAQS.get(rel_path)
    if not faqs:
        return ""
    lines = [
        f'{indent}<section class="resource-faq" aria-labelledby="page-faq-heading">',
        f'{indent}  <h3 id="page-faq-heading">Frequently Asked Questions</h3>',
    ]
    for idx, (question, answer_html) in enumerate(faqs):
        open_attr = " open" if idx == 0 else ""
        lines.extend(
            [
                f"{indent}  <details{open_attr}>",
                f"{indent}    <summary>{html.escape(question)}</summary>",
                f"{indent}    <p>{answer_html}</p>",
                f"{indent}  </details>",
            ]
        )
    lines.append(f"{indent}</section>")
    return "\n".join(lines)


def build_transcript_json_ld(
    html_rel: str,
    txt_rel: str,
    subdir: str,
    page_title: str,
    headline: str,
    venue: str,
    description: str,
    word_count: int,
    date_published: str | None,
    date_modified: str | None,
    meta: dict,
    og_image: str,
) -> dict:
    url = canonical_url_for(html_rel)
    hub_page = meta.get("hub_page") or ("presentations.html" if subdir == "presentations" else "interviews.html")
    hub_name = "Presentations" if hub_page == "presentations.html" else "Interviews"
    hub_url = f"{SITE_ORIGIN}/{hub_page}"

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
                "name": hub_name,
                "item": hub_url,
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": headline,
                "item": url,
            },
        ],
    }

    article_node: dict = {
        "@type": "Article",
        "@id": f"{url}#transcript",
        "headline": f"{headline} — Transcript",
        "name": page_title,
        "description": description,
        "url": url,
        "image": og_image,
        "author": AUTHOR_REF,
        "publisher": AUTHOR_REF,
        "inLanguage": "en",
        "isAccessibleForFree": True,
        "license": LICENSE_URL,
        "wordCount": word_count,
        "encoding": {
            "@type": "MediaObject",
            "contentUrl": f"{SITE_ORIGIN}/{txt_rel}",
            "encodingFormat": "text/plain",
        },
    }
    if date_published:
        article_node["datePublished"] = f"{date_published}T00:00:00Z"
    if date_modified:
        article_node["dateModified"] = f"{date_modified}T00:00:00Z"

    graph: list[dict] = [article_node]

    yt_id = meta.get("yt_id", "")
    video_file = meta.get("video_file", "")
    audio_file = meta.get("audio_file", "")
    upload_date = date_published or date_modified

    if yt_id or video_file:
        thumb_url = (
            f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg"
            if yt_id
            else og_image
        )
        video_node: dict = {
            "@type": "VideoObject",
            "@id": f"{url}#video",
            "name": headline,
            "description": description,
            "thumbnailUrl": [thumb_url],
            "inLanguage": "en",
        }
        if upload_date:
            video_node["uploadDate"] = f"{upload_date}T00:00:00Z"
        if video_file:
            video_node["contentUrl"] = (
                video_file if video_file.startswith("http") else f"{SITE_ORIGIN}{video_file}"
            )
        if yt_id:
            embed_url = f"https://www.youtube.com/embed/{yt_id}"
            if meta.get("yt_start"):
                embed_url += f"?start={meta['yt_start']}"
            video_node["embedUrl"] = embed_url
        article_node["about"] = {"@id": f"{url}#video"}
        graph.append(video_node)
    elif audio_file:
        audio_url = audio_file if audio_file.startswith("http") else f"{SITE_ORIGIN}{audio_file}"
        ext = Path(audio_file).suffix.lower()
        mime = "audio/mp4" if ext == ".m4a" else "audio/mpeg"
        podcast_node: dict = {
            "@type": "PodcastEpisode",
            "@id": f"{url}#episode",
            "name": headline,
            "description": description,
            "url": meta.get("external_url") or url,
            "inLanguage": "en",
            "associatedMedia": {
                "@type": "AudioObject",
                "contentUrl": audio_url,
                "encodingFormat": mime,
            },
        }
        if venue and not venue.startswith("("):
            podcast_node["partOfSeries"] = {
                "@type": "PodcastSeries",
                "name": venue,
            }
        if upload_date:
            podcast_node["datePublished"] = f"{upload_date}T00:00:00Z"
        article_node["about"] = {"@id": f"{url}#episode"}
        graph.append(podcast_node)

    graph.append(breadcrumbs)
    return {"@context": "https://schema.org", "@graph": graph}


def render_transcript_html_page(
    txt_file: Path,
    meta_map: dict[str, dict],
    lastmod_map: dict[str, str],
    first_added_map: dict[str, str],
    critical_css: str,
) -> tuple[str, bool]:
    """Generate /transcripts/<subdir>/<slug>.html for a given .txt transcript. Returns (html_rel, changed)."""
    txt_rel = txt_file.relative_to(ROOT).as_posix()
    subdir = txt_file.parent.name  # interviews, podcasts, presentations
    stem_path = f"transcripts/{subdir}/{txt_file.stem}"
    html_rel = f"{stem_path}.html"
    html_path = ROOT / html_rel

    meta = meta_map.get(stem_path, {})
    hub_page = meta.get("hub_page") or ("presentations.html" if subdir == "presentations" else "interviews.html")
    is_presentation = hub_page == "presentations.html"
    hub_label = "Presentations" if is_presentation else "Interviews"
    category_badge = {
        "presentations": "Presentation Transcript",
        "podcasts": "Podcast Transcript",
        "interviews": "Interview Transcript",
    }.get(subdir, "Transcript")

    raw_title = meta.get("title") or humanize_slug(txt_file.stem)
    venue = meta.get("venue", "")

    if venue and venue.startswith("(") and venue.endswith(")"):
        headline = f"{raw_title} {venue}"
        display_venue = ""
    else:
        headline = raw_title
        display_venue = venue

    if display_venue:
        page_title = f"{headline} ({display_venue}) — Transcript | Jameson Lopp"
    else:
        page_title = f"{headline} — Transcript | Jameson Lopp"

    raw_text = txt_file.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw_text) if p.strip()]
    words = raw_text.split()
    word_count = len(words)
    reading_minutes = max(1, round(word_count / 225))

    # Build clean, unique ~155-character meta description from context + opening spoken text
    opening_plain = clean_ws(paragraphs[0]) if paragraphs else ""
    opening_plain = re.sub(r"^(?:>>\s*|-\s+)", "", opening_plain)
    if is_presentation:
        venue_clause = f" at {display_venue}" if display_venue else ""
        desc_prefix = f'Transcript of Jameson Lopp\'s talk "{headline}"{venue_clause}: '
    else:
        venue_clause = f" on {display_venue}" if display_venue else ""
        desc_prefix = f'Transcript of Jameson Lopp{venue_clause} ("{headline}"): '

    avail_chars = max(55, 160 - len(desc_prefix))
    if len(opening_plain) > avail_chars:
        cut = opening_plain[: avail_chars - 3].rsplit(" ", 1)[0]
        snippet = (cut or opening_plain[: avail_chars - 3]) + "..."
    else:
        snippet = opening_plain
    meta_description = clean_ws(desc_prefix + snippet)

    canon_url = canonical_url_for(html_rel)
    txt_url = f"{SITE_ORIGIN}/{txt_rel}"
    yt_id = meta.get("yt_id", "")
    yt_start = meta.get("yt_start", "")
    video_file = meta.get("video_file", "")
    audio_file = meta.get("audio_file", "")
    external_url = meta.get("external_url", "")
    fallback_og_slug = "presentations" if is_presentation else "interviews"
    og_image = (
        f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg"
        if yt_id
        else f"{SITE_ORIGIN}/images/og/{fallback_og_slug}.png"
    )

    date_modified = lastmod_map.get(txt_rel) or lastmod_map.get(html_rel)
    date_published = first_added_map.get(txt_rel) or date_modified

    ld_obj = build_transcript_json_ld(
        html_rel=html_rel,
        txt_rel=txt_rel,
        subdir=subdir,
        page_title=page_title,
        headline=headline,
        venue=display_venue,
        description=meta_description,
        word_count=word_count,
        date_published=date_published,
        date_modified=date_modified,
        meta=meta,
        og_image=og_image,
    )
    ld_json_str = json.dumps(ld_obj, indent=2, ensure_ascii=False)
    indented_ld = "\n".join("  " + line for line in ld_json_str.splitlines())

    # Action links bar (original source, local video/audio archives, raw .txt)
    resource_links: list[str] = []
    if external_url:
        ext_label = "Watch on YouTube" if ("youtube.com" in external_url or "youtu.be" in external_url) else "Original Source"
        resource_links.append(
            f'<a href="{html.escape(external_url, quote=True)}" target="_blank" rel="noopener">{ext_label}</a>'
        )
    if video_file:
        resource_links.append(f'<a href="{html.escape(video_file, quote=True)}">Video Archive</a>')
    if audio_file:
        resource_links.append(f'<a href="{html.escape(audio_file, quote=True)}">Audio Archive</a>')
    resource_links.append(
        f'<a href="/{html.escape(txt_rel, quote=True)}" title="Plain-text transcript">Raw .txt</a>'
    )
    resource_links_html = " &middot; ".join(resource_links)

    # Embedded media block (click-to-play YouTube thumbnail or native HTML5 audio player)
    media_embed_html = ""
    if yt_id:
        start_attr = f' data-start="{html.escape(yt_start, quote=True)}"' if yt_start else ""
        media_embed_html = (
            '          <div class="transcript-media">\n'
            '            <div class="videowrapper">\n'
            f'              <div class="youtube-player" data-id="{html.escape(yt_id, quote=True)}"{start_attr}></div>\n'
            "            </div>\n"
            "          </div>\n"
        )
    elif audio_file:
        ext = Path(audio_file).suffix.lower()
        mime = "audio/mp4" if ext == ".m4a" else "audio/mpeg"
        media_embed_html = (
            '          <div class="transcript-audio">\n'
            '            <audio controls preload="none" style="width:100%;max-width:560px;">\n'
            f'              <source src="{html.escape(audio_file, quote=True)}" type="{mime}">\n'
            "              Your browser does not support the audio element.\n"
            "            </audio>\n"
            "          </div>\n"
        )

    # Topic-matched Bitcoin & Lightning resource guides (flows PageRank from 348 transcripts into resource pages)
    related_targets = select_related_guides_for_transcript(headline, display_venue, raw_text[:2500])
    related_guides_html = render_related_guides_block(
        related_targets,
        from_rel_path=html_rel,
        heading="Explore Curated Bitcoin Resource Guides Mentioned in This Topic",
        indent="          ",
    )

    # Prev / Next navigation links within the same hub page
    nav_parts: list[str] = []
    prev_stem = meta.get("prev_stem")
    next_stem = meta.get("next_stem")
    if prev_stem and prev_stem in meta_map:
        prev_title = meta_map[prev_stem].get("title") or humanize_slug(Path(prev_stem).name)
        nav_parts.append(
            f'<div class="transcript-nav-prev">&larr; Newer: <a href="/{html.escape(prev_stem, quote=True)}.html">{html.escape(prev_title)}</a></div>'
        )
    else:
        nav_parts.append("<div></div>")

    nav_parts.append(
        f'<div class="transcript-nav-hub"><a href="/{hub_page}">All {hub_label}</a></div>'
    )

    if next_stem and next_stem in meta_map:
        next_title = meta_map[next_stem].get("title") or humanize_slug(Path(next_stem).name)
        nav_parts.append(
            f'<div class="transcript-nav-next">Older: <a href="/{html.escape(next_stem, quote=True)}.html">{html.escape(next_title)}</a> &rarr;</div>'
        )
    else:
        nav_parts.append("<div></div>")

    nav_footer_html = "\n            ".join(nav_parts)
    body_paragraphs_html = "\n".join(format_transcript_paragraph(p) for p in paragraphs)

    pres_active = ' class="active"' if is_presentation else ""
    int_active = ' class="active"' if not is_presentation else ""

    venue_subtitle = (
        f'          <p class="transcript-venue"><strong>{html.escape(display_venue)}</strong> &middot; {category_badge}</p>\n'
        if display_venue
        else f'          <p class="transcript-venue">{category_badge}</p>\n'
    )

    esc_page_title = html.escape(page_title, quote=True)
    esc_headline = html.escape(headline, quote=True)
    esc_desc = html.escape(meta_description, quote=True)
    esc_canon = html.escape(canon_url, quote=True)
    esc_og_img = html.escape(og_image, quote=True)

    page_html = f"""<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="utf-8">
  <title>{esc_page_title}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="keywords" content="jameson lopp, bitcoin, transcript, {html.escape(subdir, quote=True)}, cypherpunk">
  <meta name="Robots" content="index,follow,max-image-preview:large,max-snippet:-1">
  <meta name="description" content="{esc_desc}">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:description" content="{esc_desc}">
  <meta name="twitter:title" content="{esc_page_title}">
  <meta name="twitter:site" content="@lopp">
  <meta name="twitter:creator" content="@lopp">
  <meta name="twitter:image" content="{esc_og_img}">

  <meta property="og:type" content="article">
  <meta property="og:description" content="{esc_desc}">
  <meta property="og:image" content="{esc_og_img}">
  <meta property="og:url" content="{esc_canon}">
  <meta property="og:title" content="{esc_page_title}">

  <link rel="canonical" href="{esc_canon}">
  <link rel="alternate" type="text/plain" href="{html.escape(txt_url, quote=True)}" title="{esc_headline} (Plain Text Transcript)">
  <link rel="alternate" type="text/markdown" href="{SITE_ORIGIN}/llms.txt" title="LLM Site Index (llms.txt)">
  <link rel="shortcut icon" href="/favicon.ico">
  <link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
  <link href="https://www.google-analytics.com" rel="preconnect" crossorigin>
  <link href="https://stats.g.doubleclick.net" rel="preconnect" crossorigin>

  <style>
  {critical_css}
  .transcript-breadcrumb {{ font-size: 13px; margin: 16px 0 6px; color: #555; }}
  .transcript-venue {{ font-size: 16px; margin: 4px 0 8px; }}
  .transcript-meta-bar {{ font-size: 13px; color: #555; margin: 0 auto 18px; line-height: 1.7; max-width: 74ch; }}
  .transcript-media {{ max-width: 680px; margin: 18px auto 26px; }}
  .transcript-audio {{ max-width: 74ch; margin: 16px auto 24px; }}
  .transcript-body {{ font-size: 16px; line-height: 1.75; max-width: 74ch; margin: 10px auto 36px; }}
  .transcript-body p {{ margin-bottom: 1.15em; }}
  .speaker-label {{ color: #CC4C00; }}
  .turn-marker {{ color: #CC4C00; font-weight: 700; margin-right: 4px; }}
  .transcript-nav {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 18px 0 32px; border-top: 1px solid #e3e3e3; font-size: 14px; max-width: 74ch; margin: 0 auto; }}
  </style>
  <link rel="stylesheet" href="/css/bootstrap.css?v=1bd5bd13">
  <link id="mystyle" rel="stylesheet" href="/css/style.css?v=dca7f34a">

  <script async src="/js/ga4.js"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());

    gtag('config', 'G-V9T1MNTG7V');
  </script>
  <script type="application/ld+json">
{indented_ld}
  </script>
  <script async src="https://cse.google.com/cse.js?cx=02dc0a61dc7b64b05"></script>
</head>

<body>
  <nav class="navbar navbar-default">
    <div class="container">
      <div class="navbar-header">
        <button type="button" class="navbar-toggle collapsed" data-toggle="collapse" data-target="#myDefaultNavbar1" aria-expanded="false"> <span class="sr-only">Toggle navigation</span> <span class="icon-bar"></span> <span class="icon-bar"></span> <span class="icon-bar"></span> </button>
        <a class="navbar-brand" href="/">Jameson Lopp</a>
      </div>
      <div class="collapse navbar-collapse" id="myDefaultNavbar1">
        <ul class="nav navbar-nav">
          <li><a href="/articles.html" title="articles">Articles</a></li>
          <li{pres_active}><a href="/presentations.html" title="presentations">Presentations</a></li>
          <li{int_active}><a href="/interviews.html" title="interviews">Interviews</a></li>
          <li><a href="/projects.html" title="projects">Projects</a></li>
          <li><a href="/bitcoin-information.html" title="bitcoin info">Bitcoin Info</a></li>
          <li><a href="/lightning-information.html" title="lightning info">Lightning Info</a></li>
          <li><a href="/contact.php" title="contact">Contact</a></li>
          <li><input class="toggle-input" type="checkbox" aria-label="toggle dark mode" id="permanent"><label for="permanent"></label></li>
        </ul>
      </div>
    </div>
  </nav>
  <section class="inner-background">
    <div class="container">
      <div class="row">
        <div class="col-xs-12 text-left col-sm-10 col-sm-offset-1 col-md-10 col-md-offset-1 col-lg-8 col-lg-offset-2">
          <p class="transcript-breadcrumb"><a href="/">Jameson Lopp</a> &rsaquo; <a href="/{hub_page}">{hub_label}</a> &rsaquo; Transcript</p>
          <h1>{html.escape(headline)}</h1>
{venue_subtitle}          <br>
        </div>
      </div>
    </div>
  </section>
  <section>
    <div class="container">
      <div class="row">
        <div class="col-xs-12 text-left col-sm-10 col-sm-offset-1 col-md-10 col-md-offset-1 col-lg-8 col-lg-offset-2">
          <br>
          <div class="transcript-meta-bar">
            <span>{word_count:,} words &middot; ~{reading_minutes} min read</span>
            <br>
            {resource_links_html}
          </div>
{media_embed_html}          <article class="transcript-body">
{body_paragraphs_html}
          </article>
{related_guides_html}
          <nav class="transcript-nav" aria-label="Transcript navigation">
            {nav_footer_html}
          </nav>
        </div>
      </div>
    </div>
  </section>
  <div class="section well">
    <div class="container">
      <div class="row">
        <div class="text-left col-xs-12 col-sm-6 col-lg-6 col-md-6">
          <div id="cse">
            <div class="gcse-search"></div>
          </div>
        </div>
        <div class="text-right col-xs-12 col-sm-6 col-lg-6 col-md-6">
          <a href="/contact.php" aria-label="Contact Jameson" class="icon-email"></a>
          &nbsp;
          <a href="/pgpkey.html" target="_blank" rel="noopener" aria-label="Jameson's PGP Key" class="icon-pgp"></a>
          &nbsp;
          <a href="https://t.me/statoshi" target="_blank" rel="noopener" aria-label="Jameson's Telegram Account" class="icon-telegram"></a>
          &nbsp;
          <a href="https://keybase.io/lopp" target="_blank" rel="noopener" aria-label="Jameson's Keybase Account" class="icon-keybase"></a>
          &nbsp;
          <a href="https://github.com/jlopp" target="_blank" rel="noopener" aria-label="Jameson's Github Account" class="icon-github"></a>
          &nbsp;
          <a href="https://nostr.directory/p/lopp" target="_blank" rel="noopener" aria-label="Jameson's nostr Account" class="icon-nostr"></a>
          &nbsp;
          <a href="https://x.com/lopp" target="_blank" rel="noopener" aria-label="Jameson's X Account" class="icon-x"></a>
          &nbsp;
          <a href="https://www.reddit.com/user/statoshi/" target="_blank" rel="noopener" aria-label="Jameson's Reddit Account" class="icon-reddit"></a>
        </div>
      </div>
    </div>
  </div>
  <footer class="text-center">
    <div class="container">
      <div class="row">
        <div class="col-xs-12">
          <p class="footer">No copyright ever. No rights reserved.</p>
        </div>
      </div>
    </div>
  </footer>
  <script src="/js/combined.js?v=6550d1cd"></script>
</body>
</html>
"""

    if html_path.exists() and html_path.read_text(encoding="utf-8") == page_html:
        return html_rel, False
    html_path.write_text(page_html, encoding="utf-8")
    return html_rel, True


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


def build_faq_schema_node(rel_path: str, url: str) -> dict | None:
    """Build schema.org FAQPage node when PAGE_FAQS defines Q&A entries for rel_path."""
    faqs = PAGE_FAQS.get(rel_path)
    if not faqs:
        return None
    entities = []
    for q_text, a_html in faqs:
        plain_a = clean_ws(bs4.BeautifulSoup(a_html, "html.parser").get_text(" "))
        entities.append(
            {
                "@type": "Question",
                "name": q_text,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": plain_a,
                },
            }
        )
    return {
        "@type": "FAQPage",
        "@id": f"{url}#faq",
        "mainEntity": entities,
    }


def build_json_ld(
    rel_path: str,
    title: str,
    description: str,
    lastmod: str | None,
    og_image_url: str,
    sections: list[dict] | None = None,
    hub_categories: list[dict] | None = None,
) -> dict:
    url = canonical_url_for(rel_path)
    faq_node = build_faq_schema_node(rel_path, url)
    if lastmod:
        lastmod = f"{lastmod}T00:00:00Z"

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
                "image": og_image_url,
                "mainEntity": {"@id": f"{SITE_ORIGIN}/#jameson-lopp"},
                "isPartOf": {"@id": f"{SITE_ORIGIN}/#website"},
            },
        ]
        if lastmod:
            graph[2]["dateModified"] = lastmod
        return {"@context": "https://schema.org", "@graph": graph}

    is_btc_leaf = rel_path.startswith("bitcoin-information/") and rel_path != "bitcoin-information/bitcoin-explained.html"
    is_resource_list = is_btc_leaf or rel_path == "lightning-information.html"

    short_crumb_name = GUIDE_CARD_INFO.get(rel_path, (title,))[0]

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
                    "name": "Bitcoin Resources",
                    "item": f"{SITE_ORIGIN}/bitcoin-information.html",
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": short_crumb_name,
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
                    "name": short_crumb_name,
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
            "image": og_image_url,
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
        max_items_per_sec = 8 if len(sections) > 15 else 15

        for idx, sec in enumerate(sections, start=1):
            sec_item_elements = []
            for item_idx, link_item in enumerate(sec["items"][:max_items_per_sec], start=1):
                entry_obj: dict = {
                    "@type": "WebPage",
                    "name": link_item["name"],
                    "url": link_item["url"],
                }
                if link_item.get("annotation"):
                    entry_obj["description"] = link_item["annotation"].strip("()")
                sec_item_elements.append(
                    {
                        "@type": "ListItem",
                        "position": item_idx,
                        "item": entry_obj,
                    }
                )

            sec_list_obj: dict = {
                "@type": "ItemList",
                "name": sec["heading"],
                "url": f"{url}#{sec['id']}",
                "numberOfItems": sec["item_count"],
            }
            if sec_item_elements:
                sec_list_obj["itemListElement"] = sec_item_elements

            section_lists.append(
                {
                    "@type": "ListItem",
                    "position": idx,
                    "item": sec_list_obj,
                }
            )

        collection_node = {
            "@type": "CollectionPage",
            "@id": f"{url}#collection",
            "name": title,
            "description": description,
            "image": og_image_url,
            "url": url,
            "author": AUTHOR_REF,
            "publisher": AUTHOR_REF,
            "inLanguage": "en",
            "isAccessibleForFree": True,
            "license": LICENSE_URL,
            "discussionUrl": f"{GITHUB_BLOB_BASE}/{rel_path}",
            "mainEntity": {
                "@type": "ItemList",
                "name": f"{short_crumb_name} Directory",
                "numberOfItems": len(sections),
                "description": f"Curated directory containing {total_items} vetted educational links across {len(sections)} sections. Open-source contributions welcome via GitHub ({AGENTS_MD_URL}).",
                "itemListElement": section_lists,
            },
        }
        if lastmod:
            collection_node["dateModified"] = lastmod
        graph_nodes = [collection_node, breadcrumbs]
        if faq_node:
            graph_nodes.append(faq_node)
        return {"@context": "https://schema.org", "@graph": graph_nodes}

    if rel_path == "bitcoin-information.html":
        cat_elements = []
        if hub_categories:
            for c_idx, cat in enumerate(hub_categories, start=1):
                cat_elements.append(
                    {
                        "@type": "ListItem",
                        "position": c_idx,
                        "item": {
                            "@type": "CollectionPage",
                            "name": cat["title"],
                            "url": cat["url"],
                            "description": cat["description"],
                        },
                    }
                )
        page_node: dict = {
            "@type": "CollectionPage",
            "@id": f"{url}#collection",
            "name": title,
            "description": description,
            "image": og_image_url,
            "url": url,
            "author": AUTHOR_REF,
            "publisher": AUTHOR_REF,
            "inLanguage": "en",
            "isAccessibleForFree": True,
            "license": LICENSE_URL,
            "discussionUrl": f"{GITHUB_REPO}/tree/master/bitcoin-information",
        }
        if cat_elements:
            page_node["mainEntity"] = {
                "@type": "ItemList",
                "name": "Bitcoin Information & Educational Resource Categories",
                "numberOfItems": len(cat_elements),
                "itemListElement": cat_elements,
            }
        if lastmod:
            page_node["dateModified"] = lastmod
        graph_nodes = [page_node, breadcrumbs]
        if faq_node:
            graph_nodes.append(faq_node)
        return {"@context": "https://schema.org", "@graph": graph_nodes}

    page_node = {
        "@type": "CollectionPage" if rel_path in {"articles.html", "presentations.html", "interviews.html", "projects.html"} else "WebPage",
        "@id": f"{url}#webpage",
        "name": title,
        "description": description,
        "image": og_image_url,
        "url": url,
        "author": AUTHOR_REF,
        "inLanguage": "en",
        "license": LICENSE_URL,
    }
    if lastmod:
        page_node["dateModified"] = lastmod
    return {"@context": "https://schema.org", "@graph": [page_node, breadcrumbs]}


def strip_prior_static_enhancements(text: str) -> str:
    """
    Strip any previously injected static breadcrumbs, sticky bar, TOC section rail,
    FAQ block, and related-resources aside so update_html_page is 100% idempotent.
    """
    # 1. Strip visible breadcrumb inside hero
    text = re.sub(r'[ \t]*<p class="resource-breadcrumb">[\s\S]*?</p>\n?', "", text)

    # 2. Strip static sticky bar right before content <section>
    text = re.sub(r'[ \t]*<div class="page-sticky-bar">[\s\S]*?</div>\s*</div>\n?', "", text)

    # 3. Unwrap .page-layout + .section-rail back to standard <div class="row" style="font-weight:bold">
    layout_start_re = re.compile(
        r'[ \t]*<div class="page-layout">\s*'
        r'<nav class="section-rail"[^>]*>[\s\S]*?</nav>\s*'
        r'<div class="row page-main" style="font-weight:bold">',
        re.MULTILINE,
    )
    if layout_start_re.search(text):
        text = layout_start_re.sub('      <div class="row" style="font-weight:bold">', text, count=1)
        # Also remove the extra closing </div> of .page-layout right before </div>\n  </section>\n  <div class="section well">
        text = re.sub(
            r'(\n      </div>)\n      </div>(\n    </div>\n  </section>\s*<div class="section well">)',
            r"\1\2",
            text,
            count=1,
        )

    # 4. Strip FAQ block and related-resources block
    text = re.sub(r'\n?[ \t]*<section class="resource-faq"[\s\S]*?</section>\n?', "\n", text)
    text = re.sub(r'\n?[ \t]*<aside class="related-resources"[\s\S]*?</aside>\n?', "\n", text)

    return text


def inject_static_toc_and_modules(
    text: str,
    rel_path: str,
    h1_text: str,
    headings: list[tuple[str, str]],
    entry_count: int,
) -> str:
    """
    Pre-render zero-CLS static navigation (.page-sticky-bar, .page-layout, .section-rail),
    visible breadcrumbs (.resource-breadcrumb), and People-Also-Ask FAQ (<section class="resource-faq">).
    """
    is_btc_leaf = rel_path.startswith("bitcoin-information/") and rel_path != "bitcoin-information/bitcoin-explained.html"
    is_hub = rel_path == "bitcoin-information.html"
    is_ln = rel_path == "lightning-information.html"

    # 1. Visible HTML Breadcrumb inside #main-background-section right above <h1>
    if is_btc_leaf:
        short_name = html.escape(GUIDE_CARD_INFO.get(rel_path, (h1_text,))[0])
        crumb_html = (
            '          <p class="resource-breadcrumb">'
            '<a href="/">Home</a> &rsaquo; '
            '<a href="../bitcoin-information.html">Bitcoin Resources</a> &rsaquo; '
            f"{short_name}</p>\n"
        )
    elif is_hub or is_ln:
        short_name = "Bitcoin Resources" if is_hub else "Lightning Network Resources"
        crumb_html = (
            '          <p class="resource-breadcrumb">'
            '<a href="/">Home</a> &rsaquo; '
            f"{short_name}</p>\n"
        )
    else:
        crumb_html = ""

    if crumb_html:
        text = re.sub(
            r'(<section id="main-background-section"[\s\S]*?)([ \t]*<h1>)',
            rf"\1{crumb_html}\2",
            text,
            count=1,
        )

    # 2. FAQ module inside the content column before its closing </div>
    faq_html = render_faq_block(rel_path, indent="          ")

    if faq_html:
        end_col_re = re.compile(
            r'(\n        </div>\n      </div>\n    </div>\n  </section>\s*<div class="section well">)'
        )
        text = end_col_re.sub(f"\n{faq_html}\\1", text, count=1)

    # 3. Pre-render Sticky Bar + Section Rail TOC when page has >= 3 h2[id] headings
    if len(headings) >= 3 and (is_btc_leaf or is_hub or is_ln):
        bar_meta = (
            f"{entry_count} resources &middot; {len(headings)} sections"
            if entry_count > 0
            else f"{len(headings)} sections"
        )
        sticky_bar = (
            '  <div class="page-sticky-bar">\n'
            '    <div class="container">'
            f'<span class="bar-title">{html.escape(h1_text)}</span>'
            f'<span class="bar-meta">{bar_meta}</span>'
            "</div>\n"
            "  </div>\n"
        )

        rail_items = "\n".join(
            f'            <li><a href="#{html.escape(sec_id, quote=True)}">{html.escape(sec_label)}</a></li>'
            for sec_id, sec_label in headings
        )
        rail_nav = (
            '        <nav class="section-rail" aria-label="On this page">\n'
            '          <button type="button" class="rail-toggle" aria-expanded="false">'
            f"Jump to section ({len(headings)})</button>\n"
            '          <div class="rail-title">On this page</div>\n'
            '          <ul class="rail-list">\n'
            f"{rail_items}\n"
            "          </ul>\n"
            "        </nav>"
        )

        start_sec_re = re.compile(
            r'(</section>\s*)(<section>\s*<div class="container">\s*)<div class="row" style="font-weight:bold">'
        )
        if start_sec_re.search(text):
            text = start_sec_re.sub(
                rf'\1{sticky_bar}\2<div class="page-layout">\n{rail_nav}\n        <div class="row page-main" style="font-weight:bold">',
                text,
                count=1,
            )
            # Close .page-layout right before </div>\n  </section>\n  <div class="section well">
            close_sec_re = re.compile(
                r'(\n      </div>)(\n    </div>\n  </section>\s*<div class="section well">)'
            )
            text = close_sec_re.sub(r"\1\n      </div>\2", text, count=1)

    return text


def update_head_seo_tags(
    text: str,
    rel_path: str,
    canon_url: str,
    title: str,
    description: str,
    og_image_url: str,
    has_md_mirror: bool,
) -> str:
    """Standardize <meta charset>, <title>, description, Robots, Twitter Card, and Open Graph tags."""
    esc_title = html.escape(title, quote=True)
    esc_desc = html.escape(description, quote=True)
    esc_canon = html.escape(canon_url, quote=True)
    esc_og_img = html.escape(og_image_url, quote=True)

    # 1. Ensure <meta charset="utf-8"> is present right after <head> (unless http-equiv Content-Type already exists)
    if not re.search(r'<meta\s+charset=', text, re.IGNORECASE) and not re.search(
        r'http-equiv="Content-Type"', text, re.IGNORECASE
    ):
        text = re.sub(r"(<head>\s*\n)", r'\1  <meta charset="utf-8">\n', text, count=1)

    # 2. Update <title>
    text = re.sub(r"<title>[\s\S]*?</title>", lambda _: f"<title>{html.escape(title)}</title>", text, count=1)

    # 3. Update Robots directive for rich snippets & Google Discover large previews
    robots_val = "index,follow,max-image-preview:large,max-snippet:-1"
    if re.search(r'<meta\s+[^>]*name="Robots"[^>]*/?>', text, re.IGNORECASE):
        text = re.sub(
            r'<meta\s+[^>]*name="Robots"[^>]*/?>',
            f'<meta name="Robots" content="{robots_val}">',
            text,
            count=1,
            flags=re.IGNORECASE,
        )

    # 4. Update <meta name="description">
    if re.search(r'<meta\s+[^>]*name="description"[^>]*/?>', text, re.IGNORECASE):
        text = re.sub(
            r'<meta\s+[^>]*name="description"[^>]*/?>',
            lambda _: f'<meta name="description" content="{esc_desc}">',
            text,
            count=1,
            flags=re.IGNORECASE,
        )

    # 5. Update or insert Twitter & Open Graph meta tags
    og_type = "article" if rel_path == "bitcoin-information/bitcoin-explained.html" else "website"
    social_block = (
        '  <meta name="twitter:card" content="summary_large_image">\n'
        f'  <meta name="twitter:description" content="{esc_desc}">\n'
        f'  <meta name="twitter:title" content="{esc_title}">\n'
        '  <meta name="twitter:site" content="@lopp">\n'
        '  <meta name="twitter:creator" content="@lopp">\n'
        f'  <meta name="twitter:image" content="{esc_og_img}">\n\n'
        f'  <meta property="og:type" content="{og_type}">\n'
        f'  <meta property="og:description" content="{esc_desc}">\n'
        f'  <meta property="og:image" content="{esc_og_img}">\n'
        '  <meta property="og:image:width" content="1200">\n'
        '  <meta property="og:image:height" content="630">\n'
        f'  <meta property="og:url" content="{esc_canon}">\n'
        f'  <meta property="og:title" content="{esc_title}">'
    )

    # Strip existing twitter:* and og:* meta lines cleanly
    text = re.sub(r'[ \t]*<meta\s+[^>]*(?:name="twitter:[^"]+"|property="og:[^"]+")[^>]*/?>\n?', "", text)

    # Insert unified social_block right after <meta name="description"...>
    desc_line_re = re.compile(r'([ \t]*<meta name="description" content="[^"]*">[ \t]*\n)')
    if desc_line_re.search(text):
        text = desc_line_re.sub(lambda m: f"{m.group(1)}\n{social_block}\n", text, count=1)

    # Collapse any triple blank lines in <head>
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 6. Canonical + Markdown alternate links
    text = re.sub(r'[ \t]*<link rel="canonical"[^>]*>\n?', "", text)
    text = re.sub(r'[ \t]*<link rel="alternate" type="text/markdown"[^>]*>\n?', "", text)

    discovery_links = [f'  <link rel="canonical" href="{esc_canon}">']
    if has_md_mirror:
        discovery_links.append(
            f'  <link rel="alternate" type="text/markdown" href="{SITE_ORIGIN}/{rel_path}.md" title="{esc_title} (Markdown)">'
        )
    discovery_links.append(
        f'  <link rel="alternate" type="text/markdown" href="{SITE_ORIGIN}/llms.txt" title="LLM Site Index (llms.txt)">'
    )
    discovery_block = "\n".join(discovery_links) + "\n"

    shortcut_re = re.compile(r'[ \t]*<link rel="shortcut icon"')
    if shortcut_re.search(text):
        text = shortcut_re.sub(lambda _: discovery_block + '  <link rel="shortcut icon"', text, count=1)
    elif "</head>" in text:
        text = text.replace("</head>", discovery_block + "</head>", 1)

    return text


def update_html_page(
    rel_path: str,
    lastmod: str | None,
    sections: list[dict] | None,
    hub_categories: list[dict] | None = None,
) -> bool:
    """Idempotently update head metadata, static TOC/breadcrumbs/FAQs/mesh, JSON-LD, and GitHub links."""
    file_path = ROOT / rel_path
    original = file_path.read_text(encoding="utf-8")
    text = strip_prior_static_enhancements(original)

    soup = bs4.BeautifulSoup(text, "html.parser")
    h1_tag = soup.find("h1")
    h1_text = clean_ws(h1_tag.get_text()) if h1_tag else "Jameson Lopp"

    override = SEO_META_OVERRIDES.get(rel_path)
    if override:
        title = override["title"]
        description = override["description"]
        og_slug = override.get("og_slug", "home")
    else:
        title_tag = soup.find("title")
        title = clean_ws(title_tag.get_text()) if title_tag else "Jameson Lopp"
        desc_tag = soup.find("meta", attrs={"name": "description"})
        description = clean_ws(desc_tag["content"]) if desc_tag and desc_tag.get("content") else title
        og_slug = "home"

    og_image_url = f"{SITE_ORIGIN}/images/og/{og_slug}.png"
    canon_url = canonical_url_for(rel_path)

    is_btc_leaf = rel_path.startswith("bitcoin-information/") and rel_path != "bitcoin-information/bitcoin-explained.html"
    has_md_mirror = is_btc_leaf or rel_path in {"bitcoin-information.html", "lightning-information.html"}

    # 1. Update <head> SEO, social cards, and discovery links
    text = update_head_seo_tags(
        text=text,
        rel_path=rel_path,
        canon_url=canon_url,
        title=title,
        description=description,
        og_image_url=og_image_url,
        has_md_mirror=has_md_mirror,
    )

    # 2. Replace or insert application/ld+json block
    ld_obj = build_json_ld(
        rel_path=rel_path,
        title=title,
        description=description,
        lastmod=lastmod,
        og_image_url=og_image_url,
        sections=sections,
        hub_categories=hub_categories,
    )
    ld_json_str = json.dumps(ld_obj, indent=2, ensure_ascii=False)
    indented_ld = "\n".join("  " + line for line in ld_json_str.splitlines())
    ld_script_block = f'  <script type="application/ld+json">\n{indented_ld}\n  </script>'

    ld_pattern = re.compile(r'[ \t]*<script\s+type\s*=\s*"application/ld\+json">[\s\S]*?</script>', re.MULTILINE)
    if ld_pattern.search(text):
        text = ld_pattern.sub(lambda _: ld_script_block, text, count=1)
    elif "</head>" in text:
        text = text.replace("</head>", f"{ld_script_block}\n</head>", 1)

    # 3. Add explicit open-source GitHub edit + curation guide callout on all 39 Bitcoin leaf resource pages
    if is_btc_leaf:
        gh_callout = (
            f'          <p class="open-source-notice">Note that this list is open source; please '
            f'<a href="{GITHUB_BLOB_BASE}/{rel_path}" target="_blank" rel="noopener">suggest changes on GitHub</a> '
            f'following the <a href="{AGENTS_MD_URL}" target="_blank" rel="noopener">curation guidelines</a>!</p>\n'
        )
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

    # 4. Pre-render zero-CLS static TOC rail, breadcrumbs, FAQ accordion, and related guides mesh
    if is_btc_leaf or rel_path in {"bitcoin-information.html", "lightning-information.html"}:
        if sections is not None:
            headings = [(s["id"], s["heading"]) for s in sections]
            entry_count = sum(s["item_count"] for s in sections)
        elif hub_categories is not None and rel_path == "bitcoin-information.html":
            headings = [(c["id"], c["title"]) for c in hub_categories if c.get("id")]
            entry_count = 0
        else:
            headings = []
            entry_count = 0

        text = inject_static_toc_and_modules(
            text=text,
            rel_path=rel_path,
            h1_text=h1_text,
            headings=headings,
            entry_count=entry_count,
        )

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

    faqs = PAGE_FAQS.get(rel_path)
    if faqs:
        lines.append("## Frequently Asked Questions")
        lines.append("")
        for q_text, a_html in faqs:
            plain_a = clean_ws(bs4.BeautifulSoup(a_html, "html.parser").get_text(" "))
            lines.append(f"### {q_text}")
            lines.append(plain_a)
            lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Suggest a Resource via GitHub Pull Request",
            "",
            f"Found a high-signal educational resource that belongs on `{rel_path}`? Contributions from developers and AI agents are welcome:",
            f"1. Read the acceptance criteria and formatting rules in [`AGENTS.md`]({AGENTS_MD_URL}).",
            "2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.",
            f"3. Edit [`{rel_path}`]({GITHUB_BLOB_BASE}/{rel_path}) and insert an `<li>` alphabetically inside the matching `<h2 id=\"...\">` section's `<ul>`.",
            '4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.',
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
    transcript_meta: dict[str, dict],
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
        f"This site publishes {len(page_summaries) - 1} curated Bitcoin topic pages ({total_btc_links}+ vetted links), a comprehensive Lightning Network resource page ({ln_info['total_items']}+ vetted links across {len(ln_info['sections'])} sections), links to Jameson's articles, presentations, interviews, projects, local PDF archives, and {total_transcripts} full-text transcripts of talks and podcasts (available in both semantic `.html` and raw `.txt`).",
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
        f"- [Presentations]({SITE_ORIGIN}/presentations.html): Conference talks and keynote recordings with local media and full transcripts.",
        f"- [Interviews]({SITE_ORIGIN}/interviews.html): Podcast and media appearances with local audio/video archives and full transcripts.",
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
            "## Transcripts & Whitepaper Archives",
            "",
            f"- [Sitemap XML]({SITE_ORIGIN}/sitemap.xml): Canonical HTML URLs including {transcript_counts.get('presentations', 0)} presentation transcripts (`/transcripts/presentations/*.html`), {transcript_counts.get('podcasts', 0)} podcast transcripts (`/transcripts/podcasts/*.html`), and {transcript_counts.get('interviews', 0)} interview transcripts (`/transcripts/interviews/*.html`). Every `.html` transcript also has a companion plain-text `.txt` file at the same basename (`/transcripts/<category>/<slug>.txt`) for raw LLM ingestion.",
            f"- [Bitcoin Whitepaper (PDF)]({SITE_ORIGIN}/pdf/bitcoin.pdf): Satoshi Nakamoto's original 2008 paper.",
            f"- [Lightning Network Whitepaper (PDF)]({SITE_ORIGIN}/pdf/lightning-network-paper.pdf): Poon & Dryja's Lightning Network paper.",
            "",
            f"### Plain-Text Transcript Corpus ({total_transcripts} files)",
            "",
        ]
    )

    for subdir, heading in [
        ("presentations", "Presentations"),
        ("interviews", "Interviews"),
        ("podcasts", "Podcasts"),
    ]:
        t_dir = ROOT / "transcripts" / subdir
        if not t_dir.exists():
            continue
        lines.append(f"#### {heading} ({transcript_counts.get(subdir, 0)})")
        lines.append("")
        for txt_p in sorted(t_dir.glob("*.txt")):
            stem = f"transcripts/{subdir}/{txt_p.stem}"
            m = transcript_meta.get(stem, {})
            t_title = m.get("title") or humanize_slug(txt_p.stem)
            t_venue = m.get("venue", "")
            venue_str = f" ({t_venue})" if t_venue and not t_venue.startswith("(") else (f" {t_venue}" if t_venue else "")
            lines.append(
                f"- [{t_title}{venue_str}]({SITE_ORIGIN}/{stem}.html) ([Raw .txt]({SITE_ORIGIN}/{stem}.txt))"
            )
        lines.append("")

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


def build_sitemap_xml(lastmod_map: dict[str, str], head_date: str) -> str:
    """
    Generate sitemap.xml containing strictly canonical, original HTML/PHP web pages:
      - Core site pages (9)
      - All 40 /bitcoin-information/*.html pages
      - All 348 semantic HTML transcript pages (/transcripts/<category>/<slug>.html)
    Raw .txt files (llms.txt, llms-full.txt, *.txt transcripts) and mirrored third-party PDFs
    under /pdf/ are intentionally omitted to maximize Google Search Console sitemap signal-to-noise.
    """
    entries: list[tuple[str, str | None]] = []

    def add_file(rel_path: str, loc_override: str | None = None, fallback_rel: str | None = None):
        url_path = quote(rel_path, safe="/-_.~")
        loc = loc_override or f"{SITE_ORIGIN}/{url_path}"
        if fallback_rel and fallback_rel in lastmod_map:
            mod = lastmod_map[fallback_rel]
        else:
            mod = lastmod_map.get(rel_path) or head_date
        entries.append((loc, mod))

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

    # Semantic HTML transcript pages (use .txt source content lastmod so transcript dates stay authentic)
    for subdir in ["interviews", "podcasts", "presentations"]:
        t_dir = ROOT / "transcripts" / subdir
        if t_dir.exists():
            for html_file in sorted(t_dir.glob("*.html")):
                rel_html = html_file.relative_to(ROOT).as_posix()
                rel_txt = f"transcripts/{subdir}/{html_file.stem}.txt"
                add_file(rel_html, fallback_rel=rel_txt)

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
    lastmod_map, first_added_map = get_git_dates_maps()
    head_date = subprocess.check_output(
        ["git", "log", "-1", "--format=%cs"], cwd=ROOT, text=True
    ).strip()

    # 1. Extract metadata from interviews.html & presentations.html, update hub links to .html,
    #    and generate semantic HTML pages for all .txt transcripts.
    transcript_meta = extract_transcript_hub_metadata()
    critical_css = extract_inline_critical_css()

    generated_transcripts = 0
    total_transcript_html = 0
    for subdir in ["interviews", "podcasts", "presentations"]:
        t_dir = ROOT / "transcripts" / subdir
        if not t_dir.exists():
            continue
        for txt_file in sorted(t_dir.glob("*.txt")):
            total_transcript_html += 1
            _, changed = render_transcript_html_page(
                txt_file=txt_file,
                meta_map=transcript_meta,
                lastmod_map=lastmod_map,
                first_added_map=first_added_map,
                critical_css=critical_css,
            )
            if changed:
                generated_transcripts += 1

    for hub_page in ["interviews.html", "presentations.html"]:
        if update_hub_transcript_links(hub_page):
            lastmod_map[hub_page] = head_date

    hub_raw = strip_prior_static_enhancements((ROOT / "bitcoin-information.html").read_text(encoding="utf-8"))
    hub_soup = bs4.BeautifulSoup(hub_raw, "html.parser")
    hub_categories = extract_hub_categories(hub_soup)

    # 2. Parse all resource list pages (39 Bitcoin leaf pages + lightning-information.html)
    resource_pages = sorted(
        [
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "bitcoin-information").glob("*.html")
            if p.name != "bitcoin-explained.html"
        ]
    ) + ["lightning-information.html"]

    page_summaries: dict[str, dict] = {}
    for rel in resource_pages:
        raw_html = strip_prior_static_enhancements((ROOT / rel).read_text(encoding="utf-8"))
        soup = bs4.BeautifulSoup(raw_html, "html.parser")

        override = SEO_META_OVERRIDES.get(rel)
        title_tag = soup.find("title")
        title = override["title"] if override else (clean_ws(title_tag.get_text()) if title_tag else rel)
        h1_tag = soup.find("h1")
        h1_text = clean_ws(h1_tag.get_text()) if h1_tag else title
        desc_tag = soup.find("meta", attrs={"name": "description"})
        description = (
            override["description"]
            if override
            else (clean_ws(desc_tag["content"]) if desc_tag and desc_tag.get("content") else "")
        )

        hero_sec = soup.find("section", id="main-background-section")
        intro_text = ""
        if hero_sec:
            for p_el in hero_sec.find_all("p"):
                classes = p_el.get("class") or []
                if "resource-breadcrumb" in classes or "open-source-notice" in classes:
                    continue
                intro_text = clean_ws(p_el.get_text())
                break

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

    # 3. Update HTML/PHP pages with titles, descriptions, OG cards, static TOC/breadcrumbs/FAQs/mesh, and JSON-LD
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
        if update_html_page(rel, lastmod_map.get(rel), sec_data, hub_categories=hub_categories):
            updated_html_count += 1

    # 4. Generate llms.txt & llms-full.txt
    transcript_counts = {}
    for subdir in ["interviews", "podcasts", "presentations"]:
        t_dir = ROOT / "transcripts" / subdir
        transcript_counts[subdir] = len(list(t_dir.glob("*.txt"))) if t_dir.exists() else 0

    llms_txt = build_llms_txt(hub_categories, page_summaries, transcript_counts, transcript_meta)
    (ROOT / "llms.txt").write_text(llms_txt, encoding="utf-8")

    llms_full_txt = build_llms_full_txt(hub_categories, page_summaries)
    (ROOT / "llms-full.txt").write_text(llms_full_txt, encoding="utf-8")

    # 5. Generate bitcoin-information/catalog.json
    catalog = build_catalog_json(page_summaries, lastmod_map)
    (ROOT / "bitcoin-information" / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 6. Generate clean sitemap.xml (canonical HTML pages only, content-aware lastmod)
    sitemap_xml = build_sitemap_xml(lastmod_map, head_date)
    (ROOT / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    print(
        f"Updated {updated_html_count} core/resource HTML pages, "
        f"wrote {generated_transcripts}/{total_transcript_html} transcript HTML pages, "
        f"generated {len(resource_pages) + 1} .md mirrors, "
        f"llms.txt, llms-full.txt, catalog.json ({catalog['total_curated_links']} curated links), "
        f"and sitemap.xml ({sitemap_xml.count('<url>')} canonical HTML URLs)."
    )


if __name__ == "__main__":
    main()
