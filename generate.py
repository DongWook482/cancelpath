#!/usr/bin/env python3
"""Static site generator for CancelPath (pure Python stdlib, Python 3.10+).

Inputs:   entries/*.md (guides), pages/*.md (static pages), site.json, assets/*
Output:   public/  (the project site, served at <base_url>/)

generate_root.py reuses render_home_page() / render_not_found_page() from this module
to write the landing page of the GitHub user site.
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import os
import re
import sys
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
ENTRIES_DIR = ROOT / "entries"
PAGES_DIR = ROOT / "pages"
ASSETS_DIR = ROOT / "assets"
PUBLIC_DIR = ROOT / "public"
CONFIG_PATH = ROOT / "site.json"

ASSET_FILES = ("styles.css", "site.js", "favicon.svg")
REQUIRED_PAGES = ("about", "methodology", "contact", "privacy", "terms")
RESERVED_PAGE_SLUGS = {"index", "404", "styles", "site", "favicon", "sitemap", "robots"}

SITE_TITLE = "CancelPath"
SITE_TAGLINE = (
    "Free, independent, source-cited guides to cancelling subscriptions and memberships: "
    "the official route, the billing cutoff, and what to do when the cancel button is missing."
)
HOME_TITLE = "CancelPath — Step-by-Step Subscription Cancellation Guides"
FOOTER_TAGLINE = "Independent, source-cited guides to cancelling subscriptions and memberships."
FOOTER_NOTE = (
    "CancelPath is not affiliated with the companies named in its guides. Guides are general information, "
    "not legal advice. Always get a cancellation confirmed in writing and check your next statement."
)
DEFAULT_PRODUCTION_URL = "https://dongwook482.github.io/cancelpath"
DEFAULT_GITHUB_REPO = "DongWook482/cancelpath"
CATEGORY_SLUG_PATTERN = r"[A-Za-z0-9][A-Za-z0-9_-]*"
MIN_INDEXABLE_CATEGORY_GUIDES = 3
MAX_DESCRIPTION_CHARS = 300
WORDS_PER_MINUTE = 220
THEME_COLOR = "#ffffff"
FONTS_URL = (
    "https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,400;0,500;0,600;1,400"
    "&family=Plus+Jakarta+Sans:wght@700;800&display=swap"
)

PLANNED_CATEGORIES = [
    ("gyms-fitness", "Gyms & Fitness", "In-person loops, franchise contracts, and billing cutoffs."),
    ("delivery-rideshare", "Delivery & Rideshare", "App vs. web cancellation, saved-payment renewals, and support dead-ends."),
    ("wearables-hardware", "Wearables & Hardware", "App-hidden cancel buttons and lost-device billing traps."),
    ("software-apps", "Software & Apps", "Desktop-only cancel buttons and store-vs-app billing mismatches."),
    ("ai-saas", "AI & SaaS Tools", "Past-due lockouts, trial errors, and billing portal dead-ends."),
    ("news-magazines", "News & Magazines", "Print/digital login loops and publisher billing desks."),
    ("media-news", "Media & Newsletters", "Print/digital login loops and phone-only retention desks."),
    ("streaming-apps", "Streaming & App Billing", "Apple App Store, Google Play, and direct-card mismatches."),
    ("internet-telecom", "Internet & Telecom", "Web-only cancel paths, app pause/standby options, and billing cutoffs."),
    ("creator-platforms", "Creator Platforms", "Per-creator memberships, app-store billing, and leftover payment methods."),
    ("printers-hardware", "Printers & Hardware", "Ink subscriptions, remotely disabled cartridges, and device lock-ins."),
    ("insurance", "Insurance", "Policies with no cancel button, written-notice rules, and bank-draft stops."),
    ("memberships-associations", "Memberships & Associations", "Auto-renewing memberships, login lockouts, and phone-only cancel desks."),
    ("consumer-rights", "Consumer Rights", "Checklists and explainers for auto-renewals, billing-channel traps, and cancellation rights."),
]
DEFAULT_CATEGORY_DESC = "Cancellation guides in this category."

HOW_IT_WORKS = [
    (
        "Start from real friction",
        "Each guide begins with a specific, recent report from someone who could not cancel: "
        "a missing button, a login loop, or a charge after cancelling.",
    ),
    (
        "Check the official route",
        "The steps are checked against the company's own help pages, terms, and account portal, "
        "and each guide lists and links the sources it relies on.",
    ),
    (
        "Document the cutoff and the proof",
        "You get the deadline that stops the next charge, the confirmation to save, "
        "and what to do if the charge still goes through.",
    ),
]

FAQ = [
    (
        "Is CancelPath free?",
        "Yes. Every guide is free to read. There are no accounts, paywalls, or sign-up forms.",
    ),
    (
        "Is CancelPath affiliated with the companies in the guides?",
        "No. CancelPath is independent and is not affiliated with, endorsed by, or paid by any company named in a guide.",
    ),
    (
        "Can CancelPath cancel a subscription for me?",
        "No. We never ask for your login or payment details. The guides show you the official route "
        "so you can cancel yourself and keep proof.",
    ),
    (
        "What if a guide is out of date?",
        "Companies move their cancel pages often. Each guide shows the date it was last updated and links to the "
        "official source. If a step no longer works, tell us through the contact page and we will review it.",
    ),
    (
        "Is this legal advice?",
        "No. Guides are general information about cancellation routes and public consumer-protection resources. "
        "They are not legal advice.",
    ),
]


class BuildError(Exception):
    """A problem with the site inputs that should stop the build with a readable message."""


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def load_site_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "base_url": DEFAULT_PRODUCTION_URL,
        "root_url": "",
        "ads_enabled": False,
        "adsense_client": "",
        "ga_measurement_id": "",
        "contact_email": "",
        "operator_name": "",
        "github_repo": DEFAULT_GITHUB_REPO,
    }
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    env = os.environ.get("SITE_BASE_URL")
    if env:
        cfg["base_url"] = env
    cfg["base_url"] = str(cfg["base_url"]).strip().rstrip("/")

    # root_url is only honoured when the project site really lives underneath it
    # (a local SITE_BASE_URL build or a future custom domain therefore ignores it).
    root_url = str(cfg.get("root_url") or "").strip().rstrip("/")
    cfg["root_url"] = root_url if root_url and cfg["base_url"].startswith(root_url + "/") else ""

    cfg["ads_enabled"] = _as_bool(cfg.get("ads_enabled", False))
    raw_ga = str(cfg.get("ga_measurement_id") or "").strip()
    cfg["ga_measurement_id"] = raw_ga if re.fullmatch(r"G-[A-Z0-9]+", raw_ga) else ""
    raw_ads = str(cfg.get("adsense_client") or "").strip()
    cfg["adsense_client"] = raw_ads if re.fullmatch(r"ca-pub-\d+", raw_ads) else ""
    raw_mail = str(cfg.get("contact_email") or "").strip()
    cfg["contact_email"] = raw_mail if re.fullmatch(r"[^@\s<>\"']+@[^@\s<>\"']+\.[^@\s<>\"']+", raw_mail) else ""
    cfg["operator_name"] = " ".join(str(cfg.get("operator_name") or "").split())
    raw_repo = str(cfg.get("github_repo") or "").strip()
    cfg["github_repo"] = raw_repo if re.fullmatch(r"[\w.-]+/[\w.-]+", raw_repo) else DEFAULT_GITHUB_REPO
    return cfg


SITE_CONFIG = load_site_config()
BASE_URL = SITE_CONFIG["base_url"]
ROOT_URL = SITE_CONFIG["root_url"]
ADS_ENABLED = SITE_CONFIG["ads_enabled"]
ADSENSE_CLIENT = SITE_CONFIG["adsense_client"]
GA_MEASUREMENT_ID = SITE_CONFIG["ga_measurement_id"]
CONTACT_EMAIL = SITE_CONFIG["contact_email"]
OPERATOR_NAME = SITE_CONFIG["operator_name"]
GITHUB_REPO = SITE_CONFIG["github_repo"]

_parsed_path = urlparse(BASE_URL).path.rstrip("/")
BASE_PATH = f"{_parsed_path}/" if _parsed_path else "/"
_root_path = urlparse(ROOT_URL).path.rstrip("/") if ROOT_URL else ""

# The home page lives at the site root when one is configured, otherwise at the project root.
HOME_URL = (ROOT_URL or BASE_URL) + "/"
HOME_PATH = f"{_root_path}/" if ROOT_URL else BASE_PATH

_LEGACY_PREFIX = urlparse(DEFAULT_PRODUCTION_URL).path.rstrip("/")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def write_text(path: Path, content: str) -> None:
    """Every output file goes through here: UTF-8, LF newlines on every platform."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def esc(value: Any) -> str:
    """Escape for text and double-quoted attributes; apostrophes stay literal (no single-quoted attributes are used)."""
    return html.escape(str(value), quote=True).replace("&#x27;", "'")


def href(path: str) -> str:
    """Root-relative path that works under the GitHub Pages project subpath."""
    return BASE_PATH + path.lstrip("/")


def internal_href(target: str) -> str:
    """Resolve a site-internal Markdown link such as /privacy.html or /cancelpath/guides/x.html."""
    match = re.match(r"^([^?#]*)(.*)$", target)
    path, suffix = (match.group(1), match.group(2)) if match else (target, "")
    prefixes = sorted({p for p in (_LEGACY_PREFIX, BASE_PATH.rstrip("/")) if p}, key=len, reverse=True)
    for prefix in prefixes:
        if path == prefix or path.startswith(prefix + "/"):
            path = path[len(prefix):] or "/"
            break
    if path in ("", "/"):
        return HOME_PATH + suffix
    return href(path) + suffix


def safe_url(url: Any) -> str:
    """Only plain http(s) URLs from entries are ever turned into links."""
    text = str(url or "").strip()
    parsed = urlparse(text)
    return text if parsed.scheme in ("http", "https") and parsed.netloc else ""


def host_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def format_date(value: str) -> str:
    """2026-12-04 -> Dec 4, 2026 (locale independent)."""
    try:
        d = date.fromisoformat(str(value)[:10])
    except ValueError:
        return str(value)
    return f"{_MONTHS[d.month - 1]} {d.day}, {d.year}"


def cap_text(text: str, limit: int = MAX_DESCRIPTION_CHARS) -> str:
    """Collapse whitespace and cut on a word boundary when over the limit."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:—-") + "…"


def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def entry_date(entry: dict[str, Any]) -> str:
    return str(entry.get("updated_at") or entry.get("published_at") or "")


def newest_date(entries: list[dict[str, Any]]) -> str:
    dates = [d for d in (entry_date(e) for e in entries) if d]
    return max(dates) if dates else ""


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

PAGE_TYPE_LABELS = {
    "guide": "Guide",
    "checklist": "Checklist",
    "explainer": "Rights explainer",
    "roundup": "Roundup",
}


def page_type_label(entry: dict[str, Any]) -> str:
    ptype = str(entry.get("page_type") or "guide").strip().lower()
    if ptype == "guide":
        return entry.get("difficulty") or "Guide"
    return PAGE_TYPE_LABELS.get(ptype, ptype.replace("-", " ").title())


def pill_class(entry: dict[str, Any]) -> str:
    ptype = str(entry.get("page_type") or "guide").strip().lower()
    level = str(entry.get("difficulty") or "").strip().lower()
    if ptype == "guide" and level in {"easy", "medium", "hard"}:
        return f"pill pill-{level}"
    return "pill pill-neutral"


def category_chip(slug: str, label: str, href_path: str | None = None) -> str:
    """Small category label that sizes to its content (never stretches)."""
    cls = "chip chip-cat"
    if href_path:
        return f'<a class="{cls}" href="{esc(href(href_path))}">{esc(label)}</a>'
    return f'<span class="{cls}">{esc(label)}</span>'


def group_by_category(entries: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_cat: dict[str, list[dict[str, Any]]] = {slug: [] for slug, _, _ in PLANNED_CATEGORIES}
    for e in entries:
        by_cat.setdefault(e.get("category_slug", ""), []).append(e)
    return by_cat


def category_info(slug: str, cat_entries: list[dict[str, Any]] | None = None) -> tuple[str, str]:
    for s, name, desc in PLANNED_CATEGORIES:
        if s == slug:
            return name, desc
    label = ""
    if cat_entries:
        label = str(cat_entries[0].get("category") or "").strip()
    return label or slug.replace("-", " ").title(), DEFAULT_CATEGORY_DESC


def published_categories(by_cat: dict[str, list[dict[str, Any]]]) -> list[tuple[str, str, str]]:
    """Categories that currently have at least one published guide, planned order first."""
    out: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for slug, name, desc in PLANNED_CATEGORIES:
        if by_cat.get(slug):
            out.append((slug, name, desc))
            seen.add(slug)
    extras: list[tuple[str, str, str]] = []
    for slug, items in by_cat.items():
        if slug not in seen and items:
            name, desc = category_info(slug, items)
            extras.append((slug, name, desc))
    extras.sort(key=lambda item: item[1].lower())
    return out + extras


# ---------------------------------------------------------------------------
# Entries, titles, static pages
# ---------------------------------------------------------------------------

def parse_entry(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        data = json.loads(raw)
        data.setdefault("body_md", "")
        return data

    match = re.match(r"^---json\s*\n(.*?)\n---\s*\n(.*)$", raw, re.DOTALL)
    if not match:
        raise ValueError(f"{path.name}: expected ---json ... --- frontmatter")
    meta = json.loads(match.group(1))
    meta["body_md"] = match.group(2).strip()
    return meta


def load_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if ENTRIES_DIR.exists():
        for p in sorted(ENTRIES_DIR.iterdir()):
            if p.suffix in {".md", ".json"}:
                entry = parse_entry(p)
                slug = str(entry.get("slug") or "")
                if not slug or re.search(r"[/\\]|\.\.", slug):
                    raise BuildError(f"{p.name}: missing or unsafe 'slug'")
                # category_slug becomes a file name (categories/<slug>.html), so it must be path-safe.
                category_slug = entry.get("category_slug")
                if not isinstance(category_slug, str) or not re.fullmatch(CATEGORY_SLUG_PATTERN, category_slug):
                    raise BuildError(
                        f"{p.name}: invalid 'category_slug' {category_slug!r} "
                        f"(must match {CATEGORY_SLUG_PATTERN})"
                    )
                entry.setdefault("title", slug)
                entry.setdefault("category", "")
                entry.setdefault("service_name", entry["title"])
                entry.setdefault("summary", "")
                entries.append(entry)
    entries.sort(key=lambda e: (e.get("updated_at", ""), e["slug"]), reverse=True)
    return entries


_TITLE_YEAR_RE = re.compile(r"^(.*?)\s*\((20\d\d)\)\s*:\s*(.*)$")


def _parse_title(entry: dict[str, Any]) -> tuple[str, str, str]:
    """Return (headline, deck, year) for an entry; year is '' when the title has none."""
    title = " ".join(str(entry.get("title") or "").split())
    headline, deck, year = title, "", ""
    match = _TITLE_YEAR_RE.match(title)
    if match and match.group(1).strip():
        headline, year, deck = match.group(1).strip(), match.group(2), match.group(3).strip()
    elif ": " in title:
        head, _, tail = title.partition(": ")
        if head.strip():
            headline, deck = head.strip(), tail.strip()
    if not year:
        found = re.search(r"\((20\d\d)\)", title)
        year = found.group(1) if found else ""
    short = " ".join(str(entry.get("short_title") or "").split())
    custom_deck = " ".join(str(entry.get("deck") or "").split())
    return (short or headline), (custom_deck or deck), year


def split_title(entry: dict[str, Any]) -> tuple[str, str]:
    """(headline, deck): the H1 / card title and the subtitle shown on the guide page."""
    headline, deck, _ = _parse_title(entry)
    return headline, deck


def seo_title(entry: dict[str, Any]) -> str:
    """<title> text: the full title when it is short enough, else headline plus the year."""
    full = " ".join(str(entry.get("title") or "").split())
    headline, _, year = _parse_title(entry)
    if len(full) <= 65:
        core = full
    elif year and f"({year})" not in headline:
        core = f"{headline} ({year})"
    else:
        core = headline
    return f"{core} | {SITE_TITLE}"


def _page_context(guide_count: int) -> dict[str, Any]:
    return {
        "contact_email": CONTACT_EMAIL,
        "operator_name": OPERATOR_NAME,
        "ads_enabled": ADS_ENABLED,
        "ga_measurement_id": GA_MEASUREMENT_ID,
        "adsense_client": ADSENSE_CLIENT,
    }


_IF_RE = re.compile(r"^\{\{#if\s+([a-z_]+)\s*\}\}$")
_TOKEN_RE = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")


def process_page_text(text: str, guide_count: int, source: str) -> str:
    """Resolve {{#if NAME}}/{{else}}/{{/if}} lines, then {{token}} placeholders."""
    cond_values = _page_context(guide_count)
    out: list[str] = []
    stack: list[tuple[bool, bool, bool]] = []  # (parent_active, condition, in_else)
    active = True
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        match = _IF_RE.match(stripped)
        if match:
            name = match.group(1)
            if name not in cond_values:
                raise BuildError(f"{source}:{lineno}: unknown condition '{name}' (allowed: {', '.join(cond_values)})")
            cond = bool(cond_values[name])
            stack.append((active, cond, False))
            active = active and cond
            continue
        if stripped == "{{else}}":
            if not stack or stack[-1][2]:
                raise BuildError(f"{source}:{lineno}: {{{{else}}}} without a matching {{{{#if}}}}")
            parent, cond, _ = stack[-1]
            stack[-1] = (parent, cond, True)
            active = parent and not cond
            continue
        if stripped == "{{/if}}":
            if not stack:
                raise BuildError(f"{source}:{lineno}: {{{{/if}}}} without a matching {{{{#if}}}}")
            active = stack.pop()[0]
            continue
        if active:
            out.append(line)
    if stack:
        raise BuildError(f"{source}: {{{{#if}}}} block is never closed with {{{{/if}}}}")

    tokens = {
        "contact_email": CONTACT_EMAIL,
        "operator_name": OPERATOR_NAME,
        "github_repo": GITHUB_REPO,
        "guide_count": str(guide_count),
        "site_title": SITE_TITLE,
    }

    def _sub(m: re.Match[str]) -> str:
        key = m.group(1)
        if key in tokens:
            return tokens[key]
        print(f"warning: {source}: unknown token {{{{{key}}}}} left as-is", file=sys.stderr)
        return m.group(0)

    return _TOKEN_RE.sub(_sub, "\n".join(out))


def load_pages() -> dict[str, dict[str, Any]]:
    pages: dict[str, dict[str, Any]] = {}
    if PAGES_DIR.exists():
        for p in sorted(PAGES_DIR.glob("*.md")):
            meta = parse_entry(p)
            slug = str(meta.get("slug") or p.stem)
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug) or slug in RESERVED_PAGE_SLUGS:
                raise BuildError(f"{p.name}: invalid or reserved page slug '{slug}'")
            if not meta.get("title"):
                raise BuildError(f"{p.name}: missing 'title'")
            meta["slug"] = slug
            meta["_source"] = p.name
            pages[slug] = meta
    missing = [slug for slug in REQUIRED_PAGES if slug not in pages]
    if missing:
        raise BuildError(
            f"missing required page(s) in {PAGES_DIR}: "
            + ", ".join(f"{slug}.md" for slug in missing)
        )
    return pages


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------

# *italic*: single asterisks only. The opening * may not follow a word character or another asterisk and may not
# be followed by whitespace; the closing * may not follow whitespace or be followed by a word character. That
# leaves "2*3*4", "a * b * c" and "**bold**" alone.
_ITALIC_RE = re.compile(r"(?<![\w*])\*(?![\s*])([^*\n]+?)(?<![\s*])\*(?![\w*])")
_BARE_URL_RE = re.compile(r"https?://[^\s<>\x00]*[^\s<>\x00*.,;:!?)]")
_PLACEHOLDER_RE = re.compile(r"\x00([ACU])(\d+)\x00")


def render_inline(text: str) -> str:
    """Escape and render **bold**, *italic*, `code` and [links](url).

    Code spans, link opening tags (which hold the URL) and bare URLs are swapped for placeholders first, so
    the bold/italic passes can never touch them.
    """
    escaped = html.escape(text)
    stash: dict[str, str] = {}

    def _stash(kind: str, value: str) -> str:
        key = f"\x00{kind}{len(stash)}\x00"
        stash[key] = value
        return key

    def _save_code(m: re.Match[str]) -> str:
        return _stash("C", f"<code>{m.group(1)}</code>")

    def _link(m: re.Match[str]) -> str:
        label, url = m.group(1), m.group(2)
        if re.match(r"https?://", url):
            return _stash("A", f'<a href="{url}" target="_blank" rel="noopener noreferrer">') + label + "</a>"
        if url.startswith("mailto:"):
            return _stash("A", f'<a href="{url}">') + label + "</a>"
        if url.startswith("/") and not url.startswith("//"):
            return _stash("A", f'<a href="{internal_href(url)}">') + label + "</a>"
        return m.group(0)

    def _italic(m: re.Match[str]) -> str:
        inner = m.group(1)
        # Never let <em> straddle a link boundary (that would produce mis-nested HTML).
        if inner.count("\x00A") != inner.count("</a>"):
            return m.group(0)
        return f"<em>{inner}</em>"

    escaped = re.sub(r"`([^`]+)`", _save_code, escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", _link, escaped)
    escaped = _BARE_URL_RE.sub(lambda m: _stash("U", m.group(0)), escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = _ITALIC_RE.sub(_italic, escaped)
    return _PLACEHOLDER_RE.sub(lambda m: stash[m.group(0)], escaped)


def _plain_heading(raw: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", raw)
    text = re.sub(r"\[([^\]]+)\]\([^)\s]*\)", r"\1", text).replace("**", "")
    text = _ITALIC_RE.sub(r"\1", text)
    return " ".join(text.split())


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:64].strip("-")
    return slug or "section"


def _unique_id(base: str, used: set[str]) -> str:
    candidate, n = base, 2
    while candidate in used:
        candidate = f"{base}-{n}"
        n += 1
    used.add(candidate)
    return candidate


def render_markdown(
    md: str,
    *,
    reserved_ids: set[str] | None = None,
    headings: list[tuple[int, str, str]] | None = None,
) -> str:
    """Render the small Markdown subset used by entries and pages.

    Every h2/h3 gets a unique id; `headings` (when given) collects (level, id, plain_text).
    A level-1 heading is rendered as h2 because the page title already is the h1.
    """
    used = set(reserved_ids or ())
    lines = md.splitlines()
    out: list[str] = []
    i = 0

    def heading(level: int, text: str) -> None:
        plain = _plain_heading(text)
        hid = _unique_id(slugify(plain), used)
        if headings is not None:
            headings.append((level, hid, plain))
        out.append(f'<h{level} id="{hid}">{render_inline(text)}</h{level}>')

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_html = html.escape("\n".join(code_lines))
            lang_token = re.sub(r"[^A-Za-z0-9_+-]", "", lang.split()[0]) if lang else ""
            cls = f' class="lang-{lang_token}"' if lang_token else ""
            out.append(f'<div class="code-block"><pre><code{cls}>{code_html}</code></pre></div>')
            continue

        # GitHub-style table
        if "|" in stripped and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1].strip()):
            rows = []
            while i < len(lines) and "|" in lines[i]:
                raw = lines[i].strip()
                i += 1
                if re.match(r"^\|?\s*:?-{3,}", raw):
                    continue
                cells = [c.strip() for c in raw.strip("|").split("|")]
                rows.append(cells)
            if rows:
                header, *body = rows
                thead = "<tr>" + "".join(f"<th>{render_inline(c)}</th>" for c in header) + "</tr>"
                tbody = "".join(
                    "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in row) + "</tr>"
                    for row in body
                )
                out.append(
                    '<div class="table-wrap" tabindex="0" role="region" aria-label="Scrollable table">'
                    f"<table><thead>{thead}</thead><tbody>{tbody}</tbody></table></div>"
                )
            continue

        if stripped.startswith("### "):
            heading(3, stripped[4:])
            i += 1
            continue
        if stripped.startswith("## "):
            heading(2, stripped[3:])
            i += 1
            continue
        if stripped.startswith("# "):
            heading(2, stripped[2:])
            i += 1
            continue

        if stripped.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            out.append(f"<blockquote><p>{render_inline(' '.join(quote_lines))}</p></blockquote>")
            continue

        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{render_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph: always consumes its first line so odd lines (e.g. "#tag", "####") cannot stall the loop.
        para_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("##", "#", "> ", "- ", "```"))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

def _read_asset(name: str) -> str:
    path = ASSETS_DIR / name
    if not path.exists():
        raise BuildError(f"missing asset: {path}")
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


@lru_cache(maxsize=None)
def asset_version(name: str) -> str:
    return hashlib.sha256(_read_asset(name).encode("utf-8")).hexdigest()[:8]


def asset_url(name: str) -> str:
    return f"{href(name)}?v={asset_version(name)}"


def copy_assets() -> None:
    for name in ASSET_FILES:
        write_text(PUBLIC_DIR / name, _read_asset(name))


# ---------------------------------------------------------------------------
# Icons and small components
# ---------------------------------------------------------------------------

ICON_PATHS = {
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "arrow-right": '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    "external-link": (
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
        '<polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'
    ),
    "menu": '<line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/>',
    "x": '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "copy": (
        '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>'
        '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'
    ),
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "calendar": (
        '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>'
    ),
    "file-text": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>'
        '<line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>'
    ),
}


def icon(name: str, size: int = 20, extra_class: str = "") -> str:
    cls = f"icon icon-{name}" + (f" {extra_class}" if extra_class else "")
    return (
        f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{ICON_PATHS[name]}</svg>'
    )


LOGO_MARK = (
    '<svg class="logo-mark" width="28" height="28" viewBox="0 0 32 32" aria-hidden="true">'
    '<rect width="32" height="32" rx="9" fill="#0b7a5c"/>'
    '<path d="M13 9h-2a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h2" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>'
    '<path d="M14.5 16H24m-3.5-3.5L24 16l-3.5 3.5" fill="none" stroke="#fff" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


def initials(name: str) -> str:
    words = re.findall(r"[^\W_]+", str(name))
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][0].upper()
    return (words[0][0] + words[1][0]).upper()


def tint_index(slug: str) -> int:
    return int(hashlib.sha1(slug.encode("utf-8")).hexdigest(), 16) % 6


def render_card(e: dict[str, Any]) -> str:
    slug = e["slug"]
    headline, _ = split_title(e)
    cat_slug = str(e.get("category_slug") or "")
    cat_name = str(e.get("category") or "") or category_info(cat_slug)[0]
    search = " ".join([str(e["service_name"]), str(e["title"]), cat_name, str(e["summary"])]).lower()
    when = entry_date(e)
    time_html = f'<time datetime="{esc(when[:10])}">{esc(format_date(when))}</time>' if when else ""
    return (
        f'<article class="guide-card" data-search="{esc(search)}" data-cat="{esc(cat_slug)}">'
        '<div class="card-top">'
        f'<span class="avatar tint-{tint_index(slug)}" aria-hidden="true">{esc(initials(e["service_name"]))}</span>'
        f'<span class="card-service">{esc(e["service_name"])}</span>'
        f'<span class="{pill_class(e)}">{esc(page_type_label(e))}</span>'
        "</div>"
        f'<h3 class="card-title"><a class="card-link" href="{esc(href("guides/" + slug + ".html"))}">{esc(headline)}</a></h3>'
        f'<p class="card-summary">{esc(e["summary"])}</p>'
        '<div class="card-foot">'
        f'<a class="card-cat" href="{esc(href("categories/" + cat_slug + ".html"))}">{esc(cat_name)}</a>'
        f"{time_html}"
        "</div>"
        "</article>"
    )


def render_card_grid(items: list[dict[str, Any]], grid_id: str = "") -> str:
    id_attr = f' id="{grid_id}"' if grid_id else ""
    return f'<div class="card-grid"{id_attr}>' + "".join(render_card(e) for e in items) + "</div>"


# ---------------------------------------------------------------------------
# Head / shell
# ---------------------------------------------------------------------------

def gtag_head_html() -> str:
    """Standard GA4 gtag.js snippet, omitted when no valid measurement ID is set."""
    if not GA_MEASUREMENT_ID:
        return ""
    mid = esc(GA_MEASUREMENT_ID)
    return f"""  <script async src="https://www.googletagmanager.com/gtag/js?id={mid}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{mid}');
  </script>
"""


def adsense_head_html() -> str:
    if not ADSENSE_CLIENT:
        return ""
    client = esc(ADSENSE_CLIENT)
    out = f'  <meta name="google-adsense-account" content="{client}">\n'
    if ADS_ENABLED:
        out += (
            '  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
            f'?client={client}" crossorigin="anonymous"></script>\n'
        )
    return out


def json_ld_script(data: dict[str, Any]) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/").replace("<!--", "\\u003c!--")
    return f'  <script type="application/ld+json">{payload}</script>\n'


def breadcrumb_ld(items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": pos, "name": name, "item": url}
            for pos, (name, url) in enumerate(items, 1)
        ],
    }


def ad_slot_html(slot_id: str) -> str:
    """Reserved placeholder for a manually placed ad unit; always hidden and never a visible empty box.

    With ads_enabled the AdSense loader in <head> (Auto ads) places the ads, so the slots stay hidden
    either way. To use one, add an approved unit inside it and drop the `hidden` attribute.
    """
    escaped = html.escape(slot_id)
    return (
        f'<!-- Reserved ad slot "{escaped}": add an approved ad unit only after a network is connected. -->\n'
        f'<aside class="ad-slot" id="ad-slot-{escaped}" data-ad-slot="{escaped}" hidden></aside>'
    )


def check_config() -> None:
    """Fail the build for a configuration that would publish misleading pages."""
    if ADS_ENABLED and not ADSENSE_CLIENT:
        raise BuildError(
            "site.json has ads_enabled=true but adsense_client is missing or invalid "
            "(expected the form ca-pub-<digits>); the pages would say ads are shown without loading AdSense"
        )


def nav_items() -> list[tuple[str, str, str]]:
    return [
        ("guides", "Guides", HOME_PATH),
        ("categories", "Categories", href("categories/")),
        ("methodology", "How we verify", href("methodology.html")),
        ("about", "About", href("about.html")),
        ("contact", "Contact", href("contact.html")),
    ]


def header_html(current: str) -> str:
    current_attr = ' aria-current="page"'
    links = "".join(
        f'<a href="{esc(url)}"{current_attr if key == current else ""}>{esc(label)}</a>'
        for key, label, url in nav_items()
    )
    return f"""  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{esc(HOME_PATH)}">{LOGO_MARK}<span>{SITE_TITLE}</span></a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu">{icon("menu", 24)}{icon("x", 24)}</button>
      <nav class="nav" id="site-nav" aria-label="Primary">{links}</nav>
    </div>
  </header>"""


def footer_html() -> str:
    year = datetime.now(timezone.utc).year
    cols = [
        ("Guides", [("All guides", HOME_PATH + "#guides"), ("Categories", href("categories/"))]),
        (
            "CancelPath",
            [("About", href("about.html")), ("How we verify", href("methodology.html")), ("Contact", href("contact.html"))],
        ),
        (
            "Legal",
            [
                ("Privacy Policy", href("privacy.html")),
                ("Terms & Disclaimer", href("terms.html")),
                ("Sitemap", href("sitemap.xml")),
            ],
        ),
    ]
    col_html = "".join(
        f'<div class="footer-col"><p class="footer-title">{esc(title)}</p><ul>'
        + "".join(f'<li><a href="{esc(url)}">{esc(label)}</a></li>' for label, url in links)
        + "</ul></div>"
        for title, links in cols
    )
    return f"""  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-brand">
          <a class="brand" href="{esc(HOME_PATH)}">{LOGO_MARK}<span>{SITE_TITLE}</span></a>
          <p>{esc(FOOTER_TAGLINE)}</p>
        </div>
        {col_html}
      </div>
      <p class="footer-note">{esc(FOOTER_NOTE)}</p>
      <p class="footer-copy">© {year} {SITE_TITLE}</p>
    </div>
  </footer>"""


def page_shell(
    *,
    title: str,
    description: str,
    body_html: str,
    canonical: str,
    robots: str = "index,follow",
    og_type: str = "website",
    nav_current: str = "",
    json_ld: list[dict[str, Any]] | None = None,
    published: str = "",
    modified: str = "",
) -> str:
    desc = esc(cap_text(description))
    t = esc(title)
    canon = esc(canonical)
    og_extra = ""
    if og_type == "article":
        if published:
            og_extra += f'  <meta property="article:published_time" content="{esc(published)}">\n'
        if modified:
            og_extra += f'  <meta property="article:modified_time" content="{esc(modified)}">\n'
    ld = "".join(json_ld_script(block) for block in (json_ld or []))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{t}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="{esc(robots)}">
  <link rel="canonical" href="{canon}">
  <meta name="theme-color" content="{THEME_COLOR}">
  <link rel="icon" href="{esc(href("favicon.svg"))}" type="image/svg+xml">
  <meta property="og:type" content="{esc(og_type)}">
  <meta property="og:title" content="{t}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canon}">
  <meta property="og:site_name" content="{SITE_TITLE}">
{og_extra}  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{t}">
  <meta name="twitter:description" content="{desc}">
{adsense_head_html()}  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="{esc(FONTS_URL)}" rel="stylesheet">
  <link rel="stylesheet" href="{esc(asset_url("styles.css"))}">
  <script>document.documentElement.classList.add('js');</script>
  <script defer src="{esc(asset_url("site.js"))}" onerror="document.documentElement.classList.remove('js')"></script>
{gtag_head_html()}{ld}</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
{header_html(nav_current)}

  <main id="main" tabindex="-1">
    <div class="container">{ad_slot_html('top')}</div>
{body_html}
    <div class="container">{ad_slot_html('bottom')}</div>
  </main>

{footer_html()}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Page renderers
# ---------------------------------------------------------------------------

def count_unique_sources(entries: list[dict[str, Any]]) -> int:
    urls = set()
    for e in entries:
        for s in e.get("sources") or []:
            url = safe_url(s.get("url")) if isinstance(s, dict) else ""
            if url:
                urls.add(url.rstrip("/"))
    return len(urls)


def render_home_page(entries: list[dict[str, Any]]) -> str:
    """The single home page, written to public/index.html and to the user-site root page."""
    by_cat = group_by_category(entries)
    cats = published_categories(by_cat)
    stats = [
        (len(entries), "guide" if len(entries) == 1 else "guides"),
        (len(cats), "category" if len(cats) == 1 else "categories"),
        (count_unique_sources(entries), "source cited" if count_unique_sources(entries) == 1 else "sources cited"),
    ]
    stats_html = "".join(f"<li><strong>{n}</strong><span>{esc(label)}</span></li>" for n, label in stats)

    chip_items = [
        f'<li><a class="chip is-active" href="{esc(HOME_PATH)}#guides" data-cat="all">All</a></li>'
    ] + [
        f'<li><a class="chip" href="{esc(href("categories/" + slug + ".html"))}" data-cat="{esc(slug)}">'
        f'{esc(name)} <span class="chip-n">{len(by_cat[slug])}</span></a></li>'
        for slug, name, _ in cats
    ]

    steps_html = "".join(
        f'<li class="step"><div class="step-num" aria-hidden="true">{n}</div><h3>{esc(title)}</h3><p>{esc(text)}</p></li>'
        for n, (title, text) in enumerate(HOW_IT_WORKS, 1)
    )

    tiles_html = "".join(
        '<div class="cat-tile">'
        f'<h3><a class="card-link" href="{esc(href("categories/" + slug + ".html"))}">{esc(name)}</a></h3>'
        f'<span class="cat-count">{esc(plural(len(by_cat[slug]), "guide"))}</span>'
        f'<p class="cat-desc">{esc(desc)}</p>'
        "</div>"
        for slug, name, desc in cats
    )

    faq_html = "".join(
        f'<details><summary>{esc(q)}</summary><div class="faq-a"><p>{esc(a)}</p></div></details>' for q, a in FAQ
    )

    body = f"""
    <section class="hero-home" aria-labelledby="hero-title">
      <div class="container hero-inner">
        <p class="eyebrow">Free · Independent · Source-cited</p>
        <h1 id="hero-title">Cancel subscriptions without the runaround.</h1>
        <p class="hero-lead">Clear, step-by-step cancellation guides for services that hide the cancel button. Each one is checked against the company's own help pages, with the billing cutoff that actually stops the next charge.</p>
        <form class="search" role="search" action="{esc(HOME_PATH)}#guides" method="get">
          <label class="visually-hidden" for="filterInput">Search cancellation guides</label>
          <div class="search-field">
            {icon("search")}
            <input id="filterInput" name="q" type="search" placeholder="Search a service, e.g. Adobe, Planet Fitness, Uber One" autocomplete="off" enterkeyhint="search">
          </div>
        </form>
        <ul class="stats">{stats_html}</ul>
      </div>
    </section>

    <section class="section" id="guides" aria-labelledby="guides-title">
      <div class="container">
        <div class="section-head">
          <h2 id="guides-title">All cancellation guides</h2>
          <p id="guideCount" aria-live="polite">{esc(plural(len(entries), "guide"))}</p>
        </div>
        <ul class="chips" aria-label="Filter guides by category">{"".join(chip_items)}</ul>
        {render_card_grid(entries, "guidesGrid")}
        <div class="empty-state" id="emptyState" hidden>
          <p>No guide matches that search yet.</p>
          <a class="btn btn-secondary" href="{esc(href("contact.html"))}">Request a guide</a>
        </div>
      </div>
    </section>

    <section class="section band" aria-labelledby="how-title">
      <div class="container">
        <div class="section-head"><h2 id="how-title">How every guide is put together</h2></div>
        <ol class="steps">{steps_html}</ol>
        <p class="steps-cta"><a class="text-link" href="{esc(href("methodology.html"))}">Read how we research and verify {icon("arrow-right", 16)}</a></p>
      </div>
    </section>

    <section class="section" aria-labelledby="browse-title">
      <div class="container">
        <div class="section-head">
          <h2 id="browse-title">Browse by category</h2>
          <a class="text-link" href="{esc(href("categories/"))}">All categories {icon("arrow-right", 16)}</a>
        </div>
        <div class="cat-grid">{tiles_html}</div>
      </div>
    </section>

    <section class="section section-faq" id="faq" aria-labelledby="faq-title">
      <div class="container">
        <div class="section-head"><h2 id="faq-title">Common questions</h2></div>
        <div class="faq">{faq_html}</div>
      </div>
    </section>
"""
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": SITE_TITLE,
        "url": HOME_URL,
        "logo": f"{BASE_URL}/favicon.svg",
        "sameAs": [f"https://github.com/{GITHUB_REPO}"],
    }
    website = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_TITLE,
        "url": HOME_URL,
        "description": SITE_TAGLINE,
        "inLanguage": "en",
    }
    return page_shell(
        title=HOME_TITLE,
        description=SITE_TAGLINE,
        body_html=body,
        canonical=HOME_URL,
        nav_current="guides",
        json_ld=[website, org],
    )


def related_entries(entry: dict[str, Any], entries: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    others = [e for e in entries if e["slug"] != entry["slug"]]
    same = [e for e in others if e["category_slug"] == entry["category_slug"]]
    rest = [e for e in others if e["category_slug"] != entry["category_slug"]]
    return (same + rest)[:limit]


# Every static id any template or the shell emits. Ids generated for Markdown headings must not reuse one of
# these (the heading gets a "-2" suffix instead), on guide pages and static pages alike.
RESERVED_IDS = frozenset({
    # shell
    "main", "site-nav", "ad-slot-top", "ad-slot-bottom",
    # home
    "hero-title", "filterInput", "guides", "guides-title", "guideCount", "guidesGrid", "emptyState",
    "how-title", "browse-title", "faq", "faq-title",
    # guide page
    "glance", "glance-title", "takeaway", "sources", "sources-title", "changed", "changed-title",
    "related", "related-title", "toc", "toc-title",
    # category pages, categories index, 404
    "cat-guides-title", "more-title", "other-cats-title", "all-cats-title", "latest-title",
})


def _action_button(url: str, label: str, kind: str) -> str:
    host = host_of(url)
    host_html = f'<span class="btn-host">{esc(host)}</span>' if host else ""
    return (
        f'<a class="btn btn-{kind} btn-ext" href="{esc(url)}" target="_blank" rel="noopener noreferrer">'
        f'<span class="btn-label">{esc(label)}</span>{host_html}{icon("external-link", 16)}</a>'
    )


def render_guide_page(e: dict[str, Any], entries: list[dict[str, Any]]) -> str:
    slug = e["slug"]
    headline, deck = split_title(e)
    canonical = f"{BASE_URL}/guides/{slug}.html"
    cat_slug = str(e.get("category_slug") or "")
    cat_name = str(e.get("category") or "") or category_info(cat_slug)[0]
    cat_url = f"{BASE_URL}/categories/{cat_slug}.html"
    when = entry_date(e)
    published = str(e.get("published_at") or when)

    headings: list[tuple[int, str, str]] = []
    body_html = render_markdown(e.get("body_md", ""), reserved_ids=RESERVED_IDS, headings=headings)
    h2s = [h for h in headings if h[0] == 2]
    words = len(re.findall(r"\S+", str(e.get("body_md", ""))))
    minutes = max(1, math.ceil(words / WORDS_PER_MINUTE))
    sources = [s for s in (e.get("sources") or []) if isinstance(s, dict)]

    toc_items = "".join(f'<li><a href="#{hid}">{esc(text)}</a></li>' for _, hid, text in h2s)
    has_toc = len(h2s) >= 3
    toc_mobile = (
        f'<details class="toc-mobile"><summary>On this page</summary><nav class="toc" aria-label="On this page"><ol>{toc_items}</ol></nav></details>'
        if has_toc
        else ""
    )
    toc_side = (
        '<aside class="toc-side" aria-label="Table of contents"><nav class="toc" aria-label="On this page">'
        f'<p class="toc-title">On this page</p><ol>{toc_items}</ol></nav></aside>'
        if has_toc
        else ""
    )

    # At a glance
    rows = []
    if e.get("cancel_method"):
        rows.append(f'<div class="glance-row"><dt>How to cancel</dt><dd>{esc(e["cancel_method"])}</dd></div>')
    if e.get("cutoff_rule"):
        rows.append(f'<div class="glance-row is-warn"><dt>Billing cutoff</dt><dd>{esc(e["cutoff_rule"])}</dd></div>')
    buttons = []
    direct = safe_url(e.get("direct_url"))
    alt = safe_url(e.get("alt_url"))
    if direct:
        buttons.append(_action_button(direct, "Go to the official page", "primary"))
    if alt:
        buttons.append(_action_button(alt, "Alternate route", "secondary"))
    glance_html = ""
    if rows or buttons:
        dl = f"<dl>{''.join(rows)}</dl>" if rows else ""
        actions = f'<div class="glance-actions">{"".join(buttons)}</div>' if buttons else ""
        glance_html = (
            '<section class="glance" id="glance" aria-labelledby="glance-title">'
            f'<h2 id="glance-title">At a glance</h2>{dl}{actions}</section>'
        )

    takeaway_html = (
        f'<div class="takeaway" id="takeaway"><strong>Quick takeaway</strong><p>{esc(e["summary"])}</p></div>'
        if e.get("summary")
        else ""
    )

    # Sources
    source_items = []
    for s in sources:
        url = safe_url(s.get("url"))
        label = str(s.get("label") or "").strip() or host_of(url) or "Source"
        if url:
            source_items.append(
                f'<li><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'
                f'<span class="src-host">{esc(host_of(url))}</span></li>'
            )
        else:
            source_items.append(f"<li>{esc(label)}</li>")
    sources_html = (
        '<section class="sources" id="sources" aria-labelledby="sources-title">'
        f'<h2 id="sources-title">Sources</h2><ol class="sources-list">{"".join(source_items)}</ol></section>'
        if source_items
        else ""
    )

    changed_html = (
        '<aside class="changed-box" id="changed" aria-labelledby="changed-title">'
        '<h2 id="changed-title">Did something change?</h2>'
        "<p>Companies move their cancel pages often. If a step here no longer works, "
        f'<a href="{esc(href("contact.html"))}">tell us what changed</a> and we will review the guide.</p></aside>'
    )
    if str(e.get("page_type") or "guide").strip().lower() == "guide":
        disclaimer_text = (
            f'CancelPath is independent and not affiliated with {esc(e["service_name"])}. '
            "This guide is general information, not legal advice. "
        )
    else:
        # Checklists, explainers and roundups are not about one company ("service_name" may be a topic).
        disclaimer_text = (
            "CancelPath is independent and not affiliated with the companies named on this page. "
            "This page is general information, not legal advice. "
        )
    disclaimer_html = (
        f'<p class="disclaimer">{disclaimer_text}'
        f'<a href="{esc(href("terms.html"))}">Terms &amp; Disclaimer</a></p>'
    )

    time_html = (
        f'<li>{icon("calendar", 16)}<span>Updated <time datetime="{esc(when[:10])}">{esc(format_date(when))}</time></span></li>'
        if when
        else ""
    )
    meta_html = (
        '<ul class="meta-row">'
        f"{time_html}"
        f'<li>{icon("clock", 16)}<span>{minutes} min read</span></li>'
        f'<li>{icon("file-text", 16)}<span>{esc(plural(len(sources), "source"))}</span></li>'
        "</ul>"
    )
    deck_html = f'<p class="deck">{esc(deck)}</p>' if deck else ""

    related = related_entries(e, entries)
    related_html = (
        '<section class="related" id="related" aria-labelledby="related-title">'
        '<div class="section-head"><h2 id="related-title">Related guides</h2></div>'
        f"{render_card_grid(related)}</section>"
        if related
        else ""
    )

    body = f"""
    <div class="container guide-wrap">
      <nav class="breadcrumb" aria-label="Breadcrumb"><ol>
        <li><a href="{esc(HOME_PATH)}">Home</a></li>
        <li><a href="{esc(href("categories/" + cat_slug + ".html"))}">{esc(cat_name)}</a></li>
        <li aria-current="page">{esc(e["service_name"])}</li>
      </ol></nav>
      <div class="guide-layout{"" if has_toc else " no-toc"}">
        <article class="guide">
          <header class="guide-header">
            <div class="guide-tags">{category_chip(cat_slug, cat_name, "categories/" + cat_slug + ".html")}<span class="{pill_class(e)}">{esc(page_type_label(e))}</span></div>
            <h1>{esc(headline)}</h1>
            {deck_html}
            {meta_html}
          </header>
          {glance_html}
          {takeaway_html}
          {toc_mobile}
          <div class="prose guide-body">
{body_html}
          </div>
          {sources_html}
          {changed_html}
          {disclaimer_html}
        </article>
        {toc_side}
      </div>
      {related_html}
    </div>
"""
    article_ld: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": headline,
        "description": cap_text(e.get("summary", "")),
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "author": {"@type": "Organization", "name": SITE_TITLE, "url": HOME_URL},
        "publisher": {"@type": "Organization", "name": SITE_TITLE, "url": HOME_URL},
    }
    if published:
        article_ld["datePublished"] = published
    if when:
        article_ld["dateModified"] = when
    crumbs = breadcrumb_ld([("Home", HOME_URL), (cat_name, cat_url), (headline, canonical)])
    return page_shell(
        title=seo_title(e),
        description=e.get("summary") or headline,
        body_html=body,
        canonical=canonical,
        og_type="article",
        nav_current="guides",
        json_ld=[article_ld, crumbs],
        published=published,
        modified=when,
    )


def render_category_page(
    slug: str,
    cat_entries: list[dict[str, Any]],
    entries: list[dict[str, Any]],
    cats: list[tuple[str, str, str]],
) -> str:
    name, desc = category_info(slug, cat_entries)
    canonical = f"{BASE_URL}/categories/{slug}.html"
    thin = len(cat_entries) < MIN_INDEXABLE_CATEGORY_GUIDES
    more = [e for e in entries if e.get("category_slug") != slug][:6]
    others = [(s, n) for s, n, _ in cats if s != slug]

    more_html = (
        '<section class="section-tight" aria-labelledby="more-title"><div class="container">'
        '<div class="section-head"><h2 id="more-title">More guides</h2></div>'
        f"{render_card_grid(more)}</div></section>"
        if more
        else ""
    )
    others_html = (
        '<section class="section-tight" aria-labelledby="other-cats-title"><div class="container">'
        '<div class="section-head"><h2 id="other-cats-title">Other categories</h2></div>'
        '<ul class="other-cats">'
        + "".join(f'<li><a class="chip" href="{esc(href("categories/" + s + ".html"))}">{esc(n)}</a></li>' for s, n in others)
        + "</ul></div></section>"
        if others
        else ""
    )
    body = f"""
    <div class="page-head">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><ol>
          <li><a href="{esc(HOME_PATH)}">Home</a></li>
          <li><a href="{esc(href("categories/"))}">Categories</a></li>
          <li aria-current="page">{esc(name)}</li>
        </ol></nav>
        <h1>{esc(name)}</h1>
        <p class="lead">{esc(desc)}</p>
        <p class="meta-line">{esc(plural(len(cat_entries), "guide"))} in this category</p>
      </div>
    </div>
    <section class="section-tight" aria-labelledby="cat-guides-title">
      <div class="container">
        <h2 class="visually-hidden" id="cat-guides-title">Guides in {esc(name)}</h2>
        {render_card_grid(cat_entries)}
      </div>
    </section>
{more_html}
{others_html}
    <div class="page-end"></div>
"""
    crumbs = breadcrumb_ld([("Home", HOME_URL), ("Categories", f"{BASE_URL}/categories/"), (name, canonical)])
    return page_shell(
        title=f"{name} Cancellation Guides | {SITE_TITLE}",
        description=desc,
        body_html=body,
        canonical=canonical,
        robots="noindex,follow" if thin else "index,follow",
        nav_current="categories",
        json_ld=[crumbs],
    )


def render_categories_index(by_cat: dict[str, list[dict[str, Any]]], cats: list[tuple[str, str, str]]) -> str:
    canonical = f"{BASE_URL}/categories/"
    tiles = "".join(
        '<div class="cat-tile">'
        f'<h3><a class="card-link" href="{esc(href("categories/" + slug + ".html"))}">{esc(name)}</a></h3>'
        f'<span class="cat-count">{esc(plural(len(by_cat[slug]), "guide"))}</span>'
        f'<p class="cat-desc">{esc(desc)}</p>'
        "</div>"
        for slug, name, desc in cats
    )
    body = f"""
    <div class="page-head">
      <div class="container">
        <nav class="breadcrumb" aria-label="Breadcrumb"><ol>
          <li><a href="{esc(HOME_PATH)}">Home</a></li>
          <li aria-current="page">Categories</li>
        </ol></nav>
        <h1>Browse cancellation guides by category</h1>
        <p class="lead">Pick the kind of service you are trying to leave. Every category lists its guides, the official route, and the billing cutoff.</p>
      </div>
    </div>
    <section class="section" aria-labelledby="all-cats-title">
      <div class="container">
        <h2 class="visually-hidden" id="all-cats-title">All categories</h2>
        <div class="cat-grid">{tiles}</div>
      </div>
    </section>
"""
    crumbs = breadcrumb_ld([("Home", HOME_URL), ("Categories", canonical)])
    return page_shell(
        title=f"Cancellation Guides by Category | {SITE_TITLE}",
        description="Browse step-by-step cancellation guides by category, from gyms and streaming apps to insurance and memberships.",
        body_html=body,
        canonical=canonical,
        nav_current="categories",
        json_ld=[crumbs],
    )


def render_prose_page(page: dict[str, Any], entries: list[dict[str, Any]]) -> str:
    slug = page["slug"]
    canonical = f"{BASE_URL}/{slug}.html"
    text = process_page_text(page.get("body_md", ""), len(entries), page["_source"])
    body_html = render_markdown(text, reserved_ids=RESERVED_IDS)
    updated = str(page.get("updated_at") or "")
    updated_html = f'<p class="updated">Last updated {esc(format_date(updated))}</p>' if updated else ""
    labels = {
        "about": "About",
        "methodology": "How we verify",
        "contact": "Contact",
        "privacy": "Privacy Policy",
        "terms": "Terms & Disclaimer",
    }
    links = "".join(
        f'<a href="{esc(href(s + ".html"))}">{esc(labels[s])}</a>' for s in REQUIRED_PAGES if s != slug
    )
    body = f"""
    <div class="container">
      <div class="prose-page">
        <h1>{esc(page["title"])}</h1>
        {updated_html}
        <div class="prose">
{body_html}
        </div>
        <nav class="page-links" aria-label="More about CancelPath"><span>More:</span>{links}</nav>
      </div>
    </div>
"""
    title = str(page["title"])
    full_title = title if SITE_TITLE in title else f"{title} | {SITE_TITLE}"
    return page_shell(
        title=full_title,
        description=page.get("description") or title,
        body_html=body,
        canonical=canonical,
        nav_current=slug if slug in {"about", "methodology", "contact"} else "",
    )


def render_not_found_page(entries: list[dict[str, Any]], canonical: str | None = None) -> str:
    latest = render_card_grid(entries[:3]) if entries else ""
    latest_html = (
        '<section class="section-tight" aria-labelledby="latest-title"><div class="container">'
        '<div class="section-head"><h2 id="latest-title">Newest guides</h2></div>'
        f"{latest}</div></section>"
        if entries
        else ""
    )
    body = f"""
    <div class="container">
      <div class="notfound">
        <h1>Page not found</h1>
        <p>That address is not part of CancelPath. It may have moved, or the link may be mistyped.</p>
        <div class="notfound-actions">
          <a class="btn btn-primary" href="{esc(HOME_PATH)}">Go to the home page</a>
          <a class="btn btn-secondary" href="{esc(href("categories/"))}">Browse categories</a>
        </div>
      </div>
    </div>
{latest_html}
    <div class="page-end"></div>
"""
    return page_shell(
        title=f"Page not found | {SITE_TITLE}",
        description="This CancelPath page does not exist.",
        body_html=body,
        canonical=canonical or f"{BASE_URL}/404.html",
        robots="noindex,follow",
    )


# ---------------------------------------------------------------------------
# Sitemap / robots / build
# ---------------------------------------------------------------------------

def build_sitemap_xml(urls: list[tuple[str, str]]) -> str:
    nodes = []
    for loc, lastmod in urls:
        lm = f"\n    <lastmod>{html.escape(lastmod)}</lastmod>" if lastmod else ""
        nodes.append(f"  <url>\n    <loc>{html.escape(loc)}</loc>{lm}\n  </url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(nodes)
        + "\n</urlset>\n"
    )


def build() -> None:
    check_config()
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    (PUBLIC_DIR / "guides").mkdir(exist_ok=True)
    (PUBLIC_DIR / "categories").mkdir(exist_ok=True)

    entries = load_entries()
    pages = load_pages()
    copy_assets()

    by_cat = group_by_category(entries)
    cats = published_categories(by_cat)
    published_slugs = {slug for slug, _, _ in cats}
    newest = newest_date(entries)

    sitemap_urls: list[tuple[str, str]] = []
    if not ROOT_URL:
        sitemap_urls.append((HOME_URL, newest))
    sitemap_urls.append((f"{BASE_URL}/categories/", newest))

    # Guides
    for e in entries:
        write_text(PUBLIC_DIR / "guides" / f"{e['slug']}.html", render_guide_page(e, entries))
        sitemap_urls.append((f"{BASE_URL}/guides/{e['slug']}.html", entry_date(e)))

    # Categories (thin ones are noindex and stay out of the sitemap until they reach the threshold)
    for slug, _, _ in cats:
        cat_entries = by_cat[slug]
        write_text(PUBLIC_DIR / "categories" / f"{slug}.html", render_category_page(slug, cat_entries, entries, cats))
        if len(cat_entries) >= MIN_INDEXABLE_CATEGORY_GUIDES:
            sitemap_urls.append((f"{BASE_URL}/categories/{slug}.html", newest_date(cat_entries)))
    for path in (PUBLIC_DIR / "categories").glob("*.html"):
        if path.name != "index.html" and path.stem not in published_slugs:
            path.unlink()
    write_text(PUBLIC_DIR / "categories" / "index.html", render_categories_index(by_cat, cats))

    # Home, static pages, 404
    write_text(PUBLIC_DIR / "index.html", render_home_page(entries))
    for slug in REQUIRED_PAGES + tuple(s for s in pages if s not in REQUIRED_PAGES):
        page = pages[slug]
        write_text(PUBLIC_DIR / f"{slug}.html", render_prose_page(page, entries))
        sitemap_urls.append((f"{BASE_URL}/{slug}.html", str(page.get("updated_at") or newest)))
    write_text(PUBLIC_DIR / "404.html", render_not_found_page(entries))

    write_text(PUBLIC_DIR / "sitemap.xml", build_sitemap_xml(sitemap_urls))

    # robots.txt is only read at the host root, so a project site under a root site must not ship one.
    robots_path = PUBLIC_DIR / "robots.txt"
    if ROOT_URL:
        if robots_path.exists():
            robots_path.unlink()
    else:
        write_text(robots_path, f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")

    print(f"Built {len(entries)} guide(s), {len(sitemap_urls)} sitemap URL(s)")
    print(f"BASE_URL={BASE_URL}")
    print(f"BASE_PATH={BASE_PATH}")
    print(f"ROOT_URL={ROOT_URL or '(unset)'}")
    print(f"HOME_URL={HOME_URL}")
    print(f"GA_MEASUREMENT_ID={GA_MEASUREMENT_ID or '(disabled)'}")
    print(f"ADSENSE_CLIENT={ADSENSE_CLIENT or '(unset)'}")
    print(f"ADS_ENABLED={ADS_ENABLED}")


def main() -> int:
    try:
        build()
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
