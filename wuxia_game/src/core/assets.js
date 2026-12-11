const BASE = "./assets/";

export async function loadAssets() {
  const man = await fetch(BASE + "manifest.json").then((r) => r.json());
  const images = new Map();

  async function load(rel) {
    if (images.has(rel)) return images.get(rel);
    const img = new Image();
    img.src = BASE + rel;
    await img.decode();
    images.set(rel, img);
    return img;
  }

  const jobs = [];
  const walk = (obj) => {
    for (const v of Object.values(obj)) {
      if (typeof v === "string" && v.endsWith(".png")) jobs.push(load(v));
      else if (v && typeof v === "object" && !Array.isArray(v) && !("w" in v)) walk(v);
    }
  };
  walk(man);
  await Promise.all(jobs);

  return {
    man,
    img(rel) {
      return images.get(rel);
    },
    bg(id) {
      return images.get(man.bg[id]);
    },
    char(id) {
      return images.get(man.char[id]);
    },
    item(tag) {
      return images.get(man.item[tag] || man.item.farm);
    },
  };
}
