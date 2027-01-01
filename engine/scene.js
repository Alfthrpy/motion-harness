// Assembles one video from rencana.json, then draws any time: draw(t) does not depend on the previous frame.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { random, mix, radians, clamp } from './time.js';
import { drawCharacter, skeleton } from './body.js';
import { Actor } from './motion.js';
import { Camera, hitsBox } from './camera.js';
import { PROPS, BITES, FLAT_PROPS, PropHistory, assignHands } from './props.js';
import { PostProcess } from './post.js';
import { createFoothold, createRoute } from './route.js';
import { drawCards, loadCards } from './cards.js';
import * as timeTools from './time.js';

const fetchJson = async (path) => { const r = await fetch(path); if (!r.ok) throw new Error(`Aset tidak ditemukan: ${path}`); return r.json(); };
const SHEET_WIDTH = 2.7, SHEET_HEIGHT = 2.85, BELOW = 0.16; // size of the character sheet in metres

export class Scene {
  static async create(plan, options = {}) { const a = new Scene(); await a.prepare(plan, options); return a; }

  async prepare(R, { width, height, samples = 1, disabled = [], canvas, density }) {
    this.R = R; this.w = width ?? R.ukuran[0]; this.h = height ?? R.ukuran[1]; this.samples = samples; this.warnings = [];
    const [style, emotions] = await Promise.all([fetchJson(`/styles/${R.gaya}.json`), fetchJson('/library/emotions.json')]);
    this.style = style; this.mood = style.suasana[R.suasana]; if (!this.mood) throw new Error(`Suasana "${R.suasana}" tidak ada di ${R.gaya}. Pilih: ${Object.keys(style.suasana).join(', ')}`);
    this.g = { tebal: style.garis.tebal, tipis: style.garis.tipis, garis: style.garis.warna, fitur: style.garis.fitur ?? style.garis.warna, ...style.tokoh };
    const [b, s] = [800, 600].map((n) => new FontFace('Baloo 2', `url(/assets/fonts/baloo-2-latin-${n}-normal.woff2)`, { weight: String(n) })); document.fonts.add(await b.load()); document.fonts.add(await s.load());

    this.canvas = canvas ?? document.createElement('canvas'); this.canvas.width = this.w; this.canvas.height = this.h; this.c = this.canvas.getContext('2d', { willReadFrequently: true });
    const r = (this.r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }));
    r.setSize(this.w, this.h, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.scene = new THREE.Scene(); this.scene.background = this.sky(this.mood, R.seed ?? R.id);
    this.cam = new THREE.PerspectiveCamera(32, this.w / this.h, 0.1, 60); this.post = new PostProcess(this.w, this.h, style, this.mood, disabled);
    await this.loadSet(R);

    const world = (this.world = { seed: R.seed ?? R.id ?? 'panggung', points: this.set.titik, emotions, route: createRoute(this.set.halang, this.set.batas), foothold: createFoothold(this.set.halang, this.set.batas), isTarget: (n) => this.set.titik[n]?.jenis === 'taruh' || this.props.has(n), peopleAt: (n, t) => [...this.actors].filter(([m, P]) => m !== n && (P.isPresent ? P.isPresent(t) : P.appearsAt === undefined || t >= P.appearsAt)).map(([, P]) => { const q = P.locate ? P.locate(t) : P.initial; return [q.x, q.z]; }), locate: (n, t, from) => this.locate(n, t, from), headAt: (n, t) => this.headAt(n, t), presentBetween: (a = -1e9, b = 1e9) => [...this.actors].filter(([, P]) => b > P.appearsAt && a < P.leavesAt).map(([n]) => n), headHeading: (n, t) => this.actors.get(n)?.valueAt('kepala', t), handAt: (n, s, t) => this.handAt(n, s, t),
      lyingProps: (t) => [...this.props.values()].flatMap((b) => { const h = b.stages.filter((x) => x.t <= t).at(-1) ?? b.stages[0]; if (h.pegang || h.habis || FLAT_PROPS.has(b.data.jenis)) return []; const q = this.locate(h.titik, t), [w, l] = PROPS[b.data.jenis], s = b.data.besar ?? 1; return q ? [{ x: q.x, y: q.y + (l * s) / 2, z: q.z, r: (Math.max(w, l) * s) / 2 }] : []; }) });
    this.actors = new Map(); this.props = new Map(); this.previewCam = { x: 0, z: 5 };
    for (const d of R.benda ?? []) { if (!PROPS[d.jenis] && !d.modul) throw new Error(`Benda "${d.jenis}" tidak ada. Pilih: ${Object.keys(PROPS).join(', ')}`); this.props.set(d.nama, new PropHistory(d, world)); }
    const cards = Object.fromEntries(await Promise.all([...new Set(R.tokoh.map((t) => t.kartu))].map(async (k) => [k, await fetchJson(`/characters/${k}.json`)])));
    // two passes: initial positions first, so characters can look at each other from the first event
    for (const d of R.tokoh) for (const e of d.kejadian ?? []) if (e.lakukan === 'beri') { const x = R.tokoh.find((o) => o.nama === e.ke); if (x && !(x.kejadian ?? []).some((o) => o.lakukan === '_terima' && o.t === e.t + 0.15)) (x.kejadian ??= []).push({ t: e.t + 0.15, lakukan: '_terima', dari: d.nama }); }
    this.warnings.push(...assignHands(R));
    for (const d of R.benda ?? []) this.props.get(d.nama).stages[0].sisi = d.sisi;
    for (const d of R.tokoh) { const q = this.placeOf(d.di); this.actors.set(d.nama, { initial: q, card: cards[d.kartu], appearsAt: d.muncul }); }
    for (const d of R.tokoh) { const q = this.actors.get(d.nama).initial;
      const seat = d.duduk ?? (q.jenis === 'duduk' ? { tinggi: q.tinggi } : null);
      const P = new Actor(cards[d.kartu], { ...d, letak: [q.x, q.lantai ?? 0, q.z], hadap: d.hadap ?? q.hadap ?? 0, duduk: seat }, world); this.actors.set(d.nama, P); this.recordProps(P, d); }
    for (const P of this.actors.values()) this.warnings.push(...P.warnings);
    for (const P of this.actors.values()) this.createSheet(P, density ?? Math.round(this.h * 0.55));
    this.prepareProps(density ?? Math.round(this.h * 0.55));
    await this.loadModules(R.modul ?? []); this.cardImages = await loadCards(R.kartu ?? []);
    this.camera = new Camera(R.kamera ?? [], world, this.set, style, this.w / this.h);
  }

  async loadSet(R) {
    const root = `/set/${R.set}`; const set = (this.set = { titik: {}, ...(await fetchJson(`${root}/set.json`)) });
    const S = this.mood, sun = (this.sun = new THREE.DirectionalLight(S.matahari, 1)), a = set.matahari ?? [-3, 6, 3];
    sun.position.set(...a); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 0.5, far: 24 }); sun.shadow.radius = 5; sun.shadow.bias = -0.0005;
    this.scene.add(sun, sun.target);
    if (set.glb) {
      const glb = await new GLTFLoader().loadAsync(`${root}/${set.glb}`);
      const lightMap = await new THREE.TextureLoader().loadAsync(`${root}/light-${R.suasana}.webp`).catch(() => { throw new Error(`Aset tidak ditemukan: ${root}/light-${R.suasana}.webp. Panggang suasana "${R.suasana}" untuk set ini`); });
      lightMap.flipY = false; lightMap.channel = 1; lightMap.colorSpace = THREE.SRGBColorSpace; this.lightGrid = set.kisi?.[R.suasana];
      glb.scene.traverse((o) => { if (!o.isMesh) return; const m = o.material; if (m.map) { m.map.anisotropy = 8; m.map.colorSpace = THREE.SRGBColorSpace; }
        const name = m.name, isGlass = name === 'kaca', isEmissive = /^!?pancar:/.test(name) || (name.startsWith('pancar_malam') && R.suasana === 'malam');
        const shared = { map: m.map ?? null, side: m.side }; if (isGlass) { o.material = new THREE.MeshBasicMaterial({ color: S.langit, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide }); return; }
        o.material = new THREE.MeshBasicMaterial(isEmissive ? { ...shared, color: name.startsWith('pancar_malam') ? '#ffc873' : '#ffffff' } : { ...shared, lightMap, lightMapIntensity: Math.PI * (set.skala_cahaya?.[R.suasana] ?? 1) }); });
      this.scene.add(glb.scene); this.frontWall = glb.scene.getObjectByName('depan');
      const shadow = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ color: this.style.warna.bayangan, opacity: set.bayangan ?? 0.34 })); shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.006; shadow.receiveShadow = true; this.scene.add(shadow);
    }
    if (R.jam) this.wallClock(R.jam, set);
    if (set.kode) { const m = await import(`${root}/${set.kode}`); this.liveSet = await m.build({ THREE, scene: this.scene, style: this.style, mood: S, set, ...timeTools }); }
  }

  /** Clock face showing the story time, covering the hands baked into the set. */
  wallClock(time, set) {
    const [J, M] = time.split(':').map(Number);
    for (const [x, z, h, w, d, y0, y1] of set.halang ?? []) {
      if (Math.abs(d - 0.06) > 0.001 || Math.abs(y1 - y0 - w) > 0.001 || y0 < 1) continue; // clock shape in the catalog: round, 6 cm thick, flat on the wall
      const r = w / 2 - 0.036, k = document.createElement('canvas'); k.width = k.height = 256; const c = k.getContext('2d'); c.translate(128, 128); c.scale(126 / r, 126 / r);
      c.beginPath(); c.arc(0, 0, r, 0, 7); c.fillStyle = '#fbf4e4'; c.fill(); c.strokeStyle = '#2b1f22'; c.lineCap = 'round';
      const line = (a, u, v, t) => { c.beginPath(); c.moveTo(Math.sin(a) * u, -Math.cos(a) * u); c.lineTo(Math.sin(a) * v, -Math.cos(a) * v); c.lineWidth = t; c.stroke(); };
      for (let i = 0; i < 12; i++) line((i * Math.PI) / 6, r * (i % 3 ? 0.86 : 0.78), r * 0.94, 0.008);
      line(((J % 12) + M / 60) * (Math.PI / 6), -r * 0.12, r * 0.52, 0.018); line((M / 30) * Math.PI, -r * 0.14, r * 0.78, 0.012); c.beginPath(); c.arc(0, 0, 0.014, 0, 7); c.fillStyle = '#e4572e'; c.fill();
      const q = new THREE.CanvasTexture(k); q.colorSpace = THREE.SRGBColorSpace; q.anisotropy = 8; const a = radians(h), m = new THREE.Mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshBasicMaterial({ map: q, color: this.colorAt(x, z) }));
      m.position.set(x + Math.sin(a) * 0.042, (y0 + y1) / 2, z + Math.cos(a) * 0.042); m.rotation.y = a; this.scene.add(m);
    }
  }
  /** Painted sky: a gradient, hard-edged clouds, and two layers of hills. Visible through windows and on outdoor sets. */
  sky(S, seed) {
    const k = document.createElement('canvas'); k.width = 2048; k.height = 1024; const c = k.getContext('2d'), a = new THREE.Color(S.latar), b = new THREE.Color(S.langit), night = a.getHSL({}).l < 0.35;
    const w = (x, g) => '#' + x.clone().multiplyScalar(g).getHexString(); const q = c.createLinearGradient(0, 120, 0, 540); q.addColorStop(0, w(b, night ? 0.55 : 0.86)); q.addColorStop(1, w(a.clone().lerp(new THREE.Color('#fff4df'), night ? 0.06 : 0.45), 1)); c.fillStyle = q; c.fillRect(0, 0, 2048, 1024);
    if (night) { c.fillStyle = '#f4ead6'; for (let i = 0; i < 260; i++) { c.globalAlpha = 0.25 + random(seed, 'bt', i) * 0.6; c.beginPath(); c.arc(random(seed, 'bx', i) * 2048, random(seed, 'by', i) * 470, 0.8 + random(seed, 'br', i) * 1.5, 0, 7); c.fill(); } c.globalAlpha = 1; }
    for (let i = 0; i < 16; i++) { const x = random(seed, 'ax', i) * 2048, y = 230 + random(seed, 'ay', i) * 220, s = 26 + random(seed, 'as', i) * 34; for (const [dy, t] of [[7, night ? 0.1 : 0.55], [0, night ? 0.16 : 0.9]]) { c.fillStyle = `rgba(255,248,232,${t * 0.8})`; c.beginPath(); for (let j = -3; j <= 3; j++) { const r = s * (1 - Math.abs(j) * 0.22) * (0.8 + random(seed, i, j) * 0.4); for (const o of [-2048, 0, 2048]) { c.moveTo(x + o + j * s * 0.75 + r, y + dy); c.arc(x + o + j * s * 0.75, y + dy, r, Math.PI, 0); } } c.fill(); } }
    for (const [layer, base, height, g] of [[0, 500, 46, 0.78], [1, 522, 30, 0.6]]) { c.fillStyle = w(a.clone().lerp(new THREE.Color(night ? '#20304a' : '#4f8a72'), 0.35 + layer * 0.3), night ? 0.8 : g + 0.2); c.beginPath(); c.moveTo(0, 1024); for (let x = 0; x <= 2048; x += 8) { const u = (x / 2048) * Math.PI * 2; c.lineTo(x, base - height * (0.5 + 0.28 * Math.sin(u * 5 + layer * 2) + 0.22 * Math.sin(u * 11 + layer))); } c.lineTo(2048, 1024); c.fill(); }
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.mapping = THREE.EquirectangularReflectionMapping; return x;
  }

  /** Modules made by agents: {build(api, data) -> {draw(t)}}; see SPEC-011. */
  async loadModules(list) {
    this.modules = [];
    for (const m of list) { const code = await import(m.jalur ?? `/modules/${m.nama}.js`);
      const group = new THREE.Group(); group.name = `modul:${m.nama}`; const q = m.di ? this.placeOf(m.di) : null; if (q) { group.position.set(q.x, q.y, q.z); if (q.hadap) group.rotation.y = radians(q.hadap); } this.scene.add(group);
      const live = await code.build({ THREE, group, scene: group, style: this.style, mood: this.mood, set: this.set, seed: this.world.seed, locate: (n, t) => this.locate(n, t), canvas: (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h }), ...timeTools }, m.isi ?? {});
      if (typeof live?.draw !== 'function') throw new Error(`Modul "${m.nama}": build() harus mengembalikan {draw(t)}`); this.modules.push({ ...m, group, live }); }
  }

  placeOf(n) {
    if (Array.isArray(n)) return { x: n[0], y: n.length > 2 ? n[1] : 0, z: n.at(-1), lantai: 0 };
    const q = this.set.titik[n]; if (!q) throw new Error(`Titik "${n}" tidak ada di set ${this.R.set}. Pilih: ${Object.keys(this.set.titik).join(', ')}`);
    return { x: q.pos[0], y: q.pos[1], z: q.pos[2], lantai: q.lantai ?? (q.jenis === 'taruh' || q.jenis === 'pandang' ? undefined : 0), hadap: q.hadap, jenis: q.jenis, tinggi: q.tinggi };
  }
  locate(n, t) {
    if (n === 'kamera') return { x: this.previewCam.x, y: 1.5, z: this.previewCam.z };
    if (n === 'luar') return { ...this.placeOf(this.R.pintu), hadap: undefined };
    if (Array.isArray(n)) return this.placeOf(n);
    if (typeof n === 'string' && n.startsWith('asal:')) return this.locate(this.props.get(n.slice(5))?.origin, t);
    const P = this.actors?.get(n); if (P) { const q = P.locate ? P.locate(t) : P.initial, b = P.card.badan, d = P.valueAt ? clamp(P.valueAt('duduk', t)) : 0; return { x: q.x, y: (q.lantai ?? q.y ?? 0) + mix(b.kaki, 0.46, d) + b.tinggi + P.card.kepala.jari, z: q.z, lantai: q.y ?? 0, tokoh: true }; }
    const b = this.props?.get(n); // a held prop is represented by its holder's body; its exact place depends on the pose, which may be looking at this very prop
    if (b) { const h = b.stages.filter((x) => x.t <= t).at(-1) ?? b.stages[0]; if (!h.pegang) return this.locate(h.titik, t); const q = this.locate(h.pegang, t); return q && { x: q.x, y: q.lantai + 1.0, z: q.z + 0.15 }; }
    return this.set.titik[n] ? this.placeOf(n) : null;
  }
  quickPose(P, t) { const q = P.locate(t), k = this.camAt?.(t) ?? this.previewCam; return { p: P.pose(t, k, this.style.kamera.curang), q, k }; }
  headAt(n, t) { const P = this.actors.get(n); if (!P?.locate) return null; const q = this.locate(n, t); return { x: q.x, y: q.y, z: q.z }; }
  /** Hand position in the world, on the character's drawing plane. */
  handAt(n, s, t) {
    const P = this.actors.get(n); if (!P) return null; const k = this.currentCam ?? this.previewCam, p = P.pose(t, k, this.style.kamera.curang), r = skeleton(P.card, p).hands[s === 'kiri' ? 0 : 1], q = p.letak, a = p.cameraHeading;
    return { x: q.x + Math.cos(a) * r.x + Math.sin(a) * 0.04, y: q.y + r.y - 0.03, z: q.z - Math.sin(a) * r.x + Math.cos(a) * 0.04, pegang: true };
  }
  recordProps(P, d) {
    for (const e of d.kejadian ?? []) { const b = this.props.get(e.benda); if (!b) { if (['ambil', 'taruh', 'beri', 'makan'].includes(e.lakukan)) this.warnings.push(`${d.nama}: benda "${e.benda}" tidak ada`); continue; }
      const side = e.tangan ?? 'kanan';
      if (e.lakukan === 'ambil') b.moveTo(e.t, { pegang: d.nama, sisi: side }); if (e.lakukan === 'taruh') b.moveTo(e.t, { titik: e.di ?? b.origin });
      if (e.lakukan === 'makan') { b.moveTo(e.t, { pegang: d.nama, sisi: side }); b.bites = BITES.slice(0, 2).map((x) => e.t + x); b.moveTo(e.t + BITES[2], { habis: true }); }
      if (e.lakukan === 'beri') b.moveTo(e.t + 0.45, { pegang: e.ke, sisi: e.terima ?? 'kanan' }); }
  }

  createSheet(P, density) {
    const k = document.createElement('canvas'); k.width = Math.round(SHEET_WIDTH * density); k.height = Math.round(SHEET_HEIGHT * density);
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.anisotropy = 4;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(SHEET_WIDTH, SHEET_HEIGHT).translate(0, SHEET_HEIGHT / 2 - BELOW, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.03, color: this.mood.warna_tokoh }));
    m.castShadow = true; m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.scene.add(m);
    // A flat card in the middle of a chair would be cut by the seat. While sitting only its depth is moved to the chair edge; its image does not shift.
    P.depthPush = { value: 0 }; this.pushDepth(m.material, P.depthPush);
    const shadow = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: this.shadowBlob(), transparent: true, depthWrite: false, color: this.style.warna.bayangan })); shadow.renderOrder = 1; this.scene.add(shadow);
    Object.assign(P, { canvas: k, c: k.getContext('2d'), texture: x, mesh: m, shadow, density });
  }
  shadowBlob() { if (this._shadowBlob) return this._shadowBlob; const k = document.createElement('canvas'); k.width = k.height = 128; const c = k.getContext('2d'), q = c.createRadialGradient(64, 64, 4, 64, 64, 62); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(0.45, 'rgba(255,255,255,.36)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(0, 0, 128, 128); return (this._shadowBlob = new THREE.CanvasTexture(k)); }
  prepareProps(density) {
    for (const b of this.props.values()) { const [w, h, f] = PROPS[b.data.jenis], s = b.data.besar ?? 1, k = document.createElement('canvas'), R = density * 1.3; k.width = Math.ceil(w * R); k.height = Math.ceil(h * R); const c = k.getContext('2d'); c.translate(k.width / 2, k.height - 2); c.scale(R, -R); f(c, this.g, b.data);
      const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true;
      b.mesh = new THREE.Mesh(new THREE.PlaneGeometry(w * s, h * s).translate(0, (h * s) / 2, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.05, color: this.mood.warna_tokoh })); b.depthPush = { value: 0 }; this.pushDepth(b.mesh.material, b.depthPush); b.mesh.castShadow = true; b.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.scene.add(b.mesh); }
  }
  /** Move only the depth forward by push.value metres; the place in the image does not change. */
  pushDepth(material, push) { material.onBeforeCompile = (s) => { s.uniforms.push = push; s.vertexShader = s.vertexShader.replace('void main() {', 'uniform float push;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * (mvPosition + vec4(0.0, 0.0, push, 0.0)); gl_Position.z = q.z / q.w * gl_Position.w; }'); }; }
  headingAt(P, t) { return P.valueAt('hadap', t); }
  /** Distance from the sitting point to the front edge of the chair. */
  seatDepth(q) {
    let d = 0.22; for (const [x, z, h, w, l] of this.set.halang ?? []) { const a = radians(h), dx = q.x - x, dz = q.z - z, u = dx * Math.cos(a) - dz * Math.sin(a), v = dx * Math.sin(a) + dz * Math.cos(a); if (Math.abs(u) < w / 2 && Math.abs(v) < l / 2) d = Math.min(0.5, l / 2 - v + 0.03); }
    return d;
  }
  /** Colour of the room light around a character, from the baked grid. */
  colorAt(x, z) {
    const w = new THREE.Color(this.mood.warna_tokoh), k = this.lightGrid; if (!k) return w;
    const u = clamp((x - k.x[0]) / (k.x[1] - k.x[0])) * (k.n - 1), v = clamp((z - k.z[0]) / (k.z[1] - k.z[0])) * (k.n - 1), i = Math.min(k.n - 2, Math.floor(u)), j = Math.min(k.n - 2, Math.floor(v)), c = [0, 1, 2].map((q) => { const a = (ii, jj) => k.isi[(jj * k.n + ii) * 3 + q]; return mix(mix(a(i, j), a(i + 1, j), u - i), mix(a(i, j + 1), a(i + 1, j + 1), u - i), v - j); });
    return w.multiply(new THREE.Color(...c));
  }

  /** Set the whole world to time t. */
  setTime(t) {
    const k = this.camera.at(t); this.currentCam = { x: k.px, z: k.pz }; this.previewCam = this.currentCam;
    this.cam.position.set(k.px, k.py, k.pz); this.cam.fov = k.fov; this.cam.updateProjectionMatrix(); this.cam.up.set(Math.sin(k.roll), Math.cos(k.roll), 0); this.cam.lookAt(k.tx, k.ty, k.tz); this.focus = Math.hypot(k.px - k.tx, k.pz - k.tz, k.py - k.ty);
    if (this.frontWall) this.frontWall.visible = k.pz < this.set.depan - 0.05; // the front wall only exists while the camera is inside the room
    this.state = {};
    for (const P of this.actors.values()) {
      P.mesh.visible = P.shadow.visible = P.isPresent(t); if (!P.mesh.visible) continue;
      const p = P.pose(t, this.currentCam, this.style.kamera.curang), c = P.c; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, P.canvas.width, P.canvas.height);
      c.setTransform(P.density, 0, 0, -P.density, P.canvas.width / 2, P.canvas.height - BELOW * P.density);
      for (const b of this.props.values()) { const h = b.stages.filter((x) => x.t <= t).at(-1); if (h?.pegang === P.name) p[`pegang_${h.sisi ?? 'kanan'}`] = 1; }
      const r = drawCharacter(c, P.card, p, this.g); if (this.style.tokoh.sesudah) this.addFinish(P); P.texture.needsUpdate = true;
      P.mesh.position.set(p.letak.x, p.letak.y, p.letak.z); P.mesh.rotation.y = p.cameraHeading; P.depthPush.value = p.duduk > 0 ? clamp(p.duduk) * clamp(0.5 + 2 * Math.cos(p.cameraHeading - this.headingAt(P, t))) * this.seatDepth(p.letak) : 0; P.mesh.material.color.copy(this.colorAt(p.letak.x, p.letak.z));
      const lift = p.naik; P.shadow.position.set(p.letak.x + Math.cos(p.cameraHeading) * p.geser, p.letak.y + 0.012, p.letak.z); P.shadow.material.opacity = 0.62 / (1 + lift * 5); P.shadow.scale.setScalar(1 + lift); P.shadow.visible = !(p.duduk > 0.5);
      this.state[P.name] = { p, r };
    }
    for (const b of this.props.values()) { const q = b.locate(t); b.mesh.visible = !!q; if (!q) continue; b.mesh.scale.setScalar(b.remaining(t)); b.depthPush.value = q.pegang ? this.actors.get(b.stages.filter((x) => x.t <= t).at(-1)?.pegang)?.depthPush.value ?? 0 : 0; const lying = !q.pegang && FLAT_PROPS.has(b.data.jenis); b.mesh.rotation.order = 'YXZ'; b.mesh.rotation.set(lying ? -Math.PI / 2 : 0, lying ? radians(b.data.putar ?? 12) : Math.atan2(k.px - q.x, k.pz - q.z), 0);
      if (lying) { const s = (PROPS[b.data.jenis][1] * (b.data.besar ?? 1)) / 2, a = b.mesh.rotation.y; b.mesh.position.set(q.x + Math.sin(a) * s, q.y + 0.008, q.z + Math.cos(a) * s); } else b.mesh.position.set(q.x, q.y, q.z); }
    this.liveSet?.draw?.(t); for (const m of this.modules) { const on = t >= (m.mulai ?? -1) && t <= (m.sampai ?? 1e9); m.group.visible = on; if (on) m.live.draw(t - Math.max(0, m.mulai ?? 0), t); }
  }
  addFinish(P) { const s = this.style.tokoh.sesudah, c = P.c, W = P.canvas.width, H = P.canvas.height; c.setTransform(1, 0, 0, 1, 0, 0); // paper edge and texture for other styles
    if (s.tepi) { const b = (this._b ??= document.createElement('canvas')); b.width = W; b.height = H; const d = b.getContext('2d'); d.drawImage(P.canvas, 0, 0); d.globalCompositeOperation = 'source-in'; d.fillStyle = s.tepi; d.fillRect(0, 0, W, H); const n = P.density * s.lebar; c.globalCompositeOperation = 'destination-over'; for (let a = 0; a < 16; a++) c.drawImage(b, Math.cos(a * 0.3927) * n, Math.sin(a * 0.3927) * n); if (s.jatuh) { d.fillStyle = s.jatuh; d.fillRect(0, 0, W, H); c.drawImage(b, n * 1.6, n * 1.8); } }
    if (s.butir) { if (!this._t) { const n = (this._t = document.createElement('canvas')); n.width = n.height = 256; const d = n.getContext('2d'), q = d.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const v = random('butir', i); q.data.set([60, 30, 50, v < s.butir ? 150 * random('b2', i) : 0], i * 4); } d.putImageData(q, 0, 0); } c.globalCompositeOperation = 'source-atop'; c.fillStyle = c.createPattern(this._t, 'repeat'); c.fillRect(0, 0, W, H); }
    c.globalCompositeOperation = 'source-over'; }

  /** Draw the frame at time t to this.canvas. */
  draw(t) {
    const n = this.samples, c = this.c, shutter = (this.style.akhir.blur / this.R.fps);
    for (let i = 0; i < n; i++) { this.setTime(n > 1 ? t + shutter * (i / (n - 1) - 0.5) : t); this.post.draw(this.r, this.scene, this.cam, this.focus, random('grain', Math.round(t * 1000), i)); c.globalAlpha = 1 / (i + 1); c.drawImage(this.r.domElement, 0, 0); }
    c.globalAlpha = 1; drawCards(c, this.R.kartu ?? [], t, this.w, this.h, this.cardImages); if (!(this.R.kartu ?? []).some((k) => k.jenis === 'penutup' && t >= k.t && t < k.sampai)) this.subtitle(t); return this.canvas;
  }
  subtitle(t) {
    const s = (this.R.subtitle ?? []).find((x) => t >= x.t && t < x.sampai); if (!s) return; const c = this.c, H = this.style.huruf, u = this.w * 0.088, u2 = Math.min(1, 0.86 + (t - s.t) * 2.2);
    c.save(); c.translate(this.w / 2, this.h * (s.y ?? 0.7)); c.font = `800 ${u}px "Baloo 2"`; const width = c.measureText(s.teks).width, z = Math.min(1, (this.w * 0.88) / width) * u2; c.scale(z, z); c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = u * 0.24; c.strokeStyle = H.garis; c.strokeText(s.teks, 0, 0); c.fillStyle = s.warna ?? H.isi; c.fillText(s.teks, 0, 0); c.restore();
  }

  /** Sounds born from motion: soles landing, props taken and put down, bodies sitting. */
  sounds() {
    const B = [];
    for (const P of this.actors.values()) {
      for (const r of P.segments) { if (!r.langkah) continue; let previous = null;
        for (let t = r.t; t <= r.t + r.lama; t += 0.008) { const s = P.locate(t).u * r.jarak, c = 0.3 + s / (2 * r.langkah), n = [Math.floor(c), Math.floor(c + 0.5)]; if (previous && (n[0] !== previous[0] || n[1] !== previous[1])) B.push({ t, nama: 'langkah', siapa: P.name }); previous = n; } B.push({ t: r.t + r.lama * 0.97, nama: 'langkah', siapa: P.name }); }
      for (const e of this.R.tokoh.find((x) => x.nama === P.name).kejadian ?? []) if (['ambil', 'taruh', 'duduk'].includes(e.lakukan)) B.push({ t: e.t + (e.lakukan === 'duduk' ? 0.42 : 0), nama: e.lakukan, siapa: P.name });
    }
    return B.map((b) => ({ ...b, t: +b.t.toFixed(3) })).sort((a, b) => a.t - b.t);
  }

  /** Fraction of the face (eyes and mouth) that is covered, and by what. Computed from simple shapes, without drawing. */
  faceCover(P) {
    const { p, r } = this.state[P.name], K = this.cam.position, a = p.cameraHeading, R = r.R, y = p.putar_kepala, world = (q, x, t) => ({ x: q.letak.x + Math.cos(q.cameraHeading) * x, y: q.letak.y + t, z: q.letak.z - Math.sin(q.cameraHeading) * x });
    if (Math.cos(y) < 0.05) return { bagian: 0 };
    const points = [[-0.38, 0.05], [0.38, 0.05], [-0.2, -0.45], [0, -0.45], [0.2, -0.45], [0, -0.1]].map(([x, t]) => world(p, r.head.x + Math.sin(y + x) * R * 0.9, r.head.y + t * R)), blockers = {}; let n = 0;
    for (const q of points) { let blocker = null; const v = new THREE.Vector3(q.x, q.y, q.z).project(this.cam);
      if (Math.abs(v.x) > 1 || Math.abs(v.y) > 1) blocker = 'tepi gambar';
      for (const O of this.actors.values()) { if (blocker || O === P || !this.state[O.name]) continue; const o = this.state[O.name], L = o.p.letak, nx = Math.sin(o.p.cameraHeading), nz = Math.cos(o.p.cameraHeading), b = (q.x - K.x) * nx + (q.z - K.z) * nz; if (Math.abs(b) < 1e-6) continue;
        const u = ((L.x - K.x) * nx + (L.z - K.z) * nz) / b; if (u <= 0.02 || u >= 0.995) continue; const h = { x: K.x + (q.x - K.x) * u, y: K.y + (q.y - K.y) * u, z: K.z + (q.z - K.z) * u }, lx = (h.x - L.x) * Math.cos(o.p.cameraHeading) - (h.z - L.z) * Math.sin(o.p.cameraHeading), ly = h.y - L.y;
        if (Math.hypot((lx - o.r.head.x) / (o.r.R * 1.08), (ly - o.r.head.y) / o.r.R) < 1 || (Math.abs(lx - o.r.base.x) < O.card.badan.lebar * 0.5 && ly > 0.3 && ly < o.r.neck.y)) blocker = O.name; }
      for (const b of this.props.values()) { if (blocker || !b.mesh.visible || b.mesh.rotation.x) continue; const m = b.mesh.position, [w, l] = PROPS[b.data.jenis], s = b.data.besar ?? 1, c = { x: m.x, y: m.y + (l * s) / 2, z: m.z }, d = Math.hypot(q.x - K.x, q.z - K.z), e = Math.hypot(c.x - K.x, c.z - K.z); if (e > d + 0.02) continue;
        const u = e / d, dx = K.x + (q.x - K.x) * u - c.x, dy = K.y + (q.y - K.y) * u - c.y, dz = K.z + (q.z - K.z) * u - c.z; if (Math.abs(dy) < (l * s) * 0.45 && Math.hypot(dx, dz) < w * s * 0.4) blocker = b.data.nama; }
      if (!blocker && (this.set.halang ?? []).some((k) => hitsBox(K, q, k) < 0.93)) blocker = 'perabot';
      if (blocker) { n += 1; blockers[blocker] = (blockers[blocker] ?? 0) + 1; } }
    return { bagian: +(n / points.length).toFixed(2), ...(n ? { oleh: Object.entries(blockers).sort((x, z) => z[1] - x[1])[0][0] } : {}) };
  }
  /** Screen data for quality checks: head and subtitle positions as screen fractions 0-1. */
  report(t) {
    this.setTime(t); this.cam.updateMatrixWorld(); const result = {};
    for (const P of this.actors.values()) { if (!this.state[P.name]) continue; const { p, r } = this.state[P.name], a = p.cameraHeading, toScreen = (x, y) => { const v = new THREE.Vector3(p.letak.x + Math.cos(a) * x, p.letak.y + y, p.letak.z - Math.sin(a) * x); const j = v.clone().applyMatrix4(this.cam.matrixWorldInverse).z; v.project(this.cam); return [(v.x + 1) / 2, (1 - v.y) / 2, -j]; };
      const c = toScreen(r.head.x, r.head.y), q = toScreen(r.head.x + r.R, r.head.y); result[P.name] = { kepala: [+c[0].toFixed(3), +c[1].toFixed(3)], jari: +Math.abs(q[0] - c[0]).toFixed(3), jarak: +c[2].toFixed(2), putar: +p.putar_kepala.toFixed(2), tangan: r.hands.map((h) => toScreen(h.x, h.y).slice(0, 2).map((v) => +v.toFixed(3))), tapak: [p.kaki_kiri, p.kaki_kanan].map((f) => ({ x: +(p.letak.x + Math.cos(a) * f.x).toFixed(4), menapak: f.menapak ?? true })), letak: [p.letak.x, p.letak.y, p.letak.z], tutup: this.faceCover(P) }; }
    const k = this.camera.at(t), c = { x: k.tx, y: k.ty, z: k.tz }, height = 2 * Math.hypot(k.px - k.tx, k.pz - k.tz) * Math.tan(radians(k.fov) / 2);
    return { t, kamera: this.cam.position.toArray(), depan: +this.camera.foreground({ x: k.px, y: k.py, z: k.pz }, c, height, t).toFixed(2), tokoh: result };
  }
}
