// Set dari kode: ruang sederhana untuk menguji tokoh tanpa Blender.
export function bangun({ THREE, adegan, suasana, acak }) {
  const M = (c) => new THREE.MeshLambertMaterial({ color: c });
  const kotak = (w, h, d, x, y, z, c) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), M(c)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; adegan.add(m); return m; };
  adegan.add(new THREE.HemisphereLight(suasana.langit, '#a5704e', 1.9 * suasana.isi));
  adegan.children.find((o) => o.isDirectionalLight).intensity = suasana.kuat;
  kotak(9, 0.1, 9, 0, -0.05, 2, '#c98f5e'); for (let i = 0; i < 12; i++) kotak(0.012, 0.004, 9, -3.3 + i * 0.6, 0.003, 2, '#8a5638');
  kotak(9, 3.2, 0.1, 0, 1.6, -2, '#e9c79a'); kotak(9, 0.9, 0.06, 0, 0.45, -1.93, '#1f7a6b'); kotak(9, 0.06, 0.1, 0, 0.92, -1.92, '#f3dcae');
  kotak(1.5, 1.2, 0.05, -1.2, 1.85, -1.93, '#f7e7c0'); kotak(1.36, 1.06, 0.06, -1.2, 1.85, -1.92, suasana.latar); kotak(0.05, 1.1, 0.08, -1.2, 1.85, -1.9, '#f7e7c0');
  kotak(1.3, 0.06, 0.7, -1.5, 0.74, -0.5, '#7a4630'); for (const [x, z] of [[-2, -0.8], [-1, -0.8], [-2, -0.2], [-1, -0.2]]) kotak(0.06, 0.72, 0.06, x, 0.36, z, '#5a3526');
  kotak(0.5, 0.06, 0.5, 1.3, 0.43, -0.5, '#e4572e'); for (const [x, z] of [[1.1, -0.7], [1.5, -0.7], [1.1, -0.3], [1.5, -0.3]]) kotak(0.05, 0.42, 0.05, x, 0.21, z, '#5a3526');
  for (let i = 0; i < 7; i++) kotak(0.1 + acak('buku', i) * 0.04, 0.3, 0.2, 1.9 + i * 0.14, 1.72, -1.8, ['#e4572e', '#f2a541', '#33658a', '#7a3b5e'][i % 4]); kotak(1.3, 0.05, 0.3, 2.3, 1.55, -1.8, '#7a4630');
  const jam = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.05, 32), M('#fbf6ea')); jam.rotation.x = Math.PI / 2; jam.position.set(1.0, 2.1, -1.9); adegan.add(jam);
  const jarum = [kotak(0.03, 0.14, 0.02, 1.0, 2.1, -1.86, '#2b1f22'), kotak(0.02, 0.2, 0.02, 1.0, 2.1, -1.85, '#e4572e')]; jarum[0].geometry.translate(0, 0.06, 0); jarum[1].geometry.translate(0, 0.09, 0);
  return { gambar(t) { jarum[0].rotation.z = -2.6; jarum[1].rotation.z = -(t * Math.PI) / 30; } };
}
