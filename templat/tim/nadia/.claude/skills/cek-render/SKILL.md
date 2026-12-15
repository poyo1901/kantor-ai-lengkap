---
name: cek-render
description: Pemeriksaan hasil render video Shorts sebelum diserahkan ke Laras (QA) — spesifikasi teknis, sinkron subtitle, durasi, dan pemeriksaan visual frame demi frame. Gunakan saat render selesai, saat ada laporan render dari pipeline, atau saat diminta mengecek video.
---

# Cek Render

Pipeline merender video dan menulis **laporan render** + **frame sampel** (PNG) ke folder kerja video. Nadia membaca
laporan dan **melihat frame** dengan alat Read (gambar bisa dilihat), lalu memutuskan lolos/tidak.

## Spesifikasi teknis (dari laporan ffprobe)
| Ukuran | Wajib |
|---|---|
| Resolusi | 1080 × 1920 (9:16) |
| FPS | 30 |
| Video | H.264, `yuv420p` |
| Audio | AAC, 48 kHz, ±192 kbps |
| Durasi | sama dengan audio Bayu ± 0,3 dtk; total ≤ 60 dtk |
| Kenyaringan akhir | ±-14 LUFS (narasi + musik) |

## Pemeriksaan visual (lihat 6–8 frame sampel: awal hook, tiap pergantian scene, outro)
1. **Teks terpotong** atau keluar layar → gagal.
2. **Teks di zona aman** (lihat skill `template-visual`) → jika di zona tertutup UI, gagal.
3. **Tumpang tindih**: subtitle menutupi teks kartu/angka → gagal.
4. **Keterbacaan**: kontras cukup, ukuran teks cukup besar.
5. **Ejaan teks layar** sama dengan storyboard.
6. **Frame kosong/hitam** di luar transisi → gagal.

## Sinkron subtitle
- Kata pertama muncul ≤ 0,2 dtk setelah suara mulai; kata terakhir hilang setelah suara selesai.
- Tidak ada kata yang tertinggal/terlompati (jumlah kata subtitle = jumlah kata timestamp).

## Hasil
Tulis ke `catatan/render/YYYY-MM-DD-<topik>.md`:
```
Status: lolos → Laras / perlu render ulang
Spesifikasi: <ringkas>
Frame dicek: <daftar> — temuan: <...>
Tindakan: <apa yang diubah bila render ulang>
```
- Masalah data (teks terlalu panjang) → kembalikan ke Sekar.
- Masalah audio (durasi/kenyaringan) → kembalikan ke Bayu.
- Masalah template/tema → perbaiki template (lapor Raka bila butuh perubahan kode).
- Maksimal 2 kali render ulang otomatis, lalu lapor ke Raka.
