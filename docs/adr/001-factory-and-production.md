# ADR-001: pisahkan pabrik dari produksi
Status: diusulkan, menunggu persetujuan pemilik

## Konteks
Model murah diperkirakan lemah membuat set 3D, menjaga tokoh tetap sama, dan menentukan gaya. Hasil generik tidak diterima.

## Keputusan
- **Pabrik** membuat kitab gaya, tokoh, set, dan properti. Boleh lambat, boleh memakai model kuat, dan perlu persetujuan pemilik.
- **Produksi** memakai hasil pabrik untuk membuat video dengan model murah.
- Aset yang disetujui diberi versi dan tidak diubah di tempat.

## Akibat
- Biaya dan perhatian terpusat di awal, lalu dipakai ulang.
- Keragaman tidak boleh mentok di isi pustaka. Jalan keluarnya SPEC-011.
