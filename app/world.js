'use strict';
// Worlds (SPEC-022): make one, see who lives there, and choose which one is in use.
const worldDraft = { about: '', cast: '', tone: '', form: '', place: '', found: null, refused: [] }; // kept while moving between pages
const CAST_NAMES = { '': 'Terserah', campur: 'Campur', manusia: 'Manusia', hewan: 'Hewan', benda: 'Benda dan robot', khayalan: 'Monster dan alien', 'tanpa tokoh': 'Tanpa tokoh' };
const palette = (L) => h('span', { class: 'palet', 'aria-hidden': 'true' }, L.slice(0, 5).map((c) => h('i', { style: { background: c } })));
const face = (p) => h('span', { class: 'muka-tokoh' }, p.picture ? h('img', { src: `/api/assets/picture/character/${p.id}/card?${p.picture}`, alt: '', loading: 'lazy' }) : h('i', {}));

async function showWorlds() {
  const g = turn, D = await request('/api/worlds'); if (g !== turn) return; document.title = 'Dunia · panggung';
  if (!D.worlds.length) { location.replace('#/dunia/baru'); return; }
  const shared = h('li', { class: D.active ? '' : 'dipakai' }, h('div', {}, h('h3', {}, 'Tokoh contoh'), h('p', { class: 'redup' }, 'Raka, Bu Sari, dan kawan-kawan. Sama di semua pemasangan, jadi cocoknya untuk mencoba saja.')),
    D.active ? h('button', { class: 'tombol', onclick: guarded(async () => { await request('/api/worlds/use', { id: '' }); toast('Video baru memakai tokoh contoh'); await showWorlds(); }) }, 'Pakai') : h('b', { class: 'cap' }, 'Sedang dipakai'));
  main.replaceChildren(h('div', { class: 'lebar' }, h('div', { class: 'judul-baris' }, h('h1', {}, 'Duniamu'), h('a', { class: 'tombol utama', href: '#/dunia/baru' }, 'Buat dunia baru')),
    h('p', { class: 'redup pengantar' }, 'Setiap dunia punya tokoh, tempat, warna, dan cara bercerita sendiri. Video dan seri baru memakai dunia yang sedang dipakai.'),
    h('ul', { class: 'dunia-daftar' }, D.worlds.map((w) => h('li', { class: w.id === D.active ? 'dipakai' : '' },
      h('a', { href: `#/dunia/${w.id}` }, h('span', { class: 'jajar' }, w.people.map(face)), h('h3', {}, w.title), palette(w.palette), h('p', { class: 'redup' }, w.about)),
      w.id === D.active ? h('b', { class: 'cap' }, 'Sedang dipakai') : w.ready && h('button', { class: 'tombol', onclick: guarded(async () => { await request('/api/worlds/use', { id: w.id }); toast(`Video baru memakai ${w.title}`); await showWorlds(); }) }, 'Pakai'))), shared)));
  if (D.worlds.some((w) => w.people.some((p) => !p.picture))) timer = setInterval(() => request('/api/worlds').then((d) => { if (g === turn && d.worlds.every((w) => w.people.every((p) => p.picture))) showWorlds(); }).catch(() => {}), 5000);
}

async function showMakeWorld() {
  const g = turn, D = await request('/api/worlds'); if (g !== turn) return; document.title = 'Dunia baru · panggung'; const S = worldDraft; let busy = false;
  const keep = (k) => (e) => { S[k] = e.target.value; };
  const about = h('textarea', { id: 'dTentang', rows: 4, maxlength: '1500', placeholder: 'Sesingkat atau sedetail yang kamu mau. Tokoh, nama, tempat, atau gaya yang kamu sebut dipakai apa adanya. Yang tidak kamu sebut akan diundi', oninput: keep('about') }); about.value = S.about;
  const place = h('input', { type: 'text', id: 'dTempat', maxlength: '120', placeholder: 'Boleh kosong', oninput: keep('place') }); place.value = S.place;
  const casts = h('fieldset', { class: 'pilih-baris' }, h('legend', {}, 'Siapa yang main?'), Object.entries(CAST_NAMES).map(([k, n]) => h('label', {}, h('input', { type: 'radio', name: 'cast', value: k, checked: S.cast === k, onchange: keep('cast') }), h('span', {}, n))));
  const free = (id, k, list) => [h('input', { type: 'text', id, list: `${id}-usul`, maxlength: '80', placeholder: 'Ketik bebas atau kosongkan', value: S[k], oninput: keep(k) }), h('datalist', { id: `${id}-usul` }, list.map((t) => h('option', { value: capitalize(t) })))];
  const result = h('section', { class: 'arah', 'aria-live': 'polite' }), go = h('button', { class: 'tombol utama' });
  const draw = () => {
    go.textContent = busy ? 'Memikirkan tiga dunia…' : S.found ? 'Beri tiga yang lain' : 'Carikan tiga dunia'; go.className = S.found ? 'tombol' : 'tombol utama'; go.disabled = busy || !D.llm;
    fillWith(result, S.found && !busy && [h('h2', {}, 'Pilih satu'), h('p', { class: 'redup' }, 'Tokoh, warna, dan tempatnya dibuat setelah kamu memilih. Semuanya masih bisa diganti.'), h('ol', { class: 'arah-daftar' }, S.found.ideas.map((x, i) => h('li', {}, h('h3', {}, x.title), palette(x.palette), h('p', {}, x.pitch), h('ul', {}, x.people.map((p) => h('li', {}, p))), h('p', { class: 'redup' }, 'Contoh kejadian: ', x.sample),
      h('button', { class: 'tombol utama', onclick: guarded(async () => { const r = await request('/api/worlds', { key: S.found.key, pick: i }); Object.assign(S, { about: '', cast: '', tone: '', form: '', place: '', found: null, refused: [] }); location.hash = `#/dunia/${r.id}`; }) }, 'Bangun dunia ini'))))]);
  };
  const ask = async (e) => { e.preventDefault(); if (busy) return; busy = true; if (S.found) S.refused = [...S.found.ideas.map((x) => x.title), ...S.refused].slice(0, 12); draw();
    try { S.found = await request('/api/worlds/ideas', { about: S.about, cast: S.cast, tone: S.tone, form: S.form, place: S.place, avoid: S.refused }); } catch (x) { toast(x.message, true); } finally { busy = false; if (g === turn) { draw(); if (S.found) result.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); } } };
  main.replaceChildren(h('div', { class: 'lebar' }, D.worlds.length > 0 && h('a', { class: 'kembali', href: '#/dunia' }, 'Duniamu'), h('h1', {}, D.worlds.length ? 'Dunia baru' : 'Buat duniamu dulu'),
    h('p', { class: 'redup pengantar' }, 'Dunia berisi tokoh, tempat, warna, dan cara bercerita yang hanya dipakai videomu. Sekali dibuat, semua video berikutnya memakainya.'),
    h('form', { class: 'dunia-form', onsubmit: ask }, h('div', {}, h('label', { for: 'dTentang' }, 'Videomu tentang apa?'), about), casts, h('div', { class: 'berdua' }, h('div', {}, h('label', { for: 'dBentuk' }, 'Bentuk videonya'), free('dBentuk', 'form', D.forms)), h('div', {}, h('label', { for: 'dNada' }, 'Rasanya'), free('dNada', 'tone', D.tones))), h('div', {}, h('label', { for: 'dTempat' }, 'Tempat tertentu'), place),
      h('div', { class: 'baris-form' }, go, !D.worlds.length && h('a', { class: 'tautan', href: '#/' }, 'Nanti saja, pakai tokoh contoh')), !D.llm && h('p', {}, 'Kunci LLM belum diisi, jadi belum ada yang memikirkannya. ', h('a', { href: '#/pengaturan' }, 'Isi kuncinya'))), result));
  draw(); if (matchMedia('(min-width:821px)').matches && !S.found) about.focus({ preventScroll: true });
}

const FIELD_NAMES = { species: 'Jenis', build: 'Badan', outfit: 'Pakaian', age: 'Umur', gender: 'Kesan', hat: 'Topi' };
const HAT_NAMES = { '': 'Tanpa topi', bucket: 'Topi ember', beanie: 'Kupluk', helmet: 'Helm', chef: 'Topi koki', crown: 'Mahkota', bow: 'Pita', topi: 'Topi pet', peci: 'Peci', caping: 'Caping' };
/** Change what somebody is; the look follows from it and costs nothing. */
function editPerson(D, p, onDone) {
  const b = { ...p.brief }, extras = new Set(b.extras ?? []);
  const who = { name: p.name, role: p.role, traits: p.traits, speaking_style: p.speaking_style, voice: p.voice }, line = (k, n, max) => h('div', {}, h('label', { for: `u-${k}` }, n), h('input', { type: 'text', id: `u-${k}`, maxlength: max, required: true, value: who[k], oninput: (e) => { who[k] = e.target.value; } }));
  const d = h('dialog', { class: 'ringkas lega', 'aria-label': `Ubah ${p.name}`, onclose: () => d.remove() }, h('h2', {}, `Ubah ${p.name}`), h('p', { class: 'redup' }, 'Gambarnya hanya berubah kalau bentuknya diganti. Video yang sudah jadi tetap memakai yang lama.'),
    h('form', { class: 'dunia-form', onsubmit: guarded(async () => { await request(`/api/worlds/${D.id}/reshape`, { card: p.id, persona: who, brief: { ...b, extras: [...(p.brief.extras ?? []).filter((x) => extras.has(x)), ...[...extras].filter((x) => !(p.brief.extras ?? []).includes(x))] } }); d.close(); await onDone(); }) },
      h('div', { class: 'berdua' }, line('name', 'Nama', '30'), line('role', 'Peran', '60')), line('traits', 'Sifat', '120'), line('speaking_style', 'Cara bicara', '160'),
      D.voices[p.voice] && h('div', {}, h('label', { for: 'u-voice' }, 'Suara'), h('select', { id: 'u-voice', onchange: (e) => { who.voice = e.target.value; } }, Object.entries(D.voices).map(([k, t]) => h('option', { value: k, selected: k === p.voice }, t ? `${k}, ${t}` : k)))),
      h('div', { class: 'berdua' }, Object.entries(FIELD_NAMES).map(([k, n]) => h('div', {}, h('label', { for: `u-${k}` }, n), h('select', { id: `u-${k}`, onchange: (e) => { b[k] = e.target.value; } }, D.fields[k].map((v) => h('option', { value: v, selected: v === (b[k] ?? '') }, k === 'hat' ? HAT_NAMES[v] ?? v : capitalize(v))))))),
      h('fieldset', { class: 'pilih-baris' }, h('legend', {}, 'Tambahan'), D.fields.extras.map((v) => h('label', {}, h('input', { type: 'checkbox', checked: extras.has(v), onchange: (e) => { if (e.target.checked) extras.add(v); else extras.delete(v); } }), h('span', {}, capitalize(v))))),
      h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama' }, 'Simpan'), h('button', { type: 'button', class: 'tautan', onclick: () => d.close() }, 'Batal'))));
  document.body.append(d); d.showModal();
}

async function showWorld(id) {
  const g = turn, P = `/api/worlds/${id}`; let D, mark = '';
  fillWith(main, h('p', { class: 'muat' }, 'Membuka dunianya…')); const root = h('div', { class: 'lebar dunia-isi' });
  const load = async () => { const x = await request(P); if (g !== turn) return; D = x; document.title = `${D.title} · panggung`; const m = JSON.stringify(D); if (m === mark) return; mark = m; draw(); if (!root.isConnected) main.replaceChildren(root); };
  const send = async (route, data) => { const r = await request(`${P}/${route}`, data ?? {}); await load(); return r; };
  const words = (title, L) => L.length > 0 && h('div', {}, h('h3', {}, title), h('ul', {}, L.map((x) => h('li', {}, x))));
  const editVoice = () => {
    const field = (k, n, rows) => { const a = h('textarea', { id: `s-${k}`, rows }); a.value = Array.isArray(D[k]) ? D[k].join('\n') : D[k]; return [a, h('div', {}, h('label', { for: `s-${k}` }, n), a)]; };
    const F = { title: field('title', 'Nama', 1), about: field('about', 'Tentang apa', 3), tone: field('tone', 'Nada', 1), angle: field('angle', 'Cara bercerita', 2), rules: field('rules', 'Kebiasaannya, satu per baris', 4), avoid: field('avoid', 'Tidak pernah, satu per baris', 3) };
    const d = h('dialog', { class: 'ringkas lega', 'aria-label': 'Ubah cara bercerita', onclose: () => d.remove() }, h('h2', {}, 'Ubah cara bercerita'), h('form', { class: 'dunia-form', onsubmit: guarded(async () => { await send('save', Object.fromEntries(Object.entries(F).map(([k, [a]]) => [k, Array.isArray(D[k]) ? a.value.split('\n').map((t) => t.trim()).filter(Boolean) : a.value]))); d.close(); toast('Tersimpan. Berlaku untuk video berikutnya'); }) }, Object.values(F).map(([, e]) => e), h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama' }, 'Simpan'), h('button', { type: 'button', class: 'tautan', onclick: () => d.close() }, 'Batal'))));
    document.body.append(d); d.showModal();
  };
  const bringIn = async (kind) => {
    const A = (await request('/api/assets')).assets.filter((x) => x.kind === kind && !x.hidden && !D[kind === 'character' ? 'characters' : 'sets'].some((y) => y.id === x.id));
    const d = h('dialog', { 'aria-label': 'Ambil dari aset', onclose: () => d.remove() }, h('h2', {}, kind === 'character' ? 'Ambil tokoh dari aset' : 'Ambil tempat dari aset'), A.length ? h('ul', {}, A.map((x) => h('li', {}, x.picture && h('img', { class: 'kecil-gambar', src: `/api/assets/picture/${kind}/${x.id}/card?${x.picture}`, alt: '', loading: 'lazy' }), h('span', { style: { flex: '1' } }, h('b', {}, x.name)), h('button', { class: 'tombol kecil', onclick: guarded(async () => { await send('members', { kind, asset: x.id, action: 'add' }); d.close(); toast(`${x.name} masuk ke ${D.title}`); }) }, 'Masukkan')))) : h('p', { class: 'redup' }, 'Semua yang ada sudah di dunia ini.'), h('div', { class: 'baris-form' }, h('button', { class: 'tautan', onclick: () => d.close() }, 'Tutup')));
    document.body.append(d); d.showModal();
  };
  const person = (p) => h('li', { class: 'orang' }, h('a', { href: `#/aset/character/${encodeURIComponent(p.id)}`, 'aria-label': `Lihat ${p.name} dari semua sisi` }, face(p)), h('div', {}, h('h3', {}, p.name), h('p', {}, capitalize(p.role)), h('p', { class: 'redup kecil' }, `${capitalize(p.speaking_style || p.traits)}.`),
    h('div', { class: 'baris-form' }, p.brief && [h('button', { class: 'tombol kecil', 'data-f': `acak-${p.name}`, onclick: guarded(async (e) => { e.currentTarget.textContent = 'Menggambar…'; await send('reshape', { card: p.id }); }) }, 'Acak rupanya'), h('button', { class: 'tautan', 'data-f': `ubah-${p.name}`, onclick: () => editPerson(D, p, load) }, 'Ubah')],
      h('button', { class: 'tautan', onclick: guarded(async () => { await send('members', { kind: 'character', asset: p.id, action: 'remove' }); toast(`${p.name} keluar dari dunia ini`, false, () => send('members', { kind: 'character', asset: p.id, action: 'add' })); }) }, 'Keluarkan'))));
  const STAGE = { design: 'Merancang ruangannya', bake: 'Membangun dan menerangi', draw: 'Menggambar contohnya' };
  const placeCard = (s) => h('li', {}, h('a', { href: `#/aset/set/${encodeURIComponent(s.id)}` }, h('span', { class: 'gambar-tempat' }, s.picture ? h('img', { src: `/api/assets/picture/set/${s.id}/card?${s.picture}`, alt: '', loading: 'lazy' }) : null), h('h3', {}, s.name)), h('div', { class: 'baris-form' }, !s.approved && h('button', { class: 'tombol tanda kecil', onclick: guarded(async () => { await request(`/api/assets/approve/set/${s.id}`, {}); await load(); }) }, 'Setujui'), h('button', { class: 'tautan', onclick: guarded(async () => { await send('members', { kind: 'set', asset: s.id, action: 'remove' }); toast(`${s.name} keluar dari dunia ini`, false, () => send('members', { kind: 'set', asset: s.id, action: 'add' })); }) }, 'Keluarkan')));
  function draw() {
    const building = D.job?.status === 'running', failed = D.job?.status === 'failed', ready = !!D.style;
    redraw(root, [h('a', { class: 'kembali', href: '#/dunia' }, 'Duniamu'),
      h('div', { class: 'judul-baris' }, h('h1', {}, D.title), D.active ? h('a', { class: 'tombol utama', href: '#/' }, 'Buat video di sini') : ready && h('button', { class: 'tombol utama', onclick: guarded(async () => { await send('use'); toast(`Video baru memakai ${D.title}`); }) }, 'Pakai dunia ini')),
      h('p', { class: 'pengantar' }, D.about), h('p', { class: 'dunia-cap' }, palette(D.palette), D.active && h('b', { class: 'cap' }, 'Sedang dipakai'), D.style && h('a', { href: `#/gaya/${D.style}` }, 'Warna dan garisnya')),
      building && h('p', { class: 'kerja-baris', role: 'status' }, h('i', {}), `${D.job.activity}…`), failed && h('div', { class: 'pesan salah' }, h('p', {}, D.job.error), h('button', { class: 'tombol', onclick: guarded(() => send('build')) }, 'Coba lagi')),
      ready && h('section', {}, h('div', { class: 'judul-baris' }, h('h2', {}, 'Tokohnya'), h('div', { class: 'baris-form' }, h('a', { class: 'tautan', href: '#/aset/buat/character' }, 'Buat tokoh lagi'), h('button', { class: 'tautan', onclick: guarded(() => bringIn('character')) }, 'Ambil dari aset'))), D.characters.length ? h('ul', { class: 'orang-daftar' }, D.characters.map(person)) : h('p', { class: 'redup' }, 'Tidak ada. Videonya memakai narator, teks, dan gambar.')),
      ready && h('section', {}, h('div', { class: 'judul-baris' }, h('h2', {}, 'Tempatnya'), h('div', { class: 'baris-form' }, D.blender && h('a', { class: 'tautan', href: '#/aset/buat/set' }, 'Buat tempat lagi'), h('button', { class: 'tautan', onclick: guarded(() => bringIn('set')) }, 'Ambil dari aset'))),
        D.sets.length > 0 && h('ul', { class: 'tempat-daftar' }, D.sets.map(placeCard)),
        D.place_jobs.length > 0 && h('ul', { class: 'usul' }, D.place_jobs.map((J) => h('li', {}, h('p', {}, J.sentence), h('a', { href: `#/aset/kerja/${J.id}` }, J.status === 'failed' ? 'Gagal, buka untuk mencoba lagi' : J.status === 'queued' ? 'Menunggu giliran' : STAGE[J.stage] ?? 'Dikerjakan')))),
        D.place_ideas.length > 0 && !building && [!D.blender && h('p', {}, 'Tempat sendiri butuh Blender, dan belum terpasang di PC ini. Sementara itu video memakai tempat contoh yang dicat dengan warna duniamu. ', h('a', { href: '#/pengaturan' }, 'Cara memasangnya')), h('ul', { class: 'usul' }, D.place_ideas.map((x) => h('li', {}, h('div', {}, h('b', {}, x.name), h('p', { class: 'redup' }, x.sentence)), D.blender && h('button', { class: 'tombol', onclick: guarded(() => send('place', { sentence: x.sentence })) }, 'Bangun'))))],
        !D.sets.length && !D.place_jobs.length && !D.place_ideas.length && h('p', { class: 'redup' }, D.cast === 'tanpa tokoh' ? 'Tidak ada. Videonya memakai latar polos.' : 'Belum ada. Video memakai tempat contoh yang dicat dengan warna duniamu.')),
      ready && h('section', { class: 'suara' }, h('div', { class: 'judul-baris' }, h('h2', {}, 'Cara berceritanya'), h('button', { class: 'tautan', onclick: editVoice }, 'Ubah')), D.form && h('p', {}, capitalize(D.form)), h('p', {}, `${capitalize(D.tone)}. ${D.angle}`), h('div', { class: 'berdua' }, words('Kebiasaannya', D.rules), words('Dihindari', D.avoid))),
      !building && h('p', { class: 'akhir' }, h('button', { class: 'tautan', onclick: () => askFirst(`Hapus ${D.title}?`, h('p', {}, 'Tokoh, tempat, dan videonya tetap ada di Aset dan Video. Yang hilang hanya dunianya.'), 'Hapus dunia', async () => { await request(`${P}/delete`, {}); location.hash = '#/dunia'; }) }, 'Hapus dunia'))]);
  }
  await load(); timer = setInterval(() => { if (!document.querySelector('dialog')) load().catch(() => {}); }, 2500);
}

PAGES.push([/^\/dunia$/, showWorlds], [/^\/dunia\/baru$/, showMakeWorld], [/^\/dunia\/([a-z0-9-]+)$/, showWorld]);
