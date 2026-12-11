import { createActor, bob, tickActor } from "../core/actor.js";
import { drawVignette, drawTitle, drawPanel, drawText, drawButtons } from "../core/ui.js";

export class TitleScene {
  constructor(engine, api) {
    this.engine = engine;
    this.api = api;
  }

  enter() {
    this.api.input.allowJoy = false;
    this.male = createActor({ sprite: "male", x: 640, y: 780, h: 420 });
    this.female = createActor({ sprite: "female", x: 980, y: 780, h: 420 });
    this.female.flip = true;
  }

  update(dt) {
    tickActor(this.male, dt);
    tickActor(this.female, dt);
    const { w, h } = this.engine.size;
    this.api.input.setButtons([{ id: "start", label: "开启此生", x: (w - 260) / 2, y: h * 0.8, w: 260, h: 58, kind: "bar" }]);
    if (this.api.input.pressed("start") || this.api.input.keyPressed("enter") || this.api.input.keyPressed(" ")) {
      this.api.go("create");
    }
  }

  draw() {
    const e = this.engine;
    const { ctx } = e;
    const { w, h } = e.size;
    e.cam.x = 0;
    e.cam.y = 0;
    e.drawCover("title");
    e.drawSprite(e.assets.char("male"), this.male.x, this.male.y, { h: this.male.h, bob: bob(this.male) });
    e.drawSprite(e.assets.char("female"), this.female.x, this.female.y, { h: this.female.h, flip: true, bob: bob(this.female) });
    drawVignette(ctx, w, h);
    drawTitle(ctx, w, "凡  骨", "一介凡人 · 一命江湖");
    drawPanel(ctx, w / 2 - 260, 168, 520, 58);
    drawText(ctx, "只选男女，出身天定。一命江湖，死了才是完。", w / 2, 204, {
      align: "center",
      size: 15,
    });
    drawButtons(ctx, this.api.input.buttons);
  }

  exit() {}
}
