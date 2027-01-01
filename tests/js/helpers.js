import { readFileSync } from 'node:fs';
import { Pelaku } from '../../engine/motion.js';
const baca = (f) => JSON.parse(readFileSync(new URL('../../' + f, import.meta.url)));
export const emosi = baca('library/emotions.json'), aksi = baca('library/actions.json');
export function dunia() {
  const titik = { kiri_jauh: [-2, 0, 0], meja: [0.4, 0.78, 0.3], kursi: [1, 0, 0], jauh: [3, 0, 1] };
  return { seed: 'tes', emosi, titik, letak: (n) => (n === 'kamera' ? { x: 0, y: 1.5, z: 5 } : n === 'sari' ? { x: 1.2, y: 1.4, z: 0, lantai: 0, tokoh: true } : n in titik ? { x: titik[n][0], y: titik[n][1], z: titik[n][2], lantai: n === 'meja' ? undefined : 0, hadap: 20, tinggi: 0.46 } : null) };
}
export const kartu = (id = 'raka@1') => baca(`characters/${id}.json`);
export const pelaku = (kejadian = [], lain = {}) => new Pelaku(lain.kartu ?? kartu(), { nama: 'raka', letak: [0, 0, 0], hadap: 0, kejadian, ...lain }, dunia());
export const KAM = { x: 0, z: 5 };
/** Isi contoh untuk setiap aksi, supaya aksi baru otomatis ikut diuji. */
export function contoh(nama) {
  const isi = { ke: nama === 'jalan' ? 'jauh' : 'sari', di: 'kursi', benda: 'meja', jadi: 'senang' };
  if (nama === 'taruh') isi.di = 'meja';
  return { t: 1, lakukan: nama, ...Object.fromEntries(aksi[nama].wajib.concat(nama === 'duduk' || nama === 'taruh' ? ['di'] : []).map((k) => [k, isi[k]])) };
}
