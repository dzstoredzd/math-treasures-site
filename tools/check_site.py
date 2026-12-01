#!/usr/bin/env python3
"""Static checks for the Math Treasures public site.

Python standard library only. Exits non-zero when any check fails.

    python tools/check_site.py            # all checks, lists remaining placeholders
    python tools/check_site.py --release  # also fails while blocking placeholders remain

What is checked (see README.md for the reasons):
  * every page: lang="ar", dir="rtl", <title>, meta description, viewport,
    exactly one <h1>, heading order, landmarks, skip link, shared nav/footer
  * links and assets: relative, existing targets, existing #fragments
  * nothing external: no remote scripts, styles, fonts, images, iframes,
    forms; external <a> links only to EXTERNAL_LINK_ALLOWLIST (support email)
    and EXTERNAL_LINK_EXACT (the app's Google Play page)
  * no page carries the legal-draft banner unless listed in DRAFT_PAGES
  * forbidden phrases and patterns (store links, prices, official-status or
    compliance claims, testimonials, trackers)
  * every placeholder is marked with data-placeholder; the remaining ones
    are printed
  * sitemap.xml and robots.txt are consistent with the pages
  * SVG files contain no text, scripts or external references
  * the only binary files are real app screenshots: PNG files in
    assets/img/shots/, each one small and used by a page
  * text colour pairs from the stylesheet meet WCAG AA (4.5:1)
  * the Pages workflow is triggered only by push or workflow_dispatch
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# Expected public base URL once publication is authorized (GitHub Pages
# project site). Canonical links, og:url, sitemap and robots.txt use it.
BASE_URL = "https://yousoft.site/math-treasures-site/"

REQUIRED_PAGES = [
    "index.html",
    "features.html",
    "curriculum.html",
    "download.html",
    "faq.html",
    "support.html",
    "privacy.html",
    "terms.html",
    "data-deletion.html",
    "404.html",
]
# Legal drafts: must be noindex and show the draft banner. Empty since
# 2026-11-30: the owner published privacy, terms and data deletion as the
# current policy (indexable, listed in the sitemap).
DRAFT_PAGES: list[str] = []
# Pages that must never be indexed or listed in the sitemap.
NOINDEX_PAGES = DRAFT_PAGES + ["404.html"]
# The only binary files of the site: real, unedited captures of the app.
# Anything else in the published tree must be a text format.
SCREENSHOT_DIR = "assets/img/shots/"
SCREENSHOT_MAX_BYTES = 200 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Pages of the primary navigation: each must mark itself with aria-current.
NAV_PAGES = ["index.html", "features.html", "curriculum.html", "download.html", "faq.html", "support.html"]

REQUIRED_FILES = [
    "favicon.svg",
    "robots.txt",
    "sitemap.xml",
    ".nojekyll",
    "assets/css/site.css",
    "assets/js/site.js",
    ".github/workflows/pages.yml",
    ".github/workflows/ci.yml",
    "README.md",
]

DRAFT_BANNER_TEXT = "مسودة غير نهائية — لم تراجع قانونياً بعد"
FOOTER_REQUIRED_TEXT = ["الإصدار الأول قيد مراجعة Google Play", "مشروع مستقل غير تابع لوزارة التربية الوطنية"]

# External <a href> targets that are allowed. Add an entry only after the
# owner has approved the link.
# Prefixes: the support address supplied by the owner.
EXTERNAL_LINK_ALLOWLIST: list[str] = ["mailto:younes.mimene@gmail.com"]
# Exact URLs: the app's Google Play page (owner decision, 2026-11-30). It is
# the only store URL allowed anywhere in the site; every other store link
# is still caught by FORBIDDEN_RAW.
STORE_URL = "https://play.google.com/store/apps/details?id=com.yousoft.math_treasures"
EXTERNAL_LINK_EXACT: list[str] = [STORE_URL]

# Placeholders that must be resolved before the site may be published.
# The others describe things that honestly do not exist yet (the app is not
# released) and may stay visible on a pre-launch site.
BLOCKING_PLACEHOLDERS = {
    "operator-name",
    "support-email",
    "postal-address",
    "effective-date",
    "governing-law",
    "liability-clause",
    "deletion-path",
}
KNOWN_PLACEHOLDERS = BLOCKING_PLACEHOLDERS | {
    "store-link",
    "min-android-version",
    "price",
    "screenshots",
    "gameplay-video",
}

# --- Forbidden content -----------------------------------------------------
# Matched case-insensitively against the raw source of every site file.
FORBIDDEN_RAW = [
    "play.google.com",
    "apps.apple.com",
    "itunes.apple.com",
    "appgallery.huawei",
    "market://",
    "google-analytics",
    "googletagmanager",
    "gtag(",
    "fbq(",
    "facebook.net",
    "connect.facebook",
    "hotjar",
    "clarity.ms",
    "doubleclick",
    "fonts.googleapis",
    "fonts.gstatic",
    "cdn.jsdelivr",
    "cdnjs.",
    "unpkg.com",
    "tel:",
    "wa.me/",
]
# Matched against JavaScript files only.
FORBIDDEN_JS = [
    r"https?://",
    r"\bfetch\s*\(",
    r"XMLHttpRequest",
    r"sendBeacon",
    r"document\.cookie",
    r"localStorage",
    r"sessionStorage",
    r"indexedDB",
    r"\bimport\s*\(",
    r"\beval\s*\(",
    r"WebSocket",
]
# Matched against the visible text of each page (whitespace collapsed,
# Arabic diacritics removed). Each entry: (regex, reason).
DIGIT = "[0-9٠-٩]"
FORBIDDEN_TEXT = [
    (DIGIT + r"[0-9٠-٩\s.,]*\s*(?:دج|د\.ج|دينار|دنانير|DZD|DA\b|€|\$|دولار|يورو|أورو)", "price or currency amount"),
    (r"(?:دج|DZD|€|\$)\s*" + DIGIT, "price or currency amount"),
    (r"معتمد(?:ة)? من (?:ال)?وزارة", "claims ministry approval"),
    (r"(?:مصادق|مصدق) علي(?:ه|ها) من", "claims official approval"),
    (r"بموافقة (?:ال)?وزارة", "claims ministry approval"),
    (r"(?:ال)?تطبيق (?:ال)?رسمي", "claims official status"),
    (r"برنامج رسمي معتمد", "claims official status"),
    (r"مطابق(?:ة)? (?:تماما )?ل(?:ل)?(?:كتاب|منهاج|منهج|برنامج)", "claims textbook/curriculum alignment"),
    (r"تغطية\s*(?:كاملة\s*)?100|100\s*[%٪]", "claims full coverage"),
    (r"(?<!لا )(?<!ولا )نضمن", "guarantee claim"),
    (r"(?:نتائج|نتيجة|تحسن|نجاح) مضمون", "guarantee claim"),
    (r"ضمان (?:النجاح|التفوق|تحسن)", "guarantee claim"),
    (r"18[-–‑]07|COPPA|GDPR", "legal compliance reference"),
    (r"(?:متوافق|مطابق|ممتثل)(?:ة)? (?:مع|ل)(?:ل)?(?:قانون|تشريع)", "legal compliance claim"),
    (r"(?:حمل|نزل|ثبت)(?:ه)? الآن", "download call to action for an unreleased app"),
    (r"(?:متوفر|متاح) الآن (?:على|في)", "claims the app is available"),
    (r"احصل علي(?:ه|ها) (?:من|على)", "download call to action for an unreleased app"),
    (r"آراء (?:الأولياء|المستخدمين|العملاء)|شهادات (?:الأولياء|المستخدمين)|قالوا عنا", "testimonial section"),
    (r"[★☆⭐]", "star rating"),
    (DIGIT + r"(?:[.,]" + DIGIT + r")?\s*/\s*5\b", "rating"),
    (r"أكثر من " + DIGIT + r"[0-9٠-٩\s.,]*(?:تلميذ|مستخدم|تحميل|تنزيل|ولي|عائلة|أسرة|طفل|مدرسة)", "user-count claim"),
    (r"الأول(?:ى)? في الجزائر|رقم\s*1\b|الأفضل في", "superlative claim"),
    (r"حائز(?:ة)? على|جائزة", "award claim"),
    (r"ينصح به (?:ال)?(?:أساتذة|معلمون|معلمين)|بتوصية من (?:ال)?(?:أساتذة|معلمين)", "teacher endorsement claim"),
]

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
RESOURCE_ATTRS = {
    ("script", "src"),
    ("img", "src"),
    ("img", "srcset"),
    ("source", "src"),
    ("source", "srcset"),
    ("video", "src"),
    ("video", "poster"),
    ("audio", "src"),
    ("track", "src"),
    ("iframe", "src"),
    ("embed", "src"),
    ("object", "data"),
    ("use", "href"),
    ("use", "xlink:href"),
    ("image", "href"),
    ("image", "xlink:href"),
    ("input", "src"),
}
FORBIDDEN_TAGS = {"iframe", "form", "embed", "object", "frame", "frameset", "base"}
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")
ARABIC_DIACRITICS_RE = re.compile("[ً-ْٰـ]")
BRACKET_RE = re.compile(r"\[[^\[\]]{2,}\]")

errors: list[str] = []
notes: list[str] = []


def err(where: str, message: str) -> None:
    errors.append(f"{where}: {message}")


def read_text(path: str) -> str:
    with open(path, "rb") as handle:
        data = handle.read()
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    if data.startswith(b"\xef\xbb\xbf"):
        err(rel, "file starts with a UTF-8 BOM")
        data = data[3:]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        err(rel, f"not valid UTF-8 ({exc})")
        return data.decode("utf-8", errors="replace")


def normalise(text: str) -> str:
    text = ARABIC_DIACRITICS_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


class Page(HTMLParser):
    """Collects everything the checks need from one HTML document."""

    def __init__(self, name: str) -> None:
        super().__init__(convert_charrefs=True)
        self.name = name
        self.stack: list[tuple[str, dict[str, str]]] = []
        self.html_attrs: dict[str, str] | None = None
        self.title = ""
        self.metas: list[dict[str, str]] = []
        self.headings: list[int] = []
        self.ids: list[str] = []
        self.refs: list[tuple[str, str, str, dict[str, str]]] = []  # tag, attr, value, attrs
        self.text_parts: list[str] = []
        self.footer_text: list[str] = []
        self.banner_text: list[str] = []
        self.placeholders: list[list[str]] = []  # [key, text]
        self.open_placeholders: list[list[str]] = []
        self.tags_seen: set[str] = set()
        self.nav_links: list[tuple[str, str]] = []
        self.current_links: list[str] = []
        self.nav_current: list[str] = []
        self.inline_script = False
        self.style_blocks: list[str] = []
        self.style_attrs: list[str] = []
        self.event_attrs: list[str] = []
        self.img_missing_alt = 0
        self.svg_unlabelled = 0
        self.svg_text = 0
        self.first_link: tuple[str, str] | None = None
        self.unmarked_brackets: list[str] = []
        self.ph_class_without_key = 0
        self._nav_link_text: list[str] | None = None
        self._nav_link_href = ""

    # -- helpers
    def _inside(self, tag: str, **attr_equals: str) -> bool:
        for name, attrs in self.stack:
            if name == tag and all(attrs.get(k) == v for k, v in attr_equals.items()):
                return True
        return False

    def _inside_class(self, cls: str) -> bool:
        return any(cls in attrs.get("class", "").split() for _, attrs in self.stack)

    # -- parser callbacks
    def handle_starttag(self, tag: str, attr_list) -> None:
        attrs = {k: (v if v is not None else "") for k, v in attr_list}
        self.tags_seen.add(tag)
        if tag == "html":
            self.html_attrs = attrs
        if tag == "meta":
            self.metas.append(attrs)
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if "style" in attrs:
            self.style_attrs.append(attrs["style"])
        for key in attrs:
            if key.startswith("on"):
                self.event_attrs.append(f"<{tag} {key}>")
        if tag == "a" and "href" in attrs:
            self.refs.append(("a", "href", attrs["href"], attrs))
            if self.first_link is None:
                self.first_link = (attrs["href"], attrs.get("class", ""))
            if attrs.get("aria-current") == "page":
                self.current_links.append(attrs["href"])
            if self._inside("nav", id="site-nav"):
                self._nav_link_text = []
                self._nav_link_href = attrs["href"]
                if attrs.get("aria-current") == "page":
                    self.nav_current.append(attrs["href"])
        if tag == "link" and "href" in attrs:
            self.refs.append(("link", "href", attrs["href"], attrs))
        for (rtag, rattr) in RESOURCE_ATTRS:
            if tag == rtag and rattr in attrs:
                self.refs.append((tag, rattr, attrs[rattr], attrs))
        if tag == "img" and "alt" not in attrs:
            self.img_missing_alt += 1
        if tag == "svg":
            hidden = attrs.get("aria-hidden") == "true"
            labelled = attrs.get("role") == "img" and (attrs.get("aria-label") or attrs.get("aria-labelledby"))
            if not hidden and not labelled:
                self.svg_unlabelled += 1
        if tag in ("text", "tspan", "textpath") and self._inside("svg"):
            self.svg_text += 1
        if "ph" in attrs.get("class", "").split() and "data-placeholder" not in attrs:
            self.ph_class_without_key += 1
        if "data-placeholder" in attrs:
            entry = [attrs["data-placeholder"], ""]
            self.placeholders.append(entry)
            if tag not in VOID_TAGS:
                self.open_placeholders.append(entry)
                attrs = dict(attrs, **{"__placeholder__": "1"})
        if tag == "script" and "src" not in attrs:
            self.inline_script = True
        if tag not in VOID_TAGS:
            self.stack.append((tag, attrs))

    def handle_startendtag(self, tag: str, attr_list) -> None:
        self.handle_starttag(tag, attr_list)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        if tag == "a" and self._nav_link_text is not None:
            self.nav_links.append((self._nav_link_href, normalise("".join(self._nav_link_text))))
            self._nav_link_text = None
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                for _, attrs in self.stack[index:]:
                    if attrs.get("__placeholder__") and self.open_placeholders:
                        self.open_placeholders.pop()
                del self.stack[index:]
                return
        err(self.name, f"unexpected closing tag </{tag}>")

    def handle_data(self, data: str) -> None:
        if not self.stack:
            return
        top = self.stack[-1][0]
        if top == "title":
            self.title += data
            return
        if top == "style":
            self.style_blocks.append(data)
            return
        if top == "script":
            if data.strip():
                self.inline_script = True
            return
        self.text_parts.append(data)
        if self._nav_link_text is not None:
            self._nav_link_text.append(data)
        if self._inside("footer"):
            self.footer_text.append(data)
        if self._inside_class("draft-banner"):
            self.banner_text.append(data)
        for entry in self.open_placeholders:
            entry[1] += data
        if not self.open_placeholders:
            for match in BRACKET_RE.findall(data):
                self.unmarked_brackets.append(match)

    def text(self) -> str:
        return normalise(" ".join(self.text_parts))


def meta_content(page: Page, **match: str) -> list[str]:
    out = []
    for meta in page.metas:
        if all(meta.get(k, "").lower() == v.lower() for k, v in match.items()):
            out.append(meta.get("content", ""))
    return out


def expected_url(name: str) -> str:
    return BASE_URL if name == "index.html" else BASE_URL + name


def is_external(value: str) -> bool:
    return bool(SCHEME_RE.match(value)) or value.startswith("//")


def resolve_relative(base_dir: str, value: str) -> tuple[str, str]:
    """Return (absolute file path, fragment) for a relative reference."""
    parts = urlsplit(value)
    target = os.path.normpath(os.path.join(base_dir, unquote(parts.path))) if parts.path else ""
    return target, parts.fragment


def check_reference(page_name: str, pages: dict[str, Page], tag: str, attr: str, value: str, attrs: dict[str, str]) -> None:
    where = page_name
    value = value.strip()
    label = f'<{tag} {attr}="{value}">'
    if not value:
        err(where, f"empty {attr} on <{tag}>")
        return

    # canonical is the one absolute URL every indexable page carries
    if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
        if value != expected_url(page_name):
            err(where, f"canonical is {value!r}, expected {expected_url(page_name)!r}")
        return

    if attr == "srcset":
        for candidate in value.split(","):
            url = candidate.strip().split(" ")[0]
            if url:
                check_reference(page_name, pages, tag, "src", url, attrs)
        return

    if is_external(value):
        if tag == "a":
            if value not in EXTERNAL_LINK_EXACT and not any(
                value.startswith(prefix) for prefix in EXTERNAL_LINK_ALLOWLIST
            ):
                err(where, f"external link not in the allow-list: {label}")
        else:
            err(where, f"external resource is not allowed: {label}")
        return

    if value.startswith("/"):
        err(where, f"reference must be relative (site is served from a sub-path): {label}")
        return

    if value.startswith("#"):
        fragment = value[1:]
        if fragment and fragment not in pages[page_name].ids:
            err(where, f"fragment target does not exist: {label}")
        return

    target, fragment = resolve_relative(ROOT, value)
    rel_target = os.path.relpath(target, ROOT).replace(os.sep, "/")
    if rel_target.startswith(".."):
        err(where, f"reference leaves the site root: {label}")
        return
    if not os.path.isfile(target):
        err(where, f"target file does not exist: {label}")
        return
    if fragment and rel_target in pages and fragment not in pages[rel_target].ids:
        err(where, f"fragment #{fragment} does not exist in {rel_target}: {label}")


def check_pages() -> tuple[dict[str, Page], dict[str, list[tuple[str, str]]]]:
    pages: dict[str, Page] = {}
    html_files = sorted(f for f in os.listdir(ROOT) if f.endswith(".html"))
    for required in REQUIRED_PAGES:
        if required not in html_files:
            err(required, "required page is missing")
    for name in html_files:
        source = read_text(os.path.join(ROOT, name))
        page = Page(name)
        page.feed(source)
        page.close()
        pages[name] = page
        if not source.lstrip().lower().startswith("<!doctype html>"):
            err(name, "missing <!doctype html>")
        if page.stack:
            err(name, "unclosed tags: " + ", ".join(tag for tag, _ in page.stack))

    titles: dict[str, str] = {}
    descriptions: dict[str, str] = {}
    placeholders: dict[str, list[tuple[str, str]]] = {}
    reference_nav: list[tuple[str, str]] | None = None

    for name, page in pages.items():
        # --- document basics
        html_attrs = page.html_attrs or {}
        if html_attrs.get("lang") != "ar":
            err(name, 'the <html> element must have lang="ar"')
        if html_attrs.get("dir") != "rtl":
            err(name, 'the <html> element must have dir="rtl"')
        if not any("charset" in meta for meta in page.metas):
            err(name, "missing <meta charset>")

        title = normalise(page.title)
        if not title:
            err(name, "missing or empty <title>")
        elif title in titles:
            err(name, f"<title> duplicates {titles[title]}")
        else:
            titles[title] = name

        desc = meta_content(page, name="description")
        if len(desc) != 1 or not desc[0].strip():
            err(name, "needs exactly one non-empty meta description")
        else:
            text = normalise(desc[0])
            if text in descriptions:
                err(name, f"meta description duplicates {descriptions[text]}")
            descriptions[text] = name
            if len(text) > 200:
                err(name, f"meta description is too long ({len(text)} characters)")

        viewport = meta_content(page, name="viewport")
        if not viewport or "width=device-width" not in viewport[0]:
            err(name, "missing viewport meta with width=device-width")

        h1_count = page.headings.count(1)
        if h1_count != 1:
            err(name, f"expected exactly one <h1>, found {h1_count}")
        previous = 0
        for level in page.headings:
            if previous and level > previous + 1:
                err(name, f"heading order skips a level (h{previous} followed by h{level})")
            previous = level

        duplicates = sorted({i for i in page.ids if page.ids.count(i) > 1})
        if duplicates:
            err(name, "duplicate id values: " + ", ".join(duplicates))

        # --- landmarks and shared chrome
        for landmark in ("header", "nav", "main", "footer"):
            if landmark not in page.tags_seen:
                err(name, f"missing <{landmark}> landmark")
        if page.first_link is None or page.first_link[0] != "#main" or "skip-link" not in page.first_link[1]:
            err(name, 'the first link must be the skip link (class "skip-link", href="#main")')
        if "main" not in page.ids:
            err(name, 'missing id="main" target for the skip link')
        footer = normalise(" ".join(page.footer_text))
        for required_text in FOOTER_REQUIRED_TEXT:
            if required_text not in footer:
                err(name, f"footer must contain: {required_text}")
        if reference_nav is None:
            reference_nav = page.nav_links
            if [href for href, _ in reference_nav] != NAV_PAGES:
                err(name, "primary navigation does not list the expected pages in order")
        elif page.nav_links != reference_nav:
            err(name, "primary navigation differs from the other pages")
        for href in page.current_links:
            if href != name:
                err(name, f'aria-current="page" is set on a link to {href}')
        expected_current = [name] if name in NAV_PAGES else []
        if page.nav_current != expected_current:
            err(name, 'exactly the active item of the primary navigation must carry aria-current="page" '
                      f"(found {page.nav_current}, expected {expected_current})")

        # --- accessibility basics
        if page.img_missing_alt:
            err(name, f"{page.img_missing_alt} <img> without an alt attribute")
        if page.svg_unlabelled:
            err(name, f'{page.svg_unlabelled} inline <svg> without aria-hidden="true" or role="img" + label')
        if page.svg_text:
            err(name, "inline SVG contains text elements (no text baked into illustrations)")

        # --- self-contained: nothing external, nothing that collects data
        for forbidden in sorted(FORBIDDEN_TAGS & page.tags_seen):
            err(name, f"<{forbidden}> elements are not allowed")
        if page.inline_script:
            err(name, "inline <script> is not allowed (use assets/js/site.js)")
        if page.event_attrs:
            err(name, "inline event handlers are not allowed: " + ", ".join(page.event_attrs))
        for css in page.style_blocks + page.style_attrs:
            if re.search(r"@import|url\(", css, re.I):
                err(name, "inline styles must not load resources")
        scripts = [value for tag, attr, value, _ in page.refs if tag == "script"]
        if scripts != ["assets/js/site.js"]:
            err(name, f"expected exactly one script (assets/js/site.js), found {scripts}")
        sheets = [v for tag, _, v, a in page.refs if tag == "link" and "stylesheet" in a.get("rel", "").lower()]
        if sheets != ["assets/css/site.css"]:
            err(name, f"expected exactly one stylesheet (assets/css/site.css), found {sheets}")
        for tag, attr, value, attrs in page.refs:
            check_reference(name, pages, tag, attr, value, attrs)

        # --- robots / canonical / Open Graph
        robots = " ".join(meta_content(page, name="robots")).lower()
        canonicals = [v for tag, _, v, a in page.refs if tag == "link" and "canonical" in a.get("rel", "").lower()]
        if name in NOINDEX_PAGES:
            if "noindex" not in robots:
                err(name, 'must carry <meta name="robots" content="noindex">')
            if canonicals:
                err(name, "noindex pages should not declare a canonical URL")
        else:
            if "noindex" in robots:
                err(name, "is marked noindex but is not listed in NOINDEX_PAGES")
            if canonicals != [expected_url(name)]:
                err(name, f"needs exactly one canonical link to {expected_url(name)}")
            for prop in ("og:title", "og:description", "og:type", "og:url"):
                if not any(c.strip() for c in meta_content(page, property=prop)):
                    err(name, f"missing Open Graph meta {prop}")
            for value in meta_content(page, property="og:url"):
                if value != expected_url(name):
                    err(name, f"og:url is {value!r}, expected {expected_url(name)!r}")
        for value in meta_content(page, property="og:image"):
            if not value.startswith(BASE_URL) or not os.path.isfile(os.path.join(ROOT, value[len(BASE_URL):])):
                err(name, f"og:image must point to an existing file under {BASE_URL}: {value}")

        # --- legal drafts
        banner = normalise(" ".join(page.banner_text))
        if name in DRAFT_PAGES:
            if normalise(DRAFT_BANNER_TEXT) not in banner:
                err(name, f"draft banner is missing or altered (expected: {DRAFT_BANNER_TEXT})")
        elif banner:
            err(name, "shows the draft banner but is not listed in DRAFT_PAGES")

        # --- forbidden phrases in visible text and metadata
        visible = page.text() + " " + normalise(page.title) + " " + " ".join(
            normalise(meta.get("content", "")) for meta in page.metas
        )
        for pattern, reason in FORBIDDEN_TEXT:
            for match in re.finditer(pattern, visible, re.I):
                start = max(0, match.start() - 25)
                err(name, f"forbidden content ({reason}): …{visible[start:match.end() + 25]}…")

        # --- placeholders
        if page.ph_class_without_key:
            err(name, f'{page.ph_class_without_key} element(s) with class "ph" but no data-placeholder')
        for bracket in page.unmarked_brackets:
            err(name, f"bracketed placeholder text outside a data-placeholder element: {bracket}")
        for key, text in page.placeholders:
            text = normalise(text)
            if not key:
                err(name, "empty data-placeholder attribute")
            elif key not in KNOWN_PLACEHOLDERS:
                err(name, f"unknown placeholder key {key!r} (add it to KNOWN_PLACEHOLDERS deliberately)")
            if not text:
                err(name, f"placeholder {key!r} has no visible text")
            placeholders.setdefault(key, []).append((name, text))

    return pages, placeholders


def site_files() -> list[str]:
    """Files that are served: pages, assets, and the root metadata files."""
    out = [os.path.join(ROOT, f) for f in sorted(os.listdir(ROOT)) if f.endswith(".html")]
    for extra in ("favicon.svg", "robots.txt", "sitemap.xml"):
        if os.path.isfile(os.path.join(ROOT, extra)):
            out.append(os.path.join(ROOT, extra))
    for folder, _, files in os.walk(os.path.join(ROOT, "assets")):
        for name in sorted(files):
            out.append(os.path.join(folder, name))
    return out


def check_raw_sources() -> None:
    allowed_ext = {".html", ".css", ".js", ".svg", ".xml", ".txt"}
    for path in site_files():
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        ext = os.path.splitext(path)[1].lower()
        if ext == ".png" and rel.startswith(SCREENSHOT_DIR):
            check_screenshot(rel, path)
            continue
        if ext not in allowed_ext:
            err(rel, f"unexpected file type in the published site ({ext or 'no extension'})")
            continue
        source = read_text(path)
        # The approved store URL is removed first, so that any other store
        # link (or a variant of this one) is still reported.
        lowered = re.sub(re.escape(STORE_URL.lower()) + r"(?![\w.&=%-])", "", source.lower())
        for needle in FORBIDDEN_RAW:
            if needle.lower() in lowered:
                err(rel, f"forbidden pattern in source: {needle}")
        if ext == ".js":
            for pattern in FORBIDDEN_JS:
                if re.search(pattern, source):
                    err(rel, f"JavaScript must stay offline and storage-free (matched {pattern})")
        if ext == ".css":
            check_css(rel, path, source)
        if ext == ".svg":
            check_svg(rel, source)


def check_screenshot(rel: str, path: str) -> None:
    with open(path, "rb") as handle:
        head = handle.read(len(PNG_SIGNATURE))
    if head != PNG_SIGNATURE:
        err(rel, "not a PNG file")
    size = os.path.getsize(path)
    if size > SCREENSHOT_MAX_BYTES:
        err(rel, f"screenshot is {size // 1024} KB, above the {SCREENSHOT_MAX_BYTES // 1024} KB limit")
    pages = [f for f in sorted(os.listdir(ROOT)) if f.endswith(".html")]
    if not any(f'src="{rel}"' in read_text(os.path.join(ROOT, page)) for page in pages):
        err(rel, "screenshot is not used by any page")


def check_css(rel: str, path: str, source: str) -> None:
    stripped = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    if re.search(r"@import", stripped, re.I):
        err(rel, "@import is not allowed")
    if re.search(r"@font-face", stripped, re.I):
        err(rel, "@font-face is not allowed (system font stack only)")
    for match in re.finditer(r"url\(\s*(['\"]?)(.*?)\1\s*\)", stripped):
        value = match.group(2).strip()
        if is_external(value) or value.startswith("/"):
            err(rel, f"url() must be a relative local file: {value}")
            continue
        target, _ = resolve_relative(os.path.dirname(path), value)
        if not os.path.isfile(target):
            err(rel, f"url() target does not exist: {value}")


def check_svg(rel: str, source: str) -> None:
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        err(rel, f"SVG is not well-formed XML ({exc})")
        return
    banned = {"text", "tspan", "textPath", "image", "script", "foreignObject", "a", "style"}
    for element in root.iter():
        tag = element.tag.split("}")[-1]
        if tag in banned:
            err(rel, f"<{tag}> is not allowed in illustrations (no baked text, scripts or embedded images)")
        for key, value in element.attrib.items():
            if key.split("}")[-1] == "href" and not value.startswith("#"):
                err(rel, f"SVG must not reference other resources: {value}")
            if "url(" in value and not re.search(r"url\(\s*#", value):
                err(rel, f"SVG must not reference other resources: {value}")


def check_sitemap(pages: dict[str, Page]) -> None:
    path = os.path.join(ROOT, "sitemap.xml")
    if not os.path.isfile(path):
        return
    try:
        root = ET.fromstring(read_text(path).encode("utf-8"))
    except ET.ParseError as exc:
        err("sitemap.xml", f"not well-formed XML ({exc})")
        return
    listed: list[str] = []
    for element in root.iter():
        if element.tag.split("}")[-1] != "loc":
            continue
        url = (element.text or "").strip()
        if not url.startswith(BASE_URL):
            err("sitemap.xml", f"entry is not under {BASE_URL}: {url}")
            continue
        rel = url[len(BASE_URL):] or "index.html"
        listed.append(rel)
        if not os.path.isfile(os.path.join(ROOT, rel)):
            err("sitemap.xml", f"entry does not map to an existing file: {url}")
        if rel in NOINDEX_PAGES:
            err("sitemap.xml", f"draft/noindex page must not be listed: {url}")
        if url.endswith("index.html"):
            err("sitemap.xml", f"list the home page as {BASE_URL}, not {url}")
    for name in pages:
        if name not in NOINDEX_PAGES and name not in listed:
            err("sitemap.xml", f"indexable page is not listed: {name}")
    if len(listed) != len(set(listed)):
        err("sitemap.xml", "duplicate entries")

    robots_path = os.path.join(ROOT, "robots.txt")
    if os.path.isfile(robots_path):
        robots = read_text(robots_path)
        if f"Sitemap: {BASE_URL}sitemap.xml" not in robots:
            err("robots.txt", f"must reference {BASE_URL}sitemap.xml")


def luminance(hex_colour: str) -> float:
    value = hex_colour.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (text colour, background) pairs the stylesheet relies on for text.
TEXT_PAIRS = [
    ("--night", "--paper"),
    ("--night", "--paper-deep"),
    ("--night", "--card"),
    ("--night", "--sand-light"),
    ("--night", "--gold"),
    ("--night", "--placeholder-bg"),
    ("--turquoise-deep", "--paper"),
    ("--turquoise-deep", "--paper-deep"),
    ("--turquoise-deep", "--card"),
    ("--turquoise-deep", "--sand-light"),
    ("--clay-deep", "--paper"),
    ("--clay-deep", "--paper-deep"),
    ("--clay-deep", "--card"),
    ("--clay-deep", "--sand-light"),
    ("--paper", "--night"),
    ("--paper", "--night-deep"),
    ("--paper", "--turquoise-deep"),
    ("--gold", "--night"),
    ("--gold", "--night-deep"),
    ("--sand", "--night"),
    ("--sand", "--night-deep"),
]
# Decorative-only colours: must never be set as a text colour, because they
# fail AA on the light backgrounds used across the site.
DECORATIVE_ONLY = ["--clay", "--turquoise"]
# Text colours that are only legible on dark backgrounds: every rule that
# uses one of them must be scoped to a dark surface.
LIGHT_TEXT = ["--gold", "--sand", "--paper"]
DARK_SCOPES = (
    ".section--night", ".site-footer", ".footer-", ".status-strip", ".skip-link", ".btn", ".chip--now",
    ".route li::before",
)


def check_colours() -> None:
    path = os.path.join(ROOT, "assets", "css", "site.css")
    if not os.path.isfile(path):
        return
    css = re.sub(r"/\*.*?\*/", "", read_text(path), flags=re.S)
    variables = {m.group(1): m.group(2) for m in re.finditer(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;", css)}
    worst = None
    for fg, bg in TEXT_PAIRS:
        if fg not in variables or bg not in variables:
            err("assets/css/site.css", f"colour variable missing for contrast check: {fg} / {bg}")
            continue
        ratio = contrast(variables[fg], variables[bg])
        if worst is None or ratio < worst[0]:
            worst = (ratio, fg, bg)
        if ratio < 4.5:
            err("assets/css/site.css", f"contrast {ratio:.2f}:1 is below 4.5:1 for {fg} on {bg}")
    if worst:
        notes.append(f"contrast: {len(TEXT_PAIRS)} text pairs checked, lowest {worst[0]:.2f}:1 ({worst[1]} on {worst[2]})")

    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        selector = normalise(match.group(1))
        body = match.group(2)
        for colour in re.findall(r"(?<![-\w])color\s*:\s*var\((--[a-z0-9-]+)\)", body):
            if colour in DECORATIVE_ONLY:
                err("assets/css/site.css", f"{colour} is decorative only and must not be a text colour ({selector})")
            if colour in LIGHT_TEXT and not any(scope in selector for scope in DARK_SCOPES):
                err("assets/css/site.css", f"{colour} as text colour outside a dark surface ({selector})")


def check_workflows() -> None:
    path = os.path.join(ROOT, ".github", "workflows", "pages.yml")
    if not os.path.isfile(path):
        return
    lines = read_text(path).splitlines()
    triggers: list[str] = []
    in_on = False
    for line in lines:
        if re.match(r"^(on|'on'|\"on\")\s*:", line):
            in_on = True
            inline = line.split(":", 1)[1].split("#")[0].strip()
            if inline:
                triggers += [t.strip() for t in inline.strip("[]").split(",") if t.strip()]
            continue
        if in_on:
            if re.match(r"^\S", line) and not line.startswith("#"):
                in_on = False
                continue
            found = re.match(r"^  ([A-Za-z_]+)\s*:", line)
            if found:
                triggers.append(found.group(1))
    allowed = {"push", "workflow_dispatch"}
    if not triggers or not set(triggers) <= allowed:
        err(".github/workflows/pages.yml",
            f"deployment may be triggered only by push (to main) or workflow_dispatch (found: {triggers})")
    text = "\n".join(lines)
    for action in ("actions/configure-pages@", "actions/upload-pages-artifact@", "actions/deploy-pages@"):
        if action not in text:
            err(".github/workflows/pages.yml", f"expected the official action {action.rstrip('@')}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--release", action="store_true",
                        help="also fail while blocking placeholders remain (used by the deployment workflow)")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

    for required in REQUIRED_FILES:
        if not os.path.isfile(os.path.join(ROOT, required)):
            err(required, "required file is missing")
    readme = os.path.join(ROOT, "README.md")
    if os.path.isfile(readme):
        read_text(readme)  # BOM / encoding check

    pages, placeholders = check_pages()
    check_raw_sources()
    check_sitemap(pages)
    check_colours()
    check_workflows()

    print(f"Checked {len(pages)} pages and {len(site_files())} published files in {ROOT}")
    for note in notes:
        print("  " + note)

    print()
    if placeholders:
        total = sum(len(v) for v in placeholders.values())
        print(f"Remaining placeholders: {len(placeholders)} keys, {total} occurrences")
        for key in sorted(placeholders, key=lambda k: (k not in BLOCKING_PLACEHOLDERS, k)):
            kind = "BLOCKS PUBLICATION" if key in BLOCKING_PLACEHOLDERS else "pending app release"
            where = ", ".join(sorted({name for name, _ in placeholders[key]}))
            print(f"  - {key} [{kind}] in {where}")
            print(f"      {placeholders[key][0][1]}")
    else:
        print("Remaining placeholders: none")

    blocking = sorted(set(placeholders) & BLOCKING_PLACEHOLDERS)
    if args.release and blocking:
        err("release", "blocking placeholders must be resolved before publication: " + ", ".join(blocking))

    print()
    if errors:
        print(f"FAILED: {len(errors)} problem(s)")
        for message in errors:
            print("  ✗ " + message)
        return 1
    print("OK: all checks passed" + (" (release mode)" if args.release else ""))
    if blocking and not args.release:
        print(f"Note: {len(blocking)} blocking placeholder key(s) remain; `--release` would fail.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
