export function createInput(canvas, toLocal) {
  const keys = new Set();
  const justKeys = new Set();
  const pointers = new Map();
  let tap = null;
  let allowJoy = false;
  let joystick = { active: false, id: null, ox: 0, oy: 0, x: 0, y: 0, dx: 0, dy: 0 };
  const buttons = [];

  addEventListener("keydown", (e) => {
    const k = e.key.toLowerCase();
    if (!keys.has(k)) justKeys.add(k);
    keys.add(k);
    if (["arrowup", "arrowdown", "arrowleft", "arrowright", " "].includes(e.key.toLowerCase())) e.preventDefault();
  });
  addEventListener("keyup", (e) => keys.delete(e.key.toLowerCase()));

  function pos(e) {
    const t = e.touches ? e.touches[0] || e.changedTouches[0] : e;
    const p = toLocal ? toLocal(t.clientX, t.clientY) : { x: t.clientX, y: t.clientY };
    return { x: p.x, y: p.y, id: t.identifier ?? "mouse" };
  }

  function down(e) {
    const p = pos(e);
    pointers.set(p.id, p);
    const hitBtn = buttons.find((b) => b.enable !== false && inside(p.x, p.y, b));
    if (hitBtn) {
      hitBtn._held = true;
      hitBtn._pressed = true;
      return;
    }
    if (allowJoy && p.x < 720) {
      joystick = { active: true, id: p.id, ox: p.x, oy: p.y, x: p.x, y: p.y, dx: 0, dy: 0 };
    } else {
      tap = { x: p.x, y: p.y, t: performance.now() };
    }
  }

  function move(e) {
    const p = pos(e);
    pointers.set(p.id, p);
    if (joystick.active && p.id === joystick.id) {
      const max = 54;
      let dx = p.x - joystick.ox;
      let dy = p.y - joystick.oy;
      const len = Math.hypot(dx, dy) || 1;
      if (len > max) {
        dx = (dx / len) * max;
        dy = (dy / len) * max;
      }
      joystick.x = joystick.ox + dx;
      joystick.y = joystick.oy + dy;
      joystick.dx = dx / max;
      joystick.dy = dy / max;
    }
  }

  function up(e) {
    const p = pos(e);
    pointers.delete(p.id);
    buttons.forEach((b) => {
      if (b._held) b._held = false;
    });
    if (joystick.id === p.id) {
      joystick.active = false;
      joystick.dx = 0;
      joystick.dy = 0;
    }
  }

    canvas.addEventListener("pointerdown", (e) => {
      canvas.setPointerCapture?.(e.pointerId);
      down(e);
    });
  canvas.addEventListener("pointermove", move);
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());

  function inside(x, y, b) {
    return x >= b.x && y >= b.y && x <= b.x + b.w && y <= b.y + b.h;
  }

  function consumeTap() {
    const t = tap;
    tap = null;
    return t;
  }

  function pressed(id) {
    const b = buttons.find((x) => x.id === id);
    return !!(b && b._pressed);
  }

  function held(id) {
    const b = buttons.find((x) => x.id === id);
    return !!(b && b._held);
  }

  function endFrame() {
    buttons.forEach((b) => {
      b._pressed = false;
    });
    justKeys.clear();
    tap = null;
  }

  function setButtons(list) {
    const merged = list.map((b) => {
      const old = buttons.find((x) => x.id === b.id);
      return { ...b, _pressed: !!(old && old._pressed), _held: !!(old && old._held) };
    });
    buttons.splice(0, buttons.length, ...merged);
  }

  function moveVec() {
    let x = joystick.dx;
    let z = joystick.dy;
    if (keys.has("a") || keys.has("arrowleft")) x -= 1;
    if (keys.has("d") || keys.has("arrowright")) x += 1;
    if (keys.has("w") || keys.has("arrowup")) z -= 1;
    if (keys.has("s") || keys.has("arrowdown")) z += 1;
    const len = Math.hypot(x, z);
    if (len > 1) {
      x /= len;
      z /= len;
    }
    return { x, z, active: len > 0.08 };
  }

  function keyPressed(code) {
    return justKeys.has(code);
  }

  return {
    consumeTap,
    pressed,
    held,
    endFrame,
    setButtons,
    moveVec,
    joystick,
    buttons,
    keyPressed,
    keys,
    set allowJoy(v) {
      allowJoy = v;
    },
  };
}

export function layoutCombat(w, h) {
  const s = Math.min(w, h);
  const r = Math.max(44, s * 0.072);
  const baseX = w - r * 3.4 - 24;
  const baseY = h - r * 3.2 - 18;
  return [
    { id: "punch", label: "拳", x: baseX + r * 1.85, y: baseY + r * 1.7, w: r * 1.35, h: r * 1.35, kind: "round" },
    { id: "kick", label: "脚", x: baseX + r * 0.15, y: baseY + r * 1.7, w: r * 1.15, h: r * 1.15, kind: "round" },
    { id: "elbow", label: "肘", x: baseX + r * 1.95, y: baseY + 0.05 * r, w: r * 1.1, h: r * 1.1, kind: "round" },
    { id: "knee", label: "膝", x: baseX + r * 0.25, y: baseY + 0.05 * r, w: r * 1.1, h: r * 1.1, kind: "round" },
  ];
}

export function layoutInteract(w, h, label = "交谈") {
  const bw = Math.min(220, w * 0.28);
  const bh = 56;
  return [{ id: "use", label, x: (w - bw) / 2, y: h - bh - 28, w: bw, h: bh, kind: "bar" }];
}
