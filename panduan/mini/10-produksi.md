# 10 — Satu Perintah untuk Semuanya

> **Setelah bab ini kamu bisa:**
> - menjalankan seluruh pekerjaan kantor dengan **satu perintah**: topik → naskah → suara → video;
> - melanjutkan dari tahap terakhir bila terputus di tengah jalan.
>
> **Kenapa penting:** Mulai sekarang kamu tidak perlu menjalankan langkah satu per satu lagi.
>
> **Untuk AI yang memandu:** produksi ini memakai kuota Claude (sekali menulis naskah) dan butuh 5–15 menit. Beri tahu
> pemakai sebelum menjalankannya.

## Cara kerjanya

Program `produksi.py` adalah "manajer" kantor. Urutan kerjanya:

1. Mengambil topik teratas dari `topik.txt` yang belum `[selesai]`. Bila daftarnya kosong, agen penulis memilih sendiri.
2. Memanggil **agen penulis** di folder `penulis/` (seperti bab 07), lalu menyimpan naskahnya.
3. Menjalankan **program suara** (bab 08).
4. Membuat **video** (bab 09).
5. Menandai topiknya `[selesai]`, lalu mengunggah ke YouTube bila sudah terhubung (bab 11).

Semua hasil disimpan di folder `hasil/<tanggal hari ini>/`. **Tahap yang hasilnya sudah ada akan dilewati.** Jadi bila
produksi terputus (misalnya kuota Claude habis atau laptop mati), jalankan lagi perintah yang sama dan produksi
lanjut dari tahap terakhir, tanpa mengulang dari awal.

Kamu sudah membuat `produksi.py` di bab 09 (langkah 5). Bab ini menjalankannya untuk pertama kali.



## Langkah

### 1. Jalankan produksi pertama (tanpa unggah)

`--tanpa-unggah` artinya video dibuat tapi belum diunggah. YouTube baru dihubungkan di bab 11.

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py --tanpa-unggah
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py --tanpa-unggah
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py --tanpa-unggah
```
:::

```hasil
[05:00:01] Topik: Microwave — Percy Spencer dan cokelat yang meleleh di sakunya (1945)
[05:00:58] Naskah: Cokelat Meleleh di Saku, Lahirlah Microwave 🍫 (108 kata)
[05:01:04] Suara: 108 kata, ±44 detik
[05:08:40] Video: ...\kantor-mini\hasil\2026-11-09\video.mp4
```

Selama berjalan, jangan tutup terminal. Bagian terlama adalah pembuatan video.

### 2. 🙋 Tonton video hari ini

Videonya ada di folder `hasil` bertanggal hari ini.

::: jalur windows
```powershell
Invoke-Item "hasil\$(Get-Date -Format yyyy-MM-dd)\video.mp4"
```
:::

::: jalur mac
```mac
open "hasil/$(date +%F)/video.mp4"
```
:::

::: jalur vps
Dari **terminal laptop** (ganti tanggal dan `ubuntu@1.2.3.4`):

```powershell
scp -i "$HOME\.ssh\kantor_mini" ubuntu@1.2.3.4:kantor-mini/hasil/2026-11-09/video.mp4 "$HOME\Downloads\"
```

```mac
scp -i ~/.ssh/kantor_mini ubuntu@1.2.3.4:kantor-mini/hasil/2026-11-09/video.mp4 ~/Downloads/
```
:::

### 3. Lihat isi folder hasil

Setiap produksi meninggalkan file-file berikut di `hasil/<tanggal>/`:

| File | Isinya |
|---|---|
| `topik.txt` | Topik hari ini |
| `naskah.json` | Naskah dari agen penulis |
| `narasi.mp3`, `kata.json` | Suara & waktu tiap kata |
| `props.json` | Data yang dikirim ke pembuat video |
| `video.mp4` | Video jadi |
| `youtube.json` | Alamat video di YouTube (setelah bab 11) |

Ingin membuat ulang naskah hari ini? Hapus `naskah.json`, `kata.json`, dan `video.mp4` di folder tanggal itu, lalu
jalankan produksi lagi.

## Cek berhasil

Kamu berhasil bila baris terakhir log berbunyi `Video: …video.mp4`, videonya bisa diputar, dan baris topik pertama di
`topik.txt` sekarang diawali `[selesai …]`.

## Kalau gagal

- **`Claude gagal / kuota habis`**: tunggu sampai jam reset kuota, lalu jalankan lagi perintah yang sama. Produksi
  lanjut dari tahap terakhir.
- **`Claude tidak menjawab dengan benar`**: coba jalankan lagi. Bila terus gagal, uji agen secara langsung seperti di
  bab 07 untuk melihat pesan lengkapnya.
- **Video gagal dibuat**: jalankan uji video bab 09 untuk melihat pesan galatnya.
- **Ingin topik baru tapi topik hari ini sudah dipakai**: hapus folder `hasil/<tanggal hari ini>`, lalu jalankan lagi.

**Berikutnya:** [11 — Hubungkan YouTube](11-youtube.md)
