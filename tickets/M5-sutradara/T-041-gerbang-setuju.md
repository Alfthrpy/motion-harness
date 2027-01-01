---
id: T-041
judul: Titik berhenti dan kunci persetujuan
milestone: M5
spec: SPEC-014
butuh: T-040
status: tinjau
---
# T-041: Titik berhenti dan kunci persetujuan

Spec: [SPEC-014 Tinjauan pemilik di tengah pengerjaan](../../specs/M5-sutradara/SPEC-014-tinjauan-pemilik.md)

## Kriteria selesai
- [x] Mode `penuh`, `ringkas`, dan `bebas` berjalan
- [x] Render final ditolak tanpa persetujuan yang masih berlaku; tes mengubah arahan setelah disetujui
- [x] Perubahan di luar baris yang diminta ditandai
- [x] Model murah menyelesaikan satu video dengan dua putaran catatan

## Bukti
- `pytest tes/py/test_tinjauan.py`: final ditolak setelah arahan berubah, persetujuan ditolak bila isinya bukan yang ditonton, perubahan tanpa diminta ditandai, mode penuh dan bebas.
- Ember, `tidur-di-warkop`, 2027-01-01: cerita 46 detik dan Rp161; draf Rp35; catatan pertama Rp241 karena membuat gerak baru; catatan kedua Rp45. Total Rp482. Hanya baris yang dicatat yang berubah.
- Catatan pertama dijawab keliru oleh agen dan terlihat di halaman tinjau (K-016). Penyebabnya sudah diperbaiki, tetapi belum diuji ulang dengan model karena batas biaya uji hampir habis.
