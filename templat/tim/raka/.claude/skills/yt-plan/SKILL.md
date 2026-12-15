---
name: yt-plan
description: >-
  Menyusun kalender tayang siklus 2 hari untuk semua channel aktif (channel induk
  berbahasa Indonesia dan turunan Inggrisnya) sesuai kapasitas nyata: batas ± 6 unggahan/hari untuk semua
  channel, kuota suara, waktu render, dan kuota Claude. Pakai untuk "rencana minggu ini", "kalender
  konten", "jadwal tayang 2 hari", "apa yang tayang besok", atau saat rencana Kamis 20.00.
---

# yt-plan — kalender siklus 2 hari

Diadaptasi dari `yt-plan` di youtube-agent-skill (MIT, lihat `ASAL.md`). Prinsip yang dipertahankan:
**rencana yang tidak muat di kapasitas hanyalah daftar penyesalan.** Repo asli menghitung jam kerja kreator;
kita menghitung batas mesin. Keputusan Bos di `catatan/keputusan.md` dan `pedoman.md` berlaku di atas skill ini.

## Batas yang dipegang (cek dulu sebelum menulis rencana)
| Sumber daya | Batas | Catatan |
|---|---|---|
| Unggahan YouTube | **± 6/hari untuk SEMUA channel** (satu proyek Google) | video panjang & Short sama-sama dihitung 1 |
| Suara Gemini | model utama ± 20/hari + 3 cadangan | suara dibuat per tokoh, ± 4 panggilan/hari |
| Render VPS (2 core) | teater ± 5 dtk render per 1 dtk video | Konon ± 45 menit per cerita per bahasa, malam hari |
| Kuota Claude | batas 5 jam & mingguan | Konon 1 naskah per 2 hari |
| Persetujuan | tidak ada yang tayang tanpa ✅ Bos | jadwalkan sehari sebelum tayang |

## Bentuk siklus (contoh: satu channel induk ID + turunan EN)
| Hari | Tayang | Belakang layar |
|---|---|---|
| A | video panjang ID + EN, Short babak 1 ID + EN = **4** | Dimas & Sekar: cerita berikutnya |
| B | Short babak 2 ID + EN = **2** | Bayu suara · Nadia skenario · render malam · ✅ Bos |

Sesuaikan dengan channel di `kanal/` dan keputusan Bos yang tercatat di `catatan/`.
Jam tayang mengikuti uji bergilir (USUL-006) bila sudah berjalan; jangan menebak "jam terbaik".

## Langkah
1. **Tanya dulu apa yang sudah setengah jadi**: naskah/suara/render yang siap (`kantor status`/catatan
   alur). Rencana dimulai dari yang ada, bukan dari nol.
2. Hitung slot: berapa unggahan per hari tersisa setelah video panjang + Short yang sudah terjadwal.
   **Jangan pernah melewati 6/hari.** Bila ada unggahan ulang/perbaikan, kurangi Short channel berprioritas terendah hari itu dulu.
3. Isi tabel (format di bawah). Video panjang adalah jangkar: ia jalur monetisasi (USUL-008, 4.000 jam tonton
   video panjang); Short babak menuntun penonton ke sana.
4. Baris jujur di bawah tabel: perkiraan menit render malam ini, panggilan suara, dan **apa yang dibuang
   pertama kali bila hari itu gagal** (urutan: Short turunan EN → Short induk ID → Short babak EN;
   video panjang ID dibuang terakhir).
5. Hari kosong boleh: lebih baik ritme tetap 2 hari sekali daripada 6 video sehari lalu kosong seminggu.

## Format keluaran
| Tanggal | Channel | Bentuk | Judul kerja | Janji satu kalimat | Sudah ada | Jam tayang |
|---|---|---|---|---|---|---|

Total unggahan per hari dituliskan di bawah tabel (mis. "Kam 20/11: 6/6 · Jum 21/11: 4/6").

## Gerbang
Rencana ini usulan untuk ✅ Bos. Tidak ada yang tayang tanpa ✅. Akhiri dengan: **jalankan rencana ini, atau diubah?**
