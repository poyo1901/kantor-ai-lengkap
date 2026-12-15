---
name: drive-review
description: Alur Google Drive & persetujuan Bos — struktur folder, link review, dan pembersihan file lama. Gunakan saat video siap dikirim ke Bos untuk ditonton, saat Bos menyetujui/menolak, atau saat ditanya di mana file video.
---

# Drive & Persetujuan

Upload ke Google Drive dijalankan pipeline (`drive.py`); Yoga menyiapkan data & memantau status.

## Struktur folder
`AI-Shorts/<channel>/<YYYY-MM-DD>_<slug-judul>/` berisi `video.mp4`, `naskah.txt`, `metadata.json`, `cover.jpg`.
Akses **hanya akun Bos** (tidak dibagikan publik).

## Pesan persetujuan (Discord & website)
Judul · durasi · hook · ringkasan naskah · link Drive · catatan QA Laras · tombol ✅ setujui / ✏️ revisi / ❌ tolak.

## Setelah keputusan Bos
- ✅ → siapkan paket publikasi (skill `publikasi-youtube`).
- ✏️ → teruskan komentar Bos ke Raka untuk dikembalikan ke tahap yang tepat.
- ❌ → tandai ditolak di `catatan/riwayat-tayang.md`; topik tidak dipakai ulang tanpa izin.

## Pembersihan
File di Drive dihapus otomatis **30 hari setelah tayang** (kuota 15 GB gratis). Video yang ditolak dihapus setelah 7 hari.
