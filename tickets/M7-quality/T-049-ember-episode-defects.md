---
id: T-049
judul: Perbaiki cacat yang lolos dari pemeriksa
milestone: M7
spec: SPEC-012
butuh: T-035
status: todo
---
# T-049: Perbaiki cacat yang lolos dari pemeriksa

Spec: [SPEC-012 Pemeriksaan mutu](../../specs/M7-quality/SPEC-012-quality-checks.md)

Daftar, penyebab, dan urutannya: [docs/defects/episode-ember.md](../../docs/defects/episode-ember.md).

## Kriteria selesai
- [ ] Pemeriksa menangkap K1 sampai K6, B2, dan B4 pada arahan episode-ember yang sekarang
- [x] Arahan baru yang menghapus aksi cerita ditolak (H2)
- [ ] Semua cacat tingkat A hilang dari render ulang episode yang sama, naskah tidak berubah
- [ ] Tiap perbaikan mesin punya tes dan baris di `mistakes/`

## Bukti
Status per nomor ada di dokumen cacat. H2: `test_aksi_cerita_tidak_boleh_hilang_diam_diam`. Render ulang belum dibuat.
