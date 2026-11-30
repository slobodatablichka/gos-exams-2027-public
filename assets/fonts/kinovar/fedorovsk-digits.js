/* KINOVAR family-level typography. Original font files remain unchanged. */
(() => {
  "use strict";
  const selector = "[data-kinovar-fedorovsk-digit]";
  const firstFamily = el => getComputedStyle(el).fontFamily.split(",")[0].trim().replace(/^["']|["']$/g, "").toLowerCase();
  function apply(root = document.body) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) {
      const n = walker.currentNode, p = n.parentElement;
      if (!p || !/[0-9]/.test(n.data) || p.closest("script,style,textarea,option,input,svg,math,[contenteditable]," + selector)) continue;
      if (firstFamily(p) === "fedorovsk") nodes.push(n);
    }
    for (const n of nodes) {
      const f = document.createDocumentFragment();
      for (const part of n.data.split(/([0-9]+)/)) {
        if (!part) continue;
        if (!/^[0-9]+$/.test(part)) { f.append(part); continue; }
        const run = document.createElement("span");
        run.className = "kinovar-fedorovsk-run";
        for (const d of part) {
          const span = document.createElement("span");
          span.setAttribute("data-kinovar-fedorovsk-digit", d);
          span.textContent = d;
          run.append(span);
        }
        f.append(run);
      }
      n.replaceWith(f);
    }
  }
  function start() {
    apply();
    const observer = new MutationObserver(() => {
      observer.disconnect();
      try { apply(); } finally { observer.observe(document.body, {subtree:true,childList:true,characterData:true}); }
    });
    observer.observe(document.body, {subtree:true,childList:true,characterData:true});
  }
  window.KinovarTypography = Object.freeze({apply});
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, {once:true}); else start();
})();
