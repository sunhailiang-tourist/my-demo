import * as THREE from "three";

export function createVfx(world) {
  const items = [];

  function burst(pos, color = 0xe8c478, n = 10) {
    for (let i = 0; i < n; i++) {
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(0.06 + Math.random() * 0.05, 6, 6),
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 1 })
      );
      m.position.copy(pos);
      m.position.y += 1;
      world.add(m);
      items.push({
        mesh: m,
        v: new THREE.Vector3((Math.random() - 0.5) * 3, 1.5 + Math.random() * 2, (Math.random() - 0.5) * 3),
        t: 0,
        life: 0.35 + Math.random() * 0.2,
      });
    }
  }

  function ring(pos, color = 0xe8c478) {
    const m = new THREE.Mesh(
      new THREE.RingGeometry(0.2, 0.35, 20),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.85, side: THREE.DoubleSide })
    );
    m.rotation.x = -Math.PI / 2;
    m.position.set(pos.x, 0.08, pos.z);
    world.add(m);
    items.push({ mesh: m, ring: true, t: 0, life: 0.35 });
  }

  function update(dt) {
    for (let i = items.length - 1; i >= 0; i--) {
      const it = items[i];
      it.t += dt;
      const k = it.t / it.life;
      if (it.ring) {
        it.mesh.scale.setScalar(1 + k * 3.2);
        it.mesh.material.opacity = 0.85 * (1 - k);
      } else {
        it.mesh.position.addScaledVector(it.v, dt);
        it.v.y -= 6 * dt;
        it.mesh.material.opacity = 1 - k;
      }
      if (it.t >= it.life) {
        world.remove(it.mesh);
        it.mesh.geometry.dispose();
        it.mesh.material.dispose();
        items.splice(i, 1);
      }
    }
  }

  function dispose() {
    items.forEach((it) => {
      world.remove(it.mesh);
    });
    items.length = 0;
  }

  return { burst, ring, update, dispose };
}
