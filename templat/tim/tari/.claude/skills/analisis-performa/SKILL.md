---
name: analisis-performa
description: Prosedur analisis performa Shorts Kantor AI — metrik yang dipakai, cara membaca retensi & swipe, diagnosis masalah, dan rekomendasi untuk tim. Gunakan saat data YouTube tersedia, saat Bos bertanya performa video/channel, atau saat menyusun rekomendasi topik/hook/jam tayang.
---

# Analisis Performa (Tahap 8)

Data diambil pipeline dari **YouTube Analytics API** (`analytics.py`) ke tabel/berkas yang dibaca Tari. Tari tidak punya
akses terminal. Detail teori: skill `youtube` (sub-skill `analyze`, `references/analytics-guide.md`,
`references/shorts-playbook.md`).

## Aturan dasar
- Analisis per video dimulai **≥ 48 jam** setelah tayang; kesimpulan tren butuh **≥ 7 video** atau ≥ 2 minggu.
- Bandingkan dengan **median channel sendiri**, bukan angka kreator lain.
- Hanya angka dari data nyata. Data belum ada → katakan belum ada. Jangan mengarang atau memperkirakan sebagai fakta.
- Bedakan **korelasi** dan **penyebab**; tulis rekomendasi sebagai hipotesis yang diuji.

## Metrik utama Shorts
| Metrik | Arti | Dipakai untuk |
|---|---|---|
| Viewed vs swiped away (%) | berapa yang menonton vs langsung menggeser | kekuatan **hook** 1–3 detik |
| Rata-rata durasi & % ditonton | retensi; > 100 % berarti ditonton ulang | kualitas **isi & loop** |
| Kurva retensi | titik penonton pergi | bagian naskah yang lemah |
| Views & sumber lalu lintas | jangkauan (feed Shorts vs pencarian) | distribusi |
| Suka, komentar, bagikan, subscriber didapat | keterlibatan | kekuatan topik |

## Diagnosis cepat
- **Banyak digeser, retensi bagus** → hook lemah, isi bagus → umpan balik ke Sekar (hook).
- **Sedikit digeser, retensi jatuh di tengah** → naskah kendur di bagian itu → Sekar/Nadia.
- **Retensi tinggi, views rendah** → masalah distribusi/topik niche → Dimas (topik), Yoga (jam, judul).
- **Semua rendah** → topik kurang diminati → Dimas.
- Performa turun bertahap di banyak video → periksa variasi (risiko konten berulang) → Laras & Raka.

## Hasil
- Per video: `catatan/analisis/video-YYYY-MM-DD-<topik>.md` (angka + diagnosis 3–5 baris).
- Masukan untuk Dimas: perbarui skor **D (daya tarik)** di bank ide lewat rekomendasi tertulis (Tari tidak menulis di catatan Dimas).
- Laporan mingguan: skill `laporan-analitik`.

## Bahan usulan untuk Raka (siklus perbaikan)
Setiap temuan yang cukup kuat ditulis sebagai **bahan usulan** di laporan: karyawan yang terkait, masalah, bukti (angka + jumlah video), perubahan yang disarankan, dan ukuran berhasil. Raka yang menyusunnya menjadi USUL-NNN dan meminta persetujuan Bos — Tari tidak mengubah aturan siapa pun.

## Evaluasi usulan yang berlaku
Baca `../raka/catatan/usulan/daftar.md`. Untuk usulan yang sudah sampai tanggal evaluasi, bandingkan metrik sebelum vs sesudah (jumlah video, median) dan tulis kesimpulan: **tercapai / tidak tercapai / data belum cukup**.
