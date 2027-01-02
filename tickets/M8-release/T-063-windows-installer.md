---
id: T-063
judul: Pemasang Windows dan rilis pertama
milestone: M8
spec: SPEC-026
butuh: T-062
status: tinjau
---
# T-063: Pemasang Windows dan rilis pertama

Spec: [SPEC-026 Pemasang Windows](../../specs/M8-release/SPEC-026-windows-installer.md)

## Kriteria selesai
- [x] `.exe` dibangun otomatis dari tag
- [x] Di Windows bersih: pasang, buka, buat video pendek, copot, dan video pemilik tetap ada
- [x] Rilis ada di GitHub dengan catatan dan jumlah periksa
- [ ] **[lokal]** Dipasang dan membuat satu episode di PC pemilik
- [ ] **[pemilik]** Memilih lisensi repo

## Bukti
- GitHub Actions `windows-latest`, paket dicoba tanpa program dari luar dan di folder berspasi dan beraksen: pasang, buka (15 detik termasuk unduh model di jaringan cepat), lima detik video bersuara, pasang ulang, copot. Berkas pemilik tidak berubah.
- Tes di Windows: Python 351 lolos, 1 dilewati; JavaScript 97 lolos. Uji ini menemukan K-026.
- Rilis `v0.1.0` terbit (pra-rilis); berkas yang diunduh dari sana cocok dengan `SHA256SUMS.txt`.
- Belum dicoba: kartu grafis sungguhan, dan satu episode penuh dengan LLM di Windows.
- v0.1.1: laporan pertama dari pemakaian nyata di Windows, halaman video rusak karena gerak karangan (K-027).
