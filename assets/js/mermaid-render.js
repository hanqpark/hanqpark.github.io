/* Load a pinned renderer only when fenced diagrams are present. */
const blocks = [...document.querySelectorAll(".article-body pre code.language-mermaid, .article-body .language-mermaid pre code")];
const unique = [...new Set(blocks)];
if (unique.length) {
  try {
    const {default: mermaid} = await import("https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/mermaid.esm.min.mjs");
    mermaid.initialize({startOnLoad:false, securityLevel:"strict", theme:document.documentElement.dataset.theme === "light" ? "default" : "dark"});
    for (const [i, code] of unique.entries()) {
      const wrapper = code.closest("div.highlighter-rouge, figure.highlight") || code.closest("pre");
      const panel = document.createElement("figure");
      panel.className = "mermaid-diagram";
      try {
        await mermaid.parse(code.textContent);
        const result = await mermaid.render("blog-diagram-" + i, code.textContent);
        panel.innerHTML = result.svg;
        wrapper.before(panel);
        wrapper.hidden = true;
      } catch (_) {
        const message = document.createElement("p");
        message.className = "diagram-error";
        message.textContent = "다이어그램을 렌더링하지 못했습니다. 원본 코드를 표시합니다.";
        wrapper.before(message);
      }
    }
  } catch (_) {
    for (const code of unique) {
      const message = document.createElement("p");
      message.className = "diagram-error";
      message.textContent = "Mermaid를 불러오지 못했습니다. 원본 코드를 표시합니다.";
      (code.closest("div.highlighter-rouge, figure.highlight") || code.closest("pre")).before(message);
    }
  }
}
