# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-script`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** skor hook bawaan (`hookscore.py`) diganti `cek_hook.py` — vonis aturan kalimat 2–4 yang terukur, karena skor bawaan tidak membedakan video laris/sepi kita (AUC 0,50; EN 0,42). 21 rumus asli disimpan di `references/hooks-asli.json`; yang cocok untuk cerita dirangkum di `references/rumus-hook.md`. Bentuk naskah kreator (turn, body, payoff, ON SCREEN) diganti bentuk teater 2 babak + pembuka/penutup video panjang. voice.md diganti pedoman Sekar + skill gaya-bahasa-lisan.
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
