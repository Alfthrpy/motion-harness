'use strict';
const main = document.getElementById('isi'), toastEl = document.getElementById('kabar');
let timer = 0, cleanup = () => {}, turn = 0, refreshMode = () => route();
const COLORS = ['#14614b', '#8d3563', '#2a62a0', '#7a5200', '#6a4bb0', '#a3431c']; // one per speaking character, all readable as text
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
/** A short message at the bottom. `undo` adds a button that takes the action back. */
function toast(t, isError, undo) {
  const close = () => (toastEl.className = '');
  toastEl.replaceChildren(h('span', {}, t), ...(undo ? [h('button', { onclick: (e) => { close(); guarded(undo)(e); } }, 'Batalkan')] : [])); toastEl.className = 'ada' + (isError ? ' galat' : '');
  clearTimeout(toast.t); toast.t = setTimeout(close, isError || undo ? 7000 : 3500);
}
async function request(j, data) {
  let r;
  try { r = await fetch(j, data === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Stage': '1' }, body: JSON.stringify(data) }); } catch { throw new Error('Aplikasi tidak menjawab. Periksa apakah stage app masih berjalan'); }
  const d = await r.json(); if (!r.ok) throw new Error(d.error || 'Gagal'); return d;
}
const guarded = (f) => async (e) => { const t = e?.currentTarget; if (e?.preventDefault) e.preventDefault(); if (t?.tagName === 'BUTTON') t.disabled = true; try { await f(e); } catch (x) { toast(x.message, true); } finally { if (t?.isConnected && t.tagName === 'BUTTON') t.disabled = false; } };
const clock = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const rupiah = (n) => `Rp${Math.round(n).toLocaleString('id-ID')}`;
const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// ---------------------------------------------------------------- parts every page uses
/** Replaces the content; like h(), it skips false and null. */
const fillWith = (e, ...children) => e.replaceChildren(...children.flat(9).filter((x) => x !== null && x !== undefined && x !== false));
/** A small window that asks one thing. `onYes` may throw; the window then stays open. */
function askFirst(title, content, yes, onYes) {
  const d = h('dialog', { class: 'ringkas', 'aria-label': title, onclose: () => d.remove() }, h('h2', {}, title), content,
    h('form', { class: 'baris-form', onsubmit: guarded(async () => { await onYes(); d.close(); }) }, h('button', { class: 'tombol utama' }, yes), h('button', { type: 'button', class: 'tautan', onclick: () => d.close() }, 'Batal')));
  document.body.append(d); d.showModal(); return d;
}
/** Redraw part of the page without taking the keyboard away from where it was. The focus is read first: building the new content may already move an open form. */
function redraw(root, make) {
  const a = document.activeElement, inside = root.contains(a), key = inside && a.dataset.f, range = inside && 'selectionStart' in a && a.tagName !== 'SELECT' ? [a.selectionStart, a.selectionEnd] : null;
  const L = typeof make === 'function' ? make() : make; root.hidden = !L; root.replaceChildren(...(L || []).flat(9).filter(Boolean));
  if (!inside) return;
  const b = root.contains(a) && a !== document.body ? a : key && root.querySelector(`[data-f="${CSS.escape(key)}"]`); b?.focus({ preventScroll: true }); if (b === a && range && range[0] !== null) try { a.setSelectionRange(...range); } catch { /* not a text field */ }
}
/** The looks as pictures to choose from. `styles` comes from /api/styles. */
const styleChoice = (styles, current, onChoose) => h('fieldset', { class: 'penuh gaya' }, h('legend', {}, 'Gaya gambar'), styles.map((x) => h('label', {}, h('input', { type: 'radio', name: 'style', value: x.id, checked: x.id === current, onchange: () => onChoose?.(x.id) }), h('img', { src: x.picture, alt: '' }), x.name)));

// ---------------------------------------------------------------- home: create a video and the video list
const EXAMPLES = ['Satpam takut pada kucing yang ternyata pemilik gedung', 'Anak kos pura-pura sakit supaya tidak ditagih uang sewa', 'Nenek memarahi robot penyapu karena kerjanya kurang bersih'];
const homeDraft = { text: '', hasScript: false }; // survives a trip to another page
async function showHome() {
  const g = turn, [d, M, Y, W] = await Promise.all([request('/api/video'), request('/api/music'), request('/api/styles'), request('/api/worlds/now')]); if (g !== turn) return;
  const S = homeDraft;
  const select = (id, title, L, current) => h('div', {}, h('label', { for: id }, title), h('select', { id, name: id }, L.map(([v, n]) => h('option', { value: String(v), selected: v === current }, n))));
  const text = h('textarea', { id: 'isiVideo', name: 'content', required: true, maxlength: '8000', oninput: () => { S.text = text.value; grow(); } }), title = h('label', { for: 'isiVideo' }), kind = h('input', { type: 'hidden', name: 'kind', value: 'idea' }); text.value = S.text;
  const grow = () => { text.style.height = 'auto'; text.style.height = `${Math.min(text.scrollHeight + 4, 340)}px`; example.hidden = S.hasScript || !!(text.value.trim() && !EXAMPLES.includes(text.value)); example.textContent = text.value ? 'Contoh lain' : 'Beri contoh'; };
  const toggle = h('button', { type: 'button', class: 'tautan', onclick: () => { S.hasScript = !S.hasScript; refresh(); text.focus(); } });
  const example = h('button', { type: 'button', class: 'tautan', onclick: () => { S.text = text.value = EXAMPLES[(EXAMPLES.indexOf(text.value) + 1) % EXAMPLES.length]; grow(); } });
  const options = h('div', { class: 'pilihan' });
  const refresh = () => {
    kind.value = S.hasScript ? 'script' : 'idea'; title.textContent = S.hasScript ? 'Tempel naskahnya' : 'Mau cerita apa?'; toggle.textContent = S.hasScript ? 'Mulai dari ide saja' : 'Aku sudah punya naskah';
    text.placeholder = S.hasScript ? 'DIMAS: Siapa yang ganti password WiFi?\nAYU: Saya. Hutangmu di kantin belum lunas.' : 'Satu kalimat cukup'; text.rows = S.hasScript ? 6 : 2; grow();
    if (!isFull()) options.replaceChildren();
    else if (!options.firstChild) options.replaceChildren(
      h('div', { class: 'penuh' }, h('label', { for: 'judul' }, 'Judul'), h('input', { type: 'text', id: 'judul', name: 'title', maxlength: '80', placeholder: 'Boleh kosong' })),
      select('duration', 'Panjang', [[20, 'Sekitar 20 detik'], [30, 'Sekitar 30 detik'], [45, 'Sekitar 45 detik'], [60, 'Sekitar 60 detik']], 30),
      select('music', 'Musik', [['', 'Agen yang pilih'], ...M.mood.map((x) => [x.id, x.name]), ['none', 'Tanpa musik'], ...M.own.map((x) => [x.id, x.name])], ''),
      select('mode', 'Kamu mengecek', [['brief', 'Cerita dan draf'], ['full', 'Cerita, papan, dan draf'], ['free', 'Tidak usah, langsung jadi']], 'brief'),
      select('eyes', 'Yang melihat gambarnya', EYES.map(([v, n]) => [v, n]), d.eyes),
      select('voice', 'Suara', [['dalang', 'dalang, gratis'], ['kenari', 'Kenari (Gemini/ElevenLabs), berbayar'], ['elevenlabs', 'ElevenLabs langsung, berbayar']], 'dalang'),
      styleChoice(Y.styles, Y.default));
  };
  const submit = h('button', { class: 'tombol utama', type: 'submit' }, d.llm ? 'Buat videonya' : 'Simpan dulu');
  const bubble = h('form', { class: 'balon ke-kanan', onsubmit: async (e) => { e.preventDefault(); submit.disabled = true; try { const r = await request('/api/video', Object.fromEntries(new FormData(e.target))); S.text = ''; S.hasScript = false; location.hash = `#/v/${r.id}`; } catch (x) { toast(x.message, true); submit.disabled = false; } } },
    kind, h('h1', { class: 'tanya' }, title), text, h('p', { class: 'dunia-kini kecil redup' }, W.world ? ['Di dunia ', h('a', { href: `#/dunia/${W.world.id}` }, W.world.title), h('a', { class: 'tautan', href: '#/dunia' }, 'Ganti')] : W.any ? ['Memakai tokoh contoh', h('a', { class: 'tautan', href: '#/dunia' }, 'Pakai duniamu')] : ['Memakai tokoh contoh, sama seperti pengguna lain', h('a', { class: 'tautan', href: '#/dunia/baru' }, 'Buat duniamu sendiri')]), options, h('div', { class: 'baris-form' }, submit, example, toggle),
    !d.llm && h('p', { class: 'kecil' }, 'Kunci LLM belum diisi, jadi belum ada yang menulis ceritanya. ', h('a', { href: '#/pengaturan' }, 'Isi kuncinya')));
  const shelf = h('section', { class: 'lebar', 'aria-label': 'Videomu' });
  main.replaceChildren(h('section', { class: 'ajak' }, bubble, h('picture', {}, h('img', { src: '/gambar/cover-small.jpg', alt: '' }))), shelf);
  refreshMode = refresh; refresh();
  let previous = '';
  const card = (v) => h('li', {}, h('a', { class: `kartu ${v.status}`, href: `#/v/${v.id}`, 'data-f': v.id },
    h('div', { class: `gambar${v.poster ? '' : ' tanpa'}` }, v.poster ? h('img', { src: `/berkas/${v.id}/poster.jpg?${Math.round(v.modified)}`, alt: '', loading: 'lazy' }) : h('span', {}, v.status === 'bekerja' ? 'Gambarnya menyusul' : 'Ceritanya siap dibaca'), v.status === 'menunggu' ? h('b', { class: 'stiker' }, 'Giliranmu') : v.status === 'bekerja' ? h('b', { class: 'stiker diam' }, 'Dikerjakan') : null), h('h3', {}, v.title), h('p', { class: 'kecil' }, v.words)));
  const update = async (D) => {
    const s = JSON.stringify(D); if (s === previous || g !== turn) return; previous = s; const early = D.video.filter((v) => !v.poster && v.status === 'berhenti'), n = D.video.filter((v) => v.status === 'menunggu').length;
    redraw(shelf, D.video.length ? [h('div', { class: 'judul-baris' }, h('h2', {}, 'Videomu'), n > 0 && h('p', { class: 'redup' }, `${n} menunggu kamu`)), early.length < D.video.length && h('ul', { class: 'kisi' }, D.video.filter((v) => !early.includes(v)).map(card)),
      early.length > 0 && [early.length < D.video.length && h('h2', {}, 'Belum digambar'), h('ul', { class: 'daftar' }, early.map((v) => h('li', {}, h('a', { href: `#/v/${v.id}`, 'data-f': v.id }, v.title, v.words !== 'Belum selesai' && h('span', {}, v.words)))))]]
      : [h('div', { class: 'petunjuk' }, h('h2', {}, 'Belum ada video'), h('p', { class: 'redup' }, 'Tulis idenya di atas. Ceritanya ditulis dulu dan kamu baca sebelum digambar, jadi tidak ada yang jadi tanpa persetujuanmu.'))]);
  };
  await update(d); timer = setInterval(() => request('/api/video').then(update).catch(() => {}), 4000);
  if (matchMedia('(min-width:821px)').matches) text.focus({ preventScroll: true });
}

// ---------------------------------------------------------------- who looks at the pictures
const EYES = [['none', 'Tidak ada', 'Agen hanya mengandalkan pemeriksa otomatis. Paling cepat.'], ['model', 'Model AI', 'Agen melihat hasilnya lewat model yang bisa membaca gambar, lalu memperbaiki sendiri. Memakai saldo, dan gambarnya dikirim ke penyedia modelmu.'], ['owner', 'Aku sendiri', 'Sebelum videonya digambar penuh, agen menunjukkan papan cerita dan bertanya hal yang ia ragukan.']];
const eyeChoices = (current, onPick) => h('ul', { class: 'mata' }, EYES.map(([v, name, about]) => h('li', {}, h('label', {}, h('input', { type: 'radio', name: 'eyes', value: v, checked: v === current, onchange: () => onPick(v) }), h('span', {}, h('b', {}, name), h('span', { class: 'redup kecil' }, about))))));
function chooseEyes(id, current, onDone) {
  let chosen = current; const apply = h('button', { class: 'tombol utama', disabled: true, onclick: guarded(async () => { await request(`/api/video/${id}/eyes`, { eyes: chosen }); dialog.close(); toast('Berlaku mulai langkah agen berikutnya'); await onDone(); }) }, 'Pakai pilihan ini');
  const dialog = h('dialog', { 'aria-label': 'Siapa yang melihat gambarnya', onclose: () => dialog.remove() }, h('h2', {}, 'Siapa yang melihat gambarnya?'), h('p', { class: 'redup' }, 'Agen menulis gambarnya tanpa melihat hasilnya. Pilih siapa yang memeriksanya.'), eyeChoices(current, (v) => { chosen = v; apply.disabled = v === current; }), h('div', { class: 'baris-form' }, apply, h('button', { class: 'tautan', onclick: () => dialog.close() }, 'Batal')));
  document.body.append(dialog); dialog.showModal();
}

// ---------------------------------------------------------------- choosing music
async function chooseMusic(id, current, onDone) {
  const M = await request('/api/music'), a = new Audio(); let chosen = '', playing = null;
  const stop = () => { a.pause(); if (playing) { playing.textContent = 'Dengar'; playing.setAttribute('aria-pressed', 'false'); } playing = null; }; a.onended = stop;
  const apply = h('button', { class: 'tombol utama', disabled: true, onclick: guarded(async (e) => { const b = e.currentTarget; stop(); b.textContent = 'Memasang…'; try { await request(`/api/video/${id}/music`, { song: chosen }); } finally { b.textContent = 'Pakai musik ini'; } dialog.close(); toast('Musik diganti'); await onDone(); }) }, 'Pakai musik ini');
  const row = (v, name, description, previewId) => h('li', {}, h('label', {}, h('input', { type: 'radio', name: 'song', value: v, onchange: () => { chosen = v; apply.disabled = false; } }), h('span', {}, h('b', {}, name), h('span', { class: 'redup kecil' }, description))), previewId && h('button', { class: 'tombol kecil', 'aria-pressed': 'false', 'aria-label': `Dengar ${name}`, onclick: (e) => { const t = e.currentTarget, same = playing === t; stop(); if (same) return; playing = t; t.textContent = 'Berhenti'; t.setAttribute('aria-pressed', 'true'); a.src = `/cuplikan/${previewId}`; a.play().catch((x) => { if (x.name !== 'AbortError') { toast(x.message, true); stop(); } }); } }, 'Dengar'));
  const L = [...M.mood.flatMap((s) => s.songs.map((l) => row(l.id, l.name, `${s.name}. ${capitalize(l.feeling)}`, l.id))), ...M.own.map((l) => row(l.id, l.name, 'Musik milikmu', l.id)), row('none', 'Tanpa musik', 'Hanya suara orang dan ruangan')];
  const dialog = h('dialog', { 'aria-label': 'Pilih musik', onclose: () => { stop(); dialog.remove(); } }, h('h2', {}, 'Pilih musik'), h('p', { class: 'redup' }, `Sekarang: ${current || 'belum ada'}. Menggantinya tidak memakai agen, jadi tidak ada biaya.`), h('ul', {}, L), h('div', { class: 'baris-form' }, apply, h('button', { class: 'tautan', onclick: () => dialog.close() }, 'Batal')));
  document.body.append(dialog); dialog.showModal();
}

// ---------------------------------------------------------------- review
const noteDrafts = new Map(); // notes being written, per video: kept while moving between pages
async function showReview(id) {
  const P = `/api/video/${id}`, drafts = noteDrafts.get(id) ?? new Map(); noteDrafts.set(id, drafts);
  let D, openKey = null, source = '', version = 0, leftMark = '', rightMark = '', media = null, currentLine = -1, colors = {};
  const headPane = h('section', { class: 'kepala', 'aria-label': 'Tentang video ini' }), leftPane = h('section', { class: 'layar', 'aria-label': 'Video' }), rightPane = h('section', { class: 'sisi', 'aria-label': 'Naskah dan catatan' }), root = h('div', {}, h('div', { class: 'tinjau' }, headPane, leftPane, rightPane));
  main.replaceChildren(h('p', { class: 'muat' }, 'Membuka video…')); refreshMode = () => { leftMark = rightMark = ''; if (D) draw(); };
  const load = async () => { D = await request(P); colors = {}; [...new Set(D.script.map((b) => b.character).filter(Boolean))].forEach((n, i) => (colors[n] = COLORS[i % COLORS.length])); document.title = `${D.stage ? 'Giliranmu: ' : ''}${D.title} · panggung`; draw(); };
  const send = (what, data) => request(`${P}/${what}`, data).then(load);
  const activeLines = () => D.script.filter((b) => b.start !== null);
  const lineAt = (t) => { const L = activeLines(); return L.find((b) => t < b.end) ?? L.at(-1); };
  const seekLine = (b, play = true) => { if (!media || b.start === null) return; media.currentTime = b.start + 0.02; if (play) media.play().catch(() => {}); };
  const writeAt = (key, t) => { media?.pause(); openKey = key; if (!drafts.has(key)) drafts.set(key, { content: '', t }); drawRight(true); const a = rightPane.querySelector(`[data-tulis="${key}"] textarea`); a?.focus({ preventScroll: true }); a?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); };
  /** A decision must not leave a half-written note behind: show it instead. */
  const checkDrafts = () => { const k = [...drafts].find(([, x]) => x.content.trim())?.[0]; if (k === undefined) return; writeAt(k); throw new Error('Catatan ini belum disimpan. Simpan atau batalkan dulu'); };

  function draw() {
    const board = D.stage === 'board', video = D.has['draft.mp4'] || D.has['final.mp4'], alone = !D.working && !board && !video && !D.stage; // nothing to show next to the script
    root.className = `${!video && !board ? 'cerita' : ''} ${alone ? 'sendiri' : ''} ${isFull() ? 'lengkap' : 'mudah'} ${D.working ? 'sibuk' : ''}`; drawLeft(board); drawRight();
  }

  function drawLeft(board) {
    const V = D.versions.filter((v) => v.stage === 'draft'), working = !!D.working;
    const T = JSON.stringify([D.title, D.status, D.order, D.has, D.working, D.error, D.stage, D.versions.length, D.llm, version, D.mode, D.music, D.style]);
    if (T === leftMark) { if (working) drawProgress(); return; }
    leftMark = T; const savedTime = media?.currentTime ?? 0, sourceBefore = source; media = null; clearInterval(showReview.ticker);
    const U = [...D.order, { id: 'final', name: 'Jadi', status: D.status === 'jadi' ? 'setuju' : '' }].map((u) => working && u.status === 'menunggu' ? { ...u, status: '' } : u), STATUS_WORDS = { setuju: 'selesai', menunggu: 'giliranmu', perbaiki: 'diperbaiki' };
    const head = [D.series ? h('a', { class: 'kembali', href: `#/seri/${D.series.id}` }, `${D.series.title}, episode ${D.series.no}`) : h('a', { class: 'kembali', href: '#/' }, 'Semua video'), h('h1', {}, D.title), D.order.length > 0 && h('ol', { class: 'tahap', 'aria-label': 'Tahap' }, U.map((u) => h('li', { 'data-s': u.status }, h('span', {}, u.name, STATUS_WORDS[u.status] && h('span', { class: u.status === 'setuju' ? 'baca' : '' }, `, ${STATUS_WORDS[u.status]}`)))))];
    const parts = [];
    const videoFile = D.status === 'jadi' || (D.has['final.mp4'] && !D.stage && !D.has['draft.mp4']) ? 'final.mp4' : D.has['draft.mp4'] ? 'draft.mp4' : '';
    if (!working && board) {
      const { n, frames } = D.versions.at(-1), g = h('img', { alt: 'Papan cerita' }), a = h('audio', { src: `/berkas/${id}/audio.wav?${D.has['audio.wav']}`, preload: 'auto' });
      media = a; source = a.src; parts.push(h('div', { class: 'tonton' }, g, a)); let shown = -1;
      a.showFrame = (line, t) => { const near = frames ? frames.reduce((best, x, k) => (x.t <= t + 0.05 ? k : best), 0) : line; if (near !== shown) { shown = near; g.src = `/berkas/${id}/versions/${n}-board/${near}.jpg`; } }; a.showFrame(0, 0);
    } else if (!working && videoFile) {
      const old = version && V.find((v) => v.n === version), src = old ? `/berkas/${id}/versions/${old.n}.mp4` : `/berkas/${id}/${videoFile}?${D.has[videoFile]}`;
      media = h('video', { src, poster: old ? undefined : `/berkas/${id}/poster.jpg`, playsinline: true, preload: 'auto', onclick: () => togglePlay() }); source = src; if (sourceBefore) media.currentTime = savedTime; parts.push(h('div', { class: 'tonton' }, media));
    }
    if (media) {
      const L = activeLines(), total = L.length ? L.at(-1).end + 0.3 : 1, needle = h('i', { class: 'jarum' }), clockEl = h('span', { class: 'jam' }), play = h('button', { class: 'tombol', onclick: () => togglePlay() }, 'Putar');
      const timeline = h('div', { class: 'waktu', role: 'group', 'aria-label': 'Garis waktu', hidden: !!version }, L.map((b) => h('button', { 'data-line': b.line, title: `${b.name || 'Diam'}: ${b.text || b.actions.join(', ')}`, 'aria-label': `${clock(b.start)} ${b.name || 'diam'}`, style: { left: `${(b.start / total) * 100}%`, width: `${((b.end - b.start) / total) * 100}%`, ...(b.character ? { '--c': colors[b.character] } : {}) }, onclick: () => seekLine(b) })), needle);
      const m = media; showReview.ticker = setInterval(() => {
        const t = m.currentTime, b = lineAt(t), i = D.script.indexOf(b); needle.style.left = `${Math.min(99.5, (t / total) * 100)}%`; clockEl.textContent = `${clock(t)} / ${clock(m.duration || total)}`; play.textContent = m.paused ? 'Putar' : 'Jeda';
        if (i !== currentLine) { rightPane.querySelector('.ln.kini')?.classList.remove('kini'); currentLine = i; const e = rightPane.querySelector(`[data-baris="${b?.line}"]`); e?.classList.add('kini'); if (!m.paused && e && !rightPane.contains(document.activeElement) && matchMedia('(min-width:821px)').matches) e.scrollIntoView({ block: 'nearest' }); } m.showFrame?.(Math.max(0, i), t); }, 90);
      parts.push(timeline, h('div', { class: 'kendali' }, play, clockEl, m.requestFullscreen && !m.showFrame ? h('button', { class: 'tautan', onclick: guarded(() => m.requestFullscreen()) }, 'Layar penuh') : h('span')));
    }
    if (working) { parts.push(h('img', { class: 'lukis', src: '/gambar/working.jpg', alt: '' })); head.push(progressBox()); }
    else if (D.stage && !media) parts.push(h('div', { class: 'balon ke-bawah' }, h('p', {}, D.owns_script ? 'Naskahmu dipakai kata demi kata. Cek tempat dan emosinya.' : 'Baca dulu ceritanya. Ketuk Ubah di kalimat yang belum pas.'), h('p', { class: 'kecil redup' }, `Biaya sejauh ini ${rupiah(D.cost)}`)), h('img', { class: 'lukis', src: '/gambar/cover-small.jpg', alt: '' }));
    else if (!D.stage) head.push(nextActions());
    if (!working && D.style?.id) head.push(h('div', { class: 'sunting' },
      !version && (D.has['draft.mp4'] > 0 || board) && h('span', {}, h('span', { class: 'nilai' }, `Musik: ${D.music || 'belum ada'}`), h('button', { class: 'tautan kecil', onclick: guarded(() => chooseMusic(id, D.music, again)) }, 'Ganti musik')),
      !version && h('span', {}, h('span', { class: 'nilai' }, `Gaya: ${D.style.name}`), h('button', { class: 'tautan kecil', onclick: guarded(() => chooseStyle(id, D.style.name, again)) }, 'Ganti gaya')), !version && isFull() && h('span', {}, h('span', { class: 'nilai' }, `Yang melihat: ${EYES.find(([v]) => v === D.eyes)[1].toLowerCase()}`), h('button', { class: 'tautan kecil', onclick: () => chooseEyes(id, D.eyes, again) }, 'Ganti mata')), isFull() && V.length > 1 && media && h('button', { class: 'tautan kecil', 'aria-pressed': version ? 'true' : 'false', onclick: () => { version = version ? 0 : V.at(-2).n; draw(); } }, version ? 'Kembali ke versi baru' : 'Lihat versi lama')));
    fillWith(headPane, head); fillWith(leftPane, parts); if (working) drawProgress();
  }
  const again = async () => { leftMark = ''; await load(); };
  const JOBS = { final: 'Membuat video final', style: 'Menggambar ulang dengan gaya baru' }; // jobs without an agent; the rest reports its own activity
  const progressBox = () => h('div', { class: 'balon ke-kiri' }, h('h2', { id: 'kSebut' }), h('div', { class: 'batang', id: 'kBatang' }, h('i')), h('p', { class: 'redup kecil', id: 'kBiaya' }), h('ul', { class: 'jejak', id: 'kJejak' }),
    h('p', { class: 'kecil' }, JOBS[D.working] ? 'Boleh ditinggal. Ini jalan terus, dan hasilnya muncul di halaman ini.' : 'Boleh ditinggal. Kalau perlu kamu cek, videonya bertanda Giliranmu di halaman Video.'),
    h('div', {}, h('button', { class: 'tombol', onclick: guarded(async () => { await send('agent', { action: 'stop' }); toast('Dihentikan. Yang sudah selesai tetap tersimpan'); }) }, 'Hentikan')));
  function drawProgress() {
    const $ = (x) => headPane.querySelector(x); if (!$('#kSebut')) return;
    $('#kSebut').textContent = JOBS[D.working] ?? (D.activity || 'Agen mulai bekerja'); const m = D.progress; $('#kBatang').className = 'batang' + (m === null ? ' cari' : ''); $('#kBatang i').style.width = m === null ? '' : `${m * 100}%`;
    const remaining = D.remaining === null ? '' : D.remaining < 60 ? 'kurang dari semenit lagi' : `sekitar ${Math.ceil(D.remaining / 60)} menit lagi`, cost = `Biaya ${rupiah(D.cost)} dari batas ${rupiah(D.limit)}`;
    $('#kBiaya').textContent = [JOBS[D.working] ? (m === null ? 'Menyiapkan' : `${Math.round(m * 100)}% gambar selesai`) : cost, remaining].filter(Boolean).join(', ');
    const L = JOBS[D.working] || !isFull() ? [] : D.steps.filter((x) => x.activity).map((x) => x.activity).filter((x, i, a) => x !== a[i - 1]).slice(-6); $('#kJejak').replaceChildren(...L.map((x) => h('li', {}, x)));
  }
  function nextActions() {
    const overBudget = D.cost >= D.limit, T = [];
    if (D.status === 'jadi') return D.has['final.mp4'] > 0 && h('div', { class: 'kendali' }, h('a', { class: 'tombol utama', href: `/berkas/${id}/final.mp4?unduh`, download: '' }, 'Unduh MP4'));
    if (D.error) T.push(h('p', { class: 'pesan salah' }, capitalize(D.error)));
    const approved = D.words.startsWith('Draf disetujui'), canReview = !approved && D.has['draft.mp4'] && !D.notes.some((c) => c.status === 'terbuka'), continues = h('button', { class: `tombol ${canReview ? '' : 'utama'}`, onclick: guarded(() => send('agent', { action: 'start', raise_limit: overBudget })) }, overBudget ? 'Lanjutkan, tambah batas Rp2.000' : 'Lanjutkan dengan agen');
    if (approved) T.push(h('button', { class: 'tombol utama', onclick: guarded(() => send('agent', { action: 'final' })) }, 'Buat video final'));
    else {
      if (canReview) T.push(h('button', { class: 'tombol utama', onclick: guarded(() => send('agent', { action: 'review' })) }, 'Tinjau draf ini'));
      if (D.llm) T.push(continues);
      else T.push(h('div', { class: 'salin' }, h('p', { class: 'redup' }, 'Kunci LLM belum diisi. Agenmu sendiri bisa melanjutkan lewat MCP dengan pesan ini:'), h('code', {}, `Lanjutkan video ${id} dengan alat panggung. Mulai dengan start("${id}") dan ikuti langkah berikutnya.`), h('a', { href: '#/pengaturan' }, 'Isi kunci LLM')));
    }
    return h('div', { class: 'kendali' }, T);
  }

  function noteEditor(key, label) {
    const S = drafts.get(key), a = h('textarea', { 'aria-label': label, placeholder: 'Apa yang salah, dan maunya bagaimana?', oninput: (e) => (S.content = e.target.value), onkeydown: (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) save(e); if (e.key === 'Escape') { if (S.content.trim()) openKey = null, drawRight(true); else cancel(); } } }); a.value = S.content;
    const cancel = () => { drafts.delete(key); openKey = null; drawRight(true); };
    const save = guarded(async () => { if (key.startsWith('ulang-')) await request(`${P}/reopen`, { no: +key.slice(6), content: S.content }); else await request(`${P}/notes`, { content: S.content, line: key === 'semua' ? '' : key, t: S.t }); drafts.delete(key); openKey = null; await load(); });
    const U = key.startsWith('ulang-') ? [] : D.stage === 'story' ? ['Kurang lucu', 'Kepanjangan', 'Bahasanya kaku', 'Tidak nyambung'] : D.stage === 'board' ? ['Terpotong', 'Ketutupan', 'Bentuknya salah', 'Terlalu kecil'] : ['Ekspresinya tidak cocok', 'Gerakannya aneh', 'Salah ucap', 'Musiknya mengganggu'];
    return h('div', { class: 'tulis', 'data-tulis': key }, 
      U.length > 0 && h('div', { class: 'usul' }, U.map((x) => h('button', { type: 'button', onclick: () => { a.value = S.content = S.content.trim() ? `${S.content.trim()} ${x}.` : `${x}. `; a.focus(); } }, x))), a, h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', onclick: save }, 'Simpan'), h('button', { class: 'tautan', onclick: cancel }, 'Batal')));
  }
  function noteView(c) {
    const canAct = !!D.stage, k = `ulang-${c.no}`, from = { agen: 'Agen', pemilik: 'Kamu' };
    return [h('div', { class: `nota ${c.status}` }, h('p', {}, c.content), c.history.map((r) => h('p', {}, h('span', { class: 'siapa' }, `${from[r.from]}: `), r.content)),
      c.status === 'mentok' && h('p', {}, h('span', { class: 'siapa' }, 'Sudah dicoba tiga kali. '), 'Kemungkinan ini cacat mesin, bukan kesalahan arahan. Agen tidak akan mencobanya lagi.'),
      canAct && c.status === 'terbuka' && !c.history.length && h('button', { class: 'tautan', onclick: guarded(async () => { await send('delete', { no: c.no }); toast('Catatan dihapus', false, () => send('notes', { content: c.content, line: c.line, t: c.t })); }) }, 'Hapus'),
      canAct && c.status === 'dijawab' && openKey !== k && h('button', { class: 'tautan', onclick: () => writeAt(k) }, 'Belum beres')), openKey === k && noteEditor(k, 'Kenapa belum beres')];
  }
  function drawRight(force) {
    const T = JSON.stringify([D.script, D.notes, D.stage, D.versions, D.working, D.status, version, openKey]); if (!force && T === rightMark) return; rightMark = T;
    const scrolled = rightPane.querySelector('.gulung')?.scrollTop ?? 0, focused = document.activeElement?.closest?.('[data-tulis]')?.dataset.tulis, B = [], latest = D.status === 'jadi' ? null : D.versions.at(-1), changed = Object.fromEntries((latest?.changed ?? []).filter((u) => u.line).map((u) => [u.line, u])), removed = (latest?.changed ?? []).filter((u) => !u.line), compact = !isFull() && !!media && !!D.stage; // easy mode: when there is a video, only the lines under discussion
    const shown = D.notes.filter((c) => c.status !== 'selesai'), general = shown.filter((c) => !c.line || !D.script.some((b) => b.line === c.line)); let scene = -1;
    const asked = D.stage ? latest?.ask ?? [] : [], question = (q) => h('div', { class: 'nota tanya-agen' }, h('p', {}, h('span', { class: 'siapa' }, 'Agen bertanya: '), q.question));
    B.push(...asked.filter((q) => !D.script.some((b) => b.line === q.line)).map(question), ...general.map(noteView)); if (openKey === 'semua') B.push(noteEditor('semua', 'Catatan untuk seluruh video'));
    if (removed.length) B.push(h('p', { class: `pesan ${removed.some((u) => !u.requested) ? 'salah' : ''}` }, `${removed.length} baris dihapus sejak versi sebelumnya`));
    if (compact && Object.keys(changed).length) B.push(h('p', { class: 'redup kecil' }, 'Yang berubah sejak draf sebelumnya:'));
    for (const b of D.script) {
      const Q = asked.filter((q) => q.line === b.line), N0 = Q.length || shown.some((c) => c.line === b.line); if (compact && !N0 && openKey !== b.line && !changed[b.line]) continue;
      if (b.scene !== scene && !compact) { scene = b.scene; B.push(h('p', { class: 'adegan' }, h('b', {}, capitalize((b.place || '').split('@')[0].replaceAll('_', ' '))), b.intent && `. ${b.intent}`)); }
      const u = changed[b.line], N = shown.filter((c) => c.line === b.line);
      B.push(h('div', { 'data-baris': b.line, class: 'ln' + (D.script.indexOf(b) === currentLine && media ? ' kini' : ''), style: b.character ? { '--c': colors[b.character] } : {} }, h('div', { class: 'kata' },
        h('button', { class: 'putar', disabled: b.start === null, onclick: () => seekLine(b), 'aria-label': b.start === null ? 'Belum ada suara' : `Putar dari ${clock(b.start)}` }, b.start === null ? '' : clock(b.start)),
        h('div', {}, h('p', {}, b.name && b.text && h('b', {}, `${b.name} `), b.text || h('i', { class: 'redup' }, 'Diam'), u && h('span', { class: `ubah ${u.requested ? '' : 'liar'}` }, u.requested ? 'Diubah' : 'Berubah tanpa diminta')), ((isFull() || !b.text) && b.actions.length) || (b.emotion && !compact) ? h('p', { class: 'gerak' }, capitalize([b.emotion, ...(isFull() || !b.text ? b.actions : [])].filter(Boolean).join(', '))) : null),
        D.stage && openKey !== b.line ? h('button', { class: 'tautan', onclick: () => writeAt(b.line, b.start) }, isFull() ? 'Catat' : 'Ubah') : h('span')), Q.map(question), N.map(noteView), openKey === b.line && noteEditor(b.line, `Catatan untuk: ${b.text || 'diam'}`)));
    }
    if (!D.script.length) B.push(h('p', { class: 'muat' }, D.working ? 'Ceritanya muncul di sini begitu selesai ditulis.' : 'Belum ada cerita.'));
    if (compact && D.stage && !shown.length && !openKey) B.unshift(h('div', { class: 'petunjuk' }, h('h2', {}, D.stage === 'board' ? 'Kamu matanya' : 'Tonton dulu'), D.stage === 'board' && h('p', {}, 'Ini beberapa gambar contoh, belum bergerak penuh. Pertanyaan agen yang sudah pas boleh dilewati.'), h('p', {}, 'Kalau ada yang aneh, tekan ', h('b', {}, 'Ada yang salah di sini'), '. Putarannya berhenti dan kamu tinggal menulis maunya bagaimana.')));
    const g = h('div', { class: 'gulung' }, B), n = D.notes.filter((c) => c.status === 'terbuka').length, final = D.stage === 'draft';
    const decide = (approve, words) => guarded(async () => { checkDrafts(); await send('decide', { approve }); toast(words); });
    const decision = D.stage && (isFull() || !openKey) && h('div', { class: 'putus' }, h('p', {}, n ? `${n} catatan siap dikirim` : D.notes.some((c) => c.status === 'dijawab') ? 'Cek jawaban agen. Yang tidak kamu tandai dianggap beres.' : isFull() ? 'Klik Catat di baris yang perlu diubah.' : ''),
      n ? h('button', { class: 'tombol utama', onclick: decide(false, D.llm ? 'Catatan dikirim. Agen mulai memperbaiki' : 'Catatan disimpan untuk agenmu') }, 'Kirim, minta diperbaiki')
        : h('button', { class: 'tombol utama', onclick: decide(true, final ? 'Disetujui. Video final sedang dibuat' : 'Disetujui') }, final ? 'Sudah pas, jadikan video' : D.stage === 'board' ? 'Gambarnya pas, lanjut' : 'Ceritanya pas, lanjut'),
      media && !version && h('button', { class: 'tombol', onclick: noteHere }, isFull() ? 'Catat di sini' : 'Ada yang salah di sini'),
      openKey !== 'semua' && h('button', { class: 'tautan', onclick: () => writeAt('semua') }, 'Catatan umum'),
      media && h('span', { class: 'pintas' }, h('kbd', {}, 'Spasi'), ' putar, ', h('kbd', {}, 'C'), ' catat'));
    rightPane.replaceChildren(g, ...(decision ? [decision] : [])); g.scrollTop = scrolled; if (focused) { const a = rightPane.querySelector(`[data-tulis="${focused}"] textarea`); a?.focus({ preventScroll: true }); a?.setSelectionRange(a.value.length, a.value.length); }
    const P2 = new Set(shown.map((c) => c.line)); leftPane.querySelectorAll('.waktu button').forEach((e) => e.classList.toggle('ada', P2.has(e.dataset.line)));
  }
  const noteHere = () => writeAt(lineAt(media.currentTime)?.line ?? 'semua', media.currentTime);
  const togglePlay = () => media && (media.paused ? media.play().catch((e) => toast(e.message, true)) : media.pause());
  const onKey = (e) => { if (e.target.closest('input,textarea,select,button,a') || e.ctrlKey || e.metaKey || e.altKey || !media) return; if (e.key === ' ') { e.preventDefault(); togglePlay(); } if (e.key.toLowerCase() === 'c' && D.stage && !version) { e.preventDefault(); noteHere(); } };
  addEventListener('keydown', onKey); cleanup = () => { removeEventListener('keydown', onKey); clearInterval(showReview.ticker); media?.pause(); };
  const g = turn; D = await request(P); if (g !== turn) return;
  for (const k of [...drafts.keys()]) if (!D.stage || !(k === 'semua' || D.script.some((b) => b.line === k) || D.notes.some((c) => `ulang-${c.no}` === k && c.status === 'dijawab'))) drafts.delete(k); // its line or note is gone
  openKey = [...drafts].find(([, x]) => x.content.trim())?.[0] ?? null; main.replaceChildren(root);
  await load(); timer = setInterval(() => load().catch((e) => { if (!toastEl.className) toast(e.message, true); }), 2000);
}

// ---------------------------------------------------------------- settings
async function showSettings(again) {
  main.replaceChildren(h('p', { class: 'muat' }, 'Memeriksa PC…'));
  const g = turn, d = await request('/api/requirements' + (again ? '?again' : '')); if (g !== turn) return;
  const field = (name, title, description, secret, examples) => { const a = h('input', { type: secret ? 'password' : 'text', id: name, autocomplete: 'off', spellcheck: 'false', placeholder: secret ? (d.keys[name] ? 'Sudah terpasang. Isi untuk mengganti' : 'Tempel kuncinya') : examples }); if (!secret) a.value = d.keys[name] || '';
    const save = async (v) => { await request('/api/key', { name, value: v }); toast('Tersimpan'); await showSettings(); };
    return h('form', { class: 'kunci', onsubmit: guarded(() => { if (secret && !a.value.trim()) throw new Error('Kuncinya masih kosong'); return save(a.value); }) }, h('label', { class: 'judul', for: name }, title), h('p', { class: 'redup kecil' }, description), h('div', { class: 'baris-form' }, a, h('button', { class: `tombol ${name === 'LLM_API_KEY' && !d.keys[name] ? 'utama' : ''}` }, 'Simpan')), secret && d.keys[name] && h('div', {}, h('button', { type: 'button', class: 'tautan', style: { marginInlineStart: '-10px' }, onclick: () => askFirst(`Hapus ${title}?`, h('p', {}, 'Kuncinya hilang dari PC ini. Kalau mau dipakai lagi, kamu harus menempelnya ulang.'), 'Hapus kunci', () => save('')) }, 'Hapus kunci'))); };
  const K = d.programs.filter((p) => p.required && !p.has), programList = (L) => h('ul', { class: 'program' }, L.map((p) => h('li', {}, h('b', {}, p.name), h('div', {}, p.has ? h('span', { class: 'ada' }, 'Ada') : h('span', { class: p.required ? 'kurang' : 'redup' }, p.required ? 'Kurang' : 'Tidak ada, opsional'), h('p', { class: 'redup kecil' }, p.has ? p.info : p.how)))));
  const draw = () => main.replaceChildren(h('div', { class: 'lebar sempit' }, h('h1', {}, 'Pengaturan'),
    h('section', {}, h('h2', {}, d.keys.LLM_API_KEY ? 'Agen siap bekerja' : 'Isi satu kunci ini dulu'), field('LLM_API_KEY', 'Kunci LLM', 'Agen memakainya untuk menulis cerita. Bawaannya Kenari. Kunci disimpan di PC ini saja dan tidak pernah ditampilkan lagi.', true),
      isFull() && [field('LLM_BASE_URL', 'Alamat LLM', 'Kosongkan untuk Kenari. Penyedia lain berformat OpenAI juga bisa.', false, 'https://kenari.id/v1'), field('LLM_MODEL', 'Model', 'Kosongkan untuk Muse Ember 1.1.', false, d.keys.default_model), field('ELEVENLABS_API_KEY', 'Kunci ElevenLabs', 'Hanya bila ingin suara awan. Paket gratisnya tidak boleh dipakai komersial.', true)]),
    h('section', {}, h('h2', {}, 'Siapa yang melihat gambarnya?'), h('p', { class: 'redup kecil' }, 'Agen menulis gambarnya tanpa melihat hasilnya. Pilihan ini berlaku untuk video baru dan tidak wajib.'), eyeChoices(d.keys.STAGE_EYES || 'none', guarded(async (v) => { await request('/api/key', { name: 'STAGE_EYES', value: v }); d.keys.STAGE_EYES = v; toast('Tersimpan'); })), isFull() && field('LLM_VISION_MODEL', 'Model yang melihat', 'Harus bisa membaca gambar. Kosongkan untuk memakai model yang sama.', false, d.keys.LLM_MODEL || d.keys.default_model)),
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
  refreshMode = () => route(); document.title = 'panggung'; document.querySelectorAll('dialog').forEach((x) => x.close()); document.querySelectorAll('.atas a:not(.papan-nama)').forEach((a) => { const to = a.hash.slice(1); const here = to === '/' ? j === '/' || j.startsWith('/v/') : j.startsWith(to) || (to === '/aset' && j.startsWith('/gaya')); here ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
  try { await (page ? page[1](...j.match(page[0]).slice(1)) : showHome()); } catch (e) { main.replaceChildren(h('div', { class: 'lebar sempit' }, h('h1', {}, 'Tidak bisa dibuka'), h('p', { class: 'pesan salah', style: { marginBlock: '16px' } }, capitalize(e.message)), h('div', { class: 'baris-form' }, h('a', { class: 'tombol utama', href: '#/' }, 'Ke daftar video'), h('button', { class: 'tombol', onclick: () => route() }, 'Coba lagi')))); }
}
addEventListener('hashchange', () => { route(); main.focus({ preventScroll: true }); scrollTo(0, 0); });
