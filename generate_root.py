#!/usr/bin/env python3
"""Write the GitHub user-site landing page from current CancelPath entries.

The user site (https://dongwook482.github.io/) must be a real content page,
not a meta-refresh or JavaScript redirect to /cancelpath/. This script
rebuilds index.html from entries/ while preserving the exact GA4 tag used
for Search Console verification and leaving ads.txt untouched.

Example (nightly, after publishing a new guide):

    python3 /workspace/niche-site/generate_root.py --out /workspace/userpage-repo/index.html

Then commit and push /workspace/userpage-repo if index.html changed.
"""

from __future__ import annotations

import argparse
import html
import sys
from datetime import datetime, timezone
from pathlib import Path

# Import shared entry parsing and category chips from the CancelPath generator.
import generate as cp

ROOT_CANONICAL = "https://dongwook482.github.io/"
DEFAULT_OUT = Path("/workspace/userpage-repo/index.html")
# Exact snippet already on the live user-site homepage. Search Console
# verification depends on this measurement ID remaining in <head>.
GTAG_EXACT = (
    '<script async src="https://www.googletagmanager.com/gtag/js?id=G-W9882H0ZMH"></script>\n'
    "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
    "gtag('js',new Date());gtag('config','G-W9882H0ZMH');</script>"
)

PAGE_TITLE = "CancelPath — Verified Subscription Cancellation Guides"
PAGE_DESCRIPTION = (
    "Free, independent guides to cancel subscriptions and memberships. "
    "Each route is researched from real public complaints and cross-checked "
    "against official help pages and regulator materials."
)


def load_entries() -> list[dict]:
    entries: list[dict] = []
    if cp.ENTRIES_DIR.exists():
        for path in sorted(cp.ENTRIES_DIR.iterdir()):
            if path.suffix in {".md", ".json"}:
                entries.append(cp.parse_entry(path))
    entries.sort(key=lambda e: (e.get("updated_at", ""), e["slug"]), reverse=True)
    return entries


def guide_cards(entries: list[dict]) -> str:
    cards = []
    for e in entries:
        cards.append(
            f"""      <div class="card guide-card">
        {cp.category_chip(e["category_slug"], e["category"], "categories/" + e["category_slug"] + ".html")}
        <span class="badge">{html.escape(cp.page_type_label(e))}</span>
        <h3><a href="{cp.href("guides/" + e["slug"] + ".html")}">{html.escape(e["title"])}</a></h3>
        <p class="muted">{html.escape(e["summary"])}</p>
      </div>"""
        )
    return "\n".join(cards)


def render(entries: list[dict]) -> str:
    n = len(entries)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cards = guide_cards(entries)
    directory = cp.href("index.html")
    categories = cp.href("categories/index.html")
    about = cp.href("about.html")
    contact = cp.href("contact.html")
    privacy = cp.href("privacy.html")
    sitemap = cp.href("sitemap.xml")
    styles = cp.href("styles.css")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(PAGE_TITLE)}</title>
  <meta name="description" content="{html.escape(PAGE_DESCRIPTION)}">
  <link rel="canonical" href="{ROOT_CANONICAL}">
  {GTAG_EXACT}
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:ital,wght@0,400;0,500;0,600;0,700;0,800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{styles}">
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{ROOT_CANONICAL}"><span class="brand-mark" aria-hidden="true"></span>CancelPath</a>
      <nav class="nav" aria-label="Primary">
        <a href="{directory}">Directory</a>
        <a href="{categories}">Categories</a>
        <a href="{about}">About</a>
        <a href="{contact}">Contact</a>
        <a href="{privacy}">Privacy</a>
      </nav>
    </div>
  </header>

  <main id="main" class="container">
    <section class="hero hero-home">
      <h1>Verified routes out of hidden cancellation loops.</h1>
      <p>CancelPath is a free, independent directory of practical guides for canceling subscriptions and memberships. Official apps and billing portals often hide, move, or break the cancel button. Each guide starts from real public complaints and is checked against official help pages before publication.</p>
      <p><a class="btn" href="{directory}">Open the full directory</a></p>
    </section>

    <article class="legal-page" style="margin-bottom: 28px;">
      <h2>What CancelPath is</h2>
      <p>This site exists to document the working cancellation path for one service at a time: the official web portal or billing-channel menu, the cutoff that actually stops the next charge, and what to do when the in-app button is missing. It is not affiliated with the companies named in the guides.</p>
      <h2>How guides are researched</h2>
      <p>A page typically begins with a recent public complaint on X or Reddit — a failed cancel, a surprise renewal, or a mismatch between the app and the company that actually bills the card. Those reports are then cross-checked against the company's official help pages or account portals and, when a claim involves consumer rights, against regulator materials such as CFPB or FTC guidance. URLs, cutoff dates, phone numbers, and quotes are not invented; each factual claim is cited on the guide page.</p>
      <h2>Not legal advice</h2>
      <p>Guides are general information about cancellation routes and publicly available consumer-protection materials. They are not legal advice and are not a substitute for advice from a qualified attorney or from the company or regulator that issued a given rule. Always confirm cancellation in writing and check your next statement.</p>
      <p class="muted">Editorial details, independence notes, and how to send a correction are on the <a href="{about}">About</a> and <a href="{contact}">Contact</a> pages. The <a href="{privacy}">Privacy Policy</a> describes analytics and hosting. Last generated: {html.escape(generated)}.</p>
    </article>

    <h2>Published guides ({n})</h2>
    <div class="grid">
{cards}
    </div>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-brand">
        <p class="brand footer-logo"><span class="brand-mark" aria-hidden="true"></span>CancelPath</p>
        <p>Independent cancellation routes, cited from official help pages and real public complaints.</p>
      </div>
      <nav class="footer-nav" aria-label="Footer">
        <a href="{directory}">Directory</a>
        <a href="{categories}">Categories</a>
        <a href="{about}">About</a>
        <a href="{contact}">Contact</a>
        <a href="{privacy}">Privacy</a>
        <a href="{sitemap}">Sitemap</a>
      </nav>
    </div>
    <div class="container">
      <p class="muted footer-note">Always confirm cancellation in writing and check your next statement. Guides are not legal advice.</p>
    </div>
  </footer>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate the dongwook482.github.io landing page from CancelPath entries.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Path to index.html (default: {DEFAULT_OUT})",
    )
    args = parser.parse_args(argv)

    entries = load_entries()
    if not entries:
        print("error: no CancelPath entries found", file=sys.stderr)
        return 1

    out_path: Path = args.out
    html_out = render(entries)

    if "G-W9882H0ZMH" not in html_out or GTAG_EXACT not in html_out:
        print("error: generated HTML is missing the exact GA tag", file=sys.stderr)
        return 1
    if "http-equiv" in html_out.lower() and "refresh" in html_out.lower():
        print("error: generated HTML must not include a meta refresh", file=sys.stderr)
        return 1
    if "location.href" in html_out or "location.replace" in html_out:
        print("error: generated HTML must not include a JS redirect", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"Wrote {out_path} with {len(entries)} guide(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
