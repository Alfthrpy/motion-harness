// Motion engine: meaningful events ("nengok ke Sari") become a pose at time t. Everything is a function of time.
import { BITES } from './props.js';
import { mix, random, noise, radians, bump, smooth, clamp, wrapAngle, spring, channel } from './time.js';
import { toScreen } from './body.js';

const QUALITY = { plain: [1, null], soft: [1.35, 0.08], heavy: [1.6, 0.05], hesitant: [1.9, 0], jerky: [0.45, 0.75], springy: [1, 0.9] };
const FACE = { eyelids: 1, smile: 0, brows: 0, brow_tilt: 0, brow_split: 0, wide_eyes: 0, squint: 0, cheeks: 0, sweat: 0, waver: 0, mouth_tilt: 0, width: 1, open: 0, round: 0, gaze_y: 0 };
/** Hand motion while speaking: added to the hanging hand, in arm lengths. */
const SPEECH_GESTURES = [
  { duration: 1.15, right: { top: 0.66, front: 0.5, side: 0.3 } }, // open palm
  { duration: 1.3, right: { top: 0.56, front: 0.45, side: 0.26 }, left: { top: 0.56, front: 0.45, side: 0.26 } }, // both hands
  { duration: 0.8, right: { top: 0.5, front: 0.62, side: 0.08 } }, // forward beat
  { duration: 1.3, right: { top: 0.84, front: 0.34, side: -0.3 } }, // hand to chest
  { duration: 1.1, right: { top: 0.5, front: 0.16, side: 0.62 } }, // sweep to the side
];
/** Small listener reactions by feeling: [channel, start, duration, amount]. */
const LISTENING = {
  receive: [[['nod', 0, 0.36, -0.17], ['nod', 0.34, 0.34, -0.1]], [['nod', 0, 0.45, -0.15], ['brows', 0, 0.8, 0.3]], [['head_tilt', 0, 1.1, 0.11], ['brows', 0.05, 0.9, 0.35]]],
  hesitant: [[['head_tilt', 0, 1.3, 0.17], ['brow_split', 0, 1.3, 0.6]], [['lean', 0, 1.2, 0.13], ['squint', 0.05, 1.1, 0.3]], [['head_tilt', 0, 1.2, -0.15], ['brows', 0, 1.0, -0.3]]],
  refuse: [[['head', 0, 0.32, 0.16], ['head', 0.26, 0.34, -0.15], ['brows', 0, 1.0, -0.35]], [['lean', 0, 1.1, -0.12], ['brows', 0, 1.1, -0.4]], [['head_tilt', 0, 1.2, 0.13], ['squint', 0, 1.1, 0.35]]],
  worry: [[['lean', 0, 1.0, -0.13], ['wide_eyes', 0, 0.9, 0.4]], [['nod', 0, 0.3, -0.12], ['nod', 0.24, 0.3, -0.12], ['nod', 0.48, 0.3, -0.09]], [['squash', 0, 0.8, 0.05], ['brows', 0, 1.0, 0.5]]],
};
const REACTIONS = { confused: 'hesitant', suspicious: 'hesitant', sarcastic: 'hesitant', flat: 'hesitant', angry: 'refuse', annoyed: 'refuse', surprised: 'worry', scared: 'worry', panicked: 'worry', nervous: 'worry', embarrassed: 'worry' };
const LIMITS = { nod: 0.75, head_tilt: 0.6, body_tilt: 1.5, lean: 0.9, crouch: 1, squash: 0.35 };

export class Actor {
  /** data: {nama, letak:[x,y,z], hadap, kejadian, emosi, duduk}. world: {locate(name, t), points, emotions, seed}. */
  constructor(card, data, world) {
    this.card = card; this.name = data.name; this.world = world; this.seed = `${world.seed}/${data.name}`;
    this.g = { speed: 1, bounce: 0.3, windup: 0.08, weight: 0.5, restless: 0.5, stoop: 0, ...card.motion };
    this.appearsAt = data.appears ?? -Infinity; this.leavesAt = Infinity; this.pulses = []; this.walks = []; this.blinks = []; this.warnings = [];
    const L = (this.L = card.body.arm * 2), rest = { side: 0.012 / L, top: -0.93, front: 0.1 };
    this.restHand = rest;
    const initial = { facing: radians(data.facing ?? 0), head: 0, gaze: 0, nod: 0, head_tilt: 0, body_tilt: 0, lean: this.g.stoop, sit: data.sit ? 1 : 0, lie: data.lie ? 1 : 0,
      seat_height: data.sit?.height ?? 0.46, squash: 0, rise: 0, crouch: 0, shift: 0, point_left: 0, point_right: 0 };
    for (const s of ['left', 'right']) for (const k of ['side', 'top', 'front']) initial[`hand_${s}_${k}`] = rest[k];
    for (const [k, v] of Object.entries(FACE)) initial[k] = v;
    for (const d of card.drawn ?? []) if (d.name) for (const k of ['angle', 'grow', 'side', 'up']) initial[`drawn_${d.name}_${k}`] = 0; // parts drawn by hand can move too
    this.keys = Object.fromEntries(Object.entries(initial).map(([k, v]) => [k, [{ t: -99, v }]]));
    this.keys.head[0].v = (t) => this.valueAt('facing', t); // head and eyes hold world angles
    this.keys.gaze[0].v = (t) => this.valueAt('head', t);
    this.segments = [{ t: -99, duration: 0, from: data.position, to: data.position }];
    this.beds = data.lie ? [{ t: -99, ...data.lie }] : [];
    this.seated = !!data.sit; this.chairHeading = radians(data.facing ?? 0);
    if (data.emotion) this.setEmotion(data.emotion, -5);
    this.data = data; if (data.together) return; // the scene applies everyone's events in one time order, then calls settle()
    for (const e of [...(data.events ?? [])].sort((a, b) => a.t - b.t)) this.apply(e);
    this.settle();
  }

  /** After the last event: keys in order, then what follows from the speech. */
  settle() {
    const data = this.data;
    for (const k of Object.values(this.keys)) k.sort((a, b) => a.t - b.t);
    this.speech = data.speech ?? []; // [{t, buka, bulat}]
    this.stresses = data.stresses ?? []; // times of the stressed syllables
    this.speechGestures();
    const deliberate = [...this.blinks]; // idle blinks are not synchronised between characters, and do not crowd meaningful blinks
    for (let i = 0; i < 80; i++) { const t = i * 3.6 + random(this.seed, 'kedip', i) * 2.6; if (!deliberate.some((b) => Math.abs(b - t) < 0.9)) this.blinks.push(t); }
  }

  /** A free hand joins the speech on stressed words; a hand that is holding, pointing, or already moving is left alone. */
  speechGestures() {
    const busyUntil = { left: -9, right: -9 }; let previous = -1;
    const isFree = (s, t, duration) => t >= busyUntil[s] - 0.3 && this.valueAt(`hand_${s}_top`, t) < -0.6 && !['top', 'side', 'front'].some((x) => this.keys[`hand_${s}_${x}`].some((q) => q.t > t - 0.7 && q.t < t + duration + 0.1 && q.t > 0));
    for (const [i, t] of this.stresses.entries()) {
      const r = random(this.seed, 'tekan', i);
      this.pulses.push({ k: 'nod', t: t - 0.08, duration: 0.34, v: -0.06 - 0.07 * r }, { k: 'head_tilt', t: t - 0.1, duration: 0.9, v: (random(this.seed, 'miring', i) - 0.5) * 0.16 }, { k: 'lean', t: t - 0.1, duration: 0.8, v: 0.03 + 0.05 * r });
      if (r > 0.8 + this.g.restless * 0.2) continue; // sometimes the hands rest; restless people pause less often
      let n = Math.floor(random(this.seed, 'isyarat', i) * SPEECH_GESTURES.length); if (n === previous) n = (n + 1) % SPEECH_GESTURES.length;
      const q = SPEECH_GESTURES[n], primary = random(this.seed, 'sisi', i) < 0.62 ? 'right' : 'left', secondary = primary === 'right' ? 'left' : 'right', amount = 0.82 + 0.3 * random(this.seed, 'besar', i), duration = q.duration / this.g.speed ** 0.5;
      const used = q.left ? BOTH.filter((s) => isFree(s, t, duration)) : [[primary, secondary].find((s) => isFree(s, t, duration))].filter(Boolean);
      for (const s of used) { for (const [x, v] of Object.entries(q.right)) this.pulses.push({ k: `hand_${s}_${x}`, t: t - 0.3 * duration, duration: duration, v: v * amount }); busyUntil[s] = t + 0.7 * duration; }
      if (used.length) previous = n;
    }
  }
  /** Present on stage; characters who have not entered or have already left are not drawn. */
  isPresent(t) { return t >= this.appearsAt && t <= this.leavesAt; }

  optionsFor(k) {
    const { speed: speed, bounce: bounce, windup: windup, weight: heft } = this.g;
    if (k === 'facing') return { duration: 0.75 / speed, bounce: bounce * 0.4, windup: windup * 0.5, angled: true };
    if (k === 'head') return { duration: 0.48 / speed, bounce: bounce * 0.75, windup: windup, angled: true };
    if (k === 'gaze') return { duration: 0.16, bounce: 0, angled: true };
    if (k.startsWith('hand')) return { duration: 0.5 / speed, bounce: bounce, windup: windup * 1.3 };
    if (k in FACE) return { duration: 0.26 / speed, bounce: bounce * 0.5 };
    return { duration: (0.5 + heft * 0.25) / speed, bounce: bounce * 0.7, windup: windup };
  }
  valueAt(k, t) { return channel(this.keys[k], t, this.optionsFor(k)); }
  addKey(k, t, v, options = {}) { (this.keys[k] ??= [{ t: -99, v: 0 }]).push({ t, v, ...options }); }
  /** The other hand is holding a prop. */
  otherHandHolds(e) { return e.hand === 'left' || e.hand === 'none'; }
  moveHand(s, t, p, options) { if (s === 'none') return; for (const k of ['side', 'top', 'front']) if (p[k] !== undefined) this.addKey(`hand_${s}_${k}`, t, p[k], options); }

  locate(t) {
    let i = this.segments.length - 1; while (i > 0 && this.segments[i].t > t) i--;
    const r = this.segments[i], u = r.duration ? smooth((t - r.t) / r.duration) : 1;
    const y = r.from[1] + (r.to[1] - r.from[1]) * u;
    if (r.path) { const q = pointOnPath(r.path, u); return { x: q.x, y, z: q.z, heading: q.heading, segment: r, u }; }
    return { x: r.from[0] + (r.to[0] - r.from[0]) * u, y, z: r.from[2] + (r.to[2] - r.from[2]) * u, segment: r, u };
  }
  angleTo(name, t) {
    const p = this.locate(t), q = this.world.locate(name, t, this.name);
    return q ? Math.atan2(q.x - p.x, q.z - p.z) : this.valueAt('facing', t);
  }
  /** Direction of the target as {sudut: function of time, angguk}. */
  aim(to, t0) {
    const h0 = this.valueAt('facing', t0), d = radians;
    const side = { left: -62, right: 62 }[to];
    if (side !== undefined) { return { angled: () => h0 + d(side), nod: 0 }; } // left and right are from the viewer's side when the character faces them
    if (to === 'top' || to === 'bottom') return { angled: () => h0, nod: to === 'top' ? 0.42 : -0.42 };
    if (to === 'front') return { angled: (t) => this.valueAt('facing', t), nod: 0 };
    const q = this.world.locate(to, t0, this.name), p = this.locate(t0);
    if (!q) this.warnings.push(`${this.name}: sasaran "${to}" tidak ditemukan`);
    const away = q ? Math.hypot(q.x - p.x, q.z - p.z) : 1, eyeHeight = this.card.body.legs + this.card.body.height + this.card.head.radius;
    return { angled: (t) => this.angleTo(to, t), nod: q ? clamp(Math.atan2(q.y - eyeHeight - p.y, Math.max(0.5, away)) * 0.7, -0.5, 0.5) : 0 };
  }
  lookToward(to, t, options = {}) {
    const a = this.aim(to, t), diff = Math.abs(wrapAngle(a.angled(t) - this.valueAt('head', t)));
    const bounded = (q) => { const h = this.valueAt('facing', q); return h + clamp(wrapAngle(a.angled(q) - h), -1.35, 1.35); };
    const duration = (0.34 + 0.2 * (diff / 1.5)) / this.g.speed;
    this.addKey('gaze', t, a.angled, options.eyes);
    this.addKey('head', t + 0.07, bounded, { duration: duration, ...options });
    this.addKey('nod', t + 0.07, a.nod, { duration: duration });
    if (diff > 0.35) this.blinks.push(t + 0.03);
    if (this.valueAt('lie', t) > 0.5) return; // in bed only the head and the eyes turn
    const needed = wrapAngle(a.angled(t) - this.valueAt('facing', t));
    if (this.valueAt('sit', t) > 0.5) { const k = this.chairHeading ?? 0, target = k + clamp(wrapAngle(a.angled(t) - k) * 0.4, -0.5, 0.5); if (Math.abs(needed) > 0.95) this.addKey('facing', t + 0.16, target); return; } // the hip stays on the chair; only the shoulders follow a little
    if (Math.abs(needed) > 0.95) this.addKey('facing', t + 0.16, this.valueAt('facing', t) + needed - Math.sign(needed) * 0.5);
  }
  setEmotion(name, t) {
    const e = this.world.emotions[name]; if (!e) { this.warnings.push(`${this.name}: emosi "${name}" tidak ada`); return; }
    for (const k of Object.keys(FACE)) if (!['open', 'round'].includes(k)) this.addKey(k, t, e.face[k] ?? FACE[k]);
    for (const k of ['open', 'round']) { const v = e.face[k] ?? 0; this.addKey(k, t, v); if (v && name !== 'laughing') this.addKey(k, t + 0.9, 0); }
    for (const k of ['lean', 'head_tilt']) this.addKey(k, t + 0.06, (e.posture?.[k] ?? 0) + (k === 'lean' ? this.g.stoop : 0));
    if (e.posture?.nod) this.addKey('nod', t + 0.06, e.posture.nod);
  }

  apply(e) {
    const { t } = e, k = e.do;
    if (k && typeof k === 'object') return this.sequence(k, t);
    const f = ACTIONS[k];
    if (!f) { this.warnings.push(`${this.name}: aksi "${k}" tidak dikenal`); return; }
    f.call(this, e, t);
  }
  /** Free motion of body parts. Angles in degrees, hands in arm lengths, distances in metres. */
  sequence(r, t0) {
    const map = { head: { turn: 'head', lift: 'nod', tilt: 'head_tilt' }, body: { turn: 'facing', tilt: 'body_tilt', lean: 'lean', rise: 'rise', crouch: 'crouch', shift: 'shift', squash: 'squash' } };
    const angles = ['nod', 'head_tilt', 'body_tilt', 'lean'];
    const touched = new Map(); let t = t0, end = t0, previous = 0;
    for (const l of r.steps ?? []) {
      t += l.after ?? previous; // one after the other; `after` counts from the start of the previous step, so 0 means together
      const [factor, bounce] = QUALITY[l.quality] ?? QUALITY.plain, options = { duration: (l.duration ?? 0.45) * factor, ...(bounce === null ? {} : { bounce: bounce }) };
      end = Math.max(end, t + options.duration); previous = options.duration;
      const put = (k, v) => { if (!touched.has(k)) touched.set(k, this.keys[k]?.at(-1).v ?? 0); this.addKey(k, t, v, options); };
      for (const [part, fields] of Object.entries(map)) for (const [n, k] of Object.entries(fields)) {
        const v = l[part]?.[n]; if (v === undefined) continue;
        if (k === 'head') { put(k, (q) => this.valueAt('facing', q) + radians(v)); put('gaze', (q) => this.valueAt('head', q)); } else if (k === 'facing') put(k, this.valueAt('facing', t) + radians(v));
        else put(k, angles.includes(k) ? radians(v) : v);
      }
      for (const s of ['left', 'right']) for (const [n, v] of Object.entries(l[`hand_${s}`] ?? {})) if (`hand_${s}_${n}` in this.keys) put(`hand_${s}_${n}`, v);
      for (const [n, v] of Object.entries(l.face ?? {})) if (n in FACE) put(n, v);
      for (const [n, q] of Object.entries(l.drawn ?? {})) { if (!(`drawn_${n}_angle` in this.keys)) { this.warnings.push(`${this.name}: tidak punya bagian buatan sendiri bernama "${n}"`); continue; } for (const [k, v] of Object.entries(q)) put(`drawn_${n}_${k}`, k === 'angle' ? radians(v) : v); }
    }
    if (r.return_after !== false) for (const [k, v] of touched) if (k !== 'facing') this.addKey(k, end + (r.hold_time ?? 0.25), v);
  }

  mouthAt(t) { // mouth shape from speech: smooth interpolation between sounds
    const u = this.speech; if (!u.length || t < u[0].t - 0.1 || t > u.at(-1).t + 0.15) return null;
    let a = 0, b = u.length - 1; while (b - a > 1) { const m = (a + b) >> 1; u[m].t <= t ? (a = m) : (b = m); }
    const s = smooth((t - u[a].t) / Math.max(0.02, u[b].t - u[a].t));
    return { open: u[a].open + (u[b].open - u[a].open) * s, round: u[a].round + (u[b].round - u[a].round) * s };
  }

  /** Full pose at time t, seen from the camera at point cam {x, z}. */
  pose(t, cam, cheat = 0.5) {
    const p = {}; const L = this.L, g = this.g;
    for (const k of Object.keys(this.keys)) p[k] = this.valueAt(k, t);
    for (const d of this.pulses) p[d.k] = (p[d.k] ?? 0) + d.v * bump(t - d.t, d.duration);
    const q = this.locate(t), cameraHeading = Math.atan2(cam.x - q.x, cam.z - q.z);
    const toView = (h) => { const y = wrapAngle(h - cameraHeading); return y - cheat * Math.sin(y); }; // characters open up slightly to the camera, as on a stage
    p.body_turn = toView(p.facing);
    p.head_turn = toView(p.head) + noise(t * 0.45, this.seed + 'kx') * 0.035;
    p.gaze_x = clamp(Math.sin(wrapAngle(p.gaze - p.head)) * 1.25 + (p.glance ?? 0), -1, 1);
    p.follow_through = clamp(-(toView(p.head) - toView(channel(this.keys.head, t - 0.1, this.optionsFor('head')))) * 2.2, -1, 1);
    p.nod += noise(t * 0.5, this.seed + 'ky') * 0.02;
    p.head_tilt += noise(t * 0.35, this.seed + 'kr') * 0.025 + p.body_tilt * -0.25;
    p.breath = Math.sin((t / (3.4 - g.restless * 0.6) + random(this.seed)) * 2 * Math.PI);
    const sway = noise(t / (5 - g.restless * 2), this.seed + 'tumpu'); // body weight shifts between the feet
    if (!p.sit || p.sit < 0.1) { p.shift += sway * 0.018; p.body_tilt += sway * 0.018; }
    for (const d of this.card.drawn ?? []) if (d.name && d.flap) p[`drawn_${d.name}_angle`] += radians(d.flap[0]) * Math.sin(2 * Math.PI * (d.flap[1] * t + random(this.seed, d.name)));
    p.blink = 0; for (const b of this.blinks) p.blink = Math.max(p.blink, bump(t - b, 0.19) ** 0.7);
    const m = this.mouthAt(t); if (m) { p.open = Math.max(p.open * 0.3, m.open); p.round = m.round; if (p.squint > 0.8 && p.open < 0.1) p.squint = 1; }

    const feet = [{ x: 0, y: 0 }, { x: 0, y: 0 }], r = q.segment; // steps: a planted sole stays still on the floor
    if (r.steps && t > r.t && t < r.t + r.duration) {
      const s = q.u * r.distance_apart, c = 0.3 + s / (2 * r.steps), heading = wrapAngle((q.heading ?? Math.atan2(r.to[0] - r.from[0], r.to[2] - r.from[2])) - cameraHeading);
      const ease = clamp(Math.min(s, r.distance_apart - s) / (r.steps * 0.5));
      for (const i of [0, 1]) {
        const ci = c + i * 0.5, n = Math.floor(ci), f = ci - n, swing = clamp((f - 0.6) / 0.4);
        const rel = (n + 0.3 + smooth(swing) - ci) * 2 * r.steps, l = toScreen(0, 0, rel, heading);
        feet[i] = { x: l.x, y: Math.sin(Math.PI * swing) * 0.085 * (i && s < r.steps ? ease : 1) * Math.max(ease, 0.15) + Math.max(0, l.y) * 0.5, rel, grounded: swing === 0 };
      }
      const phase = 2 * Math.PI * c, a = 0.5 * ease;
      if (p.hand_left_top < -0.6) p.hand_left_front += Math.sin(phase) * a; if (p.hand_right_top < -0.6) p.hand_right_front -= Math.sin(phase) * a;
      p.rise += Math.abs(Math.sin(phase)) * 0.028 * ease; p.body_tilt += Math.sin(phase) * 0.03 * ease; p.lean += 0.07 * ease;
      feet.forEach((k) => { k.y = Math.max(0, k.y - Math.abs(Math.sin(phase)) * 0.028 * ease); });
    }
    p.leg_left = feet[0]; p.leg_right = feet[1];
    for (const [k, b] of Object.entries(LIMITS)) p[k] = clamp(p[k], k === 'squash' || k === 'crouch' ? (k === 'crouch' ? 0 : -b) : -b, b);
    p.rise = Math.max(0, p.rise);
    for (const s of ['left', 'right']) p[`hand_${s}`] = { side: p[`hand_${s}_side`] * L, top: p[`hand_${s}_top`] * L, front: p[`hand_${s}_front`] * L };
    p.position = q; p.cameraHeading = cameraHeading;
    if (p.lie > 0.001) layDown(p, this.beds.findLast((b) => b.t <= t) ?? this.beds[0], cam, this.card, toView);
    return p;
  }
}

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a) => { const j = Math.hypot(...a) || 1; return a.map((v) => v / j); };
/** Where the head of somebody in this bed rests. */
export const headOnPillow = (bed) => { const s = Math.max(0, (bed.length ?? 2) / 2 - 0.42); return [bed.x + Math.sin(bed.head) * s, (bed.height ?? 0.48) + 0.32, bed.z + Math.cos(bed.head) * s]; };
/** Lay the drawing sheet along the bed. Seen from the side it lies nearly flat; seen from the foot end the upper body leans on the pillow, so the face stays readable. */
function layDown(p, bed, cam, card, toView) {
  const k = clamp(p.lie), q = p.position, H = headOnPillow(bed), along = [Math.sin(bed.head), 0, Math.cos(bed.head)];
  const view = unit([cam.x - H[0], 0, cam.z - H[2]]), endOn = smooth(clamp((Math.abs(dot(along, view)) - 0.45) / 0.45)), rise = radians(mix(12, 58, endOn));
  const flat = [along[0] * Math.cos(rise), Math.sin(rise), along[2] * Math.cos(rise)], Y = unit([mix(0, flat[0], k), mix(1, flat[1], k), mix(0, flat[2], k)]);
  const neckToFeet = card.body.legs + card.body.height + card.head.radius * 0.9, lifted = H[1] + endOn * 0.22, O = [0, 1, 2].map((i) => mix([q.x, q.y, q.z][i], [H[0], lifted, H[2]][i] - flat[i] * neckToFeet, k));
  const look = [cam.x - H[0], (cam.y ?? 1.6) - H[1], cam.z - H[2]], along2 = dot(look, Y), N = unit(look.map((v, i) => v - Y[i] * along2)), X = [Y[1] * N[2] - Y[2] * N[1], Y[2] * N[0] - Y[0] * N[2], Y[0] * N[1] - Y[1] * N[0]];
  const d = unit([Math.sin(p.head), 0.4, Math.cos(p.head)]); // people at the bedside are higher than the pillow
  p.head_turn = mix(p.head_turn, clamp(Math.atan2(dot(d, X), Math.max(0.2, dot(d, N))), -0.9, 0.9), k); p.body_turn = mix(p.body_turn, p.head_turn * 0.35, k);
  p.nod = mix(p.nod, p.nod * 0.5 + clamp(dot(d, Y), -1, 1) * 0.25, k); p.sit *= 1 - k;
  for (const c of ['lean', 'shift', 'body_tilt', 'crouch', 'rise']) p[c] *= 1 - k * 0.75;
  p.sheet = { O, X, Y, N, push: mix(0.38, 0.1, endOn) * k }; p.cover = bed.cover ? { color: bed.cover, amount: clamp(k * 2 - 1) } : null;
}
/** A point on the drawing sheet (metres, feet at zero) in the world. */
export const onSheet = (p, x, y) => { const s = p.sheet; if (s) return { x: s.O[0] + s.X[0] * x + s.Y[0] * y, y: s.O[1] + s.X[1] * x + s.Y[1] * y, z: s.O[2] + s.X[2] * x + s.Y[2] * y };
  const q = p.position, a = p.cameraHeading; return { x: q.x + Math.cos(a) * x, y: q.y + y, z: q.z - Math.sin(a) * x }; };

/** Point on a bending path at fraction u (0-1), with the heading smoothed at corners. */
function pointOnPath(J, u) {
  const P = (v) => { const lengths = J.slice(1).map((b, i) => Math.hypot(b[0] - J[i][0], b[1] - J[i][1])), total = lengths.reduce((a, b) => a + b, 0); let s = clamp(v) * total, i = 0; while (i < lengths.length - 1 && s > lengths[i]) s -= lengths[i++]; const k = lengths[i] ? s / lengths[i] : 0; return [J[i][0] + (J[i + 1][0] - J[i][0]) * k, J[i][1] + (J[i + 1][1] - J[i][1]) * k]; };
  const h = 0.035, r = [0, 0]; for (const d of [-1, -0.5, 0, 0.5, 1]) { const q = P(u + d * h * Math.min(1, u / h, (1 - u) / h)); r[0] += q[0] / 5; r[1] += q[1] / 5; }
  const a = P(u - 0.04), b = P(u + 0.04); return { x: r[0], z: r[1], heading: Math.atan2(b[0] - a[0], b[1] - a[1]) };
}

export const bedAt = (q) => ({ x: q.x, z: q.z, height: q.height, length: q.length, head: radians(q.head ?? (q.facing ?? 0) + 180), cover: q.cover, beside: q.beside });
const BOTH = ['left', 'right'];
const ACTIONS = {
  /** Listener reaction; written by the engine, not by agents. */
  _listen(e, t) { const D = LISTENING[REACTIONS[e.feeling] ?? 'receive'], r = random(this.seed, 'simak', Math.round(t * 100)); for (const [k, m, duration, v] of D[Math.floor(r * D.length)]) this.pulses.push({ k, t: t + m, duration: duration, v }); },
  look(e, t) { this.lookToward(e.to, t); },
  glance(e, t) { const a = this.aim(e.to, t); this.addKey('gaze', t, a.angled); this.addKey('gaze_y', t, clamp(a.nod * 2, -1, 1)); this.addKey('gaze_y', t + 1.2, 0); },
  face(e, t) { this.lookToward(e.to, t); if (this.valueAt('sit', t) > 0.5 || this.valueAt('lie', t) > 0.5) return; const s = this.aim(e.to, t).angled(t); this.addKey('face', t + 0.14, s); },
  walk(e, t) {
    let p = this.locate(t); const q = this.world.locate(e.to, t, this.name); if (!q) return this.warnings.push(`${this.name}: tujuan jalan "${e.to}" tidak ada`);
    if (this.valueAt('lie', t) > 0.5) { ACTIONS.stand.call(this, e, t); t += 0.75; p = this.locate(t); } else if (this.valueAt('sit', t) > 0.5) { ACTIONS.stand.call(this, e, t); t += 0.45; }
    let dx = q.x - p.x, dz = q.z - p.z, j = Math.hypot(dx, dz);
    if (q.character) { const rest = Math.max(0, j - Math.min(1, this.L + 0.5)); dx *= rest / (j || 1); dz *= rest / (j || 1); j = rest; } // stop in front of the person; short arms stop closer, or nothing can be handed over
    const others = q.character ? (this.world.peopleAt?.(this.name, t) ?? []).filter((o) => Math.hypot(o[0] - q.x, o[1] - q.z) > 0.3) : [];
    if (q.character && (this.world.inFurniture?.(p.x + dx, p.z + dz) || others.some((o) => Math.hypot(o[0] - p.x - dx, o[1] - p.z - dz) < 0.85))) { const s = this.world.foothold([p.x, p.z], [q.x, q.z], 1.1, [...others, [q.x, q.z]]); if (s) { dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); } } // a desk or a third person is in the way: stand on another side
    const people = this.world.peopleAt?.(this.name, t) ?? [], crowded = !q.character && e.to !== 'outside' && people.some((o) => Math.hypot(o[0] - q.x, o[1] - q.z) < 0.85); // someone is already near the point: stand beside it
    if (crowded && !this.world.isTarget?.(e.to) && this.world.points?.[e.to]?.kind === 'stand') { const s = this.world.foothold([p.x, p.z], [q.x, q.z], 1.1, people); if (s) { dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); } }
    const reaching = !q.character && this.world.isTarget?.(e.to); // table or prop: stop at a place that can reach it
    if (reaching) { const s = this.world.foothold([p.x, p.z], [q.x, q.z], this.L + 0.4, people); if (!s) return this.warnings.push(`${this.name}: tidak ada tempat berdiri di dekat ${e.to} pada detik ${t.toFixed(1)}; taruh bendanya di titik lain`); dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); }
    const path = this.world.route?.([p.x, p.z], [p.x + dx, p.z + dz]); if (path?.length > 2) j = path.slice(1).reduce((n, a, i) => n + Math.hypot(a[0] - path[i][0], a[1] - path[i][1]), 0);
    if (j < 0.05) { if (e.to === 'outside') this.leavesAt = t; return; }
    const speed = 1.0 * this.g.speed * (e.speed ?? 1), duration = e.duration ?? Math.max(0.5, (j / speed) * 1.25);
    const stride = 0.46 * (this.card.body.legs / 0.6) * Math.sqrt(e.speed ?? 1), n = Math.max(1, Math.round(j / stride));
    this.segments.push({ t, duration: duration, from: [p.x, p.y, p.z], to: [p.x + dx, reaching ? p.y : q.floor ?? p.y, p.z + dz], distance_apart: j, steps: j / n, ...(path?.length > 2 ? { path: path } : {}) });
    const s = path?.length > 2 ? (u) => this.locate(Math.min(t + duration, Math.max(t, u + 0.12))).heading ?? Math.atan2(p.x + dx - path.at(-2)[0], p.z + dz - path.at(-2)[1]) : Math.atan2(dx, dz); this.addKey('gaze', t - 0.05, s); this.addKey('head', t, (u) => this.valueAt('facing', u)); this.addKey('facing', t - 0.02, s, { duration: 0.45 }); this.addKey('nod', t, 0);
    const end = q.facing !== undefined && !reaching ? radians(q.facing) : q.character || reaching ? Math.atan2(q.x - p.x - dx, q.z - p.z - dz) : null;
    if (end !== null) this.addKey('facing', t + duration * 0.86, end); if (e.to === 'outside') this.leavesAt = t + duration;
  },
  sit(e, t) {
    const q = e.at ? this.world.locate(e.at, t, this.name) : null; let p = this.locate(t);
    if (q && Math.hypot(q.x - p.x, q.z - p.z) > 1.1) { t = this.comeTo([q.x, q.z], t); p = this.locate(t); } // too far to drop into the seat
    if (q) { this.segments.push({ t, duration: 0.5, from: [p.x, p.y, p.z], to: [q.x, q.floor ?? 0, q.z] }); this.chairHeading = q.facing !== undefined ? radians(q.facing) : this.valueAt('facing', t); if (q.facing !== undefined) this.addKey('facing', t - 0.1, radians(q.facing)); this.addKey('seat_height', t - 0.5, q.height ?? 0.46, { duration: 0.1 }); }
    this.addKey('sit', t + 0.08, 1, { duration: 0.55, bounce: 0.15, windup: 0 }); this.pulses.push({ k: 'lean', t, duration: 0.7, v: 0.35 }, { k: 'squash', t: t + 0.42, duration: 0.35, v: 0.06 });
  },
  lie(e, t) {
    const q = e.at ? this.world.locate(e.at, t, this.name) : null; let p = this.locate(t); if (!q) return this.warnings.push(`${this.name}: tempat berbaring "${e.at}" tidak ada`);
    const first = q.beside ?? [q.x, q.z]; if (Math.hypot(first[0] - p.x, first[1] - p.z) > 0.7) { t = this.comeTo(first, t); p = this.locate(t); }
    this.beds.push({ t, ...bedAt(q) }); this.segments.push({ t, duration: 0.7, from: [p.x, p.y, p.z], to: [q.x, q.floor ?? 0, q.z] });
    this.addKey('sit', t, 0, { duration: 0.3, windup: 0 }); this.addKey('lie', t + 0.05, 1, { duration: 0.8, bounce: 0, windup: 0 }); this.addKey('facing', t, radians(q.facing ?? 0)); this.pulses.push({ k: 'squash', t: t + 0.6, duration: 0.35, v: 0.05 });
  },
  stand(e, t) {
    if (this.valueAt('lie', t) > 0.5) { const b = this.beds.findLast((x) => x.t <= t), p = this.locate(t), [x, z] = b.beside ?? [b.x, b.z]; this.segments.push({ t, duration: 0.7, from: [p.x, p.y, p.z], to: [x, 0, z] }); this.addKey('lie', t, 0, { duration: 0.7, bounce: 0, windup: 0 }); return; }
    this.pulses.push({ k: 'lean', t: t - 0.05, duration: 0.6, v: 0.4 }); this.addKey('sit', t + 0.14, 0, { duration: 0.5, windup: 0 });
  },
  take(e, t) { this.reach(e, t, true); },
  put(e, t) { this.reach(e, t, false); },
  give(e, t) { const s = e.hand ?? 'right'; this.approach(e.to, t, 1.15); this.lookToward(e.to, t - 0.1); this.moveHand(s, t, { side: 0.05, top: -0.25, front: 0.95 }); this.moveHand(s, t + 0.75, this.restHand); },
  _receive(e, t) { const s = e.hand ?? 'right'; this.lookToward(e.from, t - 0.2); this.moveHand(s, t, { side: 0.05, top: -0.25, front: 0.95 }); this.moveHand(s, t + 0.7, { side: -0.1, top: -0.5, front: 0.62 }); },
  point(e, t) {
    const a = this.aim(e.to, t), d = wrapAngle(a.angled(t) - this.valueAt('facing', t)), side = d < 0 ? 'left' : 'right', s = e.full?.length === 1 && e.full[0] === side ? (side === 'left' ? 'right' : 'left') : side, x = s === side ? Math.abs(Math.sin(d)) : -0.45 * Math.abs(Math.sin(d)); // the hand holding a prop is not used for pointing
    if (e.look !== false) this.lookToward(e.to, t - 0.12);
    this.moveHand(s, t, { side: x * 0.9, top: clamp(-0.08 + a.nod * 1.2, -0.5, 0.75), front: Math.max(0.12, Math.cos(d)) * 0.9 }, { bounce: Math.max(0.5, this.g.bounce) });
    this.addKey(`point_${s}`, t, 1, { duration: 0.2 }); const end = t + (e.duration ?? 1.3); this.moveHand(s, end, this.restHand); this.addKey(`point_${s}`, end, 0, { duration: 0.2 });
  },
  wave(e, t) { const s = e.hand ?? 'right'; this.moveHand(s, t, { side: 0.62, top: 0.42, front: 0.05 }); for (let i = 0; i < 3; i++) this.pulses.push({ k: `hand_${s}_side`, t: t + 0.3 + i * 0.34, duration: 0.34, v: -0.26 }); this.moveHand(s, t + 1.45, this.restHand); },
  nod(e, t) { for (let i = 0; i < clamp(e.times ?? 2, 1, 4); i++) this.pulses.push({ k: 'nod', t: t + i * 0.3, duration: 0.34, v: -0.3 / (1 + i * 0.35) }); },
  shake_head(e, t) { const n = clamp(e.times ?? 2, 1, 4) * 2; for (let i = 0; i < n; i++) this.pulses.push({ k: 'head', t: t + i * 0.2, duration: 0.3, v: (i % 2 ? 1 : -1) * 0.42 * (1 - (i / n) * 0.45) }); this.blinks.push(t); },
  startle(e, t) {
    this.setEmotion('surprised', t); this.pulses.push({ k: 'squash', t: t - 0.1, duration: 0.16, v: 0.1 }, { k: 'rise', t, duration: 0.32, v: this.valueAt('sit', t) > 0.5 ? 0.03 : 0.09 }, { k: 'squash', t: t + 0.02, duration: 0.3, v: -0.09 }, { k: 'lean', t, duration: 0.9, v: -0.22 });
    for (const s of BOTH) { this.moveHand(s, t, { side: 0.32, top: -0.3, front: 0.3 }, { duration: 0.25, bounce: 0.6 }); this.moveHand(s, t + 0.85, this.restHand); }
  },
  jump(e, t) { const h = e.height ?? 0.25, l = Math.sqrt(h) * 0.95; this.pulses.push({ k: 'crouch', t: t - 0.28, duration: 0.4, v: 0.5 }, { k: 'rise', t: t + 0.04, duration: l, v: h }, { k: 'squash', t: t + 0.04, duration: l, v: -0.08 }, { k: 'crouch', t: t + l - 0.04, duration: 0.4, v: 0.45 });
    for (const s of BOTH) this.pulses.push({ k: `hand_${s}_top`, t, duration: l + 0.15, v: 1.2 }, { k: `hand_${s}_side`, t, duration: l + 0.15, v: 0.5 }); },
  shrug(e, t) { for (const s of BOTH) { this.moveHand(s, t, { side: 0.5, top: -0.28, front: 0.42 }); this.moveHand(s, t + 0.95, this.restHand); } this.pulses.push({ k: 'squash', t, duration: 1.0, v: -0.05 }, { k: 'head_tilt', t, duration: 1.1, v: 0.16 }, { k: 'brows', t, duration: 1, v: 0.8 }); },
  fold_arms(e, t) { this.moveHand('left', t, { side: -0.5, top: -0.34, front: 0.3 }); this.moveHand('right', t + 0.07, { side: -0.48, top: -0.42, front: 0.3 }); },
  hands_on_hips(e, t) { for (const s of BOTH) if (!e.full?.includes(s)) this.moveHand(s, t, { side: 0.03, top: -0.68, front: 0.05 }); },
  think(e, t) { const s = e.hand ?? 'right'; this.moveHand(s, t, { side: -0.34, top: 0.04, front: 0.25 }); if (!this.otherHandHolds(e)) this.moveHand(s === 'left' ? 'right' : 'left', t, { side: -0.46, top: -0.42, front: 0.3 }); this.addKey('head_tilt', t, 0.1); this.addKey('gaze_y', t, 0.7); this.addKey('gaze_y', t + 1.4, 0); },
  eat(e, t) {
    const s = e.hand ?? 'right', nearMouth = { side: -0.36, top: 0.09, front: 0.5 }; this.moveHand(s, t, nearMouth, { duration: 0.32 });
    for (const x of BITES) { this.addKey('open', t + x - 0.2, 0.9); this.addKey('open', t + x, 0.05); this.pulses.push({ k: 'nod', t: t + x - 0.14, duration: 0.3, v: -0.14 }, { k: `hand_${s}_top`, t: t + x + 0.06, duration: 0.5, v: -0.16 }); for (let i = 0; i < 2; i++) this.pulses.push({ k: 'width', t: t + x + 0.1 + i * 0.22, duration: 0.22, v: -0.3 }, { k: 'cheeks', t: t + x + 0.1 + i * 0.22, duration: 0.24, v: 0.5 }); }
    this.addKey('smile', t + 0.5, 0.6); this.moveHand(s, t + BITES[2] + 0.25, this.restHand);
  },
  hold(e, t) { // a hand on the sore place; both hands for the belly
    const s = e.hand ?? 'right', where = { cheek: { side: 0.04, top: 0.42, front: 0.45 }, forehead: { side: -0.3, top: 0.86, front: 0.4 }, belly: { side: -0.42, top: -0.56, front: 0.06 }, chest: { side: -0.36, top: -0.2, front: 0.45 } }[e.part] ?? { side: 0.02, top: 0.42, front: 0.3 }, until = t + (e.duration ?? 2.2);
    for (const x of e.part === 'belly' && !this.otherHandHolds(e) ? BOTH : [s]) { this.moveHand(x, t, where); this.moveHand(x, until, this.restHand); }
    const tilt = e.part === 'cheek' ? (s === 'left' ? -0.16 : 0.16) : 0; if (tilt) { this.addKey('head_tilt', t + 0.05, tilt); this.addKey('head_tilt', until, 0); }
    if (e.part === 'belly') { this.addKey('lean', t, 0.2); this.addKey('lean', until, this.g.stoop); }
  },
  facepalm(e, t) { const s = e.hand ?? 'right'; this.moveHand(s, t, { side: -0.42, top: 0.78, front: 0.5 }, { duration: 0.3, bounce: 0.2 }); this.pulses.push({ k: 'nod', t: t + 0.16, duration: 0.5, v: -0.3 }); this.blinks.push(t + 0.16, t + 0.28, t + 0.4); this.moveHand(s, t + 1.1, this.restHand); },
  scratch_head(e, t) { const s = e.hand ?? 'right'; this.moveHand(s, t, { side: 0.15, top: 1.0, front: 0.05 }); for (let i = 0; i < 4; i++) this.pulses.push({ k: `hand_${s}_top`, t: t + 0.35 + i * 0.2, duration: 0.2, v: 0.1 }); this.addKey('head_tilt', t, -0.14); this.moveHand(s, t + 1.35, this.restHand); this.addKey('head_tilt', t + 1.35, 0); },
  raise_hands(e, t) { for (const s of BOTH) { this.moveHand(s, t, { side: 0.48, top: 0.8, front: 0.1 }); this.moveHand(s, t + (e.duration ?? 1.2), this.restHand); } },
  lean(e, t) { this.addKey('lean', t, this.g.stoop + 0.38 * clamp(e.distance ?? 0.7, -1, 1)); },
  type(e, t) {
    if (e.phone) { // typing on a phone: phone at chest height, the other thumb taps, eyes look down at the screen
      const s = e.phone, l = s === 'left' ? 'right' : 'left', end = t + (e.duration ?? 2), n = Math.round((e.duration ?? 2) / 0.24);
      this.moveHand(s, t, { side: -0.26, top: -0.3, front: 0.5 }); this.moveHand(l, t + 0.05, { side: -0.4, top: -0.44, front: 0.5 }); this.addKey('nod', t, -0.16); this.addKey('gaze_y', t, -0.8);
      for (let i = 2; i < n; i++) this.pulses.push({ k: `hand_${l}_top`, t: t + i * 0.24 + random(this.seed, 'hp', i) * 0.07, duration: 0.16, v: 0.05 });
      this.moveHand(s, end, this.restHand); this.moveHand(l, end, this.restHand); this.addKey('nod', end, 0); this.addKey('gaze_y', end, 0); return;
    }
    const n = Math.round((e.duration ?? 2) / 0.17); for (const s of BOTH) { this.moveHand(s, t, { side: -0.2, top: -0.55, front: 0.72 }); this.moveHand(s, t + (e.duration ?? 2), this.restHand); } for (let i = 2; i < n; i++) this.pulses.push({ k: `hand_${BOTH[i % 2]}_top`, t: t + i * 0.17 + random(this.seed, 'ketik', i) * 0.05, duration: 0.15, v: 0.09 }); },
  tremble(e, t) { const n = Math.round((e.duration ?? 1.2) / 0.07); for (let i = 0; i < n; i++) this.pulses.push({ k: 'shift', t: t + i * 0.07, duration: 0.09, v: (i % 2 ? 1 : -1) * 0.012 }, { k: 'head_tilt', t: t + i * 0.07, duration: 0.09, v: (i % 2 ? 1 : -1) * 0.03 }); },
  relax(e, t) { for (const s of BOTH) this.moveHand(s, t, this.restHand); this.addKey('lean', t, this.g.stoop); this.addKey('head_tilt', t, 0); },
  emotion(e, t) { this.setEmotion(e.become, t); },
};

/** Be within reach when the hand goes out: the writer says what is taken, the legs are the engine's business. Without enough time nothing happens and the checker reports it. */
Actor.prototype.approach = function approach(to, t, reach) {
  const q = this.world.locate(to, t, this.name), p = this.locate(t); if (!q || Math.hypot(q.x - p.x, q.z - p.z) <= reach) return;
  const previous = this.segments.at(-1), earliest = Math.max(this.world.start ?? 0, previous.t + previous.duration), rising = this.valueAt('lie', earliest) > 0.5 ? 0.75 : this.valueAt('sit', earliest) > 0.5 ? 0.45 : 0;
  const natural = (Math.hypot(q.x - p.x, q.z - p.z) * 1.35) / this.g.speed, arrive = t - 0.35, start = Math.max(earliest, arrive - natural - rising), duration = arrive - start - rising;
  if (natural / Math.max(0.01, duration) > 2.2) return;
  ACTIONS.walk.call(this, { to: typeof to === 'string' ? to.replace(/^asal:/, '') : to, speed: Math.max(1, natural / duration), duration }, start);
};
/** Walk to a place before sitting or lying there; returns the time of arrival. */
Actor.prototype.comeTo = function comeTo(to, t) { const n = this.segments.length; ACTIONS.walk.call(this, { to }, t); const s = this.segments.at(-1); return this.segments.length > n ? s.t + s.duration : t; };
/** The hand reaches a world point, then returns. The prop changes hands exactly when the hand arrives (see props.js). */
Actor.prototype.reach = function reaching(e, t, taking) {
  this.approach(taking ? e.prop : (e.at ?? `asal:${e.prop}`), t, this.L + 0.55);
  const s = e.hand ?? 'right', q = this.world.locate(taking ? e.prop : (e.at ?? `asal:${e.prop}`), t, this.name), p = this.locate(t);
  if (!q) return this.warnings.push(`${this.name}: tidak menemukan ${taking ? e.prop : e.at ?? e.prop}`);
  const h = this.valueAt('facing', t), d = wrapAngle(Math.atan2(q.x - p.x, q.z - p.z) - h), j = Math.hypot(q.x - p.x, q.z - p.z), b = this.card.body;
  if (j > this.L + 0.55) this.warnings.push(`${this.name}: ${e.prop} terlalu jauh (${j.toFixed(1)} m) untuk diraih pada detik ${t.toFixed(1)}; tambahkan {"do": "walk", "to": "${taking ? e.prop : e.at ?? 'titik taruhnya'}"} di baris sebelumnya`);
  const side = s === 'left' ? -1 : 1, y = (q.y - p.y - b.legs - b.height * 0.84) / this.L;
  this.lookToward(taking ? e.prop : (e.at ?? `asal:${e.prop}`), t - 0.42);
  this.moveHand(s, t - 0.3, { side: clamp((Math.sin(d) * j * side - b.width * 0.43) / this.L, -0.6, 1), top: clamp(y, -0.9, 0.9), front: clamp((Math.cos(d) * j) / this.L, 0, 1) }, { duration: 0.42, bounce: 0.1 });
  this.pulses.push({ k: 'lean', t: t - 0.3, duration: 0.9, v: 0.12 });
  this.moveHand(s, t + 0.16, taking ? { side: -0.1, top: -0.5, front: 0.62 } : this.restHand);
};
export const actionNames = Object.keys(ACTIONS).filter((k) => !k.startsWith('_'));
