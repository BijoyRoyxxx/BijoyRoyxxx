/* Shared Lucide Icon CSS, Unified 2-Tier Suite Navigation & Active State */
(() => {
  if (!document.getElementById("lucide-ic-css")) {
    const st = document.createElement("style");
    st.id = "lucide-ic-css";
    st.textContent = `
      body { padding: 24px 18px 60px !important; }
      .shell { max-width: 1120px !important; gap: 18px !important; }
      .topbar {
        display: flex !important;
        flex-direction: column !important;
        align-items: stretch !important;
        gap: 12px !important;
        padding: 16px 20px !important;
      }
      .topbar-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
      }
      .top-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .nav-links {
        display: flex !important;
        flex-wrap: wrap !important;
        align-items: center !important;
        gap: 7px !important;
        padding-top: 12px;
        border-top: 1px solid #2A1D24;
        width: 100%;
      }
      .pill-link.active-route {
        background: #881337 !important;
        border-color: #BE123C !important;
        color: #FFFFFF !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14);
      }
      .pill-link, .pill-btn, button.act, button.sec, .btn-primary, .btn-act, .btn-sec, .act-btn, .cat-btn, .pg-btn, .run-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
      }
      .tab strong, .mode-btn strong {
        display: flex;
        align-items: center;
        gap: 6px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      h2 {
        display: flex;
        align-items: center;
        gap: 8px;
      }
      svg.lucide {
        width: 14px;
        height: 14px;
        stroke-width: 2;
        flex-shrink: 0;
        display: inline-block;
      }
      h2 svg.lucide {
        width: 17px;
        height: 17px;
        color: #FB7185;
      }
      .dpad button svg.lucide, .touch-pad button svg.lucide {
        margin: 0;
      }
      @media print {
        body { padding: 0 !important; }
        .shell { max-width: none !important; gap: 0 !important; }
      }
    `;
    document.head.appendChild(st);
  }

  function highlightActiveRoute() {
    const file = (location.pathname.split("/").pop() || "index.html").toLowerCase();
    document.querySelectorAll(".nav-links a.pill-link").forEach(a => {
      const hrefFile = (a.getAttribute("href") || "").replace(/^\.\//, "").split("?")[0].toLowerCase();
      if (hrefFile && hrefFile === file) {
        a.classList.add("active-route");
      }
    });
  }

  window.hydrateIcons = () => {
    highlightActiveRoute();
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
