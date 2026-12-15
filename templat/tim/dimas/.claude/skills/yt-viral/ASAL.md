# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-viral`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** pengumpulan lewat `yt-dlp` diganti `kumpul_rss.py` (RSS publik YouTube: tanpa kunci API, tanpa kuota unggah). `swipe.py`: pola judul dikenali dalam ID & EN untuk niche dongeng/penemuan (pola asli hanya EN, gaya video kreator), Short & video panjang dipisah bila URL /shorts/, keluaran berbahasa Indonesia.
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
