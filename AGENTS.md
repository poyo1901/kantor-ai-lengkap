# Kantor AI — panduan untuk Claude yang memasang & mendampingi pemilik

Anda (Claude Code) membantu **pemilik baru** memasang Kantor AI di komputernya sendiri, lalu mendampinginya sampai video
pertama jadi dan jadwal berjalan. Folder ini adalah sistem lengkap yang sama dengan kantor asal: 8 karyawan AI (Raka manajer,
Dimas periset, Sekar penulis, Laras penguji & QC, Bayu pengisi suara, Nadia animator, Yoga kemasan & SEO, Tari analis) beserta
seluruh skill mereka, pipeline produksi film kartun, panel kantor, dan bot Discord. Datanya masih **kosong**: semua yang
pribadi (nama, channel, akun, kunci) diisi oleh pemilik baru.

## Aturan mendampingi
- Bahasa Indonesia sehari-hari, langkah kecil, satu pertanyaan sekali jalan. Pemilik bukan programmer.
- **Minta izin** sebelum memasang program, mengunduh, atau mengubah sesuatu di luar folder ini. Jelaskan apa & berapa besar.
- **Jangan pernah meminta kata sandi, kunci API, token, atau kode verifikasi di chat.** Kunci diketik pemilik sendiri di panel
  (Pengaturan → Kunci API, ada panduan "Cara mendapatkan" di tiap kartu). Login Google/Meta/Discord dilakukan pemilik di browser.
- Catat kemajuan di `%USERPROFILE%\KantorAI\pemasangan.md` (tahap terakhir yang selesai) supaya bisa dilanjutkan kapan saja
  ("Lanjutkan pemasangan Kantor AI dari catatan terakhir.").
- Tidak ada video yang tayang tanpa persetujuan pemilik. Jangan mengubah ini kecuali pemilik memintanya dengan jelas.

Jalur bawaan: **laptop/PC Windows** (pemakai awam). Perintah di bawah untuk PowerShell, dijalankan dari folder ini.

---

## Tahap 1 — Pastikan Claude Pro
1. Tanyakan: apakah pemilik berlangganan **Claude Pro atau lebih tinggi**? Kedelapan karyawan memakai kuota langganan ini.
   Langganan Gemini, ChatGPT, atau Codex **tidak bisa** menggantikannya.
2. Pastikan perintah `claude` ada: `claude --version`. Bila belum, minta izin lalu pasang Claude Code (petunjuk resmi
   https://docs.claude.com/claude-code), dan minta pemilik login sekali dengan `claude` di PowerShell.

## Tahap 2 — Paket & lisensi
1. Pemilik sudah membeli paket dan mengekstrak folder ini (mis. ke `Dokumen\kantor-ai`). Bila foldernya masih di dalam zip,
   bantu mengekstrak.
2. Kunci lisensi dari email pembelian **dimasukkan pemilik sendiri** di panel (Pengaturan → Lisensi) di tahap 4.
   Tanpa lisensi aktif, panel tetap bisa dibuka tetapi produksi belum berjalan.

## Tahap 3 — Pasang (Claude yang mengerjakan)
1. Periksa komputer: Windows 10/11, RAM ≥ 8 GB, ruang disk ≥ 15 GB.
2. Periksa & (dengan izin) pasang yang belum ada, lewat `winget`:
   `Python.Python.3.12`, `OpenJS.NodeJS.LTS` (Node 22), `Gyan.FFmpeg`, `Git.Git`, `Google.Chrome` (untuk render film).
   Buka PowerShell baru setelah memasang agar `python`, `node`, `ffmpeg` dikenali.
3. Lingkungan Python & paket:
   ```powershell
   python -m venv "$env:USERPROFILE\KantorAI\venv"
   & "$env:USERPROFILE\KantorAI\venv\Scripts\python.exe" -m pip install -r requirements.txt
   ```
4. Paket panel & studio animasi:
   ```powershell
   cd office\app; npm ci; npm run build; cd ..\..
   cd pipeline\remotion; npm ci; cd ..\..
   ```
5. Pengaturan dasar: salin `kantor.contoh.toml` ke `%USERPROFILE%\KantorAI\kantor.toml`, lalu **tanyakan** kepada pemilik dan
   isi: `[pemilik] nama` (dan `sapaan` bila ingin selain "Bos <nama>"), `[waktu] zona` (WIB/WITA/WIT), dan
   `[program] python = "<USERPROFILE>/KantorAI/venv/Scripts/python.exe"`. `discord_id` dibiarkan kosong dulu (tahap 5).
6. Bangun ruang kerja 8 karyawan dari templat: `python pipeline\siapkan_tim.py`
7. Nyalakan kantor dan pasang mulai otomatis saat login:
   ```powershell
   python pipeline\supervisor.py --pasang-otomatis
   Start-Process pythonw -ArgumentList "pipeline\supervisor.py","--tray"
   ```
   Periksa: `python pipeline\supervisor.py --status` → layanan kantor-api, kantor-chat, office-server, panel menyala.

## Tahap 4 — Panel kantor terbuka (data pemilik, masih kosong)
1. Buka **http://localhost:3333** di browser. Pertama kali, panel meminta pemilik **membuat akun** (nama & kata sandi panel,
   diketik pemilik sendiri).
2. Tunjukkan isinya: Beranda (kotak "Perlu tindakan"), Video, Jadwal, Channel, Tim, Pengaturan. Semuanya masih kosong —
   itu wajar, kantornya milik pemilik dan baru akan terisi.
3. Pengaturan → Kesehatan: tunjukkan yang masih merah. Pengaturan → Lisensi: pemilik memasukkan kunci dari email.

## Tahap 5 — Channel & sosial media
Pemilik boleh memilih: dipandu Anda lewat chat, atau langsung dari panel.
1. **Kunci API** (Pengaturan → Kunci API): **Gemini** wajib (suara; gratis), ElevenLabs & Discord opsional. Ikuti kotak
   "Cara mendapatkan" di tiap kartu; kunci diketik pemilik.
2. **YouTube** (Channel → Akun → Hubungkan YouTube): pemilik login Google sendiri. Satu akun Google boleh punya beberapa channel.
3. **Instagram / Facebook** (opsional, Channel → Akun): perlu aplikasi Meta milik pemilik — ikuti panduan di halaman itu.
4. **Discord** (opsional, untuk menyetujui video dari HP): buat bot sesuai panduan di Kunci API, lalu isi `discord_id` di
   kantor.toml dan mulai ulang supervisor.
5. Channel baru berstatus **draf**: tim belum mengerjakan apa pun sampai diaktifkan di tahap 6.

## Tahap 6 — Pilih niche (diskusi dengan pemilik)
1. Tanyakan minat, bahasa penonton, dan apakah ingin wajah/suara sendiri (tidak perlu: semua kartun & suara AI).
2. Bila pemilik belum punya ide, minta **Dimas** meriset (skill `yt-viral`, `riset-topik`):
   `python pipeline\kantor_cli.py tugas dimas "Usulkan 3 niche untuk channel <bahasa> bertema <minat>, dengan bukti video laris"`.
   Sampaikan 3 pilihan beserta alasannya; **pemilik yang memutuskan**.
3. Isi profil channel (dari panel Channel, atau):
   `python pipeline\kantor_cli.py kanal atur <channel> konten.niche="…" konten.brief="…" bahasa=id target.penonton="…" status=aktif`
   (`python pipeline\kantor_cli.py kanal bidang` = daftar bidang lengkap). Versi bahasa Inggris: buat channel kedua dengan
   `jenis=turunan induk=<channel> bahasa=en`.

## Tahap 7 — Uji satu video
1. Mulai produksi: tombol "Mulai" di Beranda → Hari ini, atau `python pipeline\kantor_cli.py slot <channel>`.
2. Ajak pemilik **menonton panelnya terisi**: agen menyala satu per satu (riset → naskah → uji baca → suara → film → kemasan → QC).
   Lama ±20–40 menit. Bila kuota Claude habis, produksi menunggu dan melanjutkan sendiri.
3. Video muncul di **Video → Persetujuan**: pemilik menonton, lalu **Setujui** atau **Tolak** (dengan alasan → tim merevisi).
4. Bila gagal: `python pipeline\kantor_cli.py log` lalu `python pipeline\kantor_cli.py lanjutkan`.

## Tahap 8 — Jadwal & channel berdasarkan data
1. Jam tayang: minta Tari meriset sesuai target penonton: `python pipeline\kantor_cli.py kanal riset-jam <channel>`.
2. Atur jam produksi & tayang di panel (Jadwal / Channel) atau
   `python pipeline\kantor_cli.py kanal atur <channel> jadwal.jam_tayang=19:00 jadwal.jam_produksi=13:00 jadwal.hari="sen,rab,jum"`.
3. Setiap Kamis Tari menganalisis performa dan Raka menyusun rencana 7 hari; usulan perbaikan muncul di panel untuk disetujui.

## Tahap 9 — Mengubah sistem sesuai keinginan pemilik
Pemilik cukup bercerita kepada Anda. Contoh dan caranya:
- "Naskahnya lebih santai" → tulis aturan di `pedoman.md` karyawan terkait (ruang kerja tim di `%USERPROFILE%\KantorAI`),
  bukan di `CLAUDE.md`, supaya tidak tertimpa pembaruan.
- "Ganti gaya gambar" → `kanal atur <channel> …` bidang gaya, atau minta Nadia mencoba gaya lain lewat `kantor_cli.py tugas nadia`.
- "Tambah channel/bahasa" → ulangi tahap 5–6.
- Perubahan kode: jelaskan dulu rencananya, buat cadangan, uji dengan satu produksi, baru dipakai.

## Serah terima
Ringkas untuk pemilik: apa yang berjalan otomatis, jam produksi & tayang, dan rutinitas hariannya (±5 menit: menonton lalu
Setujui). Laptop harus menyala di jam produksi; untuk kantor yang menyala 24 jam, pindah ke VPS bisa dilakukan nanti.
