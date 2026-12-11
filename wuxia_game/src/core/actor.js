export function createActor({ sprite, x = 0, y = 0, h = 280, speed = 260 }) {
  return {
    sprite,
    x,
    y,
    h,
    speed,
    flip: false,
    anim: "idle",
    t: 0,
    lock: 0,
    hp: 100,
    maxHp: 100,
    sta: 100,
    maxSta: 100,
    facing: 1,
  };
}

export function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

export function moveActor(a, mx, my, dt, bounds) {
  const len = Math.hypot(mx, my);
  if (len < 0.08 || a.lock > 0) {
    if (a.anim === "walk") a.anim = "idle";
    return false;
  }
  a.x += mx * a.speed * dt;
  a.y += my * a.speed * dt;
  if (bounds) {
    a.x = Math.max(bounds.l, Math.min(bounds.r, a.x));
    a.y = Math.max(bounds.t, Math.min(bounds.b, a.y));
  }
  a.flip = mx < 0;
  a.facing = mx < 0 ? -1 : 1;
  a.anim = "walk";
  return true;
}

export function tickActor(a, dt) {
  a.t += dt;
  a.lock = Math.max(0, a.lock - dt);
}

export function bob(a) {
  if (a.anim === "walk") return Math.sin(a.t * 12) * 6;
  if (a.anim === "punch" || a.anim === "elbow") return -8;
  if (a.anim === "kick" || a.anim === "knee") return -4;
  if (a.anim === "hit") return 4;
  if (a.anim === "down") return 18;
  return Math.sin(a.t * 2.2) * 3;
}
