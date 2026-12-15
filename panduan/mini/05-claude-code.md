# 05 — Claude Code (otak agen)

> **Setelah bab ini kamu bisa:**
> - memasang **Claude Code** dan masuk dengan akun Claude Pro;
> - menyuruh Claude menjawab langsung dari terminal.
>
> **Kenapa penting:** Mulai bab ini, komputermu bisa “bertanya” ke Claude sendiri. Inilah yang membuat kantor bisa bekerja tanpa kamu.
>
> **Untuk AI yang memandu:** langkah login adalah 🙋 dan memakai browser. Minta pemakai menjalankannya sendiri, lalu
> tunggu konfirmasi. Jangan pernah meminta kode login atau password ditempel di chat.

## Kenapa Claude Code?

Bedanya sederhana:

- **Claude di claude.ai** = kamu **mengobrol** dengan Claude lewat browser.
- **Claude Code** = Claude yang bisa **disuruh langsung oleh komputermu**, tanpa jendela chat.

Contohnya, program kantormu cukup menjalankan satu baris ini setiap pagi:

```
claude -p "Tulis naskah tentang penemuan microwave"
```

Lalu Claude menulis naskahnya, sendiri. Semua memakai **langganan Claude Pro kamu sendiri**, tanpa biaya tambahan per
pemakaian.

Bab ini ada **3 langkah**, sekitar **10 menit**: pasang, masuk dengan akunmu, lalu uji.

## Bagaimana dengan aplikasi Claude Desktop?

Ada juga aplikasi **Claude Desktop** (tab **Code**) yang tampilannya seperti chat biasa, dengan tombol izin dan daftar
file. Ringkasnya:

- **Wajib:** perintah `claude` di terminal (langkah 1–3 di bawah). Jadwal otomatis kantormu memakai ini.
- **Pilihan:** aplikasi Claude Desktop, supaya lebih nyaman saat kamu sendiri ingin mengobrol dengan Claude, misalnya
  meminta Claude memandu tutorial ini atau memasang Paket Lengkap.

Keduanya memakai akun Claude Pro yang sama.

::: jalur windows mac
**Memasang Claude Desktop (pilihan):** unduh dari [claude.ai/download](https://claude.ai/download), pasang seperti
aplikasi biasa, lalu masuk dengan akun Claude Pro kamu. Buka tab **Code**, pilih folder kerja kamu (misalnya
`kantor-mini`), lalu ketik permintaan kamu seperti di chat. Setiap kali Claude ingin menjalankan perintah, muncul
tombol untuk mengizinkannya.
:::

::: jalur vps
Untuk jalur VPS, perintah `claude` dipasang **di server** (langkah di bawah), karena agen bekerja di server. Claude
Desktop di laptop tetap boleh dipakai untuk mengobrol dan memandu; Claude di laptop menjalankan perintah server lewat
`ssh`.
:::

## Langkah

### 1. Pasang Claude Code

::: jalur windows
```powershell
irm https://claude.ai/install.ps1 | iex
```

Setelah selesai, **tutup lalu buka lagi PowerShell**, kemudian periksa:

```powershell
claude --version
```
:::

::: jalur mac
```mac
curl -fsSL https://claude.ai/install.sh | bash
```

Setelah selesai, **tutup lalu buka lagi Terminal**, kemudian periksa:

```mac
claude --version
```
:::

::: jalur vps
Jalankan di **server** (prompt `ubuntu@…`):

```bash
curl -fsSL https://claude.ai/install.sh | bash
grep -q '.local/bin' ~/.bashrc || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
claude --version
```
:::

```hasil
2.0.14 (Claude Code)
```

Angka versinya boleh berbeda.

### 2. 🙋 Login dengan akun Claude Pro

Jalankan:

::: jalur windows
```powershell
claude
```
:::

::: jalur mac
```mac
claude
```
:::

::: jalur vps
```bash
claude
```
:::

Lalu ikuti petunjuk di layar:

1. Pilih **tema warna** dengan tombol panah, lalu tekan Enter.

![Ilustrasi: memilih tema warna Claude Code dengan tombol panah](/aset/layar-b05-tema.png)

2. Pilih **Claude account with subscription** (login dengan akun langganan), lalu tekan Enter.

![Ilustrasi: memilih login dengan akun langganan Claude](/aset/layar-b05-login.png)

3. Login di browser:

::: jalur windows mac
   Browser terbuka sendiri. Masuk dengan akun Claude Pro kamu, lalu klik **Authorize** (Izinkan). Kembali ke terminal.
:::

::: jalur vps
   Server tidak punya browser, jadi terminal menampilkan sebuah **tautan panjang**. Salin tautan itu, buka di browser
   laptop, masuk dengan akun Claude Pro, lalu klik **Authorize**. Browser menampilkan **kode**. Salin kode itu, tempel
   di terminal server, lalu tekan Enter.

![Ilustrasi: di VPS, salin tautan login ke browser laptop lalu tempel kodenya kembali ke terminal](/aset/layar-b05-vps.png)
:::

4. Bila ditanya soal izin folder atau keamanan, pilih **Yes** / **Continue**.
5. Setelah muncul tampilan percakapan Claude, ketik `/exit` lalu Enter untuk keluar.

### 3. Uji: suruh Claude menjawab dari terminal

::: jalur windows
```powershell
claude -p "Jawab dengan satu kata saja: siap"
```
:::

::: jalur mac
```mac
claude -p "Jawab dengan satu kata saja: siap"
```
:::

::: jalur vps
```bash
claude -p "Jawab dengan satu kata saja: siap"
```
:::

```hasil
siap
```

Inilah cara program kita nanti memberi tugas ke agen AI: tanpa jendela chat, langsung dari terminal.

## Cek berhasil

Centang semuanya:

- [ ] `claude --version` menampilkan angka versi.
- [ ] Kamu sudah login dengan akun Claude Pro.
- [ ] Perintah di langkah 3 dijawab `siap` (atau sangat mirip).

Semua tercentang? Komputermu sekarang bisa memberi tugas ke Claude sendiri. Tahap 2 hampir selesai.

## Kalau gagal

- **`claude` tidak dikenali / `command not found`**: terminal belum dibuka ulang. Tutup lalu buka lagi. Di Mac atau VPS
  yang masih gagal, jalankan `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc` (Mac) atau `~/.bashrc` (VPS),
  lalu buka terminal baru.
- **Windows: "Claude Code on Windows requires git-bash"**: Git belum terpasang. Ulangi langkah Git di bab 04, lalu buka
  PowerShell baru.
- **Windows: "running scripts is disabled on this system"**: jalankan dulu
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (ketik `Y` lalu Enter), kemudian ulangi perintah pemasangan.
- **Diminta login terus / `Invalid API key`**: jalankan `claude`, ketik `/login`, lalu pilih akun langganan.
- **"You've hit your … limit"**: kuota Claude Pro kamu sedang habis. Tunggu sampai jam reset yang disebutkan.
- **Tautan login tidak bisa dibuka (VPS)**: pastikan kamu menyalin tautannya utuh. Tautannya panjang dan bisa terpotong
  ke beberapa baris.

**Berikutnya:** [06 — Folder kantor](06-kode-kantor.md)
