import * as THREE from "three";
import { lit, toon, texDirt, texPlaster, texWood, texRoof, texGold, makeSky, makePetals } from "./art.js";

export function dressWorld(world) {
  makeSky(world);
  return makePetals(world);
}

export function makeGround(world, size = 48) {
  const g = new THREE.Mesh(
    new THREE.CircleGeometry(size * 0.55, 48),
    toon(0xcbb089, texDirt())
  );
  g.rotation.x = -Math.PI / 2;
  g.receiveShadow = true;
  world.add(g);
  const path = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.05, size * 0.42), toon(0xb08a62));
  path.position.y = 0.03;
  path.receiveShadow = true;
  world.add(path);
  for (let i = 0; i < 10; i++) {
    const slab = new THREE.Mesh(
      new THREE.BoxGeometry(1.1 + Math.random() * 0.4, 0.07, 0.7),
      toon(0xa89070)
    );
    slab.position.set((Math.random() - 0.5) * 10, 0.04, (Math.random() - 0.5) * 12);
    slab.rotation.y = Math.random();
    slab.receiveShadow = true;
    world.add(slab);
  }
  return g;
}

export function makeHouse(world, x, z) {
  const g = new THREE.Group();
  g.position.set(x, 0, z);
  lit(new THREE.BoxGeometry(7.2, 0.45, 5.6), 0x5a4030, g, { pos: [0, 0.22, 0], map: texWood() });
  lit(new THREE.BoxGeometry(6.4, 3.1, 4.6), 0xefe6d2, g, { pos: [0, 1.95, 0], map: texPlaster() });
  for (const sx of [-3.0, 3.0]) {
    lit(new THREE.CylinderGeometry(0.16, 0.18, 3.2, 8), 0x4a3020, g, { pos: [sx, 1.8, 2.15], map: texWood() });
    lit(new THREE.CylinderGeometry(0.16, 0.18, 3.2, 8), 0x4a3020, g, { pos: [sx, 1.8, -2.15], map: texWood() });
  }
  lit(new THREE.BoxGeometry(8.2, 0.18, 3.4), 0x6b2a24, g, {
    pos: [0, 3.85, -1.15],
    rot: [-0.42, 0, 0],
    map: texRoof(),
  });
  lit(new THREE.BoxGeometry(8.2, 0.18, 3.4), 0x6b2a24, g, {
    pos: [0, 3.85, 1.15],
    rot: [0.42, 0, 0],
    map: texRoof(),
  });
  lit(new THREE.BoxGeometry(8.4, 0.22, 0.45), 0x3a1814, g, { pos: [0, 4.45, 0] });
  lit(new THREE.BoxGeometry(1.15, 2.15, 0.12), 0x3a2418, g, { pos: [0, 1.25, 2.32], map: texWood() });
  lit(new THREE.BoxGeometry(0.9, 0.9, 0.08), 0x1a3048, g, { pos: [-1.7, 2.15, 2.32] });
  lit(new THREE.BoxGeometry(0.9, 0.9, 0.08), 0x1a3048, g, { pos: [1.7, 2.15, 2.32] });
  makeLantern(g, -2.6, 2.6, 2.45);
  makeLantern(g, 2.6, 2.6, 2.45);
  world.add(g);
  return g;
}

export function makeLantern(parent, x, y, z) {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  lit(new THREE.CylinderGeometry(0.16, 0.16, 0.08, 8), 0xc9a227, g, { pos: [0, 0.22, 0], map: texGold(), outline: false });
  lit(new THREE.SphereGeometry(0.2, 10, 8), 0xc43c28, g, { pos: [0, 0, 0], emissive: 0xff5522, em: 0.9, outline: false, cast: false });
  lit(new THREE.CylinderGeometry(0.16, 0.16, 0.08, 8), 0xc9a227, g, { pos: [0, -0.22, 0], map: texGold(), outline: false });
  const light = new THREE.PointLight(0xff7038, 1.15, 9, 2);
  light.position.set(0, 0, 0);
  g.add(light);
  parent.add(g);
  return g;
}

export function makeFence(world, size = 12) {
  const g = new THREE.Group();
  const wall = (len, x, z, rot) => {
    const p = new THREE.Group();
    lit(new THREE.BoxGeometry(len, 0.45, 0.42), 0x6a5a48, p, { pos: [0, 0.22, 0] });
    lit(new THREE.BoxGeometry(len, 1.55, 0.28), 0xefe6d2, p, { pos: [0, 1.15, 0], map: texPlaster() });
    lit(new THREE.BoxGeometry(len + 0.2, 0.16, 0.48), 0x5a2420, p, { pos: [0, 1.95, 0], map: texRoof() });
    p.position.set(x, 0, z);
    p.rotation.y = rot;
    g.add(p);
  };
  const len = size * 2;
  wall(len, 0, -size, 0);
  wall(len, -size, 0, Math.PI / 2);
  wall(len, size, 0, Math.PI / 2);
  const gap = 4.6;
  const side = (len - gap) / 2;
  wall(side, -(gap / 2 + side / 2), size, 0);
  wall(side, gap / 2 + side / 2, size, 0);
  world.add(g);
  return g;
}

export function makeGate(world, z = 12) {
  const g = new THREE.Group();
  g.position.set(0, 0, z);
  lit(new THREE.BoxGeometry(0.45, 3.4, 0.45), 0x4a3020, g, { pos: [-2.1, 1.7, 0], map: texWood() });
  lit(new THREE.BoxGeometry(0.45, 3.4, 0.45), 0x4a3020, g, { pos: [2.1, 1.7, 0], map: texWood() });
  lit(new THREE.BoxGeometry(5.2, 0.35, 0.7), 0x6b2a24, g, { pos: [0, 3.35, 0], map: texRoof() });
  lit(new THREE.BoxGeometry(4.4, 0.22, 0.4), 0xc9a227, g, { pos: [0, 3.62, 0], map: texGold() });
  makeLantern(g, -1.5, 2.7, 0.35);
  makeLantern(g, 1.5, 2.7, 0.35);
  world.add(g);
  return g;
}

export function makeTree(world, x, z) {
  const g = new THREE.Group();
  g.position.set(x, 0, z);
  lit(new THREE.CylinderGeometry(0.16, 0.28, 2.2, 8), 0x5a4030, g, { pos: [0, 1.1, 0], map: texWood() });
  const cols = [0x4a6a38, 0x5c7a42, 0x3d5a30];
  [[0, 2.6, 0, 1.25], [0.7, 2.35, 0.2, 0.85], [-0.55, 2.4, -0.25, 0.9], [0.2, 3.15, -0.15, 0.7]].forEach((p, i) => {
    lit(new THREE.SphereGeometry(p[3], 10, 8), cols[i % 3], g, { pos: [p[0], p[1], p[2]] });
  });
  world.add(g);
  return g;
}

export function makeBamboo(world, x, z) {
  const g = new THREE.Group();
  g.position.set(x, 0, z);
  for (let i = 0; i < 5; i++) {
    const px = (i - 2) * 0.28;
    lit(new THREE.CylinderGeometry(0.05, 0.06, 2.4 + (i % 3) * 0.4, 6), 0x4a6a38, g, {
      pos: [px, 1.3, Math.sin(i) * 0.12],
      outline: false,
    });
  }
  world.add(g);
  return g;
}

export function makeRoundTable(world) {
  const g = new THREE.Group();
  lit(new THREE.CylinderGeometry(2.45, 2.45, 0.14, 28), 0x8a5a32, g, { pos: [0, 0.7, 0], map: texWood() });
  lit(new THREE.TorusGeometry(2.45, 0.07, 8, 28), 0xc9a227, g, {
    pos: [0, 0.78, 0],
    rot: [Math.PI / 2, 0, 0],
    map: texGold(),
    outline: false,
  });
  lit(new THREE.CylinderGeometry(0.22, 0.28, 0.7, 10), 0x6b4428, g, { pos: [0, 0.32, 0], map: texWood() });
  makeLantern(g, 0, 2.15, 0);
  world.add(g);
  return g;
}

export function makeItemMesh(kind) {
  const g = new THREE.Group();
  if (kind === "money") {
    lit(new THREE.CylinderGeometry(0.16, 0.16, 0.05, 16), 0xc9a227, g, { rot: [Math.PI / 2, 0, 0], map: texGold() });
  } else if (kind === "book") {
    lit(new THREE.BoxGeometry(0.28, 0.08, 0.36), 0x3d4a6e, g);
  } else if (kind === "martial") {
    lit(new THREE.BoxGeometry(0.07, 0.07, 0.55), 0xc9c4b8, g, { pos: [0, 0.04, 0] });
    lit(new THREE.BoxGeometry(0.12, 0.1, 0.12), 0x8a5a32, g, { pos: [0, 0.04, 0.22], map: texWood() });
  } else if (kind === "office") {
    lit(new THREE.BoxGeometry(0.22, 0.22, 0.22), 0x6b2a24, g);
  } else if (kind === "fate") {
    lit(new THREE.SphereGeometry(0.16, 10, 8), 0x7a9a6a, g, { emissive: 0x335533, em: 0.35 });
  } else {
    lit(new THREE.BoxGeometry(0.12, 0.12, 0.5), 0x8a6a32, g, { rot: [0, 0, 0.4], map: texWood() });
  }
  return g;
}

export function makePavilion(world) {
  const g = new THREE.Group();
  for (const p of [
    [-2.2, 0, -2.2],
    [2.2, 0, -2.2],
    [-2.2, 0, 2.2],
    [2.2, 0, 2.2],
  ]) {
    lit(new THREE.CylinderGeometry(0.14, 0.16, 3.2, 8), 0x4a3020, g, { pos: [p[0], 1.6, p[2]], map: texWood() });
  }
  lit(new THREE.BoxGeometry(5.4, 0.16, 5.4), 0x6b2a24, g, { pos: [0, 3.35, 0], map: texRoof() });
  lit(new THREE.ConeGeometry(3.6, 1.1, 4), 0x5a2420, g, { pos: [0, 4.05, 0], rot: [0, Math.PI / 4, 0], map: texRoof() });
  world.add(g);
  return g;
}

export function clampIn(pos, min, max) {
  pos.x = Math.max(min, Math.min(max, pos.x));
  pos.z = Math.max(min, Math.min(max, pos.z));
}
