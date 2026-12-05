# CancelPath

Free, independent directory of source-cited guides for cancelling subscriptions and memberships.

- **Live site:** https://dongwook482.github.io/cancelpath/
- **Source:** this repository, laid out as:
  - `entries/` — one Markdown guide per service (JSON frontmatter + body)
  - `pages/` — the static trust pages: about, methodology, contact, privacy, terms
  - `assets/` — `styles.css`, `site.js`, `favicon.svg`, copied into `public/` by the generator
  - `generate.py` — builds `entries/`, `pages/` and `assets/` into `public/`, configured by `site.json`
  - `generate_root.py` — writes the user-site landing page (`index.html`) plus `robots.txt`, `sitemap.xml` and `404.html` for https://dongwook482.github.io/
  - `preview.py` — local preview at http://127.0.0.1:8088 that mirrors the production URL layout
- **Nightly publish:** add one markdown guide, then run `./deploy.sh`
- **Local preview:** `python3 generate.py && python3 generate_root.py --out ../userpage-repo/index.html && python3 preview.py`

See `PUBLISHING.md` for the full nightly procedure, the page format, money-report rules, and AdSense / Search Console next steps.
