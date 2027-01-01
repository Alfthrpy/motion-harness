---
id: T-043
judul: Uji buta sumber musik
milestone: M4
spec: SPEC-015
butuh: T-026
status: doing
---
# T-043: Uji buta sumber musik

Spec: [SPEC-015 Musik latar](../../specs/M4-voice/SPEC-015-music.md)

## Kriteria selesai
- [ ] Satu video yang sama memakai musik lama, tanpa musik, pustaka, lagu dari sampel, dan model musik
- [x] Asal dan lisensi tiap contoh diperiksa dari sumber aslinya dan dicatat
- [ ] **[pemilik]** Memilih lewat uji buta beserta alasannya
- [x] Sumber bawaan ditulis di ADR

## Bukti
- Video `kopi-utang` dengan musik lama, tanpa musik, dan lagu dari sampel: `out/music/kopi-utang-{lama,tanpa,baru}.mp4`. Pustaka rekaman dan model musik belum ikut diadu, jadi kriteria pertama belum dicentang.
- Kedua kumpulan sampel berlisensi CC0, dibaca dari repo aslinya pada commit yang dikunci ([assets/SOURCES.md](../../assets/SOURCES.md)).
- [ADR-005](../../docs/adr/005-music-source.md).
