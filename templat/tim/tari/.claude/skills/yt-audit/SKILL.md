---
name: yt-audit
description: >-
  Audit bulanan semua channel aktif
  — kemasan, ritme tayang, kalimat 2–4, kurva, interaksi, progres monetisasi — berakhir dengan SATU
  perbaikan per channel. Pakai untuk "audit channel", "kenapa channel tidak tumbuh", evaluasi bulanan.
---

# yt-audit — audit bulanan 4 channel

Diadaptasi dari `yt-audit` di youtube-agent-skill (MIT, lihat `ASAL.md`). Prinsip dipertahankan: **audit yang
mendaftar 20 masalah adalah cara menghindari satu masalah yang penting.** Audit ini berakhir dengan SATU
perbaikan per channel. Contoh format: `catatan/analisis/upgrade-2026-11-18.md`. Jangan pernah mengarang angka.

## Jadwal
Sekali sebulan (minggu pertama), sesudah laporan kurva Kamis. Channel berstatus jeda hanya
satu baris angka. Bandingkan dengan audit bulan lalu.

## Yang diperiksa, berurutan
1. **Posisi**: subscriber, views, sumber trafik (Shorts / Pencarian / Telusuri), usia & negara penonton.
   Progres monetisasi: jam tonton **video panjang** (Shorts tidak dihitung) menuju 4.000; subscriber 1.000;
   views Shorts 90 hari.
2. **10 judul terakhir sebagai satu daftar** (seperti di halaman channel). Janji berbeda-beda, atau bentuknya
   sama semua? Cek teknis dengan `../yoga/.claude/skills/yt-package/cek_judul.py` (alat itu tidak meramal klik).
3. **Thumbnail video panjang di ukuran beranda**: apa yang masih terbaca? CTR tayangan (impressions CTR) per video panjang.
4. **Kalimat 2–4 dari 10 naskah terakhir**: berapa yang lanjut-aksi / keterangan / netral, dan apakah yang
   lanjut-aksi masih lebih laris (uji ulang: `../sekar/.claude/skills/yt-script/cek_hook.py --kalibrasi data.json`).
   Bila aturan ini berhenti membedakan, katakan — aturannya dicabut lewat usulan.
5. **Kurva**: median sisa 10→30% channel (`yt-retention`), babak 1 vs babak 2, bab video panjang.
6. **Ritme**: konsistensi siklus 2 hari, bukan jumlah. Ada hari terlewat? Uji jam bergilir (USUL-006) sudah
   cukup data?
7. **Interaksi**: komentar per 1.000 views (target USUL-007: 1 per 2.000 views), komentar dibalas atau tidak.
8. **Pasangan ID vs EN**: cerita yang sama, hasil berbeda? (bandingkan kelipatan median di kedua channel).

## Yang diserahkan
- Per channel: **satu perbaikan terbesar**, dengan apa yang dilakukan bulan ini dan siapa yang mengerjakan.
- **Tiga hal yang sudah berjalan** (spesifik, dengan angka) agar tidak dirusak.
- **Apa yang JANGAN dulu dilakukan** dan alasannya.
- Maksimal 3 usulan upgrade ke Raka (`siklus-perbaikan`) → ✅/❌ Bos. Tidak ada aturan berubah tanpa ✅ Bos.

Jangan membuka audit dengan pujian yang tidak sungguh-sungguh, dan jangan menutupnya dengan daftar 20 hal.
