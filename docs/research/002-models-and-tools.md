# Riset 002: model dan alat
Diperiksa 2027-01-01. Harga berubah; periksa ulang sebelum dipakai menghitung.

## Model (OpenRouter, dolar per sejuta token)
| Model | Masuk | Keluar | Menerima |
|---|---|---|---|
| `deepseek/deepseek-v4.1-flash-1214` | 0,022 | 0,09 | teks, gambar |
| `meta/muse-ember-1.1` | 0,07 | 0,35 | teks, gambar, video, audio, file |
| `meta/muse-spark-1.3` | 1,25 | 4,25 | teks, gambar, video, file |
| `meta/muse-wonder` | 4,00 | 20,00 | teks, gambar, video, audio, file |

Semua di atas tercatat mendukung tool dan keluaran terstruktur. Kemampuan membuat adegan sudah diuji lewat Kenari; lihat [ADR-004](../adr/004-model-per-peran.md).

### Kenari (dipakai proyek ini, rupiah per sejuta token)
| Model | Masuk | Keluar | Menerima |
|---|---|---|---|
| DeepSeek v4.1 flash | 1.625 | 3.000 | teks |
| Muse Ember 1.1 | 1.500 | 5.500 | teks, gambar, PDF |

Ember lewat Kenari tidak menerima video atau audio, jadi penonton memakai potongan frame.

## Model di Blender (klaim makalah)
- [BlenderGym](https://arxiv.org/abs/2504.01786): kegagalan sering berasal dari salah sintaks, salah API Blender, dan salah menerjemahkan beda visual menjadi kode.
- [SceneCraft](https://arxiv.org/abs/2403.01248): menulis hubungan antar benda, lalu kode mencari posisinya. Ini dasar SPEC-006.
- Tidak ditemukan uji Blender untuk Muse Ember 1.1.

## Alat video berbasis web
| Alat | Lisensi | Catatan |
|---|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Apache 2.0 | Dibuat untuk agen; dukungan Three.js belum dipastikan |
| [Remotion](https://www.remotion.dev/docs/license/faq) | Gratis sampai 3 orang, berbayar di atasnya | Periksa syaratnya lagi sebelum rilis |

## dalang (lokal)
Repo: [Alfthrpy/dalang](https://github.com/Alfthrpy/dalang), commit yang dibaca `6a1fd74`.
- Kode MIT; bobot Supertonic 3 memakai OpenRAIL-M.
- 10 suara, maksimal 20 baris per panggilan, maksimal 300 karakter per baris.
- `speak` belum mengembalikan waktu kata. `Judge.transcribe_all` sudah menghitungnya secara internal.

## ElevenLabs (awan, berbayar)
- [Endpoint dengan waktu](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps): `POST /v1/text-to-speech/{voice_id}/with-timestamps` mengembalikan audio dan waktu **per karakter**. Waktu kata bisa dirakit dari situ tanpa Whisper.
- `seed` hanya diusahakan sama, tidak dijamin. Karena itu audio harus disimpan di cache, bukan dibuat ulang.
- Belum dipastikan: perilaku endpoint ini untuk bahasa Indonesia dan model v3, harga, serta izin komersial tiap paket.
