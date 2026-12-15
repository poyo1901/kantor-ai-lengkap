# Kantor AI Mini — Panduan dari Nol (Laptop atau VPS)

> Panduan ini bisa **dibaca sendiri** atau **dipandu AI**. Bila memakai AI (Claude Code di laptop kamu), katakan:
> *"Baca panduan/AGENTS.md lalu pandu saya dari awal."*

## Yang akan kamu bangun

Satu "kantor" kecil di **laptop kamu** atau di **VPS**, yang **setiap hari otomatis**:

1. meminta **satu agen AI** (agen penulis naskah) menulis naskah YouTube Short dari daftar topik kamu,
2. mengubah naskah menjadi **suara narasi** (Edge TTS, gratis),
3. membuat **video animasi 1080×1920** dengan subtitle per kata (Remotion),
4. **mengunggah ke YouTube** sebagai private dengan jadwal tayang, sehingga kamu masih bisa menontonnya dulu.

Panduan ini ditulis untuk orang yang **belum pernah memakai terminal**. Semua kode sudah ditulis di panduan
(bab 06–12): kamu membuat setiap file dengan menyalin isi kotak hijau, tanpa perlu memahami kodenya. Lihat dulu [00 — Gambaran](../00-gambaran.md).

## Daftar bab

| Bab | Isi | Waktu |
|---|---|---|
| [01 — Kenalan dengan terminal](01-terminal.md) | Membuka terminal, salin-tempel perintah, latihan pertama | 10 mnt |
| [02 — Pilih jalur](02-pilih-jalur.md) | Laptop Windows, laptop Mac, atau VPS | 5 mnt |
| [03 — Akun](03-akun.md) | Claude Pro, akun Google, channel YouTube | 15 mnt |
| [04 — Menyiapkan mesin](04-mesin.md) | Pasang Node.js, Python, ffmpeg (VPS: sewa & masuk server) | 20–40 mnt |
| [05 — Claude Code](05-claude-code.md) | Pasang & login "otak" agen | 10 mnt |
| [06 — Folder kantor](06-kode-kantor.md) | Buat folder kantor, siapkan Python, atur channel | 15 mnt |
| [07 — Agen penulis](07-penulis.md) | Buku aturan, keahlian, naskah pertama | 10 mnt |
| [08 — Suara](08-suara.md) | Naskah → narasi + waktu tiap kata | 5 mnt |
| [09 — Video](09-video.md) | Video animasi pertama | 15 mnt |
| [10 — Satu perintah](10-produksi.md) | Semua langkah dalam `produksi.py` | 15 mnt |
| [11 — YouTube](11-youtube.md) | Google Cloud, hubungkan channel, unggah terjadwal | 30 mnt |
| [12 — Otomatis](12-otomatis.md) | Jalan sendiri setiap pagi | 10 mnt |

Sudah selesai? Lanjut ke **tahap 4–5: tim lengkap** (bab 13–25, folder [lengkap/](../lengkap/)): 8 agen AI,
banyak channel, persetujuan dari HP, dan panel pemantauan.

Masalah? Lihat [99 — Masalah umum](../99-masalah-umum.md) (termasuk kamus istilah).

## Aturan baca

- **Blok jalur** (`::: jalur windows`, `::: jalur mac`, `::: jalur vps`) berisi langkah khusus untuk jalur itu. Di situs,
  hanya jalur pilihan kamu yang ditampilkan.
- **Label kotak perintah** menunjukkan tempat menjalankannya:
  `powershell` = PowerShell Windows, `mac` = Terminal Mac, `laptop` = terminal laptop (Mac atau VPS),
  `bash` = **di dalam server VPS**.
- **Kotak `buat …`** (kotak hijau **Isi file**) berisi isi file yang dibuat pemakai sendiri: salin seluruh isinya ke file
  itu persis apa adanya.
- **Kotak `buat …`** (tim lengkap) berisi isi file yang **kamu buat sendiri**. Salin seluruh isinya dengan tombol
  *Salin semua*.
- **Kotak `hasil`** = contoh yang seharusnya muncul di layar.
- 🙋 = langkah yang **harus kamu kerjakan sendiri** (klik di situs, login, membayar). AI tidak bisa melakukannya untuk kamu.
- Setiap bab diakhiri **Cek berhasil**. Jangan lanjut sebelum cek lulus.
