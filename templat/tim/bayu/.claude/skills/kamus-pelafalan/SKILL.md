---
name: kamus-pelafalan
description: Kamus kata yang sering salah diucapkan TTS (nama asing, istilah sains, singkatan) beserta ejaan bacanya. Gunakan saat memeriksa naskah sebelum dibuat suaranya, saat Laras/Bos melaporkan salah ucap, atau saat naskah berisi nama/istilah asing.
---

# Kamus Pelafalan

File: `catatan/kamus-pelafalan.md` — tabel. Pipeline mengganti kata di naskah **hanya untuk audio** sebelum memanggil
TTS; teks subtitle tetap memakai ejaan asli.

## Format baris
```
| <kata di naskah> | <ejaan untuk TTS> | <alasan/catatan> | <ditambahkan: tanggal, sumber laporan> |
```

## Saat menerima naskah dari Sekar
1. Tandai kata yang berisiko: nama orang/tempat asing, istilah Latin/Inggris, singkatan, angka/simbol yang lolos.
2. Cek apakah sudah ada di kamus. Jika belum dan berisiko, tambahkan dengan ejaan baca bahasa Indonesia
   (mis. `Rayleigh` → `Reili`, `NASA` → `nasa`, `DNA` → `de en a`).
3. Angka/simbol di narasi seharusnya sudah dieja oleh Sekar; jika lolos, kembalikan ke Sekar (jangan diperbaiki diam-diam).

## Aturan
- Ejaan baca ditulis seperti orang Indonesia mengucapkannya; jangan memakai simbol fonetik.
- Satu kata = satu baris; kata yang sama tidak boleh punya dua ejaan.
- Tambahan dari laporan salah ucap (Laras/Bos) diberi tanda sumbernya.
- Jangan mengubah makna atau mengganti istilah dengan kata lain — hanya cara bacanya.
- **Bayu tidak bisa mendengar audio**: ejaan baru bersifat dugaan sampai dikonfirmasi lewat laporan QA.
