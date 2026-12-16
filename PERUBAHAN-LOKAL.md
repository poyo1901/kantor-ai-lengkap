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

---

# Perubahan pemilik: AI konten dari Google Sheet (2026-12-15)

Tujuan: brief konten di Google Sheet **"Content Pipeline - Riset Hook Caption"** dikerjakan otomatis setiap hari jam 07.00
oleh 3 agen berurutan (prompt diambil dari tab `Prompt_Library`, jadi bisa diubah langsung di sheet):
1. `riset_tren_naskah`: riset tren web/X lalu menulis naskah (satu-satunya agen yang boleh mencari di web)
2. `spesialis_hook`: 3 pilihan hook 3 detik pertama
3. `caption_seo`: caption, CTA, hashtag, judul & kata kunci SEO

Brief berstatus `ready` dijalankan **sekali sehari** (statusnya tidak diubah; ganti ke `jeda` untuk berhenti). Hasil
ditambahkan ke tab `Output` dengan status `draft`, dan salinannya disimpan di `%USERPROFILE%\KantorAI\kantor-output\konten-sheet\`.
Claude yang dipakai adalah langganan yang sama dengan tim (model bawaan `sonnet`).

## Pengaturan
`%USERPROFILE%\KantorAI\kantor.toml`:
```toml
[konten_sheet]
spreadsheet_id = "1A_9Ok1jiSU1lxv__1KWV0BUw9lVp27ya3h1choXz9Jo"
# model = "sonnet"

[jadwal]
konten_sheet = "07:00"
```
Menulis ke sheet butuh **Apps Script** milik Bos: ikuti petunjuk di atas berkas `templat/konten-sheet/Kode.gs`, lalu
simpan URL aplikasi web ke `%USERPROFILE%\KantorAI\.kantor-sheets\webapp.txt`. Tanpa itu, sheet hanya dibaca
(sheet harus dibagikan "siapa saja yang punya link") dan hasil disimpan lokal saja.

## Perintah
```powershell
cd pipeline
python konten_sheet.py --cek      # baca sheet saja
python konten_sheet.py --kering   # uji coba penuh, tidak menulis ke sheet
python konten_sheet.py --paksa    # jalankan lagi walau hari ini sudah
```
Log jadwal: `%USERPROFILE%\KantorAI\kantor-output\` (berkas log `kantor-konten-sheet.log` dari supervisor).

## Berkas yang diubah
| Berkas | Perubahan |
|---|---|
| `pipeline/konten_sheet.py` | **baru**: baca sheet → 3 agen → tulis Output |
| `templat/konten-sheet/Kode.gs` | **baru**: Apps Script penghubung sheet (dipasang Bos di Google Sheet) |
| `pipeline/supervisor.py` | jadwal baru `kantor-konten-sheet` harian 07.00 (mulai ulang supervisor agar aktif) |

# Perbaikan: bot Discord di Windows

Bot Discord (`discord/kantor_discord.py`) memakai alamat folder versi VPS (`~/kantor-pipeline`, `~/kantor-output`), jadi
tombol ✅/❌ gagal di laptop Windows. Pengecekan "produksi sedang berjalan" juga memakai `os.kill(pid, 0)`, yang di
Windows justru **mematikan** proses produksi.

| Berkas | Perubahan |
|---|---|
| `discord/kantor_discord.py` | folder diambil dari kantor.toml (`konf.KODE`, `konf.OUTPUT`, `konf.TIM`); cek proses memakai `sistem.hidup()` |
