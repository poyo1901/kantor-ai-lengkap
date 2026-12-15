---
name: yt-viral
description: >-
  Mencari cerita & format yang sedang berhasil di niche dongeng/legenda
  dan kisah penemuan, diurutkan dari seberapa jauh sebuah video mengalahkan
  median channelnya sendiri — termasuk channel kita sendiri. Pakai untuk "apa yang lagi jalan", "cari
  outlier", "kenapa video ini meledak", riset kompetitor, atau memilih cerita berikutnya.
---

# yt-viral — outlier di niche kita

Diadaptasi dari `yt-viral` di youtube-agent-skill (MIT, lihat `ASAL.md`). Prinsipnya dipertahankan:
**views mentah mengukur besar channel, bukan ide**. Yang dihitung = kelipatan views terhadap median channel
itu sendiri (minimal 4 video per channel).

## Tanpa kunci API baru
- `kumpul_rss.py` membaca **RSS publik** YouTube (15 video terbaru + views per channel). Tidak butuh kunci
  API, tidak memakai token channel kita, dan **tidak memakan kuota unggah** (kuota proyek Google kita habis
  untuk ± 6 unggahan/hari). Jangan meminta kunci API baru tanpa persetujuan Bos.
- Repo asli memakai `yt-dlp` — tidak terpasang di VPS dan tidak diperlukan.
- Data channel kita sendiri (views, kurva) dibaca Tari lewat YouTube Analytics; minta ke Tari, jangan diambil ulang.
- Dimas tidak punya terminal: skrip dijalankan pipeline/Raka (`kantor`, Fase 3). Tanpa skrip, Dimas bisa
  melakukan hal yang sama dengan pencarian web: buka halaman channel pembanding, catat ≥ 4 judul + views
  terbaru, hitung median, cari yang ≥ 2x median.

## Langkah
1. **Daftar pembanding** di `catatan/kanal-pembanding.md` (tabel `| id channel | nama | niche | bahasa |`,
   contoh di `references/kanal-pembanding.md`). Isi 5–10 channel per niche per bahasa yang ukurannya mirip
   atau sedikit di atas kita — channel raksasa jarang mengajarkan apa-apa. Sertakan 4 channel kita sendiri.
2. Kumpulkan: `python3 kumpul_rss.py catatan/kanal-pembanding.md > kumpulan.json`.
3. Urutkan: `python3 swipe.py kumpulan.json --min 2`.
4. Baca hasilnya:
   - 5 teratas + kelipatannya + label pola judul. Label pola itu penilaian atas kata judul, **bukan** alasan
     video itu berhasil — katakan begitu saat melaporkan.
   - **Satu** kesamaan struktural di antara mereka (jenis cerita, tokoh, kejadian mustahil di judul, dll.).
   - Kalimat yang lebih sulit: mana yang **bisa kita buat minggu ini**, dalam format teater 2 babak, dengan
     pemeran & latar stok yang ada (lihat pustaka gaya di `docs/kontrak-panggung.md` §3).
5. Masukkan kandidat ke `bank-ide` dengan catatan `outlier: <kelipatan>x <channel>`; riset fakta tetap lewat
   `riset-topik` (≥ 2 sumber, versi lain legenda dicatat untuk "salah satu versi").

## Dua bahasa
- Cerita yang meledak di channel EN sering cerita dunia (Hawaii, Skandinavia, Tiongkok); di ID cerita
  Nusantara. Satu cerita boleh dipakai untuk ID & EN hanya bila cocok untuk kedua penonton — catat bila
  sebuah cerita hanya cocok untuk satu bahasa.
- Contoh pola: satu cerita bisa 50x median di channel Indonesia dan hanya 4x di versi Inggrisnya — catat
  hasil per bahasa, jangan menyamaratakan.

## Gerbang
Skill ini hanya menulis usulan. Pilihan cerita final lewat Raka/Bos. Akhiri dengan: **ambil cerita ini, atau cari lagi?**
