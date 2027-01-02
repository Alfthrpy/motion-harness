---
id: T-059
judul: Drama sebagai bawaan
milestone: M10
spec: SPEC-023
butuh: T-058
status: tinjau
---
# T-059: Drama sebagai bawaan

Keputusan pemilik 2027-01-02: fitur motion bebas dibiarkan dulu, kerja difokuskan ke drama tokoh 2D di ruang 3D.

## Kriteria selesai
- [x] Agen membuat drama bertokoh bila bentuknya tidak disebut; bentuk lain tetap bisa diminta
- [x] Satu episode sekitar semenit dibuat penuh oleh model murah dengan mata menyala
- [x] Cacat episode itu dicatat beserta sebabnya, dan yang berasal dari harness diperbaiki dengan tes
- [x] Episode kedua dengan cerita lain menunjukkan perbaikannya berlaku umum
- [ ] **[pemilik]** Ceritanya jelas sekali dengar, posisi dan gerak tokohnya terasa hidup

## Bukti
- Cacat dan perbaikannya: `docs/defects/episode-sakit-tanggal-satu.md`
- Tes: `tests/js/bed.test.js`, `tests/js/props.test.js`, `tests/py/test_set.py`, `tests/py/test_direction.py`
- Episode kedua: D1 sampai D9 tidak muncul lagi, tetapi ada cacat baru (D11 sampai D22); dua naskah sebelumnya dibuang. D10 dan D22 masih terbuka
- Catatan sesi: `logs/2027-01-02-06-drama-first.md`
