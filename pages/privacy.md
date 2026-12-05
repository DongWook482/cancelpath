---json
{
  "slug": "privacy",
  "title": "Privacy Policy",
  "description": "What data CancelPath and its providers process: analytics, advertising cookies, Google Fonts and GitHub Pages hosting, plus your choices.",
  "updated_at": "2026-12-05"
}
---
This policy explains what happens to your data when you visit CancelPath, who handles it, and what you can do about it. It describes only what the site does today.

## Who is responsible

{{#if operator_name}}
CancelPath is run by {{operator_name}}, who is responsible for the site and for this policy.
{{else}}
CancelPath is run by an independent individual publisher, who is responsible for the site and for this policy.
{{/if}}

## What the site does not collect

CancelPath is a static website. It has no accounts, comments, sign-up or contact forms, or payments, and it never asks for a login or payment details. The site itself does not ask for your name, email address or any other personal information, and it does not run its own server. The data described below is collected by third-party providers whose services the pages use.

{{#if ga_measurement_id}}
## Google Analytics 4

This site uses Google Analytics 4, a measurement service from Google, to see how many people visit, which pages they read and how they arrive. Google may process your IP address, your device and browser details, the pages you view and the page that referred you, and may set or read cookies or similar storage in your browser. The reports CancelPath sees show totals and trends, such as pages viewed and general location. They do not name individual visitors.

Google handles this data under the [Google Privacy Policy](https://policies.google.com/privacy). You can stop Google Analytics from measuring your visits with the [Google Analytics opt-out browser add-on](https://tools.google.com/dlpage/gaoptout).
{{/if}}

## Advertising and Google AdSense

{{#if ads_enabled}}
This site shows ads served by Google AdSense.
{{else}}
This site has applied to Google AdSense and does not show ads yet. When ads are shown, the following applies.
{{/if}}

**[How Google uses information from sites or apps that use our services](https://policies.google.com/technologies/partner-sites)**

- Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites.
- Google's use of advertising cookies enables it and its partners to serve ads to users based on their visit to this site and/or other sites on the Internet.
- Third parties may place and read cookies on your browser, or use web beacons or IP addresses, as a result of ad serving on this site.
- You can opt out of personalised advertising at [Google Ads Settings](https://www.google.com/settings/ads).
- You can opt out of third-party vendors' use of cookies for personalised advertising at [aboutads.info/choices](https://www.aboutads.info/choices/) or the [Network Advertising Initiative opt-out page](https://optout.networkadvertising.org/). Visitors in Europe can use [Your Online Choices](https://www.youronlinechoices.eu/).

## Consent for visitors in the EEA, the UK and Switzerland

{{#if ads_enabled}}
Visitors in the European Economic Area, the United Kingdom and Switzerland see a Google-certified consent message. It asks for consent before advertising cookies or personalised ads are used.
{{else}}
Ads are not shown yet. When ads are enabled, visitors in the European Economic Area, the United Kingdom and Switzerland will see a Google-certified consent message. It will ask for consent before advertising cookies or personalised ads are used.
{{/if}}

## Google Fonts

The pages load fonts from `fonts.googleapis.com` and `fonts.gstatic.com`. When a page loads, your browser requests the font files from Google, so Google receives your IP address and browser details. Google handles this under the [Google Privacy Policy](https://policies.google.com/privacy).

## Hosting on GitHub Pages

CancelPath is hosted on GitHub Pages. GitHub handles the request logs for the site, which can include your IP address, browser details and the page requested, under the [GitHub General Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). CancelPath does not receive those logs.

## Cookies and similar technologies at a glance

Providers may set or read cookies or similar storage as described above. This table lists each provider, why it is involved and when it applies.

| Provider | Purpose | When it applies |
| --- | --- | --- |
{{#if ga_measurement_id}}
| Google Analytics 4 | Measuring visits and which pages are read | On every page |
{{/if}}
{{#if ads_enabled}}
| Google AdSense and its advertising partners | Serving and measuring ads, including personalised ads | On pages that show ads. Visitors in the EEA, the UK and Switzerland are asked for consent first |
{{else}}
| Google AdSense and its advertising partners | Serving and measuring ads, including personalised ads | Not yet, because the site does not show ads. It will apply once ads are enabled |
{{/if}}
| Google Fonts | Delivering the typefaces used on the pages | On every page. Google receives your IP address and browser details |
| GitHub Pages | Hosting the site | On every request. GitHub handles the request logs |

## External links

Guides link to official company pages, regulator sites and public posts on X and Reddit. Those sites have their own privacy practices, which CancelPath does not control. Read their policies before you share information with them.

## Children

CancelPath is not directed at children under 13 and does not knowingly collect their data.

## Your choices and rights

- **Browser controls.** You can block or delete cookies in your browser settings, and many browsers can block third-party cookies.
- **Advertising opt-outs.** Use the links in the Advertising section above to opt out of personalised ads and of third-party vendors' use of cookies.
{{#if ga_measurement_id}}
- **Analytics opt-out.** Install the Google Analytics opt-out browser add-on described above.
{{/if}}
- **Data held by Google or GitHub.** Google and GitHub hold the data they collect, so requests to access, correct or delete it go to them. Their privacy pages are linked above. Depending on where you live, you may have legal rights over your personal data, such as access or deletion.
- **Questions.** For questions about this policy, use the [contact page](/contact.html).

## Changes to this policy

Material changes are posted on this page with a new updated date. If ads are turned on, or another service that collects data is added, this page is updated before it goes live.

## Contact

Questions about this policy can go through the [contact page](/contact.html) or GitHub Issues at [github.com/{{github_repo}}/issues](https://github.com/{{github_repo}}/issues). Issues are public, so do not post personal details there.
