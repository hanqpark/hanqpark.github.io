#!/usr/bin/env python3
"""Browser smoke test of the built static blog, without external services."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import sys
from playwright.sync_api import sync_playwright, expect

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def main():
    root = Path(sys.argv[1]).resolve()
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
                context.close()
                browser.close()
        finally:
            server.shutdown()
    print("PASS: browser theme switching, persistence, system changes, mobile width and article navigation")

if __name__ == "__main__":
    main()
