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

For the initial migration of the legacy Intel Mac lockfile, CI resolves the supported platform set. Commit the resulting lockfile before merging, then use frozen installs. To refresh intentionally:

```sh
bundle lock --update --add-platform x86_64-linux aarch64-linux arm64-darwin x86_64-darwin
```
