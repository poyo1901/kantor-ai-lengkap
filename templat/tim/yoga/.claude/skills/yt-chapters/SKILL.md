---
name: yt-chapters
description: >-
  Membuat blok bab (chapters/timestamp) untuk deskripsi video panjang teater — satu bab per bagian
  (pembuka, babak 1, babak 2, penutup) — yang divalidasi aturan YouTube agar benar-benar tampil.
  Pakai untuk "bab video panjang", "timestamp", "chapters".
---

# yt-chapters — bab per babak

Diadaptasi dari `yt-chapters` di youtube-agent-skill (MIT, lihat `ASAL.md`). Repo asli menebak batas bab dari
transkrip; kita tahu batasnya karena video panjang dirakit dari pembuka + babak 1 + babak 2 + penutup.

## Aturan YouTube (tidak bisa ditawar — kalau dilanggar, blok bab diam-diam tidak jadi bab)
- Bab pertama **00:00**.
- **Minimal 3 bab.**
- Tiap bab **≥ 10 detik**.

Video panjang kita (± 1,75–2 menit) = 4 bab: Pembuka (± 15 dtk), Babak 1 (30–40), Babak 2 (30–40), Penutup (± 15).
Bila pembuka/penutup dihapus suatu hari, tinggal 2 bab → **tidak sah**: jangan tempel blok bab.

## Langkah
1. Durasi tiap bagian diambil dari keluaran suara (`babak-<n>/dialog.json` → `durasi`) atau dari pipeline
   perakit video panjang. Alat: `python3 bab.py <folder-keluaran>` atau
   `python3 bab.py --bagian "Pembuka:15" "…:38" "…:41" "Penutup:14"` (dijalankan pipeline; Yoga tidak punya terminal —
   tanpa alat, jumlahkan durasi sendiri dan cek tiga aturan di atas).
2. **Ganti judul tiap bab** jadi janji bagian itu, 3–5 kata, memuat nama tokoh bila muat
   (✗ "Babak 1" ✓ "Bayi dari buih sungai"). Pembuka & penutup boleh tetap "Pembuka"/"Penutup" atau
   "Asal cerita ini".
3. Blok bab diletakkan di deskripsi setelah 2 baris pertama dan tautan (lihat `yt-seo`).
4. Bab juga alat diagnosis Tari: bila bab babak 2 kehilangan penonton jauh lebih banyak dari babak 1, itu
   tanda gantungan babak 1 lemah — catat untuk Tari.

## Gerbang
Tidak ada yang tayang tanpa ✅ Bos. Akhiri dengan blok siap salin dan pertanyaan: **pakai ini, atau diubah?**
