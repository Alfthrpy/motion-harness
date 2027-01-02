'use strict';
// Style studio (SPEC-020): the list of looks, the live editor, and the dialog that changes the look of one video.
const styleDrafts = new Map(); // edits that are not saved yet, kept while moving between pages
const MOOD_NAMES = { morning: 'Pagi', evening: 'Sore', tense: 'Tegang', night: 'Malam' };
const styleView = { place: 'warkop@1', mood: 'evening' };
const styleImage = (s) => h('img', { src: s.picture, alt: '', loading: 'lazy' });

async function showStyles() {
  const D = await request('/api/styles'); document.title = 'Gaya · panggung';
  main.replaceChildren(h('div', { class: 'lebar gaya-daftar' },
    h('a', { class: 'kembali', href: '#/aset' }, 'Semua aset'),
    h('h1', {}, 'Gaya gambar'),
    h('p', { class: 'redup' }, 'Warna, garis, dan kesan gambar untuk seluruh video. Buka salah satu untuk mengubahnya; yang asli tetap ada.'),
    h('ul', { class: 'gaya-kisi' }, D.styles.map((s) => h('li', {}, h('a', { href: `#/gaya/${s.id}` }, styleImage(s), h('b', {}, s.name),
      h('span', { class: 'redup kecil' }, [s.id === D.default && 'Dipakai untuk video baru', s.note || (s.used ? `Dipakai ${s.used} kali` : 'Buatanmu')].filter(Boolean).join('. '))))))));
}

async function showStyleEditor(id) {
  const D = await request(`/api/styles/one/${id}`), list = await request('/api/styles'); document.title = `${D.name} · panggung`;
  const now = { ...D.values, ...styleDrafts.get(id) }, past = []; let original = false, isDefault = list.default === id, onPicture = null;
  if (!D.places.some((p) => p.id === styleView.place)) styleView.place = D.places[0]?.id;
  const changed = () => D.settings.some((k) => now[k.key] !== D.values[k.key]);
  const sheet = (values) => { const S = structuredClone(D.sheet); for (const [k, v] of Object.entries(values)) { const [a, b] = k.split('.'); (S[a] ??= {})[b] = v; } S.line.thin = D.sheet.line.thin * (S.line.thickness / D.sheet.line.thickness); return S; };
  // ---- picture
  const frame = h('iframe', { src: '/preview.html', title: 'Contoh gambar', tabindex: '-1' }), note = h('p', { class: 'gaya-muat', role: 'status' }, 'Menyiapkan contoh…');
  const say = (d) => frame.contentWindow?.postMessage(d, location.origin);
  const show = () => say({ style: sheet(original ? D.values : now) });
  const place = async () => { note.hidden = false; note.textContent = 'Menyiapkan contoh…'; const plan = await request(`/api/styles/preview?place=${encodeURIComponent(styleView.place)}&mood=${styleView.mood}`); say({ plan, width: 540, height: 960, style: sheet(original ? D.values : now) }); };
  const hear = (e) => {
    if (e.source !== frame.contentWindow || e.origin !== location.origin || e.data?.from !== 'style-preview') return; const d = e.data;
    if (d.ready) place().catch((x) => { note.textContent = x.message; }); if (d.drawn) note.hidden = true; if (d.picture) onPicture?.(d.picture);
    if (d.error) { note.hidden = false; note.textContent = /webgl/i.test(d.error) ? 'Peramban ini tidak bisa menggambar 3D. Nyalakan akselerasi grafis di setelannya.' : d.error; }
  };
  const warn = (e) => { if (changed()) e.preventDefault(); };
  addEventListener('message', hear); addEventListener('beforeunload', warn); cleanup = () => { removeEventListener('message', hear); removeEventListener('beforeunload', warn); };
  const moods = h('div', { class: 'gaya-suasana', role: 'group', 'aria-label': 'Suasana' }, Object.entries(MOOD_NAMES).map(([k, n]) => h('button', { 'aria-pressed': String(styleView.mood === k), onclick: guarded(async (e) => { styleView.mood = k; for (const b of moods.children) b.setAttribute('aria-pressed', String(b === e.currentTarget)); await place(); }) }, n)));
  const places = h('select', { 'aria-label': 'Tempat contoh', onchange: guarded(async () => { styleView.place = places.value; await place(); }) }, D.places.map((p) => h('option', { value: p.id, selected: p.id === styleView.place }, p.name)));
  const compare = h('button', { class: 'tombol kecil', 'aria-pressed': 'false', onclick: () => { original = !original; compare.setAttribute('aria-pressed', String(original)); compare.textContent = original ? 'Lihat ubahanmu' : 'Lihat asli'; show(); } }, 'Lihat asli');
  // ---- settings
  const inputs = new Map(), set = (key, v, remember = true) => { if (remember) past.push({ ...now }); now[key] = v; if (original) compare.click(); styleDrafts.set(id, { ...now }); inputs.get(key)?.(); show(); refresh(); };
  const undo = h('button', { class: 'tautan', onclick: () => { Object.assign(now, past.pop()); styleDrafts.set(id, { ...now }); for (const f of inputs.values()) f(); show(); refresh(); } }, 'Urungkan');
  const reset = h('button', { class: 'tautan', onclick: () => { past.push({ ...now }); Object.assign(now, D.values); styleDrafts.delete(id); for (const f of inputs.values()) f(); show(); refresh(); } }, 'Kembalikan semua');
  const row = (k) => {
    const label = `g-${k.key.replace('.', '-')}`;
    if (k.kind === 'color') {
      const pick = h('input', { type: 'color', id: label, value: now[k.key], onchange: () => set(k.key, pick.value) }), dots = h('div', { class: 'gaya-cat' }, k.presets.map((c) => h('button', { 'aria-label': `${k.name} ${c}`, 'data-warna': c, onclick: () => set(k.key, c) })), pick);
      for (const b of dots.querySelectorAll('[data-warna]')) b.style.background = b.dataset.warna;
      inputs.set(k.key, () => { pick.value = now[k.key]; for (const b of dots.querySelectorAll('[data-warna]')) b.setAttribute('aria-pressed', String(b.dataset.warna === now[k.key])); }); inputs.get(k.key)();
      return h('div', { class: 'gaya-atur' }, h('label', { for: label }, k.name), dots);
    }
    let before = null; // one undo step per drag, not one per pixel
    const range = h('input', { type: 'range', id: label, min: k.min, max: k.max, step: k.step, oninput: () => { if (!before) past.push((before = { ...now })); set(k.key, +range.value, false); }, onchange: () => { before = null; } });
    const words = () => { const p = (now[k.key] - k.min) / (k.max - k.min); return p <= 0.02 ? k.low : p >= 0.98 ? k.high : `${Math.round(p * 100)} dari 100`; };
    inputs.set(k.key, () => { range.value = now[k.key]; range.setAttribute('aria-valuetext', words()); }); inputs.get(k.key)();
    return h('div', { class: 'gaya-atur' }, h('label', { for: label }, k.name), range, h('div', { class: 'gaya-ujung', 'aria-hidden': 'true' }, h('span', {}, k.low), h('span', {}, k.high)));
  };
  const wish = h('input', { type: 'text', id: 'gayaKata', maxlength: '300', placeholder: 'Misalnya: lebih dingin, seperti komik cetak' });
  const words = D.llm && h('form', { class: 'gaya-kata', onsubmit: guarded(async () => { if (!wish.value.trim()) return wish.focus(); const b = words.querySelector('button'); b.textContent = 'Mengatur…'; b.disabled = true; try { const r = await request('/api/styles/suggest', { id, values: now, words: wish.value }); past.push({ ...now }); Object.assign(now, r.values); styleDrafts.set(id, { ...now }); for (const f of inputs.values()) f(); show(); refresh(); toast([r.why, r.cost && `Biaya ${rupiah(r.cost)}`].filter(Boolean).join(' ')); } finally { b.textContent = 'Atur'; b.disabled = false; } }) },
    h('label', { for: 'gayaKata' }, 'Mau seperti apa?'), h('div', {}, wish, h('button', { class: 'tombol' }, 'Atur')));
  const groups = h('div', { class: 'gaya-grup' });
  const drawGroups = () => { inputs.clear(); const names = [...new Set(D.settings.map((k) => k.group))]; groups.replaceChildren(...names.map((n) => h('section', {}, h('h2', {}, n), D.settings.filter((k) => k.group === n && (!k.full || isFull())).map(row)))); };
  // ---- saving
  const picture = () => new Promise((done) => { const t = setTimeout(() => { onPicture = null; done(''); }, 4000); onPicture = (p) => { clearTimeout(t); onPicture = null; done(p); }; say({ picture: true }); });
  const store = async (name, replace) => { if (original) { compare.click(); await new Promise((r) => setTimeout(r, 400)); } const r = await request('/api/styles/save', { from: id, name, values: now, replace, picture: await picture() }); styleDrafts.delete(id); toast(r.new_version ? 'Tersimpan. Video lama tetap memakai versi sebelumnya' : 'Gaya tersimpan'); if (r.id === id) await showStyleEditor(id); else location.hash = `#/gaya/${r.id}`; };
  const askName = () => {
    const name = h('input', { type: 'text', id: 'gayaNama', maxlength: '40', value: D.own ? `${D.name} 2` : `${D.name} versiku` }), dialog = h('dialog', { 'aria-label': 'Simpan gaya baru', onclose: () => dialog.remove() }, h('form', { class: 'gaya-simpan', onsubmit: guarded(async () => { if (!name.value.trim()) return name.focus(); await store(name.value, false); dialog.close(); }) }, h('h2', {}, 'Simpan gaya baru'), h('label', { for: 'gayaNama' }, 'Nama gaya'), name, h('div', { class: 'baris-form' }, h('button', { class: 'tombol utama' }, 'Simpan gaya'), h('button', { class: 'tautan', type: 'button', onclick: () => dialog.close() }, 'Batal'))));
    document.body.append(dialog); dialog.showModal(); name.select();
  };
  const bar = h('div', { class: 'gaya-bilah' });
  function refresh() {
    const c = changed(); undo.hidden = !past.length; reset.hidden = !c;
    bar.replaceChildren(...[c && D.own && h('button', { class: 'tombol utama', onclick: guarded(() => store(D.name, true)) }, 'Simpan perubahan'), c && h('button', { class: `tombol${D.own ? '' : ' utama'}`, onclick: askName }, 'Simpan sebagai gaya baru'),
      !c && !isDefault && h('button', { class: 'tombol utama', onclick: guarded(async () => { await request('/api/styles/default', { id }); isDefault = true; toast(`Video baru akan memakai gaya ${D.name}`); refresh(); }) }, 'Pakai untuk video baru'),
      !c && isDefault && h('p', { class: 'redup' }, 'Gaya ini dipakai untuk video baru.'),
      !c && D.own && !D.used && h('button', { class: 'tautan', onclick: guarded(async () => { if (!confirm(`Hapus gaya ${D.name}?`)) return; await request('/api/styles/delete', { id }); toast('Gaya dihapus'); location.hash = '#/gaya'; }) }, 'Hapus gaya'), undo, reset].filter(Boolean));
  }
  refreshMode = drawGroups; drawGroups(); refresh();
  main.replaceChildren(h('div', { class: 'lebar gaya-satu' },
    h('div', { class: 'gaya-contoh' }, h('div', { class: 'gaya-layar' }, frame, note), h('div', { class: 'gaya-pilih' }, moods, places, compare)),
    h('div', { class: 'gaya-setelan' }, h('a', { class: 'kembali', href: '#/gaya' }, 'Semua gaya'), h('h1', {}, D.name), D.note && h('p', { class: 'redup' }, D.note),
      D.used_by.length > 0 && h('p', { class: 'redup kecil' }, `Dipakai di ${D.used_by.slice(0, 3).map((v) => v.title).join(', ')}${D.used_by.length > 3 ? ` dan ${D.used_by.length - 3} lainnya` : ''}.`), words, groups, bar)));
}

/** Dialog that changes the look of one video. Called from the video page like chooseMusic. */
async function chooseStyle(id, current, onDone) {
  const D = await request('/api/styles'); let chosen = '';
  const apply = h('button', { class: 'tombol utama', disabled: true, onclick: guarded(async () => { const r = await request(`/api/video/${id}/style`, { style: chosen }); dialog.close(); toast(r.redraw ? 'Gaya diganti. Gambarnya sedang dibuat ulang' : 'Gaya diganti'); await onDone?.(); }) }, 'Pakai gaya ini');
  const dialog = h('dialog', { class: 'gaya-dialog', 'aria-label': 'Ganti gaya', onclose: () => dialog.remove() }, h('h2', {}, 'Ganti gaya'),
    h('p', { class: 'redup' }, `Sekarang: ${current || 'belum ada'}. Cerita dan suaranya tetap. Gambar yang sudah jadi dibuat ulang tanpa biaya, lalu kamu tinjau lagi.`),
    h('ul', { class: 'gaya-kisi' }, D.styles.map((s) => h('li', {}, h('label', {}, h('input', { type: 'radio', name: 'style', value: s.id, disabled: s.name === current, onchange: () => { chosen = s.id; apply.disabled = false; } }), styleImage(s), h('b', {}, s.name), h('span', { class: 'redup kecil' }, s.name === current ? 'Dipakai sekarang' : s.note))))),
    h('div', { class: 'baris-form' }, apply, h('button', { class: 'tautan', onclick: () => dialog.close() }, 'Batal'), h('a', { class: 'tautan', href: '#/gaya', onclick: () => dialog.close() }, 'Ubah atau buat gaya')));
  document.body.append(dialog); dialog.showModal();
}
PAGES.push([/^\/gaya$/, showStyles], [/^\/gaya\/([a-z0-9_]+@\d+)$/, showStyleEditor]);
