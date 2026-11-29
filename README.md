# Math Treasures — كنوز الرياضيات (website)

Static Arabic (RTL) website for parents about **Math Treasures**, an
offline-first maths adventure game for Algerian Grade 5 primary pupils.
It presents the product honestly, summarises the curriculum scope, and hosts
the support, privacy, terms and data-deletion pages.

> **Status: NOT published.** The app is in development and is not released.
> GitHub Pages is **not enabled** for this repository, and the deployment
> workflow is manual-only until the owner authorizes publication.

## What is in this repository

| Path | Purpose |
|---|---|
| `index.html`, `features.html`, `curriculum.html`, `download.html`, `faq.html`, `support.html` | Public pages (indexable once published) |
| `privacy.html`, `terms.html`, `data-deletion.html` | Legal **drafts**: `noindex`, each with a visible draft banner |
| `404.html` | Not-found page (`noindex`) |
| `assets/css/site.css` | The only stylesheet (system font stack, no web fonts) |
| `assets/js/site.js` | Mobile navigation toggle only; the site works without JavaScript |
| `assets/img/*.svg`, `favicon.svg` | Original geometric decorations (no faces, no text, no copied artwork) |
| `sitemap.xml`, `robots.txt`, `.nojekyll` | Metadata for the expected Pages URL |
| `tools/check_site.py` | Static checker (Python standard library only) |
| `.github/workflows/ci.yml` | Runs the checker; manual only (`workflow_dispatch`), never on push or pull request |
| `.github/workflows/pages.yml` | Manual-only GitHub Pages deployment |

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
(`https://dzstoredzd.github.io/math-treasures-site/`).

## Checks

```sh
python tools/check_site.py            # must exit 0 before every commit
python tools/check_site.py --release  # additionally fails while blocking placeholders remain
```

The checker fails on, among other things: a missing `lang="ar"`/`dir="rtl"`,
title, meta description, viewport or single `<h1>`; broken or non-relative
internal links; any external script, style, font, image, iframe or form;
external `<a>` links outside the allow-list (currently empty); a legal draft
without `noindex` or without its banner; forbidden content (store links,
currency amounts, claims of ministry approval or legal compliance,
testimonials, ratings, trackers); bracketed placeholder text that is not
marked with `data-placeholder`; sitemap entries that do not match the pages;
text baked into SVG files; text colour pairs below WCAG AA; and any automatic
trigger on the deployment workflow. It prints the list of remaining
placeholders on every run.

The checker cannot judge pictures. Every new illustration must be reviewed by
a person against the art rule: no visible facial features on any human,
animal or object, no characters with faces, no real banknotes, no text inside
images, original work only.

## Deployment and the authorization gate

Nothing is deployed automatically. Publication requires, in this order:

1. **Owner authorization.** Do not enable Pages or run the deployment
   workflow without it.
2. Every blocking placeholder resolved (see below), so that
   `python tools/check_site.py --release` exits 0.
3. Legal review of `privacy.html`, `terms.html` and `data-deletion.html`.
   Until it is done these pages keep their draft banner and `noindex`.
   Removing either means editing `DRAFT_PAGES` / `NOINDEX_PAGES` in the
   checker deliberately, in the same change.
4. Pages enabled by the owner: *Settings → Pages → Source: GitHub Actions*.
5. The **Deploy to GitHub Pages (manual)** workflow started by hand from the
   Actions tab, typing `PUBLISH` in the confirmation field. It re-runs the
   checker in release mode and publishes only the site files (`*.html`,
   `assets/`, `favicon.svg`, `robots.txt`, `sitemap.xml`).

`pages.yml` must stay `workflow_dispatch`-only until the owner decides
otherwise; the checker enforces this.

Notes for the day the site goes live:

- Canonical URLs, `og:url`, `sitemap.xml` and `robots.txt` assume
  `https://dzstoredzd.github.io/math-treasures-site/`. If the address changes
  (custom domain), update `BASE_URL` in `tools/check_site.py` and those files
  together.
- `robots.txt` is only honoured at the root of a host. On a project site
  under a sub-path, crawlers ignore it; the `noindex` meta tags are what
  keeps the drafts out of search results.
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
  content follows, as a provisional baseline, the Ministry of National
  Education's 2022–2023 annual plan for Grade 5 mathematics; it is a draft
  pending review by a teacher and verification against the current school
  year's textbook; the project is independent and not endorsed by the
  ministry. Change the site only after the status changes in the app.
- The first playable version covers three missions and six skills. Do not
  describe planned content as available.
- Screenshots and videos must be real captures from the app, without faces
  or children's data. Until they exist, the labelled placeholder blocks stay.
- No price is published until the owner confirms it. No store link is added
  before the app is actually released.
- The app links to the published privacy policy only after legal review, and
  the privacy, terms and data-deletion pages must keep describing what the
  shipped app actually does (local nickname, on-device progress, parent
  export/delete, no account, no ads, no analytics in the child area). Update
  them **before** purchases, subscriptions or sync are added to the app.
- No testimonials, ratings, user counts, awards or endorsements unless they
  are real and documented.

## Placeholders to resolve before publication

Every placeholder is rendered visibly on the page, in square brackets, inside
an element with a `data-placeholder` attribute. List them with
`python tools/check_site.py`.

Blocking (the release check fails while they remain):

| Key | Meaning | Pages |
|---|---|---|
| `operator-name` | Identity of the party responsible for the app and site | privacy, terms |
| `support-email` | Support contact address | support, privacy, terms, data-deletion |
| `postal-address` | Postal address for correspondence | privacy |
| `effective-date` | Effective date of each legal text | privacy, terms, data-deletion |
| `governing-law` | Applicable law and jurisdiction (after legal review) | terms |
| `liability-clause` | Limitation-of-liability clause (after legal review) | terms |
| `deletion-path` | Exact steps inside the app's parent area | data-deletion |

Pending the app release (allowed on a pre-launch site, must be replaced with
real content when it exists):

| Key | Meaning | Pages |
|---|---|---|
| `screenshots` | Real screenshots from the app | index, features, download |
| `gameplay-video` | Real gameplay video, self-hosted | features |
| `store-link` | Store listing link | download |
| `min-android-version` | Minimum supported Android version | download, faq |
| `price` | Price of the full content | download |

Also open before publication: the data-deletion draft states that the effect
of the device's system backup on app data has not been verified yet; confirm
the app's behaviour and update that paragraph.

## Rights

© 2026 Math Treasures (كنوز الرياضيات). All rights reserved. No licence is
granted to copy, modify or redistribute the content, text, illustrations or
code of this site.
