import { readFileSync } from 'node:fs';
import { Actor } from '../../engine/motion.js';
const readJson = (f) => JSON.parse(readFileSync(new URL('../../' + f, import.meta.url)));
export const emotions = readJson('library/emotions.json'), actions = readJson('library/actions.json');
export function world() {
  const points = { far_left: [-2, 0, 0], table: [0.4, 0.78, 0.3], chair: [1, 0, 0], far: [3, 0, 1] };
  return { seed: 'tes', emotions, points, locate: (n) => (Array.isArray(n) ? { x: n[0], y: 0, z: n[1], floor: 0 } : n === 'camera' ? { x: 0, y: 1.5, z: 5 } : n === 'sari' ? { x: 1.2, y: 1.4, z: 0, floor: 0, character: true } : n in points ? { x: points[n][0], y: points[n][1], z: points[n][2], floor: n === 'table' ? undefined : 0, facing: 20, height: 0.46 } : null) };
}
export const card = (id = 'raka@1') => readJson(`characters/${id}.json`);
export const actor = (events = [], extra = {}) => new Actor(extra.card ?? card(), { name: 'raka', position: [0, 0, 0], facing: 0, events: events, ...extra }, world());
export const KAM = { x: 0, z: 5 };
/** Sample fields for every action, so new actions are tested automatically. */
export function sample(name) {
  const fields = { to: name === 'walk' ? 'far' : 'sari', at: 'chair', prop: 'table', part: 'cheek', become: 'happy' };
  if (name === 'put') fields.at = 'table';
  return { t: 1, do: name, ...Object.fromEntries(actions[name].required.concat(name === 'sit' || name === 'put' ? ['at'] : []).map((k) => [k, fields[k]])) };
}
