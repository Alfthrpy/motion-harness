'use strict';
const main = document.getElementById('isi'), toastEl = document.getElementById('kabar');
let timer = 0, cleanup = () => {}, turn = 0, refreshMode = () => route();
const COLORS = ['#c9481a', '#0f6b52', '#8d3563', '#2a62a0', '#8a5a00', '#6a4bb0'];
const fullSwitch = document.getElementById('lengkap');
try { fullSwitch.checked = localStorage.getItem('panggung.lengkap') === '1'; } catch { /* storage is blocked; start in easy mode */ }
const isFull = () => fullSwitch.checked;
fullSwitch.addEventListener('change', () => { try { localStorage.setItem('panggung.lengkap', isFull() ? '1' : '0'); } catch { /* not saved */ } refreshMode(); });

/** DOM element; text is always text, never HTML. */
function h(name, attrs, ...children) {
  const e = document.createElement(name);
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style') for (const [a, b] of Object.entries(v)) a.startsWith('--') ? e.style.setProperty(a, b) : (e.style[a] = b);
    else if (k in e && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...children.flat(9).filter((x) => x !== null && x !== undefined && x !== false));
  return e;
}
function toast(t, isError) { toastEl.textContent = t; toastEl.className = 'ada' + (isError ? ' galat' : ''); clearTimeout(toast.t); toast.t = setTimeout(() => (toastEl.className = ''), isError ? 7000 : 3500); }
async function request(j, data) {
  let r;
  try { r = await fetch(j, data === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Stage': '1' }, body: JSON.stringify(data) }); } catch { throw new Error('Aplikasi tidak menjawab. Periksa apakah stage app masih berjalan'); }
  const d = await r.json(); if (!r.ok) throw new Error(d.error || 'Gagal'); return d;
}
const guarded = (f) => async (e) => { const t = e?.currentTarget; if (e?.preventDefault) e.preventDefault(); if (t?.tagName === 'BUTTON') t.disabled = true; try { await f(e); } catch (x) { toast(x.message, true); } finally { if (t?.isConnected && t.tagName === 'BUTTON') t.disabled = false; } };
const clock = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const rupiah = (n) => `Rp${Math.round(n).toLocaleString('id-ID')}`;
const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// ---------------------------------------------------------------- home: create a video and the video list
const EXAMPLES = ['Satpam takut pada kucing yang ternyata pemilik gedung', 'Anak kos pura-pura sakit supaya tidak ditagih uang sewa', 'Nenek memarahi robot penyapu karena kerjanya kurang bersih'];
async function showHome() {
  const g = turn, d = await request('/api/video'), M = await request('/api/music'); if (g !== turn) return;
  const S = { hasScript: false };
  const select = (id, title, L, current) => h('div', {}, h('label', { for: id }, title), h('select', { id, name: id }, L.map(([v, n]) => h('option', { value: String(v), selected: v === current }, n))));
  const text = h('textarea', { id: 'isiVideo', name: 'content', required: true, maxlength: '8000', oninput: () => grow() }), title = h('label', { for: 'isiVideo', class: 'tanya' }), kind = h('input', { type: 'hidden', name: 'kind', value: 'idea' });
  const grow = () => { text.style.height = 'auto'; text.style.height = `${Math.min(text.scrollHeight + 4, 340)}px`; };
  const toggle = h('button', { type: 'button', class: 'tautan', onclick: () => { S.hasScript = !S.hasScript; refresh(); text.focus(); } });
  const examples = h('div', { class: 'contoh' }, EXAMPLES.map((c) => h('button', { type: 'button', onclick: () => { text.value = c; grow(); text.focus(); } }, c)));
  const options = h('div', { class: 'pilihan' });
  const refresh = () => {
    kind.value = S.hasScript ? 'script' : 'idea'; title.textContent = S.hasScript ? 'Tempel naskahnya' : 'Mau cerita apa?'; toggle.textContent = S.hasScript ? 'Mulai dari ide saja' : 'Saya sudah punya naskah'; examples.hidden = S.hasScript || isFull();
    text.placeholder = S.hasScript ? 'DIMAS: Siapa yang ganti password WiFi?\nAYU: Saya. Hutangmu di kantin belum lunas.' : 'Satu kalimat cukup'; text.rows = S.hasScript ? 6 : 2; grow();
    if (!isFull()) options.replaceChildren();
    else if (!options.firstChild) options.replaceChildren(
      h('div', { class: 'penuh' }, h('label', { for: 'judul' }, 'Judul'), h('input', { type: 'text', id: 'judul', name: 'title', maxlength: '80', placeholder: 'Boleh kosong' })),
      select('duration', 'Panjang', [[20, 'Sekitar 20 detik'], [30, 'Sekitar 30 detik'], [45, 'Sekitar 45 detik'], [60, 'Sekitar 60 detik']], 30),
      select('music', 'Musik', [['', 'Agen yang pilih'], ...M.mood.map((x) => [x.id, x.name]), ['none', 'Tanpa musik'], ...M.own.map((x) => [x.id, x.name])], ''),
      select('mode', 'Kamu mengecek', [['brief', 'Cerita dan draf'], ['full', 'Cerita, papan, dan draf'], ['free', 'Tidak usah, langsung jadi']], 'brief'),
      select('voice', 'Suara', [['dalang', 'dalang, gratis'], ['kenari', 'Kenari (Gemini/ElevenLabs), berbayar'], ['elevenlabs', 'ElevenLabs langsung, berbayar']], 'dalang'),
      h('fieldset', { class: 'penuh gaya' }, h('legend', {}, 'Gaya gambar'), [['utama@1', 'Utama', 'style-utama'], ['kertas@1', 'Kertas', 'style-kertas'], ['cetak@1', 'Cetak', 'style-cetak']].map(([v, n, f]) => h('label', {}, h('input', { type: 'radio', name: 'style', value: v, checked: v === 'utama@1' }), h('img', { src: `/gambar/${f}.jpg`, alt: '' }), n))));
  };
  const submit = h('button', { class: 'tombol utama', type: 'submit' }, d.llm ? 'Buat videonya' : 'Simpan dulu');
  const bubble = h('form', { class: 'balon', onsubmit: async (e) => { e.preventDefault(); submit.disabled = true; try { const r = await request('/api/video', Object.fromEntries(new FormData(e.target))); location.hash = `#/v/${r.id}`; } catch (x) { toast(x.message, true); submit.disabled = false; } } },
    kind, title, text, examples, options, h('div', { class: 'baris-form' }, submit, toggle),
    !d.llm && h('p', { class: 'kecil' }, 'Kunci LLM belum diisi, jadi belum ada yang menulis ceritanya. ', h('a', { href: '#/pengaturan' }, 'Isi kuncinya')));
  const shelf = h('section', { class: 'rak', 'aria-label': 'Video' });
  main.replaceChildren(h('section', { class: 'sampul' }, h('picture', {}, h('source', { media: '(max-width:820px)', srcset: '/gambar/cover-small.jpg' }), h('img', { src: '/gambar/cover.jpg', alt: 'Raka berdiri di Warkop Bu Sari' })), bubble), shelf);
  refreshMode = refresh; refresh();
  let previous = '';
  const update = async (D) => {
    const s = JSON.stringify(D); if (s === previous || g !== turn) return; previous = s;
    shelf.hidden = !D.video.length;
    shelf.replaceChildren(h('div', { class: 'lebar' }, h('h2', {}, 'Videomu'), h('ul', { class: 'kisi' }, D.video.map((v) => h('li', {}, h('a', { class: `kartu ${v.status}`, href: `#/v/${v.id}` },
      h('div', { class: 'gambar' }, v.poster ? h('img', { src: `/berkas/${v.id}/poster.jpg?${Math.round(v.modified)}`, alt: '', loading: 'lazy' }) : h('span', {}, v.title), v.status === 'menunggu' && h('b', { class: 'stiker' }, 'Giliranmu')), h('h3', {}, v.title), h('p', { class: 'kecil' }, v.words)))))));
  };
  await update(d); timer = setInterval(() => request('/api/video').then(update).catch(() => {}), 4000);
  if (matchMedia('(min-width:821px)').matches) text.focus({ preventScroll: true });
}

// ---------------------------------------------------------------- choosing music
async function chooseMusic(id, current, onDone) {
  const M = await request('/api/music'), a = new Audio(); let chosen = '', playing = null;
  const stop = () => { a.pause(); if (playing) { playing.textContent = 'Dengar'; playing.setAttribute('aria-pressed', 'false'); } playing = null; }; a.onended = stop;
  const apply = h('button', { class: 'tombol utama', disabled: true, onclick: guarded(async (e) => { const b = e.currentTarget; stop(); b.textContent = 'Memasang…'; try { await request(`/api/video/${id}/music`, { song: chosen }); } finally { b.textContent = 'Pakai musik ini'; } dialog.close(); toast('Musik diganti'); await onDone(); }) }, 'Pakai musik ini');
  const row = (v, name, description, previewId) => h('li', {}, h('label', {}, h('input', { type: 'radio', name: 'song', value: v, onchange: () => { chosen = v; apply.disabled = false; } }), h('span', {}, h('b', {}, name), h('span', { class: 'redup kecil' }, description))), previewId && h('button', { class: 'tombol kecil', 'aria-pressed': 'false', 'aria-label': `Dengar ${name}`, onclick: (e) => { const t = e.currentTarget, same = playing === t; stop(); if (same) return; playing = t; t.textContent = 'Berhenti'; t.setAttribute('aria-pressed', 'true'); a.src = `/cuplikan/${previewId}`; a.play().catch((x) => { if (x.name !== 'AbortError') { toast(x.message, true); stop(); } }); } }, 'Dengar'));
  const L = [...M.mood.flatMap((s) => s.songs.map((l) => row(l.id, l.name, `${s.name}. ${capitalize(l.feeling)}`, l.id))), ...M.own.map((l) => row(l.id, l.name, 'Musik milikmu', l.id)), row('none', 'Tanpa musik', 'Hanya suara orang dan ruangan')];
  const dialog = h('dialog', { class: 'musik', 'aria-label': 'Pilih musik', onclose: () => { stop(); dialog.remove(); } }, h('h2', {}, 'Pilih musik'), h('p', { class: 'redup' }, `Sekarang: ${current || 'belum ada'}. Menggantinya tidak memakai agen, jadi tidak ada biaya.`), h('ul', {}, L), h('div', { class: 'baris-form' }, apply, h('button', { class: 'tautan', onclick: () => dialog.close() }, 'Batal')));
  document.body.append(dialog); dialog.showModal();
}

// ---------------------------------------------------------------- review
async function showReview(id) {
  const P = `/api/video/${id}`, drafts = new Map(); // note drafts that are not saved yet
  let D, openKey = null, source = '', version = 0, leftMark = '', rightMark = '', media = null, currentLine = -1, colors = {};
  const leftPane = h('section', { class: 'layar gelap', 'aria-label': 'Video' }), rightPane = h('section', { class: 'sisi', 'aria-label': 'Naskah dan catatan' }), root = h('div', {}, h('div', { class: 'tinjau' }, leftPane, rightPane));
  main.replaceChildren(root); refreshMode = () => { leftMark = rightMark = ''; draw(); };
  const load = async () => { D = await request(P); colors = {}; [...new Set(D.script.map((b) => b.character).filter(Boolean))].forEach((n, i) => (colors[n] = COLORS[i % COLORS.length])); document.title = `${D.title} · panggung`; draw(); };
  const send = (what, data) => request(`${P}/${what}`, data).then(load);
  const activeLines = () => D.script.filter((b) => b.start !== null);
  const lineAt = (t) => { const L = activeLines(); return L.find((b) => t < b.end) ?? L.at(-1); };
  const seekLine = (b, play = true) => { if (!media || b.start === null) return; media.currentTime = b.start + 0.02; if (play) media.play().catch(() => {}); };
  const writeAt = (key, t) => { media?.pause(); openKey = key; if (!drafts.has(key)) drafts.set(key, { content: '', t }); drawRight(true); const a = rightPane.querySelector(`[data-tulis="${key}"] textarea`); a?.focus({ preventScroll: true }); a?.scrollIntoView({ block: 'center', behavior: 'smooth' }); };

  function draw() { const board = D.stage === 'board', story = !D.has['draft.mp4'] && !board && !D.has['final.mp4']; root.className = `${story ? 'cerita' : ''} ${isFull() ? 'lengkap' : 'mudah'} ${D.working ? 'sibuk' : ''}`; drawLeft(board); drawRight(); }

  function drawLeft(board) {
    const V = D.versions.filter((v) => v.stage === 'draft'), working = !!D.working;
    const T = JSON.stringify([D.title, D.status, D.order, D.has, D.working, D.error, D.stage, D.versions.length, D.llm, version, D.mode, D.music]);
    if (T === leftMark) { if (working) drawProgress(); return; }
    leftMark = T; const savedTime = media?.currentTime ?? 0, sourceBefore = source; media = null; clearInterval(showReview.ticker);
    const U = [...D.order, { id: 'final', name: 'Jadi', status: D.status === 'jadi' ? 'setuju' : '' }], STATUS_WORDS = { setuju: 'selesai', menunggu: 'giliranmu', perbaiki: 'diperbaiki' };
    const heading = [D.series && h('p', { class: 'kecil' }, h('a', { href: `#/seri/${D.series.id}` }, `${D.series.title}, episode ${D.series.no}`)), h('h1', {}, D.title), D.order.length ? h('ol', { class: 'tahap' }, U.map((u) => h('li', { 'data-s': u.status }, u.name, STATUS_WORDS[u.status] && h('span', { class: u.status === 'setuju' ? 'baca' : '' }, ` ${STATUS_WORDS[u.status]}`)))) : null];
    const parts = [];
    const videoFile = D.status === 'jadi' || (D.has['final.mp4'] && !D.stage && !D.has['draft.mp4']) ? 'final.mp4' : D.has['draft.mp4'] ? 'draft.mp4' : '';
    if (!working && board) {
      const n = D.versions.at(-1).n, g = h('img', { class: 'bingkai', alt: 'Papan cerita' }), a = h('audio', { src: `/berkas/${id}/audio.wav?${D.has['audio.wav']}`, preload: 'auto' });
      media = a; source = a.src; parts.push(h('div', { class: 'tonton' }, g, a)); a.showFrame = (i) => { g.src = `/berkas/${id}/versions/${n}-board/${i}.jpg`; }; a.showFrame(0);
    } else if (!working && videoFile) {
      const old = version && V.find((v) => v.n === version), src = old ? `/berkas/${id}/versions/${old.n}.mp4` : `/berkas/${id}/${videoFile}?${D.has[videoFile]}`;
      media = h('video', { src, poster: old ? undefined : `/berkas/${id}/poster.jpg`, playsinline: true, preload: 'auto', onclick: () => togglePlay() }); source = src; if (sourceBefore) media.currentTime = savedTime; parts.push(h('div', { class: 'tonton' }, media));
    }
    if (media) {
      const L = activeLines(), total = L.length ? L.at(-1).end + 0.3 : 1, needle = h('i', { class: 'jarum' }), clockEl = h('span', { class: 'jam' }), play = h('button', { class: 'tombol', onclick: () => togglePlay() }, 'Putar');
      const timeline = h('div', { class: 'waktu', role: 'group', 'aria-label': 'Garis waktu' }, L.map((b) => h('button', { 'data-line': b.line, title: `${b.name || 'Diam'}: ${b.text || b.actions.join(', ')}`, 'aria-label': `${clock(b.start)} ${b.name || 'diam'}`, style: { left: `${(b.start / total) * 100}%`, width: `${((b.end - b.start) / total) * 100}%`, ...(b.character ? { '--c': colors[b.character] } : {}) }, onclick: () => seekLine(b) })), needle);
      const m = media; showReview.ticker = setInterval(() => {
        const t = m.currentTime, b = lineAt(t), i = D.script.indexOf(b); needle.style.left = `${Math.min(99.5, (t / total) * 100)}%`; clockEl.textContent = `${clock(t)} / ${clock(m.duration || total)}`; play.textContent = m.paused ? 'Putar' : 'Jeda';
        if (i !== currentLine) { rightPane.querySelector('.ln.kini')?.classList.remove('kini'); currentLine = i; const e = rightPane.querySelectorAll('.ln')[i]; e?.classList.add('kini'); if (!m.paused && e && !rightPane.contains(document.activeElement) && matchMedia('(min-width:821px)').matches) e.scrollIntoView({ block: 'nearest' }); m.showFrame?.(Math.max(0, i)); } }, 90);
      if (version) timeline.hidden = true;
      parts.push(timeline, h('div', { class: 'kendali' }, play, clockEl, (D.has['draft.mp4'] > 0 || board) && !version && h('button', { class: 'tombol', onclick: guarded(() => chooseMusic(id, D.music, async () => { leftMark = ''; await load(); })) }, 'Ganti musik'),
        isFull() && V.length > 1 && h('button', { class: 'tombol', 'aria-pressed': version ? 'true' : 'false', onclick: () => { version = version ? 0 : V.at(-2).n; draw(); } }, version ? 'Lihat yang baru' : 'Lihat versi lama'),
        D.stage && !version && h('button', { class: 'tombol tanda', onclick: () => { const b = lineAt(media.currentTime); writeAt(b?.line ?? '', media.currentTime); } }, isFull() ? 'Catat di sini' : 'Ada yang salah di sini'),
        D.has['final.mp4'] > 0 && D.status === 'jadi' && h('a', { class: 'tombol utama', href: `/berkas/${id}/final.mp4?unduh`, download: '' }, 'Unduh MP4')));
    }
    if (working) parts.push(h('div', { class: 'bekerja' }, h('img', { src: '/gambar/working.jpg', alt: '' }), h('div', { class: 'balon' }, h('h2', { id: 'kSebut' }), h('div', { class: 'batang', id: 'kBatang' }, h('i')), h('p', { class: 'redup kecil', id: 'kBiaya' }), h('ul', { class: 'jejak', id: 'kJejak' }), h('div', {}, h('button', { class: 'tombol', onclick: guarded(() => send('agent', { action: 'stop' })) }, 'Hentikan')))));
    else if (!D.stage) parts.push(nextActions());
    else if (!media) parts.push(h('div', { class: 'bekerja tumpuk' }, h('img', { src: '/gambar/cover-small.jpg', alt: '' }), h('div', { class: 'balon' }, h('p', {}, D.owns_script ? 'Naskahmu dipakai kata demi kata. Cek tempat dan emosinya.' : 'Baca dulu ceritanya. Ketuk Ubah di kalimat yang belum pas.'), h('p', { class: 'kecil redup' }, `Biaya sejauh ini Rp${D.cost.toLocaleString('id-ID')}`))));
    leftPane.replaceChildren(...[...heading, ...parts].filter(Boolean)); if (working) drawProgress();
  }
  function drawProgress() {
    const $ = (x) => leftPane.querySelector(x); if (!$('#kSebut')) return;
    $('#kSebut').textContent = D.working === 'final' ? 'Membuat video final' : D.activity || 'Agen mulai bekerja'; const m = D.progress; $('#kBatang').className = 'batang' + (m === null ? ' cari' : ''); $('#kBatang i').style.width = m === null ? '' : `${m * 100}%`;
    const remaining = D.remaining === null ? '' : D.remaining < 60 ? 'kurang dari semenit lagi' : `sekitar ${Math.ceil(D.remaining / 60)} menit lagi`, cost = `Biaya Rp${D.cost.toLocaleString('id-ID')} dari batas Rp${D.limit.toLocaleString('id-ID')}`;
    $('#kBiaya').textContent = [D.working === 'final' ? (m === null ? 'Menyiapkan' : `${Math.round(m * 100)}% gambar selesai`) : cost, remaining].filter(Boolean).join(', ');
    const L = D.working === 'final' || !isFull() ? [] : D.steps.filter((x) => x.activity).map((x) => x.activity).filter((x, i, a) => x !== a[i - 1]).slice(-6); $('#kJejak').replaceChildren(...L.map((x) => h('li', {}, x)));
  }
  function nextActions() {
    const overBudget = D.cost >= D.limit, T = [];
    if (D.error) T.push(h('p', { class: 'pesan salah' }, capitalize(D.error)));
    if (D.words.startsWith('Draf disetujui')) T.push(h('button', { class: 'tombol utama', onclick: guarded(() => send('agent', { action: 'final' })) }, 'Buat video final'));
    else if (D.status !== 'jadi') {
      if (D.has['draft.mp4'] && !D.notes.some((c) => c.status === 'terbuka')) T.push(h('button', { class: 'tombol utama', onclick: guarded(() => send('agent', { action: 'review' })) }, 'Tinjau draf ini'));
      if (D.llm) T.push(h('button', { class: 'tombol', onclick: guarded(() => send('agent', { action: 'start', raise_limit: overBudget })) }, overBudget ? 'Lanjutkan, tambah batas Rp2.000' : 'Lanjutkan dengan agen'));
      else T.push(h('div', { class: 'salin' }, h('p', { class: 'pudar' }, 'Kunci LLM belum diisi. Agenmu sendiri bisa melanjutkan lewat MCP dengan pesan ini:'), h('code', {}, `Lanjutkan video ${id} dengan alat panggung. Mulai dengan start("${id}") dan ikuti langkah berikutnya.`), h('a', { href: '#/pengaturan' }, 'Isi kunci LLM')));
    }
    return h('div', { class: 'kendali' }, T);
  }

  function noteEditor(key, label) {
    const S = drafts.get(key), a = h('textarea', { 'aria-label': label, placeholder: 'Apa yang salah, dan maunya bagaimana?', oninput: (e) => (S.content = e.target.value), onkeydown: (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) save(e); if (e.key === 'Escape') cancel(); } }); a.value = S.content;
    const cancel = () => { drafts.delete(key); openKey = null; drawRight(true); };
    const save = guarded(async () => { if (key.startsWith('ulang-')) await request(`${P}/reopen`, { no: +key.slice(6), content: S.content }); else await request(`${P}/notes`, { content: S.content, line: key === 'semua' ? '' : key, t: S.t }); drafts.delete(key); openKey = null; await load(); });
    const U = key.startsWith('ulang-') ? [] : D.stage === 'story' ? ['Kurang lucu', 'Kepanjangan', 'Bahasanya kaku', 'Tidak nyambung'] : ['Ekspresinya tidak cocok', 'Gerakannya aneh', 'Salah ucap', 'Musiknya mengganggu'], b = D.script.find((x) => x.line === key);
    return h('div', { class: 'tulis', 'data-tulis': key }, !isFull() && b && D.stage !== 'story' && h('p', { class: 'kecil' }, h('b', {}, `${clock(b.start ?? 0)} `), b.text ? `${b.name}: ${b.text}` : 'Bagian tanpa kata'),
      U.length > 0 && h('div', { class: 'usul' }, U.map((x) => h('button', { type: 'button', onclick: () => { a.value = S.content = S.content.trim() ? `${S.content.trim()} ${x}.` : `${x}. `; a.focus(); } }, x))), a, h('div', { class: 'baris-form' }, h('button', { class: 'tombol kuat', onclick: save }, 'Simpan'), h('button', { class: 'tautan', onclick: cancel }, 'Batal')));
  }
  function noteView(c) {
    const canAct = !!D.stage, k = `ulang-${c.no}`, from = { agen: 'Agen', pemilik: 'Kamu' };
    return [h('div', { class: `nota ${c.status}` }, h('p', {}, c.content), c.history.map((r) => h('p', {}, h('span', { class: 'siapa' }, `${from[r.from]}: `), r.content)),
      c.status === 'mentok' && h('p', {}, h('span', { class: 'siapa' }, 'Sudah dicoba tiga kali. '), 'Kemungkinan ini cacat mesin, bukan kesalahan arahan. Agen tidak akan mencobanya lagi.'),
      canAct && c.status === 'terbuka' && !c.history.length && h('button', { class: 'tautan', onclick: guarded(() => send('delete', { no: c.no })) }, 'Hapus'),
      canAct && c.status === 'dijawab' && openKey !== k && h('button', { class: 'tautan', onclick: () => writeAt(k) }, 'Belum beres')), openKey === k && noteEditor(k, 'Kenapa belum beres')];
  }
  function drawRight(force) {
    const T = JSON.stringify([D.script, D.notes, D.stage, D.versions, D.working, openKey]); if (!force && T === rightMark) return; rightMark = T;
    const scrolled = rightPane.querySelector('.gulung')?.scrollTop ?? 0, focused = document.activeElement?.closest?.('[data-tulis]')?.dataset.tulis, B = [], latest = D.versions.at(-1), changed = Object.fromEntries((latest?.changed ?? []).filter((u) => u.line).map((u) => [u.line, u])), removed = (latest?.changed ?? []).filter((u) => !u.line), compact = !isFull() && !!media && !!D.stage; // easy mode: when there is a video, only the lines under discussion
    const shown = D.notes.filter((c) => c.status !== 'selesai'), general = shown.filter((c) => !c.line || !D.script.some((b) => b.line === c.line)); let scene = -1;
    B.push(...general.map(noteView)); if (openKey === 'semua') B.push(noteEditor('semua', 'Catatan untuk seluruh video'));
    if (removed.length) B.push(h('p', { class: `pesan ${removed.some((u) => !u.requested) ? 'salah' : ''}` }, `${removed.length} baris dihapus sejak versi sebelumnya`));
    for (const b of D.script) {
      const N0 = shown.some((c) => c.line === b.line); if (compact && !N0 && openKey !== b.line && !changed[b.line]) continue;
      if (b.scene !== scene && !compact) { scene = b.scene; B.push(h('p', { class: 'adegan' }, h('b', {}, capitalize((b.place || '').split('@')[0].replaceAll('_', ' '))), b.intent && `. ${b.intent}`)); }
      const u = changed[b.line], N = shown.filter((c) => c.line === b.line);
      B.push(h('div', { class: 'ln' + (D.script.indexOf(b) === currentLine && media ? ' kini' : ''), style: b.character ? { '--c': colors[b.character] } : {} }, h('div', { class: 'kata' },
        h('button', { class: 'putar', disabled: b.start === null, onclick: () => seekLine(b), 'aria-label': b.start === null ? 'Belum ada suara' : `Putar dari ${clock(b.start)}` }, b.start === null ? '' : clock(b.start)),
        h('div', {}, h('p', {}, b.name && b.text && h('b', {}, `${b.name} `), b.text || h('i', { class: 'redup' }, 'Diam'), u && h('span', { class: `ubah ${u.requested ? '' : 'liar'}` }, u.requested ? 'Diubah' : 'Berubah tanpa diminta')), ((isFull() || !b.text) && b.actions.length) || (b.emotion && !compact) ? h('p', { class: 'gerak' }, capitalize([b.emotion, ...(isFull() || !b.text ? b.actions : [])].filter(Boolean).join(', '))) : null),
        D.stage && openKey !== b.line ? h('button', { class: 'tautan', onclick: () => writeAt(b.line, b.start) }, isFull() ? 'Catat' : 'Ubah') : h('span')), N.map(noteView), openKey === b.line && noteEditor(b.line, `Catatan untuk: ${b.text || 'diam'}`)));
    }
    if (!D.script.length) B.push(h('p', { class: 'muat' }, D.working ? 'Ceritanya muncul di sini begitu selesai ditulis.' : 'Belum ada cerita.'));
    if (compact && D.stage && !shown.length && !openKey) B.unshift(h('div', { class: 'petunjuk' }, h('h2', {}, 'Tonton dulu'), h('p', {}, 'Kalau ada yang aneh, tekan Ada yang salah di sini. Videonya berhenti dan kamu tinggal menulis maunya bagaimana.')));
    const g = h('div', { class: 'gulung' }, B), n = D.notes.filter((c) => c.status === 'terbuka').length, final = D.stage === 'draft';
    const decision = D.stage && (isFull() || !openKey) && h('div', { class: 'putus' }, h('p', {}, n ? `${n} catatan siap dikirim` : D.notes.some((c) => c.status === 'dijawab') ? 'Cek jawaban agen. Yang tidak kamu tandai dianggap beres.' : isFull() ? 'Klik Catat di baris yang perlu diubah.' : ''),
      openKey !== 'semua' && h('button', { class: 'tautan', onclick: () => writeAt('semua') }, isFull() ? 'Catatan umum' : 'Catatan untuk semuanya'),
      n ? h('button', { class: 'tombol kuat', onclick: guarded(async () => { if ([...drafts.values()].some((x) => x.content.trim())) throw new Error('Ada catatan yang belum disimpan'); await send('decide', { approve: false }); toast(D.llm ? 'Catatan dikirim. Agen mulai memperbaiki' : 'Catatan disimpan untuk agenmu'); }) }, 'Kirim, minta diperbaiki')
        : h('button', { class: 'tombol kuat', onclick: guarded(async () => { if ([...drafts.values()].some((x) => x.content.trim())) throw new Error('Ada catatan yang belum disimpan'); await send('decide', { approve: true }); toast(final ? 'Disetujui. Video final sedang dibuat' : 'Disetujui'); }) }, final ? 'Sudah pas, jadikan video' : 'Ceritanya pas, lanjut'));
    rightPane.replaceChildren(g, ...(decision ? [decision] : [])); g.scrollTop = scrolled; if (focused) { const a = rightPane.querySelector(`[data-tulis="${focused}"] textarea`); a?.focus({ preventScroll: true }); a?.setSelectionRange(a.value.length, a.value.length); }
    const P2 = new Set(shown.map((c) => c.line)); leftPane.querySelectorAll('.waktu button').forEach((e) => e.classList.toggle('ada', P2.has(e.dataset.line)));
  }
  const togglePlay = () => media && (media.paused ? media.play().catch((e) => toast(e.message, true)) : media.pause());
  const onKey = (e) => { if (e.target.closest('input,textarea,select,button,a') || e.ctrlKey || e.metaKey || e.altKey || !media) return; if (e.key === ' ') { e.preventDefault(); togglePlay(); } if (e.key.toLowerCase() === 'c' && D.stage) { e.preventDefault(); writeAt(lineAt(media.currentTime)?.line ?? 'semua', media.currentTime); } };
  addEventListener('keydown', onKey); cleanup = () => { removeEventListener('keydown', onKey); clearInterval(showReview.ticker); media?.pause(); };
  await load(); timer = setInterval(() => load().catch((e) => { if (!toastEl.className) toast(e.message, true); }), 2000);
}

// ---------------------------------------------------------------- settings
async function showSettings(again) {
  main.replaceChildren(h('p', { class: 'muat' }, 'Memeriksa PC…'));
  const g = turn, d = await request('/api/requirements' + (again ? '?again' : '')); if (g !== turn) return;
  const field = (name, title, description, secret, examples) => { const a = h('input', { type: secret ? 'password' : 'text', id: name, autocomplete: 'off', spellcheck: 'false', placeholder: secret ? (d.keys[name] ? 'Sudah terpasang. Isi untuk mengganti' : 'Tempel kuncinya') : examples }); if (!secret) a.value = d.keys[name] || '';
    const save = async (v) => { await request('/api/key', { name, value: v }); toast('Tersimpan'); await showSettings(); };
    return h('form', { style: { gap: '8px', marginTop: '20px' }, onsubmit: guarded(() => { if (secret && !a.value.trim()) throw new Error('Kuncinya masih kosong'); return save(a.value); }) }, h('label', { class: 'judul', for: name, style: { margin: '0' } }, title), h('p', { class: 'redup kecil' }, description), h('div', { class: 'baris-form', style: { flexWrap: 'nowrap' } }, a, h('button', { class: 'tombol' }, 'Simpan')), secret && d.keys[name] && h('div', {}, h('button', { type: 'button', class: 'tautan', onclick: guarded(() => save('')) }, 'Hapus kunci'))); };
  const K = d.programs.filter((p) => p.required && !p.has), programList = (L) => h('ul', { class: 'program' }, L.map((p) => h('li', {}, h('b', {}, p.name), h('div', {}, p.has ? h('span', { class: 'ada' }, 'Ada') : h('span', { class: p.required ? 'kurang' : 'redup' }, p.required ? 'Kurang' : 'Tidak ada, opsional'), h('p', { class: 'redup kecil' }, p.has ? p.info : p.how)))));
  const draw = () => main.replaceChildren(h('div', { class: 'lebar sempit' }, h('h1', {}, 'Pengaturan'),
    h('section', {}, h('h2', {}, d.keys.LLM_API_KEY ? 'Agen siap bekerja' : 'Isi satu kunci ini dulu'), field('LLM_API_KEY', 'Kunci LLM', 'Agen memakainya untuk menulis cerita. Bawaannya Kenari. Kunci disimpan di PC ini saja dan tidak pernah ditampilkan lagi.', true),
      isFull() && [field('LLM_BASE_URL', 'Alamat LLM', 'Kosongkan untuk Kenari. Penyedia lain berformat OpenAI juga bisa.', false, 'https://kenari.id/v1'), field('LLM_MODEL', 'Model', 'Kosongkan untuk Muse Ember 1.1.', false, d.keys.default_model), field('ELEVENLABS_API_KEY', 'Kunci ElevenLabs', 'Hanya bila ingin suara awan. Paket gratisnya tidak boleh dipakai komersial.', true)]),
    h('section', {}, h('h2', {}, K.length ? `${K.length} program belum terpasang` : 'Semua program sudah terpasang'), isFull() && h('p', { class: 'redup kecil' }, d.machine), programList(isFull() ? d.programs : K), h('button', { class: 'tombol', onclick: guarded(() => showSettings(true)) }, 'Periksa lagi')),
    isFull() && h('section', {}, h('h2', {}, 'Musikmu sendiri'), h('p', {}, 'Taruh berkas MP3, WAV, OGG, FLAC, atau M4A di folder ', h('code', {}, 'music/'), '. Lagunya langsung muncul di pilihan musik. Pastikan kamu boleh memakainya untuk video yang tayang.')),
    !isFull() && h('p', { class: 'redup' }, 'Model lain, suara ElevenLabs, dan musik sendiri ada di Mode lengkap.')));
  refreshMode = draw; draw();
}

// ---------------------------------------------------------------- routing
/** Pages from other files: [pattern of the address, function that gets the matches]. */
const PAGES = [[/^\/v\/([a-z0-9_-]+)$/, showReview], [/^\/pengaturan$/, () => showSettings()]];
async function route() {
  clearInterval(timer); cleanup(); cleanup = () => {}; turn++; const j = location.hash.slice(1) || '/', page = PAGES.find(([p]) => p.test(j));
  refreshMode = () => route(); document.title = 'panggung'; document.querySelectorAll('dialog').forEach((x) => x.close()); document.querySelectorAll('.atas a:not(.papan-nama)').forEach((a) => { const to = a.hash.slice(1); a.toggleAttribute('aria-current', to === '/' ? j === '/' || j.startsWith('/v/') : j.startsWith(to)); });
  try { await (page ? page[1](...j.match(page[0]).slice(1)) : showHome()); } catch (e) { main.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, 'Tidak bisa dibuka'), h('p', { class: 'pesan salah', style: { marginTop: '18px' } }, e.message), h('p', { style: { marginTop: '18px' } }, h('a', { href: '#/' }, 'Kembali ke daftar video')))); }
}
addEventListener('hashchange', () => { route(); main.focus({ preventScroll: true }); scrollTo(0, 0); });
