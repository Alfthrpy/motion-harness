---
id: T-022
judul: Kontrak penyedia dan dalang
milestone: M4
spec: SPEC-007
butuh: T-001
status: tinjau
---
# T-022: Kontrak penyedia dan dalang

Spec: [SPEC-007 Suara dan waktu](../../specs/M4-voice/SPEC-007-voice-and-timing.md)

## Kriteria selesai
- [x] dalang mengembalikan waktu kata memakai kata naskah asli
- [ ] **[pemilik]** Ketepatan waktu kata diukur terhadap penandaan manual pada minimal 20 kalimat
- [x] Cache mencegah pembuatan ulang untuk baris yang sama

## Bukti
- Kata naskah asli dipertahankan, termasuk angka dan singkatan. Cache diuji di `tests/py/test_voice.py`.
- Pada 152 kata sintetis: awal kata median 5 ms, p90 168 ms. Penandaan manual oleh manusia belum ada.
