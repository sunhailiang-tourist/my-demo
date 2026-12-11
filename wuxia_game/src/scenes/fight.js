import { createActor, dist, moveActor, tickActor, bob } from "../core/actor.js";
import { layoutCombat } from "../core/input.js";
import { createFighter, tryMove, tickFighter, resolveHit } from "../game/combat.js";
import { injure } from "../game/state.js";
import { drawVignette, drawJoystick, drawButtons, drawBars, drawDialog, drawText, drawPanel } from "../core/ui.js";

export class FightScene {
  constructor(engine, api) {
    this.engine = engine;
    this.api = api;
    this.life = api.extra.life;
    this.floats = [];
    this.over = null;
    this.intro = true;
    this.introT = 0;
    this.aiT = 0;
  }

  enter() {
    this.api.input.allowJoy = true;
    this.engine.cam.x = 0;
    this.engine.cam.y = 0;
    const spr = this.life.gender === "female" ? "female" : "male";
    this.player = createActor({ sprite: spr, x: 520, y: 740, h: 340, speed: 300 });
    this.player.maxHp = this.life.maxHp;
    this.player.hp = Math.max(30, this.life.hp);
    this.player.maxSta = this.life.maxSta;
    this.player.sta = this.life.maxSta;
    this.enemy = createActor({ sprite: "bandit", x: 1080, y: 740, h: 340, speed: 220 });
    this.enemy.flip = true;
    this.enemy.facing = -1;
    this.enemy.maxHp = 88 + this.life.bone;
    this.enemy.hp = this.enemy.maxHp;
    this.pf = createFighter(this.player);
    this.ef = createFighter(this.enemy);
  }

  float(who, text, color) {
    this.floats.push({ x: who.x, y: who.y - who.h, text, color, t: 0, life: 0.8 });
  }

  update(dt) {
    const input = this.api.input;
    const { w, h } = this.engine.size;
    this.floats.forEach((f) => (f.t += dt));
    this.floats = this.floats.filter((f) => f.t < f.life);
    tickActor(this.player, dt);
    tickActor(this.enemy, dt);

    if (this.intro) {
      this.introT += dt;
      input.setButtons([{ id: "use", label: "接招", x: (w - 200) / 2, y: h - 90, w: 200, h: 52, kind: "bar" }]);
      if (input.pressed("use") || this.introT > 6) this.intro = false;
      return;
    }
    if (this.over) {
      input.setButtons([{ id: "use", label: this.over === "win" ? "回院子" : "撑着回去", x: (w - 220) / 2, y: h - 90, w: 220, h: 52, kind: "bar" }]);
      if (input.pressed("use")) this.api.go("yard", { life: this.life });
      return;
    }

    input.setButtons(layoutCombat(w, h));
    const mv = input.moveVec();
    if (this.pf.busy <= 0 && this.pf.stun <= 0 && this.pf.exhausted <= 0) {
      moveActor(this.player, mv.x, mv.z * 0.45, dt, { l: 180, r: 1420, t: 640, b: 820 });
    }
    for (const [id, key] of [
      ["punch", "j"],
      ["kick", "k"],
      ["elbow", "u"],
      ["knee", "i"],
    ]) {
      if (input.pressed(id) || input.keyPressed(key)) {
        const r = tryMove(this.pf, id);
        if (r === "exhausted") this.float(this.player, "耗尽", "#d2a84a");
      }
    }

    this.aiT -= dt;
    const d = dist(this.player, this.enemy);
    if (this.ef.busy <= 0 && this.ef.stun <= 0 && this.ef.exhausted <= 0) {
      const dir = Math.sign(this.player.x - this.enemy.x) || 1;
      if (d > 120) moveActor(this.enemy, dir, 0, dt, { l: 180, r: 1420, t: 640, b: 820 });
      else if (this.aiT <= 0) {
        this.enemy.flip = dir < 0;
        this.enemy.facing = dir;
        tryMove(this.ef, d < 80 && Math.random() < 0.5 ? "elbow" : Math.random() < 0.55 ? "punch" : "kick");
        this.aiT = 0.55 + Math.random() * 0.45;
      }
    }

    const hitP = tickFighter(this.pf, dt);
    const hitE = tickFighter(this.ef, dt);
    if (hitP) this.apply(this.pf, this.ef, hitP);
    if (hitE) this.apply(this.ef, this.pf, hitE);

    if (this.enemy.hp <= 0 && !this.over) {
      this.over = "win";
      this.life.bone += 1;
      this.life.hp = this.player.hp;
    }
    if (this.player.hp <= 0 && !this.over) {
      this.over = "lose";
      injure(this.life, 2);
    }
  }

  apply(atk, def, move) {
    const d = dist(atk.actor, def.actor);
    atk.actor.facing = def.actor.x >= atk.actor.x ? 1 : -1;
    atk.actor.flip = atk.actor.facing < 0;
    const r = resolveHit(atk, def, move, d);
    if (r.kind === "whiff") this.float(atk.actor, r.text, "#d2a84a");
    if (r.kind === "hit") {
      this.float(def.actor, `${move.name} ${r.dmg}`, "#f4e6c8");
      this.engine.stop(move.close ? 95 : 70);
      this.engine.bump(move.close ? 10 : 6);
    }
  }

  draw() {
    const e = this.engine;
    const { ctx } = e;
    const { w, h } = e.size;
    e.drawCover("fight");
    const order = [this.player, this.enemy].sort((a, b) => a.y - b.y);
    for (const s of order) {
      e.drawSprite(e.assets.char(s.sprite), s.x, s.y, { h: s.h, flip: s.flip, bob: bob(s) });
    }
    drawVignette(ctx, w, h);
    drawPanel(ctx, 24, 16, 250, 78);
    drawText(ctx, this.life.name, 40, 44, { size: 18, weight: 700 });
    drawBars(ctx, 24, 58, this.player);
    drawPanel(ctx, w - 274, 16, 250, 78);
    drawText(ctx, "里巷恶少", w - 40, 44, { size: 18, weight: 700, align: "right" });
    drawBars(ctx, w - 274, 58, this.enemy);
    for (const f of this.floats) {
      ctx.save();
      ctx.globalAlpha = 1 - f.t / f.life;
      ctx.fillStyle = f.color;
      ctx.font = "700 20px PingFang SC, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(f.text, f.x, f.y - f.t * 50);
      ctx.restore();
    }
    if (this.intro) drawDialog(ctx, w, h, "里巷恶少", "小路是我家的。肘膝贴身才有用，远了就是空摆。");
    if (this.over === "win") drawDialog(ctx, w, h, this.life.name, "他倒了。这一拳是自己的。");
    if (this.over === "lose") drawDialog(ctx, w, h, "路人", "孩子还活着，只是根基震伤了。死了才是完，重伤还能熬。");
    if (!this.intro && !this.over) {
      drawText(ctx, "远了肘膝会空 · 体能耗尽站不住", w / 2, 36, { align: "center", size: 14 });
    }
    drawJoystick(ctx, this.api.input);
    drawButtons(ctx, this.api.input.buttons);
  }

  exit() {}
}
