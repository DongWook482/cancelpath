#!/usr/bin/env python3
"""Write the GitHub user-site landing page from current CancelPath entries.

The user site (https://dongwook482.github.io/) must be a real content page,
not a meta-refresh or JavaScript redirect to /cancelpath/. This script writes
the same home page that generate.py writes to public/index.html (both declare
the root URL as canonical), plus robots.txt, sitemap.xml and 404.html next to
it. The GA4 tag comes from site.json and stays in <head> for Search Console
verification. ads.txt is never touched.

Example (nightly, after publishing a new guide):

    python3 /workspace/niche-site/generate_root.py --out /workspace/userpage-repo/index.html

Then commit and push /workspace/userpage-repo if anything changed.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Shared entry parsing, page rendering and config come from the CancelPath generator.
import generate as cp

DEFAULT_OUT = Path("/workspace/userpage-repo/index.html")


def load_entries() -> list[dict]:
    return cp.load_entries()


def validate_home(html_out: str) -> str | None:
    """Return an error message when the landing page breaks a hard requirement, else None."""
    head = html_out.split("</head>", 1)[0]
    if not cp.GA_MEASUREMENT_ID:
        return "ga_measurement_id is not configured in site.json; Search Console verification needs the GA tag"
    if f"gtag/js?id={cp.GA_MEASUREMENT_ID}" not in head:
        return f"generated HTML is missing the gtag.js?id={cp.GA_MEASUREMENT_ID} tag in <head>"
    if re.search(r"<meta[^>]+http-equiv\s*=\s*[\"']?refresh", html_out, re.IGNORECASE):
        return "generated HTML must not include a meta refresh"
    if "location.href" in html_out or "location.replace" in html_out:
        return "generated HTML must not include a JS redirect"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate the dongwook482.github.io landing page from CancelPath entries.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Path to index.html (default: {DEFAULT_OUT})",
    )
    args = parser.parse_args(argv)

    try:
        cp.check_config()
        entries = load_entries()
    except cp.BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not entries:
        print("error: no CancelPath entries found", file=sys.stderr)
        return 1

    # With no (valid) root_url the "root" falls back to the project URL, e.g. for a local SITE_BASE_URL build.
    site_root = cp.ROOT_URL or cp.BASE_URL
    newest = cp.newest_date(entries)

    home_html = cp.render_home_page(entries)
    error = validate_home(home_html)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    sitemaps = [f"{site_root}/sitemap.xml"]
    if f"{cp.BASE_URL}/sitemap.xml" not in sitemaps:
        sitemaps.append(f"{cp.BASE_URL}/sitemap.xml")
    robots = "User-agent: *\nAllow: /\n" + "".join(f"Sitemap: {url}\n" for url in sitemaps)

    out_path: Path = args.out
    out_dir = out_path.parent
    cp.write_text(out_path, home_html)
    cp.write_text(out_dir / "robots.txt", robots)
    cp.write_text(out_dir / "sitemap.xml", cp.build_sitemap_xml([(cp.HOME_URL, newest)]))
    cp.write_text(out_dir / "404.html", cp.render_not_found_page(entries, canonical=f"{site_root}/404.html"))

    print(f"Wrote {out_path} with {len(entries)} guide(s)")
    print(f"Wrote {out_dir / 'robots.txt'}, {out_dir / 'sitemap.xml'}, {out_dir / '404.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
