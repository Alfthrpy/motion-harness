---
id: SPEC-024
judul: Mata agen
milestone: M10
status: draf
---
# SPEC-024: Mata agen

Agen menulis arahan dan kode gambar, tetapi tidak melihat hasilnya. Pemeriksa kode menemukan teks bertumpuk dan wajah terpotong, bukan gagang cangkir yang lepas. Siapa yang melihat adalah pilihan pemilik, dan boleh tidak ada.

## Pilihan
| `eyes` | Yang melihat | Cara kerja | Biaya |
|---|---|---|---|
| `none` (bawaan) | Tidak ada | `check()` saja, seperti sebelumnya | 0 |
| `model` | Model yang bisa membaca gambar | Agen memanggil `look()`, mendapat laporan tertulis per panel, lalu memperbaiki | Sekitar Rp12 sampai Rp21 sekali lihat satu video dengan Muse Ember 1.1, diukur 2027-01-02 |
| `owner` | Pemilik | Agen berhenti di papan cerita dengan pertanyaan; pemilik menjawab lewat catatan | 0 |

Bawaan untuk video baru diatur di Pengaturan (`STAGE_EYES`), dan bisa diganti per video di Mode lengkap.

## Aturan
- Pelihat hanya melaporkan yang tampak: terpotong, tertutup, bentuk salah, tidak terbaca, tidak cocok dengan kalimatnya. Ia tidak menilai bagus atau jelek (aturan 7).
- Model pelihat boleh berbeda dari model penulis (`LLM_VISION_MODEL`). Kosong berarti model yang sama.
- Laporan model bisa salah. Agen boleh mengabaikan temuan yang bertentangan dengan arahannya, dan tidak mengubah naskah pemilik karenanya.
- Render draf ditahan sekali bila laporan terakhir masih menyebut masalah atau gambar berubah sejak dilihat. Agen boleh bersikeras, karena mata bisa keliru.
- Modul yang dipakai video lain tidak boleh ditimpa.
- Paling banyak delapan kali lihat di antara dua giliran pemilik, dan biayanya masuk batas biaya video.
- Bila penglihatan gagal, pekerjaan lanjut tanpa mata dan pemilik diberi tahu di catatan kerja agen.
- `owner` menambah tahap papan cerita pada mode apa pun, termasuk `free`. Papan berisi tiga gambar per baris, karena gerak tidak terlihat dari satu gambar.
- Agen lewat MCP yang bisa melihat gambar tetap memakai `preview()`.
- Gambar hanya dikirim ke penyedia LLM yang dipilih pemilik, dan hanya pada `model`.
