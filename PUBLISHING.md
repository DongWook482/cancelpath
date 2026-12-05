# CancelPath — Nightly Publishing, Money Report & Hosting Guide

**Live site:** https://dongwook482.github.io/cancelpath/  
**Repository:** https://github.com/DongWook482/cancelpath  
**Local preview (optional):** `python3 generate.py && python3 generate_root.py --out ../userpage-repo/index.html && python3 preview.py` — run from `niche-site/`; `preview.py` serves `../userpage-repo/` at `/` and `public/` at `/cancelpath/` on http://127.0.0.1:8088, the same URL layout as production.

## 1. Directory Layout (on the Box)
- `/workspace/niche-site/entries/*.md` — Source guide entries (JSON frontmatter + Markdown body). **Keep source here; never use `dist/`, `build/`, or `out/` directory names.**
- `/workspace/niche-site/pages/*.md` — Static trust pages: `about`, `methodology`, `contact`, `privacy`, `terms` (JSON frontmatter + Markdown body; format below). Edit the text here, not in `generate.py`.
- `/workspace/niche-site/assets/` — `styles.css`, `site.js`, `favicon.svg`. The generator copies them into `public/`; CSS is no longer embedded in `generate.py`.
- `/workspace/niche-site/generate.py` — Pure Python stdlib static site builder (`entries/` + `pages/` + `assets/` → `public/`). All internal links use the `/cancelpath/` base path when `SITE_BASE_URL=https://dongwook482.github.io/cancelpath`.
- `/workspace/niche-site/generate_root.py` — Writes the user-site landing page and the host-root crawler files (see step 5b).
- `/workspace/niche-site/preview.py` — Local preview server (see the command above).
- `/workspace/niche-site/site.json` — Site configuration:
  - `base_url` — Canonical URL of the project site (`https://dongwook482.github.io/cancelpath`). The `SITE_BASE_URL` environment variable overrides it, and both `.github/workflows/pages.yml` and `deploy.sh` set that variable, so changing this value alone does not change what gets published. See "Moving to a custom domain" in section 4.
  - `root_url` — `https://dongwook482.github.io`. The home canonical and the logo link point there while the project lives under a sub-path. Clear it when the project moves to a custom domain.
  - `ga_measurement_id` — `G-W9882H0ZMH`. Clearing it rebuilds the site without the tag and removes the analytics sections from the privacy policy. `generate_root.py` refuses to run without it (`error: ga_measurement_id is not configured`), because the user-site page relies on the tag for Search Console verification.
  - `ads_enabled` — Leave `false` until AdSense has approved the site (see section 3). The AdSense loader script and the privacy-policy, terms, about and methodology wording switch automatically when it becomes `true`. Setting it to `true` without a valid `adsense_client` fails the build.
  - `adsense_client` — `ca-pub-…`, the same id as in `ads.txt`. Emits the `google-adsense-account` meta tag on every page; the AdSense loader script is emitted only once `ads_enabled` is `true`.
  - `contact_email` — Public contact address, shown on the contact page. Empty hides the email section. Set it before re-submitting to AdSense.
  - `operator_name` — Publisher name shown on the about and privacy pages. Empty makes the pages say "an independent individual publisher".
  - `github_repo` — `DongWook482/cancelpath`. Used for the source link and the GitHub Issues link on the contact page.
- `/workspace/niche-site/public/` — Generated HTML (`index.html`, `about.html`, `methodology.html`, `contact.html`, `privacy.html`, `terms.html`, `404.html`, `categories/`, `guides/`, `sitemap.xml`, `robots.txt`, `styles.css`, `site.js`, `favicon.svg`). `public/robots.txt` is written only when `root_url` is unset (local or custom-domain builds). With `root_url` set, as today, the only robots.txt is the one `generate_root.py` writes at the host root.
- `/workspace/niche-site/deploy.sh` — Rebuild with the public base URL, commit, push `main`, and verify the live GitHub Pages URLs.
- `/workspace/niche-site/.github/workflows/pages.yml` — Builds `public/` and deploys it to GitHub Pages.
- `/workspace/niche-site/publish_log.csv` — Append-only nightly publishing log.
- `/workspace/niche-site/revenue_ledger.json` — Verified revenue ledger (strictly real payouts/conversions only).
- `/workspace/niche-site/money_report.py` — Prints verified site & revenue metrics, plus visitor counts from a fresh `analytics_snapshot.json` when present.
- `/workspace/niche-site/analytics_snapshot.json` — Optional local GA snapshot written by the parent (gitignored). Not invented by the generator or money report.

### Static page format (`pages/*.md`)

```
---json
{ "slug": "privacy", "title": "Privacy Policy", "description": "<meta description, 155 characters or fewer>", "updated_at": "YYYY-MM-DD" }
---
Markdown body
```

- The title is rendered as the page H1, so the body starts with a paragraph or a `##` heading. Change `updated_at` whenever the text changes.
- Supported Markdown only: `##` / `###` headings, paragraphs, single-level `- ` and `1. ` lists (one line per item), `**bold**`, `` `code` ``, links, GitHub tables and `> ` blockquotes. Raw HTML (it is escaped), single-`*` or `_` italics, nested lists, images, hard line breaks and footnotes are not supported.
- Links: `https://…`, `mailto:…`, or site-internal root-relative paths (`/`, `/about.html`, `/methodology.html`, `/contact.html`, `/privacy.html`, `/terms.html`, `/categories/`).
- Tokens: `{{contact_email}}`, `{{operator_name}}`, `{{github_repo}}`, `{{guide_count}}`, `{{site_title}}`.
- Line-level conditionals, each marker alone on its own line and never nested: `{{#if NAME}}` … optional `{{else}}` … `{{/if}}`, with NAME one of `contact_email`, `operator_name`, `ads_enabled`, `ga_measurement_id`, `adsense_client`. Every page must read correctly in both branches of every conditional it uses.
- Only state facts the repository supports. These pages are published under the owner's responsibility; do not add claims about staff, reviewers, readers, awards, or testing that nobody can back up.

---

## 2. Nightly Publishing Routine (Exact Steps)

Run once every night (recommended ~23:00 KST):

1. **Discover today's fresh cancellation complaint (X + Reddit):**
   - Search recent X posts via the `x` MCP (`search_posts_all`) with queries such as:
     `("how do i cancel" OR "can't cancel" OR "won't let me cancel") (subscription OR membership OR plan) -is:retweet lang:en`
   - Search recent Reddit threads (`WebSearch` `site:reddit.com` for `"can't cancel"` / `"cancel membership"` / specific brand + `2026`).
   - Pick **one specific service/brand** not already in `/workspace/niche-site/publish_log.csv` that has clear, repeatable friction (e.g., WHOOP, Oura Ring, Vanity Fair, ElevenLabs, Duolingo/Apple billing, YouTube TV, Crunch Gym).

2. **Verify official + community escape path:**
   - Look up the service's official Help/Terms cancellation URL (`WebSearch` / `WebFetch`) and cross-check with real user workarounds from X/Reddit.
   - Never invent URLs, cutoff dates, phone numbers, or quotes. Only include verified facts and cite every source URL.

3. **Write one new guide file:**
   - Create `/workspace/niche-site/entries/<slug>.md` using the `---json ... ---` frontmatter schema (see `entries/planet-fitness-cancel-membership.md` as template).
   - Required frontmatter keys: `slug`, `title`, `service_name`, `category`, `category_slug`, `difficulty`, `cancel_method`, `direct_url`, `cutoff_rule`, `summary`, `published_at`, `updated_at`, `sources`. Optional: `short_title`, `deck`.
   - **Title convention:** `How to Cancel X (YYYY): detail, detail`. The generator shows the part before `(YYYY):` as the H1 / card title and the rest as a subtitle, so keep the first part under ~60 characters. The optional frontmatter keys `short_title` and `deck` override the split.
   - **Quality bar:**
     - Add original value instead of restating a help page: which billing channel applies, the cutoff, the proof to keep, and what to do if the charge continues.
     - Keep quotes to one or two sentences, attributed, with a link to the original post.
     - Never copy help-page text wholesale.
     - No near-duplicate guides: check `publish_log.csv` and `entries/` first.
     - Link to related guides where relevant.
   - **Category threshold:** a category with fewer than 3 guides is `noindex` and omitted from the sitemap until it reaches 3.

4. **Append to `/workspace/niche-site/publish_log.csv`:**
   - Add one line: `YYYY-MM-DD,<slug>,<service_name>,<category>,<sources_count>,published,<short_note>`.

5. **Rebuild, publish, and verify the public URL:**
   ```bash
   DEPLOY_MESSAGE="Publish YYYY-MM-DD: <slug>" /workspace/niche-site/deploy.sh
   curl -fsS https://dongwook482.github.io/cancelpath/guides/<slug>.html | grep -q "<service_name>"
   curl -fsS https://dongwook482.github.io/cancelpath/sitemap.xml | grep -q "<slug>"
   curl -fsS -o /dev/null -w "%{http_code}\n" https://dongwook482.github.io/cancelpath/styles.css
   ```
   `deploy.sh` sets `SITE_BASE_URL=https://dongwook482.github.io/cancelpath`, runs `generate.py`, commits, pushes `main`, waits for GitHub Actions to deploy, and checks that the homepage, guide, category pages, the about / methodology / contact / privacy / terms pages, sitemap, CSS, `site.js` and `favicon.svg` return HTTP 200. Do not treat the local `127.0.0.1:8088` preview as the published site.

5b. **Refresh the user-site landing page** (https://dongwook482.github.io/, the repo at `/workspace/userpage-repo`). This is a real content page, not a redirect. After a new guide is published, regenerate the landing page and, if anything changed, commit and push that repo. `generate_root.py --out …/index.html` now also writes `robots.txt`, `sitemap.xml` and `404.html` next to `index.html`. The host-root `robots.txt` is the only one crawlers read, and it points at both sitemaps, so commit all of these files. Still never edit `ads.txt`. Keep the GA tag `G-W9882H0ZMH` in `<head>`:
   ```bash
   python3 /workspace/niche-site/generate_root.py --out /workspace/userpage-repo/index.html
   ```

6. **Refresh the Analytics snapshot (optional but preferred) and send the Money Report:**
   - The parent (or this job, once the GA connector is used) should write `/workspace/niche-site/analytics_snapshot.json` with verified GA4 numbers. Do not invent values. If the file is missing or older than 48 hours, the report prints `Visitors: not yet fetched` (or a stale warning) and continues.
   - Execute `python3 /workspace/niche-site/money_report.py`.
   - Report **only real verified numbers** from `revenue_ledger.json`, `publish_log.csv`, and a fresh `analytics_snapshot.json`. Never estimate or fabricate earnings or visitor counts.

---

## 3. Money Report Approach & What's Needed for Real Revenue

- **Current state:** Gross revenue is strictly **`$0.00 USD`**. The site is on GitHub Pages at https://dongwook482.github.io/cancelpath/. Google Analytics 4 is installed for measurement only. The site has applied to Google AdSense but is not approved: no ads are shown and no affiliate links exist.
- **How `money_report.py` stays honest:**
  - Reads `publish_log.csv` for true page count and latest deployment.
  - Reads `revenue_ledger.json` for verified transactions and active monetization channels.
  - Reads `analytics_snapshot.json` only when it exists, parses, and is fresh (`fetched_at` within 48 hours). Otherwise it prints `Visitors: not yet fetched` (or a stale/incomplete warning) and never fills in zeros or estimates.
  - Once a monetization channel is connected (manually or via API export), verified payouts/commissions are appended to `revenue_ledger.json` (or pulled via that network's reporting API with user authorization).
- **Requirements to move from `$0.00` to real revenue:**
  1. Public hosting — **done** (GitHub Pages, no custom domain yet; a custom domain is strongly recommended for AdSense, see the checklist below).
  2. **Search indexing (needs the user's Google login):** Verify the property in [Google Search Console](https://search.google.com/search-console) with the owner's Google account, then submit **both** sitemaps: `https://dongwook482.github.io/sitemap.xml` and `https://dongwook482.github.io/cancelpath/sitemap.xml`. (Do not create or sign in to this account on the user's behalf until they start that step.)
  3. **AdSense application (user must apply; do not sign up automatically):** The first AdSense review (2026-12-04) came back **"needs attention"** with no specific reason given. Re-submit with the same Google account only after the checklist below is done. Do not treat GA4 as advertising: `ads_enabled` stays `false` until AdSense has approved the site.
     - **Re-submission checklist:**
       - 20–25+ guides published (14 as of 2026-12-05).
       - Some Search Console impressions for the site.
       - Trust pages live: about, methodology, contact (with `contact_email` set in `site.json`), privacy, terms.
       - A custom domain, strongly recommended. AdSense's URL rules only allow subdomains on host-partner sites. "Moving to a custom domain" in section 4 lists every file and setting that has to change.
     - **When approved:** first turn on the "European regulations" consent message under Privacy & messaging in AdSense, and turn on Auto ads in AdSense. Then set `"ads_enabled": true` in `site.json` and deploy. The AdSense loader script and the privacy, terms, about and methodology wording switch automatically.
     - **Ad placement:** ads are placed by AdSense Auto ads through the loader script. The reserved `#ad-slot-top` / `#ad-slot-bottom` placeholders stay hidden, and placing manual ad units needs a generator change. `ads_enabled: true` without a valid `adsense_client` fails the build.
  4. Optional affiliates (Impact, CJ, PartnerStack, or direct programs such as Privacy.com / Rocket Money) with disclosed referral links. The about, methodology and terms pages currently state that there are no affiliate links, and the pages promise that the privacy policy is updated before any new data-collecting service goes live; update `pages/*.md` the same day any affiliate link is added.

---

## 5. Google Analytics 4

- **Measurement ID:** `G-W9882H0ZMH` (set in `site.json` as `ga_measurement_id`; `generate.py` injects the standard gtag.js snippet into every page `<head>`).
- **GA4 property:** 565757222
- **GA4 account:** 417408988 (the owner's Google account)
- Ads are not enabled. Removing or clearing `ga_measurement_id` rebuilds the site without the tag, but `generate_root.py` then refuses to run (see the `site.json` keys in section 1).
- The privacy policy (`pages/privacy.md`, published as `privacy.html`) discloses GA4, cookies / similar storage, Google Fonts, GitHub Pages hosting and the AdSense advertising terms, and links to [Google's Privacy Policy](https://policies.google.com/privacy) and [How Google uses information from sites](https://policies.google.com/technologies/partner-sites).

### `analytics_snapshot.json` schema

Write this file on the box at `/workspace/niche-site/analytics_snapshot.json` (gitignored; not deployed). Use only numbers returned by the GA connector. Example:

```json
{
  "date_range": {
    "start": "2026-11-17",
    "end": "2026-11-23"
  },
  "active_users": 12,
  "sessions": 15,
  "page_views": 40,
  "top_pages": [
    {"path": "/cancelpath/", "page_views": 18},
    {"path": "/cancelpath/guides/planet-fitness-cancel-membership.html", "page_views": 9}
  ],
  "fetched_at": "2026-11-24T23:00:00+09:00"
}
```

- `date_range` (required for a complete report): object with `start` and `end` as `YYYY-MM-DD`. A plain string such as `"2026-11-17/2026-11-23"` is also accepted.
- `active_users`, `sessions`, `page_views` (required): integers from GA4. Do not default missing values to 0.
- `top_pages` (optional): array of objects. Each item should include `path` (or `page` / `page_path`) and `page_views` (or `views`).
- `fetched_at` (required): ISO 8601 timestamp, preferably with offset (KST `+09:00` or `Z`). The snapshot is treated as fresh for 48 hours after this time.

---

## 4. Public Hosting Status

The site is public on **GitHub Pages** from `DongWook482/cancelpath` (`main` branch, GitHub Actions workflow deploys `public/`).

Other free options remain available if we ever leave GitHub Pages:

1. **Cloudflare Pages** — Cloudflare account linked to this repo (publish directory `public/`) or a `CLOUDFLARE_API_TOKEN` for Wrangler, plus optional custom-domain DNS.
2. **Netlify** — Netlify account linked to this repo (publish directory `public/`) or a personal access token for the CLI.

### Moving to a custom domain

Changing `base_url` alone is not enough: the `SITE_BASE_URL` environment variable overrides `site.json`, and CI and `deploy.sh` both set it to the github.io URL. Do all of these:

1. `site.json`: set `base_url` to the domain and clear `root_url`.
2. `.github/workflows/pages.yml`: change `SITE_BASE_URL` in the build step.
3. `deploy.sh`: change the `SITE_BASE_URL` default (line 8). Its URL checks follow that variable.
4. Set the custom domain in the repository's GitHub Pages settings and at the DNS provider.
5. `ads.txt` must be served at the new domain's root, so commit a copy as `public/ads.txt` in the project repo. Do not edit the original in the user-site repo.
6. `public/robots.txt` is then generated automatically, because it is written only when `root_url` is unset.
7. Add the new domain as the site in AdSense and as a property in Search Console, and submit its sitemap.
8. Step 5b (`generate_root.py`) is no longer needed for SEO once the domain is the canonical home.
