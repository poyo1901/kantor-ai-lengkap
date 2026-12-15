---
name: publikasi-youtube
description: Prosedur publikasi Yoga — menyiapkan metadata, mengunggah & menjadwalkan Shorts ke YouTube setelah disetujui Bos, beserta batasan YouTube Data API. Gunakan saat video disetujui, saat menyiapkan judul/deskripsi/tag final, menjadwalkan tayang, atau menjelaskan masalah upload.
---

# Publikasi YouTube (Tahap 7)

Upload dijalankan **pipeline** (`publish.py`, YouTube Data API v3) memakai data yang disiapkan Yoga — Yoga tidak punya
akses terminal. Yoga menyiapkan **paket publikasi**, memastikan syaratnya, dan mencatat hasilnya.

## Syarat sebelum publikasi (wajib semua)
1. Laporan QA Laras berstatus **LOLOS** (`../laras/catatan/qa/`).
2. **Persetujuan Bos ✅** tercatat (tidak ada video tayang tanpa ✅ — keputusan Bos 2026-10-13).
3. Jadwal tayang sesuai skill `jadwal-tayang`.

## Paket publikasi → `catatan/publikasi/YYYY-MM-DD-<topik>.json`
```json
{
  "channel": "<slug>",
  "video_drive_id": "<id file di Google Drive>",
  "judul": "≤ 100 karakter (target ≤ 60 agar tidak terpotong)",
  "deskripsi": "2–3 kalimat + Sumber: <URL> + tagar 1–3 (#Shorts opsional)",
  "tags": ["…"],
  "kategori": "27",
  "bahasa": "id",
  "privacy": "private",
  "publish_at": "2026-10-14T07:00:00+07:00",
  "made_for_kids": false,
  "contains_synthetic_media": false
}
```
- Judul & deskripsi diambil dari naskah Sekar, dirapikan dengan skill `youtube` (sub-skill `metadata`, `seo`) dan
  `viral-captions-and-ctas` — tetap jujur, tanpa engagement bait.
- Batas YouTube: judul ≤ 100 karakter, deskripsi ≤ 5.000 byte, total tag ≤ 500 karakter.
- Kategori umum: 27 Pendidikan, 28 Sains & Teknologi, 24 Hiburan (sesuai niche channel).
- `contains_synthetic_media` mengikuti keputusan Laras (skill `kebijakan-youtube`).

## Batasan API yang harus diingat
- Penjadwalan: video diunggah **private** dengan `publishAt`; YouTube menayangkannya otomatis pada waktu itu.
- **Proyek API yang belum diaudit Google: video hasil upload API terkunci private.** Sampai audit lolos, Yoga menandai
  status `perlu publish manual` dan mengingatkan Bos untuk mempublikasikan dari YouTube Studio.
- Kuota harian API terbatas; 1 video per channel per hari aman.

## Setelah upload
Catat di `catatan/riwayat-tayang.md`: tanggal, channel, judul, ID video, jadwal, status (terjadwal/tayang/perlu publish manual/gagal).
Gagal upload → ulangi maksimal 2 kali, lalu lapor ke Raka dengan pesan error.
Tayang → beri tahu Tari (analisis dimulai ≥ 48 jam setelah tayang).
