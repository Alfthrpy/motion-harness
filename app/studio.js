'use strict';
// Asset studio (SPEC-018): the library, one asset, making a new one, and watching it being made.
const ASSET_KINDS = { character: 'Tokoh', set: 'Tempat', gesture: 'Gerak', module: 'Efek', music: 'Musik', prop: 'Benda di tangan', furniture: 'Perabot' };
const ASSET_TABS = [['', 'Semua'], ['character', 'Tokoh'], ['set', 'Tempat'], ['gesture', 'Gerak'], ['module', 'Efek'], ['music', 'Musik'], ['things', 'Benda']];
const ASSET_FEW = { character: 10, set: 6, gesture: 5, module: 5, music: 4, prop: 6, furniture: 6 }; // shown per group while nothing is filtered
const assetFilter = { kind: '', view: 'all', word: '' }; // remembered while moving between pages
const assetLink = (kind, id) => `#/aset/${kind}/${encodeURIComponent(id)}`;
const assetAddress = (what, kind, id, more = '') => `/api/assets/${what}/${kind}/${encodeURIComponent(id)}${more}`;
const assetPicture = (kind, id, view, version) => assetAddress('picture', kind, id, `/${view}?${version}`);
const rupiah = (n) => `Rp${Math.round(n).toLocaleString('id-ID')}`;
const duration = (s) => (s < 60 ? `${Math.max(1, Math.round(s))} detik` : `${Math.round(s / 60)} menit`);
const versionWord = (x) => (x.version ? `versi ${x.version}` : '');

/** Replaces the content; like h(), it skips false and null. */
const fillWith = (e, ...children) => e.replaceChildren(...children.flat(9).filter((x) => x !== null && x !== undefined && x !== false));

function star(on) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); s.setAttribute('class', `bintang${on ? ' isi' : ''}`);
  p.setAttribute('d', 'M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.4l-5.8 3.1 1.1-6.5L2.6 9.4l6.5-.9z'); s.append(p); return s;
}

/** A small window that asks one thing. `onYes` may throw; the window then stays open. */
function askAsset(title, content, yes, onYes, kind = 'utama') {
  const d = h('dialog', { class: 'tanya-aset', 'aria-label': title, onclose: () => d.remove() }, h('h2', {}, title), content,
    h('form', { class: 'baris-form', onsubmit: guarded(async () => { await onYes(); d.close(); }) }, h('button', { class: `tombol ${kind}` }, yes), h('button', { type: 'button', class: 'tautan', onclick: () => d.close() }, 'Batal')));
  document.body.append(d); d.showModal(); return d;
}
function askCategoryName(title, value, yes, onYes) {
  const a = h('input', { type: 'text', maxlength: '60', 'aria-label': 'Nama kategori', placeholder: 'Misalnya: Keluarga Raka' }); a.value = value;
  const d = askAsset(title, a, yes, () => onYes(a.value)); a.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); d.querySelector('form').requestSubmit(); } }); a.focus(); a.select();
}

/** Plays one piece of music at a time. */
function musicPlayer() {
  const a = new Audio(); let button = null;
  const mark = (b, on) => { b.textContent = on ? 'Berhenti' : 'Dengar'; b.setAttribute('aria-pressed', String(on)); };
  const stop = () => { a.pause(); if (button) mark(button, false); button = null; }; a.onended = stop;
  return { stop, button: (id, name) => h('button', { class: 'tombol kecil', type: 'button', 'aria-pressed': 'false', 'aria-label': `Dengar ${name}`, onclick: (e) => {
    const b = e.currentTarget, same = button === b; stop(); if (same) return; button = b; mark(b, true); a.src = `/cuplikan/${id.split('/').map(encodeURIComponent).join('/')}`;
    a.play().catch((x) => { if (x.name !== 'AbortError') { toast('Lagunya tidak bisa diputar', true); stop(); } });
  } }, 'Dengar') };
}

// ---------------------------------------------------------------- the library
async function showAssets() {
  const g = turn, player = musicPlayer(), chosen = new Set(); let D, mark = '', picking = false, target = '', all = false;
  const side = h('nav', { class: 'aset-sisi', 'aria-label': 'Pilah aset' }), tabs = h('div', { class: 'aset-jenis', role: 'group', 'aria-label': 'Jenis aset' }), work = h('div'), shelf = h('div', { class: 'aset-rak' }), bar = h('div', { class: 'aset-pilih', hidden: true });
  const search = h('input', { type: 'search', 'aria-label': 'Cari aset', placeholder: 'Cari nama atau gunanya', oninput: () => { assetFilter.word = search.value; drawShelf(); } }); search.value = assetFilter.word;
  const sideSelect = h('select', { class: 'aset-sisi-kecil', 'aria-label': 'Pilah aset', onchange: () => { const v = sideSelect.value; if (v === '+') { sideSelect.value = assetFilter.view; newCategory(); } else if (v === 'trash') location.hash = '#/aset/sampah'; else choose(v); } });
  const pick = h('button', { class: 'tautan', onclick: () => setPicking(!picking) }, 'Pilih beberapa');
  fillWith(main, h('p', { class: 'muat' }, 'Memuat aset…'));
  const load = async () => { D = await request('/api/assets'); if (g !== turn) return; const s = JSON.stringify(D); if (s === mark) return; mark = s; draw(); };
  const save = async (items, change) => { await request('/api/assets/organise', { items, ...change }); await load(); };
  const choose = (v) => { assetFilter.view = v; all = false; draw(); };
  const newCategory = () => askCategoryName('Kategori baru', '', 'Buat kategori', async (name) => { const k = await request('/api/assets/category', { action: 'create', name }); assetFilter.view = k.id; await load(); });
  const setPicking = (on, category = '') => { picking = on; target = category; chosen.clear(); draw(); };

  const inView = (x, v) => (v === 'hidden' ? x.hidden : !x.hidden && (v === 'all' || (v === 'favorite' ? x.favorite : v === 'waiting' ? x.status === 'waiting' : x.categories.includes(v))));
  const inKind = (x, k) => !k || (k === 'things' ? x.kind === 'prop' || x.kind === 'furniture' : x.kind === k);
  const matches = (x) => { const w = assetFilter.word.trim().toLowerCase(); if (!w) return true; const t = [x.name, x.original_name, x.about, x.note, x.id, x.group, ASSET_KINDS[x.kind], ...D.categories.filter((k) => x.categories.includes(k.id)).map((k) => k.name)].join(' ').toLowerCase(); return w.split(/\s+/).every((p) => t.includes(p)); };
  const order = (a, b) => (b.status === 'waiting') - (a.status === 'waiting') || b.favorite - a.favorite || (a.kind === 'music' || a.kind === 'prop' || a.kind === 'furniture' ? 0 : b.used - a.used) || a.name.localeCompare(b.name, 'id') || a.version - b.version;

  function card(x) {
    const title = `${x.name}${x.version ? `, ${versionWord(x)}` : ''}`, image = h('div', { class: 'gambar' }, x.picture ? h('img', { src: assetPicture(x.kind, x.id, 'card', x.picture), alt: '', loading: 'lazy' }) : h('span', {}, D.drawing ? 'Sedang digambar' : x.name), x.status === 'waiting' && !picking && h('b', { class: 'stiker' }, 'Giliranmu'));
    const words = [h('h3', {}, x.name, x.version ? h('small', {}, ` ${versionWord(x)}`) : null), h('p', { class: 'redup kecil' }, isFull() && x.kind !== 'music' ? x.id : x.kind === 'prop' ? '' : x.about)];
    if (picking) return h('li', {}, h('label', { class: 'aset-kartu' }, h('input', { type: 'checkbox', checked: chosen.has(x.key), 'aria-label': title, onchange: (e) => { e.target.checked ? chosen.add(x.key) : chosen.delete(x.key); drawBar(); } }), image, words));
    return h('li', {}, h('a', { class: 'aset-kartu', href: assetLink(x.kind, x.id), 'data-key': x.key }, image, words),
      h('button', { class: `aset-suka${x.favorite ? ' ada' : ''}`, 'aria-pressed': String(x.favorite), 'aria-label': `Favorit: ${title}`, title: x.favorite ? 'Lepas dari favorit' : 'Jadikan favorit', 'data-key': `suka-${x.key}`, onclick: guarded(() => save([x.key], { favorite: !x.favorite })) }, star(x.favorite)),
      x.kind === 'music' && player.button(x.id, x.name));
  }
  function jobRow(j) {
    const title = `${j.base ? `Variasi ${j.base_name}` : capitalize(j.kind_name)}${j.sentence ? `: ${j.sentence}` : ' baru'}`, stage = j.stages.find((s) => s.id === j.stage)?.name ?? '';
    return h('li', {}, h('div', {}, h('b', {}, title), h('p', { class: j.status === 'failed' ? '' : 'redup' }, j.status === 'failed' ? j.error : j.status === 'queued' ? 'Menunggu giliran' : stage)),
      j.status === 'failed' ? [h('button', { class: 'tombol kecil', onclick: guarded(async () => { const r = await request(`/api/assets/job/${j.id}`, { action: 'retry' }); location.hash = `#/aset/kerja/${r.id}`; }) }, 'Coba lagi'), h('button', { class: 'tautan', onclick: guarded(async () => { await request(`/api/assets/job/${j.id}`, { action: 'dismiss' }); await load(); }) }, 'Buang')]
        : h('a', { class: 'tombol kecil', href: `#/aset/kerja/${j.id}` }, 'Lihat'));
  }
  function drawSide() {
    const n = (v) => D.assets.filter((x) => inView(x, v)).length, V = [['all', 'Semua aset'], ['waiting', 'Giliranmu menilai'], ['favorite', 'Favorit']], item = ([v, name]) => h('button', { 'aria-current': assetFilter.view === v ? 'true' : undefined, 'data-key': `sisi-${v}`, onclick: () => choose(v) }, h('span', {}, name), h('i', {}, n(v)));
    fillWith(side, h('div', {}, V.filter(([v]) => v !== 'waiting' || n(v) || assetFilter.view === v).map(item)), h('h2', {}, 'Kategori'), h('div', {}, D.categories.map((k) => item([k.id, k.name])), h('button', { class: 'baru', onclick: newCategory }, 'Kategori baru')),
      h('div', { class: 'akhir' }, (n('hidden') > 0 || assetFilter.view === 'hidden') && item(['hidden', 'Disembunyikan']), D.trash > 0 && h('a', { href: '#/aset/sampah' }, h('span', {}, 'Tempat sampah'), h('i', {}, D.trash))));
    fillWith(sideSelect, ...[...V, ...D.categories.map((k) => [k.id, k.name]), ['hidden', 'Disembunyikan']].map(([v, name]) => h('option', { value: v }, `${name} (${n(v)})`)), h('option', { value: '+' }, 'Kategori baru…'), ...(D.trash ? [h('option', { value: 'trash' }, `Tempat sampah (${D.trash})`)] : [])); sideSelect.value = assetFilter.view;
    fillWith(tabs, ...ASSET_TABS.map(([k, name]) => h('button', { 'aria-pressed': String(assetFilter.kind === k), 'data-key': `jenis-${k}`, onclick: () => { assetFilter.kind = k; all = false; draw(); } }, name)));
  }
  function empty(category) {
    if (assetFilter.word) return h('div', { class: 'kosong' }, h('h2', {}, 'Tidak ketemu'), h('p', {}, `Tidak ada aset yang cocok dengan "${assetFilter.word.trim()}".`), h('div', { class: 'baris-form' }, h('button', { class: 'tombol', onclick: () => { assetFilter.word = search.value = ''; assetFilter.kind = ''; assetFilter.view = 'all'; draw(); } }, 'Hapus pencarian'), h('a', { class: 'tombol utama', href: '#/aset/buat' }, 'Buat aset baru')));
    if (category) return h('div', { class: 'kosong' }, h('h2', {}, assetFilter.kind ? 'Belum ada di sini' : 'Kategori ini masih kosong'), h('p', {}, 'Pilih aset yang mau dimasukkan. Satu aset boleh ada di beberapa kategori.'), h('button', { class: 'tombol utama', onclick: () => { assetFilter.view = 'all'; setPicking(true, category.id); } }, 'Isi kategori ini'));
    if (assetFilter.kind === 'module') return h('div', { class: 'kosong' }, h('h2', {}, 'Belum ada efek'), h('p', {}, 'Efek adalah hal yang bergerak sendiri di ruangan: hujan, asap kopi, kertas beterbangan.'), h('a', { class: 'tombol utama', href: '#/aset/buat/module' }, 'Buat efek pertama'));
    return h('div', { class: 'kosong' }, h('h2', {}, { favorite: 'Belum ada favorit', waiting: 'Semua sudah kamu nilai', hidden: 'Tidak ada yang disembunyikan' }[assetFilter.view] ?? 'Belum ada di sini'), h('p', {}, { favorite: 'Tekan bintang di gambar aset yang sering kamu pakai.', waiting: 'Aset baru akan muncul di sini sampai kamu menyetujuinya.', hidden: 'Aset yang disembunyikan tidak ditawarkan ke agen, tetapi video lama tetap memakainya.' }[assetFilter.view] ?? 'Coba jenis lain.'));
  }
  function drawShelf() {
    const focused = document.activeElement?.dataset?.key, category = D.categories.find((k) => k.id === assetFilter.view), L = D.assets.filter((x) => inView(x, assetFilter.view) && inKind(x, assetFilter.kind) && matches(x)).sort(order), brief = assetFilter.view === 'all' && !assetFilter.kind && !assetFilter.word.trim() && !picking && !all, B = [];
    player.stop();
    if (category) B.push(h('div', { class: 'aset-judul' }, h('h2', {}, category.name), h('button', { class: 'tautan', onclick: () => askCategoryName('Ganti nama kategori', category.name, 'Simpan nama', async (name) => { await request('/api/assets/category', { action: 'rename', id: category.id, name }); await load(); }) }, 'Ganti nama'),
      h('button', { class: 'tautan', onclick: () => askAsset(`Hapus kategori ${category.name}?`, h('p', {}, 'Asetnya tidak ikut terhapus, hanya kategorinya.'), 'Hapus kategori', async () => { await request('/api/assets/category', { action: 'delete', id: category.id }); assetFilter.view = 'all'; await load(); }, 'kuat') }, 'Hapus')));
    else if (assetFilter.view === 'hidden' && L.length) B.push(h('p', { class: 'redup' }, 'Tidak ditawarkan ke agen. Video lama yang memakainya tetap jalan.'));
    for (const [kind, name] of Object.entries(ASSET_KINDS)) {
      const K = L.filter((x) => x.kind === kind); if (!K.length) continue; const few = brief ? K.slice(0, ASSET_FEW[kind]) : K;
      B.push(h('section', { 'aria-label': name }, h('div', { class: 'aset-judul' }, (!assetFilter.kind || assetFilter.kind === 'things') && h('h2', {}, name), few.length < K.length && h('button', { class: 'tautan', onclick: () => { assetFilter.kind = kind === 'prop' || kind === 'furniture' ? 'things' : kind; draw(); scrollTo(0, 0); } }, `Lihat semua ${K.length}`)), h('ul', { class: `aset-kisi ${kind}` }, few.map(card))));
    }
    if (!L.length) B.push(empty(category));
    fillWith(shelf, ...B); if (focused && document.activeElement === document.body) main.querySelector(`[data-key="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
  }
  function drawBar() {
    bar.hidden = !picking; if (!picking) return;
    const n = chosen.size, K = D.categories, done = guarded, category = K.find((k) => k.id === target), run = (change, words) => done(async () => { await request('/api/assets/organise', { items: [...chosen], ...change }); toast(words); picking = false; target = ''; await load(); draw(); });
    const into = h('select', { 'aria-label': 'Masukkan ke kategori', disabled: !n, onchange: (e) => { const v = e.target.value; e.target.value = ''; if (v === '+') askCategoryName('Kategori baru', '', 'Buat dan masukkan', async (name) => { const k = await request('/api/assets/category', { action: 'create', name }); await run({ add: [k.id] }, `${n} aset masuk ke ${k.name}`)({}); }); else if (v) run({ add: [v] }, `${n} aset masuk ke ${K.find((k) => k.id === v).name}`)(e); } }, h('option', { value: '' }, 'Masukkan ke…'), K.map((k) => h('option', { value: k.id }, k.name)), h('option', { value: '+' }, 'Kategori baru…'));
    const inside = K.find((k) => k.id === assetFilter.view);
    fillWith(bar, h('b', { 'aria-live': 'polite' }, n ? `${n} dipilih` : category ? `Pilih untuk ${category.name}` : 'Ketuk aset yang mau diatur'),
      category ? h('button', { class: 'tombol utama', disabled: !n, onclick: run({ add: [category.id] }, `${n} aset masuk ke ${category.name}`) }, `Masukkan ke ${category.name}`) : [into, inside && h('button', { class: 'tombol kecil', disabled: !n, onclick: run({ remove: [inside.id] }, `${n} aset dikeluarkan dari ${inside.name}`) }, 'Keluarkan dari kategori'),
        h('button', { class: 'tombol kecil', disabled: !n, onclick: assetFilter.view === 'hidden' ? run({ hidden: false }, `${n} aset ditampilkan lagi`) : run({ hidden: true }, `${n} aset disembunyikan`) }, assetFilter.view === 'hidden' ? 'Tampilkan lagi' : 'Sembunyikan')],
      h('button', { class: 'tautan', onclick: () => setPicking(false) }, 'Selesai'));
  }
  function draw() {
    if (!D.categories.some((k) => k.id === assetFilter.view) && !['all', 'waiting', 'favorite', 'hidden'].includes(assetFilter.view)) assetFilter.view = 'all';
    const focused = document.activeElement?.dataset?.key; for (const k of [...chosen]) if (!D.assets.some((x) => x.key === k)) chosen.delete(k);
    fillWith(work, ...(D.jobs.length ? [h('section', { class: 'aset-kerja', 'aria-label': 'Sedang dibuat' }, h('ul', {}, D.jobs.map(jobRow)))] : [])); pick.textContent = picking ? 'Batal memilih' : 'Pilih beberapa';
    drawSide(); drawShelf(); drawBar(); if (focused) main.querySelector(`[data-key="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
  }
  refreshMode = () => draw(); cleanup = () => player.stop(); document.title = 'Aset · panggung';
  D = await request('/api/assets'); if (g !== turn) return; mark = JSON.stringify(D);
  fillWith(main, h('div', { class: 'lebar aset' }, h('div', { class: 'aset-kepala' }, h('h1', {}, 'Aset'), h('a', { class: 'tombol utama', href: '#/aset/buat' }, 'Buat aset baru')), work,
    h('div', { class: 'aset-tata' }, side, h('div', {}, h('div', { class: 'aset-alat' }, tabs, sideSelect, search, pick), shelf))), bar); draw();
  const again = async () => { try { await load(); } catch { /* the next round tries again */ } if (g === turn) timer = setTimeout(again, D.drawing || D.jobs.length ? 2500 : 9000); };
  timer = setTimeout(again, 2500);
}

// ---------------------------------------------------------------- one asset
async function showAsset(kind, encoded) {
  const id = decodeURIComponent(encoded), g = turn, player = musicPlayer(), still = matchMedia('(prefers-reduced-motion:reduce)').matches; let D, mark = '', view = '', editing = false;
  const left = h('section', { class: 'aset-gambar', 'aria-label': 'Gambar' }), right = h('section', { class: 'aset-isi', 'aria-label': 'Keterangan' }); cleanup = () => player.stop();
  const load = async (force) => { const d = await request(assetAddress('item', kind, id)); if (g !== turn) return; const s = JSON.stringify(d); if (s === mark && !force) return; mark = s; D = d; draw(); };
  const organise = async (change) => { await request('/api/assets/organise', { items: [D.key], ...change }); await load(true); };
  const first = () => (kind === 'set' ? D.pictures.find((p) => p.view === 'evening') ?? D.pictures.find((p) => p.view !== 'layout') : kind === 'gesture' || kind === 'module' ? D.pictures.find((p) => p.view === (still ? 'card' : 'motion')) : D.pictures[0]).view;
  function drawPicture() {
    view ||= first(); const p = D.pictures.find((x) => x.view === view), choices = D.pictures.filter((x) => !(kind === 'set' && x.view === 'card' && D.pictures.length > 2)), moves = kind === 'gesture' || kind === 'module';
    const words = moves ? { card: 'Diam', motion: 'Gerakkan' } : kind === 'character' ? { card: 'Berdiri', sheet: 'Semua sisi dan wajah' } : {};
    fillWith(left, h('div', { class: `bingkai-aset ${kind} ${view}` }, p?.version ? h('img', { src: assetPicture(kind, id, view, p.version), alt: `${D.name}${view === 'layout' ? ', denah dilihat dari atas' : p.name ? `, ${p.name.toLowerCase()}` : ''}` }) : h('p', { class: 'muat' }, D.drawing ? 'Gambarnya sedang dibuat…' : 'Gambar ini gagal dibuat.', !D.drawing && h('button', { class: 'tombol kecil', onclick: guarded(async () => { await request('/api/assets/pictures', {}); await load(true); }) }, 'Gambar lagi'))),
      choices.length > 1 ? h('div', { class: 'aset-suasana', role: 'group', 'aria-label': kind === 'set' ? 'Suasana' : 'Tampilan' }, choices.map((x) => h('button', { 'aria-pressed': String(x.view === view), onclick: () => { view = x.view; drawPicture(); } }, words[x.view] ?? x.name))) : null, view === 'layout' ? h('p', { class: 'kecil redup' }, 'Dilihat dari atas, kamera di bawah. Hijau: tempat berdiri. Biru: tempat duduk. Merah: tempat menaruh benda.') : null);
  }
  function draw() {
    const waiting = D.status === 'waiting', made = ['character', 'set', 'gesture', 'module'].includes(kind), word = { character: 'tokoh', set: 'tempat', gesture: 'gerak', module: 'efek', music: 'musik' }[kind] ?? 'benda'; document.title = `${D.name} · panggung`; drawPicture();
    const facts = (L) => h('dl', {}, L.flatMap((x) => [h('dt', {}, x.label), h('dd', {}, x.text)]));
    const newCategory = h('button', { class: 'tautan', onclick: () => askCategoryName('Kategori baru', '', 'Buat dan masukkan', async (name) => { const k = await request('/api/assets/category', { action: 'create', name }); await organise({ add: [k.id] }); }) }, 'Kategori baru');
    const name = h('input', { type: 'text', id: 'asetNama', maxlength: '60', placeholder: D.original_name }), note = h('textarea', { id: 'asetCatatan', rows: 3, maxlength: '600', placeholder: 'Misalnya: cocok untuk peran galak' }); name.value = D.name === D.original_name ? '' : D.name; note.value = D.note;
    fillWith(right, h('a', { class: 'kembali', href: '#/aset' }, 'Semua aset'),
      h('div', { class: 'aset-nama' }, h('h1', {}, D.name, D.version ? h('small', {}, ` ${versionWord(D)}`) : null), h('button', { class: `aset-suka tetap${D.favorite ? ' ada' : ''}`, 'aria-pressed': String(D.favorite), 'aria-label': 'Favorit', title: D.favorite ? 'Lepas dari favorit' : 'Jadikan favorit', onclick: guarded(() => organise({ favorite: !D.favorite })) }, star(D.favorite))),
      D.about && h('p', { class: 'aset-guna' }, D.about), D.note && !editing && h('p', { class: 'nota' }, D.note),
      waiting && h('div', { class: 'aset-giliran' }, h('p', {}, D.origin?.summary || (D.videos.length ? `Sudah dipakai di video, tetapi belum kamu setujui.` : `Lihat dulu gambarnya. Agen baru memakai ${word} ini setelah kamu setujui.`)), h('button', { class: 'tombol utama', onclick: guarded(async () => { await request(assetAddress('approve', kind, id), {}); toast(`Disetujui. ${capitalize(word)} ini siap dipakai di video`); await load(true); }) }, `Setujui ${word} ini`)),
      h('div', { class: 'baris-form' }, kind === 'music' && player.button(id, D.name), made && !(kind === 'set' && !D.moods?.length) && h('a', { class: 'tombol', href: `#/aset/buat/${kind}/${encodeURIComponent(id)}` }, 'Buat variasi'), !D.locked && h('button', { class: 'tautan', onclick: () => askAsset(`Buang ${D.name}?`, h('p', {}, 'Dipindah ke tempat sampah dan masih bisa dikembalikan.'), 'Buang', async () => { await request(assetAddress('delete', kind, id), {}); toast(`${D.name} dipindah ke tempat sampah`); location.hash = '#/aset'; }, 'kuat') }, 'Buang')),
      D.hidden && h('p', { class: 'pesan' }, 'Disembunyikan. Agen tidak akan memilihnya lagi; video lama tetap memakainya. ', h('button', { class: 'tautan', onclick: guarded(() => organise({ hidden: false })) }, 'Tampilkan lagi')),
      D.facts.length > 0 && facts(D.facts),
      D.variants.length > 0 && h('div', {}, h('h2', {}, 'Versi lain'), h('ul', { class: 'aset-video' }, D.variants.map((v) => h('li', {}, h('a', { href: assetLink(kind, v) }, `Versi ${v.split('@')[1]}`))))),
      h('div', {}, h('h2', {}, 'Dipakai di'), D.videos.length ? h('ul', { class: 'aset-video' }, D.videos.map((v) => h('li', {}, h('a', { href: v.id.startsWith('set/') ? assetLink('set', v.id.slice(4)) : `#/v/${v.id}` }, v.title)))) : h('p', { class: 'redup' }, 'Belum dipakai di video mana pun.')),
      h('div', {}, h('h2', {}, 'Kategori'), h('div', { class: 'aset-kategori' }, D.all_categories.map((k) => h('label', {}, h('input', { type: 'checkbox', checked: D.categories.includes(k.id), onchange: guarded((e) => organise(e.target.checked ? { add: [k.id] } : { remove: [k.id] })) }), h('span', {}, k.name))), newCategory)),
      editing ? h('form', { class: 'aset-ubah', onsubmit: guarded(async () => { await request('/api/assets/organise', { items: [D.key], name: name.value, note: note.value }); editing = false; toast('Tersimpan'); await load(true); }) }, h('label', { class: 'judul', for: 'asetNama' }, 'Nama yang kamu lihat'), name, h('label', { class: 'judul', for: 'asetCatatan' }, 'Catatan'), note, h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama' }, 'Simpan'), h('button', { type: 'button', class: 'tautan', onclick: () => { editing = false; draw(); } }, 'Batal')))
        : h('div', { class: 'baris-form' }, h('button', { class: 'tautan', onclick: () => { editing = true; draw(); right.querySelector('#asetNama').focus(); } }, 'Ubah nama dan catatan'), !D.hidden && h('button', { class: 'tautan', onclick: guarded(async () => { await organise({ hidden: true }); toast('Disembunyikan. Video lama tetap aman'); }) }, 'Sembunyikan')),
      isFull() && h('div', {}, h('h2', {}, 'Rincian'), facts([...D.technical, ...(D.origin ? [{ label: 'Permintaan', text: D.origin.sentence || 'figuran' }, ...(D.origin.from ? [{ label: 'Berasal dari', text: D.origin.from }] : []), { label: 'Biaya', text: rupiah(D.origin.cost || 0) }] : [])])));
  }
  refreshMode = () => D && draw(); fillWith(main, h('p', { class: 'muat' }, 'Memuat…')); await load(); if (g !== turn) return;
  fillWith(main, h('div', { class: 'aset-satu' }, left, right)); timer = setInterval(() => { if (D.drawing && !editing && !document.querySelector('dialog')) load().catch(() => {}); }, 2500);
}

// ---------------------------------------------------------------- making a new one
const MAKE = {
  character: { name: 'Tokoh', ask: 'Siapa tokohnya?', button: 'Buat tokohnya', about: 'sekitar semenit', examples: ['Tukang bakso keliling yang gemuk, ramah, dan berkumis', 'Ibu kos galak, berkacamata, rambutnya disanggul'] },
  set: { name: 'Tempat', ask: 'Tempatnya seperti apa?', button: 'Buat tempatnya', about: 'beberapa menit', examples: ['Bengkel motor kecil di pinggir jalan, ada rak perkakas dan kipas', 'Ruang tunggu puskesmas yang penuh kursi plastik'] },
  gesture: { name: 'Gerak', ask: 'Geraknya bagaimana?', button: 'Buat geraknya', about: 'sekitar semenit', examples: ['Kepleset lalu menyeimbangkan badan', 'Joget kecil karena menang'] },
  module: { name: 'Efek', ask: 'Efeknya apa?', button: 'Buat efeknya', about: 'sekitar dua menit', examples: ['Hujan deras dengan cipratan di lantai', 'Asap tipis naik dari gelas kopi'] },
  extra: { name: 'Figuran', ask: '', button: 'Buat satu figuran', about: '', examples: [] },
};
const makeDraft = { sentence: '' }; // survives a trip to the settings
async function showMakeAsset(kind0, encoded) {
  const g = turn; fillWith(main, h('p', { class: 'muat' }, 'Memuat…')); const M = await request('/api/assets/new'); if (g !== turn) return;
  let kind = MAKE[kind0] ? kind0 : 'character', base = encoded ? M.assets.find((x) => x.kind === kind && x.id === decodeURIComponent(encoded)) : null; document.title = 'Buat aset · panggung';
  if (encoded && !base) toast('Aset asalnya sudah tidak ada', true);
  const text = h('textarea', { id: 'asetKalimat', rows: 2, maxlength: '600', oninput: () => { makeDraft.sentence = text.value; grow(); updateMessage(); } }), label = h('label', { for: 'asetKalimat', class: 'aset-tanya' }), examples = h('div', { class: 'contoh' }), from = h('div', { class: 'aset-asal' }), extra = h('p'), more = h('div', { class: 'pilihan' }), end = h('div'); text.value = makeDraft.sentence;
  const grow = () => { text.style.height = 'auto'; text.style.height = `${Math.min(text.scrollHeight + 4, 260)}px`; };
  const limit = h('select', { id: 'asetBatas' }, M.limits.map((v) => h('option', { value: String(v), selected: v === M.limit }, rupiah(v)))); limit.addEventListener('change', () => refresh());
  const submit = h('button', { class: 'tombol utama', type: 'submit' });
  const code = h('code'); let wait = 0;
  const updateMessage = () => { if (M.llm || kind === 'extra') return; clearTimeout(wait); wait = setTimeout(async () => { try { const r = await request(`/api/assets/message?${new URLSearchParams({ kind, base: base?.id ?? '', sentence: text.value })}`); code.textContent = r.message; } catch { /* the next key press tries again */ } }, 150); };
  const chooseBase = () => {
    const L = M.assets.filter((x) => x.kind === kind && !x.hidden), d = h('dialog', { class: 'aset-dialog', 'aria-label': 'Mulai dari', onclose: () => d.remove() }, h('h2', {}, 'Mulai dari yang mana?'), h('ul', { class: `aset-kisi ${kind}` }, L.map((x) => h('li', {}, h('button', { class: 'aset-kartu', onclick: () => { base = x; d.close(); refresh(); text.focus(); } }, h('div', { class: 'gambar' }, x.picture ? h('img', { src: assetPicture(x.kind, x.id, 'card', x.picture), alt: '' }) : h('span', {}, x.name)), h('h3', {}, x.name, x.version ? h('small', {}, ` ${versionWord(x)}`) : null))))), h('div', {}, h('button', { class: 'tautan', onclick: () => d.close() }, 'Batal')));
    document.body.append(d); d.showModal();
  };
  function refresh() {
    const k = MAKE[kind], free = kind === 'extra', hasBase = M.assets.some((x) => x.kind === kind && !x.hidden); label.textContent = base ? `Apa yang berbeda dari ${base.name}?` : k.ask; label.hidden = text.hidden = free; text.placeholder = base ? { character: 'Rambutnya lebih pendek', set: 'Dindingnya biru, mejanya dua', gesture: 'Lebih pelan dan ragu', module: 'Lebih deras' }[kind] : 'Satu kalimat cukup';
    examples.hidden = free || !!base || isFull(); fillWith(examples, ...k.examples.map((c) => h('button', { type: 'button', onclick: () => { text.value = makeDraft.sentence = c; grow(); updateMessage(); text.focus(); } }, c)));
    from.hidden = free; fillWith(from, ...(base ? [base.picture ? h('img', { src: assetPicture(kind, base.id, 'card', base.picture), alt: '' }) : '', h('p', {}, h('b', {}, `Berawal dari ${base.name}${base.version ? ` ${versionWord(base)}` : ''}`), h('span', { class: 'redup kecil' }, ' Yang lama tidak berubah.')), h('button', { type: 'button', class: 'tautan', onclick: () => { base = null; refresh(); } }, 'Lepas')] : hasBase ? [h('button', { type: 'button', class: 'tautan', onclick: chooseBase }, 'Mulai dari yang sudah ada')] : []));
    extra.hidden = !free; extra.textContent = 'Orang lewat untuk mengisi latar. Wajah, baju, dan suaranya dipilih mesin. Gratis, dan tiap kali orangnya beda.';
    fillWith(more, ...(isFull() && !free && M.llm ? [h('div', {}, h('label', { for: 'asetBatas' }, 'Batas biaya'), limit)] : [])); submit.textContent = k.button;
    fillWith(end, ...(M.llm || free ? [h('div', { class: 'baris-form' }, submit, !free && h('span', { class: 'redup kecil' }, `Paling banyak ${rupiah(+limit.value)}, ${k.about}`))]
      : [h('div', { class: 'salin' }, h('p', {}, 'Kunci LLM belum diisi. Agenmu sendiri bisa membuatnya lewat MCP dengan pesan ini:'), code, h('div', { class: 'baris-form' }, h('button', { type: 'button', class: 'tombol', onclick: guarded(async () => { if (text.value.trim().length < 4) { text.focus(); throw new Error('Tulis dulu maunya seperti apa'); } await navigator.clipboard.writeText(code.textContent); toast('Pesan disalin. Tempel ke agenmu'); }) }, 'Salin pesannya'), h('a', { class: 'tautan', href: '#/pengaturan' }, 'Isi kunci LLM')))]));
    form.querySelectorAll('[name=kind]').forEach((r) => { r.checked = r.value === kind; }); grow(); updateMessage();
  }
  const form = h('form', { class: 'balon', onsubmit: async (e) => { e.preventDefault(); if (!M.llm && kind !== 'extra') return; submit.disabled = true; try { const r = await request('/api/assets/generate', { kind, sentence: text.value, base: base?.id ?? '', limit: +limit.value }); makeDraft.sentence = ''; location.hash = `#/aset/kerja/${r.id}`; } catch (x) { toast(x.message, true); submit.disabled = false; } } },
    h('h1', { class: 'tanya' }, 'Mau bikin apa?'), h('fieldset', { class: 'aset-pilihan' }, h('legend', { class: 'baca' }, 'Jenis aset'), Object.entries(MAKE).map(([v, k]) => h('label', {}, h('input', { type: 'radio', name: 'kind', value: v, onchange: () => { kind = v; base = null; refresh(); } }), h('img', { src: `/gambar/kind-${v}.jpg`, alt: '' }), k.name))), label, text, examples, from, extra, more, end);
  fillWith(main, h('section', { class: 'sampul aset-buat' }, h('picture', {}, h('source', { media: '(max-width:820px)', srcset: '/gambar/cover-small.jpg' }), h('img', { src: '/gambar/cover.jpg', alt: '' })), form));
  refreshMode = refresh; refresh(); if (matchMedia('(min-width:821px)').matches) text.focus({ preventScroll: true });
}

// ---------------------------------------------------------------- watching it being made
async function showAssetJob(id) {
  const g = turn, P = `/api/assets/job/${id}`; let K, mark = ''; fillWith(main, h('p', { class: 'muat' }, 'Memuat…')); document.title = 'Membuat aset · panggung';
  const title = h('h2'), stageList = h('ol', { class: 'tahap' }), fill = h('i'), meter = h('div', { class: 'batang', role: 'progressbar', 'aria-label': 'Kemajuan' }, fill), time = h('p', { class: 'redup kecil' }), technical = h('pre', { class: 'aset-teknis', hidden: true }), buttons = h('div', { class: 'baris-form' }), bubble = h('div', { class: 'balon' }, title, stageList, meter, time, technical, buttons);
  const act = (action) => request(P, { action }); let at = performance.now();
  const clockTick = () => { if (!K || K.status !== 'running') return; const s = K.stage_seconds + (performance.now() - at) / 1000, u = K.usual_seconds; // the estimate comes from earlier jobs on this computer
    meter.className = 'batang' + (u ? '' : ' cari'); fill.style.width = u ? `${Math.min(96, (1 - Math.exp((-1.6 * s) / u)) * 100 / (1 - Math.exp(-1.6)) * 0.94)}%` : ''; time.textContent = [u ? (s < u ? `kira-kira ${duration(u - s)} lagi untuk tahap ini` : 'sedikit lebih lama dari biasanya') : `sudah ${duration(s)}`, K.kind !== 'extra' && (K.cost_known ? `biaya ${rupiah(K.cost)} dari batas ${rupiah(K.limit)}` : 'biaya model ini tidak diketahui'), K.round > 1 && K.stage === 'design' && `perbaikan ke-${K.round - 1}`].filter(Boolean).map((x, i) => (i ? x : capitalize(x))).join(', '); };
  function draw() {
    const now = K.stages.findIndex((s) => s.id === K.stage), failed = K.status === 'failed', done = K.status === 'canceled';
    title.textContent = failed ? 'Belum jadi' : done ? 'Dihentikan' : K.stopping ? 'Menghentikan…' : K.status === 'queued' ? 'Menunggu giliran' : K.stages[now]?.name ?? 'Bekerja';
    stageList.hidden = failed || done; fillWith(stageList, ...K.stages.map((s, i) => h('li', { 'data-s': K.status === 'queued' || i > now ? '' : i < now ? 'setuju' : 'perbaiki' }, s.name)));
    meter.hidden = failed || done; if (K.status === 'queued') { meter.className = 'batang cari'; time.textContent = 'Ada aset lain yang sedang dibuat. Ini menyusul sendiri.'; }
    if (failed) time.textContent = K.error; if (done) time.textContent = K.cost ? `Biaya yang terpakai ${rupiah(K.cost)}.` : 'Belum ada biaya yang terpakai.'; time.className = failed ? '' : 'redup kecil';
    technical.hidden = !isFull() || !K.technical; technical.textContent = K.technical;
    fillWith(buttons, ...(failed || done ? [h('button', { class: 'tombol utama', onclick: guarded(async () => { const r = await act('retry'); location.replace(`#/aset/kerja/${r.id}`); }) }, 'Coba lagi'), K.kind !== 'extra' && h('button', { class: 'tombol', onclick: guarded(async () => { makeDraft.sentence = K.sentence; const to = `#/aset/buat/${K.kind}${K.base ? `/${encodeURIComponent(K.base)}` : ''}`; await act('dismiss'); location.hash = to; }) }, 'Ubah kalimatnya'), h('button', { class: 'tautan', onclick: guarded(async () => { await act('dismiss'); location.hash = '#/aset'; }) }, 'Buang')].filter(Boolean)
      : [h('button', { class: 'tombol', disabled: K.stopping, onclick: guarded(async () => { title.textContent = 'Menghentikan…'; K = await act('cancel'); mark = ''; show(K); }) }, 'Hentikan'), h('a', { class: 'tautan', href: '#/aset' }, 'Tinggalkan, ini jalan terus')]));
    clockTick();
  }
  const show = (k) => { K = k; at = performance.now(); if (K.status === 'done') { toast(`${capitalize(K.kind_name)} jadi. Lihat dulu sebelum disetujui`); const [kind, ...rest] = K.result.split('/'); return location.replace(assetLink(kind, rest.join('/'))); } const s = JSON.stringify([K.status, K.stage, K.round, K.cost, K.stopping, K.technical, isFull()]); if (s !== mark) { mark = s; draw(); } };
  K = await request(P); if (g !== turn) return;
  fillWith(main, h('div', { class: 'sibuk aset-proses' }, h('section', { class: 'layar' }, h('h1', {}, K.base ? `Variasi ${K.base_name}` : `${capitalize(K.kind_name)} baru`), K.sentence && h('p', { class: 'aset-kutip' }, `“${K.sentence}”`), h('div', { class: 'bekerja' }, h('img', { src: '/gambar/working.jpg', alt: '' }), bubble))));
  refreshMode = () => { mark = ''; show(K); }; show(K); const ticker = setInterval(clockTick, 1000); cleanup = () => clearInterval(ticker);
  timer = setInterval(() => request(P).then((k) => g === turn && show(k)).catch((e) => { if (!toastEl.className) toast(e.message, true); }), 1500);
}

// ---------------------------------------------------------------- trash
async function showAssetTrash() {
  const g = turn, d = await request('/api/assets/trash'); if (g !== turn) return; document.title = 'Tempat sampah · panggung';
  fillWith(main, h('div', { class: 'lebar sempit' }, h('a', { class: 'kembali', href: '#/aset' }, 'Semua aset'), h('h1', {}, 'Tempat sampah'), d.trash.length ? h('p', { class: 'redup', style: { marginTop: '10px' } }, 'Yang kamu buang disimpan di sini dan bisa dikembalikan.') : h('p', { class: 'redup', style: { marginTop: '10px' } }, 'Kosong.'),
    h('ul', { class: 'aset-sampah' }, d.trash.map((x) => h('li', {}, h('div', {}, h('b', {}, x.name), h('p', { class: 'redup kecil' }, `${ASSET_KINDS[x.kind]}, dibuang ${new Date(x.at * 1000).toLocaleDateString('id-ID', { day: 'numeric', month: 'long' })}${isFull() ? `. ${x.key}` : ''}`)), h('button', { class: 'tombol kecil', onclick: guarded(async () => { const r = await request('/api/assets/restore', { id: x.id }); toast(`${x.name} dikembalikan`); const [k, ...i] = r.key.split('/'); location.hash = assetLink(k, i.join('/')); }) }, 'Kembalikan'))))));
}

PAGES.push([/^\/aset$/, showAssets], [/^\/aset\/buat(?:\/([a-z]+))?(?:\/([^/]+))?$/, showMakeAsset], [/^\/aset\/kerja\/([0-9a-f-]+)$/, showAssetJob], [/^\/aset\/sampah$/, showAssetTrash], [/^\/aset\/(character|set|gesture|module|music|prop|furniture)\/([^/]+)$/, showAsset]);
