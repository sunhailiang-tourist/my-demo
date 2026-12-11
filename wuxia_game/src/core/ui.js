const FONT = '"PingFang SC","Heiti SC","Noto Sans SC","Microsoft YaHei",sans-serif';

export function drawVignette(ctx, w, h) {
  const g = ctx.createRadialGradient(w / 2, h * 0.45, h * 0.18, w / 2, h * 0.45, h * 0.9);
  g.addColorStop(0, "rgba(0,0,0,0)");
  g.addColorStop(1, "rgba(20,10,8,0.38)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
}

export function drawJoystick(ctx, input) {
  const j = input.joystick;
  if (!j.active) return;
  ctx.save();
  ctx.beginPath();
  ctx.arc(j.ox, j.oy, 56, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(20,14,10,0.28)";
  ctx.fill();
  ctx.strokeStyle = "rgba(240,220,180,0.45)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(j.x, j.y, 22, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(240,220,180,0.7)";
  ctx.fill();
  ctx.restore();
}

export function drawButtons(ctx, buttons) {
  for (const b of buttons) {
    ctx.save();
    const on = b._held;
    if (b.kind === "round") {
      const r = b.w / 2;
      const cx = b.x + r;
      const cy = b.y + r;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = on ? "rgba(180,60,48,0.88)" : "rgba(22,16,12,0.62)";
      ctx.fill();
      ctx.strokeStyle = "rgba(232,196,120,0.85)";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = "#f6ead2";
      ctx.font = `600 ${Math.floor(r * 0.55)}px ${FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(b.label, cx, cy + 1);
    } else {
      roundRect(ctx, b.x, b.y, b.w, b.h, 10);
      ctx.fillStyle = on ? "rgba(180,60,48,0.9)" : "rgba(22,16,12,0.72)";
      ctx.fill();
      ctx.strokeStyle = "rgba(232,196,120,0.8)";
      ctx.stroke();
      ctx.fillStyle = "#f6ead2";
      ctx.font = `600 18px ${FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(b.label, b.x + b.w / 2, b.y + b.h / 2 + 1);
    }
    ctx.restore();
  }
}

export function drawTitle(ctx, w, title, sub) {
  ctx.save();
  ctx.textAlign = "center";
  ctx.font = `700 62px ${FONT}`;
  ctx.lineWidth = 10;
  ctx.strokeStyle = "rgba(18,10,8,0.85)";
  ctx.strokeText(title, w / 2, 92);
  ctx.fillStyle = "#f7e4b8";
  ctx.fillText(title, w / 2, 92);
  ctx.fillStyle = "#c9a227";
  ctx.font = `600 18px ${FONT}`;
  ctx.fillText("—  ·  —", w / 2, 118);
  if (sub) {
    ctx.font = `400 16px ${FONT}`;
    ctx.fillStyle = "rgba(244,230,200,0.86)";
    ctx.fillText(sub, w / 2, 142);
  }
  ctx.restore();
}

export function drawPanel(ctx, x, y, w, h) {
  ctx.save();
  roundRect(ctx, x, y, w, h, 12);
  ctx.fillStyle = "rgba(18,12,10,0.62)";
  ctx.fill();
  ctx.strokeStyle = "rgba(232,196,120,0.55)";
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.strokeStyle = "rgba(232,196,120,0.2)";
  ctx.strokeRect(x + 6, y + 6, w - 12, h - 12);
  ctx.restore();
}

export function drawText(ctx, text, x, y, opt = {}) {
  ctx.save();
  ctx.fillStyle = opt.color || "#f4e6c8";
  ctx.font = `${opt.weight || 500} ${opt.size || 16}px ${FONT}`;
  ctx.textAlign = opt.align || "left";
  ctx.textBaseline = opt.base || "alphabetic";
  ctx.fillText(text, x, y);
  ctx.restore();
}

export function drawBars(ctx, x, y, actor) {
  bar(ctx, x, y, 180, 10, actor.hp / actor.maxHp, "#b43c32", "气血");
  bar(ctx, x, y + 18, 180, 10, actor.sta / actor.maxSta, "#d2a84a", "体能");
}

function bar(ctx, x, y, w, h, t, color, label) {
  ctx.save();
  ctx.font = `500 11px ${FONT}`;
  ctx.fillStyle = "#f4e6c8";
  ctx.fillText(label, x, y - 3);
  ctx.fillStyle = "rgba(0,0,0,0.45)";
  ctx.fillRect(x + 36, y - 10, w, h);
  ctx.fillStyle = color;
  ctx.fillRect(x + 36, y - 10, w * Math.max(0, Math.min(1, t)), h);
  ctx.restore();
}

export function drawDialog(ctx, w, h, name, text) {
  const boxH = 110;
  drawPanel(ctx, 40, h - boxH - 18, w - 80, boxH);
  drawText(ctx, name, 64, h - boxH + 12, { size: 16, weight: 700, color: "#e8c478" });
  wrapText(ctx, text, 64, h - boxH + 42, w - 128, 22);
}

export function drawFloats(ctx, engine, list) {
  for (const f of list) {
    const p = engine.project(f.pos);
    ctx.save();
    ctx.globalAlpha = Math.max(0, 1 - f.t / f.life);
    ctx.fillStyle = f.color || "#f4e6c8";
    ctx.font = `700 18px ${FONT}`;
    ctx.textAlign = "center";
    ctx.fillText(f.text, p.x, p.y - f.t * 40);
    ctx.restore();
  }
}

export function wrapText(ctx, text, x, y, max, lh) {
  ctx.save();
  ctx.font = `400 16px ${FONT}`;
  ctx.fillStyle = "#f4e6c8";
  let line = "";
  for (const ch of text) {
    const test = line + ch;
    if (ctx.measureText(test).width > max) {
      ctx.fillText(line, x, y);
      line = ch;
      y += lh;
    } else line = test;
  }
  ctx.fillText(line, x, y);
  ctx.restore();
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

export { FONT };
