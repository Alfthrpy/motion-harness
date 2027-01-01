'use strict';
const isi = document.getElementById('isi'), kabarEl = document.getElementById('kabar');
let jam = 0, tutup = () => {}, giliran = 0;
const WARNA = ['#a8446f', '#2f6f9f', '#b0651a', '#3d7d5a', '#6d55b0', '#9a3b2b'];

/** Elemen DOM; teks selalu teks, tidak pernah HTML. */
function h(nama, sifat, ...anak) {
  const e = document.createElement(nama);
  for (const [k, v] of Object.entries(sifat ?? {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'gaya') for (const [a, b] of Object.entries(v)) a.startsWith('--') ? e.style.setProperty(a, b) : (e.style[a] = b);
    else if (k in e && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...anak.flat(9).filter((x) => x !== null && x !== undefined && x !== false));
  return e;
}
function kabar(t, galat) { kabarEl.textContent = t; kabarEl.className = 'ada' + (galat ? ' galat' : ''); clearTimeout(kabar.t); kabar.t = setTimeout(() => (kabarEl.className = ''), galat ? 7000 : 3500); }
async function minta(j, data) {
  let r;
  try { r = await fetch(j, data === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Panggung': '1' }, body: JSON.stringify(data) }); } catch { throw new Error('Aplikasi tidak menjawab. Periksa apakah panggung app masih berjalan'); }
  const d = await r.json(); if (!r.ok) throw new Error(d.galat || 'Gagal'); return d;
}
const coba = (f) => async (e) => { const t = e?.currentTarget; if (e?.preventDefault) e.preventDefault(); if (t?.tagName === 'BUTTON') t.disabled = true; try { await f(e); } catch (x) { kabar(x.message, true); } finally { if (t?.isConnected && t.tagName === 'BUTTON') t.disabled = false; } };
const mnt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const besar = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// ---------------------------------------------------------------- daftar
async function daftar() {
  let lalu = '';
  const segar = async () => {
    const d = await minta('/api/video'), s = JSON.stringify(d); if (s === lalu) return; lalu = s;
    const K = [['menunggu', 'Menunggu kamu'], ['bekerja', 'Sedang dikerjakan'], ['berhenti', 'Belum selesai'], ['jadi', 'Sudah jadi']];
    isi.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, d.video.length ? 'Video' : 'Belum ada video'),
      !d.video.length && h('section', { class: 'kosong' }, h('h2', {}, 'Mulai dari satu kalimat'), h('p', {}, 'Tulis idenya. Agen menulis cerita, lalu berhenti supaya kamu bisa membacanya sebelum suara dan gambarnya dibuat.'), h('a', { class: 'tombol utama', href: '#/baru' }, 'Video baru')),
      K.map(([k, n]) => { const L = d.video.filter((v) => v.status === k); return L.length ? h('section', { class: 'kelompok' }, h('h2', {}, n), h('ul', { class: 'kisi' }, L.map((v) => h('li', {}, h('a', { class: 'kartu', href: `#/v/${v.id}` },
        h('div', { class: 'gambar' }, v.poster ? h('img', { src: `/berkas/${v.id}/poster.jpg?${Math.round(v.diubah)}`, alt: '', loading: 'lazy' }) : h('span', {}, v.judul)), h('h3', {}, v.judul), h('span', { class: `cap ${v.status}` }, v.kata)))))) : null; })));
  };
  await segar(); jam = setInterval(() => segar().catch(() => {}), 4000);
}

// ---------------------------------------------------------------- video baru
async function baru() {
  const d = await minta('/api/video'), S = { jenis: 'ide' };
  const pilih = (nama, L, kini, kelas) => h('div', { class: `pilih ${kelas ?? ''}` }, L.map(([v, j, k, g]) => h('label', {}, h('input', { type: 'radio', name: nama, value: v, checked: v === kini }), g && h('img', { src: g, alt: '' }), h('b', {}, j), h('span', { class: 'redup kecil' }, k))));
  const teks = h('textarea', { id: 'isiVideo', name: 'isi', rows: 5, required: true, maxlength: '8000' }), label = h('label', { class: 'judul', for: 'isiVideo' }), lama = h('div', {}, h('label', { class: 'judul', for: 'durasi' }, 'Panjang'), h('select', { id: 'durasi', name: 'durasi' }, [[20, 'Sekitar 20 detik'], [30, 'Sekitar 30 detik'], [45, 'Sekitar 45 detik'], [60, 'Sekitar 60 detik']].map(([v, n]) => h('option', { value: String(v), selected: v === 30 }, n))));
  const ganti = () => { const n = S.jenis === 'naskah'; label.textContent = n ? 'Naskah' : 'Idenya apa?'; teks.placeholder = n ? 'DIMAS: Siapa yang ganti password WiFi?\nAYU: Saya. Hutangmu di kantin belum lunas.' : 'Satpam takut pada kucing yang ternyata pemilik gedung'; teks.rows = n ? 10 : 4; lama.hidden = n; };
  const jenis = h('fieldset', { onchange: (e) => { S.jenis = e.target.value; ganti(); } }, h('legend', {}, 'Kamu punya apa?'), pilih('jenis', [['ide', 'Ide', 'Agen yang menulis ceritanya'], ['naskah', 'Naskah jadi', 'Dipakai kata demi kata']], 'ide'));
  ganti();
  const kirim = h('button', { class: 'tombol kuat', type: 'submit' }, d.llm ? 'Buat video' : 'Simpan');
  isi.replaceChildren(h('div', { class: 'lebar sempit' }, h('h1', {}, 'Video baru'),
    !d.llm && h('p', { class: 'pesan awas', gaya: { marginTop: '18px' } }, 'Kunci LLM belum diisi, jadi agen bawaan belum bisa bekerja. ', h('a', { href: '#/kelengkapan' }, 'Isi di Kelengkapan'), ', atau lanjutkan dengan agenmu sendiri lewat MCP.'),
    h('form', { onsubmit: async (e) => { e.preventDefault(); kirim.disabled = true; try { const r = await minta('/api/video', Object.fromEntries(new FormData(e.target))); location.hash = `#/v/${r.id}`; } catch (x) { kabar(x.message, true); kirim.disabled = false; } } },
      jenis, h('div', {}, label, teks), h('div', {}, h('label', { class: 'judul', for: 'judul' }, 'Judul ', h('span', { class: 'redup' }, '(boleh kosong)')), h('input', { type: 'text', id: 'judul', name: 'judul', maxlength: '80' })), lama,
      h('fieldset', {}, h('legend', {}, 'Gaya gambar'), pilih('gaya', [['utama@1', 'Utama', 'Garis tebal, warna hangat', '/gaya/utama.jpg'], ['kertas@1', 'Kertas', 'Seperti guntingan', '/gaya/kertas.jpg'], ['cetak@1', 'Cetak', 'Bintik cetakan lama', '/gaya/cetak.jpg']], 'utama@1', 'gaya')),
      h('fieldset', {}, h('legend', {}, 'Kapan agen harus berhenti?'), pilih('mode', [['ringkas', 'Cerita dan draf', 'Dua kali kamu cek'], ['penuh', 'Tiga kali', 'Ditambah papan cerita bersuara'], ['bebas', 'Jalan terus', 'Langsung final, tanpa kamu cek']], 'ringkas')),
      h('fieldset', {}, h('legend', {}, 'Suara'), pilih('suara', [['dalang', 'dalang', 'Gratis, di PC ini'], ['elevenlabs', 'ElevenLabs', 'Berbayar, butuh kunci']], 'dalang')),
      h('div', { class: 'baris-form' }, kirim, d.llm && h('span', { class: 'redup kecil' }, 'Agen berhenti sendiri bila biayanya mencapai Rp3.000')))));
  teks.focus();
}

// ---------------------------------------------------------------- tinjau
async function tinjau(id) {
  const P = `/api/video/${id}`, draf = new Map(); // isian catatan yang belum disimpan
  let D, buka = null, sumber = '', versi = 0, tandaKiri = '', tandaKanan = '', media = null, kiniLn = -1, warna = {};
  const kiri = h('section', { class: 'layar gelap', 'aria-label': 'Video' }), kanan = h('section', { class: 'sisi', 'aria-label': 'Naskah dan catatan' }), akar = h('div', {}, h('div', { class: 'tinjau' }, kiri, kanan));
  isi.replaceChildren(akar);
  const muat = async () => { D = await minta(P); warna = {}; [...new Set(D.naskah.map((b) => b.tokoh).filter(Boolean))].forEach((n, i) => (warna[n] = WARNA[i % WARNA.length])); document.title = `${D.judul} · panggung`; gambar(); };
  const kirim = (apa, data) => minta(`${P}/${apa}`, data).then(muat);
  const aktif = () => D.naskah.filter((b) => b.mulai !== null);
  const diWaktu = (t) => { const L = aktif(); return L.find((b) => t < b.selesai) ?? L.at(-1); };
  const keBaris = (b, main = true) => { if (!media || b.mulai === null) return; media.currentTime = b.mulai + 0.02; if (main) media.play().catch(() => {}); };
  const tulisDi = (kunci, t) => { media?.pause(); buka = kunci; if (!draf.has(kunci)) draf.set(kunci, { isi: '', t }); kananGambar(true); const a = kanan.querySelector(`[data-tulis="${kunci}"] textarea`); a?.focus({ preventScroll: true }); a?.scrollIntoView({ block: 'center', behavior: 'smooth' }); };

  function gambar() { const papan = D.tahap === 'papan', cerita = !D.ada['draf.mp4'] && !papan && !D.ada['final.mp4']; akar.className = cerita ? 'cerita' : ''; kiriGambar(papan); kananGambar(); }

  function kiriGambar(papan) {
    const V = D.versi.filter((v) => v.tahap === 'draf'), bekerja = !!D.kerja;
    const T = JSON.stringify([D.judul, D.status, D.urutan, D.ada, D.kerja, D.galat, D.tahap, D.versi.length, D.llm, versi, D.mode]);
    if (T === tandaKiri) { if (bekerja) majuGambar(); return; }
    tandaKiri = T; const simpan = media?.currentTime ?? 0, tadinya = sumber; media = null; clearInterval(tinjau.jarum);
    const KATA = { setuju: 'disetujui', menunggu: 'giliranmu', perbaiki: 'diperbaiki' };
    const kepala = [h('h1', {}, D.judul), h('ol', { class: 'tahap' }, D.urutan.map((u) => h('li', { 'data-s': u.status }, u.nama + (KATA[u.status] ? `: ${KATA[u.status]}` : ''))), D.urutan.length ? null : h('li', {}, D.mode === 'bebas' ? 'Dibuat tanpa ditinjau' : 'Belum pernah ditinjau'))];
    const isiKiri = [];
    const pilihan = D.status === 'jadi' || (D.ada['final.mp4'] && !D.tahap && !D.ada['draf.mp4']) ? 'final.mp4' : D.ada['draf.mp4'] ? 'draf.mp4' : '';
    if (!bekerja && papan) {
      const n = D.versi.at(-1).n, g = h('img', { class: 'bingkai', alt: 'Papan cerita' }), a = h('audio', { src: `/berkas/${id}/audio.wav?${D.ada['audio.wav']}`, preload: 'auto' });
      media = a; sumber = a.src; isiKiri.push(h('div', { class: 'tonton' }, g, a)); a.ganti = (i) => { g.src = `/berkas/${id}/versi/${n}-papan/${i}.jpg`; }; a.ganti(0);
    } else if (!bekerja && pilihan) {
      const lama = versi && V.find((v) => v.n === versi), src = lama ? `/berkas/${id}/versi/${lama.n}.mp4` : `/berkas/${id}/${pilihan}?${D.ada[pilihan]}`;
      media = h('video', { src, playsinline: true, preload: 'auto', onclick: () => putar() }); sumber = src; if (tadinya) media.currentTime = simpan; isiKiri.push(h('div', { class: 'tonton' }, media));
    }
    if (media) {
      const L = aktif(), total = L.length ? L.at(-1).selesai + 0.3 : 1, jarum = h('i', { class: 'jarum' }), jamEl = h('span', { class: 'jam' }), main = h('button', { class: 'tombol', onclick: () => putar() }, 'Putar');
      const garis = h('div', { class: 'waktu', role: 'group', 'aria-label': 'Garis waktu' }, L.map((b) => h('button', { 'data-baris': b.baris, title: `${b.nama || 'Diam'}: ${b.teks || b.aksi.join(', ')}`, 'aria-label': `${mnt(b.mulai)} ${b.nama || 'diam'}`, gaya: { left: `${(b.mulai / total) * 100}%`, width: `${((b.selesai - b.mulai) / total) * 100}%`, ...(b.tokoh ? { '--c': warna[b.tokoh] } : {}) }, onclick: () => keBaris(b) })), jarum);
      const m = media; tinjau.jarum = setInterval(() => {
        const t = m.currentTime, b = diWaktu(t), i = D.naskah.indexOf(b); jarum.style.left = `${Math.min(99.5, (t / total) * 100)}%`; jamEl.textContent = `${mnt(t)} / ${mnt(m.duration || total)}`; main.textContent = m.paused ? 'Putar' : 'Jeda';
        if (i !== kiniLn) { kanan.querySelector('.ln.kini')?.classList.remove('kini'); kiniLn = i; const e = kanan.querySelectorAll('.ln')[i]; e?.classList.add('kini'); if (!m.paused && e && !kanan.contains(document.activeElement) && matchMedia('(min-width:821px)').matches) e.scrollIntoView({ block: 'nearest' }); m.ganti?.(Math.max(0, i)); } }, 90);
      if (versi) garis.hidden = true;
      isiKiri.push(garis, h('div', { class: 'kendali' }, main, jamEl,
        V.length > 1 && h('button', { class: 'tombol', 'aria-pressed': versi ? 'true' : 'false', onclick: () => { versi = versi ? 0 : V.at(-2).n; gambar(); } }, versi ? 'Lihat yang baru' : 'Lihat versi lama'),
        D.tahap && !versi && h('button', { class: 'tombol utama', onclick: () => { const b = diWaktu(media.currentTime); tulisDi(b?.baris ?? '', media.currentTime); } }, 'Catat di sini'),
        D.ada['final.mp4'] > 0 && D.status === 'jadi' && h('a', { class: 'tombol utama', href: `/berkas/${id}/final.mp4?unduh`, download: '' }, 'Unduh MP4')));
    }
    if (bekerja) isiKiri.push(h('div', { class: 'tonton' }, h('div', { class: 'kerja' }, h('h2', { id: 'kSebut' }), h('div', { class: 'batang', id: 'kBatang' }, h('i')), h('p', { class: 'redup kecil', id: 'kBiaya', gaya: { color: 'var(--pudar)' } }), h('ul', { class: 'jejak', id: 'kJejak' }), h('div', {}, h('button', { class: 'tombol', onclick: coba(() => kirim('agen', { aksi: 'henti' })) }, 'Hentikan')))));
    else if (!D.tahap) isiKiri.push(lanjut());
    else if (!media) isiKiri.push(h('div', { class: 'kerja' }, D.kebutuhan && h('p', { gaya: { color: 'var(--pudar)' } }, D.milik_naskah ? 'Naskahmu dipakai kata demi kata. Yang kamu cek di sini: tempat, gerak, dan emosinya.' : 'Baca ceritanya dulu. Mengubahnya sekarang paling murah, karena suara dan gambarnya belum dibuat.'), h('p', { class: 'kecil', gaya: { color: 'var(--pudar)' } }, `Biaya agen sejauh ini Rp${D.biaya.toLocaleString('id-ID')}`)));
    kiri.replaceChildren(...kepala, ...isiKiri); if (bekerja) majuGambar();
  }
  function majuGambar() {
    const $ = (x) => kiri.querySelector(x); if (!$('#kSebut')) return;
    $('#kSebut').textContent = D.kerja === 'final' ? 'Membuat video final' : D.sebut || 'Agen mulai bekerja'; const m = D.kemajuan; $('#kBatang').className = 'batang' + (m === null ? ' cari' : ''); $('#kBatang i').style.width = m === null ? '' : `${m * 100}%`;
    const sisa = D.sisa === null ? '' : D.sisa < 60 ? 'kurang dari semenit lagi' : `sekitar ${Math.ceil(D.sisa / 60)} menit lagi`, biaya = `Rp${D.biaya.toLocaleString('id-ID')} dari batas Rp${D.batas.toLocaleString('id-ID')}`;
    $('#kBiaya').textContent = [D.kerja === 'final' ? (m === null ? 'Menyiapkan' : `${Math.round(m * 100)}% gambar selesai`) : biaya, sisa].filter(Boolean).join(', ');
    const L = D.kerja === 'final' ? [] : D.langkah.filter((x) => x.sebut).map((x) => x.sebut).filter((x, i, a) => x !== a[i - 1]).slice(-6); $('#kJejak').replaceChildren(...L.map((x) => h('li', {}, x)));
  }
  function lanjut() {
    const habis = D.biaya >= D.batas, T = [];
    if (D.galat) T.push(h('p', { class: 'pesan salah' }, besar(D.galat)));
    if (D.kata.startsWith('Draf disetujui')) T.push(h('button', { class: 'tombol utama', onclick: coba(() => kirim('agen', { aksi: 'final' })) }, 'Buat video final'));
    else if (D.status !== 'jadi') {
      if (D.ada['draf.mp4'] && !D.catatan.some((c) => c.status === 'terbuka')) T.push(h('button', { class: 'tombol utama', onclick: coba(() => kirim('agen', { aksi: 'tinjau' })) }, 'Tinjau draf ini'));
      if (D.llm) T.push(h('button', { class: 'tombol', onclick: coba(() => kirim('agen', { aksi: 'mulai', tambah: habis })) }, habis ? 'Lanjutkan, tambah batas Rp2.000' : 'Lanjutkan dengan agen'));
      else T.push(h('div', { class: 'salin' }, h('p', { gaya: { color: 'var(--pudar)' } }, 'Kunci LLM belum diisi. Agenmu sendiri bisa melanjutkan lewat MCP dengan pesan ini:'), h('code', {}, `Lanjutkan video ${id} dengan alat panggung. Mulai dengan mulai("${id}") dan ikuti langkah berikutnya.`), h('a', { href: '#/kelengkapan' }, 'Isi kunci LLM')));
    }
    return h('div', { class: 'kendali' }, T);
  }

  function tulisan(kunci, label) {
    const S = draf.get(kunci), a = h('textarea', { 'aria-label': label, placeholder: 'Apa yang salah, dan maunya bagaimana?', oninput: (e) => (S.isi = e.target.value), onkeydown: (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) simpan(e); if (e.key === 'Escape') batal(); } }); a.value = S.isi;
    const batal = () => { draf.delete(kunci); buka = null; kananGambar(true); };
    const simpan = coba(async () => { if (kunci.startsWith('ulang-')) await minta(`${P}/ulangi`, { no: +kunci.slice(6), isi: S.isi }); else await minta(`${P}/catatan`, { isi: S.isi, baris: kunci === 'semua' ? '' : kunci, t: S.t }); draf.delete(kunci); buka = null; await muat(); });
    return h('div', { class: 'tulis', 'data-tulis': kunci }, a, h('div', { class: 'baris-form' }, h('button', { class: 'tombol kuat', onclick: simpan }, 'Simpan catatan'), h('button', { class: 'tautan', onclick: batal }, 'Batal')));
  }
  function nota(c) {
    const bisa = !!D.tahap, k = `ulang-${c.no}`, dari = { agen: 'Agen', pemilik: 'Kamu' };
    return [h('div', { class: `nota ${c.status}` }, h('p', {}, c.isi), c.riwayat.map((r) => h('p', {}, h('span', { class: 'siapa' }, `${dari[r.dari]}: `), r.isi)),
      c.status === 'mentok' && h('p', {}, h('span', { class: 'siapa' }, 'Sudah dicoba tiga kali. '), 'Kemungkinan ini cacat mesin, bukan kesalahan arahan. Agen tidak akan mencobanya lagi.'),
      bisa && c.status === 'terbuka' && !c.riwayat.length && h('button', { class: 'tautan', onclick: coba(() => kirim('hapus', { no: c.no })) }, 'Hapus'),
      bisa && c.status === 'dijawab' && buka !== k && h('button', { class: 'tautan', onclick: () => tulisDi(k) }, 'Belum beres')), buka === k && tulisan(k, 'Kenapa belum beres')];
  }
  function kananGambar(paksa) {
    const T = JSON.stringify([D.naskah, D.catatan, D.tahap, D.versi, D.kerja, buka]); if (!paksa && T === tandaKanan) return; tandaKanan = T;
    const gulung = kanan.querySelector('.gulung')?.scrollTop ?? 0, fokus = document.activeElement?.closest?.('[data-tulis]')?.dataset.tulis, B = [], terakhir = D.versi.at(-1), ubah = Object.fromEntries((terakhir?.berubah ?? []).filter((u) => u.baris).map((u) => [u.baris, u])), hilang = (terakhir?.berubah ?? []).filter((u) => !u.baris);
    const tampil = D.catatan.filter((c) => c.status !== 'selesai'), umum = tampil.filter((c) => !c.baris || !D.naskah.some((b) => b.baris === c.baris)); let ad = -1;
    B.push(...umum.map(nota)); if (buka === 'semua') B.push(tulisan('semua', 'Catatan untuk seluruh video'));
    if (hilang.length) B.push(h('p', { class: `pesan ${hilang.some((u) => !u.diminta) ? 'salah' : ''}` }, `${hilang.length} baris dihapus sejak versi sebelumnya`));
    for (const b of D.naskah) {
      if (b.adegan !== ad) { ad = b.adegan; B.push(h('p', { class: 'adegan' }, h('b', {}, besar((b.tempat || '').split('@')[0].replaceAll('_', ' '))), b.niat && `. ${b.niat}`)); }
      const u = ubah[b.baris], N = tampil.filter((c) => c.baris === b.baris);
      B.push(h('div', { class: 'ln' + (D.naskah.indexOf(b) === kiniLn && media ? ' kini' : ''), gaya: b.tokoh ? { '--c': warna[b.tokoh] } : {} }, h('div', { class: 'kata' },
        h('button', { class: 'putar', disabled: b.mulai === null, onclick: () => keBaris(b), 'aria-label': b.mulai === null ? 'Belum ada suara' : `Putar dari ${mnt(b.mulai)}` }, b.mulai === null ? '' : mnt(b.mulai)),
        h('div', {}, h('p', {}, b.nama && b.teks && h('b', {}, `${b.nama} `), b.teks || h('i', { class: 'redup' }, 'Diam'), u && h('span', { class: `ubah ${u.diminta ? '' : 'liar'}` }, u.diminta ? 'Diubah' : 'Berubah tanpa diminta')), (b.aksi.length || b.emosi) ? h('p', { class: 'gerak' }, besar([b.emosi, ...b.aksi].filter(Boolean).join(', '))) : null),
        D.tahap && buka !== b.baris ? h('button', { class: 'tautan', onclick: () => tulisDi(b.baris, b.mulai) }, 'Catat') : h('span')), N.map(nota), buka === b.baris && tulisan(b.baris, `Catatan untuk: ${b.teks || 'diam'}`)));
    }
    if (!D.naskah.length) B.push(h('p', { class: 'muat' }, D.kerja ? 'Ceritanya muncul di sini begitu selesai ditulis.' : 'Belum ada cerita.'));
    const g = h('div', { class: 'gulung' }, B), n = D.catatan.filter((c) => c.status === 'terbuka').length, final = D.tahap === 'draf';
    const putus = D.tahap && h('div', { class: 'putus' }, h('p', {}, n ? `${n} catatan siap dikirim` : D.catatan.some((c) => c.status === 'dijawab') ? 'Cek jawaban agen. Yang tidak kamu tandai dianggap beres.' : 'Klik Catat di baris yang perlu diubah.'),
      buka !== 'semua' && h('button', { class: 'tautan', onclick: () => tulisDi('semua') }, 'Catatan umum'),
      n ? h('button', { class: 'tombol kuat', onclick: coba(async () => { if ([...draf.values()].some((x) => x.isi.trim())) throw new Error('Ada catatan yang belum disimpan'); await kirim('putuskan', { setuju: false }); kabar(D.llm ? 'Catatan dikirim. Agen mulai memperbaiki' : 'Catatan disimpan untuk agenmu'); }) }, 'Kirim ke agen')
        : h('button', { class: 'tombol kuat', onclick: coba(async () => { if ([...draf.values()].some((x) => x.isi.trim())) throw new Error('Ada catatan yang belum disimpan'); await kirim('putuskan', { setuju: true }); kabar(final ? 'Disetujui. Video final sedang dibuat' : 'Disetujui'); }) }, final ? 'Setuju, buat final' : 'Setuju, lanjutkan'));
    kanan.replaceChildren(g, ...(putus ? [putus] : [])); g.scrollTop = gulung; if (fokus) { const a = kanan.querySelector(`[data-tulis="${fokus}"] textarea`); a?.focus({ preventScroll: true }); a?.setSelectionRange(a.value.length, a.value.length); }
    const P2 = new Set(tampil.map((c) => c.baris)); kiri.querySelectorAll('.waktu button').forEach((e) => e.classList.toggle('ada', P2.has(e.dataset.baris)));
  }
  const putar = () => media && (media.paused ? media.play().catch((e) => kabar(e.message, true)) : media.pause());
  const tombol = (e) => { if (e.target.closest('input,textarea,select,button,a') || e.ctrlKey || e.metaKey || e.altKey || !media) return; if (e.key === ' ') { e.preventDefault(); putar(); } if (e.key.toLowerCase() === 'c' && D.tahap) { e.preventDefault(); tulisDi(diWaktu(media.currentTime)?.baris ?? 'semua', media.currentTime); } };
  addEventListener('keydown', tombol); tutup = () => { removeEventListener('keydown', tombol); clearInterval(tinjau.jarum); media?.pause(); };
  await muat(); jam = setInterval(() => muat().catch((e) => { if (!kabarEl.className) kabar(e.message, true); }), 2000);
}

// ---------------------------------------------------------------- kelengkapan
async function kelengkapan(ulang) {
  isi.replaceChildren(h('p', { class: 'muat' }, 'Memeriksa PC…'));
  const g = giliran, d = await minta('/api/lengkap' + (ulang ? '?ulang' : '')); if (g !== giliran) return;
  const isian = (nama, judul, ket, rahasia, contoh) => { const a = h('input', { type: rahasia ? 'password' : 'text', id: nama, autocomplete: 'off', spellcheck: 'false', placeholder: rahasia ? (d.kunci[nama] ? 'Sudah terpasang. Isi untuk mengganti' : 'Tempel kuncinya') : contoh }); if (!rahasia) a.value = d.kunci[nama] || '';
    const simpan = async (v) => { await minta('/api/kunci', { nama, nilai: v }); kabar('Tersimpan'); await kelengkapan(); };
    return h('form', { gaya: { gap: '8px', marginTop: '20px' }, onsubmit: coba(() => { if (rahasia && !a.value.trim()) throw new Error('Kuncinya masih kosong'); return simpan(a.value); }) }, h('label', { class: 'judul', for: nama, gaya: { margin: '0' } }, judul), h('p', { class: 'redup kecil' }, ket), h('div', { class: 'baris-form', gaya: { flexWrap: 'nowrap' } }, a, h('button', { class: 'tombol' }, 'Simpan')), rahasia && d.kunci[nama] && h('div', {}, h('button', { type: 'button', class: 'tautan', onclick: coba(() => simpan('')) }, 'Hapus kunci'))); };
  const kurang = d.program.filter((p) => p.wajib && !p.ada).length;
  isi.replaceChildren(h('div', { class: 'lebar sempit' }, h('h1', {}, 'Kelengkapan'), h('p', { class: 'redup', gaya: { marginTop: '8px' } }, kurang ? `${kurang} program wajib belum terpasang.` : 'Semua program wajib sudah terpasang.'),
    h('section', { class: 'kelompok' }, h('h2', {}, 'Kunci'), h('p', { class: 'redup' }, 'Disimpan di berkas .env di PC ini. Nilainya tidak pernah ditampilkan lagi.'),
      isian('LLM_API_KEY', 'Kunci LLM', 'Untuk agen bawaan. Bawaannya Kenari; penyedia lain berformat OpenAI juga bisa.', true), isian('LLM_BASE_URL', 'Alamat LLM', 'Kosongkan untuk Kenari.', false, 'https://kenari.id/v1'), isian('LLM_MODEL', 'Model', 'Kosongkan untuk Muse Ember 1.1.', false, d.kunci.model_bawaan), isian('ELEVENLABS_API_KEY', 'Kunci ElevenLabs', 'Hanya bila ingin suara awan. Paket gratisnya tidak boleh dipakai komersial.', true)),
    h('section', { class: 'kelompok' }, h('h2', {}, 'Program'), h('p', { class: 'redup kecil' }, d.mesin), h('ul', { class: 'lengkap' }, d.program.map((p) => h('li', {}, h('b', {}, p.nama), h('div', {}, p.ada ? h('span', { class: 'ada' }, 'Ada') : h('span', { class: p.wajib ? 'kurang' : 'redup' }, p.wajib ? 'Kurang' : 'Tidak ada, opsional'), h('p', { class: 'redup kecil' }, p.ada ? p.info : p.cara))))), h('button', { class: 'tombol', onclick: coba(() => kelengkapan(true)) }, 'Periksa lagi'))));
}

// ---------------------------------------------------------------- arah
async function arah() {
  clearInterval(jam); tutup(); tutup = () => {}; giliran++; const j = location.hash.slice(1) || '/', m = j.match(/^\/v\/([a-z0-9_-]+)$/);
  document.title = 'panggung'; document.querySelectorAll('.atas nav a').forEach((a) => { const k = a.getAttribute('href').slice(1); k === j || (k === '/' && m) ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
  try { await (m ? tinjau(m[1]) : j === '/baru' ? baru() : j === '/kelengkapan' ? kelengkapan() : daftar()); } catch (e) { isi.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, 'Tidak bisa dibuka'), h('p', { class: 'pesan salah', gaya: { marginTop: '18px' } }, e.message), h('p', { gaya: { marginTop: '18px' } }, h('a', { href: '#/' }, 'Kembali ke daftar video')))); }
}
addEventListener('hashchange', () => { arah(); isi.focus({ preventScroll: true }); scrollTo(0, 0); }); arah();
