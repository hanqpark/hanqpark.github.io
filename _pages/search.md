---
noindex: true
sitemap: false
analytics: false
layout: default
title: "게시글 검색"
permalink: /search/
---
<main id="main" class="blog-search-page">
  <h1 class="page__title">게시글 검색</h1>
  <p class="search-intro">제목, 본문, 카테고리와 태그에서 한국어 또는 영어로 검색할 수 있습니다.</p>
  <form id="blog-search-form" role="search">
    <label for="blog-search">검색어</label>
    <input id="blog-search" type="search" name="q" placeholder="예: C++, 전문 통신, JPA" autocomplete="off" enterkeyhint="search" aria-describedby="search-status" data-index="{{ '/search-index.json' | relative_url }}">
  </form>
  <p id="search-status" role="status" aria-live="polite">검색어를 입력하세요.</p>
  <div id="search-results"></div>
  <noscript>검색 기능을 사용하려면 JavaScript를 활성화하세요.</noscript>
  <script defer src="{{ '/assets/js/search.js' | relative_url }}"></script>
</main>
