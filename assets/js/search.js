/* Unicode-friendly, static search. Result DOM is created with textContent, not HTML. */
(function () {
  "use strict";
  const field = document.getElementById("blog-search");
  if (!field) return;
  const status = document.getElementById("search-status");
  const results = document.getElementById("search-results");
  const normalize = value => String(value ?? "").normalize("NFKC").toLocaleLowerCase().replace(/\s+/g, " ").trim();
  let indexPromise;
  let generation = 0;
  function load() {
    if (!indexPromise) indexPromise = fetch(field.dataset.index).then(response => {
      if (!response.ok) throw new Error("Search index unavailable");
      return response.json();
    }).then(posts => posts.map(post => ({
      ...post, fields: [post.title, post.categories.flat(Infinity).join(" "), post.tags.flat(Infinity).join(" "), post.body].map(normalize)
    }))).catch(error => { indexPromise = undefined; throw error; });
    return indexPromise;
  }
  function text(tag, value, className) {
    const element = document.createElement(tag);
    element.textContent = value;
    if (className) element.className = className;
    return element;
  }
  function snippet(body, tokens) {
    const normalizedBody = normalize(body);
    const match = Math.min(...tokens.map(token => normalizedBody.indexOf(token)).filter(i => i >= 0));
    const start = Number.isFinite(match) ? Math.max(0, match - 45) : 0;
    return (start ? "…" : "") + body.slice(start, start + 170) + (body.length > start + 170 ? "…" : "");
  }
  async function search() {
    const id = ++generation;
    const query = normalize(field.value);
    results.replaceChildren();
    if (!query) { status.textContent = "검색어를 입력하세요."; return; }
    status.textContent = "검색 중…";
    try {
      const tokens = [...new Set(query.split(" "))];
      const posts = await load();
      if (id !== generation) return;
      const matches = posts.map(post => {
        let score = 0;
        for (const token of tokens) {
          let weight = 0;
          [12, 6, 6, 1].forEach((value, i) => { if (post.fields[i].includes(token)) weight += value; });
          if (!weight) return null;
          score += weight;
        }
        if (post.fields[0].includes(query)) score += 20;
        return { post, score };
      }).filter(Boolean).sort((a,b) => b.score-a.score || b.post.date.localeCompare(a.post.date));
      status.textContent = matches.length ? "검색 결과 " + matches.length + "개" : "검색 결과가 없습니다.";
      for (const {post} of matches) {
        const url = new URL(post.url, location.origin);
        if (url.origin !== location.origin) continue;
        const article = document.createElement("article");
        article.className = "search-result";
        article.append(text("p", post.date + " · " + post.categories.flat(Infinity).join(" / "), "search-result-meta"));
        const heading = document.createElement("h2");
        const link = text("a", post.title);
        link.href = url.href;
        heading.append(link);
        article.append(heading, text("p", snippet(post.body, tokens), "search-result-excerpt"));
        results.append(article);
      }
    } catch (_) {
      if (id === generation) status.textContent = "검색 인덱스를 불러오지 못했습니다. 다시 검색해 주세요.";
    }
  }
  field.addEventListener("input", search);
  document.getElementById("blog-search-form").addEventListener("submit", event => {
    event.preventDefault();
    const url = new URL(location.href);
    if (field.value.trim()) url.searchParams.set("q", field.value.trim()); else url.searchParams.delete("q");
    history.replaceState(null, "", url);
    search();
  });
  const initial = new URLSearchParams(location.search).get("q");
  if (initial) { field.value = initial; search(); }
})();
