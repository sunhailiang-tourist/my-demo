import { ORIGINS, pickOrigin, pickGrabItems, randomName } from "../data/content.js";
import { createLife } from "../game/state.js";
import { createActor, bob, tickActor } from "../core/actor.js";
import { drawVignette, drawTitle, drawPanel, drawText, drawButtons, drawDialog } from "../core/ui.js";

export class CreateScene {
  constructor(engine, api) {
    this.engine = engine;
    this.api = api;
    this.phase = "gender";
    this.gender = "male";
    this.origin = null;
    this.items = [];
    this.picked = null;
    this.spinT = 0;
    this.revealed = false;
    this.name = "";
  }

  enter() {
    this.api.input.allowJoy = false;
    this.engine.cam.x = 0;
    this.engine.cam.y = 0;
    this.male = createActor({ sprite: "male", x: 560, y: 760, h: 400 });
    this.female = createActor({ sprite: "female", x: 1040, y: 760, h: 400 });
    this.baby = createActor({ sprite: "baby", x: 800, y: 560, h: 160 });
    this.phase = "gender";
  }

  update(dt) {
    const input = this.api.input;
    const { w, h } = this.engine.size;
    const tap = input.consumeTap();
    tickActor(this.male, dt);
    tickActor(this.female, dt);
    tickActor(this.baby, dt);

    if (this.phase === "gender") {
      if (tap) this.gender = tap.x < w / 2 ? "male" : "female";
      input.setButtons([{ id: "ok", label: this.gender === "male" ? "选他" : "选她", x: (w - 220) / 2, y: h - 100, w: 220, h: 54, kind: "bar" }]);
      if (input.pressed("ok")) {
        this.origin = pickOrigin();
        this.phase = "origin";
        this.spinT = 0;
        this.revealed = false;
      }
    } else if (this.phase === "origin") {
      this.spinT += dt;
      if (this.spinT > 1.6) this.revealed = true;
      input.setButtons(this.revealed ? [{ id: "ok", label: "认命", x: (w - 220) / 2, y: h - 100, w: 220, h: 54, kind: "bar" }] : []);
      if (input.pressed("ok")) {
        this.items = pickGrabItems(this.origin.id, 10);
        this.picked = null;
        this.phase = "grab";
        this.crawl = 0;
      }
    } else if (this.phase === "grab") {
      this.layoutItems();
      if (tap && !this.picked) {
        let best = null;
        let bestD = 70;
        for (const it of this.items) {
          const d = Math.hypot(it.px - tap.x, it.py - tap.y);
          if (d < bestD) {
            bestD = d;
            best = it;
          }
        }
        if (best) {
          this.picked = best;
          this.crawl = 0.01;
        }
      }
      if (this.picked && this.crawl > 0 && this.crawl < 1) {
        this.crawl = Math.min(1, this.crawl + dt * 1.3);
        this.baby.x = 800 + (this.picked.px - 800) * this.crawl * 0.55;
        this.baby.y = 560 + (this.picked.py - 560) * this.crawl * 0.35;
      }
      if (this.crawl >= 1) {
        this.phase = "named";
        this.name = randomName(this.gender);
      }
      input.setButtons([]);
    } else {
      input.setButtons([
        { id: "rename", label: "换个名字", x: w / 2 - 250, y: h - 100, w: 170, h: 54, kind: "bar" },
        { id: "ok", label: "就这个", x: w / 2 + 40, y: h - 100, w: 170, h: 54, kind: "bar" },
      ]);
      if (input.pressed("rename")) this.name = randomName(this.gender);
      if (input.pressed("ok")) {
        const life = createLife(this.gender, this.origin, this.picked);
        life.name = this.name;
        this.api.go("yard", { life });
      }
    }
  }

  layoutItems() {
    this.items.forEach((it, i) => {
      const ang = (i / this.items.length) * Math.PI * 2 - Math.PI / 2;
      it.px = 800 + Math.cos(ang) * 340;
      it.py = 530 + Math.sin(ang) * 150;
    });
  }

  draw() {
    const e = this.engine;
    const { ctx } = e;
    const { w, h } = e.size;
    if (this.phase === "gender" || this.phase === "origin") e.drawCover("gender");
    else e.drawCover("grab");

    if (this.phase === "gender") {
      e.drawSprite(e.assets.char("male"), this.male.x, this.male.y, { h: this.male.h, bob: bob(this.male) });
      e.drawSprite(e.assets.char("female"), this.female.x, this.female.y, { h: this.female.h, flip: true, bob: bob(this.female) });
      ctx.save();
      ctx.strokeStyle = "#e8c478";
      ctx.lineWidth = 4;
      const ringX = this.gender === "male" ? this.male.x : this.female.x;
      ctx.beginPath();
      ctx.ellipse(ringX, 790, 90, 18, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    if (this.phase === "grab" || this.phase === "named") {
      e.drawSprite(e.assets.char("baby"), this.baby.x, this.baby.y, { h: 150, bob: bob(this.baby) });
      this.layoutItems();
      for (const it of this.items) {
        const img = e.assets.item(it.tag);
        const s = this.picked && this.picked.id === it.id ? 92 : 74;
        ctx.drawImage(img, it.px - s / 2, it.py - s / 2, s, s);
        ctx.fillStyle = this.picked && this.picked.id === it.id ? "#e8c478" : "#f4e6c8";
        ctx.font = "600 14px PingFang SC, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(it.name, it.px, it.py + 52);
      }
    }

    drawVignette(ctx, w, h);
    if (this.phase === "gender") {
      drawTitle(ctx, w, "此身何属", "这一世，只选男女");
      drawText(ctx, "男", w * 0.35, 160, { align: "center", size: 22, weight: 700 });
      drawText(ctx, "女", w * 0.65, 160, { align: "center", size: 22, weight: 700 });
    }
    if (this.phase === "origin") {
      drawTitle(ctx, w, "命运无常", "出身不是你选的");
      if (this.revealed) {
        drawPanel(ctx, w / 2 - 260, 360, 520, 120);
        drawText(ctx, `${this.origin.clan} · ${this.origin.name}`, w / 2, 412, { align: "center", size: 28, weight: 700, color: "#e8c478" });
        drawText(ctx, this.origin.hint, w / 2, 452, { align: "center", size: 16 });
      } else {
        drawText(ctx, "命盘转动……", w / 2, 430, { align: "center", size: 22, color: "#e8c478" });
      }
    }
    if (this.phase === "grab") drawTitle(ctx, w, "抓 周", "点桌上的物件，宝宝会爬过去拿");
    if (this.phase === "named") {
      drawTitle(ctx, w, "赐 名", "");
      drawDialog(ctx, w, h, this.name, `抓到了「${this.picked.name}」。${this.picked.hint}`);
    }
    drawButtons(ctx, this.api.input.buttons);
  }

  exit() {}
}
