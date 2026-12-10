# Math Treasures — كنوز الرياضيات (website)

Static Arabic (RTL) website for parents about **Math Treasures**, an
offline-first maths adventure game for Algerian Grade 5 primary pupils.
It presents the product honestly, summarises the curriculum scope, and hosts
the support, privacy, terms and data-deletion pages.

> **Status: launch site, published on GitHub Pages** (authorized by the
> owner on 2026-11-29). The app is on Google Play (live since 2026-12-07);
> every page says so and states that it is a helper application: the content
> is reviewed by the app team (2026-12-01), follows the Grade 5 programme, does
> not follow the textbook pages, and has not been reviewed by a teacher.
> Since 2026-11-30 the privacy, terms and data-deletion pages are the current
> policy (indexable, no draft banner). One placeholder (the gameplay video)
> is still visible; see the list at the end of this file.

## What is in this repository

| Path | Purpose |
|---|---|
| `index.html`, `features.html`, `curriculum.html`, `download.html`, `faq.html`, `support.html` | Public pages (indexable) |
| `privacy.html`, `terms.html`, `data-deletion.html` | Privacy policy, terms of use, data deletion: the current policy (indexable, in the sitemap) |
| `404.html` | Not-found page (`noindex`) |
| `assets/css/site.css` | The only stylesheet (system font stack, no web fonts) |
| `assets/js/site.js` | Mobile navigation toggle only; the site works without JavaScript |
| `assets/img/*.svg`, `favicon.svg` | Original geometric decorations (no faces, no text, no copied artwork) |
| `sitemap.xml`, `robots.txt`, `.nojekyll` | Metadata for the expected Pages URL |
| `tools/check_site.py` | Static checker (Python standard library only) |
| `.github/workflows/ci.yml` | Runs the checker; manual only (`workflow_dispatch`), never on push or pull request |
| `.github/workflows/pages.yml` | GitHub Pages deployment on every push to `main` (and by hand) |

Plain HTML, one CSS file, one small JS file. No framework, no build step, no
analytics, no cookies, no third-party requests. The header, navigation and
footer are repeated in every page by hand; the checker verifies that the
navigation is identical everywhere.

## Local preview

From the repository root:

```sh
python -m http.server 8000
```

Then open <http://localhost:8000/>. All links and asset references are
relative, so the site also works from a sub-path
(`https://yousoft.site/math-treasures-site/`).

## Checks

```sh
python tools/check_site.py            # must exit 0 before every commit
python tools/check_site.py --release  # additionally fails while blocking placeholders remain
```

The checker fails on, among other things: a missing `lang="ar"`/`dir="rtl"`,
title, meta description, viewport or single `<h1>`; broken or non-relative
internal links; any external script, style, font, image, iframe or form;
external `<a>` links outside the allow-list (the support `mailto:` address
and the app's exact Google Play URL); a legal-draft banner on a page not
listed in `DRAFT_PAGES` (now empty); forbidden content (any other store link,
currency amounts, claims of ministry approval or legal compliance,
testimonials, ratings, trackers); bracketed placeholder text that is not
marked with `data-placeholder`; sitemap entries that do not match the pages;
text baked into SVG files; text colour pairs below WCAG AA; and any trigger
other than push or manual start on the deployment workflow. It prints the list of remaining
placeholders on every run.

The checker cannot judge pictures. Every new illustration must be reviewed by
a person against the art rule: no visible facial features on any human,
animal or object, no characters with faces, no real banknotes, no text inside
images, original work only.

## Deployment

The owner authorized publication on 2026-11-29. `pages.yml` deploys the site
on every push to `main` (and can be started by hand from the Actions tab). It
runs `tools/check_site.py` first and deploys nothing if the checker fails. Only
the site files are published (`*.html`, `assets/`, `favicon.svg`,
`robots.txt`, `sitemap.xml`).

Before every merge to `main`, `python tools/check_site.py --release` must
exit 0 (no blocking placeholder left).

The legal pages were published as the current policy on 2026-11-30 at the
owner's request (dated 30 November 2026). They were not reviewed by a
lawyer; the pages do not claim otherwise. Putting a page back into draft
means adding it to `DRAFT_PAGES` in the checker and restoring its banner and
`noindex` in the same change.

Notes:

- Canonical URLs, `og:url`, `sitemap.xml` and `robots.txt` assume
  `https://yousoft.site/math-treasures-site/`. If the address changes
  (custom domain), update `BASE_URL` in `tools/check_site.py` and those files
  together.
- `robots.txt` is only honoured at the root of a host. On a project site
  under a sub-path, crawlers ignore it; the `noindex` meta tag is what
  keeps `404.html` out of search results.
- `404.html` uses relative links like every other page. GitHub Pages also
  serves it for missing URLs in deeper paths (`/math-treasures-site/a/b`),
  where those relative references do not resolve. The site has no
  sub-directories, so this only affects mistyped deep URLs.
- No Open Graph image is declared, because no real social card exists yet.

## Cross-repository contract

The app lives in a separate **private** repository
(`dzstoredzd/math-treasures-app`). This repository is **public**.

- No app source code, internal documents, internal identifiers or design
  documents are copied here.
- Curriculum wording must mirror the app's content status. Today: the
  app is a helper application whose content follows the Ministry of
  National Education's 2022–2023 annual plan for Grade 5 mathematics; the
  app team reviewed it; it does not follow the textbook pages and no teacher
  reviewed it; the project is independent and not endorsed by the
  ministry. The store build may still show «مسودة» chips until the next
  release. Change the site only after the status changes in the app.
- The first playable version covers three missions and six skills. Do not
  describe planned content as available.
- Screenshots and videos must be real captures from the app, without faces
  or children's data. The screenshots in `assets/img/shots/` are unedited
  captures of the development build on an Android emulator (November 2026),
  only scaled down to 540 px wide; their caption says so, and says that the
  art is temporary. Replace them when the app's look
  changes. They are the only binary files of the site: the checker accepts
  PNG files only in that folder, each under 200 KB and used by a page. The
  video placeholder stays until a real gameplay video exists.
- The labels on `features.html` ("in the first version" / "planned") must
  match what the app build actually contains.
- Price: free download; from app 0.4.0 the R02 region is free and the rest
  opens with an activation code (owner, 2026-12-07). No amount on the site. Store link: the app's Google Play page
  (`https://play.google.com/store/apps/details?id=com.yousoft.math_treasures`),
  added on 2026-11-30 at the owner's request and labelled on `download.html`
  as working once the app is published. It is the only store URL the checker
  accepts.
- The privacy, terms and data-deletion pages must keep describing what the
  shipped app actually does. As of 2026-11-30 (app 0.1.0, schema v2): no
  INTERNET permission, no account, no ads, no analytics or third-party SDK
  sending data; everything in one on-device SQLite file (optional nickname,
  hat/bag/outfit, attempts, mission progress, mastery, coin ledger and coin
  shop purchases, device settings, parent PIN as salt + SHA-256); weekly
  report computed on the device; export as copyable text; "delete all" in
  parent area → privacy and data; Android system backup is not disabled
  (`allowBackup` left at its default). Update the pages **before** real-money
  purchases, subscriptions, sync or PIN recovery change any of this.
- No testimonials, ratings, user counts, awards or endorsements unless they
  are real and documented.

## Placeholders to resolve before publication

Every placeholder is rendered visibly on the page, in square brackets, inside
an element with a `data-placeholder` attribute. List them with
`python tools/check_site.py`.

Blocking: none left. Postal address was dropped (contact is by email only),
and the governing-law, liability and deletion wording follow the owner's
existing Doukkany site. The in-app deletion path written on
`data-deletion.html` (parent area → privacy and data → delete all data) must
be kept identical to the app.

Pending the app release (allowed on a pre-launch site, must be replaced with
real content when it exists):

| Key | Meaning | Pages |
|---|---|---|
| `gameplay-video` | Real gameplay video, self-hosted | features |

Resolved on 2026-11-30: `store-link` (Google Play page), `min-android-version`
(Android 7.0 or later, minSdk 24), `price` (free), and the system-backup
paragraph of the data-deletion page (the app does not opt out of Android
backup).

`home.png` (used on index, features and download) was recaptured on
2026-11-30 from the 0.1.0 (2) release build on an Android 15 emulator; it
shows the adventure-map home screen without the old «نسخة تطوير» banner.

## Rights

© 2026 Math Treasures (كنوز الرياضيات). All rights reserved. No licence is
granted to copy, modify or redistribute the content, text, illustrations or
code of this site.
