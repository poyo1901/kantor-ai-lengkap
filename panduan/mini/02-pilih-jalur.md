# 02 — Pilih Jalur: Laptop atau VPS

> **Setelah bab ini kamu bisa:**
> - memilih tempat kantormu berjalan: **laptop sendiri** atau **VPS** (komputer sewaan);
> - tahu kelebihan dan kekurangan masing-masing.
>
> **Kenapa penting:** Setelah kamu memilih, setiap bab hanya menampilkan langkah untuk pilihanmu. Tidak ada langkah yang membingungkan.
>
> **Untuk AI yang memandu:** jelaskan perbedaannya singkat, berikan saran sesuai kebutuhan pemakai, lalu catat pilihannya
> (windows / mac / vps) di `setup-progres.json`. Gunakan pilihan ini untuk semua bab berikutnya.

## Bingung? Jawab satu pertanyaan ini

**Apakah laptopmu menyala setiap pagi pukul 05.00?**

- **Ya, atau aku hanya ingin mencoba dulu** → pilih **Laptop**. Gratis dan paling mudah.
- **Tidak, aku ingin video jalan terus tanpa memikirkan laptop** → pilih **VPS**.

Masih ragu? Pilih **Laptop**. Kamu bisa pindah ke VPS kapan saja, dan semua yang kamu pelajari tetap terpakai.

## Dua pilihan, dengan bahasa sederhana

- **Laptop** = kantormu ada **di laptopmu sendiri**. Gratis, tapi laptop harus menyala dan tersambung internet saat
  jam produksi.
- **VPS** = kantormu ada **di komputer sewaan** di pusat data. Komputer itu menyala 24 jam, tidak punya layar, dan kamu
  mengendalikannya dari terminal laptop. Laptopmu boleh dimatikan.

| | Laptop | VPS |
|---|---|---|
| Biaya tambahan | Gratis | ±Rp70–150 ribu/bulan |
| Harus menyala saat produksi | **Laptop** kamu | Server (selalu menyala) |
| Kesulitan setup | Lebih mudah | Sedikit lebih banyak langkah |
| Cocok untuk | Belajar & mencoba | Berjalan setiap hari tanpa repot |
| Kecepatan membuat video | Tergantung laptop (biasanya cepat) | ±5–10 menit per video |

Satu catatan: laptop lama atau RAM kurang dari 8 GB sebaiknya memilih **VPS**, karena membuat video cukup berat.

## Langkah

### 1. 🙋 Pilih jalur kamu

Klik salah satu. Pilihan ini tersimpan di browser kamu, dan bisa diganti kapan saja lewat tombol di atas setiap bab.

[[pilih-jalur]]

Jalur yang dipilih sekarang: **[[nama-jalur]]**

### 2. Yang akan dipasang

::: jalur windows mac
Di laptop kamu akan terpasang:
- **Node.js**: menjalankan program pembuat video;
- **Python**: menjalankan program utama dan program suara;
- **ffmpeg**: mengolah file suara dan video;
- **Claude Code**: "otak" agen AI.

Semuanya program resmi, gratis, dan bisa dihapus lagi kapan saja.
:::

::: jalur vps
Kamu akan:
1. menyewa VPS dengan sistem **Ubuntu 24.04**;
2. membuat **kunci SSH** di laptop (semacam kunci rumah digital untuk masuk ke server);
3. masuk ke server dari terminal laptop, lalu memasang Node.js, Python, ffmpeg, dan Claude Code **di server**.
:::

### 3. Spesifikasi minimum

::: jalur windows
- Windows 10 (versi 1809 atau lebih baru) atau Windows 11
- RAM 8 GB (disarankan 16 GB), ruang kosong 10 GB
:::

::: jalur mac
- macOS 13 Ventura atau lebih baru (Mac Intel atau Apple Silicon M1/M2/M3/M4)
- RAM 8 GB, ruang kosong 10 GB
:::

::: jalur vps
- VPS **Ubuntu 24.04**, minimal **2 vCPU, 4 GB RAM, 40 GB disk**
- Laptop apa saja (Windows atau Mac) untuk masuk ke server
:::

## Cek berhasil

Kamu berhasil bila tombol jalur di atas sudah menampilkan pilihan kamu, dan kotak di bab ini hanya menampilkan
penjelasan untuk jalur itu.

## Kalau gagal

- **Tombol jalur tidak berubah**: browser kamu mungkin memblokir penyimpanan situs (mode penyamaran). Pilihannya tetap
  berlaku selama tab ini terbuka.
- **Ragu memilih**: pilih **Laptop** dulu. Semua yang kamu pelajari tetap terpakai bila nanti pindah ke VPS.

**Berikutnya:** [03 — Akun yang dibutuhkan](03-akun.md)
