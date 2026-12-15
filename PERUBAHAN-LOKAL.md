# Perubahan pemilik: channel tanpa YouTube (2026-12-15)

Tujuan: Kantor AI bisa dipakai **tanpa YouTube**. Tim tetap meriset, menulis, mengisi suara, dan membuat film. Setelah
Bos menekan **✅ Setujui**, video **tidak diunggah**: video, teks caption (`.txt`), dan thumbnail (bila ada) disalin ke
`Desktop\Video Kantor AI\<nama channel>\` untuk diunggah Bos sendiri ke TikTok, Instagram, atau platform lain.

## Cara memakai
Panel → **Channel** → kartu **＋ Channel tanpa YouTube** (atau Pengaturan → Akun → **＋ Channel tanpa YouTube**), lalu
ketik nama channel. Isi profilnya (niche, jadwal) dan ubah status ke **aktif**.

Folder tujuan bisa diganti di `%USERPROFILE%\KantorAI\kantor.toml`:
```toml
[lokal]
folder_video = "D:/Video Kantor AI"
```

## Cara kerjanya
- Channel lokal = folder `%USERPROFILE%\KantorAI\.kantor-youtube\kanal\UClokal_…\` berisi `lokal.json` + `info.json`
  (tanpa token Google). Id berbentuk `UC…` supaya lolos semua pemeriksa id channel yang sudah ada.
- Setelah disetujui, `youtube.json` tetap ditulis sebagai penanda "sudah diproses", dengan `"lokal": true`,
  `"status": "tersimpan"`, dan `"id": null`. Penanda ini membuat sinkron YouTube, statistik, analisis kurva, dan
  pembersih video lama melewati video tersebut.
- Tidak ada statistik penonton, karena videonya tidak di YouTube. Analisis mingguan Tari tidak punya data untuk channel ini.

## Berkas yang diubah (pasang ulang bila tertimpa pembaruan resmi)
| Berkas | Perubahan |
|---|---|
| `pipeline/lokal.py` | **baru**: buat channel lokal, ekspor video ke folder |
| `pipeline/kanal.py` | `terhubung()` juga memuat channel ber-`lokal.json` |
| `pipeline/publish.py` | `kanal_utama()` memuat channel lokal; `publish_slug()` mengekspor ke folder untuk channel lokal |
| `pipeline/sync_youtube.py` | video ber-`"lokal": true` dilewati |
| `pipeline/putuskan.py` | pesan "disimpan ke folder" untuk channel lokal |
| `web/akun.py` | `_ids()` memuat channel lokal; `_live()` tanpa YouTube API; fungsi baru `buat_kanal_lokal()` |
| `web/kantor_api.py` | rute `POST /kantor-api/kanal/lokal` |
| `office/app/src/components/Panel.tsx` | tombol **＋ Channel tanpa YouTube** (lalu `npm run build` di `office/app`) |

Riwayat lengkap ada di git folder ini: `git log`, dan `git diff HEAD~1` untuk melihat semua perubahannya.
Commit pertama adalah versi asli. Untuk kembali ke versi asli: `git checkout <commit pertama> -- .`, lalu build ulang
panel dan mulai ulang supervisor.
