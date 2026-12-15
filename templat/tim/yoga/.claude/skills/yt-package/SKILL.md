---
name: yt-package
description: >-
  Menulis & memeriksa judul + teks thumbnail sebagai SATU pasangan untuk video panjang teater, dan judul
  untuk 2 Short babak, dalam bahasa Indonesia & Inggris. Pakai untuk "judul video panjang", "teks
  thumbnail", "judul Short babak", "CTR rendah", atau mengganti judul video yang sudah tayang.
---

# yt-package — judul + thumbnail sebagai satu kesatuan

Diadaptasi dari `yt-package` di youtube-agent-skill (MIT, lihat `ASAL.md`). Inti yang dipertahankan: judul dan
thumbnail adalah **satu** permukaan klik — bila thumbnail mengulang judul, separuh permukaan itu terbuang.
`pedoman.md` Yoga dan aturan `publikasi-youtube` berlaku di atas skill ini bila bertentangan.

## Apa yang dibuat per cerita (per bahasa)
| Unggahan | Judul | Thumbnail |
|---|---|---|
| Video panjang (16:9) | ✓ memuat **nama legenda/tokoh** (penonton datang dari pencarian: Konon 27 ribu views dari Pencarian) | ✓ teks ≤ 3 kata + arahan gambar |
| Short babak 1 | ✓ kejadian babak 1, nama tokoh | — (Short memakai bingkai video) |
| Short babak 2 | ✓ berbeda dari babak 1; tanpa "Bagian 2" di depan (boleh di akhir: "… (2/2)") | — |

Thumbnail video panjang bisa diunggah dengan izin token sekarang (rencana teater serial).

## Aturan (dicek `cek_judul.py`)
- **≤ 60 karakter** (pencarian desktop memotong di sana); **40 karakter pertama** harus sudah memuat tokoh
  atau kejadian (beranda ponsel). Emoji di akhir judul seperti kebiasaan channel boleh.
- **Thumbnail tidak mengulang kata judul.** Kata berbeda, janji sama. ≤ 3 kata.
- **≤ 2 kata HURUF BESAR** di judul.
- Tidak memakai kata hampa (luar biasa, gila, heboh, rahasia, terbongkar, viral…) — ganti dengan tokoh, benda, kejadian.
- Video panjang wajib memuat nama legenda/tokoh (`--nama`).
- Penonton kedua ID dari Malaysia: hindari slang yang terlalu lokal. EN: hindari idiom yang hanya dimengerti di satu negara.

## Yang terbukti & yang tidak
Diuji 2026-11-19 pada 138 judul channel kita: skor judul repo asli (AUC 0,55 ID / 0,45 EN) dan skor
`cek_judul.py` (0,53 / 0,54) **tidak membedakan** judul laris dan sepi. Judul berangka hanya 12 — terlalu
sedikit untuk aturan "harus ada angka". Jadi alat ini **penjaga teknis**, bukan peramal klik. Yang memilih
pemenang tetap penilaian Yoga + Bos; CTR thumbnail video panjang dipantau Tari (Fase 4).

## Langkah
1. Baca naskah Sekar (`../sekar/catatan/naskah/<slug>.dialog.json`) & usulan judul Short dari Sekar (`yt-shorts`).
2. Tulis **10 judul** video panjang, jalankan `cek_judul.py judul.txt --nama "<nama legenda>"` (dijalankan
   pipeline — Yoga tidak punya terminal; tanpa alat, cek aturan di atas satu per satu).
3. Tunjukkan **3 teratas** + masalah masing-masing. Untuk pemenang, tulis brief thumbnail: ekspresi tokoh,
   bingkai, 3 kata, dan apa yang dilakukan latar agar kontras di ukuran beranda (gaya kartun Konon/Bulat; Nadia
   membuat gambarnya dari adegan yang ada).
4. Judul 2 Short babak (ID & EN) ikut diperiksa dengan alat yang sama.
5. EN ditulis ulang untuk penonton EN, bukan terjemahan kata per kata.

## Gerbang
Tidak ada yang tayang tanpa ✅ Bos. Akhiri dengan blok siap salin dan pertanyaan: **pakai ini, atau diubah?**
