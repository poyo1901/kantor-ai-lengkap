# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-chapters`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** `chapters.py` menebak batas dari jeda transkrip (dan bergantung pada yt-edit, yang tidak kita pakai) → `bab.py` memakai durasi bagian yang sudah diketahui (pembuka, babak 1, babak 2, penutup); validasi aturan YouTube (00:00, ≥ 3 bab, ≥ 10 dtk) dipertahankan.
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
