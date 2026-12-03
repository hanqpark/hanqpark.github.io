#!/usr/bin/env python3
"""Check rendered Jekyll pages for missing same-site pages and assets."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        for attr in ("href", "src", "poster"):
            if attrs.get(attr):
                self.links.append((self.getpos()[0], attrs[attr]))

def resolve(root, path):
    relative = unquote(path).lstrip("/")
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root):
        return None
    if candidate.is_file():
        return candidate
    for alternative in (candidate / "index.html", candidate.with_suffix(".html") if candidate.name and not candidate.suffix else candidate):
        if alternative.is_file():
            return alternative
    return None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--origin", default="https://hanqpark.github.io")
    args = parser.parse_args()
    root = args.directory.resolve()
    origin = urlsplit(args.origin)
    if not root.is_dir():
        parser.error(f"Missing build directory: {root}")
    errors = []
    pages = {}
    for page in sorted(root.rglob("*.html")):
        parsed = Links()
        parsed.feed(page.read_text(encoding="utf-8"))
        pages[page.resolve()] = parsed
    for required in ("/", "/categories/", "/tags/", "/feed.xml", "/sitemap.xml", "/assets/css/main.css", "/assets/css/modern.css", "/assets/js/theme.js", "/assets/js/main.min.js", "/categories/fep", "/search/", "/search-index.json", "/assets/js/search.js", "/assets/js/article-tools.js", "/assets/js/mermaid-render.js", "/assets/css/writing.css", "/about/", "/projects/", "/assets/css/portfolio.css", "/robots.txt"):
        if resolve(root, required) is None:
            errors.append(f"Missing required output: {required}")
    checked = 0
    for page, parsed in pages.items():
        name = page.relative_to(root).as_posix()
        public_path = "/" + name
        if public_path.endswith("/index.html"):
            public_path = public_path[:-len("index.html")]
        for line, value in parsed.links:
            if not value.strip() or value.startswith("#"):
                continue
            url = urlsplit(urljoin(args.origin.rstrip("/") + public_path, value))
            if url.scheme not in ("http", "https") or url.netloc != origin.netloc:
                continue
            checked += 1
            if resolve(root, url.path) is None:
                errors.append(f"{name}:{line}: missing {value}")
    print(f"Checked {len(pages)} HTML pages and {checked} same-site links/assets")
    for error in sorted(set(errors)):
        print(error)
    if errors:
        raise SystemExit(1)
    print("PASS: all checked internal paths exist")

if __name__ == "__main__":
    main()
