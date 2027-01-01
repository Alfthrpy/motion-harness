---
id: SPEC-001
judul: Uji gerbang
milestone: M0
status: draf
---
# SPEC-001: Uji gerbang

Menjawab pertanyaan yang bisa menggagalkan seluruh proyek, sebelum membangun di atasnya. Kode uji boleh dibuang; jawabannya tidak.

## Pertanyaan
1. **Nengok:** apakah kepala 2D yang dihitung dari sudut terlihat hidup saat bergerak di ruang 3D?
2. **Renderer:** Three.js dengan cahaya panggang, atau Blender EEVEE langsung?
3. **Model:** sejauh mana DeepSeek v4.1 Flash dan Muse Ember 1.1 bisa mengarahkan, menulis kode gerak, menyusun set, dan mengkritik video?
4. **Gaya:** arah visual mana yang dipilih pemilik?

## Uji nengok
- Kepala bergerak kiri, kanan, atas, bawah, dan kembali, termasuk sudut ekstrem.
- Fitur wajah menempel pada bola semu. Telinga dan rambut samping muncul bertahap, tanpa loncatan gambar.
- Mata mendahului kepala, kedip di awal gerak, rambut menyusul.
- Satu gerakan yang tidak disediakan ikut dibuat, untuk menguji kelonggaran fondasi.

## Uji model
Minimal 10 tugas per peran, dijalankan 3 kali. Catat: berhasil tanpa bantuan, jumlah perbaikan, token, biaya, dan waktu. Simpan keluaran mentahnya.

## Keputusan gerbang
- Nengok ditolak pemilik setelah 3 putaran perbaikan: berhenti, tinjau ulang pendekatan tokoh.
- Model murah gagal menulis kode gerak: tingkat 3 di SPEC-011 memakai model kuat secara bawaan.
- Semua angka target di milestone berikutnya dikunci setelah hasil ini.
