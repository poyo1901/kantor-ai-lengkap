# 00 — Gambaran: Apa yang Akan Kita Bangun

> **Setelah bab ini kamu bisa:**
> - menjelaskan dengan kata-katamu sendiri apa itu "kantor AI";
> - tahu apa saja yang perlu disiapkan (dan berapa biayanya);
> - memutuskan dengan tenang: belajar membangunnya sendiri, atau langsung pakai yang sudah jadi.
>
> Bab ini hanya dibaca, sekitar 5 menit. Belum ada yang perlu dipasang.
>
> **Untuk AI yang memandu:** jelaskan bab ini dengan bahasa sederhana (5–8 kalimat), lalu tanyakan apakah sudah jelas
> sebelum pindah ke bab 01.

## Intinya dalam 3 kalimat

1. Kamu akan membangun **"kantor kecil" di komputermu** yang isinya program dan AI.
2. Setiap pagi kantor ini **membuat satu video pendek (YouTube Shorts) sendiri**: menulis naskah, membacakannya,
   membuat animasinya, lalu mengunggahnya ke channelmu.
3. Tugasmu cukup **menonton sebentar sebelum video tayang**.

Kamu tidak perlu bisa coding. Semua perintah tinggal disalin, dan setiap langkah dijelaskan satu per satu.

## Dari mana tutorial ini berasal

Tutorial ini ditulis dari **sistem yang saya jalankan sendiri setiap hari**, bukan teori. Sistem saya berisi
**8 karyawan AI** (riset, penulis, pengisi suara, editor video, pemeriksa kualitas, publisher, analis, dan manajer)
yang membuat **sekitar 4 video sehari**, dalam bahasa Indonesia dan Inggris.

Tutorial ini mengajakmu membangunnya **pelan-pelan, dari yang paling kecil**. Isinya 26 bab, dibagi menjadi 5 tahap:

| Tahap | Isi | Hasil di akhir tahap |
|---|---|---|
| 1. Kenalan (bab 00–03) | Terminal, pilih laptop atau VPS, siapkan akun | Kamu siap mulai |
| 2. Siapkan komputer (bab 04–06) | Pasang program pendukung dan "otak" AI | Komputermu siap bekerja |
| 3. Video pertama tayang (bab 07–12) | Penulis naskah, suara, animasi, unggah, jadwal | **1 video tayang sendiri tiap pagi** |
| 4. Bentuk tim (bab 13–19) | Tambah karyawan AI satu per satu | Video lebih rapi dan diperiksa dulu |
| 5. Jalan sendiri (bab 20–25) | Analis, manajer, setujui dari HP, banyak channel, panel | Kantor berjalan sendiri dan makin pintar |

Tahap 1–3 adalah **kantor mini**: satu agen AI, satu video sehari. Tahap 4–5 mengembangkannya menjadi **tim lengkap**.
Kamu boleh berhenti di akhir tahap 3. Kantor mini sudah bekerja penuh.

## Hasil akhir tahap 3

Di akhir bab 12, komputermu (atau server sewaan) **membuat satu video YouTube Short setiap hari, sendiri**:

1. Sebuah **agen AI** memilih topik dan menulis naskah video 40–55 detik.
2. Naskah itu **dibacakan** oleh suara komputer berbahasa Indonesia.
3. Komputer **membuat video animasi** vertikal dengan subtitle yang muncul kata per kata.
4. Video **diunggah ke channel YouTube kamu** dan dijadwalkan tayang di jam yang kamu pilih.

Kamu tidak perlu mengedit video, merekam suara, atau mengunggah sendiri.

Contoh hasilnya bisa kamu tonton di halaman depan situs ini.

## Analogi: kantor kecil

Bayangkan sebuah kantor kecil. Isinya:

| Di kantor | Di sistem kita | Tugasnya |
|---|---|---|
| Penulis naskah | **Agen AI** (Claude) | Menulis naskah dari topik |
| Pengisi suara | Program suara (Edge TTS) | Membacakan naskah |
| Animator | Program video (Remotion) | Membuat video animasi |
| Petugas unggah | Program unggah | Mengirim video ke YouTube |
| Jam dinding | Jadwal otomatis | Memulai semuanya tiap pagi |

Setiap bagian dibangun di **satu bab**. Setiap bab yang berhasil "menyalakan satu ruangan" di denah kantor kamu.

## Apa itu agen AI?

**Claude** adalah AI buatan Anthropic, seperti ChatGPT. Biasanya kita mengobrol dengannya lewat aplikasi atau browser.

**Claude Code** adalah versi Claude yang bisa **diperintah dari komputer**, tanpa perlu kita mengetik di jendela chat.
Program kita cukup mengirim perintah seperti "tulis naskah tentang penemuan microwave", lalu Claude mengerjakannya dan
mengirim hasilnya kembali.

Agar Claude bekerja seperti "penulis naskah yang konsisten", kita beri dia:
- **buku aturan** (file `CLAUDE.md`): siapa dia, apa tugasnya, apa yang tidak boleh;
- **keahlian** (file *skill*): cara menulis naskah yang baik dan format jawabannya.

Itulah yang disebut **agen AI**: Claude + aturan + keahlian, untuk satu tugas tertentu.

## Kenapa videonya dibuat dari kode?

Video tidak dibuat dengan AI pembuat video (yang mahal dan hasilnya sering berubah-ubah). Animasinya **ditulis sebagai
kode**, lalu diubah menjadi file video MP4 oleh program bernama **Remotion**. Keuntungannya:

- **Gratis**, tidak butuh kartu grafis mahal.
- **Konsisten**: gaya video channel kamu selalu sama.
- **Mudah diubah**: ganti warna atau tata letak cukup di satu tempat.

## Satu hari di kantor kamu

```
05.00  Jadwal otomatis menyalakan kantor
05.01  Agen AI menulis naskah dari daftar topik kamu
05.02  Naskah dibacakan → file suara
05.03  Video dibuat (±5–10 menit)
05.12  Video diunggah ke YouTube, dijadwalkan tayang 17.00
siang  Kamu menonton di YouTube Studio (masih tersembunyi sampai jam tayang)
17.00  Video tayang
```

## Dua pilihan tempat: laptop atau VPS

Kantor ini bisa berjalan di **laptop kamu sendiri** (Windows atau Mac), atau di **VPS** (komputer sewaan di internet
yang menyala 24 jam). Bedanya dijelaskan lengkap di bab 02, dan kamu bisa memilih di sana.
Langkah-langkah di setiap bab akan menyesuaikan pilihan kamu.

## Yang dibutuhkan

| Kebutuhan | Untuk apa | Biaya |
|---|---|---|
| **Laptop** Windows 10/11 atau Mac | Tempat kamu mengikuti tutorial | Yang sudah kamu punya |
| Langganan **Claude Pro** | "Otak" para karyawan AI | ±US$20/bulan (bisa berhenti kapan saja) |
| Akun **Google** + channel YouTube | Tempat video tayang | Gratis |
| **VPS** (hanya bila memilih jalur VPS) | Komputer sewaan yang menyala 24 jam | ±Rp70–150 ribu/bulan |

**Waktu:** tahap 1–3 sekitar **3 jam**, boleh dicicil berhari-hari. Progresmu tersimpan otomatis.

## Batasan yang perlu kamu tahu sejak awal

- **Kuota Claude terbatas.** Satu video hanya memakai sebagian kecil kuota harian Claude Pro. Satu video per hari aman.
- **Aturan YouTube.** YouTube tidak suka konten massal yang berulang-ulang. Pilih tema yang jelas, cukup satu video
  per hari, dan **selalu tonton dulu** sebelum tayang.
- **AI bisa keliru.** Untuk konten fakta, kamu tetap pemeriksa terakhir.
- **Semua akun milikmu sendiri.** Claude, Google, dan YouTube memakai akunmu dan tunduk pada aturan masing-masing.

## Dua jalan, pilih yang paling cocok

**Jalan 1: belajar dan bangun sendiri (gratis).** Ikuti bab demi bab. Kamu akan paham cara kerja setiap bagian, dan
itu bekal yang berharga.

**Jalan 2: pakai yang sudah jadi.** Kalau waktumu sempit, atau kamu hanya ingin kantornya langsung bekerja,
**Paket Lengkap** berisi sistem yang saya pakai sendiri setiap hari: 8 karyawan AI, suara yang lebih natural,
film kartun berdialog, panel kendali, dan unggah ke Facebook. Kamu cukup mengunduh, menempelkan satu perintah ke
Claude, lalu Claude yang memasangnya untukmu. Lihat isinya di [halaman Paket Lengkap](https://sharealles.web.id/produk/kantor-ai-lengkap).

Dua jalan ini tidak saling mengunci. Kamu boleh mulai belajar dulu, lalu pindah ke Paket Lengkap kapan saja.

**Berikutnya:** [01 — Kenalan dengan terminal](mini/01-terminal.md)
