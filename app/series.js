'use strict';
// Series studio (SPEC-019): the list, one series with its episodes, and the form that fills its bible.
const SERI = '/api/series', rupiah = (n) => `Rp${Math.round(n).toLocaleString('id-ID')}`, seriesDrafts = new Map(); // bible edits that are not saved yet, kept while moving between pages
const SERIES_EXAMPLES = ['Warkop kecil yang pelanggannya selalu punya alasan untuk tidak bayar', 'Satpam senior yang takut pada semua hal yang ia jaga', 'Kantor yang rapatnya selalu lebih lama dari pekerjaannya'];
const MODES = [['brief', 'Cerita dan draf'], ['full', 'Cerita, papan, dan draf'], ['free', 'Tidak usah, langsung jadi']];
const VOICES = [['dalang', 'dalang, gratis'], ['kenari', 'Kenari (Gemini/ElevenLabs), berbayar'], ['elevenlabs', 'ElevenLabs langsung, berbayar']];
const STYLES = { 'utama@1': ['Utama', 'style-utama'], 'kertas@1': ['Kertas', 'style-kertas'], 'cetak@1': ['Cetak', 'style-cetak'] };
addEventListener('beforeunload', (e) => { if ([...seriesDrafts.values()].some((d) => d.dirty)) e.preventDefault(); });

/** A place for the picture of a character or set; it is filled once the picture has been drawn. */
const picture = (id, name, kind) => h('div', { class: `potret ${kind}`, 'data-pic': id, 'data-name': name }, h('span', {}, name));
function fillPictures(root, ready) {
  for (const e of root.querySelectorAll('[data-pic]')) if (ready[e.dataset.pic] && !e.querySelector('img')) { const a = h('img', { src: `${SERI}/picture/${e.dataset.pic}?${ready[e.dataset.pic]}`, alt: '', onerror: () => a.replaceWith(h('span', {}, e.dataset.name)) }); e.replaceChildren(a); }
}
/** Redraw part of the page without taking the keyboard away from where it was. The focus is read first: building the new content may already move an open form. */
function redraw(root, make) {
  const a = document.activeElement, inside = root.contains(a), key = inside && a.dataset.f, range = inside && 'selectionStart' in a && a.tagName !== 'SELECT' ? [a.selectionStart, a.selectionEnd] : null;
  const L = typeof make === 'function' ? make() : make; root.hidden = !L; root.replaceChildren(...(L || []).flat(9).filter(Boolean));
  if (!inside) return;
  const b = root.contains(a) && a !== document.body ? a : key && root.querySelector(`[data-f="${CSS.escape(key)}"]`); b?.focus({ preventScroll: true }); if (b === a && range && range[0] !== null) try { a.setSelectionRange(...range); } catch { /* not a text field */ }
}
function openDialog(title, ...content) { const d = h('dialog', { class: 'kotak', 'aria-label': title, onclose: () => d.remove() }, h('h2', {}, title), ...content); document.body.append(d); d.showModal(); d.querySelector('ul button,input,textarea,select,button')?.focus({ preventScroll: true }); return d; }
const copyBox = (why, message) => h('div', { class: 'salin' }, h('p', {}, why), h('code', {}, message), h('a', { href: '#/pengaturan' }, 'Isi kunci LLM'));
const field = (label, input, hint) => { input.id ||= `s${++field.n}`; return h('div', { class: 'isian' }, h('label', { for: input.id }, label), input, hint && h('p', { class: 'kecil redup' }, hint)); }; field.n = 0;
const area = (value, rows, more) => { const a = h('textarea', { rows, maxlength: '900', ...more }); a.value = value || ''; return a; };
const line = (value, more) => { const a = h('input', { type: 'text', maxlength: '240', ...more }); a.value = value || ''; return a; };
const countWords = (s) => [s.done && `${s.done} jadi`, s.working && `${s.working} dikerjakan`, s.planned && `${s.planned} rencana`].filter(Boolean).join(', ') || 'Belum ada episode';

// ---------------------------------------------------------------- the list
async function showSeriesList() {
  const g = turn, d = await request(SERI); if (g !== turn) return;
  let open = !d.series.length, D = d, mark = ''; document.title = 'Seri · panggung';
  const text = area('', 2, { id: 'temaSeri', placeholder: 'Satu kalimat cukup' }), create = (propose) => guarded(async () => { const r = await request(SERI, { theme: text.value, propose }); location.hash = `#/seri/${r.id}`; });
  const fresh = h('section', { class: 'seri-atas baru', id: 'seriBaru' }, h('div', { class: 'seri-kepala' }, h('form', { class: 'balon', onsubmit: (e) => { e.preventDefault(); create(d.llm)({ currentTarget: e.submitter }); } }, h('label', { for: 'temaSeri', class: 'tanya' }, 'Serinya tentang apa?'), text,
    h('div', { class: 'contoh' }, SERIES_EXAMPLES.map((c) => h('button', { type: 'button', onclick: () => { text.value = c; text.focus(); } }, c))),
    h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama' }, d.llm ? 'Susunkan untukku' : 'Buat serinya'), d.llm && h('button', { type: 'button', class: 'tautan', onclick: create(false) }, 'Aku isi sendiri')),
    h('p', { class: 'kecil redup' }, d.llm ? 'Tokoh, tempat, dan aturannya diusulkan dulu. Kamu yang memilih. Biayanya paling banyak Rp500.' : 'Kunci LLM belum diisi, jadi isinya kamu susun sendiri atau lewat agenmu.')),
  h('ul', { class: 'pemain' }, ['pak_darmo@1', 'nina@1', 'mbah_tun@1'].map((k) => h('li', {}, picture(k, '', 'orang')))))), shelf = h('section', { class: 'rak daftar-seri' });
  const toggle = () => { open = !open; draw(); if (open) { text.focus({ preventScroll: true }); fresh.scrollIntoView({ block: 'start' }); } };
  const cover = (s) => h('div', { class: 'gambar lebar-penuh' }, s.posters.length ? h('div', { class: 'panel' }, s.posters.map((p) => h('img', { src: `/berkas/${p.video}/poster.jpg?${Math.round(p.modified)}`, alt: '' }))) : s.place ? picture(s.place, s.title, 'tempat') : h('span', {}, s.title), s.waiting > 0 && h('b', { class: 'stiker' }, 'Giliranmu'));
  const draw = () => {
    fresh.hidden = !open;
    redraw(shelf, D.series.length > 0 && [h('div', { class: 'lebar' }, h('div', { class: 'judul-baris' }, h('h1', {}, 'Serimu'), h('button', { class: 'tombol', 'data-f': 'baru', 'aria-expanded': String(open), 'aria-controls': 'seriBaru', onclick: toggle }, open ? 'Tutup' : 'Seri baru')),
      h('ul', { class: 'kisi seri' }, D.series.map((s) => h('li', {}, h('a', { class: 'kartu', href: `#/seri/${s.id}`, 'data-f': s.id }, cover(s), h('h3', {}, s.title), h('p', { class: 'kecil' }, countWords(s)), isFull() && s.theme && h('p', { class: 'kecil potong' }, s.theme))))))]);
    fillPictures(main, D.pictures);
  };
  main.replaceChildren(fresh, shelf); refreshMode = draw; draw();
  timer = setInterval(() => request(SERI).then((x) => { const t = JSON.stringify(x); if (g !== turn || t === mark) return; mark = t; D = x; draw(); }).catch(() => {}), 4000);
}

// ---------------------------------------------------------------- one series
async function showSeries(id) {
  const P = `${SERI}/${id}`, g = turn, forms = new Map(), chosen = {}, marks = {}; let D, arranging = false, sequence = 0;
  const top = h('section', { class: 'seri-atas' }), proposal = h('section', { class: 'usulan-dunia' }), shelf = h('section', { class: 'rak', 'aria-label': 'Episode' }), world = h('section', { class: 'lebar dunia', 'aria-label': 'Isi seri' });
  const load = async () => { const n = ++sequence, x = await request(P); if (g !== turn || n !== sequence) return; D = x; document.title = `${D.title} · panggung`; draw(); };
  const send = async (what, data) => { const r = await request(`${P}/${what}`, data); await load(); return r; };
  const part = (name, root, data, children) => { const t = JSON.stringify([data, isFull()]); if (marks[name] === t) return; marks[name] = t; redraw(root, children); };
  const isEmpty = () => !D.cast.length && !D.places.length && !D.rules.length;
  const costText = (n) => D.unpriced || !D.priced ? 'Harga model ini tidak diketahui' : `Biaya ${rupiah(n)}`;

  function draw() {
    const { bible, episodes } = D.jobs, still = (j) => j && { ...j, seconds: 0 };
    part('top', top, [D.title, D.theme, D.tone, D.cast, isEmpty(), still(bible), D.llm], drawTop);
    part('proposal', proposal, bible?.status === 'ready' ? [bible.proposal, D.cast.length] : null, () => bible?.status === 'ready' && drawBibleProposal(bible.proposal));
    part('shelf', shelf, [D.episodes, D.arcs, D.queue, still(episodes), D.llm, D.priced, arranging, [...forms.keys()], isEmpty() && !D.episodes.length], drawShelf);
    part('world', world, [D.places, D.rules, D.running_jokes, D.cast, D.defaults, D.spent, D.unpriced], drawWorld);
    for (const e of main.querySelectorAll('[data-detik]')) { const s = D.jobs[e.dataset.detik]?.seconds; if (s !== undefined) e.textContent = `${s} detik. ${costText(D.jobs[e.dataset.detik].rupiah)}${D.priced ? ` dari batas ${rupiah(D.jobs[e.dataset.detik].limit)}` : ''}`; }
    fillPictures(main, D.pictures);
  }

  // ---- what the model is doing, or why it stopped
  const jobBox = (kind, j) => j.status === 'running'
    ? [h('h2', {}, j.activity), h('div', { class: 'batang cari' }, h('i')), h('p', { class: 'redup kecil', 'data-detik': kind }), h('div', {}, h('button', { class: 'tombol', 'data-f': `stop-${kind}`, onclick: guarded(() => send('cancel', { kind })) }, 'Hentikan'))]
    : [h('h2', {}, 'Usulannya belum jadi'), h('p', { class: 'pesan salah' }, capitalize(j.error || 'Gagal')), h('div', { class: 'baris-form' }, D.llm && h('button', { class: 'tombol kuat', onclick: guarded(() => (kind === 'bible' ? send('propose', { kind }) : askIdeas())) }, 'Coba lagi'), h('button', { class: 'tautan', onclick: guarded(() => send('cancel', { kind })) }, 'Tutup'))];
  const askBible = () => { const a = area('', 3, { maxlength: '500', placeholder: isEmpty() ? 'Boleh kosong' : 'Misalnya: tambah tokoh nenek yang usil' }), d = openDialog('Minta usulan isi seri', h('p', { class: 'redup' }, 'Yang sudah kamu tulis dijadikan pegangan. Tidak ada yang berubah sebelum kamu memilih.'), field('Arahnya', a), h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', onclick: guarded(async () => { await send('propose', { kind: 'bible', hint: a.value }); d.close(); scrollTo(0, 0); }) }, 'Minta usulan'), h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal'))); };

  function drawTop() {
    const j = D.jobs.bible, busy = j && j.status !== 'ready';
    const side = busy ? h('div', { class: 'balon' }, jobBox('bible', j)) : D.cast.length ? null : j ? null : h('div', { class: 'balon' }, h('h2', {}, 'Siapa saja di seri ini?'), D.llm
      ? [h('p', {}, 'Tokoh, tempat, dan aturannya belum ada.'), h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', 'data-f': 'susun', onclick: guarded(() => send('propose', { kind: 'bible' })) }, 'Susunkan untukku'), h('a', { class: 'tombol', href: `#/seri/${id}/isi` }, 'Isi sendiri'))]
      : [h('div', {}, h('a', { class: 'tombol utama', href: `#/seri/${id}/isi` }, 'Isi sendiri')), copyBox('Atau minta agenmu sendiri lewat MCP dengan pesan ini:', `Susun isi seri ${id} dengan alat panggung. Baca guide("series") dan search("series", "${id}"), lalu kirim dengan create("series", {...}).`)]);
    top.classList.toggle('sepi', !D.cast.length);
    return [h('div', { class: 'seri-kepala' }, h('div', { class: 'seri-teks' }, h('p', {}, h('a', { href: '#/seri' }, 'Semua seri')), h('h1', {}, D.title), D.theme && h('p', {}, D.theme), D.tone && h('p', { class: 'nuansa' }, D.tone), !(side && !busy) && h('div', { class: 'baris-form' }, h('a', { class: 'tombol', href: `#/seri/${id}/isi`, 'data-f': 'ubah' }, 'Ubah isi seri'), D.llm && !j && isFull() && h('button', { class: 'tautan', onclick: askBible }, 'Minta usulan isi'))),
      side, !side && D.cast.length > 0 && h('ul', { class: 'pemain' }, D.cast.map((t) => h('li', {}, picture(t.card, t.name, 'orang'), h('div', {}, h('b', {}, t.name), h('span', {}, t.gone ? 'Tokohnya sudah tidak ada' : t.role))))))];
  }

  function drawBibleProposal(p) {
    const filled = { theme: D.theme && D.cast.length, tone: D.tone, cast: D.cast.length, places: D.places.length, rules: D.rules.length, running_jokes: D.running_jokes.length, title: D.cast.length }, keep = new Set();
    const section = (key, name, ...content) => { if (!p[key]?.length) return null; if (!filled[key]) keep.add(key); return h('li', {}, h('label', {}, h('input', { type: 'checkbox', checked: keep.has(key), onchange: (e) => keep[e.target.checked ? 'add' : 'delete'](key) }), h('b', {}, name)), h('div', {}, content)); };
    const named = (L, k) => L.map((x) => h('li', {}, x));
    return [h('div', { class: 'lebar' }, h('h2', {}, 'Usulan untuk seri ini'), h('p', { class: 'redup' }, D.cast.length ? 'Yang dicentang menggantikan isi sekarang.' : 'Hapus centang bagian yang tidak cocok. Semuanya masih bisa diubah nanti.'),
      h('ul', { class: 'bagian' }, section('title', 'Judul', h('p', { class: 'judul-usul' }, p.title)), section('theme', 'Cerita', h('p', {}, p.theme)), section('tone', 'Nuansa', h('p', {}, p.tone)),
        section('cast', 'Tokoh', h('ul', { class: 'watak' }, p.cast.map((t) => h('li', {}, picture(t.card, D.names[t.card], 'orang'), h('div', {}, h('b', {}, D.names[t.card]), h('p', {}, capitalize(t.role)), h('p', {}, `Mau: ${t.want}`), h('p', {}, `Rahasia: ${t.secret}`)))))),
        section('places', 'Tempat', h('ul', { class: 'lokasi' }, p.places.map((t) => h('li', {}, picture(t.set, D.names[t.set], 'tempat'), h('h3', {}, D.names[t.set]), h('p', {}, t.note))))),
        section('rules', 'Aturan', h('ul', { class: 'butir' }, named(p.rules))), section('running_jokes', 'Lelucon berulang', h('ul', { class: 'butir' }, named(p.running_jokes)))),
      h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', onclick: guarded(async () => { await send('accept', { kind: 'bible', keep: [...keep] }); toast('Isi seri disimpan'); scrollTo(0, 0); }) }, 'Pakai yang dicentang'), D.llm && h('button', { class: 'tombol', onclick: askBible }, 'Minta usulan lain'), h('button', { class: 'tautan', onclick: guarded(() => send('cancel', { kind: 'bible' })) }, 'Buang')))];
  }

  // ---- episodes
  const act = (data) => send('episode', data), planned = () => D.episodes.filter((e) => e.status === 'rencana');
  const addText = area('', 2, { maxlength: '2000', placeholder: 'Satu atau dua kalimat cukup', 'data-f': 'ide-baru' });
  const addForm = h('form', { class: 'tambah', onsubmit: (e) => { e.preventDefault(); guarded(async () => { await act({ action: 'add', idea: addText.value }); addText.value = ''; addText.focus(); })({ currentTarget: e.submitter }); } }, field('Tulis ide episode', addText), h('div', { class: 'baris-form' }, h('button', { class: 'tombol' }, 'Tambahkan'), h('button', { type: 'button', class: 'tautan', onclick: guarded(() => addVideo()) }, 'Masukkan video yang sudah ada')));
  async function addVideo() {
    const V = await request('/api/video'), used = new Set(D.taken);
    const L = V.video.filter((v) => !used.has(v.id)), d = openDialog('Masukkan video', L.length ? h('ul', {}, L.map((v) => h('li', { class: 'pilih-video' }, h('div', { class: 'kecil-gambar' }, v.poster && h('img', { src: `/berkas/${v.id}/poster.jpg?${Math.round(v.modified)}`, alt: '', loading: 'lazy' })), h('div', {}, h('b', {}, v.title), h('span', { class: 'redup kecil' }, v.words)), h('button', { class: 'tombol kecil', 'aria-label': `Masukkan ${v.title}`, onclick: guarded(async () => { await act({ action: 'add_video', video: v.id }); d.close(); toast(`${v.title} masuk seri ini`); }) }, 'Masukkan')))) : h('p', { class: 'redup' }, 'Semua videomu sudah masuk seri.'), h('div', {}, h('button', { class: 'tautan', onclick: () => d.close() }, 'Tutup')));
  }
  function askIdeas() {
    const n = h('select', {}, [3, 5, 8].map((x) => h('option', { value: String(x), selected: x === 5 }, `${x} ide`))), a = area('', 2, { maxlength: '500', placeholder: 'Boleh kosong. Misalnya: menjelang Lebaran' });
    const d = openDialog('Minta ide episode', h('p', { class: 'redup' }, `Idenya memakai tokoh dan aturan seri ini. Kamu yang memilih mana yang masuk.${D.priced ? ' Biayanya paling banyak Rp500.' : ''}`), field('Berapa', n), field('Arahnya', a), h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', onclick: guarded(async () => { await send('propose', { kind: 'episodes', count: +n.value, hint: a.value }); d.close(); shelf.scrollIntoView({ block: 'start' }); }) }, 'Carikan ide'), h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal')));
  }
  function askQueue() {
    const L = planned(), C = L.map((e) => h('input', { type: 'checkbox', value: e.id, checked: true, onchange: () => update() })), limit = h('input', { type: 'text', inputmode: 'numeric', oninput: () => { limit.touched = true; } });
    const update = () => { const n = C.filter((c) => c.checked).length; go.disabled = !n; go.textContent = n ? `Buat ${n} episode` : 'Pilih episodenya dulu'; if (!limit.touched) limit.value = String(Math.max(1, n) * 3000); };
    const go = h('button', { class: 'tombol utama', onclick: guarded(async () => { await send('queue', { action: 'start', episodes: C.filter((c) => c.checked).map((c) => c.value), limit: limit.value.replace(/\D/g, '') }); d.close(); shelf.scrollIntoView({ block: 'start' }); }) });
    const d = openDialog('Buat beberapa sekaligus', h('p', { class: 'redup' }, D.defaults.mode === 'free' ? 'Dikerjakan satu per satu sampai jadi, tanpa menunggu kamu mengecek.' : 'Dikerjakan satu per satu. Antrean berhenti tiap ada cerita atau draf yang harus kamu cek, lalu lanjut sesudah kamu setujui.'),
      h('ul', {}, L.map((e, i) => h('li', {}, h('label', {}, C[i], h('span', {}, h('b', {}, `${e.no}. ${e.title}`), h('span', { class: 'redup kecil potong' }, e.idea)))))), field('Batas biaya untuk semuanya, dalam rupiah', limit, D.priced ? 'Kalau batas ini tercapai, antrean berhenti dan bertanya dulu.' : 'Harga model ini tidak diketahui, jadi batas ini tidak bisa dijaga. Pantau biayanya di penyedia modelmu.'), h('div', { class: 'baris-form' }, go, h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal')));
    update();
  }
  function queueBox(q) {
    const e = D.episodes.find((x) => x.id === q.current), rest = q.left.filter((x) => x !== q.current).length, after = rest ? `, ${rest} lagi sesudahnya` : '', name = e ? `Episode ${e.no}` : 'Antrean', control = (action, more) => guarded(() => send('queue', { action, ...more }));
    const words = { running: `${name} sedang dikerjakan${after}`, waiting: e?.status === 'menunggu' ? `${name} menunggu kamu cek${after}` : q.note, stopped: `Antrean berhenti di ${name}`, limit: `Batas biaya tercapai, antrean berhenti di ${name}`, done: 'Semua episode di antrean sudah jadi' }[q.status], live = q.status === 'running' || q.status === 'waiting';
    return h('div', { class: 'antrean', role: 'status' }, h('div', {}, h('h3', {}, words), q.status === 'stopped' && q.note && h('p', {}, capitalize(q.note)), h('p', { class: 'kecil' }, D.priced ? `Biaya ${rupiah(q.spent)} dari batas ${rupiah(q.limit)}` : 'Harga model ini tidak diketahui')),
      h('div', { class: 'baris-form' }, e?.status === 'menunggu' && live && h('a', { class: 'tombol kuat', href: `#/v/${e.video}` }, 'Cek sekarang'), live && h('button', { class: 'tombol', 'data-f': 'stop-antrean', onclick: control('stop') }, 'Hentikan antrean'),
        q.status === 'stopped' && h('button', { class: 'tombol kuat', onclick: control('resume') }, 'Lanjutkan antrean'), q.status === 'limit' && h('button', { class: 'tombol kuat', onclick: control('resume', { limit: Math.max(q.limit, q.spent) + 3000 }) }, `Lanjutkan, tambah ${rupiah(3000)}`), !live && h('button', { class: 'tautan', onclick: control('close') }, 'Tutup')));
  }
  function ideaBox(j) {
    if (j.status !== 'ready') return h('div', { class: 'kertas' }, jobBox('episodes', j));
    const key = JSON.stringify(j.proposal); if (chosen.key !== key) { chosen.key = key; chosen.pick = new Set(); } // ticks survive every refresh
    const pick = chosen.pick, names = D.names;
    const go = h('button', { class: 'tombol utama', 'data-f': 'ambil', onclick: guarded(async () => { const n = pick.size; await send('accept', { kind: 'episodes', keep: [...pick].map((x) => ({ id: x })) }); toast(`${n} episode masuk seri`); }) }), update = () => { go.disabled = !pick.size; go.textContent = pick.size ? `Masukkan ${pick.size} episode` : 'Masukkan yang dicentang'; }; update();
    return h('div', { class: 'kertas' }, h('h2', {}, `${j.proposal.length} ide episode`), h('p', { class: 'redup' }, 'Centang yang kamu suka. Sisanya dibuang dan tidak diusulkan lagi.'),
      h('ul', { class: 'ide' }, j.proposal.map((x) => h('li', {}, h('label', {}, h('input', { type: 'checkbox', 'data-f': `u-${x.id}`, checked: pick.has(x.id), onchange: (e) => { pick[e.target.checked ? 'add' : 'delete'](x.id); update(); } }), h('div', {}, h('h3', {}, x.title), h('p', {}, x.idea), isFull() && h('p', { class: 'redup kecil' }, `${capitalize(x.conflict)}. ${[...x.characters, ...x.places].map((k) => names[k] || k).join(', ')}`)), h('div', { class: 'muka' }, x.characters.map((k) => picture(k, names[k] || k, 'orang'))))))),
      h('div', { class: 'baris-form' }, go, D.llm && h('button', { class: 'tombol', onclick: askIdeas }, 'Cari ide lain'), h('button', { class: 'tautan', onclick: guarded(() => send('cancel', { kind: 'episodes' })) }, 'Buang semua')));
  }
  function editForm(e) {
    const title = line(e.title, { maxlength: '80', 'data-f': `judul-${e.id}` }), idea = area(e.idea, 3, { maxlength: '2000' }), arc = line('', { maxlength: '80', placeholder: 'Misalnya: Babak dua' }), s = e.summary, fields = s && [['happened', 'Yang terjadi'], ['changed', 'Yang berubah sesudahnya'], ['jokes', 'Lelucon yang dipakai']].map(([k, n]) => [k, n, area(s[k], k === 'happened' ? 3 : 2, { maxlength: '700' })]);
    const close = () => { forms.delete(e.id); draw(); shelf.querySelector(`[data-f="ubah-${e.id}"]`)?.focus({ preventScroll: true }); };
    const out = h('button', { type: 'button', class: 'tautan', onclick: (ev) => { if (!out.sure) { out.sure = true; out.textContent = e.video ? 'Ya, keluarkan. Videonya tetap ada' : 'Ya, buang ide ini'; return; } guarded(async () => { forms.delete(e.id); await act({ action: 'remove', episode: e.id }); })(ev); } }, e.video ? 'Keluarkan dari seri' : 'Buang ide ini');
    return h('form', { class: 'kertas ubah-episode', onkeydown: (ev) => { if (ev.key === 'Escape') close(); }, onsubmit: (ev) => { ev.preventDefault(); guarded(async () => { const changed = fields?.some(([k, , a]) => a.value !== (s[k] || '')); await request(`${P}/episode`, { action: 'edit', episode: e.id, title: title.value, idea: idea.value, ...(changed ? { summary: Object.fromEntries(fields.map(([k, , a]) => [k, a.value])) } : {}) }); if (arc.value.trim()) await request(`${P}/episode`, { action: 'arc', episode: e.id, title: arc.value }); forms.delete(e.id); await load(); })({ currentTarget: ev.submitter }); } },
      field('Judul', title), (!e.video || e.idea || isFull()) && field('Ide', idea, e.video ? 'Videonya sudah dibuat, jadi ide ini tinggal catatan.' : undefined), fields && h('fieldset', {}, h('legend', {}, 'Ringkasan untuk episode berikutnya'), h('p', { class: 'kecil redup' }, 'Dibaca penulis episode sesudahnya. Kosongkan semua supaya ditulis ulang otomatis.'), fields.map(([, n, a]) => field(n, a))), field('Mulai babak baru di episode ini', arc, 'Boleh kosong.'), h('div', { class: 'baris-form' }, h('button', { class: 'tombol kuat' }, 'Simpan'), h('button', { type: 'button', class: 'tautan', onclick: close }, 'Batal'), out));
  }
  function row(e, i) {
    if (forms.has(e.id)) return h('li', { class: 'episode' }, forms.get(e.id));
    const link = e.video && e.status !== 'hilang' ? `#/v/${e.video}` : null, first = planned()[0]?.id === e.id && !D.queue, image = [e.poster ? h('img', { src: `/berkas/${e.video}/poster.jpg?${Math.round(e.modified)}`, alt: '', loading: 'lazy' }) : h('span', {}, String(e.no)), e.status === 'menunggu' && h('b', { class: 'stiker' }, 'Giliranmu')], s = e.summary;
    const queued = D.queue && ['running', 'waiting'].includes(D.queue.status) && D.queue.left.includes(e.id) && !e.video, move = (to) => guarded(async () => { await act({ action: 'move', episode: e.id, to }); const n = shelf.querySelector(`[data-f="${to}-${e.id}"]`); (n && !n.disabled ? n : shelf.querySelector(`[data-f="${to === 'up' ? 'down' : 'up'}-${e.id}"]`))?.focus(); });
    const words = { jadi: 'Jadi', rencana: queued ? 'Di antrean' : '' }[e.status] ?? e.words, last = i === D.episodes.length - 1, top1 = i === 0 && !D.arcs.some((a) => a.id === e.arc);
    return h('li', { class: `episode ${e.status}` }, link ? h('a', { class: 'gambar', href: link, 'aria-label': `Buka video ${e.title}` }, image) : h('div', { class: 'gambar' }, image),
      h('div', { class: 'isi' }, h('h3', {}, `${e.no}. ${e.title}`), words && h('p', { class: 'kecil nasib' }, words), e.idea && (!e.video || isFull()) && h('p', {}, e.idea), isFull() && s && [h('p', { class: 'kecil' }, h('b', {}, 'Yang terjadi: '), s.happened), s.changed && h('p', { class: 'kecil' }, h('b', {}, 'Yang berubah: '), s.changed), s.jokes && h('p', { class: 'kecil' }, h('b', {}, 'Lelucon: '), s.jokes)]),
      h('div', { class: 'aksi' }, arranging ? [h('button', { class: 'tombol kecil', disabled: top1, 'data-f': `up-${e.id}`, 'aria-label': `Naikkan ${e.title}`, onclick: move('up') }, 'Naik'), h('button', { class: 'tombol kecil', disabled: last, 'data-f': `down-${e.id}`, 'aria-label': `Turunkan ${e.title}`, onclick: move('down') }, 'Turun')]
        : [link ? h('a', { class: `tombol ${e.status === 'menunggu' ? 'tanda' : ''}`, href: link, 'data-f': `buka-${e.id}` }, { menunggu: 'Cek sekarang', jadi: 'Tonton' }[e.status] || 'Buka video') : !queued && h('button', { class: `tombol ${first ? 'kuat' : ''}`, 'data-f': `buat-${e.id}`, 'aria-label': `Buat episode ${e.no}, ${e.title}`, onclick: guarded(async () => { const r = await act({ action: 'make', episode: e.id }); toast(r.agent ? `Episode ${e.no} mulai dikerjakan` : 'Videonya disiapkan. Buka videonya untuk pesan ke agenmu'); }) }, D.llm ? 'Buat episode ini' : 'Siapkan videonya'),
          h('button', { class: 'tautan', 'data-f': `ubah-${e.id}`, 'aria-label': `Ubah ${e.title}`, onclick: () => { forms.set(e.id, editForm(e)); draw(); forms.get(e.id)?.querySelector('input')?.focus({ preventScroll: true }); } }, 'Ubah')]));
  }
  function arcRow(a) {
    const rename = () => { const t = line(a.title, { maxlength: '80' }), d = openDialog('Ganti nama babak', field('Nama babak', t), h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama', onclick: guarded(async () => { await act({ action: 'arc_rename', arc: a.id, title: t.value }); d.close(); }) }, 'Simpan'), h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal'))); };
    return h('li', { class: 'babak' }, h('h3', {}, a.title), arranging && [h('button', { class: 'tautan', 'aria-label': `Ganti nama ${a.title}`, onclick: rename }, 'Ganti nama'), h('button', { class: 'tautan', 'aria-label': `Hapus babak ${a.title}, episodenya tetap`, onclick: guarded(() => act({ action: 'arc_remove', arc: a.id })) }, 'Hapus babak')]);
  }
  function drawShelf() {
    const j = D.jobs.episodes, L = D.episodes, known = new Set(D.arcs.map((a) => a.id)), active = D.queue && ['running', 'waiting'].includes(D.queue.status); if (L.length < 2) arranging = false;
    if (isEmpty() && !L.length && !D.theme) return null;
    const rows = [...L.filter((e) => !known.has(e.arc)), ...D.arcs.flatMap((a) => [a, ...L.filter((e) => e.arc === a.id)])].map((x) => ('status' in x ? row(x, x.no - 1) : arcRow(x)));
    return [h('div', { class: 'lebar' }, h('div', { class: 'judul-baris' }, h('h2', {}, 'Episode'), h('div', { class: 'baris-form' }, D.llm && planned().length > 1 && !active && h('button', { class: 'tombol', 'data-f': 'antre', onclick: askQueue }, 'Buat beberapa sekaligus'), D.llm && !j && h('button', { class: 'tombol', 'data-f': 'ide', onclick: askIdeas }, 'Minta ide episode'), L.length > 1 && h('button', { class: 'tautan', 'data-f': 'atur', 'aria-pressed': String(arranging), onclick: () => { arranging = !arranging; draw(); } }, arranging ? 'Selesai mengatur' : 'Atur urutan'))),
      D.queue && queueBox(D.queue), j && ideaBox(j), L.length ? h('ol', { class: 'daftar-episode' }, rows) : !j && h('p', { class: 'kosong' }, D.llm ? 'Belum ada episode. Tulis idemu sendiri, atau minta dicarikan.' : 'Belum ada episode. Tulis ide pertamamu di bawah.'), addForm,
      !D.llm && !isEmpty() && copyBox('Kunci LLM belum diisi. Agenmu sendiri bisa mengusulkan episode lewat MCP dengan pesan ini:', `Usulkan 5 episode untuk seri ${id} dengan alat panggung. Baca guide("series") dan search("series", "${id}"), lalu kirim dengan create("episodes", {...}).`))];
  }

  // ---- places, rules, and in full mode everything an agent receives
  function drawWorld() {
    const bullet = (title, L) => L.length > 0 && h('div', {}, h('h2', {}, title), h('ul', { class: 'butir' }, L.map((x) => h('li', {}, x)))), d = D.defaults, full = isFull();
    if (isEmpty() && !full) return null;
    return [D.places.length > 0 && h('div', {}, h('h2', {}, 'Tempat'), h('ul', { class: 'lokasi' }, D.places.map((t) => h('li', {}, picture(t.set, t.name, 'tempat'), h('h3', {}, t.name), t.note && h('p', { class: 'redup' }, t.note))))),
      full && D.cast.length > 0 && h('div', {}, h('h2', {}, 'Tokoh'), h('ul', { class: 'watak' }, D.cast.map((t) => h('li', {}, picture(t.card, t.name, 'orang'), h('div', {}, h('b', {}, t.name), t.role && h('p', {}, capitalize(t.role)), t.want && h('p', {}, `Mau: ${t.want}`), t.secret && h('p', {}, `Rahasia: ${t.secret}`)))))),
      (D.rules.length > 0 || D.running_jokes.length > 0) && h('div', { class: 'dua' }, bullet('Aturan', D.rules), bullet('Lelucon berulang', D.running_jokes)),
      full && h('div', {}, h('h2', {}, 'Bawaan tiap episode'), h('p', {}, `Gaya ${(STYLES[d.style]?.[0] || d.style).toLowerCase()}, sekitar ${d.duration} detik, ${d.music ? `musik ${d.music === 'none' ? 'kosong' : d.music}` : 'musik dipilih agen'}, suara ${d.voice}. Kamu mengecek: ${(MODES.find(([v]) => v === d.mode)?.[1] || d.mode).toLowerCase()}.`), h('p', { class: 'redup kecil' }, `${D.unpriced ? 'Sebagian biaya tidak diketahui. ' : ''}Usulan dan ringkasan seri ini sudah memakai ${rupiah(D.spent)}, di luar biaya tiap video.`))];
  }
  main.replaceChildren(h('p', { class: 'muat' }, 'Membuka seri…')); await load(); if (g !== turn) return;
  main.replaceChildren(top, proposal, shelf, world); refreshMode = draw; draw();
  timer = setInterval(() => load().catch((e) => { if (!toastEl.className) toast(e.message, true); }), 2500);
}

// ---------------------------------------------------------------- filling the bible
async function showSeriesForm(id) {
  const g = turn; main.replaceChildren(h('p', { class: 'muat' }, 'Membuka isi seri…'));
  const [D, L, M] = await Promise.all([request(`${SERI}/${id}`), request(`${SERI}/library`), request('/api/music')]); if (g !== turn) return;
  document.title = `Isi ${D.title} · panggung`; const back = `#/seri/${id}`, kept = seriesDrafts.get(id);
  const S = kept?.dirty ? kept : { dirty: false, rev: D.rev, title: D.title, theme: D.theme, tone: D.tone, cast: D.cast.map(({ card, role, want, secret }) => ({ card, role, want, secret })), places: D.places.map(({ set, note }) => ({ set, note })), rules: D.rules.join('\n'), jokes: D.running_jokes.join('\n'), defaults: { ...D.defaults } };
  seriesDrafts.set(id, S); let ready = L.pictures; const C = Object.fromEntries(L.characters.map((x) => [x.id, x])), root = h('form', { class: 'lebar sempit isi-seri' }), status = h('p', { role: 'status' });
  const touch = () => { S.dirty = true; status.textContent = 'Ada perubahan yang belum disimpan'; }, bind = (e, o, k) => { const f = () => { o[k] = e.value; touch(); }; e.addEventListener(e.tagName === 'SELECT' ? 'change' : 'input', f); return e; };
  const lines = (t) => t.split('\n').map((x) => x.trim()).filter(Boolean);
  const people = h('div'), rooms = h('div'), choose = (kind, L2, used, add) => { const d = openDialog(kind === 'orang' ? 'Tambah tokoh' : 'Tambah tempat', h('ul', { class: `pilih-${kind}` }, L2.filter((x) => !used.has(x.id)).map((x) => h('li', {}, h('button', { type: 'button', onclick: () => { add(x); d.close(); touch(); } }, picture(x.id, x.name, kind), h('b', {}, x.name), h('span', { class: 'kecil redup' }, x.role || x.purpose), isFull() && h('span', { class: 'kecil redup' }, x.id))))), h('div', {}, h('button', { type: 'button', class: 'tautan', onclick: () => d.close() }, 'Batal'))); fillPictures(d, ready); };
  const drawPeople = () => { redraw(people, [S.cast.length > 0 && h('ul', { class: 'watak' }, S.cast.map((t, i) => h('li', {}, picture(t.card, C[t.card]?.name || t.card, 'orang'), h('div', {}, h('div', { class: 'judul-baris' }, h('h3', {}, C[t.card]?.name || `${t.card} sudah tidak ada`), h('button', { type: 'button', class: 'tautan', 'aria-label': `Keluarkan ${C[t.card]?.name || t.card}`, onclick: () => { S.cast.splice(i, 1); touch(); drawPeople(); } }, 'Keluarkan')),
    field('Perannya di seri ini', bind(line(t.role, { placeholder: C[t.card]?.role }), t, 'role')), field('Yang selalu ia mau', bind(line(t.want), t, 'want')), field('Rahasia atau kebiasaan anehnya', bind(line(t.secret), t, 'secret')))))), S.cast.length < 10 && h('button', { type: 'button', class: 'tombol', 'data-f': 'tokoh', onclick: () => choose('orang', isFull() ? L.characters : L.characters.filter((x) => x.current), new Set(S.cast.map((t) => t.card)), (x) => { S.cast.push({ card: x.id, role: '', want: '', secret: '' }); drawPeople(); people.querySelector('li:last-child input')?.focus(); }) }, 'Tambah tokoh')]); fillPictures(people, ready); };
  const drawRooms = () => { redraw(rooms, [S.places.length > 0 && h('ul', { class: 'lokasi' }, S.places.map((t, i) => { const x = L.sets.find((q) => q.id === t.set); return h('li', {}, picture(t.set, x?.name || t.set, 'tempat'), h('div', { class: 'judul-baris' }, h('h3', {}, x?.name || `${t.set} sudah tidak ada`), h('button', { type: 'button', class: 'tautan', 'aria-label': `Keluarkan ${x?.name || t.set}`, onclick: () => { S.places.splice(i, 1); touch(); drawRooms(); } }, 'Keluarkan')), field('Dipakai untuk', bind(line(t.note, { placeholder: x?.purpose }), t, 'note'))); })), S.places.length < 8 && h('button', { type: 'button', class: 'tombol', 'data-f': 'tempat', onclick: () => choose('tempat', L.sets, new Set(S.places.map((t) => t.set)), (x) => { S.places.push({ set: x.id, note: '' }); drawRooms(); rooms.querySelector('li:last-child input')?.focus(); }) }, 'Tambah tempat')]); fillPictures(rooms, ready); };
  const pick = (k, O) => bind(h('select', {}, O.map(([v, n]) => h('option', { value: String(v), selected: String(v) === String(S.defaults[k]) }, n))), S.defaults, k), save = h('button', { class: 'tombol utama' }, 'Simpan');
  const remove = h('button', { type: 'button', class: 'tautan', onclick: () => { const d = openDialog(`Hapus seri ${D.title}?`, h('p', {}, `Urutan dan isi serinya hilang dari sini. ${D.episodes.some((e) => e.video) ? 'Semua videonya tetap ada di halaman Video.' : ''}`), h('div', { class: 'baris-form' }, h('button', { class: 'tombol kuat', onclick: guarded(async () => { await request(`${SERI}/${id}/delete`, {}); seriesDrafts.delete(id); toast('Seri dihapus'); location.hash = '#/seri'; }) }, 'Hapus seri'), h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal'))); } }, 'Hapus seri ini');
  const draw = () => {
    root.replaceChildren(...[h('div', {}, h('p', {}, h('a', { href: back }, 'Kembali ke seri')), h('h1', {}, 'Isi seri')),
      h('section', {}, field('Judul', bind(line(S.title, { maxlength: '80', required: true }), S, 'title')), field('Ceritanya tentang apa', bind(area(S.theme, 4), S, 'theme'), 'Siapa, di mana, dan masalah apa yang terus muncul.'), isFull() && field('Nuansa', bind(line(S.tone, { placeholder: 'Misalnya: hangat dan jahil' }), S, 'tone'))),
      h('section', {}, h('h2', {}, 'Tokoh tetap'), people), h('section', {}, h('h2', {}, 'Tempat tetap'), rooms),
      h('section', {}, h('h2', {}, 'Aturan'), field('Satu baris satu aturan', bind(area(S.rules, 5, { maxlength: '4000', placeholder: 'Bu Sari tidak pernah menaikkan suara\nRaka tidak pernah mengaku lapar' }), S, 'rules')), isFull() && field('Lelucon berulang, satu baris satu', bind(area(S.jokes, 3, { maxlength: '4000' }), S, 'jokes'))),
      isFull() ? h('section', {}, h('h2', {}, 'Bawaan tiap episode'), h('div', { class: 'pilihan' }, field('Panjang', pick('duration', [...new Set([20, 30, 45, 60, +S.defaults.duration])].sort((a, b) => a - b).map((n) => [n, `Sekitar ${n} detik`]))), field('Musik', pick('music', [['', 'Agen yang pilih'], ...M.mood.map((x) => [x.id, x.name]), ['none', 'Tanpa musik'], ...M.mood.flatMap((x) => x.songs.map((y) => [y.id, y.name])), ...M.own.map((x) => [x.id, x.name])])), field('Kamu mengecek', pick('mode', MODES)), field('Suara', pick('voice', VOICES)),
        h('fieldset', { class: 'penuh gaya' }, h('legend', {}, 'Gaya gambar'), [...new Set([...Object.keys(STYLES), ...L.styles])].filter((v) => L.styles.includes(v)).map((v) => h('label', {}, h('input', { type: 'radio', name: 'style', value: v, checked: v === S.defaults.style, onchange: () => { S.defaults.style = v; touch(); } }), STYLES[v] && h('img', { src: `/gambar/${STYLES[v][1]}.jpg`, alt: '' }), STYLES[v]?.[0] || v))))) : h('p', { class: 'redup' }, 'Nuansa, lelucon berulang, musik, dan pilihan lain ada di Mode lengkap.'),
      h('div', {}, remove), h('div', { class: 'putus simpan' }, status, save, h('button', { type: 'button', class: 'tautan', onclick: () => { seriesDrafts.delete(id); location.hash = back; } }, 'Batal'))]);
    drawPeople(); drawRooms(); if (S.dirty) touch();
  };
  root.addEventListener('submit', (e) => { e.preventDefault(); guarded(async () => { await request(`${SERI}/${id}/bible`, { rev: S.rev, title: S.title, theme: S.theme, tone: S.tone, cast: S.cast, places: S.places, rules: lines(S.rules), running_jokes: lines(S.jokes), defaults: S.defaults }); seriesDrafts.delete(id); toast('Isi seri disimpan'); location.hash = back; })({ currentTarget: save }); });
  root.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') e.preventDefault(); }); // Enter in a small field must not send a long form
  main.replaceChildren(root); refreshMode = draw; draw();
  timer = setInterval(() => { if (Object.keys(ready).length < L.characters.length + L.sets.length) request(`${SERI}/library`).then((x) => { ready = x.pictures; fillPictures(document.body, ready); }).catch(() => {}); }, 3000);
}
PAGES.push([/^\/seri$/, showSeriesList], [/^\/seri\/([a-z0-9][a-z0-9-]*)$/, showSeries], [/^\/seri\/([a-z0-9][a-z0-9-]*)\/isi$/, showSeriesForm]);
