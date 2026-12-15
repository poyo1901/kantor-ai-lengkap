# 25 — Menjalankan Kantor Sehari-hari

> **Setelah bab ini kamu bisa:**
> - tahu persis apa yang kamu kerjakan setiap hari, minggu, dan bulan;
> - mengubah kantor (topik, suara, jam, model AI) dan mengenali tanda bahaya.
>
> **Kenapa penting:** Bab ini rujukan. Simpan dan buka lagi kapan pun kamu butuh.
>
> **Untuk AI yang memandu:** bab ini rujukan, bukan langkah pemasangan. Tanyakan dulu pemakai sudah sampai kantor mini
> atau tim lengkap, lalu jelaskan bagian yang relevan saja. Tanda **[Tim]** = hanya berlaku bila tim lengkap terpasang.

## Satu hari di kantor kamu

```
 05:00  produksi dimulai sendiri (jadwal bab 12 / bab 23)
 05:00–05:30  riset → naskah → suara → video → QC → publikasi
 ±05:30  [Tim]   video masuk Discord / panel: "menunggu persetujuan"
 kapan saja sebelum jam tayang  ANDA: tonton 1 menit, Setujui atau Tolak
 17:00  video tayang di YouTube
```

Di kantor mini, video langsung diunggah sebagai *private* terjadwal, dan kamu memeriksanya di YouTube Studio. Di tim lengkap,
video **tidak diunggah sebelum kamu menekan ✅** (kecuali `"persetujuan": "otomatis"`).

## Rutinitas harian (±5 menit)

| Kantor mini | [Tim] |
|---|---|
| Buka **YouTube Studio → Konten**. Tonton video terjadwal hari ini | Buka **Discord** (HP) atau **panel** (laptop). Tonton video yang menunggu |
| Layak → biarkan, tayang sendiri | Layak → **✅ Setujui** |
| Tidak layak → klik video → ubah ke **Private** (tidak tayang), atau hapus | Tidak layak → **❌ Tolak** dan tulis alasannya. Tim memperbaiki dan mengirim versi baru |
| Tidak ada video hari ini → lihat [Tanda bahaya](#tanda-bahaya) | Baca **laporan manajer**. Bagian "Perlu kamu lakukan" memberi tahu bila ada masalah |

### Cara menulis alasan tolak yang baik

Agen QC membaca alasan kamu, lalu menentukan siapa yang memperbaiki. Makin jelas alasannya, makin tepat perbaikannya.

| Kurang jelas | Jelas |
|---|---|
| "Jelek" | "Hook terlalu umum. Buka dengan tokoh dan kejadiannya, seperti 'Cokelat di saku insinyur ini meleleh'" |
| "Gambarnya salah" | "Adegan 3: tokohnya harus ilmuwan, bukan koki. Benda 🔥 tidak cocok, kalimatnya tentang jamur" |
| "Faktanya aneh" | "Kalimat 5 menyebut 'pertama di dunia'. Itu tidak ada di riset, hapus" |
| "Terlalu cepat" | "Suara terlalu cepat untuk anak muda. Turunkan kecepatan" (lalu ubah `kecepatan_suara` di config, lihat di bawah) |

Sebut **nomor kalimat atau nomor adegan** bila bisa. Keduanya terlihat di halaman video di panel.

## Rutinitas mingguan (±15 menit)

| Apa | Kantor mini | [Tim] |
|---|---|---|
| **Topik minggu depan** | Isi `topik.txt` (satu topik per baris), atau biarkan agen memilih | Periksa tab **Topik** di panel. Hapus yang tidak kamu suka, pindahkan yang penting ke atas. Daftar kosong = agen riset menyusun sendiri |
| **Belajar dari angka** | Lihat **YouTube Studio → Analitik**: video mana yang paling banyak ditonton? | Baca **laporan analis** (tab Laporan, setiap Minggu malam) |
| **Aturan tim** | Ubah gaya penulis di `penulis/CLAUDE.md` bila perlu | Jalankan `manajer.py usulan`, lalu **Setujui/Tolak** usulan di tab **Tim** |
| **Komentar** | Balas beberapa komentar di YouTube Studio. Interaksi membantu channel tumbuh | Sama |

## Rutinitas bulanan (±15 menit)

**1. Simpan cadangan** (bab 24 langkah 5). Yang paling berharga: pedoman agen, kamus pelafalan, dan pengaturan channel.

**2. Perbarui Claude Code dan suara Edge.**

::: jalur windows
```powershell
claude update
.venv\Scripts\python.exe -m pip install --upgrade edge-tts
```
:::

::: jalur mac
```mac
claude update
.venv/bin/python -m pip install --upgrade edge-tts
```
:::

::: jalur vps
```bash
claude update
.venv/bin/python -m pip install --upgrade edge-tts
```
:::

**3. Cek kuota.**
- **Claude**: buka [claude.ai](https://claude.ai) → **Settings → Usage**. Bila sering habis sebelum produksi selesai, lihat
  baris **Hemat kuota Claude** di tabel [Mengubah kantor](#mengubah-kantor) di bawah.
- **YouTube** [Tim, banyak channel]: Google Cloud Console → **APIs & Services → YouTube Data API v3 → Quotas**.
  Satu unggahan memakai ±1.600 dari 10.000 unit per hari.

**4. Cek ruang disk** (laptop: File Explorer / Finder; VPS di bawah). [Tim] `bersih.py` sudah membersihkan video
lama otomatis.

::: jalur vps
```bash
df -h ~
```

Kolom **Use%** di atas 85% = saatnya membersihkan: `cd ~/kantor-mini && .venv/bin/python bersih.py`.
:::

## Mengubah kantor

Semua pengaturan ada di file teks biasa. Ubah, simpan, dan perubahan berlaku di produksi berikutnya.
Cara membuka file: `notepad config.json` (Windows) atau `nano config.json` (Mac/VPS). Channel lain [Tim]:
`kanal/<nama>/config.json`.

| Ingin… | Caranya |
|---|---|
| Ganti topik besok | `topik.txt` (atau tab **Topik** di panel): taruh topiknya di baris paling atas |
| Ganti suara | `"suara"` di config. Indonesia: `id-ID-ArdiNeural` (pria), `id-ID-GadisNeural` (wanita). Inggris, misalnya `en-US-AndrewNeural`, `en-US-AvaNeural` |
| Suara lebih lambat/cepat | `"kecepatan_suara"`: `"+0%"` normal, `"+8%"` sedikit cepat, `"-5%"` lebih lambat |
| Ganti warna video | Kantor mini: `"warna"` dan `"aksen"`. [Tim] Agen editor video memilih warna latar sendiri; `"aksen"` tetap dipakai sebagai warna sorotan |
| Ganti jam tayang | `"jam_tayang"`, misalnya `"19:00"` |
| Ganti jam produksi | Kantor mini: ubah jam di jadwal bab 12 (ulangi langkahnya dengan jam baru). [Tim] `"jam_produksi"` di config |
| Produksi hanya hari tertentu | [Tim] `"hari": [0, 2, 4]` (0 = Senin … 6 = Minggu) |
| Libur besok saja | [Tim] Buat folder `hasil/<tanggal besok>` berisi file kosong bernama `.dimulai`. Jadwal menganggap hari itu sudah jalan |
| Jeda satu channel | [Tim] Hapus baris `"jam_produksi"` di config channel itu. Kembalikan untuk melanjutkan |
| Video langsung tayang tanpa ✅ | [Tim] `"persetujuan": "otomatis"`. Hanya bila kamu sudah percaya pada hasil QC |
| Hemat kuota Claude | `"model": "haiku"` (paling hemat) atau `"sonnet"` (bawaan). [Tim] Bisa per agen: `"model_riset": "haiku"`, `"model_penulis": "sonnet"` |
| Hasil lebih bagus (kuota lebih boros) | [Tim] `"model_penulis": "opus"` dan/atau `"model_video": "opus"` |
| Ubah aturan seorang agen | Kantor mini: `penulis/CLAUDE.md`. [Tim] `tim/<agen>/pedoman.md` (atau tab **Tim** di panel). Pedoman berlaku di atas keahlian, jadi lebih aman daripada menyunting keahlian |
| Simpan video lebih lama | [Tim] `"hapus_hari": 30` |

> **Hati-hati dengan tanda baca di config.json.** Setiap baris diakhiri koma, kecuali baris terakhir sebelum `}`. Teks
> diapit tanda kutip ganda `"…"`. Satu koma yang hilang membuat produksi gagal dengan pesan `JSONDecodeError`.

## Bertanya langsung ke agen

Setiap agen adalah Claude Code di foldernya sendiri. Kamu bisa **mengobrol** dengannya, misalnya untuk minta ide atau
menguji gaya baru, tanpa mengganggu produksi:

::: jalur windows
```powershell
cd $HOME\kantor-mini\tim\penulis
claude
```
:::

::: jalur mac
```mac
cd ~/kantor-mini/tim/penulis
claude
```
:::

::: jalur vps
```bash
cd ~/kantor-mini/tim/penulis
claude
```
:::

(kantor mini: folder `penulis`, bukan `tim/penulis`.)

Contoh pertanyaan:
- "Buatkan 5 hook alternatif untuk topik penemuan Velcro, ikuti teknik-cerita."
- "Baca pedoman.md. Apakah ada aturan yang saling bertentangan?"
- "Bandingkan dua hook ini, mana yang lebih kuat dan kenapa: …"

Ketik `/exit` untuk keluar. Obrolan ini memakai kuota Claude yang sama, jadi sebaiknya tidak dilakukan saat produksi
berjalan.

## Tanda bahaya

| Yang terlihat | Kemungkinan penyebab | Yang dilakukan |
|---|---|---|
| Tidak ada video hari ini | Laptop mati/tidur saat jam produksi; jadwal tidak jalan | Buka `hasil/log.txt` atau tab **Log**. Jalankan produksi manual (`produksi.py`, atau **▶ Mulai** di panel) |
| Log berisi `kuota habis` hampir setiap hari | Kuota Claude tidak cukup untuk jumlah video kamu | Pindah jam produksi ke dini hari, pakai model lebih hemat, atau kurangi jumlah channel |
| QC menolak 2–3 kali hampir setiap hari [Tim] | Aturan agen bertentangan, atau topiknya terlalu sulit | Baca `qc-riwayat.json` (halaman video di panel). Masalah yang berulang → jadikan pedoman agen yang bersangkutan |
| Riset sering menolak topik | Topik di `topik.txt` terlalu kabur atau sulit dicari sumbernya | Tulis topik lebih spesifik: nama tokoh + kejadian + tahun |
| `invalid_grant` / `401` saat mengunggah | Izin YouTube kedaluwarsa | Jalankan ulang `auth_youtube.py` (bab 11, atau bab 20 di tim lengkap) |
| Penayangan turun 2 minggu berturut-turut | Topik atau hook mulai membosankan | Baca laporan analis. Coba niche yang sedikit berbeda, atau setujui usulan analis |
| Disk hampir penuh | Video lama menumpuk | `bersih.py` [Tim], atau hapus folder `hasil/` lama secara manual |

Tabel pemulihan yang lebih rinci ada di bab 24 bagian **Pulih dari galat**.

## Tanggung jawab kamu sebagai pemilik channel

AI membantu memproduksi, tapi **channel tetap tanggung jawab kamu**:

- **Tonton sebelum tayang.** Agen bisa salah. Itulah gunanya tombol ✅.
- **Fakta di atas segalanya.** Bila penonton menunjukkan kesalahan di komentar, perbaiki: hapus atau jadikan private
  videonya, lalu tambahkan aturan di pedoman agen riset/penulis.
- **Hindari konten yang terasa massal dan berulang.** YouTube tidak menyukai video yang hampir sama dan diproduksi
  massal. Variasikan topik, sudut cerita, dan gaya. Jangan menambah channel lebih cepat daripada kemampuan kamu
  memeriksa hasilnya.
- **Ikuti aturan komunitas dan hak cipta YouTube.** Semua gambar, suara, dan musik di kantor ini dibuat sendiri oleh
  kode atau layanan suara yang mengizinkan pemakaian ini. Jangan menambahkan klip atau musik milik orang lain.

## Cek berhasil

Kamu siap menjalankan kantor bila tahu:

- di mana memeriksa video setiap hari, dan cara menolak dengan alasan yang jelas;
- file mana yang diubah untuk mengganti topik, suara, atau jam tayang;
- apa yang dilakukan bila hari ini tidak ada video.

Terima kasih sudah belajar sampai akhir. Semoga channel kamu tumbuh. 🚀
