# 개발자의 여의도 표류기

<https://hanqpark.github.io>

## Local development

Use Ruby 3.3 (see `.ruby-version`) and Bundler 2.5.23.

```sh
gem install bundler -v 2.5.23
bundle _2.5.23_ install
bundle exec jekyll serve
```

Production-equivalent verification:

```sh
JEKYLL_ENV=production bundle exec jekyll build --strict_front_matter --trace
python3 scripts/check_site.py _site
```

The CI workflow builds pull requests and main, checks generated local page/asset paths, and uploads the output. External URLs and fragment anchors are not checked. Deployment remains managed by the existing GitHub Pages settings; CI does not publish the site.

The committed lockfile supports Linux x86_64/ARM64 and macOS Intel/Apple Silicon. CI uses frozen installs. To refresh dependencies intentionally:

```sh
bundle lock --update --add-platform x86_64-linux aarch64-linux arm64-darwin x86_64-darwin
```

## UI verification

The site follows the system theme by default. The header control cycles system → light → dark → system and remembers the preference. UI styles live in `assets/css/modern.css` and theme behavior in `assets/js/theme.js`.

CI also runs a Chromium smoke test for theme persistence, mobile layout, and article navigation, with screenshots saved as an Actions artifact.

## Technical writing

- Search uses a build-generated JSON index of published posts, with Unicode-normalized substring matching across title, tags, categories and body. Set `search: false` in a post to exclude it from the index.
- Fenced code blocks automatically receive language labels, copy buttons, and a collapse control for long snippets.
- The article progress indicator measures the article body (not comments or related posts). The existing TOC is highlighted while reading.
- For mathematical notation, add `mathjax: true` to the front matter. MathJax is off by default.
- For Mermaid, use a fenced `mermaid` block and optionally add `mermaid: true` to front matter. The pinned Mermaid module is loaded only on relevant pages, uses strict security mode, and keeps the source visible if rendering fails. Diagram rendering requires access to jsDelivr.

Example:

```mermaid
sequenceDiagram
  participant Client
  participant Gateway
  participant Exchange
  Client->>Gateway: New order
  Gateway->>Exchange: Order request
  Exchange-->>Gateway: Execution report
  Gateway-->>Client: Order status
```

CI tests a sequence diagram with the pinned npm distribution (CDN requests are intercepted locally), so production CDN availability is not part of the test.

## Portfolio and categories

The About and Projects pages are English-language portfolio pages. Public project cards are maintained in `_data/projects.yml`; only intentionally public repositories should be listed. The featured flag controls homepage selection. No live GitHub API calls or credentials are required by visitors.

Technical topic groups are maintained in `_data/topics.yml`. Add categories to the appropriate group as needed. Existing post front matter, post URLs, archive anchors and old category page URLs are kept intact; unmapped categories remain accessible. Empty topic groups are shown as planned coverage on the category overview without invented articles.

## SEO and analytics

The build emits canonical URLs, Open Graph and Twitter metadata, JSON-LD (TechArticle, ProfilePage, CollectionPage and WebSite), sitemap.xml and robots.txt. Search and 404 pages are noindex and excluded from the sitemap. Existing article permalinks must not change.

Run `python3 scripts/check_seo.py _site` after a production build. This validates metadata, JSON-LD, sitemap targets, feed/article coverage, disabled tracking and static asset budgets. Budgets are size checks, not Lighthouse or real-user performance scores.

Analytics is **off by default**. For optional Cloudflare Web Analytics, register the hostname `hanqpark.github.io` in your own account and copy the public site token from the provided JS snippet. In `_config.yml` set `analytics.provider: cloudflare` and `analytics.cloudflare.token` to that token. Do not commit an API credential or account secret. The script is included only in production and only when the token is nonempty. Search and error pages opt out. Review privacy requirements before enabling it. See https://developers.cloudflare.com/web-analytics/get-started/.

After publishing, verify the production canonical URLs and sitemap, then submit the sitemap in your own Google Search Console (or other webmaster tools). Existing Google and Naver HTML verification files are preserved verbatim in the generated site and excluded from the sitemap; optional verification meta tags remain blank until supplied. This does not guarantee indexing or ranking.
