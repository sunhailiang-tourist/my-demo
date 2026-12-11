import { loadAssets } from "./core/assets.js";
import { createEngine } from "./core/engine.js";
import { createInput } from "./core/input.js";
import { TitleScene } from "./scenes/title.js";
import { CreateScene } from "./scenes/create.js";
import { YardScene } from "./scenes/yard.js";
import { FightScene } from "./scenes/fight.js";

const Scenes = { title: TitleScene, create: CreateScene, yard: YardScene, fight: FightScene };

function showError(err) {
  console.error(err);
  const el = document.createElement("div");
  el.style.cssText = "position:fixed;inset:24px;color:#f4e6c8;font:16px/1.5 sans-serif;z-index:9;white-space:pre-wrap";
  el.textContent = "启动失败：\n" + (err && err.stack ? err.stack : err);
  document.body.appendChild(el);
}

loadAssets()
  .then((assets) => {
    const engine = createEngine(assets);
    const input = createInput(engine.canvas, (x, y) => engine.toLocal(x, y));
    let scene = null;
    const api = {
      input,
      extra: {},
      engine,
      go(name, extra = {}) {
        scene?.exit?.();
        api.extra = extra;
        scene = new Scenes[name](engine, api);
        scene.enter();
      },
    };
    api.go("title");
    function frame(now) {
      requestAnimationFrame(frame);
      const { dt } = engine.begin(now);
      scene.update(dt);
      scene.draw();
      engine.end();
      input.endFrame();
    }
    requestAnimationFrame(frame);
  })
  .catch(showError);
