// Semua gerak dihitung dari waktu dengan rumus tertutup: tidak ada keadaan yang dibawa dari frame sebelumnya.

export const jepit = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const campur = (a, b, u) => a + (b - a) * u;
export const halus = (u) => { u = jepit(u); return u * u * (3 - 2 * u); };
export const derajat = (d) => (d * Math.PI) / 180;
/** Selisih sudut terdekat, hasil di (-PI, PI]. */
export const lipat = (s) => s - 2 * Math.PI * Math.ceil((s - Math.PI) / (2 * Math.PI));

/** Acak tetap di [0, 1): masukan sama selalu memberi hasil sama. */
export function acak(...bahan) {
  let h = 2166136261;
  for (const c of bahan.join('|')) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  h = Math.imul(h ^ (h >>> 15), 2246822507);
  h = Math.imul(h ^ (h >>> 13), 3266489909);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Derau halus di [-1, 1], berganti arah kira-kira sekali per satuan t. */
export function derau(t, seed) {
  const i = Math.floor(t);
  return campur(acak(seed, i), acak(seed, i + 1), halus(t - i)) * 2 - 1;
}

/** Langkah 0 ke 1 mirip pegas. lentur 0 = tanpa lewat, 1 = memantul. Kecepatan awalnya nol. */
export function pegas(t, lama, lentur = 0) {
  if (t <= 0) return 0;
  const w = 5.8 / Math.max(lama, 1e-3);
  const z = 1 - 0.62 * jepit(lentur);
  if (z > 0.999) return 1 - (1 + w * t) * Math.exp(-w * t);
  const wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
}

/** Gundukan 0-1-0 yang mulus pada selang [0, lama]. */
export const gunduk = (t, lama) => (t <= 0 || t >= lama ? 0 : Math.sin((Math.PI * t) / lama) ** 2);

/**
 * Nilai satu saluran gerak pada waktu t.
 * kunci: [{t, v, lama?, lentur?, ancang?}], urut waktu. v boleh angka atau fungsi(t), misalnya menatap orang yang berjalan.
 * Kunci pertama adalah nilai awal. Gerak yang dipotong di tengah tetap mulus karena semua langkah dijumlahkan.
 */
export function saluran(kunci, t, { lama = 0.5, lentur = 0.3, ancang = 0, tunda = 0, sudut = false } = {}) {
  const baca = (k) => (typeof k.v === 'function' ? k.v(t) : k.v);
  let sebelum = baca(kunci[0]);
  let hasil = sebelum;
  for (let i = 1; i < kunci.length; i++) {
    const k = kunci[i];
    const v = baca(k);
    const beda = sudut ? lipat(v - sebelum) : v - sebelum;
    const mulai = k.t + tunda;
    hasil += beda * pegas(t - mulai, k.lama ?? lama, k.lentur ?? lentur);
    const a = k.ancang ?? ancang;
    if (a) hasil -= beda * a * gunduk(t - mulai + 0.16, 0.3);
    sebelum = sudut ? sebelum + beda : v;
  }
  return hasil;
}
