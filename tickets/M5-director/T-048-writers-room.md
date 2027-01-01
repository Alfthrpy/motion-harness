---
id: T-048
judul: Cerita berlapis yang ditulis model murah
milestone: M5
spec: SPEC-009
butuh: T-027
status: tinjau
---
# T-048: Cerita berlapis yang ditulis model murah

Spec: [SPEC-009 Cerita dan kamera](../../specs/M5-sutradara/SPEC-009-cerita-dan-kamera.md)

## Kriteria selesai
- [x] `alat/naskah.py` menulis beberapa versi, dibaca pembaca tanpa konteks, lalu direvisi dan diberi komedi
- [x] Naskah panjang sampai utuh ke agen sutradara dan tidak bisa berubah kata
- [x] Satu episode 150 detik, 5 adegan, 5 tokoh, ditulis dan disutradarai Muse Ember 1.1 sampai draf MP4
- [x] `alat/premis.py` mengadu banyak ide sebelum menulis, dan cerita pendek (`--detik` di bawah 90) tidak diberi aturan cerita panjang
- [ ] **[pemilik]** Ceritanya bisa diikuti dan lucu

## Bukti
- `video/episode-ember/naskah.txt` dan `arahan.json`; jejak di `docs/riset/uji-model/`.
- Tes: `test_naskah_lewat_nomor`, `test_naskah_panjang_sampai_utuh_ke_agen`.
- Tes: `test_premis_dengan_satu_kaki_patah_turun`, `test_cerita_pendek_tidak_mendapat_bentuk_cerita_panjang`.
- Cacat yang masih ada: [docs/cacat/episode-ember.md](../../docs/cacat/episode-ember.md).
