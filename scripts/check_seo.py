#!/usr/bin/env python3
"""Validate generated SEO metadata, indexing directives and static asset budgets."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET
import json
import sys
from check_site import resolve

ORIGIN = "https://hanqpark.github.io"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.canonical = []
        self.schema = []
        self.capture = None
        self.buffer = ""
        self.title = ""
        self.scripts = []
        self.lang = ""
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang", "")
        if tag == "meta":
            key = attrs.get("name") or attrs.get("property")
            if key:
                self.meta.setdefault(key, []).append(attrs.get("content", ""))
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href", ""))
        if tag == "title":
            self.capture, self.buffer = "title", ""
        if tag == "script":
            self.scripts.append(attrs.get("src", ""))
            if attrs.get("type") == "application/ld+json":
                self.capture, self.buffer = "script", ""
    def handle_data(self, data):
        if self.capture:
            self.buffer += data
    def handle_endtag(self, tag):
        if tag == self.capture:
            if tag == "title":
                self.title = self.buffer.strip()
            else:
                self.schema.append(json.loads(self.buffer))
            self.capture = None

def main():
    root = Path(sys.argv[1]).resolve()
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)
    def local(url):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != urlsplit(ORIGIN).netloc:
            return None
        return resolve(root, parsed.path)
    posts = json.loads((root / "search-index.json").read_text(encoding="utf-8"))
    post_paths = {resolve(root, urlsplit(p["url"]).path) for p in posts}
    require(None not in post_paths, "Search index references missing article")
    sitemap = ET.parse(root / "sitemap.xml")
    urls = [x.text for x in sitemap.findall(".//s:loc", NS)]
    require(bool(urls), "Empty sitemap")
    require(len(urls) == len(set(urls)), "Duplicate sitemap URLs")
    sitemap_paths = {local(url) for url in urls}
    require(None not in sitemap_paths, "Sitemap contains missing or off-origin targets")
    require(post_paths <= sitemap_paths, "Searchable articles missing from sitemap")
    for path in ("/", "/about/", "/projects/", "/categories/", "/tags/"):
        require(resolve(root, path) in sitemap_paths, f"Missing sitemap entry {path}")
    for path in ("/search/", "/404.html", "/search-index.json", "/robots.txt"):
        require(resolve(root, path) not in sitemap_paths, f"Excluded sitemap entry {path}")
    for filename, prefix in (("google8a97825fdbe4bbc7.html", "google-site-verification: "), ("naver54f530989d6c2f164cea027aeb077ff4.html", "naver-site-verification: ")):
        verification = root / filename
        require(verification.is_file(), f"Missing existing verification file: {filename}")
        if verification.is_file():
            require(verification.read_text().strip() == prefix + filename, f"Verification content changed: {filename}")
            require(verification.resolve() not in sitemap_paths, f"Verification file in sitemap: {filename}")
    robots = (root / "robots.txt").read_text()
    require("Sitemap: " + ORIGIN + "/sitemap.xml" in robots, "Missing robots sitemap directive")
    checked = 0
    for page in sorted(root.rglob("*.html")):
        parser = Metadata()
        try:
            parser.feed(page.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError) as error:
            errors.append(f"{page.relative_to(root)}: {error}")
            continue
        if not parser.canonical and page.resolve() not in sitemap_paths:
            continue  # Non-site HTML assets.
        name = str(page.relative_to(root))
        checked += 1
        require(bool(parser.title), f"{name}: missing title")
        require(len(parser.canonical) == 1, f"{name}: expected one canonical")
        canonical = parser.canonical[0] if parser.canonical else ""
        require(local(canonical) == page.resolve(), f"{name}: canonical does not resolve to itself: {canonical}")
        for key in ("description", "og:title", "og:description", "og:url", "og:image", "twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            require(len(parser.meta.get(key, [])) == 1 and bool(parser.meta.get(key, [""])[0]), f"{name}: missing/duplicate {key}")
        require(parser.meta.get("og:url") == [canonical], f"{name}: og:url differs from canonical")
        image = parser.meta.get("og:image", [""])[0]
        require(local(image) is not None, f"{name}: invalid default share image")
        require(len(parser.schema) == 1, f"{name}: missing/duplicate JSON-LD")
        if parser.schema:
            schema = parser.schema[0]
            require(schema.get("url") == canonical, f"{name}: JSON-LD URL mismatch")
            if page.resolve() in post_paths:
                require(schema.get("@type") == "TechArticle" and bool(schema.get("datePublished")) and bool(schema.get("headline")), f"{name}: incomplete article schema")
            if name == "about/index.html":
                require(schema.get("@type") == "ProfilePage" and parser.lang == "en", "About schema/language mismatch")
        if name in ("search/index.html", "404.html"):
            require(any("noindex" in x for x in parser.meta.get("robots", [])), f"{name}: missing noindex")
        else:
            require(not any("noindex" in x for x in parser.meta.get("robots", [])), f"{name}: unexpected noindex")
        require(not any(any(host in src for host in ("googletagmanager.com", "google-analytics.com", "cloudflareinsights.com", "googlesyndication.com", "polyfill.io")) for src in parser.scripts), f"{name}: unexpected tracking or obsolete script")
    budgets = {"assets/css/main.css": 500_000, "assets/css/modern.css": 30_000, "assets/css/writing.css": 20_000, "assets/css/portfolio.css": 20_000, "assets/js/main.min.js": 300_000, "assets/js/theme.js": 10_000, "assets/js/article-tools.js": 25_000, "assets/js/search.js": 25_000, "search-index.json": 2_000_000}
    for path, limit in budgets.items():
        asset = root / path
        require(asset.is_file(), f"Missing budgeted asset {path}")
        if asset.is_file():
            size = asset.stat().st_size
            print(f"Budget {path}: {size:,} / {limit:,} bytes")
            require(size <= limit, f"Asset budget exceeded: {path}")
    print(f"Checked {checked} HTML pages, {len(urls)} sitemap URLs, {len(posts)} searchable articles")
    for error in errors:
        print(error)
    if errors:
        raise SystemExit(1)
    print("PASS: SEO metadata, sitemap coverage, privacy defaults and asset budgets")

if __name__ == "__main__":
    main()
