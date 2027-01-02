// Set from code: a simple room for testing characters without Blender.
export function build({ THREE, scene, mood, random }) {
  const M = (c) => new THREE.MeshLambertMaterial({ color: c });
  const box = (w, h, d, x, y, z, c) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), M(c)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; scene.add(m); return m; };
  scene.add(new THREE.HemisphereLight(mood.sky, '#a5704e', 1.9 * mood.content));
  scene.children.find((o) => o.isDirectionalLight).intensity = mood.strength;
  box(9, 0.1, 9, 0, -0.05, 2, '#c98f5e'); for (let i = 0; i < 12; i++) box(0.012, 0.004, 9, -3.3 + i * 0.6, 0.003, 2, '#8a5638');
  box(9, 3.2, 0.1, 0, 1.6, -2, '#e9c79a'); box(9, 0.9, 0.06, 0, 0.45, -1.93, '#1f7a6b'); box(9, 0.06, 0.1, 0, 0.92, -1.92, '#f3dcae');
  box(1.5, 1.2, 0.05, -1.2, 1.85, -1.93, '#f7e7c0'); box(1.36, 1.06, 0.06, -1.2, 1.85, -1.92, mood.backdrop); box(0.05, 1.1, 0.08, -1.2, 1.85, -1.9, '#f7e7c0');
  box(1.3, 0.06, 0.7, -1.5, 0.74, -0.5, '#7a4630'); for (const [x, z] of [[-2, -0.8], [-1, -0.8], [-2, -0.2], [-1, -0.2]]) box(0.06, 0.72, 0.06, x, 0.36, z, '#5a3526');
  box(0.5, 0.06, 0.5, 1.3, 0.43, -0.5, '#e4572e'); for (const [x, z] of [[1.1, -0.7], [1.5, -0.7], [1.1, -0.3], [1.5, -0.3]]) box(0.05, 0.42, 0.05, x, 0.21, z, '#5a3526');
  for (let i = 0; i < 7; i++) box(0.1 + random('buku', i) * 0.04, 0.3, 0.2, 1.9 + i * 0.14, 1.72, -1.8, ['#e4572e', '#f2a541', '#33658a', '#7a3b5e'][i % 4]); box(1.3, 0.05, 0.3, 2.3, 1.55, -1.8, '#7a4630');
  const clock = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.05, 32), M('#fbf6ea')); clock.rotation.x = Math.PI / 2; clock.position.set(1.0, 2.1, -1.9); scene.add(clock);
  const hands = [box(0.03, 0.14, 0.02, 1.0, 2.1, -1.86, '#2b1f22'), box(0.02, 0.2, 0.02, 1.0, 2.1, -1.85, '#e4572e')]; hands[0].geometry.translate(0, 0.06, 0); hands[1].geometry.translate(0, 0.09, 0);
  return { draw(t) { hands[0].rotation.z = -2.6; hands[1].rotation.z = -(t * Math.PI) / 30; } };
}
