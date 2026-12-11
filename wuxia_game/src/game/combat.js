export const MOVES = {
  punch: { id: "punch", name: "拳", range: 110, dmg: 8, sta: 7, wind: 0.1, active: 0.12, rec: 0.28, stun: 0.14, knock: 28 },
  kick: { id: "kick", name: "脚", range: 150, dmg: 12, sta: 10, wind: 0.16, active: 0.14, rec: 0.4, stun: 0.16, knock: 40 },
  elbow: { id: "elbow", name: "肘", range: 72, dmg: 16, sta: 12, wind: 0.09, active: 0.1, rec: 0.42, stun: 0.22, knock: 22, close: true },
  knee: { id: "knee", name: "膝", range: 70, dmg: 18, sta: 14, wind: 0.12, active: 0.12, rec: 0.46, stun: 0.2, knock: 26, close: true },
};

export function createFighter(actor) {
  return {
    actor,
    busy: 0,
    stun: 0,
    down: 0,
    attacking: null,
    wind: 0,
    active: 0,
    rec: 0,
    hitDone: false,
    exhausted: 0,
  };
}

export function tryMove(f, moveId) {
  if (f.busy > 0 || f.stun > 0 || f.down > 0 || f.exhausted > 0) return false;
  if (f.actor.sta < 4) {
    f.exhausted = 1.4;
    f.actor.anim = "hit";
    f.actor.lock = 1.4;
    return "exhausted";
  }
  const mv = MOVES[moveId];
  f.attacking = mv;
  f.wind = mv.wind;
  f.active = 0;
  f.rec = 0;
  f.hitDone = false;
  f.busy = mv.wind + mv.active + mv.rec;
  f.actor.sta = Math.max(0, f.actor.sta - mv.sta);
  f.actor.anim = moveId;
  f.actor.lock = f.busy;
  return true;
}

export function tickFighter(f, dt) {
  f.busy = Math.max(0, f.busy - dt);
  f.stun = Math.max(0, f.stun - dt);
  f.down = Math.max(0, f.down - dt);
  f.exhausted = Math.max(0, f.exhausted - dt);
  if (!f.attacking) {
    f.actor.sta = Math.min(f.actor.maxSta, f.actor.sta + dt * 18);
    return null;
  }
  if (f.wind > 0) {
    f.wind -= dt;
    if (f.wind <= 0) f.active = f.attacking.active;
    return null;
  }
  if (f.active > 0) {
    f.active -= dt;
    if (!f.hitDone) {
      f.hitDone = true;
      return f.attacking;
    }
    if (f.active <= 0) f.rec = f.attacking.rec;
    return null;
  }
  if (f.rec > 0) {
    f.rec -= dt;
    if (f.rec <= 0) f.attacking = null;
  }
  return null;
}

export function resolveHit(attacker, defender, move, dist) {
  if (move.close && dist > move.range) return { kind: "whiff", text: "够不着" };
  if (dist > move.range) return { kind: "miss" };
  defender.actor.hp = Math.max(0, defender.actor.hp - move.dmg);
  defender.stun = move.stun;
  defender.busy = Math.max(defender.busy, move.stun);
  defender.attacking = null;
  defender.actor.anim = defender.actor.hp <= 0 ? "down" : "hit";
  defender.actor.lock = move.stun;
  if (defender.actor.hp <= 0) defender.down = 99;
  defender.actor.x += attacker.actor.facing * move.knock;
  return { kind: "hit", dmg: move.dmg };
}
