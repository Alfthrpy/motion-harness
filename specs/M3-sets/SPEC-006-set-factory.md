---
id: SPEC-006
judul: Pabrik set
milestone: M3
status: draf
---
# SPEC-006: Pabrik set

Set dibuat dengan menulis hubungan, bukan koordinat.

## Alur
1. Agen menulis denah: fungsi ruang, zona, benda, dan hubungan (`di_atas`, `menghadap`, `menempel_dinding`, `dekat`, `jalur_bebas`).
2. Kode mencari posisi yang memenuhi semuanya, lalu melaporkan hubungan yang mustahil beserta penyebabnya.
3. Blender merakit, memberi bahan dari kitab gaya, memanggang cahaya, dan mengekspor GLB.
4. Agen menerima foto dari titik kamera baku dan denah atas, lalu memperbaiki.

## Isi paket set
GLB, peta cahaya per suasana, titik berdiri tokoh, titik duduk, titik pegang, jalur jalan, posisi kamera aman, sumber suara ruangan, catatan lisensi.

## Aturan
- Satuan meter. Ukuran benda diperiksa terhadap tinggi tokoh.
- Modul dasar: dinding, lantai, jendela, pintu, perabot, tanaman, papan, layar. Modul baru boleh dibuat dengan alur yang sama.
- Ada latar depan, tengah, dan belakang, serta tanda bahwa tempat itu dipakai orang. Ruang rapi kosong dianggap belum selesai.
- Set terbuka dan non-ruangan (jalan, hutan, angkasa, abstrak) memakai kontrak paket yang sama.
- Model 3D dari luar boleh bila lisensinya tercatat dan bahannya diganti agar sesuai kitab gaya.
