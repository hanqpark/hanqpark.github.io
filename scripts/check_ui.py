#!/usr/bin/env python3
"""Browser smoke test of the built static blog, without external services."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import sys
import mimetypes
from playwright.sync_api import sync_playwright, expect

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def main():
    root = Path(sys.argv[1]).resolve()
    mermaid_dist = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    screenshots = Path("/tmp/blog-ui-screenshots")
    screenshots.mkdir(parents=True, exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="dark")
                context.route("**/*", lambda route: route.continue_() if urlsplit(route.request.url).netloc == urlsplit(origin).netloc else route.abort())
                page = context.new_page()
                page.goto(origin + "/", wait_until="domcontentloaded")
                expect(page.locator(".engineering-intro")).to_be_visible()
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                toggle = page.locator("#theme-toggle")
                expect(toggle).to_have_text("시스템")
                page.screenshot(path=str(screenshots / "desktop-dark.png"), animations="disabled")
                toggle.click()
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                page.reload(wait_until="domcontentloaded")
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                expect(toggle).to_have_text("라이트")
                page.screenshot(path=str(screenshots / "desktop-light.png"), animations="disabled")
                toggle.click()
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                toggle.click()
                expect(toggle).to_have_text("시스템")
                page.emulate_media(color_scheme="light")
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                page.emulate_media(color_scheme="dark")
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                page.set_viewport_size({"width": 390, "height": 844})
                expect(toggle).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Mobile homepage horizontal overflow"
                page.screenshot(path=str(screenshots / "mobile-home.png"), animations="disabled")
                page.locator(".archive__item-title a[rel=permalink]").first.click()
                expect(page.locator(".page__title")).to_be_visible()
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Mobile article horizontal overflow"
                page.screenshot(path=str(screenshots / "mobile-article.png"), animations="disabled")
                # Search in both languages, including body-only terms and empty/no-result states.
                page.goto(origin + "/search/", wait_until="domcontentloaded")
                field = page.locator("#blog-search")
                expect(field).to_be_visible()
                field.fill("Longest Consecutive")
                expect(page.locator("#search-results a").first).to_contain_text("Longest Consecutive")
                field.fill("전문 통신")
                expect(page.locator("#search-results a").first).to_contain_text("전문 통신")
                field.fill("객체지향적인")
                expect(page.locator("#search-results a").first).to_contain_text("연관관계")
                field.fill("unlikely-query-xyz123")
                expect(page.locator("#search-status")).to_contain_text("검색 결과가 없습니다")
                field.fill("")
                expect(page.locator("#search-results a")).to_have_count(0)
                field.fill("Longest Consecutive")
                page.locator("#search-results a").first.click()
                expect(page.locator(".page__title")).to_contain_text("Longest Consecutive")
                expect(page.locator(".code-language").first).to_have_text("C++")
                context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
                copy = page.locator(".code-copy").first
                expected_code = page.locator(".article-body pre code").first.text_content()
                copy.click()
                expect(copy).to_have_text("복사 완료")
                assert page.evaluate("navigator.clipboard.readText()") == expected_code
                fold = page.locator(".code-fold").first
                if fold.count():
                    fold.click()
                    expect(fold).to_have_attribute("aria-expanded", "false")
                    fold.click()
                    expect(fold).to_have_attribute("aria-expanded", "true")
                expect(page.locator(".reading-progress")).to_have_count(1)
                page.evaluate("window.scrollTo(0, document.querySelector('.article-body').getBoundingClientRect().bottom + scrollY)")
                expect(page.locator(".reading-progress")).to_have_attribute("aria-valuenow", "100")
                page.screenshot(path=str(screenshots / "article-writing-tools.png"), animations="disabled")
                # Render a real diagram with the pinned npm distribution, without live CDN traffic.
                if mermaid_dist:
                    prefix = "https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/"
                    def serve_mermaid(route):
                        relative = urlsplit(route.request.url).path.split("/dist/", 1)[1]
                        asset = (mermaid_dist / relative).resolve()
                        if not asset.is_relative_to(mermaid_dist) or not asset.is_file():
                            return route.abort()
                        kind = "text/javascript" if asset.suffix in (".js", ".mjs") else mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
                        route.fulfill(path=str(asset), content_type=kind, headers={"access-control-allow-origin": "*"})
                    context.route(prefix + "**", serve_mermaid)
                    page.evaluate("""() => {
                        const pre = document.createElement('pre');
                        const code = document.createElement('code');
                        code.className = 'language-mermaid';
                        code.textContent = 'sequenceDiagram\\nClient->>Exchange: Order\\nExchange-->>Client: Ack';
                        pre.append(code);
                        document.querySelector('.article-body').prepend(pre);
                    }""")
                    page.evaluate("async () => { await import('/assets/js/mermaid-render.js'); }")
                    expect(page.locator(".mermaid-diagram svg")).to_be_visible(timeout=20000)
                    expect(page.locator(".article-body pre:has(code.language-mermaid)")).to_be_hidden()
                    page.locator(".mermaid-diagram").scroll_into_view_if_needed()
                    page.screenshot(path=str(screenshots / "mermaid-sequence.png"), animations="disabled")
                # Verify the public portfolio and its mobile layouts.
                page.goto(origin + "/", wait_until="domcontentloaded")
                expect(page.locator(".featured-projects .portfolio-card")).to_have_count(3)
                page.locator(".featured-projects .portfolio-section-heading a").click()
                expect(page.locator(".portfolio-page h1")).to_have_text("Projects")
                expect(page.locator(".portfolio-card")).to_have_count(5)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Mobile projects horizontal overflow"
                page.screenshot(path=str(screenshots / "mobile-projects.png"), animations="disabled")
                page.goto(origin + "/about/", wait_until="domcontentloaded")
                expect(page.locator("html")).to_have_attribute("lang", "en")
                expect(page.locator(".portfolio-page h1")).to_have_text("About")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Mobile about horizontal overflow"
                page.set_viewport_size({"width": 1440, "height": 900})
                page.screenshot(path=str(screenshots / "desktop-about.png"), animations="disabled")
                page.goto(origin + "/categories/", wait_until="domcontentloaded")
                expect(page.locator(".topic-group")).to_have_count(4)
                expect(page.locator("#fep")).to_have_count(1)
                expect(page.locator("#algorithm")).to_have_count(1)
                expect(page.locator("#jpa")).to_have_count(1)
                page.locator(".topic-group a[href='#fep']").click()
                expect(page.locator("#fep")).to_be_visible()
                page.screenshot(path=str(screenshots / "desktop-topics.png"), animations="disabled")
                context.close()
                browser.close()
        finally:
            server.shutdown()
    print("PASS: browser theme switching, persistence, system changes, mobile width and article navigation")

if __name__ == "__main__":
    main()
