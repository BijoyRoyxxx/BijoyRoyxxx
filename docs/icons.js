/* Shared Lucide Icon CSS & Hydrator (replaces Unicode emojis with crisp vector icons) */
(() => {
  if (!document.getElementById("lucide-ic-css")) {
    const st = document.createElement("style");
    st.id = "lucide-ic-css";
    st.textContent = `
      svg.lucide {
        width: 14px;
        height: 14px;
        vertical-align: -2px;
        margin-right: 5px;
        stroke-width: 2;
        flex-shrink: 0;
        display: inline-block;
      }
      h2 svg.lucide {
        width: 17px;
        height: 17px;
        vertical-align: -3px;
        margin-right: 7px;
        color: #FB7185;
      }
      .dpad button svg.lucide, .touch-pad button svg.lucide {
        margin-right: 0;
      }
    `;
    document.head.appendChild(st);
  }
  window.hydrateIcons = () => {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons();
    }
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", window.hydrateIcons);
  } else {
    window.hydrateIcons();
  }
})();
