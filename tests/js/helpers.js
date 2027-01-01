import { readFileSync } from 'node:fs';
import { Actor } from '../../engine/motion.js';
const readJson = (f) => JSON.parse(readFileSync(new URL('../../' + f, import.meta.url)));
export const emotions = readJson('library/emotions.json'), actions = readJson('library/actions.json');
export function world() {
  const points = { kiri_jauh: [-2, 0, 0], meja: [0.4, 0.78, 0.3], kursi: [1, 0, 0], jauh: [3, 0, 1] };
  return { seed: 'tes', emotions, points, locate: (n) => (n === 'kamera' ? { x: 0, y: 1.5, z: 5 } : n === 'sari' ? { x: 1.2, y: 1.4, z: 0, lantai: 0, tokoh: true } : n in points ? { x: points[n][0], y: points[n][1], z: points[n][2], lantai: n === 'meja' ? undefined : 0, hadap: 20, tinggi: 0.46 } : null) };
}
export const card = (id = 'raka@1') => readJson(`characters/${id}.json`);
export const actor = (events = [], extra = {}) => new Actor(extra.kartu ?? card(), { nama: 'raka', letak: [0, 0, 0], hadap: 0, kejadian: events, ...extra }, world());
export const KAM = { x: 0, z: 5 };
/** Sample fields for every action, so new actions are tested automatically. */
export function sample(name) {
  const fields = { ke: name === 'jalan' ? 'jauh' : 'sari', di: 'kursi', benda: 'meja', jadi: 'senang' };
  if (name === 'taruh') fields.di = 'meja';
  return { t: 1, lakukan: name, ...Object.fromEntries(actions[name].wajib.concat(name === 'duduk' || name === 'taruh' ? ['di'] : []).map((k) => [k, fields[k]])) };
}
