import { createActor, dist, moveActor, tickActor, bob } from "../core/actor.js";
import { layoutInteract } from "../core/input.js";
import { drawVignette, drawJoystick, drawButtons, drawBars, drawDialog, drawText, drawPanel } from "../core/ui.js";
import { ageUp } from "../game/state.js";

const MAP = { w: 2400, h: 1350 };

export class YardScene {
  constructor(engine, api) {
    this.engine = engine;
    this.api = api;
    this.life = api.extra.life;
    this.dialog = null;
    this.playWalk = 0;
  }

  enter() {
    this.api.input.allowJoy = true;
    const child = this.life.gender === "female" ? "child_female" : "child_male";
    this.player = createActor({ sprite: child, x: 1200, y: 900, h: 220, speed: 280 });
    this.player.maxHp = this.life.maxHp;
    this.player.hp = this.life.hp;
    this.player.maxSta = this.life.maxSta;
    this.player.sta = this.life.sta;
    this.mother = createActor({ sprite: "mother", x: 900, y: 760, h: 300 });
    this.bully = createActor({ sprite: "bully", x: 1680, y: 1080, h: 230 });
    this.life.age = Math.max(4, this.life.age);
  }

  nearest() {
    if (dist(this.player, this.mother) < 140) return "parent";
    if (dist(this.player, this.bully) < 140) return "bully";
    if (Math.hypot(this.player.x - 1200, this.player.y - 1180) < 160) return "gate";
    return null;
  }

  update(dt) {
    const { input } = this.api;
    const { w, h } = this.engine.size;
    tickActor(this.player, dt);
    tickActor(this.mother, dt);
    tickActor(this.bully, dt);
    if (!this.dialog) {
      const mv = input.moveVec();
      const walked = moveActor(this.player, mv.x, mv.z, dt, { l: 180, r: 2220, t: 680, b: 1260 });
      if (walked) {
        this.playWalk += dt;
        if (this.playWalk > 2.8 && this.life.age < 8) {
          this.playWalk = 0;
          ageUp(this.life, 8);
        }
      }
    }
    this.engine.follow(this.player.x, this.player.y - 40, MAP.w, MAP.h);
    this.near = this.dialog ? null : this.nearest();
    if (this.dialog) {
      input.setButtons([{ id: "use", label: "往下听", x: (w - 200) / 2, y: h - 90, w: 200, h: 48, kind: "bar" }]);
      if (input.pressed("use") || input.keyPressed("e") || input.keyPressed(" ")) this.advanceDialog();
    } else {
      const label = this.near === "parent" ? "交谈" : this.near === "bully" ? "上前" : this.near === "gate" ? "出门" : "";
      input.setButtons(label ? layoutInteract(w, h, label) : []);
      if ((input.pressed("use") || input.keyPressed("e")) && this.near) this.startInteract();
    }
  }

  startInteract() {
    if (this.near === "parent") {
      this.life.flags.parent = true;
      this.dialog = {
        name: "娘",
        lines: [
          `${this.life.name}，院子里跑也成，别把灶上的火撞翻了。`,
          `你抓周抓的是「${this.life.grabName}」。${this.life.grabHint}`,
          this.life.age < 7 ? "再大一点，才准你出这道门。" : "门开着。外面的人，不认你是谁家的孩子。",
        ],
        i: 0,
      };
    } else if (this.near === "bully") {
      this.dialog = {
        name: "里巷孩童",
        lines: this.life.flags.bully ? ["哼。等我哥回来。"] : ["农户的野种也配在这儿玩？", "你要是还手，我哥在路口等你。"],
        i: 0,
        after: "bully",
      };
    } else if (this.near === "gate") {
      if (this.life.age < 7) this.dialog = { name: this.life.name, lines: ["门栓比我还高。再长一长。"], i: 0 };
      else this.api.go("fight", { life: this.life });
    }
  }

  advanceDialog() {
    this.dialog.i += 1;
    if (this.dialog.i >= this.dialog.lines.length) {
      if (this.dialog.after === "bully") this.life.flags.bully = true;
      this.dialog = null;
      ageUp(this.life, 8);
    }
  }

  draw() {
    const e = this.engine;
    const { ctx } = e;
    const { w, h } = e.size;
    e.drawBg("yard", MAP.w, MAP.h);
    const sprites = [
      this.mother,
      this.bully,
      this.player,
    ].sort((a, b) => a.y - b.y);
    for (const s of sprites) {
      e.drawSprite(e.assets.char(s.sprite), s.x, s.y, { h: s.h, flip: s.flip, bob: bob(s) });
    }
    drawVignette(ctx, w, h);
    drawPanel(ctx, 24, 18, 300, 92);
    drawText(ctx, `${this.life.name} · ${this.life.clan}${this.life.originName}`, 40, 48, { size: 18, weight: 700 });
    drawText(ctx, `${Math.floor(this.life.age)} 岁  根骨${this.life.bone}  悟性${this.life.wit}`, 40, 74, { size: 14 });
    drawText(ctx, `抓周：${this.life.grabName}`, 40, 96, { size: 14, color: "#e8c478" });
    drawBars(ctx, 24, 128, this.player);
    if (this.life.age < 7) {
      drawText(ctx, "在院子里跑、跟人说话。满七岁才能出门。", w / 2, 40, { align: "center", size: 14 });
    }
    if (this.dialog) drawDialog(ctx, w, h, this.dialog.name, this.dialog.lines[this.dialog.i]);
    drawJoystick(ctx, this.api.input);
    drawButtons(ctx, this.api.input.buttons);
  }

  exit() {}
}
