---
name: yt-seo
description: >-
  Menulis deskripsi, tag, dan teks yang dibaca mesin pencari untuk video panjang teater dan Short
  babak (ID & EN): nama legenda/tokoh di depan, "salah satu versi" cerita, tautan Short ↔ video panjang,
  bab. Pakai untuk "deskripsi", "tag", "SEO", "biar ketemu di pencarian".
---

# yt-seo — deskripsi yang ditemukan orang yang mencari legenda

Diadaptasi dari `yt-seo` di youtube-agent-skill (MIT, lihat `ASAL.md`). Alasan skill ini penting untuk kita:
**Konon sudah mendapat 27.673 views dari Pencarian** — orang mengetik nama legenda. Video panjang yang judul &
deskripsinya memuat nama cerita/tokoh berpeluang terus ditemukan lama setelah tayang (jalur 4.000 jam tonton).
`publikasi-youtube` & `pedoman.md` Yoga berlaku di atas skill ini bila bertentangan.

## Uji kueri (lakukan dulu)
Tulis **3 kueri** yang seharusnya dimenangkan video ini, seperti yang diketik orang:
- ID: "legenda putri junjung buih", "asal usul …", "cerita rakyat kalimantan selatan" <!-- izin-edisi: contoh kueri umum -->
- EN: "putri junjung buih legend", "indonesian folktale about …"
Judul + 2 baris pertama deskripsi harus memuat kata-kata kueri itu. Kalau tidak, yang salah judulnya —
kembali ke `yt-package`.

## Deskripsi video panjang (urutan)
1. **2 baris pertama** (tampil sebelum "…selengkapnya" & jadi cuplikan pencarian): nama legenda/tokoh + asal
   daerah + kejadian intinya, dengan kata yang diketik orang. Tanpa salam, tanpa nama channel.
2. **"Salah satu versi"**: satu kalimat bahwa ini salah satu versi cerita rakyat dari <daerah>, dan ada versi
   lain (dari paket riset Dimas). Jujur pada penonton dan melindungi dari koreksi "versinya salah".
3. **Tautan**: Short babak 1 & 2 (setelah tayang; bila belum tayang, tambahkan setelahnya lewat pembaruan
   metadata bila izin API sudah ada — kalau belum, catat untuk Bos).
4. **Bab** dari `yt-chapters`.
5. Pertanyaan ke penonton (sama dengan komentar sematan, `yt-comment`).
6. Versi panjang: ringkasan 2–3 kalimat, sumber cerita (dari paket riset), hashtag 2–3.

## Deskripsi Short babak
- Baris 1: kejadian babak + nama tokoh. Baris 2: "Cerita utuh: <judul video panjang>" + tautan video panjang
  (tautan di deskripsi Short tidak bisa diklik dari pemutar Short; yang bisa diklik = "video terkait", yang
  hanya bisa diatur Bos di Studio — rencana teater serial).

## Tag, jujur saja
Tag sinyal lemah. Pakai untuk ejaan lain & nama yang diketik orang (mis. "Junjung Buih", "Putri Junjung
Buih", "Junjung Buwih"), daerah, "cerita rakyat"/"folktale". Maksimal 15. Tag yang tidak berhubungan
melanggar aturan YouTube.

## Dua bahasa
EN bukan terjemahan: kueri EN berbeda ("indonesian legend", "folktale", nama tokoh tanpa gelar lokal bila
penonton EN tidak mengenalnya). Nama asli tokoh tetap ditulis agar cocok dengan pencarian.

## Gerbang
Jangan mengarang fakta, daerah, atau sumber di luar paket riset. Tidak ada yang tayang tanpa ✅ Bos.
Akhiri dengan blok siap salin dan pertanyaan: **pakai ini, atau diubah?**
