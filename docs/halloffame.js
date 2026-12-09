/* Shared 17-Game Arcade Hall of Fame Modal & Shareable Scoreboard */
(() => {
  if (window.__bijoyHofInit) return;
  window.__bijoyHofInit = true;

  const GAMES_2D = [
    ["shooter", "Drift Defender 2D", "bijoy_arcade_shooter", "pts"],
    ["snake", "Crimson Serpent 2D", "bijoy_arcade_snake", "pts"],
    ["breaker", "Wine Breaker 2D", "bijoy_arcade_breaker", "pts"],
    ["matrix", "Crimson Matrix 2D", "bijoy_arcade_matrix", "wins"],
    ["flappy", "Flappy Pulse 2D", "bijoy_arcade_flappy", "pts"],
    ["g2048", "Crimson 2048", "bijoy_arcade_g2048", "pts"],
    ["asteroids", "Meteor Storm 2D", "bijoy_arcade_asteroids", "pts"],
    ["memory", "Neon Memory 2D", "bijoy_arcade_memory", "moves (low)"],
    ["dodger", "Crimson Dodger 2D", "bijoy_arcade_dodger", "pts"]
  ];

  const GAMES_3D = [
    ["tunnel", "ShadowPulse 3D Tunnel", "bijoy_3d_tunnel", "pts"],
    ["fps", "Crimson Citadel 3D FPS", "bijoy_3d_fps", "pts"],
    ["curveball", "Crimson Curveball 3D", "bijoy_3d_curveball", "pts"],
    ["skyroads", "SkyRoads 3D Hover", "bijoy_3d_skyroads", "pts"],
    ["stack", "Tower Stack 3D", "bijoy_3d_stack", "pts"],
    ["cubefield", "Cyber Cube Dodger 3D", "bijoy_3d_cubefield", "pts"],
    ["breakout3d", "Breakout 3D Depth", "bijoy_3d_breakout3d", "pts"],
    ["range3d", "Target Range 3D", "bijoy_3d_range3d", "pts"]
  ];

  const nav = document.querySelector(".top-actions") || document.querySelector(".nav-links");
  if (!nav) return;

  const btn = document.createElement("button");
  btn.type = "button";
  btn.id = "hofBtn";
  btn.className = "pill-link";
  btn.style.cursor = "pointer";
  btn.innerHTML = '<i data-lucide="trophy"></i>Hall of Fame';
  nav.insertBefore(btn, nav.firstChild);

  const modal = document.createElement("div");
  modal.id = "hofModal";
  modal.style.cssText = "position:fixed;inset:0;background:rgba(9,9,11,0.84);display:none;align-items:center;justify-content:center;padding:16px;z-index:9999;";
  modal.innerHTML = `
    <div style="width:100%;max-width:740px;max-height:88vh;overflow-y:auto;background:#151217;border:1px solid #9F1239;border-radius:16px;padding:20px;box-shadow:0 24px 60px rgba(0,0,0,0.75);display:flex;flex-direction:column;gap:14px;color:#FAFAFA;">
      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #3B232D;padding-bottom:10px;">
        <div>
          <strong style="font-size:17px;display:flex;align-items:center;"><i data-lucide="trophy" style="width:17px;height:17px;color:#FDE68A;"></i>17-GAME ARCADE HALL OF FAME</strong>
          <div id="hofTotal" style="font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#FDE68A;margin-top:2px;"></div>
        </div>
        <button id="hofClose" class="pill-link" style="cursor:pointer;"><i data-lucide="x"></i>Close</button>
      </div>
      <div id="hofGrid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:9px;"></div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;border-top:1px solid #3B232D;padding-top:12px;">
        <button id="hofCopy" class="btn-primary"><i data-lucide="clipboard"></i>Copy Score Summary</button>
        <a id="hofSubmit" href="#" target="_blank" class="pill-link" style="background:#1D151B;color:#FDE68A;border-color:#881337;"><i data-lucide="send"></i>Post Score on GitHub Issue</a>
      </div>
    </div>`;
  document.body.appendChild(modal);
  if (window.hydrateIcons) window.hydrateIcons();

  function renderModal() {
    let sum = 0;
    const rows = [...GAMES_2D, ...GAMES_3D].map(([id, name, lsKey, unit]) => {
      const val = Number(localStorage.getItem(lsKey) || 0);
      if (id !== "memory") sum += val;
      return `
        <div style="background:#0B0A0D;border:1px solid #302229;border-radius:10px;padding:10px 12px;">
          <div style="font-size:12px;font-weight:700;color:#FAFAFA;">${name}</div>
          <div style="font-family:ui-monospace,Consolas,monospace;font-size:13px;color:${val ? "#86EFAC" : "#A1A1AA"};margin-top:4px;">${val ? `${val.toLocaleString()} ${unit}` : "Not played yet"}</div>
        </div>`;
    });
    document.getElementById("hofGrid").innerHTML = rows.join("");
    document.getElementById("hofTotal").textContent = `COMBINED ARCADE SCORE: ${sum.toLocaleString()} PTS ACROSS 17 GAMES`;

    const summary = [...GAMES_2D, ...GAMES_3D].map(([, n, k, u]) => `${n}: ${localStorage.getItem(k) || 0} ${u}`).join("\n");
    const issueUrl = `https://github.com/BijoyRoyxxx/BijoyRoyxxx/issues/new?title=${encodeURIComponent(`ARCADE:SCORE:${sum}`)}&body=${encodeURIComponent("My 17-Game Cyber Arcade Scores:\n\n" + summary)}`;
    document.getElementById("hofSubmit").href = issueUrl;
    document.getElementById("hofCopy").onclick = async () => {
      try {
        await navigator.clipboard.writeText(`Bijoy's 17-Game Cyber Arcade Total: ${sum} pts\n${summary}`);
        const cbtn = document.getElementById("hofCopy");
        cbtn.innerHTML = '<i data-lucide="check"></i>Copied!';
        if (window.hydrateIcons) window.hydrateIcons();
        setTimeout(() => { cbtn.innerHTML = '<i data-lucide="clipboard"></i>Copy Score Summary'; if (window.hydrateIcons) window.hydrateIcons(); }, 1600);
      } catch {}
    };
    if (window.hydrateIcons) window.hydrateIcons();
  }

  btn.addEventListener("click", () => { renderModal(); modal.style.display = "flex"; });
  document.getElementById("hofClose").addEventListener("click", () => { modal.style.display = "none"; });
  modal.addEventListener("click", e => { if (e.target === modal) modal.style.display = "none"; });
})();
