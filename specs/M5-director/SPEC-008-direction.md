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
{"style": "utama@1", "set": "warkop@2", "mood": "evening", "voice": "dalang",
 "characters": ["raka@1", "sari@1"],
 "scenes": [{"intent": "Raka pura-pura santai, Sari curiga",
   "lines": [{"character": "raka", "text": "Lho, kok sudah pulang?", "emotion": "surprised",
     "camera": "close_raka",
     "actions": [{"who": "raka", "do": "look", "to": "sari", "on_word": "pulang"},
              {"who": "sari", "do": "put", "prop": "tas", "after_word": "pulang"}]}]}]}
```

## Aturan
- Skema datar, nilai pendek. Selain `characters` dan `text`, semuanya opsional dan punya bawaan yang wajar.
- Waktu hanya lewat `on_word`, `before_word`, `after_word`, atau `gap`. Kata yang muncul dua kali ditulis `pulang#2`.
- `do` boleh berisi nama siap pakai, rangkaian, atau modul kode buatan agen (SPEC-011).
- Adegan tanpa dialog didukung dengan `total_duration` atau mengikuti aksi.
- Aset selalu memakai versi, misalnya `raka@1`.

## Pemeriksa
- Mengumpulkan semua galat sekaligus, paling banyak 10 per putaran.
- Format galat: letak, masalah, pilihan terdekat. Contoh: `scenes[0].lines[2].actions[0].on_word: "pulng" tidak ada di teks. Maksudmu "pulang"?`
- Nama yang tidak ada di pustaka: tawarkan yang mirip **dan** cara membuat yang baru.
- Membandingkan dialog dengan naskah pemilik; perbedaan ditolak (K-004).
