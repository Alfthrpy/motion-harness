# ADR-006: sutradara bertahap dengan skema JSON, tanpa framework agen
Status: diterima (2027-01-02)

## Konteks
Agen bebas (satu obrolan dengan alat) menghabiskan langkahnya tanpa video. Dari tujuh jejak: 11 sampai 29 kali menulis ulang arahan, 5 sampai 14 kali merekam suara, dan dua berhenti dengan "langkah habis". Sebabnya empat: nama yang dikarang, keadaan dunia yang dilupakan (siapa memegang apa), ruang yang ditebak tanpa melihat, dan render yang ditahan sampai laporan mata bersih.

## Pilihan
| Pilihan | Menghapus sebab yang mana | Putusan |
|---|---|---|
| Skema JSON ketat dari penyedia | nama karangan | **dipakai**. Diuji di Kenari: Ember patuh pada skema 20 baris dengan pilihan berbeda tiap baris, 5,7 detik |
| LangGraph dan sejenisnya | tidak ada. Mengatur urutan tahap, padahal urutannya lurus | tidak |
| Instructor, Pydantic AI | nama karangan, lewat meminta ulang | tidak; skema ketat mencegahnya sebelum terjadi |
| OR-Tools CP-SAT | posisi dan kamera | tidak. Aturannya baru diketahui setelah diukur mesin 3D, dan kemungkinannya sedikit: pencarian biasa cukup |
| Model yang lebih mahal | sebagian | tidak; produk ini untuk model murah |

## Keputusan
`stage/director.py`: tahap tetap, dunia disimulasikan kode, posisi dan bidikan dicari dengan mengukur. Tanpa dependensi baru.

## Akibat
- Drama bertokoh tidak lagi memakai obrolan panjang. Bentuk lain tetap memakai agen bebas.
- Mutu geometri bergantung pada pemeriksa. Cacat yang tidak terukur tetap lolos sampai mata atau pemilik melihatnya.
- DeepSeek lewat Kenari menggantung lebih dari dua menit pada skema besar yang sama; belum bisa dipakai untuk peran ini.
