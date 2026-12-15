# 12 — Otomatis Setiap Hari

> **Setelah bab ini kamu bisa:**
> - membuat kantor memproduksi dan mengunggah satu video **setiap pagi pukul 05.00**, tanpa kamu sentuh;
> - tahu pekerjaan rutinmu yang tinggal ±5 menit sehari.
>
> **Kenapa penting:** Ini garis finis kantor mini. Setelah bab ini, kantormu bekerja sendiri setiap hari.
>
> **Untuk AI yang memandu:** pasang jadwal sesuai jalur pemakai, lalu jalankan uji sekali dengan cara yang sama persis
> seperti jadwal. Ingatkan syarat laptop harus menyala (jalur laptop).

## Cara kerjanya

Setiap sistem operasi punya **penjadwal**: program yang menjalankan perintah lain pada jam tertentu.

- **Windows:** *Task Scheduler* (Penjadwal Tugas)
- **Mac & VPS:** *cron*

Kita menyuruh penjadwal menjalankan `jalankan.cmd` (Windows) atau `jalankan.sh` (Mac & VPS) setiap pukul 05.00.
File ini masuk ke folder kantor, menjalankan `produksi.py`, dan mencatat semua keluarannya di `hasil/log.txt`.

Jam 05.00 dipilih supaya video siap jauh sebelum jam tayang, dan kuota Claude kamu masih penuh di pagi hari.

Buat kedua file itu (kamu cukup memakai yang sesuai jalur kamu, tetapi membuat keduanya juga tidak apa-apa):

::: jalur windows
```powershell
notepad jalankan.cmd
```
:::

::: jalur mac
```mac
nano jalankan.cmd
```
:::

::: jalur vps
```bash
nano jalankan.cmd
```
:::

<!-- sisip: jalankan.cmd -->
```buat jalankan.cmd
@echo off
rem jalankan.cmd — produksi satu video (Windows). Dipakai Task Scheduler di bab 12, atau klik dua kali.
cd /d "%~dp0"
if not exist hasil mkdir hasil
".venv\Scripts\python.exe" produksi.py %* >> hasil\log.txt 2>&1
```
<!-- /sisip -->

::: jalur windows
```powershell
notepad jalankan.sh
```
:::

::: jalur mac
```mac
nano jalankan.sh
```
:::

::: jalur vps
```bash
nano jalankan.sh
```
:::

<!-- sisip: jalankan.sh -->
```buat jalankan.sh
#!/usr/bin/env bash
# jalankan.sh — produksi satu video (Mac & VPS). Dipakai jadwal otomatis di bab 12.
cd "$(dirname "$0")" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p hasil
.venv/bin/python produksi.py "$@" >> hasil/log.txt 2>&1
```
<!-- /sisip -->

::: jalur mac vps
Izinkan `jalankan.sh` dijalankan sebagai program:

```laptop
chmod +x jalankan.sh
```
:::

## Langkah

### 1. Pasang jadwal

::: jalur windows
```powershell
$aksi = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$HOME\kantor-mini\jalankan.cmd`""
$waktu = New-ScheduledTaskTrigger -Daily -At 5:00
$atur = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2)
Register-ScheduledTask -TaskName "Kantor AI Mini" -Action $aksi -Trigger $waktu -Settings $atur
```

Artinya: setiap hari pukul 05.00, jalankan `jalankan.cmd`. **Bangunkan laptop** bila sedang tidur (*sleep*). Bila
laptop mati pada jam itu, jalankan begitu laptop menyala.

```hasil
TaskPath   TaskName         State
--------   --------         -----
\          Kantor AI Mini   Ready
```
:::

::: jalur mac
```mac
chmod +x ~/kantor-mini/jalankan.sh
(crontab -l 2>/dev/null | grep -v kantor-mini; echo "0 5 * * * $HOME/kantor-mini/jalankan.sh") | crontab -
crontab -l
```

```hasil
0 5 * * * /Users/nama/kantor-mini/jalankan.sh
```

Agar Mac bangun sendiri sebelum jam 05.00, jalankan juga perintah ini (minta password Mac):

```mac
sudo pmset repeat wakeorpoweron MTWRFSU 04:55:00
```
:::

::: jalur vps
```bash
chmod +x ~/kantor-mini/jalankan.sh
(crontab -l 2>/dev/null | grep -v kantor-mini; echo "0 5 * * * $HOME/kantor-mini/jalankan.sh") | crontab -
crontab -l
```

```hasil
0 5 * * * /home/ubuntu/kantor-mini/jalankan.sh
```

Server menyala 24 jam dan zona waktunya sudah WIB (bab 04), jadi tidak perlu pengaturan lain.
:::

### 2. Uji sekarang dengan cara yang sama persis seperti jadwal

Uji ini menjalankan produksi lengkap, **termasuk unggah ke YouTube**. Bila hari ini sudah ada video (bab 10–11),
produksi melihat semua tahap sudah selesai dan langsung berhenti. Itu tanda jadwalnya bekerja.

::: jalur windows
```powershell
Start-ScheduledTask -TaskName "Kantor AI Mini"
Start-Sleep -Seconds 20
Get-Content "$HOME\kantor-mini\hasil\log.txt" -Tail 8
```
:::

::: jalur mac vps
```laptop
~/kantor-mini/jalankan.sh; tail -8 ~/kantor-mini/hasil/log.txt
```
:::

```hasil
[05:00:01] Topik: Microwave — Percy Spencer dan cokelat yang meleleh di sakunya (1945)
[05:00:01] Naskah: Cokelat Meleleh di Saku, Lahirlah Microwave 🍫 (108 kata)
[05:00:01] Suara: 108 kata, ±44 detik
[05:00:01] Video: ...\hasil\2026-11-09\video.mp4
```

::: jalur windows mac
### 3. 🙋 Pastikan laptop siap setiap pagi

Jalur laptop punya satu syarat: **laptop harus bisa menyala pada jam 05.00**.

- Biarkan laptop **tercolok ke listrik** dan **tersambung internet** (Wi-Fi tidak mati saat tidur).
- **Jangan dimatikan (shut down)** di malam hari. Cukup biarkan tidur (*sleep*), atau layar tertutup bila laptop kamu
  tetap menyala saat ditutup.
- **Windows:** buka **Control Panel → Power Options → Change plan settings → Change advanced power settings → Sleep →
  Allow wake timers → Enable**. Tanpa ini, laptop tidak dibangunkan oleh jadwal.
- Bila laptop terlewat jam 05.00 (misalnya mati), produksi berjalan begitu laptop menyala lagi (Windows), atau
  jalankan sendiri `produksi.py` seperti bab 10.

Ingin tanpa repot? Pindah ke jalur **VPS**. Kode dan pengaturannya sama, tinggal disalin.
:::

## Cek berhasil

Kamu berhasil bila jadwal terpasang (Windows: tugas **Kantor AI Mini** berstatus *Ready*; Mac/VPS: `crontab -l`
menampilkan baris `0 5 * * * …jalankan.sh`), dan uji di langkah 2 menulis log ke `hasil/log.txt`.

Besok pagi setelah pukul 05.00, buka `hasil/log.txt` dan YouTube Studio. Seharusnya ada video baru yang terjadwal.

## Pekerjaan rutin kamu

| Kapan | Apa |
|---|---|
| Setiap hari (±1 menit) | Tonton video terjadwal di YouTube Studio. Bila kurang layak: hapus atau jadikan private |
| Seminggu sekali | Isi `topik.txt` dengan topik minggu depan (atau biarkan agen memilih). Lihat Analitik di YouTube Studio |
| Sebulan sekali | Perbarui Claude Code (`claude update`) dan Edge TTS, cek kuota Claude |
| Bila produksi gagal | Baca `hasil/log.txt`, lalu jalankan `produksi.py` lagi (lanjut dari tahap terakhir) |

Panduan lengkap pemakaian sehari-hari, cara mengubah suara, jam, topik, dan model AI, serta tanda bahaya ada di
[bab 25 — Sehari-hari](https://sharealles.web.id/bab/25). Bab itu berlaku juga untuk kantor mini.

## Kalau gagal

- **Windows: tugas berstatus *Ready* tapi log tidak muncul**: buka **Task Scheduler** (cari di Start), klik tugas
  **Kantor AI Mini**, lalu lihat tab **History**. Pastikan kamu login ke Windows saat jam produksi.
- **Windows: laptop tidak bangun jam 05.00**: aktifkan *Allow wake timers* (langkah 3) dan pastikan laptop tercolok
  listrik.
- **Mac: cron tidak berjalan**: buka **System Settings → Privacy & Security → Full Disk Access**, tambahkan `cron`
  (tekan **⌘ + Shift + G**, ketik `/usr/sbin/cron`).
- **`claude` tidak ditemukan saat lewat jadwal**: `jalankan.sh` sudah menambahkan `~/.local/bin` ke daftar pencarian.
  Pastikan Claude Code terpasang di sana (bab 05).
- **Kuota Claude habis pada jam 05.00**: geser jadwal ke jam lain (ubah `5:00` / `0 5` menjadi jam lain), atau kurangi
  pemakaian Claude di malam hari.

## Selanjutnya

Selamat! Kamu sudah punya kantor AI kecil yang bekerja sendiri setiap hari. **Tahap 1–3 selesai, kantor mini
sudah jalan.** Ini pencapaian besar. Banyak orang berhenti jauh sebelum titik ini.

Dari sini ada dua jalan:

- **Lanjut belajar (gratis):** tahap 4 "Bentuk tim", mulai dari [bab 13](https://sharealles.web.id/bab/13). Kantor
  kecil ini dikembangkan menjadi tim 8 karyawan AI: riset, pemeriksa kualitas (QC), persetujuan lewat HP, banyak
  channel, dan versi bahasa lain.
- **Langsung lengkap:** kalau kamu ingin tim itu langsung bekerja tanpa membangun 13 bab lagi,
  [Paket Lengkap](https://sharealles.web.id/produk/kantor-ai-lengkap) berisi sistem yang saya pakai sendiri setiap
  hari, dan Claude yang memasangnya untukmu.
