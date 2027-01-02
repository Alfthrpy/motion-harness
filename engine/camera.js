// Camera from meaningful shots ("dekat raka"), not coordinates. The position is computed from the desired frame height.
import { mix, radians, noise, smooth, clamp, wrapAngle, channel } from './time.js';

const FRAME_HEIGHT = { extreme_close: 1.25, close: 1.6, medium: 2.05, full: 2.7 }; // frame height in metres
/** Fraction of the line P to q (0-1) where it enters the box [x, z, turn, width, depth, y0, y1]; infinite when it misses. */
function hitsBox(P, q, [x, z, h, w, d, y0 = 0, y1 = 9]) {
  const a = radians(h), C = Math.cos(a), S = Math.sin(a), px = P.x - x, pz = P.z - z, dx = q.x - P.x, dz = q.z - P.z; let m = 0, k = 1;
  for (const [o, v, lo, hi] of [[px * C - pz * S, dx * C - dz * S, -w / 2, w / 2], [px * S + pz * C, dx * S + dz * C, -d / 2, d / 2], [P.y, q.y - P.y, y0, y1]]) {
    if (Math.abs(v) < 1e-9) { if (o < lo || o > hi) return Infinity; continue; }
    const s = (lo - o) / v, e = (hi - o) / v; m = Math.max(m, Math.min(s, e)); k = Math.min(k, Math.max(s, e)); if (m > k) return Infinity;
  }
  return m;
}
function hitsBall(P, q, b) { const dx = q.x - P.x, dy = q.y - P.y, dz = q.z - P.z, l = dx * dx + dy * dy + dz * dz, u = ((b.x - P.x) * dx + (b.y - P.y) * dy + (b.z - P.z) * dz) / l; return u > 0 && u < 1 && Math.hypot(P.x + dx * u - b.x, P.y + dy * u - b.y, P.z + dz * u - b.z) < b.r ? u : Infinity; }
/** The point is inside this box: somebody in a bed is not hidden by that bed. */
export const holds = ([x, z, h, w, d, y0 = 0, y1 = 9], q) => { const a = radians(h), dx = q.x - x, dz = q.z - z; return q.y > y0 && q.y < y1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2; };
export { hitsBox };

export const SHOTS = ['extreme_close', 'close', 'medium', 'full', 'two', 'shoulder', 'wide', 'prop', 'free'];
export const CAMERA_MOVES = ['cut', 'pan', 'smooth', 'push_in', 'pull_out', 'hold'];

export class Camera {
  constructor(shots, world, set, style, ratio) {
    Object.assign(this, { world, set, style, ratio });
    this.shots = shots.length ? [...shots].sort((a, b) => a.t - b.t) : [{ t: 0, shot: 'wide' }];
    this.segments = this.shots.map((k, i) => this.compute(k, this.shots[i + 1]?.t ?? k.t + 4));
  }

  compute(k, until) {
    const { world, set } = this, who = [k.who ?? []].flat(), t0 = k.t;
    const heads = who.map((n) => (t) => world.headAt(n, t)).filter((f) => f(t0));
    const main = radians((set.camera?.direction ?? 0) + (k.side_of ?? 0));
    let center, height, angle = main, lift = k.height ?? 0, offset = 0;
    if (k.shot === 'free' && k.from && k.to) {
      const D = k.from, K = k.to;
      return this.buildShot(k, until, () => ({ px: D[0], py: D[1], pz: D[2], tx: K[0], ty: K[1], tz: K[2], fov: k.fov ?? 40 }));
    }
    if (k.shot === 'wide' || (!heads.length && k.shot !== 'prop')) return this.buildShot(k, until, this.wideShot(k, until, main));
    if (k.shot === 'prop') {
      const f = (t) => world.locate(k.prop ?? who[0], t) ?? { x: 0, y: 1, z: 0 };
      center = (t) => { const q = f(t); return { x: q.x, y: q.y, z: q.z }; }; height = k.frame_style ?? 0.8; lift += 0.3; if (k.side_of === undefined) angle = this.clearAngle(center, height, main, t0, until, lift);
    } else if (k.shot === 'two' && heads.length > 1) {
      center = (t) => { const p = heads[0](t), q = heads[1](t); return { x: (p.x + q.x) / 2, y: Math.max(p.y, q.y) - 0.34, z: (p.z + q.z) / 2 }; };
      const measure = (h) => { const a = heads[0](t0), b = heads[1](t0); return Math.max(1.9, (Math.hypot(a.x - b.x, a.z - b.z) * Math.abs(Math.sin(Math.atan2(b.x - a.x, b.z - a.z) - h)) + 0.84) / this.ratio); };
      angle = k.side_of !== undefined ? main : this.findAngle(who, center, measure, main, t0, until, 9); height = measure(angle);
      const tooClose = [t0 + 0.05, (t0 + until) / 2, until - 0.05].map((t) => { const P = this.placeInside(center(t), angle, height / 2 / Math.tan(radians(this.style.camera.fov) / 2), 1.5); return this.isInside(P) || heads.some((f) => Math.hypot(f(t).x - P.x, f(t).z - P.z) < 1) || this.fit({ x: P.x, z: P.z }, heads.map((f) => f(t)), 0.45, 1).needed > 80; });
      if (k.side_of === undefined && tooClose.some(Boolean)) return this.buildShot(k, until, this.wideShot(k, until, main, who)); // too narrow for two people: back off
      const distance = height / 2 / Math.tan(radians(k.fov ?? this.style.camera.fov) / 2);
      return this.buildShot(k, until, (t) => { const c = center(t), P = this.placeInside(c, angle, distance, c.y + 0.06 + lift), m = this.fit(P, heads.map((f) => f(t)), 0.38, Math.max(1, Math.hypot(c.x - P.x, c.z - P.z))); return { px: P.x, py: P.y, pz: P.z, tx: m.tx, ty: c.y, tz: m.tz, fov: clamp(Math.max(this.fovFor(height, P.j), m.needed), 12, 88) }; });
    } else if (k.shot === 'shoulder' && heads.length > 1) { // from behind the first person's shoulder, facing the second person
      const a = heads[1], b = heads[0], p = a(t0), q = b(t0), s = Math.atan2(q.x - p.x, q.z - p.z);
      const side = Math.sign(Math.sin(main - s)) || 1, up = world.topOf?.(who[1]) ?? 0;
      center = (t) => { const c = a(t); return { x: c.x, y: c.y - 0.16, z: c.z }; };
      let distance = 0, lowest = Infinity; const l = Math.hypot(q.x - p.x, q.z - p.z);
      for (const extra of [1.25, 0.95, 0.7]) for (const [i, g] of [0.36, 0.5, 0.24, 0.7].entries()) for (const z of [side, -side]) { const h = s + z * g, P = this.placeInside(center(t0), h, l + extra, p.y + 0.04); // find a shoulder that does not put the camera inside something
        const n = (this.isInside(P) ? 6 : 0) + this.blocked(P, p, who[1], [who[1]], t0, 1) * 3 + (z !== side ? 1 : 0) + i * 0.2 + (1.25 - extra) + Math.max(0, l + extra - P.j) * 1.5; if (n < lowest) { lowest = n; angle = h; distance = l + extra; } }
      return this.buildShot(k, until, (t) => { const c = center(t), P = this.placeInside(c, angle, distance, c.y + 0.2); return { px: P.x, py: P.y, pz: P.z, tx: c.x, ty: c.y + up * 0.3, tz: c.z, fov: this.fovFor(1.35 + up, P.j) }; });
    } else {
      height = FRAME_HEIGHT[k.shot] ?? FRAME_HEIGHT.medium;
      const up = world.topOf?.(who[0]) ?? 0; if (up) { const lack = Math.max(0, up + 0.5 - height * 0.34); height += lack * 1.5; }
      const H = height, bed = world.bedOf?.(who[0], t0); if (bed) lift += 0.55; // look down a little on somebody in bed
      center = (t) => { const c = heads[0](t); return { x: c.x, y: c.y - H * (bed ? 0.04 : 0.16), z: c.z }; };
      if (k.side_of === undefined) angle = this.findAngle(who.slice(0, 1), center, () => k.frame_style ?? H, main, t0, until, 0);
      offset = k.rooms ?? 0;
    }
    if (k.frame_style) height = k.frame_style;
    const fov = k.fov ?? this.style.camera.fov, distance = height / 2 / Math.tan(radians(fov) / 2);
    const kx = Math.cos(angle) * offset * height * 0.5, kz = -Math.sin(angle) * offset * height * 0.5;
    return this.buildShot(k, until, (t) => {
      const c = center(t); c.x += kx; c.z += kz;
      const P = this.placeInside(c, angle, distance, c.y + 0.06 + lift);
      return { px: P.x, py: P.y, pz: P.z, tx: c.x, ty: c.y, tz: c.z, fov: this.fovFor(height, P.j) };
    });
  }
  /** Wide shot: every character present is in frame, from the front side of the set. */
  wideShot(k, until, main, only) {
    const s = this.set.camera?.wide ?? { from: [0, 1.7, 6], to: [0, 1.1, 0], fov: 50 }, n = only ?? this.world.presentBetween?.(k.t, until) ?? [], T = [k.t + 0.05, (k.t + until) / 2, until - 0.05], P = n.flatMap((o) => T.map((t) => this.world.headAt(o, t))).filter(Boolean);
    if (!P.length || k.fixed) return () => ({ px: s.from[0], py: s.from[1], pz: s.from[2], tx: s.to[0], ty: s.to[1], tz: s.to[2], fov: s.fov ?? 50 });
    const x0 = Math.min(...P.map((p) => p.x)), x1 = Math.max(...P.map((p) => p.x)), z = P.reduce((a, p) => a + p.z, 0) / P.length, zd = Math.max(...P.map((p) => p.z)), b = this.set.bounds;
    const fov = 50, needed = Math.max(x1 - x0 + 1.5, 2.1) / this.ratio, j = needed / 2 / Math.tan(radians(fov) / 2), maxZ = b ? b[3] + 0.3 : 12, pz = Math.min(maxZ, Math.max(zd + j, zd + 2.6)), cx = (x0 + x1) / 2, narrowFov = clamp(Math.atan(needed / 2 / Math.max(0.5, pz - zd)) * 2 * 180 / Math.PI, 30, 72);
    // when one character covers another, the camera shifts sideways just enough
    const R = pz - z; let chosen = null, lowest = Infinity;
    const speakers = only ?? [k.speaking ?? []].flat().filter((o) => n.includes(o));
    // heading and field of view from the angle of each head to the camera, so characters close to the camera stay in frame
    const aim = (q) => { const F = (speakers.length ? speakers.map((o) => this.world.headAt(o, T[1])).filter(Boolean) : P), m = this.fit({ x: q.px, z: q.pz }, P, 0.5, F.reduce((a, p) => a + Math.hypot(p.x - q.px, p.z - q.pz), 0) / F.length); return { ...m, ty: 1.12, fov: clamp(Math.max(m.needed, narrowFov), 30, 88) }; };
    for (let d = -66; d <= 66; d += 6) { const h = radians(d), q = { px: cx * 0.8 + Math.sin(h) * R, pz: z + Math.cos(h) * R }; if (b) { q.px = clamp(q.px, b[0] + 0.2, b[1] - 0.2); q.pz = Math.min(q.pz, maxZ); }
      q.view = aim(q); let c = Math.abs(d) * 0.012 + Math.max(0, q.view.needed - 70) * 0.08; for (const t of T) for (const o of n) { const e = this.world.headAt(o, t); if (!e) continue; const important = speakers.includes(o); c += this.blocked({ x: q.px, y: 1.62, z: q.pz }, e, o, n, t, 1) * (important ? 2.6 : 1.5); if (important) { const y = Math.abs(wrapAngle((this.world.headHeading?.(o, t) ?? main) - Math.atan2(q.px - e.x, q.pz - e.z))); c += Math.max(0, y - 1.15) * 1.3; } } if (c < lowest - 1e-6) { lowest = c; chosen = q; } }
    return () => ({ px: chosen.px, py: 1.62, pz: chosen.pz, ...chosen.view });
  }
  /** Heading nearest the front from which a prop can be seen: nobody in between, and not from inside a body. */
  clearAngle(center, height, main, t0, until, lift) {
    const D = this.world, T = [0.1, 0.5, 0.9].map((u) => t0 + (until - t0) * u), everyone = D.presentBetween?.(t0, until) ?? [], distance = height / 2 / Math.tan(radians(this.style.camera.fov) / 2); let chosen = main, lowest = Infinity;
    for (let d = 0; d <= 165; d += 15) for (const side of d ? [1, -1] : [1]) {
      const h = main + radians(d * side); let n = d * 0.012;
      for (const t of T) { const c = center(t), P = this.placeInside(c, h, distance, c.y + 0.06 + lift); if (this.isInside(P)) n += 6; n += this.behindSomebody(P, c, null, everyone, t, 0.4) * 4; if ((this.set.obstacles ?? []).some((b) => hitsBox(P, { ...c, y: c.y + 0.12 }, b) < 0.9)) n += 3;
        for (const o of everyone) { const q = D.headAt(o, t); if (q && Math.hypot(q.x - P.x, q.z - P.z) < 0.55) n += 5; } }
      if (n < lowest - 1e-6) { lowest = n; chosen = h; }
    }
    return chosen;
  }
  /** Find the camera heading (radians) where the face is visible, unblocked, and on the same side as the other shots. */
  findAngle(who, center, measure, main, t0, until, hold) {
    const D = this.world, end = Math.min(until, t0 + 6), T = [0.12, 0.5, 0.9].map((u) => t0 + (end - t0) * u), everyone = D.presentBetween?.(t0, until) ?? who, fov = this.style.camera.fov, axis = everyone.length > 1 ? this.axisLine(everyone, who, t0) : null; let chosen = main, lowest = Infinity;
    for (let d = -180; d < 180; d += 9) {
      const h = main + radians(d), height = measure(h), wanted = height / 2 / Math.tan(radians(fov) / 2); let n = Math.abs(d) * 0.008;
      for (const t of T) {
        const c = center(t), P = this.placeInside(c, h, wanted, c.y + 0.06);
        if (P.j < wanted * 0.8) n += (0.8 - P.j / wanted) * 5; if (P.j < 1.0) n += 2; if (this.isInside(P)) n += 6;
        if (who.length > 1) { const K = who.map((s) => D.headAt(s, t)); n += Math.max(0, this.fit({ x: P.x, z: P.z }, K, 0.45, 1).needed - 58) * 0.1 + K.filter((q) => Math.hypot(q.x - P.x, q.z - P.z) < 1.3).length * 2; }
        for (const s of who) { const bed = D.bedOf?.(s, t); if (bed) n += Math.max(0, Math.abs(Math.cos(h - bed.head)) - 0.4) * 2.5; } // the side of a bed shows more than its foot end
        for (const s of who) { const q = D.headAt(s, t), y = Math.abs(wrapAngle((D.headHeading?.(s, t) ?? main) - Math.atan2(P.x - q.x, P.z - q.z))); n += y < 0.2 ? 0.12 : y < 0.95 ? 0 : y < 1.4 ? (y - 0.95) * 2.2 : 1 + (y - 1.4) * 4;
          n += this.blocked(P, q, s, everyone, t, 1.0) * 3.2 + this.blocked(P, { ...q, y: q.y - 0.5 }, s, everyone, t, 0.3) * 0.8 + this.blocked(P, { ...q, y: q.y - Math.min(0.85, height * 0.62) }, s, everyone, t, 0.3) * 0.5;
          const l = Math.hypot(q.x - P.x, q.z - P.z) || 1, sx = ((q.z - P.z) / l) * 0.27, sz = (-(q.x - P.x) / l) * 0.27; for (const k of [1, -1]) n += this.blocked(P, { x: q.x + sx * k, y: q.y - 0.05, z: q.z + sz * k }, s, everyone, t, 0.3) * 1.4; } // both sides of the head must be clear too
        if (who.length > 1) { const J = who.map((s) => { const q = D.headAt(s, t); return Math.hypot(q.x - P.x, q.z - P.z); }); n += Math.max(0, Math.max(...J) / Math.max(0.3, Math.min(...J)) - 1.35) * 3; } // one must not be much larger than the other
        if (t === T[1]) n += this.foreground(P, c, height, t) * 5;
        const shotHeading = Math.atan2(c.x - P.x, P.z - c.z), half = (height / 2 / P.j) * this.ratio; // other people's heads: fully in or fully out
        for (const o of everyone) { if (who.includes(o)) continue; const q = D.headAt(o, t); if (!q) continue; const dx = q.x - P.x, dz = P.z - q.z, l = Math.hypot(dx, dz), a = wrapAngle(Math.atan2(dx, dz) - shotHeading); if (Math.abs(a) > 1.3) continue; const x = Math.abs(Math.tan(a)) / half, jr = 0.3 / l / half; if (x - jr < 1 && x + jr > 1.02) n += 1.7; }
        if (axis && Math.sign(axis(P)) !== axis.side) n += 0.5;
      }
      if (n < lowest - 1e-6) { lowest = n; chosen = h; }
    }
    return chosen;
  }
  /** The line between two people talking; the camera should stay on one side of it. */
  axisLine(everyone, who, t) {
    const a = this.world.headAt(who[0], t), nearest = everyone.filter((n) => n !== who[0]).map((n) => this.world.headAt(n, t)).filter(Boolean).sort((p, q) => Math.hypot(p.x - a.x, p.z - a.z) - Math.hypot(q.x - a.x, q.z - a.z))[0]; if (!nearest) return null;
    let [p, q] = [a, nearest]; if (p.x > q.x || (p.x === q.x && p.z > q.z)) [p, q] = [q, p]; const f = (o) => (q.x - p.x) * (o.z - p.z) - (q.z - p.z) * (o.x - p.x); const s = this.set.camera?.wide?.from ?? [0, 1.6, 5]; f.side = Math.sign(f({ x: s[0], z: s[2] })) || 1; return f;
  }
  /** Props lying around, as centre and radius. Held ones follow the hand and are not counted. */
  propsAt(t) { return (this.world.lyingProps?.(t) ?? []); }
  /** Fraction of the frame (0-1) covered by furniture far in front of the character: a board at the image edge, a tablecloth at the camera's feet. */
  foreground(P, c, height, t) {
    const D = Math.hypot(c.x - P.x, c.z - P.z), h = Math.atan2(c.x - P.x, c.z - P.z), rx = -Math.cos(h), rz = Math.sin(h), H = this.set.obstacles ?? [], B = this.propsAt(t); let n = 0, weight = 0;
    for (const u of [-0.42, -0.25, 0, 0.25, 0.42]) for (const v of [-0.42, -0.27, -0.1, 0.1, 0.3, 0.44]) {
      const q = { x: c.x + rx * u * height * this.ratio, y: c.y + v * height, z: c.z + rz * u * height * this.ratio }, w = v > -0.2 ? 1.6 : 1; weight += w;
      if (H.some((k) => hitsBox(P, q, k) < 0.72) || B.some((b) => hitsBall(P, q, b) < 0.85)) n += w;
    }
    return D > 0 ? n / weight : 0;
  }
  behindSomebody(P, q, who, everyone, t, strict) {
    for (const n of everyone) { if (n === who) continue; const o = this.world.headAt(n, t); if (!o) continue; const dx = q.x - P.x, dz = q.z - P.z, l = Math.hypot(dx, dz), u = ((o.x - P.x) * dx + (o.z - P.z) * dz) / (l * l); if (u > -0.05 && u < 0.97 && Math.abs((o.x - P.x) * dz - (o.z - P.z) * dx) / l < 0.3 + 0.16 * strict) return 1; }
    return 0;
  }
  blocked(P, q, who, everyone, t, strict) {
    if (this.behindSomebody(P, q, who, everyone, t, strict)) return 1;
    for (const box of this.set.obstacles ?? []) { if (holds(box, q)) continue; const [hx, hz, h, w, d, y0 = 0, y1 = 9] = box, a = radians(h), C = Math.cos(a), S = Math.sin(a);
      for (let i = 1; i < 24; i++) { const u = i / 24, y = P.y + (q.y - P.y) * u; if (y < y0 || y > y1 + 0.16 * strict) continue; const dx = P.x + (q.x - P.x) * u - hx, dz = P.z + (q.z - P.z) * u - hz; if (Math.abs(dx * C - dz * S) < w / 2 + 0.05 && Math.abs(dx * S + dz * C) < d / 2 + 0.05) return 1; } }
    for (const b of this.propsAt(t)) if (hitsBall(P, q, b) < 0.97) return 1;
    return 0;
  }
  isInside(P) { return (this.set.obstacles ?? []).some(([x, z, h, w, d, y0 = 0, y1 = 9]) => { const a = radians(h), dx = P.x - x, dz = P.z - z; return P.y > y0 - 0.1 && P.y < y1 + 0.1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 + 0.12 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2 + 0.12; }); }
  /** Heading and field of view that fit all heads from the camera point. */
  fit(K, heads, margin, R) {
    const A = heads.map((p) => { const dx = p.x - K.x, dz = K.z - p.z; return [Math.atan2(dx, dz), Math.atan(margin / Math.max(0.6, Math.hypot(dx, dz)))]; }), reference = A[0][0]; for (const q of A) q[0] = reference + wrapAngle(q[0] - reference);
    const a = Math.min(...A.map(([h, m]) => h - m)), c = Math.max(...A.map(([h, m]) => h + m)), h = (a + c) / 2;
    return { needed: (Math.atan(Math.tan(Math.min(1.35, (c - a) / 2)) / this.ratio) * 360) / Math.PI, tx: K.x + Math.sin(h) * R, tz: K.z - Math.cos(h) * R };
  }
  fovFor(height, distance) { return clamp((2 * Math.atan(height / 2 / distance) * 180) / Math.PI, 12, 68); }
  /** Camera position; pulled in when it crosses the set bounds, and its field of view widens so the framing stays the same. */
  placeInside(c, heading, distance, y) {
    const b = this.set.bounds; let j = distance; const dx = Math.sin(heading), dz = Math.cos(heading);
    if (b) for (const [d, p, lo, hi] of [[dx, c.x, b[0], b[1]], [dz, c.z, b[2], b[3]]]) { if (d > 1e-3) j = Math.min(j, (hi - p) / d); if (d < -1e-3) j = Math.min(j, (lo - p) / d); }
    j = Math.max(0.7, j); return { x: c.x + dx * j, y: clamp(y, 0.25, (b?.[4] ?? 9) - 0.15), z: c.z + dz * j, j };
  }
  buildShot(k, until, f) { // push-in and pull-out move slowly throughout the shot
    const push = { push_in: 0.16, pull_out: -0.16 }[k.motion] ?? 0;
    const g = (t) => { const v = f(t); if (push) { const u = push * smooth((t - k.t) / Math.max(1.2, until - k.t)); v.px = mix(v.px, v.tx, u); v.py = mix(v.py, v.ty, u); v.pz = mix(v.pz, v.tz, u); } return v; };
    return { t: k.t, f: g, duration: { pan: 0.5, smooth: 1.3 }[k.motion] ?? 0.0001 };
  }

  at(t) {
    const v = {}, segments = this.segments;
    let first = 0; segments.forEach((b, i) => { if (b.duration < 0.001 && b.t <= t) first = i; }); // a cut discards the history before it
    const used = segments.slice(first).filter((b, i) => i === 0 || b.t <= t), values = used.map((b) => b.f(t));
    for (const k of Object.keys(values[0])) v[k] = channel(used.map((b, i) => ({ t: b.t, v: values[i][k], duration: b.duration })), t, { bounce: 0.05 });
    const g = this.style.camera.sway, j = Math.hypot(v.px - v.tx, v.pz - v.tz);
    v.tx += noise(t * 0.55, 'kamx') * g * j; v.ty += noise(t * 0.47, 'kamy') * g * j; v.px += noise(t * 0.38, 'kampx') * g * 1.5; v.roll = noise(t * 0.3, 'kamr') * g * 0.5;
    v.focus = j; return v;
  }
}
