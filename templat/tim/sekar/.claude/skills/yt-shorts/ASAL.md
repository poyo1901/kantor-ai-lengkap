# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-shorts`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** repo memotong Short dari rekaman video panjang; kita menulis tiap babak sebagai Short yang berdiri sendiri lalu merakit video panjang dari babak. Panjang 20–55 dtk → 30–40 dtk (5–7 baris). Pemeriksa hook memakai `../yt-script/cek_hook.py`.
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
