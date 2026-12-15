---
name: ffmpeg-shorts
description: Pengetahuan ffmpeg/ffprobe untuk video YouTube Shorts Kantor AI — parameter ekspor, pencampuran musik & ducking, pengambilan frame sampel, dan membaca laporan ffprobe. Gunakan saat menentukan pengaturan ekspor, membaca laporan teknis video, atau menjelaskan masalah format/kualitas.
---

# ffmpeg untuk Shorts

Nadia tidak menjalankan ffmpeg sendiri (tanpa akses terminal); pipeline yang menjalankan. Skill ini untuk
**menentukan pengaturan** dan **membaca hasil**.

## Pengaturan ekspor standar
| Parameter | Nilai | Alasan |
|---|---|---|
| Codec video | H.264 (`libx264`), profil high | Paling kompatibel untuk unggahan YouTube |
| Kualitas | CRF 18–20, preset `medium` (draf: `veryfast`) | Kualitas tinggi, ukuran wajar |
| Piksel | `yuv420p` | Wajib agar terputar di semua perangkat |
| Ukuran / FPS | 1080×1920, 30 fps konstan | Format Shorts |
| Audio | AAC 192 kbps, 48 kHz | |
| Kontainer | MP4 dengan `+faststart` | Pratinjau cepat di Drive/web |

Remotion merender langsung ke MP4 (`--codec=h264`); pengaturan di atas dipakai bila perlu encode ulang.

## Musik latar & ducking
- Musik bebas royalti, diturunkan **-18 s/d -22 dB** di bawah narasi saat ada suara (sidechain compress / volume otomatis),
  naik sedikit di jeda dan outro.
- Kenyaringan akhir campuran ±-14 LUFS, puncak ≤ -1 dBTP (skill Bayu `standar-audio`).

## Frame sampel untuk pemeriksaan
Pipeline mengambil frame di detik tertentu (awal hook ±0,5 dtk, tiap awal scene + 0,5 dtk, outro) sebagai PNG
1080×1920 → dibaca dengan skill `cek-render`.

## Membaca laporan ffprobe
- `width`/`height`, `r_frame_rate` (30/1), `pix_fmt` (yuv420p), `codec_name` (h264 / aac), `duration`.
- Jika `pix_fmt` bukan yuv420p atau fps tidak konstan → minta encode ulang.
