# 01 — Kenalan dengan Terminal

> **Setelah bab ini kamu bisa:**
> - membuka terminal di komputermu;
> - menyalin perintah dari panduan, menjalankannya, dan membaca hasilnya.
>
> **Kenapa penting:** Ini satu-satunya keterampilan teknis yang kamu butuhkan untuk seluruh tutorial. Kalau ini bisa, sisanya tinggal mengikuti.
>
> **Untuk AI yang memandu:** tanyakan dulu laptopnya Windows atau Mac. Pandu latihan di bab ini sampai pemakai
> berhasil menjalankan perintah pertamanya dan merasa nyaman.

## Apa itu terminal?

Bayangkan terminal sebagai **jendela chat dengan komputermu**.

- Biasanya kamu memakai komputer dengan **mengklik**.
- Di terminal, kamu **mengetik satu perintah**, lalu komputer **membalas** dengan hasilnya.

Kabar baiknya: kamu **tidak perlu menghafal apa pun**. Setiap perintah sudah ditulis di kotak hitam. Tugasmu hanya tiga:

1. **Salin** perintahnya.
2. **Tempel** di terminal.
3. Tekan **Enter**.

Terminal aman selama kamu hanya menjalankan perintah dari panduan ini.

## Langkah

### 1. 🙋 Buka terminal

::: jalur windows
Di Windows, terminalnya bernama **PowerShell**:

1. Tekan tombol **Windows** di keyboard (atau klik Start).
2. Ketik `powershell`.
3. Klik **Windows PowerShell** (bukan yang bertuliskan "ISE").

Muncul jendela biru atau hitam dengan tulisan seperti `PS C:\Users\Nama>`. Tulisan ini disebut **prompt**: tanda bahwa
terminal siap menerima perintah.

Di Windows 11 mungkin yang terbuka bernama **Terminal**. Itu sama saja, isinya PowerShell.
:::

::: jalur mac
Di Mac, aplikasinya bernama **Terminal**:

1. Tekan **Command (⌘) + Spasi** untuk membuka Spotlight.
2. Ketik `terminal`, lalu tekan **Enter**.

Muncul jendela putih atau hitam dengan tulisan seperti `nama@MacBook ~ %`. Tulisan ini disebut **prompt**: tanda
bahwa terminal siap menerima perintah.
:::

::: jalur vps
Jalur VPS tetap dimulai dari **laptop kamu**: dari terminal laptop, kamu akan "masuk" ke server (bab 04).
Jadi buka dulu terminal di laptop kamu:

- **Windows:** tekan tombol Windows, ketik `powershell`, klik **Windows PowerShell**.
- **Mac:** tekan **Command (⌘) + Spasi**, ketik `terminal`, tekan Enter.
:::

### 2. 🙋 Cara menyalin dan menempel perintah

Setiap kotak perintah di panduan ini punya tombol **Salin** di pojok kanan atas. Label di kiri atas memberi tahu
**di mana** perintah itu dijalankan (PowerShell Windows, Terminal Mac, atau Server).

1. Klik **Salin** pada kotak perintah.
2. Klik di dalam jendela terminal.
3. **Tempel**:
   - **Windows (PowerShell):** klik kanan di jendela, atau tekan **Ctrl + V**.
   - **Mac (Terminal):** tekan **Command (⌘) + V**.
4. Tekan **Enter** untuk menjalankan.

Satu kotak boleh berisi beberapa baris. Tidak apa-apa: salin semuanya sekaligus, tempel, lalu Enter. Terminal
menjalankannya baris demi baris.

### 3. 🙋 Latihan pertama: menyapa komputer

Salin dan jalankan perintah ini:

::: jalur windows
```powershell
echo "Halo, saya siap belajar"
Get-Date
```
:::

::: jalur mac vps
```laptop
echo "Halo, saya siap belajar"
date
```
:::

```hasil
Halo, saya siap belajar
Senin, 9 November 2026 10:15:30
```

Komputer mengulang kalimatmu, lalu menampilkan tanggal dan jam hari ini (tanggalnya pasti berbeda dengan contoh di
atas, itu normal).

Selamat, kamu baru saja menjalankan perintah pertamamu! Semua bab berikutnya memakai cara yang persis sama.

### 4. Istilah yang akan sering muncul

| Istilah | Artinya |
|---|---|
| **Perintah** | Teks yang kamu jalankan di terminal |
| **Folder** (direktori) | Sama dengan folder di File Explorer / Finder |
| `cd` | Singkatan *change directory*: pindah ke folder lain. Contoh: `cd kantor-mini` |
| `~` atau `$HOME` | Folder utama akun kamu (mis. `C:\Users\Nama` atau `/Users/nama`) |
| **Galat** (error) | Pesan bahwa perintah gagal. Biasanya ada petunjuknya. Jangan panik |

### 5. Lima kebiasaan yang membuatmu jarang macet

1. **Satu kotak, tunggu selesai.** Kotak dianggap selesai saat prompt (`PS C:\...>` atau `... %`) muncul lagi.
2. **Lama itu normal.** Memasang program bisa beberapa menit. Selama belum ada prompt baru, tunggu saja.
3. **Baca baris terakhir.** Ada kata *error*, *failed*, atau *not found*? Berhenti dulu, buka bagian **Kalau gagal**
   di bab itu.
4. **Tutup-buka tidak merusak apa pun.** Bingung? Tutup terminal, buka lagi.
5. **Boleh bertanya ke AI.** Salin pesan galatnya, tempel ke Claude, tanyakan artinya.

## Cek berhasil

Centang semuanya:

- [ ] Kamu bisa membuka terminal sendiri.
- [ ] Kamu bisa menempel perintah dan menekan Enter.
- [ ] Muncul tulisan `Halo, saya siap belajar` dan tanggal hari ini.

Semua tercentang? Kamu sudah punya satu-satunya keterampilan teknis yang dibutuhkan tutorial ini.

## Kalau gagal

- **Tidak bisa menempel dengan Ctrl + V di PowerShell**: klik kanan di dalam jendela PowerShell untuk menempel.
- **Muncul tanda `>>` dan perintah tidak jalan**: ada tanda kutip yang tidak tertutup. Tekan **Ctrl + C**, lalu salin
  ulang perintahnya dengan tombol **Salin**.
- **Jendela langsung tertutup**: kamu mungkin membuka file, bukan aplikasi. Buka PowerShell atau Terminal lewat Start /
  Spotlight seperti di langkah 1.

**Berikutnya:** [02 — Pilih jalur](02-pilih-jalur.md)
