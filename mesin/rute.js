// Mencari jalan memutari perabot. Halangan: [x, z, hadap, lebar, dalam] dari set.json.
const JARAK = 0.24, KISI = 0.16;
const kenaPerabot = (halang, x, z, j) => halang.some(([hx, hz, h, w, d, y0 = 0]) => { if (y0 > 0.5) return false; const a = (h * Math.PI) / 180, dx = x - hx, dz = z - hz, u = dx * Math.cos(a) - dz * Math.sin(a), v = dx * Math.sin(a) + dz * Math.cos(a); return Math.abs(u) < w / 2 + j && Math.abs(v) < d / 2 + j; });
/** Tempat berdiri untuk meraih sasaran: bebas perabot dan orang, sedekat mungkin dari tempat tokoh sekarang. */
export function buatPijakan(halang = [], batas) {
  return (...a) => cari(0.95, ...a) ?? cari(0.78, ...a); // ruang pribadi dulu; berdesakan hanya bila tempatnya memang sempit
  function cari(ruang, [x, z], [sx, sz], jauh, orang = []) {
    if (Math.hypot(x - sx, z - sz) <= jauh && !orang.some((o) => Math.hypot(o[0] - x, o[1] - z) < ruang)) return [x, z];
    let baik = null, nilai = Infinity;
    for (let r = 0.45; r <= jauh + 1e-6; r += 0.1) for (let i = 0; i < 24; i++) {
      const a = (i / 24) * 2 * Math.PI, p = sx + Math.sin(a) * r, q = sz + Math.cos(a) * r;
      if (batas && (p < batas[0] + 0.25 || p > batas[1] - 0.25 || q < batas[2] + 0.25 || q > batas[3] - 1)) continue;
      if (kenaPerabot(halang, p, q, 0.16) || orang.some((o) => Math.hypot(o[0] - p, o[1] - q) < ruang)) continue;
      const n = Math.hypot(p - x, q - z) + Math.abs(r - 0.7) * 0.5; if (n < nilai) { nilai = n; baik = [p, q]; }
    }
    return baik;
  }
}
export function buatRute(halang = [], batas) {
  const kena = (x, z) => kenaPerabot(halang, x, z, JARAK);
  const lurus = (a, b, bebas) => { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.06); for (let i = 1; i < n; i++) { const x = a[0] + ((b[0] - a[0]) * i) / n, z = a[1] + ((b[1] - a[1]) * i) / n; if (!bebas(x, z) && kena(x, z)) return false; } return true; };
  return (dari, ke) => {
    // titik berdiri boleh menempel pada perabot, jadi sekitar awal dan akhir dianggap bebas
    const bebas = (x, z) => Math.hypot(x - dari[0], z - dari[1]) < 0.34 || Math.hypot(x - ke[0], z - ke[1]) < 0.34;
    if (!halang.length || lurus(dari, ke, bebas)) return [dari, ke];
    const [x0, x1, z0, z1] = batas ? [batas[0] + 0.1, batas[1] - 0.1, batas[2] + 0.05, batas[3] - 1] : [-6, 6, -4, 4], W = Math.ceil((x1 - x0) / KISI) + 1, H = Math.ceil((z1 - z0) / KISI) + 1;
    const ke_ = ([x, z]) => [Math.max(0, Math.min(W - 1, Math.round((x - x0) / KISI))), Math.max(0, Math.min(H - 1, Math.round((z - z0) / KISI)))], xy = (i, j) => [x0 + i * KISI, z0 + j * KISI];
    const a = ke_(dari), b = ke_(ke), G = new Float64Array(W * H).fill(Infinity), asal = new Int32Array(W * H).fill(-1), buka = [[0, a[0], a[1]]]; G[a[1] * W + a[0]] = 0;
    while (buka.length) {
      let m = 0; for (let i = 1; i < buka.length; i++) if (buka[i][0] < buka[m][0]) m = i; const [, i, j] = buka.splice(m, 1)[0];
      if (i === b[0] && j === b[1]) break;
      for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) { const p = i + di, q = j + dj; if ((!di && !dj) || p < 0 || q < 0 || p >= W || q >= H) continue; const [x, z] = xy(p, q); if (!bebas(x, z) && kena(x, z)) continue;
        const g = G[j * W + i] + Math.hypot(di, dj); if (g < G[q * W + p] - 1e-9) { G[q * W + p] = g; asal[q * W + p] = j * W + i; buka.push([g + Math.hypot(p - b[0], q - b[1]), p, q]); } }
    }
    if (!Number.isFinite(G[b[1] * W + b[0]])) return [dari, ke];
    const J = []; for (let k = b[1] * W + b[0]; k >= 0; k = asal[k]) J.unshift(xy(k % W, Math.floor(k / W))); J[0] = dari; J[J.length - 1] = ke;
    const hasil = [J[0]]; for (let i = 0; i < J.length - 1;) { let k = J.length - 1; while (k > i + 1 && !lurus(J[i], J[k], bebas)) k--; hasil.push(J[k]); i = k; }
    return hasil;
  };
}
