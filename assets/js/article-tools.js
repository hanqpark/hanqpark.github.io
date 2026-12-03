/* Progressive enhancement for article code, reading progress and TOC. */
(function () {
  "use strict";
  const article = document.querySelector(".article-body");
  if (!article) return;
  const names = {cpp:"C++", c:"C", java:"Java", python:"Python", py:"Python", bash:"Bash", sh:"Shell", shell:"Shell", xml:"XML", html:"HTML", sql:"SQL", js:"JavaScript", javascript:"JavaScript", json:"JSON", yaml:"YAML", yml:"YAML", text:"Text", plaintext:"Text"};
  for (const pre of article.querySelectorAll("pre")) {
    const code = pre.querySelector("code");
    if (!code || pre.closest(".mermaid-diagram")) continue;
    const wrapper = pre.closest("div.highlighter-rouge, figure.highlight") || pre;
    if (wrapper.dataset.codeEnhanced) continue;
    const classes = [...code.classList, ...wrapper.classList];
    const lang = (classes.find(c => c.startsWith("language-")) || "language-text").slice(9);
    if (lang === "mermaid") continue;
    wrapper.dataset.codeEnhanced = "true";
    const source = code.textContent;
    const container = document.createElement("div");
    container.className = "code-panel";
    wrapper.before(container);
    const toolbar = document.createElement("div");
    toolbar.className = "code-toolbar";
    const label = document.createElement("span");
    label.className = "code-language";
    label.textContent = names[lang] || lang;
    toolbar.append(label);
    const button = document.createElement("button");
    button.className = "code-copy";
    button.type = "button";
    button.textContent = "복사";
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(source);
        button.textContent = "복사 완료";
      } catch (_) {
        const temp = document.createElement("textarea");
        temp.value = source;
        temp.style.position = "fixed";
        temp.style.opacity = "0";
        document.body.append(temp);
        temp.select();
        let copied = false;
        try { copied = document.execCommand("copy"); } catch (_) {}
        temp.remove();
        button.focus();
        button.textContent = copied ? "복사 완료" : "복사 실패";
      }
      setTimeout(() => { button.textContent = "복사"; }, 2200);
    });
    toolbar.append(button);
    if (source.split("\n").length > 25) {
      const fold = document.createElement("button");
      fold.className = "code-fold";
      fold.type = "button";
      fold.textContent = "접기";
      fold.setAttribute("aria-expanded", "true");
      fold.addEventListener("click", () => {
        const expanded = fold.getAttribute("aria-expanded") === "true";
        wrapper.hidden = expanded;
        fold.setAttribute("aria-expanded", String(!expanded));
        fold.textContent = expanded ? "펼치기" : "접기";
      });
      toolbar.append(fold);
    }
    container.append(toolbar, wrapper);
  }
  const bar = document.createElement("div");
  bar.className = "reading-progress";
  bar.setAttribute("role", "progressbar");
  bar.setAttribute("aria-label", "게시글 읽기 진행률");
  bar.setAttribute("aria-valuemin", "0");
  bar.setAttribute("aria-valuemax", "100");
  const fill = document.createElement("span");
  bar.append(fill);
  document.body.append(bar);
  const links = Array.from(document.querySelectorAll(".toc a[href^='#']")).map(link => {
    try { return {link, heading: document.getElementById(decodeURIComponent(link.hash.slice(1)))}; }
    catch (_) { return null; }
  }).filter(item => item && item.heading);
  let scheduled = false;
  function update() {
    scheduled = false;
    const rect = article.getBoundingClientRect();
    const traveled = Math.max(0, innerHeight - rect.top);
    const progress = Math.min(100, Math.round(traveled / Math.max(1, rect.height) * 100));
    fill.style.width = progress + "%";
    bar.setAttribute("aria-valuenow", String(progress));
    let active = null;
    for (const item of links) if (item.heading.getBoundingClientRect().top <= 96) active = item;
    for (const item of links) {
      if (item === active) item.link.setAttribute("aria-current", "location");
      else item.link.removeAttribute("aria-current");
    }
  }
  function schedule() { if (!scheduled) { scheduled = true; requestAnimationFrame(update); } }
  addEventListener("scroll", schedule, {passive:true});
  addEventListener("resize", schedule);
  if ("ResizeObserver" in window) new ResizeObserver(schedule).observe(article);
  update();
})();
