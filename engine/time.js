// All motion is computed from time with closed formulas: no state is carried over from the previous frame.

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a, b, u) => a + (b - a) * u;
export const smooth = (u) => { u = clamp(u); return u * u * (3 - 2 * u); };
export const radians = (d) => (d * Math.PI) / 180;
/** Nearest angle difference, result in (-PI, PI]. */
export const wrapAngle = (s) => s - 2 * Math.PI * Math.ceil((s - Math.PI) / (2 * Math.PI));

/** Fixed random in [0, 1): the same input always gives the same result. */
export function random(...parts) {
  let h = 2166136261;
  for (const c of parts.join('|')) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  h = Math.imul(h ^ (h >>> 15), 2246822507);
  h = Math.imul(h ^ (h >>> 13), 3266489909);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Smooth noise in [-1, 1], changing direction about once per unit of t. */
export function noise(t, seed) {
  const i = Math.floor(t);
  return mix(random(seed, i), random(seed, i + 1), smooth(t - i)) * 2 - 1;
}

/** Spring-like step from 0 to 1. bounce 0 = no overshoot, 1 = bouncy. Its initial speed is zero. */
export function spring(t, duration, bounce = 0) {
  if (t <= 0) return 0;
  const w = 5.8 / Math.max(duration, 1e-3);
  const z = 1 - 0.62 * clamp(bounce);
  if (z > 0.999) return 1 - (1 + w * t) * Math.exp(-w * t);
  const wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
}

/** Smooth 0-1-0 bump over the interval [0, duration]. */
export const bump = (t, duration) => (t <= 0 || t >= duration ? 0 : Math.sin((Math.PI * t) / duration) ** 2);

/**
 * Value of one motion channel at time t.
 * keys: [{t, v, lama?, lentur?, ancang?}], in time order. v may be a number or a function(t), e.g. watching someone who is walking.
 * The first key is the initial value. Motion interrupted halfway stays smooth because all steps are summed.
 */
export function channel(keys, t, { duration: duration = 0.5, bounce: bounce = 0.3, windup: windup = 0, delay: delay = 0, angled: angular = false } = {}) {
  const read = (k) => (typeof k.v === 'function' ? k.v(t) : k.v);
  let before = read(keys[0]);
  let result = before;
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    const v = read(k);
    const diff = angular ? wrapAngle(v - before) : v - before;
    const start = k.t + delay;
    result += diff * spring(t - start, k.duration ?? duration, k.bounce ?? bounce);
    const a = k.windup ?? windup;
    if (a) result -= diff * a * bump(t - start + 0.16, 0.3);
    before = angular ? before + diff : v;
  }
  return result;
}
