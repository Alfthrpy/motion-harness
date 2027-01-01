// Motion engine: meaningful events ("nengok ke Sari") become a pose at time t. Everything is a function of time.
import { BITES } from './props.js';
import { random, noise, radians, bump, smooth, clamp, wrapAngle, spring, channel } from './time.js';
import { toScreen } from './body.js';

const QUALITY = { biasa: [1, null], lembut: [1.35, 0.08], berat: [1.6, 0.05], ragu: [1.9, 0], tersentak: [0.45, 0.75], pegas: [1, 0.9] };
const FACE = { kelopak: 1, senyum: 0, alis: 0, alis_miring: 0, alis_beda: 0, belalak: 0, sipit: 0, pipi: 0, keringat: 0, gelombang: 0, mulut_miring: 0, lebar: 1, buka: 0, bulat: 0, tatap_y: 0 };
/** Hand motion while speaking: added to the hanging hand, in arm lengths. */
const SPEECH_GESTURES = [
  { lama: 1.15, kanan: { atas: 0.66, depan: 0.5, samping: 0.3 } }, // open palm
  { lama: 1.3, kanan: { atas: 0.56, depan: 0.45, samping: 0.26 }, kiri: { atas: 0.56, depan: 0.45, samping: 0.26 } }, // both hands
  { lama: 0.8, kanan: { atas: 0.5, depan: 0.62, samping: 0.08 } }, // forward beat
  { lama: 1.3, kanan: { atas: 0.84, depan: 0.34, samping: -0.3 } }, // hand to chest
  { lama: 1.1, kanan: { atas: 0.5, depan: 0.16, samping: 0.62 } }, // sweep to the side
];
/** Small listener reactions by feeling: [channel, start, duration, amount]. */
const LISTENING = {
  terima: [[['angguk', 0, 0.36, -0.17], ['angguk', 0.34, 0.34, -0.1]], [['angguk', 0, 0.45, -0.15], ['alis', 0, 0.8, 0.3]], [['miring_kepala', 0, 1.1, 0.11], ['alis', 0.05, 0.9, 0.35]]],
  ragu: [[['miring_kepala', 0, 1.3, 0.17], ['alis_beda', 0, 1.3, 0.6]], [['condong', 0, 1.2, 0.13], ['sipit', 0.05, 1.1, 0.3]], [['miring_kepala', 0, 1.2, -0.15], ['alis', 0, 1.0, -0.3]]],
  tolak: [[['kepala', 0, 0.32, 0.16], ['kepala', 0.26, 0.34, -0.15], ['alis', 0, 1.0, -0.35]], [['condong', 0, 1.1, -0.12], ['alis', 0, 1.1, -0.4]], [['miring_kepala', 0, 1.2, 0.13], ['sipit', 0, 1.1, 0.35]]],
  cemas: [[['condong', 0, 1.0, -0.13], ['belalak', 0, 0.9, 0.4]], [['angguk', 0, 0.3, -0.12], ['angguk', 0.24, 0.3, -0.12], ['angguk', 0.48, 0.3, -0.09]], [['gepeng', 0, 0.8, 0.05], ['alis', 0, 1.0, 0.5]]],
};
const REACTIONS = { bingung: 'ragu', curiga: 'ragu', sinis: 'ragu', datar: 'ragu', marah: 'tolak', kesal: 'tolak', kaget: 'cemas', takut: 'cemas', panik: 'cemas', gugup: 'cemas', malu: 'cemas' };
const LIMITS = { angguk: 0.75, miring_kepala: 0.6, miring_badan: 1.5, condong: 0.9, jongkok: 1, gepeng: 0.35 };

export class Actor {
  /** data: {nama, letak:[x,y,z], hadap, kejadian, emosi, duduk}. world: {locate(name, t), points, emotions, seed}. */
  constructor(card, data, world) {
    this.card = card; this.name = data.nama; this.world = world; this.seed = `${world.seed}/${data.nama}`;
    this.g = { cepat: 1, lentur: 0.3, ancang: 0.08, berat: 0.5, gelisah: 0.5, bungkuk: 0, ...card.gerak };
    this.appearsAt = data.muncul ?? -Infinity; this.leavesAt = Infinity; this.pulses = []; this.walks = []; this.blinks = []; this.warnings = [];
    const L = (this.L = card.badan.lengan * 2), rest = { samping: 0.012 / L, atas: -0.93, depan: 0.1 };
    this.restHand = rest;
    const initial = { hadap: radians(data.hadap ?? 0), kepala: 0, tatap: 0, angguk: 0, miring_kepala: 0, miring_badan: 0, condong: this.g.bungkuk, duduk: data.duduk ? 1 : 0,
      tinggi_duduk: data.duduk?.tinggi ?? 0.46, gepeng: 0, naik: 0, jongkok: 0, geser: 0, tunjuk_kiri: 0, tunjuk_kanan: 0 };
    for (const s of ['kiri', 'kanan']) for (const k of ['samping', 'atas', 'depan']) initial[`tangan_${s}_${k}`] = rest[k];
    for (const [k, v] of Object.entries(FACE)) initial[k] = v;
    this.keys = Object.fromEntries(Object.entries(initial).map(([k, v]) => [k, [{ t: -99, v }]]));
    this.keys.kepala[0].v = (t) => this.valueAt('hadap', t); // head and eyes hold world angles
    this.keys.tatap[0].v = (t) => this.valueAt('kepala', t);
    this.segments = [{ t: -99, lama: 0, dari: data.letak, ke: data.letak }];
    this.seated = !!data.duduk; this.chairHeading = radians(data.hadap ?? 0);
    if (data.emosi) this.setEmotion(data.emosi, -5);
    for (const e of [...(data.kejadian ?? [])].sort((a, b) => a.t - b.t)) this.apply(e);
    for (const k of Object.values(this.keys)) k.sort((a, b) => a.t - b.t);
    this.speech = data.ucapan ?? []; // [{t, buka, bulat}]
    this.stresses = data.tekanan ?? []; // times of the stressed syllables
    this.speechGestures();
    const deliberate = [...this.blinks]; // idle blinks are not synchronised between characters, and do not crowd meaningful blinks
    for (let i = 0; i < 80; i++) { const t = i * 3.6 + random(this.seed, 'kedip', i) * 2.6; if (!deliberate.some((b) => Math.abs(b - t) < 0.9)) this.blinks.push(t); }
  }

  /** A free hand joins the speech on stressed words; a hand that is holding, pointing, or already moving is left alone. */
  speechGestures() {
    const busyUntil = { kiri: -9, kanan: -9 }; let previous = -1;
    const isFree = (s, t, duration) => t >= busyUntil[s] - 0.3 && this.valueAt(`tangan_${s}_atas`, t) < -0.6 && !['atas', 'samping', 'depan'].some((x) => this.keys[`tangan_${s}_${x}`].some((q) => q.t > t - 0.7 && q.t < t + duration + 0.1 && q.t > 0));
    for (const [i, t] of this.stresses.entries()) {
      const r = random(this.seed, 'tekan', i);
      this.pulses.push({ k: 'angguk', t: t - 0.08, lama: 0.34, v: -0.06 - 0.07 * r }, { k: 'miring_kepala', t: t - 0.1, lama: 0.9, v: (random(this.seed, 'miring', i) - 0.5) * 0.16 }, { k: 'condong', t: t - 0.1, lama: 0.8, v: 0.03 + 0.05 * r });
      if (r > 0.8 + this.g.gelisah * 0.2) continue; // sometimes the hands rest; restless people pause less often
      let n = Math.floor(random(this.seed, 'isyarat', i) * SPEECH_GESTURES.length); if (n === previous) n = (n + 1) % SPEECH_GESTURES.length;
      const q = SPEECH_GESTURES[n], primary = random(this.seed, 'sisi', i) < 0.62 ? 'kanan' : 'kiri', secondary = primary === 'kanan' ? 'kiri' : 'kanan', amount = 0.82 + 0.3 * random(this.seed, 'besar', i), duration = q.lama / this.g.cepat ** 0.5;
      const used = q.kiri ? BOTH.filter((s) => isFree(s, t, duration)) : [[primary, secondary].find((s) => isFree(s, t, duration))].filter(Boolean);
      for (const s of used) { for (const [x, v] of Object.entries(q.kanan)) this.pulses.push({ k: `tangan_${s}_${x}`, t: t - 0.3 * duration, lama: duration, v: v * amount }); busyUntil[s] = t + 0.7 * duration; }
      if (used.length) previous = n;
    }
  }
  /** Present on stage; characters who have not entered or have already left are not drawn. */
  isPresent(t) { return t >= this.appearsAt && t <= this.leavesAt; }

  optionsFor(k) {
    const { cepat: speed, lentur: bounce, ancang: windup, berat: heft } = this.g;
    if (k === 'hadap') return { lama: 0.75 / speed, lentur: bounce * 0.4, ancang: windup * 0.5, sudut: true };
    if (k === 'kepala') return { lama: 0.48 / speed, lentur: bounce * 0.75, ancang: windup, sudut: true };
    if (k === 'tatap') return { lama: 0.16, lentur: 0, sudut: true };
    if (k.startsWith('tangan')) return { lama: 0.5 / speed, lentur: bounce, ancang: windup * 1.3 };
    if (k in FACE) return { lama: 0.26 / speed, lentur: bounce * 0.5 };
    return { lama: (0.5 + heft * 0.25) / speed, lentur: bounce * 0.7, ancang: windup };
  }
  valueAt(k, t) { return channel(this.keys[k], t, this.optionsFor(k)); }
  addKey(k, t, v, options = {}) { (this.keys[k] ??= [{ t: -99, v: 0 }]).push({ t, v, ...options }); }
  /** The other hand is holding a prop. */
  otherHandHolds(e) { return e.tangan === 'kiri' || e.tangan === 'tanpa'; }
  moveHand(s, t, p, options) { if (s === 'tanpa') return; for (const k of ['samping', 'atas', 'depan']) if (p[k] !== undefined) this.addKey(`tangan_${s}_${k}`, t, p[k], options); }

  locate(t) {
    let i = this.segments.length - 1; while (i > 0 && this.segments[i].t > t) i--;
    const r = this.segments[i], u = r.lama ? smooth((t - r.t) / r.lama) : 1;
    const y = r.dari[1] + (r.ke[1] - r.dari[1]) * u;
    if (r.jalur) { const q = pointOnPath(r.jalur, u); return { x: q.x, y, z: q.z, heading: q.heading, segment: r, u }; }
    return { x: r.dari[0] + (r.ke[0] - r.dari[0]) * u, y, z: r.dari[2] + (r.ke[2] - r.dari[2]) * u, segment: r, u };
  }
  angleTo(name, t) {
    const p = this.locate(t), q = this.world.locate(name, t, this.name);
    return q ? Math.atan2(q.x - p.x, q.z - p.z) : this.valueAt('hadap', t);
  }
  /** Direction of the target as {sudut: function of time, angguk}. */
  aim(to, t0) {
    const h0 = this.valueAt('hadap', t0), d = radians;
    const side = { kiri: -62, kanan: 62 }[to];
    if (side !== undefined) { return { sudut: () => h0 + d(side), angguk: 0 }; } // left and right are from the viewer's side when the character faces them
    if (to === 'atas' || to === 'bawah') return { sudut: () => h0, angguk: to === 'atas' ? 0.42 : -0.42 };
    if (to === 'depan') return { sudut: (t) => this.valueAt('hadap', t), angguk: 0 };
    const q = this.world.locate(to, t0, this.name), p = this.locate(t0);
    if (!q) this.warnings.push(`${this.name}: sasaran "${to}" tidak ditemukan`);
    const away = q ? Math.hypot(q.x - p.x, q.z - p.z) : 1, eyeHeight = this.card.badan.kaki + this.card.badan.tinggi + this.card.kepala.jari;
    return { sudut: (t) => this.angleTo(to, t), angguk: q ? clamp(Math.atan2(q.y - eyeHeight - p.y, Math.max(0.5, away)) * 0.7, -0.5, 0.5) : 0 };
  }
  lookToward(to, t, options = {}) {
    const a = this.aim(to, t), diff = Math.abs(wrapAngle(a.sudut(t) - this.valueAt('kepala', t)));
    const bounded = (q) => { const h = this.valueAt('hadap', q); return h + clamp(wrapAngle(a.sudut(q) - h), -1.35, 1.35); };
    const duration = (0.34 + 0.2 * (diff / 1.5)) / this.g.cepat;
    this.addKey('tatap', t, a.sudut, options.mata);
    this.addKey('kepala', t + 0.07, bounded, { lama: duration, ...options });
    this.addKey('angguk', t + 0.07, a.angguk, { lama: duration });
    if (diff > 0.35) this.blinks.push(t + 0.03);
    const needed = wrapAngle(a.sudut(t) - this.valueAt('hadap', t));
    if (this.valueAt('duduk', t) > 0.5) { const k = this.chairHeading ?? 0, target = k + clamp(wrapAngle(a.sudut(t) - k) * 0.4, -0.5, 0.5); if (Math.abs(needed) > 0.95) this.addKey('hadap', t + 0.16, target); return; } // the hip stays on the chair; only the shoulders follow a little
    if (Math.abs(needed) > 0.95) this.addKey('hadap', t + 0.16, this.valueAt('hadap', t) + needed - Math.sign(needed) * 0.5);
  }
  setEmotion(name, t) {
    const e = this.world.emotions[name]; if (!e) { this.warnings.push(`${this.name}: emosi "${name}" tidak ada`); return; }
    for (const k of Object.keys(FACE)) if (!['buka', 'bulat'].includes(k)) this.addKey(k, t, e.wajah[k] ?? FACE[k]);
    for (const k of ['buka', 'bulat']) { const v = e.wajah[k] ?? 0; this.addKey(k, t, v); if (v && name !== 'tawa') this.addKey(k, t + 0.9, 0); }
    for (const k of ['condong', 'miring_kepala']) this.addKey(k, t + 0.06, (e.tubuh?.[k] ?? 0) + (k === 'condong' ? this.g.bungkuk : 0));
    if (e.tubuh?.angguk) this.addKey('angguk', t + 0.06, e.tubuh.angguk);
  }

  apply(e) {
    const { t } = e, k = e.lakukan;
    if (k && typeof k === 'object') return this.sequence(k, t);
    const f = ACTIONS[k];
    if (!f) { this.warnings.push(`${this.name}: aksi "${k}" tidak dikenal`); return; }
    f.call(this, e, t);
  }
  /** Free motion of body parts. Angles in degrees, hands in arm lengths, distances in metres. */
  sequence(r, t0) {
    const map = { kepala: { putar: 'kepala', angkat: 'angguk', miring: 'miring_kepala' }, badan: { putar: 'hadap', miring: 'miring_badan', condong: 'condong', naik: 'naik', jongkok: 'jongkok', geser: 'geser', gepeng: 'gepeng' } };
    const angles = ['angguk', 'miring_kepala', 'miring_badan', 'condong'];
    const touched = new Map(); let t = t0, end = t0;
    for (const l of r.langkah ?? []) {
      t += l.sesudah ?? 0;
      const [factor, bounce] = QUALITY[l.kualitas] ?? QUALITY.biasa, options = { lama: (l.lama ?? 0.45) * factor, ...(bounce === null ? {} : { lentur: bounce }) };
      end = Math.max(end, t + options.lama);
      const put = (k, v) => { if (!touched.has(k)) touched.set(k, this.keys[k]?.at(-1).v ?? 0); this.addKey(k, t, v, options); };
      for (const [part, fields] of Object.entries(map)) for (const [n, k] of Object.entries(fields)) {
        const v = l[part]?.[n]; if (v === undefined) continue;
        if (k === 'kepala') { put(k, (q) => this.valueAt('hadap', q) + radians(v)); put('tatap', (q) => this.valueAt('kepala', q)); } else if (k === 'hadap') put(k, this.valueAt('hadap', t) + radians(v));
        else put(k, angles.includes(k) ? radians(v) : v);
      }
      for (const s of ['kiri', 'kanan']) for (const [n, v] of Object.entries(l[`tangan_${s}`] ?? {})) if (`tangan_${s}_${n}` in this.keys) put(`tangan_${s}_${n}`, v);
      for (const [n, v] of Object.entries(l.wajah ?? {})) if (n in FACE) put(n, v);
    }
    if (r.kembali !== false) for (const [k, v] of touched) if (k !== 'hadap') this.addKey(k, end + (r.tahan ?? 0.25), v);
  }

  mouthAt(t) { // mouth shape from speech: smooth interpolation between sounds
    const u = this.speech; if (!u.length || t < u[0].t - 0.1 || t > u.at(-1).t + 0.15) return null;
    let a = 0, b = u.length - 1; while (b - a > 1) { const m = (a + b) >> 1; u[m].t <= t ? (a = m) : (b = m); }
    const s = smooth((t - u[a].t) / Math.max(0.02, u[b].t - u[a].t));
    return { buka: u[a].buka + (u[b].buka - u[a].buka) * s, bulat: u[a].bulat + (u[b].bulat - u[a].bulat) * s };
  }

  /** Full pose at time t, seen from the camera at point cam {x, z}. */
  pose(t, cam, cheat = 0.5) {
    const p = {}; const L = this.L, g = this.g;
    for (const k of Object.keys(this.keys)) p[k] = this.valueAt(k, t);
    for (const d of this.pulses) p[d.k] = (p[d.k] ?? 0) + d.v * bump(t - d.t, d.lama);
    const q = this.locate(t), cameraHeading = Math.atan2(cam.x - q.x, cam.z - q.z);
    const toView = (h) => { const y = wrapAngle(h - cameraHeading); return y - cheat * Math.sin(y); }; // characters open up slightly to the camera, as on a stage
    p.putar_badan = toView(p.hadap);
    p.putar_kepala = toView(p.kepala) + noise(t * 0.45, this.seed + 'kx') * 0.035;
    p.tatap_x = clamp(Math.sin(wrapAngle(p.tatap - p.kepala)) * 1.25 + (p.lirik ?? 0), -1, 1);
    p.susul = clamp(-(toView(p.kepala) - toView(channel(this.keys.kepala, t - 0.1, this.optionsFor('kepala')))) * 2.2, -1, 1);
    p.angguk += noise(t * 0.5, this.seed + 'ky') * 0.02;
    p.miring_kepala += noise(t * 0.35, this.seed + 'kr') * 0.025 + p.miring_badan * -0.25;
    p.napas = Math.sin((t / (3.4 - g.gelisah * 0.6) + random(this.seed)) * 2 * Math.PI);
    const sway = noise(t / (5 - g.gelisah * 2), this.seed + 'tumpu'); // body weight shifts between the feet
    if (!p.duduk || p.duduk < 0.1) { p.geser += sway * 0.018; p.miring_badan += sway * 0.018; }
    p.kedip = 0; for (const b of this.blinks) p.kedip = Math.max(p.kedip, bump(t - b, 0.19) ** 0.7);
    const m = this.mouthAt(t); if (m) { p.buka = Math.max(p.buka * 0.3, m.buka); p.bulat = m.bulat; if (p.sipit > 0.8 && p.buka < 0.1) p.sipit = 1; }

    const feet = [{ x: 0, y: 0 }, { x: 0, y: 0 }], r = q.segment; // steps: a planted sole stays still on the floor
    if (r.langkah && t > r.t && t < r.t + r.lama) {
      const s = q.u * r.jarak, c = 0.3 + s / (2 * r.langkah), heading = wrapAngle((q.heading ?? Math.atan2(r.ke[0] - r.dari[0], r.ke[2] - r.dari[2])) - cameraHeading);
      const ease = clamp(Math.min(s, r.jarak - s) / (r.langkah * 0.5));
      for (const i of [0, 1]) {
        const ci = c + i * 0.5, n = Math.floor(ci), f = ci - n, swing = clamp((f - 0.6) / 0.4);
        const rel = (n + 0.3 + smooth(swing) - ci) * 2 * r.langkah, l = toScreen(0, 0, rel, heading);
        feet[i] = { x: l.x, y: Math.sin(Math.PI * swing) * 0.085 * (i && s < r.langkah ? ease : 1) * Math.max(ease, 0.15) + Math.max(0, l.y) * 0.5, rel, menapak: swing === 0 };
      }
      const phase = 2 * Math.PI * c, a = 0.5 * ease;
      if (p.tangan_kiri_atas < -0.6) p.tangan_kiri_depan += Math.sin(phase) * a; if (p.tangan_kanan_atas < -0.6) p.tangan_kanan_depan -= Math.sin(phase) * a;
      p.naik += Math.abs(Math.sin(phase)) * 0.028 * ease; p.miring_badan += Math.sin(phase) * 0.03 * ease; p.condong += 0.07 * ease;
      feet.forEach((k) => { k.y = Math.max(0, k.y - Math.abs(Math.sin(phase)) * 0.028 * ease); });
    }
    p.kaki_kiri = feet[0]; p.kaki_kanan = feet[1];
    for (const [k, b] of Object.entries(LIMITS)) p[k] = clamp(p[k], k === 'gepeng' || k === 'jongkok' ? (k === 'jongkok' ? 0 : -b) : -b, b);
    p.naik = Math.max(0, p.naik);
    for (const s of ['kiri', 'kanan']) p[`tangan_${s}`] = { samping: p[`tangan_${s}_samping`] * L, atas: p[`tangan_${s}_atas`] * L, depan: p[`tangan_${s}_depan`] * L };
    p.letak = q; p.cameraHeading = cameraHeading;
    return p;
  }
}

/** Point on a bending path at fraction u (0-1), with the heading smoothed at corners. */
function pointOnPath(J, u) {
  const P = (v) => { const lengths = J.slice(1).map((b, i) => Math.hypot(b[0] - J[i][0], b[1] - J[i][1])), total = lengths.reduce((a, b) => a + b, 0); let s = clamp(v) * total, i = 0; while (i < lengths.length - 1 && s > lengths[i]) s -= lengths[i++]; const k = lengths[i] ? s / lengths[i] : 0; return [J[i][0] + (J[i + 1][0] - J[i][0]) * k, J[i][1] + (J[i + 1][1] - J[i][1]) * k]; };
  const h = 0.035, r = [0, 0]; for (const d of [-1, -0.5, 0, 0.5, 1]) { const q = P(u + d * h * Math.min(1, u / h, (1 - u) / h)); r[0] += q[0] / 5; r[1] += q[1] / 5; }
  const a = P(u - 0.04), b = P(u + 0.04); return { x: r[0], z: r[1], heading: Math.atan2(b[0] - a[0], b[1] - a[1]) };
}

const BOTH = ['kiri', 'kanan'];
const ACTIONS = {
  /** Listener reaction; written by the engine, not by agents. */
  _simak(e, t) { const D = LISTENING[REACTIONS[e.rasa] ?? 'terima'], r = random(this.seed, 'simak', Math.round(t * 100)); for (const [k, m, duration, v] of D[Math.floor(r * D.length)]) this.pulses.push({ k, t: t + m, lama: duration, v }); },
  nengok(e, t) { this.lookToward(e.ke, t); },
  lirik(e, t) { const a = this.aim(e.ke, t); this.addKey('tatap', t, a.sudut); this.addKey('tatap_y', t, clamp(a.angguk * 2, -1, 1)); this.addKey('tatap_y', t + 1.2, 0); },
  hadap(e, t) { this.lookToward(e.ke, t); if (this.valueAt('duduk', t) > 0.5) return; const s = this.aim(e.ke, t).sudut(t); this.addKey('hadap', t + 0.14, s); },
  jalan(e, t) {
    const p = this.locate(t), q = this.world.locate(e.ke, t, this.name); if (!q) return this.warnings.push(`${this.name}: tujuan jalan "${e.ke}" tidak ada`);
    if (this.valueAt('duduk', t) > 0.5) { ACTIONS.berdiri.call(this, e, t); t += 0.45; }
    let dx = q.x - p.x, dz = q.z - p.z, j = Math.hypot(dx, dz);
    if (q.tokoh) { const rest = Math.max(0, j - 1); dx *= rest / (j || 1); dz *= rest / (j || 1); j = rest; } // stop in front of the person
    const people = this.world.peopleAt?.(this.name, t) ?? [], crowded = !q.tokoh && e.ke !== 'luar' && people.some((o) => Math.hypot(o[0] - q.x, o[1] - q.z) < 0.85); // someone is already near the point: stand beside it
    if (crowded && !this.world.isTarget?.(e.ke) && this.world.points?.[e.ke]?.jenis === 'berdiri') { const s = this.world.foothold([p.x, p.z], [q.x, q.z], 1.1, people); if (s) { dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); } }
    const reaching = !q.tokoh && this.world.isTarget?.(e.ke); // table or prop: stop at a place that can reach it
    if (reaching) { const s = this.world.foothold([p.x, p.z], [q.x, q.z], this.L + 0.4, people); if (!s) return this.warnings.push(`${this.name}: tidak ada tempat berdiri di dekat ${e.ke} pada detik ${t.toFixed(1)}; taruh bendanya di titik lain`); dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); }
    const path = this.world.route?.([p.x, p.z], [p.x + dx, p.z + dz]); if (path?.length > 2) j = path.slice(1).reduce((n, a, i) => n + Math.hypot(a[0] - path[i][0], a[1] - path[i][1]), 0);
    if (j < 0.05) { if (e.ke === 'luar') this.leavesAt = t; return; }
    const speed = 1.0 * this.g.cepat * (e.cepat ?? 1), duration = e.lama ?? Math.max(0.5, (j / speed) * 1.25);
    const stride = 0.46 * (this.card.badan.kaki / 0.6) * Math.sqrt(e.cepat ?? 1), n = Math.max(1, Math.round(j / stride));
    this.segments.push({ t, lama: duration, dari: [p.x, p.y, p.z], ke: [p.x + dx, reaching ? p.y : q.lantai ?? p.y, p.z + dz], jarak: j, langkah: j / n, ...(path?.length > 2 ? { jalur: path } : {}) });
    const s = path?.length > 2 ? (u) => this.locate(Math.min(t + duration, Math.max(t, u + 0.12))).heading ?? Math.atan2(p.x + dx - path.at(-2)[0], p.z + dz - path.at(-2)[1]) : Math.atan2(dx, dz); this.addKey('tatap', t - 0.05, s); this.addKey('kepala', t, (u) => this.valueAt('hadap', u)); this.addKey('hadap', t - 0.02, s, { lama: 0.45 }); this.addKey('angguk', t, 0);
    const end = q.hadap !== undefined && !reaching ? radians(q.hadap) : q.tokoh || reaching ? Math.atan2(q.x - p.x - dx, q.z - p.z - dz) : null;
    if (end !== null) this.addKey('hadap', t + duration * 0.86, end); if (e.ke === 'luar') this.leavesAt = t + duration;
  },
  duduk(e, t) {
    const q = e.di ? this.world.locate(e.di, t, this.name) : null, p = this.locate(t);
    if (q) { this.segments.push({ t, lama: 0.5, dari: [p.x, p.y, p.z], ke: [q.x, q.lantai ?? 0, q.z] }); this.chairHeading = q.hadap !== undefined ? radians(q.hadap) : this.valueAt('hadap', t); if (q.hadap !== undefined) this.addKey('hadap', t - 0.1, radians(q.hadap)); this.addKey('tinggi_duduk', t - 0.5, q.tinggi ?? 0.46, { lama: 0.1 }); }
    this.addKey('duduk', t + 0.08, 1, { lama: 0.55, lentur: 0.15, ancang: 0 }); this.pulses.push({ k: 'condong', t, lama: 0.7, v: 0.35 }, { k: 'gepeng', t: t + 0.42, lama: 0.35, v: 0.06 });
  },
  berdiri(e, t) { this.pulses.push({ k: 'condong', t: t - 0.05, lama: 0.6, v: 0.4 }); this.addKey('duduk', t + 0.14, 0, { lama: 0.5, ancang: 0 }); },
  ambil(e, t) { this.reach(e, t, true); },
  taruh(e, t) { this.reach(e, t, false); },
  beri(e, t) { const s = e.tangan ?? 'kanan'; this.lookToward(e.ke, t - 0.1); this.moveHand(s, t, { samping: 0.05, atas: -0.25, depan: 0.95 }); this.moveHand(s, t + 0.75, this.restHand); },
  _terima(e, t) { const s = e.tangan ?? 'kanan'; this.lookToward(e.dari, t - 0.2); this.moveHand(s, t, { samping: 0.05, atas: -0.25, depan: 0.95 }); this.moveHand(s, t + 0.7, { samping: -0.1, atas: -0.5, depan: 0.62 }); },
  tunjuk(e, t) {
    const a = this.aim(e.ke, t), d = wrapAngle(a.sudut(t) - this.valueAt('hadap', t)), side = d < 0 ? 'kiri' : 'kanan', s = e.penuh?.length === 1 && e.penuh[0] === side ? (side === 'kiri' ? 'kanan' : 'kiri') : side, x = s === side ? Math.abs(Math.sin(d)) : -0.45 * Math.abs(Math.sin(d)); // the hand holding a prop is not used for pointing
    if (e.nengok !== false) this.lookToward(e.ke, t - 0.12);
    this.moveHand(s, t, { samping: x * 0.9, atas: clamp(-0.08 + a.angguk * 1.2, -0.5, 0.75), depan: Math.max(0.12, Math.cos(d)) * 0.9 }, { lentur: Math.max(0.5, this.g.lentur) });
    this.addKey(`tunjuk_${s}`, t, 1, { lama: 0.2 }); const end = t + (e.lama ?? 1.3); this.moveHand(s, end, this.restHand); this.addKey(`tunjuk_${s}`, end, 0, { lama: 0.2 });
  },
  lambai(e, t) { const s = e.tangan ?? 'kanan'; this.moveHand(s, t, { samping: 0.62, atas: 0.42, depan: 0.05 }); for (let i = 0; i < 3; i++) this.pulses.push({ k: `tangan_${s}_samping`, t: t + 0.3 + i * 0.34, lama: 0.34, v: -0.26 }); this.moveHand(s, t + 1.45, this.restHand); },
  angguk(e, t) { for (let i = 0; i < clamp(e.kali ?? 2, 1, 4); i++) this.pulses.push({ k: 'angguk', t: t + i * 0.3, lama: 0.34, v: -0.3 / (1 + i * 0.35) }); },
  geleng(e, t) { const n = clamp(e.kali ?? 2, 1, 4) * 2; for (let i = 0; i < n; i++) this.pulses.push({ k: 'kepala', t: t + i * 0.2, lama: 0.3, v: (i % 2 ? 1 : -1) * 0.42 * (1 - (i / n) * 0.45) }); this.blinks.push(t); },
  kaget(e, t) {
    this.setEmotion('kaget', t); this.pulses.push({ k: 'gepeng', t: t - 0.1, lama: 0.16, v: 0.1 }, { k: 'naik', t, lama: 0.32, v: this.valueAt('duduk', t) > 0.5 ? 0.03 : 0.09 }, { k: 'gepeng', t: t + 0.02, lama: 0.3, v: -0.09 }, { k: 'condong', t, lama: 0.9, v: -0.22 });
    for (const s of BOTH) { this.moveHand(s, t, { samping: 0.32, atas: -0.3, depan: 0.3 }, { lama: 0.25, lentur: 0.6 }); this.moveHand(s, t + 0.85, this.restHand); }
  },
  lompat(e, t) { const h = e.tinggi ?? 0.25, l = Math.sqrt(h) * 0.95; this.pulses.push({ k: 'jongkok', t: t - 0.28, lama: 0.4, v: 0.5 }, { k: 'naik', t: t + 0.04, lama: l, v: h }, { k: 'gepeng', t: t + 0.04, lama: l, v: -0.08 }, { k: 'jongkok', t: t + l - 0.04, lama: 0.4, v: 0.45 });
    for (const s of BOTH) this.pulses.push({ k: `tangan_${s}_atas`, t, lama: l + 0.15, v: 1.2 }, { k: `tangan_${s}_samping`, t, lama: l + 0.15, v: 0.5 }); },
  angkat_bahu(e, t) { for (const s of BOTH) { this.moveHand(s, t, { samping: 0.5, atas: -0.28, depan: 0.42 }); this.moveHand(s, t + 0.95, this.restHand); } this.pulses.push({ k: 'gepeng', t, lama: 1.0, v: -0.05 }, { k: 'miring_kepala', t, lama: 1.1, v: 0.16 }, { k: 'alis', t, lama: 1, v: 0.8 }); },
  lipat_tangan(e, t) { this.moveHand('kiri', t, { samping: -0.5, atas: -0.34, depan: 0.3 }); this.moveHand('kanan', t + 0.07, { samping: -0.48, atas: -0.42, depan: 0.3 }); },
  tangan_pinggang(e, t) { for (const s of BOTH) if (!e.penuh?.includes(s)) this.moveHand(s, t, { samping: 0.03, atas: -0.68, depan: 0.05 }); },
  pikir(e, t) { const s = e.tangan ?? 'kanan'; this.moveHand(s, t, { samping: -0.34, atas: 0.04, depan: 0.25 }); if (!this.otherHandHolds(e)) this.moveHand(s === 'kiri' ? 'kanan' : 'kiri', t, { samping: -0.46, atas: -0.42, depan: 0.3 }); this.addKey('miring_kepala', t, 0.1); this.addKey('tatap_y', t, 0.7); this.addKey('tatap_y', t + 1.4, 0); },
  makan(e, t) {
    const s = e.tangan ?? 'kanan', nearMouth = { samping: -0.36, atas: 0.09, depan: 0.5 }; this.moveHand(s, t, nearMouth, { lama: 0.32 });
    for (const x of BITES) { this.addKey('buka', t + x - 0.2, 0.9); this.addKey('buka', t + x, 0.05); this.pulses.push({ k: 'angguk', t: t + x - 0.14, lama: 0.3, v: -0.14 }, { k: `tangan_${s}_atas`, t: t + x + 0.06, lama: 0.5, v: -0.16 }); for (let i = 0; i < 2; i++) this.pulses.push({ k: 'lebar', t: t + x + 0.1 + i * 0.22, lama: 0.22, v: -0.3 }, { k: 'pipi', t: t + x + 0.1 + i * 0.22, lama: 0.24, v: 0.5 }); }
    this.addKey('senyum', t + 0.5, 0.6); this.moveHand(s, t + BITES[2] + 0.25, this.restHand);
  },
  tepuk_jidat(e, t) { const s = e.tangan ?? 'kanan'; this.moveHand(s, t, { samping: -0.42, atas: 0.78, depan: 0.5 }, { lama: 0.3, lentur: 0.2 }); this.pulses.push({ k: 'angguk', t: t + 0.16, lama: 0.5, v: -0.3 }); this.blinks.push(t + 0.16, t + 0.28, t + 0.4); this.moveHand(s, t + 1.1, this.restHand); },
  garuk_kepala(e, t) { const s = e.tangan ?? 'kanan'; this.moveHand(s, t, { samping: 0.15, atas: 1.0, depan: 0.05 }); for (let i = 0; i < 4; i++) this.pulses.push({ k: `tangan_${s}_atas`, t: t + 0.35 + i * 0.2, lama: 0.2, v: 0.1 }); this.addKey('miring_kepala', t, -0.14); this.moveHand(s, t + 1.35, this.restHand); this.addKey('miring_kepala', t + 1.35, 0); },
  angkat_tangan(e, t) { for (const s of BOTH) { this.moveHand(s, t, { samping: 0.48, atas: 0.8, depan: 0.1 }); this.moveHand(s, t + (e.lama ?? 1.2), this.restHand); } },
  condong(e, t) { this.addKey('condong', t, this.g.bungkuk + 0.38 * clamp(e.sejauh ?? 0.7, -1, 1)); },
  ketik(e, t) {
    if (e.hp) { // typing on a phone: phone at chest height, the other thumb taps, eyes look down at the screen
      const s = e.hp, l = s === 'kiri' ? 'kanan' : 'kiri', end = t + (e.lama ?? 2), n = Math.round((e.lama ?? 2) / 0.24);
      this.moveHand(s, t, { samping: -0.26, atas: -0.3, depan: 0.5 }); this.moveHand(l, t + 0.05, { samping: -0.4, atas: -0.44, depan: 0.5 }); this.addKey('angguk', t, -0.16); this.addKey('tatap_y', t, -0.8);
      for (let i = 2; i < n; i++) this.pulses.push({ k: `tangan_${l}_atas`, t: t + i * 0.24 + random(this.seed, 'hp', i) * 0.07, lama: 0.16, v: 0.05 });
      this.moveHand(s, end, this.restHand); this.moveHand(l, end, this.restHand); this.addKey('angguk', end, 0); this.addKey('tatap_y', end, 0); return;
    }
    const n = Math.round((e.lama ?? 2) / 0.17); for (const s of BOTH) { this.moveHand(s, t, { samping: -0.2, atas: -0.55, depan: 0.72 }); this.moveHand(s, t + (e.lama ?? 2), this.restHand); } for (let i = 2; i < n; i++) this.pulses.push({ k: `tangan_${BOTH[i % 2]}_atas`, t: t + i * 0.17 + random(this.seed, 'ketik', i) * 0.05, lama: 0.15, v: 0.09 }); },
  gemetar(e, t) { const n = Math.round((e.lama ?? 1.2) / 0.07); for (let i = 0; i < n; i++) this.pulses.push({ k: 'geser', t: t + i * 0.07, lama: 0.09, v: (i % 2 ? 1 : -1) * 0.012 }, { k: 'miring_kepala', t: t + i * 0.07, lama: 0.09, v: (i % 2 ? 1 : -1) * 0.03 }); },
  santai(e, t) { for (const s of BOTH) this.moveHand(s, t, this.restHand); this.addKey('condong', t, this.g.bungkuk); this.addKey('miring_kepala', t, 0); },
  emosi(e, t) { this.setEmotion(e.jadi, t); },
};

/** The hand reaches a world point, then returns. The prop changes hands exactly when the hand arrives (see props.js). */
Actor.prototype.reach = function reaching(e, t, taking) {
  const s = e.tangan ?? 'kanan', q = this.world.locate(taking ? e.benda : (e.di ?? `asal:${e.benda}`), t, this.name), p = this.locate(t);
  if (!q) return this.warnings.push(`${this.name}: tidak menemukan ${taking ? e.benda : e.di ?? e.benda}`);
  const h = this.valueAt('hadap', t), d = wrapAngle(Math.atan2(q.x - p.x, q.z - p.z) - h), j = Math.hypot(q.x - p.x, q.z - p.z), b = this.card.badan;
  if (j > this.L + 0.55) this.warnings.push(`${this.name}: ${e.benda} terlalu jauh (${j.toFixed(1)} m) untuk diraih pada detik ${t.toFixed(1)}; tambahkan {"lakukan": "jalan", "ke": "${taking ? e.benda : e.di ?? 'titik taruhnya'}"} di baris sebelumnya`);
  const side = s === 'kiri' ? -1 : 1, y = (q.y - p.y - b.kaki - b.tinggi * 0.84) / this.L;
  this.lookToward(taking ? e.benda : (e.di ?? `asal:${e.benda}`), t - 0.42);
  this.moveHand(s, t - 0.3, { samping: clamp((Math.sin(d) * j * side - b.lebar * 0.43) / this.L, -0.6, 1), atas: clamp(y, -0.9, 0.9), depan: clamp((Math.cos(d) * j) / this.L, 0, 1) }, { lama: 0.42, lentur: 0.1 });
  this.pulses.push({ k: 'condong', t: t - 0.3, lama: 0.9, v: 0.12 });
  this.moveHand(s, t + 0.16, taking ? { samping: -0.1, atas: -0.5, depan: 0.62 } : this.restHand);
};
export const actionNames = Object.keys(ACTIONS).filter((k) => !k.startsWith('_'));
