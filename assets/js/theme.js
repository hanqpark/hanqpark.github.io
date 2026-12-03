/* First-paint theme selection, with safe storage access and a three-state control. */
(function () {
  "use strict";
  var key = "blog-theme";
  var root = document.documentElement;
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  var mode = "system";
  try {
    var saved = localStorage.getItem(key);
    if (["light", "dark", "system"].indexOf(saved) >= 0) mode = saved;
  } catch (_) {}
  var labels = { system: "시스템", light: "라이트", dark: "다크" };
  function apply() {
    var resolved = mode === "system" ? (media.matches ? "dark" : "light") : mode;
    root.dataset.theme = resolved;
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = resolved === "dark" ? "#0d1117" : "#ffffff";
    var button = document.getElementById("theme-toggle");
    if (button) {
      button.hidden = false;
      button.textContent = labels[mode];
      button.setAttribute("aria-label", "테마: " + labels[mode] + ". 다음 테마로 변경");
    }
    var frame = document.querySelector("iframe.utterances-frame");
    if (frame && frame.contentWindow) {
      frame.contentWindow.postMessage({type: "set-theme", theme: resolved === "dark" ? "github-dark" : "github-light"}, "https://utteranc.es");
    }
  }
  apply();
  document.addEventListener("DOMContentLoaded", function () {
    apply();
    var button = document.getElementById("theme-toggle");
    if (button) button.addEventListener("click", function () {
      mode = mode === "system" ? "light" : mode === "light" ? "dark" : "system";
      try { localStorage.setItem(key, mode); } catch (_) {}
      apply();
    });
  });
  if (media.addEventListener) media.addEventListener("change", function () { if (mode === "system") apply(); });
  else if (media.addListener) media.addListener(function () { if (mode === "system") apply(); });
})();
