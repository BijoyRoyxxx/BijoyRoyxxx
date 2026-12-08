(() => {
  if (window.__bijoyRibbonInit) return;
  window.__bijoyRibbonInit = true;

  const STORAGE_KEY = "bijoy_ribbon_fx";
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let enabled = localStorage.getItem(STORAGE_KEY) !== "off" && !reducedMotion;

  const canvas = document.createElement("canvas");
  canvas.id = "catmullRibbonOverlay";
  canvas.setAttribute("aria-hidden", "true");
  Object.assign(canvas.style, {
    position: "fixed",
    inset: "0",
    width: "100vw",
    height: "100vh",
    pointerEvents: "none",
    zIndex: "9998"
  });
  document.body.appendChild(canvas);

  const ctx = canvas.getContext("2d");
  const NODE_COUNT = 24;
  let W = window.innerWidth;
  let H = window.innerHeight;
  let dpr = Math.min(window.devicePixelRatio || 1, 2);

  function resize() {
    W = window.innerWidth;
    H = window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(W * dpr));
    canvas.height = Math.max(1, Math.round(H * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();
  window.addEventListener("resize", resize, { passive: true });

  const nodes = Array.from({ length: NODE_COUNT }, (_, i) => ({
    x: W * 0.5 + Math.cos(-i * 0.15) * Math.min(280, W * 0.22),
    y: 44 + Math.sin(-i * 0.30) * 18,
    vx: 0,
    vy: 0
  }));

  const ripples = [];
  let pointerX = W * 0.5;
  let pointerY = Math.min(90, H * 0.14);
  let lastMoveTs = 0;
  let hasPointer = false;
  let phase = 0;

  window.addEventListener("pointermove", e => {
    pointerX = e.clientX;
    pointerY = e.clientY;
    lastMoveTs = performance.now();
    hasPointer = true;
  }, { passive: true });

  window.addEventListener("pointerdown", e => {
    if (!enabled) return;
    ripples.push({ x: e.clientX, y: e.clientY, r: 4, alpha: 0.72 });
    if (ripples.length > 8) ripples.shift();
  }, { passive: true });

  function traceCatmull(pts) {
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[Math.max(i - 1, 0)];
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p3 = pts[Math.min(i + 2, pts.length - 1)];
      const cp1x = p1.x + (p2.x - p0.x) / 6;
      const cp1y = p1.y + (p2.y - p0.y) / 6;
      const cp2x = p2.x - (p3.x - p1.x) / 6;
      const cp2y = p2.y - (p3.y - p1.y) / 6;
      ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
    }
  }

  function updateToggleUI() {
    const btn = document.getElementById("ribbonFxBtn");
    if (!btn) return;
    btn.textContent = enabled ? "➰ Ribbon: ON" : "➰ Ribbon: OFF";
    btn.style.borderColor = enabled ? "#9F1239" : "";
    btn.style.color = enabled ? "#FAFAFA" : "#A1A1AA";
  }

  function mountToggle() {
    const nav = document.querySelector(".nav-links");
    if (!nav || document.getElementById("ribbonFxBtn")) return;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.id = "ribbonFxBtn";
    btn.className = "pill-link";
    btn.style.cursor = "pointer";
    btn.title = "Toggle Catmull Elastic Ribbon pointer effect";
    btn.addEventListener("click", () => {
      enabled = !enabled;
      localStorage.setItem(STORAGE_KEY, enabled ? "on" : "off");
      if (!enabled) ctx.clearRect(0, 0, W, H);
      updateToggleUI();
    });
    nav.appendChild(btn);
    updateToggleUI();
  }
  mountToggle();

  function tick() {
    requestAnimationFrame(tick);
    if (!enabled) return;

    ctx.clearRect(0, 0, W, H);
    phase += 0.036;

    const idle = !hasPointer || (performance.now() - lastMoveTs > 3600);
    const tx = idle ? W * 0.5 + Math.cos(phase) * Math.min(280, W * 0.22) : pointerX;
    const ty = idle ? 44 + Math.sin(phase * 2) * 18 : pointerY;

    // Spring-damped head + cascaded elastic chain
    nodes[0].vx = (nodes[0].vx + (tx - nodes[0].x) * 0.22) * 0.58;
    nodes[0].vy = (nodes[0].vy + (ty - nodes[0].y) * 0.22) * 0.58;
    nodes[0].x += nodes[0].vx;
    nodes[0].y += nodes[0].vy;

    for (let i = 1; i < NODE_COUNT; i++) {
      const prev = nodes[i - 1];
      const cur = nodes[i];
      cur.x += (prev.x - cur.x) * 0.42;
      cur.y += (prev.y - cur.y) * 0.42;
    }

    const head = nodes[0];
    const tail = nodes[NODE_COUNT - 1];
    const gradRose = ctx.createLinearGradient(tail.x, tail.y, head.x, head.y);
    gradRose.addColorStop(0, "rgba(159, 18, 57, 0)");
    gradRose.addColorStop(0.35, "rgba(190, 18, 60, 0.48)");
    gradRose.addColorStop(1, "rgba(251, 113, 133, 0.88)");

    const gradGold = ctx.createLinearGradient(tail.x, tail.y, head.x, head.y);
    gradGold.addColorStop(0, "rgba(253, 230, 138, 0)");
    gradGold.addColorStop(0.5, "rgba(253, 230, 138, 0.45)");
    gradGold.addColorStop(1, "rgba(255, 251, 235, 0.92)");

    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    // Outer wine glow aura
    traceCatmull(nodes);
    ctx.strokeStyle = "rgba(136, 19, 55, 0.22)";
    ctx.lineWidth = 10;
    ctx.stroke();

    // Primary rose elastic ribbon
    ctx.strokeStyle = gradRose;
    ctx.lineWidth = 4.2;
    ctx.stroke();

    // Inner champagne filament
    ctx.strokeStyle = gradGold;
    ctx.lineWidth = 1.4;
    ctx.stroke();

    // Lead tracer bead
    ctx.fillStyle = "rgba(251, 113, 133, 0.9)";
    ctx.beginPath();
    ctx.arc(head.x, head.y, 3.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#FFFBEB";
    ctx.beginPath();
    ctx.arc(head.x, head.y, 1.4, 0, Math.PI * 2);
    ctx.fill();

    // Click ripples
    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i];
      rp.r += 2.6;
      rp.alpha *= 0.92;
      if (rp.alpha < 0.03) {
        ripples.splice(i, 1);
        continue;
      }
      ctx.strokeStyle = `rgba(251, 113, 133, ${rp.alpha.toFixed(3)})`;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  requestAnimationFrame(tick);
})();
