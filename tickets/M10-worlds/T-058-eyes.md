---
id: T-058
judul: Mata agen
milestone: M10
spec: SPEC-024
butuh: T-057
status: tinjau
---
# T-058: Mata agen

Spec: [SPEC-024 Mata agen](../../specs/M10-worlds/SPEC-024-eyes.md)

## Kriteria selesai
- [x] Tanpa memilih apa pun, perilakunya sama seperti sebelumnya
- [x] `model`: agen melihat, memperbaiki, dan biayanya tercatat
- [x] `owner`: agen berhenti dengan pertanyaan di papan cerita, lalu lanjut dari jawabannya
- [x] Pilihan ada di Pengaturan dan per video
- [x] Dicoba pada gambar yang cacatnya diketahui, dan satu video nyata dibuat penuh oleh model
- [ ] **[pemilik]** Hasil dengan mata terasa lebih baik daripada tanpa mata

## Bukti
- `tests/py/test_eyes.py` (11 tes). Tampilan dicoba di Chromium, desktop dan ponsel.
- Cacat yang diketahui: pada "kenapa kopi bikin melek", mata menemukan dua label krem di atas krem yang lolos dari `check()`. Alarm palsu "kalimat terpotong" hilang setelah mata diberi tahu kata yang sudah terucap.
- Muse Ember 1.1 membuat "Kopi Pakai Mata" dari permintaan yang sama: laporan pertama diabaikan ([K-023](../../mistakes/K-023-eye-ignored-and-module-overwritten.md)); setelah ada penahan, gambarnya dibuat ulang dan keempat tulisan yang tertutup beres.
- Biaya video itu sekitar Rp1.500 (termasuk percobaan pertama yang gagal dan beberapa kali lihat untuk pengujian), dibanding Rp186 tanpa mata. Yang mahal bukan melihat (sekitar Rp126), melainkan menggambar ulang.
- Pemilik sebagai mata: agen berhenti dengan tiga pertanyaan, satu catatan dikerjakan, dijawab, lalu diserahkan lagi. Sekitar Rp290.
- Catatan pemilik yang kecil awalnya membuat agen menggambar ulang semuanya, karena ia mulai lagi tanpa kode lamanya. Sekarang `start()` memberinya kode itu; catatan berikutnya ("isi pintunya merah") mengubah tepat satu baris, Rp110.

## Belum
- Mata memeriksa gambar diam, bukan kehalusan gerak atau suara.
- Jumlah contoh masih satu video per pilihan, jadi belum terukur seberapa sering mata keliru.
