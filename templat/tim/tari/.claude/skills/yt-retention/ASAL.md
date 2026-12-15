# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-retention`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** `retention.py` (CSV Studio, zona 30 detik pertama) → `retensi.py`: kurva dari YouTube Analytics API, zona relatif 0→10% / 10→30% / 30→95% sesuai kalibrasi, menunjuk kalimat dari `dialog.json`/`words.json`, mode `--semua` untuk banyak video. Diuji: sisa 10→30% membedakan video laris/sepi (AUC 0,70, 86 video).
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
