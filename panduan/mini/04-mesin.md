# 04 — Menyiapkan Mesin

> **Setelah bab ini kamu bisa:**
> - memasang tiga program pendukung: **Node.js** (pembuat video), **Python** (program utama), dan **ffmpeg** (pengolah suara & video);
> - di jalur VPS: menyewa server dan masuk ke dalamnya.
>
> **Kenapa penting:** Ini “bahan bangunan” kantormu. Cukup dipasang sekali, lalu dipakai terus.
>
> **Untuk AI yang memandu:** ikuti jalur pemakai (windows / mac / vps). Jalankan satu kotak demi satu kotak dan periksa
> hasilnya sebelum lanjut. Di jalur VPS, jangan pernah meminta isi kunci SSH rahasia (file tanpa `.pub`).

## Gambaran bab ini

Kantormu butuh tiga "alat kerja". Kamu tidak perlu paham isinya, cukup memasangnya:

| Alat | Ibaratnya | Dipakai untuk |
|---|---|---|
| **Node.js** | Studio animasi | Membuat video |
| **Python** | Manajer kantor | Menjalankan semua program utama |
| **ffmpeg** | Tukang potong rekaman | Mengolah suara dan video |

Semuanya program resmi dan gratis. Kamu hanya menyalin beberapa kotak perintah, lalu **menunggu**. Bagian paling lama
adalah menunggu unduhan selesai.

::: jalur windows
## Laptop Windows

Ada **3 langkah**, sekitar **10–15 menit**.

Kita memakai **winget**, "toko aplikasi" bawaan Windows yang bisa dipakai dari terminal. Dengannya, satu perintah
langsung mengunduh dan memasang program resmi.

### 1. Pasang Node.js, Python, ffmpeg, dan Git

Buka **PowerShell** (bab 01), lalu salin dan jalankan:

```powershell
winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
```

Tiap program butuh 1–3 menit. Bila muncul jendela **"Izinkan aplikasi ini membuat perubahan?"**, klik **Ya**.

```hasil
Found Node.js LTS [OpenJS.NodeJS.LTS] Version 22.x
...
Successfully installed
```

Git dibutuhkan oleh Claude Code di Windows (bab 05).

### 2. 🙋 Tutup lalu buka lagi PowerShell

Program yang baru dipasang baru dikenali oleh PowerShell **yang dibuka setelahnya**. Tutup jendela PowerShell, lalu
buka lagi seperti di bab 01.

### 3. Periksa semuanya terpasang

```powershell
node --version
py -3.12 --version
ffmpeg -version | Select-Object -First 1
git --version
```

```hasil
v22.11.0
Python 3.12.7
ffmpeg version 7.1-full_build-www.gyan.dev ...
git version 2.47.0.windows.1
```

Angka versinya boleh berbeda, asalkan tidak ada pesan galat.
:::

::: jalur mac
## Laptop Mac

Ada **4 langkah**, sekitar **15–20 menit**.

Kita memakai **Homebrew**, "toko aplikasi" untuk terminal Mac yang paling banyak dipakai. Dengannya, satu perintah
langsung mengunduh dan memasang program.

### 1. Pasang Homebrew

```mac
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

- Terminal meminta **password Mac** kamu (password untuk login ke Mac). Saat diketik, **hurufnya tidak muncul**.
  Itu normal. Ketik saja, lalu tekan Enter.
- Tekan **Enter** saat diminta melanjutkan.
- Bila muncul jendela memasang **Command Line Tools**, klik **Install**. Ini butuh beberapa menit.

### 2. 🙋 Tambahkan Homebrew ke terminal (khusus Mac Apple M1/M2/M3/M4)

Cek jenis Mac kamu: klik logo Apple di pojok kiri atas, lalu **About This Mac**. Bila tertulis **Chip Apple M…**,
jalankan:

```mac
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv)"
```

Bila tertulis **Processor Intel**, lewati langkah ini.

### 3. Pasang Node.js, Python, dan ffmpeg

```mac
brew install node python@3.12 ffmpeg
```

Butuh 3–10 menit. Tunggu sampai prompt muncul lagi.

### 4. Periksa semuanya terpasang

```mac
node --version
python3.12 --version
ffmpeg -version | head -1
```

```hasil
v22.11.0
Python 3.12.7
ffmpeg version 7.1 Copyright (c) 2000-2024 the FFmpeg developers
```

Angka versinya boleh berbeda, asalkan tidak ada pesan galat.
:::

::: jalur vps
## VPS

Ada **9 langkah**, sekitar **30–45 menit**. Jangan khawatir: langkah 1–4 adalah menyewa server dan masuk ke dalamnya,
langkah 5–9 hanya menyalin kotak perintah lalu menunggu. Kamu **tidak perlu memahami isi perintahnya**; setiap kotak
sudah diuji.

### 1. 🙋 Sewa VPS

VPS bisa disewa di banyak penyedia, lokal maupun luar negeri. Pilih yang punya pusat data **Jakarta atau Singapura**
supaya cepat. Saat membuat server, pilih:

- **Sistem operasi:** **Ubuntu 24.04 LTS**
- **Ukuran:** minimal **2 vCPU, 4 GB RAM, 40 GB disk**
- **Autentikasi:** *SSH key* bila ada pilihan ini (kuncinya dibuat di langkah 2). Bila hanya ada password, tidak
  apa-apa. Pakai password dulu.

Setelah server jadi, catat dua hal dari panel penyedia:
- **Alamat IP**, misalnya `103.45.67.89`;
- **Nama pengguna**, biasanya `ubuntu` atau `root`.

Di panduan ini, ganti `1.2.3.4` dengan IP server kamu, dan `ubuntu` dengan nama pengguna kamu.

### 2. 🙋 Buat kunci SSH di laptop

**SSH** adalah cara masuk ke server lewat terminal. **Kunci SSH** seperti kunci rumah digital: lebih aman daripada
password, dan kamu tidak perlu mengetik password setiap kali masuk. Kunci ini terdiri dari dua file:
- **kunci publik** (`kantor_mini.pub`): seperti gembok, aman diberikan ke server;
- **kunci rahasia** (`kantor_mini`): seperti anak kunci, **jangan pernah dibagikan**, termasuk ke AI.

Jalankan di terminal **laptop** sesuai laptop kamu:

```powershell
mkdir "$HOME\.ssh" -Force | Out-Null
ssh-keygen -t ed25519 -f "$HOME\.ssh\kantor_mini"
Get-Content "$HOME\.ssh\kantor_mini.pub"
```

```mac
ssh-keygen -t ed25519 -f ~/.ssh/kantor_mini
cat ~/.ssh/kantor_mini.pub
```

Saat ditanya *passphrase*, tekan **Enter** dua kali (boleh dikosongkan). Baris terakhir yang muncul diawali
`ssh-ed25519 …`. Itulah **kunci publik** kamu.

### 3. 🙋 Pasang kunci publik di server

Salin seluruh baris `ssh-ed25519 …` tadi, lalu tempel di panel penyedia VPS (menu **SSH Keys**), kemudian pasang ke
server kamu. Caranya berbeda-beda di tiap penyedia. Biasanya ada saat membuat server, atau di menu server → *Access*.

Bila penyedia kamu hanya memberi password, masuk dulu dengan password (langkah 4, tanpa bagian `-i …`), lalu jalankan
di server: `mkdir -p ~/.ssh && nano ~/.ssh/authorized_keys`. Tempel baris kunci, tekan **Ctrl + O**, Enter, lalu
**Ctrl + X**.

### 4. 🙋 Masuk ke server

```powershell
ssh -i "$HOME\.ssh\kantor_mini" ubuntu@1.2.3.4
```

```mac
ssh -i ~/.ssh/kantor_mini ubuntu@1.2.3.4
```

Saat pertama kali, muncul pertanyaan `Are you sure you want to continue connecting (yes/no)?`. Ketik **yes** lalu Enter.

```hasil
Welcome to Ubuntu 24.04.1 LTS (GNU/Linux 6.8.0-45-generic x86_64)
...
ubuntu@nama-server:~$
```

Prompt sekarang berubah menjadi `ubuntu@…:~$`. Artinya **kamu sedang berada di dalam server**. Semua kotak berlabel
**Di server (VPS)** dijalankan di sini. Untuk keluar dari server, ketik `exit`.

### 5. Bila kamu masuk sebagai root

Bila nama penggunanya `root`, buat pengguna biasa bernama `bos` supaya lebih aman, lalu keluar dan masuk lagi sebagai `bos`:

```bash
adduser --disabled-password --gecos "" bos && usermod -aG sudo bos
echo "bos ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/bos
mkdir -p /home/bos/.ssh && cp ~/.ssh/authorized_keys /home/bos/.ssh/ && chown -R bos:bos /home/bos/.ssh
exit
```

Setelah itu, masuk lagi dengan `bos@1.2.3.4` sebagai pengganti `ubuntu@1.2.3.4`.

### 6. Perbarui server & atur zona waktu WIB

```bash
sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y curl ca-certificates tzdata cron unzip
sudo ln -sf /usr/share/zoneinfo/Asia/Jakarta /etc/localtime && echo "Asia/Jakarta" | sudo tee /etc/timezone
date
```

Terminal akan menampilkan banyak tulisan yang bergulir. Itu normal, tunggu sampai prompt muncul lagi. Perintah pertama
bisa memakan beberapa menit. `date` harus menunjukkan jam WIB yang benar (jadwal produksi memakai jam
ini). Bila kamu di WITA/WIT, ganti `Asia/Jakarta` dengan `Asia/Makassar` atau `Asia/Jayapura`.

### 7. Memori cadangan (swap) & firewall

Membuat video memakai banyak memori. **Swap** adalah memori cadangan di disk agar server tidak kehabisan memori.
**Firewall** menutup semua pintu server kecuali pintu SSH.

```bash
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
sudo ufw allow OpenSSH && sudo ufw --force enable
free -h
```

### 8. Pasang Node.js, Python, ffmpeg, dan pustaka untuk membuat video

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs python3-venv python3-pip ffmpeg git
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 \
  libgbm1 libasound2t64 libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 \
  libcairo2 libcups2t64 fonts-noto-color-emoji
```

Baris ketiga memasang pustaka yang dibutuhkan "browser tanpa layar" yang dipakai Remotion untuk membuat video, ditambah
font emoji.

### 9. Periksa semuanya terpasang

```bash
node --version && python3 --version && ffmpeg -version | head -1 && date +%Z
```

```hasil
v22.11.0
Python 3.12.3
ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers
WIB
```
:::

## Cek berhasil

Jalankan kotak **Periksa semuanya terpasang** di jalurmu, lalu centang:

- [ ] Muncul versi **Node.js** (v20 atau lebih baru).
- [ ] Muncul versi **Python** (3.11, 3.12, atau 3.13).
- [ ] Muncul versi **ffmpeg**.
- [ ] Tidak ada pesan galat (*error*, *not found*, *not recognized*).

Angka versimu boleh berbeda dari contoh. Yang penting ketiganya muncul.

## Kalau gagal

- **`winget` tidak dikenali (Windows)**: buka **Microsoft Store**, cari **App Installer**, lalu klik **Update/Get**.
  Setelah itu buka PowerShell baru.
- **`node` atau `py` tidak dikenali setelah dipasang (Windows)**: PowerShell belum dibuka ulang. Tutup semua jendela
  PowerShell lalu buka lagi. Bila masih gagal, restart laptop.
- **`python` membuka Microsoft Store (Windows)**: pakai perintah `py -3.12` seperti di panduan, bukan `python`.
- **`brew: command not found` (Mac)**: jalankan langkah 2 jalur Mac (khusus chip Apple M), lalu tutup dan buka lagi Terminal.
- **`Permission denied (publickey)` (VPS)**: kunci publik belum terpasang di server, atau nama pengguna salah. Ulangi
  langkah 3, atau cek nama pengguna di panel penyedia.
- **`Connection timed out` (VPS)**: cek alamat IP, dan pastikan firewall di panel penyedia mengizinkan port 22.
- **`E: Unable to locate package libasound2t64` (VPS)**: server kamu bukan Ubuntu 24.04. Ganti `libasound2t64` dengan
  `libasound2` dan `libcups2t64` dengan `libcups2`, atau buat ulang server dengan Ubuntu 24.04.
- **`fallocate failed` (VPS)**: swap sudah ada. Lewati baris swap.

**Berikutnya:** [05 — Claude Code](05-claude-code.md)
