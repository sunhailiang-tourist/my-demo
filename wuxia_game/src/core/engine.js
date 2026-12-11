export function createEngine(assets) {
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const VW = 1600;
  const VH = 900;
  let w = innerWidth;
  let h = innerHeight;
  let scale = 1;
  let ox = 0;
  let oy = 0;
  const cam = { x: 0, y: 0 };
  let last = performance.now();
  let hitstop = 0;
  const shake = { mag: 0 };

  function resize() {
    w = innerWidth;
    h = innerHeight;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    scale = Math.min(w / VW, h / VH);
    ox = (w - VW * scale) / 2;
    oy = (h - VH * scale) / 2;
  }
  resize();
  addEventListener("resize", resize);

  function begin(now) {
    const raw = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (hitstop > 0) hitstop -= raw;
    const dt = hitstop > 0 ? raw * 0.08 : raw;
    ctx.fillStyle = "#0e0c0a";
    ctx.fillRect(0, 0, w, h);
    ctx.save();
    ctx.translate(ox, oy);
    ctx.scale(scale, scale);
    if (shake.mag > 0.4) {
      ctx.translate((Math.random() - 0.5) * shake.mag, (Math.random() - 0.5) * shake.mag);
      shake.mag *= 0.82;
    }
    ctx.beginPath();
    ctx.rect(0, 0, VW, VH);
    ctx.clip();
    return { dt, w: VW, h: VH };
  }

  function end() {
    ctx.restore();
  }

  function toLocal(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    return { x: (clientX - r.left - ox) / scale, y: (clientY - r.top - oy) / scale };
  }

  function drawBg(id, worldW, worldH) {
    const img = assets.bg(id);
    if (!img) return;
    const bw = worldW || img.width;
    const bh = worldH || img.height;
    ctx.drawImage(img, -cam.x, -cam.y, bw, bh);
  }

  function drawCover(id) {
    const img = assets.bg(id);
    if (!img) return;
    const s = Math.max(VW / img.width, VH / img.height);
    const dw = img.width * s;
    const dh = img.height * s;
    ctx.drawImage(img, (VW - dw) / 2, (VH - dh) / 2, dw, dh);
  }

  function drawSprite(img, x, y, opt = {}) {
    if (!img) return;
    const h = opt.h || 280;
    const w = (img.width / img.height) * h;
    ctx.save();
    ctx.translate(x - cam.x, y - cam.y);
    if (opt.flip) ctx.scale(-1, 1);
    const bob = opt.bob || 0;
    ctx.fillStyle = "rgba(18, 10, 6, 0.32)";
    ctx.beginPath();
    ctx.ellipse(0, 6, w * 0.28, Math.max(8, h * 0.04), 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.drawImage(img, -w / 2, -h + bob, w, h);
    ctx.restore();
    return { w, h };
  }

  function follow(x, y, mapW, mapH) {
    cam.x += (x - VW / 2 - cam.x) * 0.08;
    cam.y += (y - VH * 0.62 - cam.y) * 0.08;
    cam.x = Math.max(0, Math.min(mapW - VW, cam.x));
    cam.y = Math.max(0, Math.min(mapH - VH, cam.y));
  }

  function bump(n = 6) {
    shake.mag = Math.max(shake.mag, n);
  }
  function stop(ms = 70) {
    hitstop = Math.max(hitstop, ms / 1000);
  }

  return {
    canvas,
    ctx,
    assets,
    cam,
    VW,
    VH,
    begin,
    end,
    toLocal,
    drawBg,
    drawCover,
    drawSprite,
    follow,
    bump,
    stop,
    get size() {
      return { w: VW, h: VH };
    },
  };
}
