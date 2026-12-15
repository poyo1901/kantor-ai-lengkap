# Asal skill ini

- **Sumber:** youtube-agent-skill oleh Jake Schincariol — https://github.com/Jakeschincariol/youtube-agent-skill
  (folder `skills/yt-package`, commit a2feb21, 2026-09-16). Lisensi **MIT** — salinan lengkap di `LICENSE`.
- **Diadaptasi:** 2026-11-19 untuk Kantor AI (Fase 2 `docs/rencana-teater-serial.md`): bahasa Indonesia, 4 channel
  (channel dongeng/legenda dan kisah penemuan beserta versi Inggrisnya), dua bahasa (ID & EN), format teater 2 babak.
- **Yang diubah:** `title.py` → `cek_judul.py`: kata kosong & kata hampa ID+EN, wajib nama legenda/tokoh (`--nama`), aturan 'harus ada angka' diturunkan jadi catatan (skor asli & baru sama-sama tidak membedakan judul laris/sepi kita, AUC 0,45–0,55). Paket = judul + thumbnail video panjang + judul 2 Short babak, dua bahasa.
- Aturan yang diklaim "terukur" diuji pada data 138 video channel kita (YouTube Analytics, hanya baca, 2026-11-19).
