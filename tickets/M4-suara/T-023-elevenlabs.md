---
id: T-023
judul: Penyedia ElevenLabs cukup dengan API key
milestone: M4
spec: SPEC-007
butuh: T-022
status: todo
---
# T-023: Penyedia ElevenLabs cukup dengan API key

Spec: [SPEC-007 Suara dan waktu](../../specs/M4-suara/SPEC-007-suara-dan-waktu.md)

## Kriteria selesai
- [ ] Pengguna hanya mengisi `.env`; `suara periksa` membedakan kunci kosong, salah, dan kuota habis
- [ ] Waktu kata dirakit dari waktu per karakter dan diuji pada bahasa Indonesia, angka, serta singkatan
- [ ] Jumlah karakter tampil sebelum panggilan; batas biaya menghentikan proses
- [ ] Tes memastikan nilai kunci tidak muncul di log, galat, cache, atau jawaban alat
- [ ] Gagal di tengah tidak berpindah penyedia
- [ ] Izin komersial dan syarat paket dicatat

## Bukti
Belum ada.
