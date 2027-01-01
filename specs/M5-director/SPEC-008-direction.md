---
id: SPEC-008
judul: Bahasa arahan
milestone: M5
status: draf
---
# SPEC-008: Bahasa arahan

Format yang ditulis agen untuk satu video. Dirancang agar model kecil bisa menulisnya dengan benar.

## Contoh
```json
{"gaya": "utama@1", "set": "warkop@2", "suasana": "sore", "suara": "dalang",
 "tokoh": ["raka@1", "sari@1"],
 "adegan": [{"niat": "Raka pura-pura santai, Sari curiga",
   "baris": [{"tokoh": "raka", "teks": "Lho, kok sudah pulang?", "emosi": "kaget",
     "kamera": "dekat_raka",
     "aksi": [{"siapa": "raka", "lakukan": "nengok", "ke": "sari", "pada_kata": "pulang"},
              {"siapa": "sari", "lakukan": "taruh", "benda": "tas", "sesudah_kata": "pulang"}]}]}]}
```

## Aturan
- Skema datar, nilai pendek. Selain `tokoh` dan `teks`, semuanya opsional dan punya bawaan yang wajar.
- Waktu hanya lewat `pada_kata`, `sebelum_kata`, `sesudah_kata`, atau `jeda`. Kata yang muncul dua kali ditulis `pulang#2`.
- `lakukan` boleh berisi nama siap pakai, rangkaian, atau modul kode buatan agen (SPEC-011).
- Adegan tanpa dialog didukung dengan `durasi` atau mengikuti aksi.
- Aset selalu memakai versi, misalnya `raka@1`.

## Pemeriksa
- Mengumpulkan semua galat sekaligus, paling banyak 10 per putaran.
- Format galat: letak, masalah, pilihan terdekat. Contoh: `adegan[0].baris[2].aksi[0].pada_kata: "pulng" tidak ada di teks. Maksudmu "pulang"?`
- Nama yang tidak ada di pustaka: tawarkan yang mirip **dan** cara membuat yang baru.
- Membandingkan dialog dengan naskah pemilik; perbedaan ditolak (K-004).
