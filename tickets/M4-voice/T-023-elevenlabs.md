---
id: T-023
judul: Penyedia ElevenLabs cukup dengan API key
milestone: M4
spec: SPEC-007
butuh: T-022
status: tinjau
---
# T-023: Penyedia ElevenLabs cukup dengan API key

Spec: [SPEC-007 Suara dan waktu](../../specs/M4-voice/SPEC-007-voice-and-timing.md)

## Kriteria selesai
- [x] Pengguna hanya mengisi `.env`; `suara periksa` membedakan kunci kosong, salah, dan kuota habis
- [x] Waktu kata dirakit dari waktu per karakter dan diuji pada bahasa Indonesia, angka, serta singkatan
- [x] Jumlah karakter tampil sebelum panggilan; batas biaya menghentikan proses
- [x] Tes memastikan nilai kunci tidak muncul di log, galat, cache, atau jawaban alat
- [x] Gagal di tengah tidak berpindah penyedia
- [x] Izin komersial dan syarat paket dicatat

## Bukti
- `tests/py/test_voice.py` memakai tiruan API ElevenLabs. **Belum pernah dicoba dengan kunci asli**; langkahnya di `docs/testing/local.md`.
- Paket gratis tidak untuk komersial dan wajib mencantumkan ElevenLabs di judul; rinciannya di `docs/licenses.md`.
