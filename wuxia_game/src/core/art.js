import * as THREE from "three";

const cache = new Map();

function canvasTex(key, w, h, draw) {
  if (cache.has(key)) return cache.get(key);
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.needsUpdate = true;
  cache.set(key, t);
  return t;
}

export function texSky() {
  return canvasTex("sky", 8, 256, (g, w, h) => {
    const grd = g.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, "#3d3558");
    grd.addColorStop(0.38, "#c46a4a");
    grd.addColorStop(0.58, "#f0a060");
    grd.addColorStop(0.78, "#f3d5a8");
    grd.addColorStop(1, "#d8c09a");
    g.fillStyle = grd;
    g.fillRect(0, 0, w, h);
  });
}

export function texDirt() {
  return canvasTex("dirt", 128, 128, (g, w, h) => {
    g.fillStyle = "#c4a57a";
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 700; i++) {
      g.fillStyle = `rgba(${90 + Math.random() * 80},${70 + Math.random() * 50},${40 + Math.random() * 30},${0.12 + Math.random() * 0.2})`;
      g.fillRect(Math.random() * w, Math.random() * h, 1 + Math.random() * 3, 1 + Math.random() * 2);
    }
    g.strokeStyle = "rgba(90,70,40,0.15)";
    for (let i = 0; i < 18; i++) {
      g.beginPath();
      g.moveTo(Math.random() * w, Math.random() * h);
      g.lineTo(Math.random() * w, Math.random() * h);
      g.stroke();
    }
  });
}

export function texPlaster() {
  return canvasTex("plaster", 64, 64, (g, w, h) => {
    g.fillStyle = "#efe6d2";
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 200; i++) {
      g.fillStyle = `rgba(180,160,130,${Math.random() * 0.12})`;
      g.fillRect(Math.random() * w, Math.random() * h, 2, 2);
    }
  });
}

export function texWood() {
  return canvasTex("wood", 64, 128, (g, w, h) => {
    g.fillStyle = "#6b4428";
    g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y++) {
      g.fillStyle = `rgba(30,16,8,${0.04 + (y % 9 === 0 ? 0.18 : 0)})`;
      g.fillRect(0, y, w, 1);
    }
  });
}

export function texRoof() {
  return canvasTex("roof", 64, 64, (g, w, h) => {
    g.fillStyle = "#5a2420";
    g.fillRect(0, 0, w, h);
    g.fillStyle = "#6e2e28";
    for (let y = 0; y < h; y += 8) {
      g.fillRect(0, y, w, 5);
      g.fillStyle = y % 16 ? "#4a1c1a" : "#7a3830";
    }
  });
}

export function texGold() {
  return canvasTex("gold", 32, 32, (g, w, h) => {
    const grd = g.createLinearGradient(0, 0, w, h);
    grd.addColorStop(0, "#f3e0a8");
    grd.addColorStop(0.5, "#c9a227");
    grd.addColorStop(1, "#8a6a18");
    g.fillStyle = grd;
    g.fillRect(0, 0, w, h);
  });
}

export function toonGradient() {
  if (cache.has("grad")) return cache.get("grad");
  const data = new Uint8Array([72, 58, 48, 255, 128, 104, 82, 255, 188, 158, 122, 255, 255, 236, 210, 255]);
  const t = new THREE.DataTexture(data, 4, 1, THREE.RGBAFormat);
  t.minFilter = THREE.NearestFilter;
  t.magFilter = THREE.NearestFilter;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  cache.set("grad", t);
  return t;
}

const outlineMat = new THREE.MeshBasicMaterial({ color: 0x1a1208, side: THREE.BackSide });

export function toon(color, map) {
  return new THREE.MeshToonMaterial({
    color,
    map: map || null,
    gradientMap: toonGradient(),
  });
}

export function lit(geo, color, parent, opts = {}) {
  const mat = toon(color, opts.map);
  if (opts.emissive) {
    mat.emissive = new THREE.Color(opts.emissive);
    mat.emissiveIntensity = opts.em || 0.65;
  }
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = opts.cast !== false;
  m.receiveShadow = opts.recv !== false;
  if (opts.pos) m.position.set(...opts.pos);
  if (opts.rot) m.rotation.set(...opts.rot);
  if (opts.scale) m.scale.set(...opts.scale);
  if (opts.outline !== false) {
    const ol = new THREE.Mesh(geo, outlineMat);
    ol.scale.setScalar(opts.ol || 1.055);
    m.add(ol);
  }
  parent.add(m);
  return m;
}

export function makeSky(world) {
  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(70, 20, 14),
    new THREE.MeshBasicMaterial({ map: texSky(), side: THREE.BackSide, fog: false, depthWrite: false })
  );
  sky.rotation.y = 0.6;
  world.add(sky);
  const sun = new THREE.Mesh(
    new THREE.SphereGeometry(3.2, 12, 12),
    new THREE.MeshBasicMaterial({ color: 0xffc070, fog: false, toneMapped: false })
  );
  sun.position.set(-22, 10, -28);
  world.add(sun);
  return sky;
}

export function makePetals(world, n = 36) {
  const geo = new THREE.PlaneGeometry(0.12, 0.18);
  const mat = new THREE.MeshBasicMaterial({
    color: 0xf2b7b0,
    transparent: true,
    opacity: 0.85,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const list = [];
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(geo, mat);
    m.position.set((Math.random() - 0.5) * 22, 2 + Math.random() * 8, (Math.random() - 0.5) * 22);
    world.add(m);
    list.push({
      m,
      v: 0.35 + Math.random() * 0.55,
      spin: (Math.random() - 0.5) * 2,
      sway: Math.random() * 6,
    });
  }
  return {
    update(dt) {
      for (const p of list) {
        p.m.position.y -= p.v * dt;
        p.m.position.x += Math.sin(p.m.position.y + p.sway) * dt * 0.35;
        p.m.rotation.z += p.spin * dt;
        if (p.m.position.y < 0.1) p.m.position.y = 8 + Math.random() * 3;
      }
    },
  };
}
