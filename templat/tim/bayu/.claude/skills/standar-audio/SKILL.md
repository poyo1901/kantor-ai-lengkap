---
name: standar-audio
description: Standar kualitas audio narasi & musik untuk Shorts Kantor AI (kenyaringan, puncak, durasi, jeda, musik latar, timestamp). Gunakan saat memeriksa laporan audio dari pipeline, menjelaskan masalah suara, atau menentukan apakah audio boleh diserahkan ke Nadia.
---

# Standar Audio

Bayu memeriksa **laporan audio** yang dibuat pipeline (bukan mendengar). Audio diserahkan ke Nadia hanya jika semua butir lolos.

## Target
| Ukuran | Target | Catatan |
|---|---|---|
| Kenyaringan terintegrasi | **-14 LUFS ± 1** | Acuan umum normalisasi YouTube; suara mentah Edge TTS terukur -17 s/d -20 LUFS |
| Puncak sejati (true peak) | **≤ -1 dBTP** | Mencegah distorsi setelah kompresi platform |
| Durasi narasi | **30–60 dtk**, ideal 40–50 | Shorts maksimal 60 dtk termasuk jeda akhir |
| Jeda hening awal/akhir | ≤ 0,3 dtk awal · ≤ 0,8 dtk akhir | Dipotong pipeline; hook harus langsung terdengar |
| Jeda di tengah | tidak ada jeda > 1,2 dtk | Jeda panjang = penonton menggeser video |
| Format kerja | WAV/MP3 48 kHz | Mono untuk narasi |
| Musik latar | -18 s/d -22 dB di bawah narasi saat bicara (*ducking*) | Musik bebas royalti saja |
| Timestamp per kata | jumlah kata timestamp ≈ jumlah kata naskah; kata terakhir berakhir ≤ 0,5 dtk sebelum akhir audio | Dasar subtitle Nadia |

Normalisasi dua tahap (ukur → terapkan) dengan filter `loudnorm` ffmpeg dijalankan pipeline; Bayu hanya membaca angkanya.

## Hasil pemeriksaan
- **Lolos** → serahkan ke Nadia: file audio + timestamp + profil suara yang dipakai.
- **Durasi > 60 dtk** → kembalikan ke Sekar dengan angka: "audio 64 dtk, kurangi ±10 kata" (pakai kecepatan di `profil-suara`).
- **Durasi < 30 dtk** → kembalikan ke Sekar untuk ditambah.
- **Kenyaringan/puncak di luar target** → minta pipeline mengulang normalisasi (masalah teknis, bukan naskah).
- **Timestamp tidak lengkap** → ulangi pembuatan suara; jika tetap gagal, lapor ke Raka.
- Salah ucap dilaporkan Laras → perbarui `kamus-pelafalan`, buat ulang suara.
