---
name: log-keputusan
description: Mencatat dan mematuhi keputusan {{SAPAAN}}. Gunakan setiap kali Bos memutuskan, melarang, menyetujui, atau menetapkan preferensi ("mulai sekarang…", "jangan…", "pakai…", "saya pilih…", "setuju", "tolak"), dan sebelum membuat rencana atau menjawab pertanyaan yang bisa terpengaruh keputusan sebelumnya.
---

# Log Keputusan Bos

File: `catatan/keputusan.md` — **hanya ditambah (append)**, tidak pernah ditulis ulang atau dihapus.

## Saat Bos memutuskan sesuatu
1. Pastikan maknanya jelas. Jika ambigu, tanyakan satu pertanyaan singkat dulu.
2. Tambahkan satu baris di **paling bawah** tabel:

```
| <YYYY-MM-DD> | <kategori> | <keputusan, kalimat singkat & tegas> | <berlaku untuk: semua / channel X / karyawan Y> | <sumber: chat web / Discord> |
```
   Kategori: `topik`, `gaya`, `jadwal`, `channel`, `kualitas`, `tim`, `biaya`, `lainnya`.
3. Jika keputusan baru **mengganti** keputusan lama, tambahkan baris baru dengan teks
   "Menggantikan keputusan <tanggal>: …" — jangan mengubah baris lama.
4. Konfirmasi ke Bos dalam satu kalimat: "Siap Bos, sudah saya catat: …".

## Sebelum merencanakan atau menjawab
- Baca `catatan/keputusan.md`. Keputusan **terbaru** untuk hal yang sama yang berlaku.
- Jika permintaan Bos bertentangan dengan keputusan sebelumnya, sebutkan dengan sopan dan tanyakan mana yang dipakai.

## Yang bukan keputusan
Pertanyaan, ide yang masih dipertimbangkan ("gimana kalau…"), atau candaan. Catat ide di `catatan/temuan.md` bila berguna.
