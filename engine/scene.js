// Assembles one video from plan.json, then draws any time: draw(t) does not depend on the previous frame.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { random, mix, radians, clamp } from './time.js';
import { drawCharacter, skeleton, palmAt } from './body.js';
import { Actor, bedAt, headOnPillow, onSheet } from './motion.js';
import { topOf } from './parts.js';
import { Camera, hitsBox, holds } from './camera.js';
import { PROPS, spreadProps, propOf, BITES, DISHES, FLAT_PROPS, PropHistory, assignHands } from './props.js';
import { PostProcess, whiten } from './post.js';
import { createFoothold, createRoute, hitsFurniture } from './route.js';
import { drawCards, loadCards } from './cards.js';
import * as timeTools from './time.js';

const fetchJson = async (path) => { const r = await fetch(path); if (!r.ok) throw new Error(`Aset tidak ditemukan: ${path}`); return r.json(); };
const SHEET_WIDTH = 2.7, SHEET_HEIGHT = 2.85, BELOW = 0.16; // size of the character sheet in metres

export class Scene {
  static async create(plan, options = {}) { const a = new Scene(); await a.prepare(plan, options); return a; }

  async prepare(R, { width, height, samples = 1, disabled = [], canvas, density, style: given }) {
    this.R = R; this.w = width ?? R.size[0]; this.h = height ?? R.size[1]; this.samples = samples; this.warnings = [];
    const [style, emotions] = await Promise.all([given ?? fetchJson(`/styles/${R.style}.json`), fetchJson('/library/emotions.json')]);
    this.style = style; this.mood = style.mood[R.mood]; if (!this.mood) throw new Error(`Suasana "${R.mood}" tidak ada di ${R.style}. Pilih: ${Object.keys(style.mood).join(', ')}`);
    this.disabled = disabled; this.useLines(style); this.paint = { value: 0 }; this.neutral = { value: 0 }; this.paintColor = { value: new THREE.Vector3(1, 1, 1) }; this.usePaint(style);
    const [b, s] = [800, 600].map((n) => new FontFace('Baloo 2', `url(/assets/fonts/baloo-2-latin-${n}-normal.woff2)`, { weight: String(n) })); document.fonts.add(await b.load()); document.fonts.add(await s.load());

    this.canvas = canvas ?? document.createElement('canvas'); this.canvas.width = this.w; this.canvas.height = this.h; this.c = this.canvas.getContext('2d', { willReadFrequently: true });
    const r = (this.r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }));
    r.setSize(this.w, this.h, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.scene = new THREE.Scene(); this.scene.background = this.sky(this.mood, R.seed ?? R.id);
    this.cam = new THREE.PerspectiveCamera(32, this.w / this.h, 0.1, 60); this.post = new PostProcess(this.w, this.h, style, this.mood, disabled);
    await this.loadSet(R); this.post.restyle(style, this.mood, disabled, this.set.plain);

    const world = (this.world = { start: R.start ?? 0, seed: R.seed ?? R.id ?? 'panggung', points: this.set.points, emotions, route: createRoute(this.set.obstacles, this.set.bounds), inFurniture: (x, z) => hitsFurniture(this.set.obstacles ?? [], x, z, 0.12), foothold: createFoothold(this.set.obstacles, this.set.bounds), isTarget: (n) => this.set.points[n]?.kind === 'surface' || this.props.has(n), peopleAt: (n, t) => [...this.actors].filter(([m, P]) => m !== n && (P.isPresent ? P.isPresent(t) : P.appearsAt === undefined || t >= P.appearsAt)).map(([, P]) => { const q = P.locate ? P.locate(t) : P.initial; return [q.x, q.z]; }), locate: (n, t, from) => this.locate(n, t, from), headAt: (n, t) => this.headAt(n, t), presentBetween: (a = -1e9, b = 1e9) => [...this.actors].filter(([, P]) => b > P.appearsAt && a < P.leavesAt).map(([n]) => n), headHeading: (n, t) => this.actors.get(n)?.valueAt('head', t), bedOf: (n, t) => { const P = this.actors.get(n); return P?.valueAt?.('lie', t) > 0.5 ? P.beds.findLast((b) => b.t <= t) : null; }, handAt: (n, s, t, grip) => this.handAt(n, s, t, grip),
      lyingProps: (t) => [...this.props.values()].flatMap((b) => { const h = b.stages.filter((x) => x.t <= t).at(-1) ?? b.stages[0]; if (h.hold || h.finished || FLAT_PROPS.has(b.data.kind)) return []; const q = b.resting(h.points, t), [w, l] = propOf(b.data), s = b.data.scale ?? 1; return q ? [{ x: q.x, y: q.y + (l * s) / 2, z: q.z, r: (Math.max(w, l) * s) / 2 }] : []; }) });
    this.actors = new Map(); this.props = new Map(); this.previewCam = { x: 0, z: 5 };
    for (const d of R.props ?? []) { if (!PROPS[d.kind] && !d.modules && !d.shapes) throw new Error(`Benda "${d.kind}" tidak ada. Pilih: ${Object.keys(PROPS).join(', ')}`); this.props.set(d.name, new PropHistory(d, world)); }
    const cards = Object.fromEntries(await Promise.all([...new Set(R.characters.map((t) => t.card))].map(async (k) => [k, await fetchJson(`/characters/${k}.json`)])));
    // two passes: initial positions first, so characters can look at each other from the first event
    for (const d of R.characters) for (const e of d.events ?? []) if (e.do === 'give') { const x = R.characters.find((o) => o.name === e.to); if (x && !(x.events ?? []).some((o) => o.do === '_receive' && o.t === e.t + 0.15)) (x.events ??= []).push({ t: e.t + 0.15, do: '_receive', from: d.name }); }
    this.warnings.push(...assignHands(R));
    for (const d of R.props ?? []) this.props.get(d.name).stages[0].side_of = d.side_of;
    for (const d of R.characters) for (const e of d.events ?? []) if (e.do === 'put' && e.at) this.props.get(e.prop)?.stages.push({ t: 1e9, points: e.at }); // for a moment, so the spread knows every point a prop visits
    spreadProps(this.props.values(), this.set.points, this.set.obstacles); for (const b of this.props.values()) b.stages = b.stages.filter((h) => h.t < 1e9);
    for (const d of R.characters) { const q = this.placeOf(d.at); this.actors.set(d.name, { initial: q, card: cards[d.card], appearsAt: d.appears }); }
    for (const d of R.characters) { const q = this.actors.get(d.name).initial;
      const seat = d.sit ?? (q.kind === 'sit' ? { height: q.height } : null);
      const P = new Actor(cards[d.card], { ...d, position: [q.x, q.floor ?? 0, q.z], facing: d.facing ?? q.facing ?? 0, sit: seat, lie: q.kind === 'lie' ? bedAt(q) : null, together: true }, world); this.actors.set(d.name, P); }
    // one clock for everyone: whoever walks to a person must find them where they are by then, not where they started
    for (const [d, e] of R.characters.flatMap((d) => (d.events ?? []).map((e) => [d, e])).sort((a, b) => a[1].t - b[1].t)) { const P = this.actors.get(d.name); P.apply(e); this.recordProp(P, e); }
    for (const P of this.actors.values()) P.settle();
    for (const P of this.actors.values()) this.warnings.push(...P.warnings);
    for (const P of this.actors.values()) this.createSheet(P, density ?? Math.round(this.h * 0.55));
    this.prepareProps(density ?? Math.round(this.h * 0.55));
    await this.loadModules(R.modules ?? []); this.cardImages = await loadCards(R.card ?? []);
    this.camera = new Camera(R.camera ?? [], world, this.set, style, this.w / this.h);
  }

  async loadSet(R) {
    const root = `/set/${R.set}`; const set = (this.set = { points: {}, ...(await fetchJson(`${root}/set.json`)) });
    const S = this.mood, sun = (this.sun = new THREE.DirectionalLight(S.sun, 1)), a = set.sun ?? [-3, 6, 3];
    sun.position.set(...a); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 0.5, far: 24 }); sun.shadow.radius = 5; sun.shadow.bias = -0.0005;
    this.scene.add(sun, sun.target);
    if (set.glb) {
      const glb = await new GLTFLoader().loadAsync(`${root}/${set.glb}`);
      const lightMap = await new THREE.TextureLoader().loadAsync(`${root}/light-${R.mood}.webp`).catch(() => { throw new Error(`Aset tidak ditemukan: ${root}/light-${R.mood}.webp. Panggang suasana "${R.mood}" untuk set ini`); });
      lightMap.flipY = false; lightMap.channel = 1; lightMap.colorSpace = THREE.SRGBColorSpace; this.lightGrid = set.light_grid?.[R.mood];
      glb.scene.traverse((o) => { if (!o.isMesh) return; const m = o.material; if (m.map) { m.map.anisotropy = 8; m.map.colorSpace = THREE.SRGBColorSpace; }
        const name = m.name, isGlass = name === 'kaca', isEmissive = /^!?pancar:/.test(name) || (name.startsWith('pancar_malam') && R.mood === 'night');
        const shared = { map: m.map ?? null, side: m.side }; if (isGlass) { o.material = new THREE.MeshBasicMaterial({ color: S.sky, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide }); return; }
        o.material = new THREE.MeshBasicMaterial(isEmissive ? { ...shared, color: name.startsWith('pancar_malam') ? '#ffc873' : '#ffffff' } : { ...shared, lightMap, lightMapIntensity: Math.PI * (set.light_scale?.[R.mood] ?? 1) }); if (!isEmissive) this.calmPaint(o.material); });
      this.scene.add(glb.scene); this.frontWall = glb.scene.getObjectByName('depan');
      const shadow = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ color: this.style.color.shadow, opacity: set.shadow ?? 0.34 })); shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.006; shadow.receiveShadow = true; this.scene.add(shadow);
    }
    if (set.plain) this.plainStage(R, set);
    if (R.time) this.wallClock(R.time, set);
    if (set.code) { const m = await import(`${root}/${set.code}`); this.liveSet = await m.build({ THREE, scene: this.scene, style: this.style, mood: S, set, ...timeTools }); }
  }

  /** A stage without a room: one colour or a gradient behind everything, and a floor that only shows shadows. Modules may paint on it. */
  plainStage(R, set) {
    const k = document.createElement('canvas'); k.width = this.w; k.height = this.h; const c = k.getContext('2d'), L = [R.backdrop ?? this.mood.backdrop].flat();
    const paint = () => { const q = c.createLinearGradient(0, 0, 0, k.height); L.forEach((x, i) => q.addColorStop(L.length > 1 ? i / (L.length - 1) : 0, x)); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.fillStyle = q; c.fillRect(0, 0, k.width, k.height); };
    paint(); const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.generateMipmaps = false; x.minFilter = THREE.LinearFilter; this.scene.background = x; this.backdrop = { c, paint, texture: x };
    const shadow = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ color: this.style.color.shadow, opacity: set.shadow ?? 0.22 })); shadow.rotation.x = -Math.PI / 2; shadow.receiveShadow = true; this.scene.add(shadow);
  }

  /** Clock face showing the story time, covering the hands baked into the set. */
  wallClock(time, set) {
    const [J, M] = time.split(':').map(Number);
    for (const [x, z, h, w, d, y0, y1] of set.obstacles ?? []) {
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
    const k = document.createElement('canvas'); k.width = 2048; k.height = 1024; const c = k.getContext('2d'), a = new THREE.Color(S.backdrop), b = new THREE.Color(S.sky), night = a.getHSL({}).l < 0.35;
    const w = (x, g) => '#' + x.clone().multiplyScalar(g).getHexString(); const q = c.createLinearGradient(0, 120, 0, 540); q.addColorStop(0, w(b, night ? 0.55 : 0.86)); q.addColorStop(1, w(a.clone().lerp(new THREE.Color('#fff4df'), night ? 0.06 : 0.45), 1)); c.fillStyle = q; c.fillRect(0, 0, 2048, 1024);
    if (night) { c.fillStyle = '#f4ead6'; for (let i = 0; i < 260; i++) { c.globalAlpha = 0.25 + random(seed, 'bt', i) * 0.6; c.beginPath(); c.arc(random(seed, 'bx', i) * 2048, random(seed, 'by', i) * 470, 0.8 + random(seed, 'br', i) * 1.5, 0, 7); c.fill(); } c.globalAlpha = 1; }
    for (let i = 0; i < 16; i++) { const x = random(seed, 'ax', i) * 2048, y = 230 + random(seed, 'ay', i) * 220, s = 26 + random(seed, 'as', i) * 34; for (const [dy, t] of [[7, night ? 0.1 : 0.55], [0, night ? 0.16 : 0.9]]) { c.fillStyle = `rgba(255,248,232,${t * 0.8})`; c.beginPath(); for (let j = -3; j <= 3; j++) { const r = s * (1 - Math.abs(j) * 0.22) * (0.8 + random(seed, i, j) * 0.4); for (const o of [-2048, 0, 2048]) { c.moveTo(x + o + j * s * 0.75 + r, y + dy); c.arc(x + o + j * s * 0.75, y + dy, r, Math.PI, 0); } } c.fill(); } }
    for (const [layer, base, height, g] of [[0, 500, 46, 0.78], [1, 522, 30, 0.6]]) { c.fillStyle = w(a.clone().lerp(new THREE.Color(night ? '#20304a' : '#4f8a72'), 0.35 + layer * 0.3), night ? 0.8 : g + 0.2); c.beginPath(); c.moveTo(0, 1024); for (let x = 0; x <= 2048; x += 8) { const u = (x / 2048) * Math.PI * 2; c.lineTo(x, base - height * (0.5 + 0.28 * Math.sin(u * 5 + layer * 2) + 0.22 * Math.sin(u * 11 + layer))); } c.lineTo(2048, 1024); c.fill(); }
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.mapping = THREE.EquirectangularReflectionMapping; return x;
  }

  /** Modules made by agents: {build(api, data) -> {draw(t)}}; see SPEC-011. */
  async loadModules(list) {
    this.modules = [];
    if (list.length) { const f = new FontFace('Bricolage', 'url(/assets/fonts/bricolage-grotesque-latin-wght-normal.woff2)', { weight: '200 800' }); document.fonts.add(await f.load()); }
    for (const m of list) { const code = await import(m.path ?? `/modules/${m.name}.js`);
      const group = new THREE.Group(); group.name = `modul:${m.name}`; const q = m.at ? this.placeOf(m.at) : null; if (q) { group.position.set(q.x, q.y, q.z); if (q.facing) group.rotation.y = radians(q.facing); } this.scene.add(group);
      const begin = Math.max(0, m.start ?? this.R.start ?? 0), layers = [];
      /** A flat picture over the whole frame, always 1080 wide. behind: true puts it on the backdrop, behind the characters (blank stage only). */
      const screen = ({ behind = false } = {}) => { if (behind && !this.backdrop) throw new Error(`Modul "${m.name}": screen({ behind: true }) hanya untuk set blank@1`); const k = Object.assign(document.createElement('canvas'), { width: 1080, height: Math.round(1080 * this.h / this.w) }), c = k.getContext('2d'), l = { k, c, behind, texts: [] }; layers.push(l); this.recordText(l); return c; };
      const lines = (this.R.lines ?? []).map((b) => ({ ...b, t: b.t - begin, until: b.until - begin, words: b.words.map((w) => ({ ...w, t: w.t - begin, until: w.until - begin })) }));
      /** Where each word goes: lines broken to fit, with the font that is set now. Returns the words with x (left), y (baseline), and w. */
      const wrap = (c, words, { x = 80, y = 400, width = 920, line = 1.25, align = 'center', gap = 0.26 } = {}) => {
        const size = parseFloat(c.font.match(/([\d.]+)px/)?.[1] ?? 40), space = size * gap, rows = [[]]; if (!words.length) return []; let used = 0; c.textAlign = 'left';
        for (const q of words) { const w = typeof q === 'string' ? { text: q } : q, n = c.measureText(w.text).width; if (rows.at(-1).length && used + n > width) { rows.push([]); used = 0; } rows.at(-1).push({ ...w, x: used, w: n }); used += n + space; }
        return rows.flatMap((r, i) => { const full = r.at(-1).x + r.at(-1).w, left = x + (align === 'left' ? 0 : align === 'right' ? width - full : (width - full) / 2); return r.map((w) => ({ ...w, x: left + w.x, y: y + i * size * line, row: i })); });
      };
      const live = await code.build({ THREE, screen, wrap, lines, width: 1080, height: Math.round(1080 * this.h / this.w), duration: (m.until ?? this.R.until ?? this.R.total_duration ?? 0) - begin, group, scene: group, style: this.style, mood: this.mood, set: this.set, seed: this.world.seed, locate: (n, t) => this.locate(n, t), canvas: (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h }), ...timeTools }, m.content ?? {});
      if (typeof live?.draw !== 'function') throw new Error(`Modul "${m.name}": build() harus mengembalikan {draw(t)}`); this.modules.push({ ...m, group, live, layers, begin }); }
  }

  /** style.grade.paint (0 to 1) turns yellow and cream paint in the room into paint_color; style.grade.neutral does the same to the baked light. Wood, red, green, blue, and every character keep their colour. */
  calmPaint(material) {
    material.onBeforeCompile = (s) => { s.uniforms.paint = this.paint; s.uniforms.neutral = this.neutral; s.uniforms.paintColor = this.paintColor; s.fragmentShader = s.fragmentShader.replace('void main() {', 'uniform float paint, neutral; uniform vec3 paintColor;\nvoid main() {').replace('#include <map_fragment>', `#include <map_fragment>
      if (paint > 0.0) { vec3 k = diffuseColor.rgb; float top = max(k.r, k.g), hue = (k.g - k.b) / max(1e-4, top - k.b); float l = dot(k, vec3(.2126, .7152, .0722));
        diffuseColor.rgb = mix(k, l * paintColor * 1.25, paint * smoothstep(.22, .42, hue) * step(k.b, k.g) * smoothstep(1.5, 1.15, k.g / max(1e-4, k.r)) * smoothstep(.06, .2, l)); }`)
      .replace('vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );', 'vec4 lightMapTexel = texture2D( lightMap, vLightMapUv ); if (neutral > 0.0 && lightMapTexel.r > lightMapTexel.b) lightMapTexel.rgb = mix(lightMapTexel.rgb, vec3(dot(lightMapTexel.rgb, vec3(.2126, .7152, .0722))), neutral);'); };
  }
  usePaint({ grade: e = {} }) {
    this.paint.value = e.paint ?? 0; this.neutral.value = e.neutral ?? 0; const c = new THREE.Color(e.paint_color ?? '#f4f3ee'), l = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722; // only its hue counts; brightness stays from the room
    this.paintColor.value.set(c.r / l, c.g / l, c.b / l);
  }
  useLines(style) { this.g = { thickness: style.line.thickness, thin: style.line.thin, line: style.line.color, feature: style.line.feature ?? style.line.color, ...style.characters }; }
  /** Try another look on the loaded scene: colour, finish, lines, and subtitles. Props already drawn keep their old lines until the scene is loaded again. */
  restyle(style) { this.style = style; this.useLines(style); this.usePaint(style); this._t = null; this.post.restyle(style, this.mood, this.disabled, this.set.plain); }

  placeOf(n) {
    if (Array.isArray(n)) return { x: n[0], y: n.length > 2 ? n[1] : 0, z: n.at(-1), floor: 0 };
    const q = this.set.points[n]; if (!q) throw new Error(`Titik "${n}" tidak ada di set ${this.R.set}. Pilih: ${Object.keys(this.set.points).join(', ')}`);
    return { x: q.pos[0], y: q.pos[1], z: q.pos[2], floor: q.floor ?? (q.kind === 'surface' || q.kind === 'look' ? undefined : 0), facing: q.facing, kind: q.kind, height: q.height, ...(q.kind === 'lie' ? { head: q.head, length: q.length, cover: q.cover, beside: q.beside } : {}) };
  }
  locate(n, t, from) {
    if (n === 'camera') return { x: this.previewCam.x, y: 1.5, z: this.previewCam.z };
    if (n === 'outside') return { ...this.placeOf(this.R.door), facing: undefined };
    if (Array.isArray(n)) return this.placeOf(n);
    if (typeof n === 'string' && n.startsWith('asal:')) { const b = this.props.get(n.slice(5)); return b?.resting(b.origin, t); }
    const P = this.actors?.get(n); if (P) { const q = P.locate ? P.locate(t) : P.initial, b = P.card.body, d = P.valueAt ? clamp(P.valueAt('sit', t)) : 0, lie = P.valueAt ? clamp(P.valueAt('lie', t)) : 0;
      if (lie > 0) { const H = headOnPillow(P.beds.findLast((o) => o.t <= t) ?? P.beds[0]), up = (q.y ?? 0) + b.legs + b.height + P.card.head.radius; return { x: mix(q.x, H[0], lie), y: mix(up, H[1], lie), z: mix(q.z, H[2], lie), floor: q.y ?? 0, character: true }; }
      return { x: q.x, y: (q.floor ?? q.y ?? 0) + mix(b.legs, 0.46, d) + b.height + P.card.head.radius, z: q.z, floor: q.y ?? 0, character: true }; }
    const b = this.props?.get(n); // a held prop is represented by its holder's body; its exact place depends on the pose, which may be looking at this very prop
    if (b) { const h = b.stages.filter((x) => x.t <= t).at(-1) ?? b.stages[0]; if (!h.hold) return b.resting(h.points, t); const q = this.locate(h.hold, t); return q && { x: q.x, y: q.floor + 1.0, z: q.z + (from && from !== h.hold ? 0 : 0.15) }; } // the holder sees it in front; to anyone else it is where the holder is
    return this.set.points[n] ? this.placeOf(n) : null;
  }
  quickPose(P, t) { const q = P.locate(t), k = this.camAt?.(t) ?? this.previewCam; return { p: P.pose(t, k, this.style.camera.cheat), q, k }; }
  /** Room that ears or a tall hat need above the head. */
  topOf(n) { const P = this.actors.get(n); return P ? topOf(P.card) : 0; }
  headAt(n, t) { const P = this.actors.get(n); if (!P?.locate) return null; const q = this.locate(n, t); return { x: q.x, y: q.y, z: q.z }; }
  /** Hand position in the world, on the character's drawing plane. */
  handAt(n, s, t, grip) {
    const P = this.actors.get(n); if (!P) return null; const k = this.currentCam ?? this.previewCam, p = P.pose(t, k, this.style.camera.cheat), R = skeleton(P.card, p), i = s === 'left' ? 0 : 1, r = grip ? palmAt(P.card, R, i, p.body_turn) : R.hands[i], a = p.cameraHeading, q = onSheet(p, r.x, r.y);
    return { x: q.x + Math.sin(a) * 0.04, y: q.y - (grip ?? 0.03), z: q.z + Math.cos(a) * 0.04, hold: true };
  }
  recordProp(P, e) {
    const b = this.props.get(e.prop); if (!b) { if (['take', 'put', 'give', 'eat'].includes(e.do)) this.warnings.push(`${P.name}: benda "${e.prop}" tidak ada`); return; }
    const side = e.hand ?? 'right';
    if (e.do === 'take') b.moveTo(e.t, { hold: P.name, side_of: side }); if (e.do === 'put') b.moveTo(e.t, { points: e.at ?? b.origin });
    if (e.do === 'eat') b.moveTo(e.t, { hold: P.name, side_of: side });
    if (e.do === 'eat' && !DISHES.has(b.data.kind)) { b.bites = BITES.slice(0, 2).map((x) => e.t + x); b.moveTo(e.t + BITES[2], { finished: true }); }
    if (e.do === 'give') b.moveTo(e.t + 0.45, { hold: e.to, side_of: e.receive ?? 'right' });
  }

  createSheet(P, density) {
    const k = document.createElement('canvas'); k.width = Math.round(SHEET_WIDTH * density); k.height = Math.round(SHEET_HEIGHT * density);
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.anisotropy = 4;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(SHEET_WIDTH, SHEET_HEIGHT).translate(0, SHEET_HEIGHT / 2 - BELOW, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.03, color: this.mood.character_color }));
    m.castShadow = true; m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.scene.add(m);
    // A flat card in the middle of a chair would be cut by the seat. While sitting only its depth is moved to the chair edge; its image does not shift.
    P.depthPush = { value: 0 }; this.pushDepth(m.material, P.depthPush);
    const shadow = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: this.shadowBlob(), transparent: true, depthWrite: false, color: this.style.color.shadow })); shadow.renderOrder = 1; this.scene.add(shadow);
    Object.assign(P, { canvas: k, c: k.getContext('2d'), texture: x, mesh: m, shadow, density });
    // Direct3D makes the smaller copies of a texture's first image in another way than those of later images. Two blank uploads get that over with, so a frame looks the same wherever a render starts (K-026).
    for (let i = 0; i < 2; i++) { x.needsUpdate = true; this.r.initTexture(x); }
  }
  shadowBlob() { if (this._shadowBlob) return this._shadowBlob; const k = document.createElement('canvas'); k.width = k.height = 128; const c = k.getContext('2d'), q = c.createRadialGradient(64, 64, 4, 64, 64, 62); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(0.45, 'rgba(255,255,255,.36)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(0, 0, 128, 128); return (this._shadowBlob = new THREE.CanvasTexture(k)); }
  prepareProps(density) {
    for (const b of this.props.values()) { const [w, h, f] = propOf(b.data), s = b.data.scale ?? 1, k = document.createElement('canvas'), R = density * 1.3; k.width = Math.ceil(w * R); k.height = Math.ceil(h * R); const c = k.getContext('2d'); c.translate(k.width / 2, k.height - 2); c.scale(R, -R); f(c, this.g, b.data);
      const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true;
      b.mesh = new THREE.Mesh(new THREE.PlaneGeometry(w * s, h * s).translate(0, (h * s) / 2, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.05, color: this.mood.character_color })); b.depthPush = { value: 0 }; this.pushDepth(b.mesh.material, b.depthPush); b.mesh.castShadow = true; b.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.scene.add(b.mesh); }
  }
  /** Move only the depth forward by push.value metres; the place in the image does not change. */
  pushDepth(material, push) { material.onBeforeCompile = (s) => { s.uniforms.push = push; s.vertexShader = s.vertexShader.replace('void main() {', 'uniform float push;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * (mvPosition + vec4(0.0, 0.0, push, 0.0)); gl_Position.z = q.z / q.w * gl_Position.w; }'); }; }
  headingAt(P, t) { return P.valueAt('facing', t); }
  /** Distance from the sitting point to the edge the legs hang over. */
  seatDepth(q, heading) {
    let d = 0.22; for (const [x, z, h, w, l] of this.set.obstacles ?? []) { const a = radians(h), dx = q.x - x, dz = q.z - z, u = dx * Math.cos(a) - dz * Math.sin(a), v = dx * Math.sin(a) + dz * Math.cos(a); if (Math.abs(u) < w / 2 && Math.abs(v) < l / 2) { const e = (heading ?? a) - a, sx = Math.sin(e), sz = Math.cos(e); d = Math.min(0.5, 0.03 + Math.min(Math.abs(sx) < 0.05 ? 9 : (w / 2 - u * Math.sign(sx)) / Math.abs(sx), Math.abs(sz) < 0.05 ? 9 : (l / 2 - v * Math.sign(sz)) / Math.abs(sz))); } }
    return d;
  }
  /** Colour of the room light around a character, from the baked grid. */
  colorAt(x, z) {
    const w = new THREE.Color(this.mood.character_color), k = this.lightGrid; if (!k) return w;
    const u = clamp((x - k.x[0]) / (k.x[1] - k.x[0])) * (k.n - 1), v = clamp((z - k.z[0]) / (k.z[1] - k.z[0])) * (k.n - 1), i = Math.min(k.n - 2, Math.floor(u)), j = Math.min(k.n - 2, Math.floor(v)), c = [0, 1, 2].map((q) => { const a = (ii, jj) => k.content[(jj * k.n + ii) * 3 + q]; return mix(mix(a(i, j), a(i + 1, j), u - i), mix(a(i, j + 1), a(i + 1, j + 1), u - i), v - j); });
    return w.multiply(new THREE.Color(...whiten(c, this.neutral.value)));
  }

  /** Set the whole world to time t. */
  setTime(t) {
    const k = this.camera.at(t); this.currentCam = { x: k.px, y: k.py, z: k.pz }; this.previewCam = this.currentCam;
    this.cam.position.set(k.px, k.py, k.pz); this.cam.fov = k.fov; this.cam.updateProjectionMatrix(); this.cam.up.set(Math.sin(k.roll), Math.cos(k.roll), 0); this.cam.lookAt(k.tx, k.ty, k.tz); this.focus = Math.hypot(k.px - k.tx, k.pz - k.tz, k.py - k.ty);
    if (this.frontWall) this.frontWall.visible = k.pz < this.set.front - 0.05; // the front wall only exists while the camera is inside the room
    this.state = {};
    for (const P of this.actors.values()) {
      P.mesh.visible = P.shadow.visible = P.isPresent(t); if (!P.mesh.visible) continue;
      const p = P.pose(t, this.currentCam, this.style.camera.cheat), c = P.c; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, P.canvas.width, P.canvas.height);
      c.setTransform(P.density, 0, 0, -P.density, P.canvas.width / 2, P.canvas.height - BELOW * P.density);
      for (const b of this.props.values()) { const h = b.stages.filter((x) => x.t <= t).at(-1); if (h?.hold === P.name) p[`hold_${h.side_of ?? 'right'}`] = 1; }
      const r = drawCharacter(c, P.card, p, this.g); if (this.style.characters.after) this.addFinish(P); P.texture.needsUpdate = true;
      const s = p.sheet; if (s) { P.mesh.position.set(...s.O); P.mesh.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(...[s.X, s.Y, s.N].map((v) => new THREE.Vector3(...v)))); } else { P.mesh.position.set(p.position.x, p.position.y, p.position.z); P.mesh.rotation.set(0, p.cameraHeading, 0); }
      P.depthPush.value = s ? s.push : p.sit > 0 ? clamp(p.sit) * clamp(0.5 + 2 * Math.cos(p.cameraHeading - this.headingAt(P, t))) * this.seatDepth(p.position, P.chairHeading) : 0; P.mesh.material.color.copy(this.colorAt(p.position.x, p.position.z));
      const lift = p.rise; P.shadow.position.set(p.position.x + Math.cos(p.cameraHeading) * p.shift, p.position.y + 0.012, p.position.z); P.shadow.material.opacity = 0.62 / (1 + lift * 5); P.shadow.scale.setScalar(1 + lift); P.shadow.visible = !(p.sit > 0.5 || p.lie > 0.3);
      this.state[P.name] = { p, r };
    }
    for (const b of this.props.values()) { const q = b.locate(t); b.mesh.visible = !!q; if (!q) continue; b.mesh.scale.setScalar(b.remaining(t)); b.depthPush.value = q.hold ? this.actors.get(b.stages.filter((x) => x.t <= t).at(-1)?.hold)?.depthPush.value ?? 0 : 0; const lying = !q.hold && FLAT_PROPS.has(b.data.kind); b.mesh.rotation.order = 'YXZ'; b.mesh.rotation.set(lying ? -Math.PI / 2 : 0, lying ? radians(b.data.turn ?? 12) : Math.atan2(k.px - q.x, k.pz - q.z), 0);
      if (lying) { const s = (propOf(b.data)[1] * (b.data.scale ?? 1)) / 2, a = b.mesh.rotation.y; b.mesh.position.set(q.x + Math.sin(a) * s, q.y + 0.008, q.z + Math.cos(a) * s); } else b.mesh.position.set(q.x, q.y, q.z); }
    this.liveSet?.draw?.(t); for (const m of this.modules) { const on = t >= (m.start ?? -1) && t <= (m.until ?? 1e9); m.group.visible = m.on = on; if (on) this.runModule(m, t); }
    if (this.backdrop && this.modules.some((m) => m.layers.some((l) => l.behind))) { const { c, paint, texture } = this.backdrop; paint(); for (const m of this.modules) if (m.on) for (const l of m.layers) if (l.behind) c.drawImage(l.k, 0, 0, this.w, this.h); texture.needsUpdate = true; }
  }
  runModule(m, t) {
    for (const l of m.layers) { l.c.reset(); l.texts.length = 0; }
    m.live.draw(t - (m.layers.length || this.R.lines ? m.begin : Math.max(0, m.start ?? 0)), t);
  }
  addFinish(P) { const s = this.style.characters.after, c = P.c, W = P.canvas.width, H = P.canvas.height; c.setTransform(1, 0, 0, 1, 0, 0); // paper edge and texture for other styles
    if (s.edge) { const b = (this._b ??= document.createElement('canvas')); b.width = W; b.height = H; const d = b.getContext('2d'); d.drawImage(P.canvas, 0, 0); d.globalCompositeOperation = 'source-in'; d.fillStyle = s.edge; d.fillRect(0, 0, W, H); const n = P.density * s.width; c.globalCompositeOperation = 'destination-over'; for (let a = 0; a < 16; a++) c.drawImage(b, Math.cos(a * 0.3927) * n, Math.sin(a * 0.3927) * n); if (s.falloff) { d.fillStyle = s.falloff; d.fillRect(0, 0, W, H); c.drawImage(b, n * 1.6, n * 1.8); } }
    if (s.speckle) { if (!this._t) { const n = (this._t = document.createElement('canvas')); n.width = n.height = 256; const d = n.getContext('2d'), q = d.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const v = random('butir', i); q.data.set([60, 30, 50, v < s.speckle ? 150 * random('b2', i) : 0], i * 4); } d.putImageData(q, 0, 0); } c.globalCompositeOperation = 'source-atop'; c.fillStyle = c.createPattern(this._t, 'repeat'); c.fillRect(0, 0, W, H); }
    c.globalCompositeOperation = 'source-over'; }

  /** Draw the frame at time t to this.canvas. */
  draw(t) {
    const n = this.samples, c = this.c, shutter = (this.style.finish.blur / this.R.fps);
    for (let i = 0; i < n; i++) { this.setTime(n > 1 ? t + shutter * (i / (n - 1) - 0.5) : t); this.post.draw(this.r, this.scene, this.cam, this.focus, random('grain', Math.round(t * 1000), i)); c.globalAlpha = 1 / (i + 1); c.drawImage(this.r.domElement, 0, 0); }
    c.globalAlpha = 1; for (const m of this.modules) if (m.on && m.layers.some((l) => !l.behind)) { if (n > 1) this.runModule(m, t); for (const l of m.layers) if (!l.behind) c.drawImage(l.k, 0, 0, this.w, this.h); }
    drawCards(c, this.R.card ?? [], t, this.w, this.h, this.cardImages); if (!(this.R.card ?? []).some((k) => k.kind === 'outro' && t >= k.t && t < k.until)) this.subtitle(t); return this.canvas;
  }
  subtitle(t) {
    const s = (this.R.subtitle ?? []).find((x) => t >= x.t && t < x.until); if (!s) return; const c = this.c, H = this.style.type, u = this.w * 0.088 * (H.scale ?? 1), u2 = Math.min(1, 0.86 + (t - s.t) * 2.2);
    c.save(); c.translate(this.w / 2, this.h * (s.y ?? 0.7)); c.font = `800 ${u}px "Baloo 2"`; const width = c.measureText(s.text).width, z = Math.min(1, (this.w * 0.88) / width) * u2; c.scale(z, z); c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = u * 0.24; c.strokeStyle = H.line; c.strokeText(s.text, 0, 0); c.fillStyle = s.color ?? H.content; c.fillText(s.text, 0, 0); c.restore();
  }

  /** Sounds born from motion: soles landing, props taken and put down, bodies sitting. */
  sounds() {
    const B = [];
    for (const P of this.actors.values()) {
      for (const r of P.segments) { if (!r.steps) continue; let previous = null;
        for (let t = r.t; t <= r.t + r.duration; t += 0.008) { const s = P.locate(t).u * r.distance_apart, c = 0.3 + s / (2 * r.steps), n = [Math.floor(c), Math.floor(c + 0.5)]; if (previous && (n[0] !== previous[0] || n[1] !== previous[1])) B.push({ t, name: 'langkah', who: P.name }); previous = n; } B.push({ t: r.t + r.duration * 0.97, name: 'langkah', who: P.name }); }
      for (const e of this.R.characters.find((x) => x.name === P.name).events ?? []) if (['take', 'put', 'sit', 'lie'].includes(e.do)) B.push({ t: e.t + (e.do === 'sit' ? 0.42 : e.do === 'lie' ? 0.6 : 0), name: { take: 'ambil', put: 'taruh', sit: 'duduk', lie: 'duduk' }[e.do], who: P.name });
    }
    return B.map((b) => ({ ...b, t: +b.t.toFixed(3) })).sort((a, b) => a.t - b.t);
  }

  /** Fraction of the face (eyes and mouth) that is covered, and by what. Computed from simple shapes, without drawing. */
  faceCover(P) {
    const { p, r } = this.state[P.name], K = this.cam.position, R = r.R, y = p.head_turn, world = onSheet;
    if (Math.cos(y) < 0.05) return { fraction: 0 };
    const points = [[-0.38, 0.05], [0.38, 0.05], [-0.2, -0.45], [0, -0.45], [0.2, -0.45], [0, -0.1]].map(([x, t]) => world(p, r.head.x + Math.sin(y + x) * R * 0.9, r.head.y + t * R)), blockers = {}; let n = 0;
    for (const q of points) { let blocker = null; const v = new THREE.Vector3(q.x, q.y, q.z).project(this.cam);
      if (Math.abs(v.x) > 1 || Math.abs(v.y) > 1) blocker = 'tepi gambar';
      for (const O of this.actors.values()) { if (blocker || O === P || !this.state[O.name]) continue; const o = this.state[O.name], L = onSheet(o.p, 0, 0), X = o.p.sheet?.X ?? [Math.cos(o.p.cameraHeading), 0, -Math.sin(o.p.cameraHeading)], Y = o.p.sheet?.Y ?? [0, 1, 0], [nx, ny, nz] = o.p.sheet?.N ?? [Math.sin(o.p.cameraHeading), 0, Math.cos(o.p.cameraHeading)], b = (q.x - K.x) * nx + (q.y - K.y) * ny + (q.z - K.z) * nz; if (Math.abs(b) < 1e-6) continue;
        const u = ((L.x - K.x) * nx + (L.y - K.y) * ny + (L.z - K.z) * nz) / b; if (u <= 0.02 || u >= 0.995) continue; const h = { x: K.x + (q.x - K.x) * u, y: K.y + (q.y - K.y) * u, z: K.z + (q.z - K.z) * u }, lx = (h.x - L.x) * X[0] + (h.y - L.y) * X[1] + (h.z - L.z) * X[2], ly = (h.x - L.x) * Y[0] + (h.y - L.y) * Y[1] + (h.z - L.z) * Y[2];
        if (Math.hypot((lx - o.r.head.x) / (o.r.R * 1.08), (ly - o.r.head.y) / o.r.R) < 1 || (Math.abs(lx - o.r.base.x) < O.card.body.width * 0.5 && ly > 0.3 && ly < o.r.neck.y)) blocker = O.name; }
      for (const b of this.props.values()) { if (blocker || !b.mesh.visible || b.mesh.rotation.x) continue; const m = b.mesh.position, [w, l] = propOf(b.data), s = b.data.scale ?? 1, c = { x: m.x, y: m.y + (l * s) / 2, z: m.z }, d = Math.hypot(q.x - K.x, q.z - K.z), e = Math.hypot(c.x - K.x, c.z - K.z); if (e > d + 0.02) continue;
        const u = e / d, dx = K.x + (q.x - K.x) * u - c.x, dy = K.y + (q.y - K.y) * u - c.y, dz = K.z + (q.z - K.z) * u - c.z; if (Math.abs(dy) < (l * s) * 0.45 && Math.hypot(dx, dz) < w * s * 0.4) blocker = b.data.name; }
      if (!blocker && (this.set.obstacles ?? []).some((k) => !holds(k, q) && hitsBox(K, q, k) < 0.93)) blocker = 'perabot';
      if (blocker) { n += 1; blockers[blocker] = (blockers[blocker] ?? 0) + 1; } }
    return { fraction: +(n / points.length).toFixed(2), ...(n ? { by: Object.entries(blockers).sort((x, z) => z[1] - x[1])[0][0] } : {}) };
  }
  /** The author of a module cannot see its picture, so remember where its words land while a report is being made. */
  recordText(l) {
    for (const name of ['fillText', 'strokeText']) { const paint = l.c[name].bind(l.c); l.c[name] = (text, x, y, ...rest) => { paint(text, x, y, ...rest); if (!this.reporting || !String(text).trim() || l.c.globalAlpha < 0.35) return;
      const q = l.c.measureText(text), M = l.c.getTransform(), P = [[-q.actualBoundingBoxLeft, -q.actualBoundingBoxAscent], [q.actualBoundingBoxRight, -q.actualBoundingBoxAscent], [-q.actualBoundingBoxLeft, q.actualBoundingBoxDescent], [q.actualBoundingBoxRight, q.actualBoundingBoxDescent]].map(([a, b]) => M.transformPoint({ x: x + a, y: y + b }));
      const X = P.map((p) => p.x), Y = P.map((p) => p.y); l.texts.push({ text: String(text).slice(0, 40), box: [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)].map(Math.round), size: Math.round(parseFloat(l.c.font.match(/([\d.]+)px/)?.[1] ?? 0) * Math.hypot(M.a, M.b)) }); }; }
  }
  /** What the modules painted: their words, and the part of the frame that is used [x0, y0, x1, y1] as fractions. */
  reportLayers() {
    const on = this.modules.filter((m) => m.on && m.layers.length); if (!on.length) return null;
    const W = 54, H = Math.round(54 * this.h / this.w), k = (this._small ??= Object.assign(document.createElement('canvas'), { width: W, height: H })), c = (k.c ??= k.getContext('2d', { willReadFrequently: true })); c.clearRect(0, 0, W, H); for (const m of on) for (const l of m.layers) c.drawImage(l.k, 0, 0, W, H);
    const d = c.getImageData(0, 0, W, H).data, b = [1, 1, 0, 0]; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) { const n = (i - 3) / 4, x = n % W, y = Math.floor(n / W); b[0] = Math.min(b[0], x / W); b[1] = Math.min(b[1], y / H); b[2] = Math.max(b[2], (x + 1) / W); b[3] = Math.max(b[3], (y + 1) / H); }
    return { texts: on.flatMap((m) => m.layers.flatMap((l) => l.texts.map((x) => ({ ...x, module: m.name })))), used: b[2] ? b.map((v) => +v.toFixed(2)) : null };
  }
  /** Screen data for quality checks: head and subtitle positions as screen fractions 0-1. */
  report(t) {
    this.reporting = true; this.setTime(t); this.reporting = false; this.cam.updateMatrixWorld(); const result = {}, painted = this.reportLayers();
    for (const P of this.actors.values()) { if (!this.state[P.name]) continue; const { p, r } = this.state[P.name], a = p.cameraHeading, toScreen = (x, y) => { const w = onSheet(p, x, y), v = new THREE.Vector3(w.x, w.y, w.z); const j = v.clone().applyMatrix4(this.cam.matrixWorldInverse).z; v.project(this.cam); return [(v.x + 1) / 2, (1 - v.y) / 2, -j]; };
      const c = toScreen(r.head.x, r.head.y), q = toScreen(r.head.x + r.R, r.head.y); result[P.name] = { head: [+c[0].toFixed(3), +c[1].toFixed(3)], radius: +Math.abs(q[0] - c[0]).toFixed(3), distance_apart: +c[2].toFixed(2), turn: +p.head_turn.toFixed(2), hand: r.hands.map((h) => toScreen(h.x, h.y).slice(0, 2).map((v) => +v.toFixed(3))), feet: [p.leg_left, p.leg_right].map((f) => ({ x: +(p.position.x + Math.cos(a) * f.x).toFixed(4), grounded: f.grounded ?? true })), position: [p.position.x, p.position.y, p.position.z], covered: this.faceCover(P) }; }
    const k = this.camera.at(t), c = { x: k.tx, y: k.ty, z: k.tz }, height = 2 * Math.hypot(k.px - k.tx, k.pz - k.tz) * Math.tan(radians(k.fov) / 2);
    return { t, camera: this.cam.position.toArray(), front: +this.camera.foreground({ x: k.px, y: k.py, z: k.pz }, c, height, t).toFixed(2), characters: result, ...(painted ? { painted } : {}) };
  }
}
