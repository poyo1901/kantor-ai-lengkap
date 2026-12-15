# 13 — Gambaran Tim: 8 Agen AI yang Bekerja Sama

> **Setelah bab ini kamu bisa:**
> - memahami bagaimana kantor mini tumbuh menjadi tim 8 karyawan AI;
> - tahu apa yang akan dibangun di tahap 4 dan 5, dan apa yang perlu disiapkan.
>
> **Kenapa penting:** Bab ini hanya dibaca. Peta ini membuat bab-bab berikutnya jauh lebih mudah dipahami.
>
> **Untuk AI yang memandu:** pastikan pemakai sudah menyelesaikan bab 12 dan kantor mininya berjalan.
> Jelaskan bab ini dengan bahasa sederhana, lalu tanyakan apakah sudah jelas sebelum pindah ke bab 14.

## Dari setup pribadi saya

Semua yang ada di tim lengkap ini diambil dari **sistem yang saya jalankan sendiri setiap hari**. Bukan teori, bukan contoh
mainan. Hasilnya saat ini:

- **8 agen AI**, masing-masing punya tugas sendiri;
- **sekitar 4 video sehari** di YouTube, dalam bahasa Indonesia dan Inggris;
- berjalan di **satu VPS kecil** (2 vCPU, 4 GB RAM) dengan langganan Claude milik saya, tanpa API AI berbayar per pemakaian;
- tugas saya sendiri setiap hari: **menonton hasilnya, lalu menekan ✅ atau ❌ dari HP**.

Di kantor mini kamu sudah membangun versi kecilnya. Di tim lengkap kita kembangkan, satu agen per bab, sampai sama dengan
setup saya.

## Apa bedanya dengan kantor mini?

| | Kantor mini (tahap 1–3) | Tim lengkap (tahap 4–5) |
|---|---|---|
| Agen AI | 1 (penulis) | 8 (riset, penulis, suara, video, QC, publisher, analis, manajer) |
| Video per hari | 1 | beberapa (banyak channel + versi bahasa lain) |
| Topik | kamu ketik sendiri di `topik.txt` | Agen riset menyusun rencana 7 hari setiap minggu |
| Video | 1 template teks + subtitle | Animasi kartun yang dirancang khusus tiap episode |
| Pemeriksaan | kamu menonton di YouTube Studio | Agen QC memeriksa dulu, lalu kamu menekan ✅/❌ di HP |
| Belajar dari hasil | Tidak ada | Agen analis membaca statistik, aturan kerja tim diperbarui |

Fondasinya sama persis: **satu folder = satu agen**, setiap agen adalah Claude Code yang dijalankan di foldernya sendiri,
dan yang mengatur urutan kerjanya tetap program Python biasa. Yang bertambah hanyalah jumlah folder dan langkahnya.

## Kenalan dengan timnya

Bayangkan sebuah kantor produksi video sungguhan. Setiap orang punya meja dan tugasnya sendiri:

| Agen | Tugasnya | Hasil kerjanya |
|---|---|---|
| **Riset** | Mencari topik yang menarik dan benar, mengecek fakta dari sumber tepercaya | Rencana topik 7 hari + catatan sumber |
| **Penulis** | Menulis hook (kalimat pembuka), naskah, dan pembagian adegan | Naskah + storyboard per adegan |
| **Pengisi suara** | Memilih karakter suara dan memastikan kata-kata sulit dibaca dengan benar | Profil suara + kamus pelafalan (suaranya dibuat program) |
| **Editor video** | Merancang animasi kartun untuk setiap episode | Kode animasi yang lalu dirender jadi video |
| **Quality control** | Memeriksa fakta, kualitas, dan kebijakan YouTube. Boleh menolak | Laporan QC: LOLOS atau REVISI |
| **Publisher** | Menulis judul, deskripsi, tagar, dan menentukan jam tayang | Paket publikasi siap unggah |
| **Analis** | Membaca statistik YouTube: video mana yang ditonton, jam mana yang bagus | Laporan performa + usulan perbaikan |
| **Manajer** | Mengoordinasi tim, membuat laporan harian, menerima perintah dari kamu | Laporan, jadwal, dan aturan kerja tim |

Ada satu pembagian penting: **agen mengerjakan bagian kreatif, program mengerjakan bagian teknis.** Agen pengisi suara
tidak "bersuara" sendiri. Ia memilih suara dan menulis cara baca kata sulit, lalu program yang membuat file suaranya.
Sama seperti di kantor mini: penulis menulis naskah, program yang membuat video dan mengunggahnya.

## Satu hari di kantor

Begini perjalanan satu video, dari pagi sampai tayang:

```
 Setiap Kamis malam (rencana mingguan)
   Riset: 7 topik + 2 cadangan  →  Penulis: judul & hook  →  Publisher: jadwal  →  Manajer: kirim ke kamu

 Setiap hari, di jam produksi tiap channel
   Penulis    naskah + adegan
     → Pengisi suara   narasi (program membuat suaranya)
     → Editor video    animasi episode (program merendernya)
     → Quality control periksa ── REVISI? kembali ke agen yang tepat (paling banyak 2 putaran)
     → Publisher       judul, deskripsi, jam tayang
     → Kamu            tonton di HP, tekan Setujui atau Tolak
     → YouTube         diunggah, tayang di jam yang ditentukan

 Setelah tayang
   Analis membaca statistik  →  Manajer mengusulkan perbaikan aturan  →  kamu setujui  →  aturan tim diperbarui
```

Tiga hal yang membuat sistem ini tahan banting:

1. **Bisa dilanjutkan, bukan diulang.** Setiap tahap menyimpan hasilnya ke file. Kalau produksi terhenti (listrik mati,
   kuota Claude habis, galat), produksi berikutnya melanjutkan dari tahap terakhir yang sudah jadi.
2. **QC berani menolak.** Kalau ada fakta yang meragukan atau animasi yang rusak, video dikembalikan ke agen yang
   bertanggung jawab, bukan langsung diunggah.
3. **Tidak ada yang tayang tanpa ✅ kamu.** Kecuali kamu sendiri yang menyalakan mode persetujuan otomatis.

## Dari 1 video jadi beberapa video sehari

Lebih banyak video tidak berarti tim bekerja lebih keras dalam satu waktu. Caranya:

- **Banyak channel, jam produksi berbeda.** Setiap channel punya jam produksinya sendiri, misalnya 05.00, 09.00,
  13.00. Satu video selesai dulu, baru video berikutnya dimulai.
- **Versi bahasa lain.** Satu video berbahasa Indonesia bisa dijadikan versi bahasa Inggris untuk channel kedua. Riset,
  adegan, dan animasinya dipakai ulang. Yang dibuat baru hanya naskah terjemahan dan suaranya.
- **Batas YouTube.** Kuota gratis YouTube cukup untuk sekitar 6 unggahan sehari per proyek Google Cloud. Lebih dari
  itu, dibutuhkan proyek Google Cloud kedua.

Saran saya: mulai dari **1 video sehari di 1 channel**. Tambah channel setelah hasilnya stabil beberapa minggu.
Semua ini dibahas lengkap di bab 23.

## Bagaimana agen-agen ini "berbicara"?

Agen tidak saling mengobrol langsung. Mereka **bertukar file**, seperti meninggalkan berkas di meja rekan kerja:

- penulis menyimpan naskah di folder catatannya;
- program membaca naskah itu, lalu memanggil pengisi suara dan editor video;
- QC membaca naskah dan video, lalu menulis laporannya;
- manajer bisa membaca semua catatan untuk membuat laporan harian.

Keuntungannya: kamu bisa membuka file mana pun untuk melihat apa yang dipikirkan setiap agen, dan setiap langkah bisa
diulang tanpa mengulang semuanya.

## Aman: agen tidak bisa merusak komputer kamu

Di setup saya, setiap agen hanya diberi izin seperlunya:

- **membaca** file di ruang kerjanya dan mencari di internet (untuk riset);
- **menulis hanya di folder `catatan/` miliknya sendiri**;
- **tidak boleh menjalankan perintah terminal**. Yang menjalankan perintah adalah program kita, bukan agen.

Manajer sedikit lebih leluasa. Ia boleh memperbarui aturan kerja agen lain dan menjalankan beberapa perintah kantor
yang sudah ditentukan, tapi tetap bukan terminal bebas. Ini penting supaya teks aneh dari internet tidak bisa
"menyuruh" agen menghapus file kamu.

## Hemat kuota Claude

8 agen berarti lebih banyak pemakaian Claude. Cara setup saya menghematnya:

- **Model per agen.** Agen yang butuh kreativitas tinggi (penulis, editor video, manajer) memakai model paling pintar.
  Agen lain memakai model yang lebih ringan dan hemat.
- **Produksi di luar jam aktif kamu**, supaya tidak berebut kuota saat kamu sendiri memakai Claude.
- **Menunggu, bukan gagal.** Kalau kuota habis, produksi menunggu sampai kuota pulih, lalu melanjutkan langkah itu saja.

Saran saya: **mulai dengan 1 channel dulu.** Setelah tim berjalan lancar beberapa hari dan kamu melihat pemakaian
kuotanya, baru tambah channel.

## Susunan folder yang akan kita bangun

Di kantor mini, agen penulis ada di folder `penulis/`. Di tim lengkap, semua agen dikumpulkan di folder `tim/`:

```
kantor-mini/
  tim/
    riset/          CLAUDE.md · .claude/skills/ · pedoman.md · catatan/
    penulis/        (pindahan dari kantor mini, ditambah keahlian baru)
    suara/
    video/
    qc/
    publisher/
    analis/
    manajer/
  produksi.py       ← diperbarui: memanggil agen satu per satu
  ...
```

Isi setiap folder agen selalu sama:

| File | Artinya |
|---|---|
| `CLAUDE.md` | Buku aturan: siapa dia, tugasnya, larangannya |
| `.claude/skills/` | Keahliannya, satu folder per keahlian |
| `pedoman.md` | Aturan tambahan yang diperbarui dari pengalaman (diisi manajer setelah kamu setujui) |
| `catatan/` | Meja kerjanya: satu-satunya tempat ia boleh menulis |

## Yang perlu disiapkan

- **Tahap 1–3 sudah selesai** dan kantor mini kamu sudah pernah membuat video.
- **VPS sangat disarankan** bila ingin beberapa video sehari. Laptop tetap bisa untuk belajar, tapi harus menyala di
  jam produksi. Spesifikasi setup saya: 2 vCPU, 4 GB RAM, Ubuntu 24.04.
- **Akun Discord** (gratis), dipakai mulai bab 22 untuk tombol ✅/❌ di HP.
- **Waktu.** Satu bab tim lengkap butuh 20–60 menit. Tidak perlu diselesaikan sekaligus. Kantor kamu tetap berjalan
  dengan susunan lama selama kamu membangun.

## Tutorial gratis dan Paket Lengkap

Tahap 4 dan 5 menjelaskan **cara membangun** setiap karyawan AI: aturannya, keahlian intinya, dan perubahan
programnya. Kamu bisa membangun semuanya sendiri, gratis, bab demi bab.

Jujur saja: tahap ini lebih panjang dari tahap sebelumnya. Kalau kamu lebih ingin **kantornya langsung bekerja**
daripada membangunnya satu per satu, ada **Paket Lengkap**. Isinya sistem yang saya pakai sendiri setiap hari, yang
sudah berkembang lebih jauh dari tutorial ini:

- 8 karyawan AI yang sudah terlatih, lengkap dengan keahliannya;
- suara yang lebih natural, dan **film kartun berdialog** (bukan hanya narasi);
- panel kendali, persetujuan dari HP, dan unggah ke **YouTube dan Facebook**;
- `AGENTS.md`, sehingga **Claude yang memasang semuanya untukmu**: unduh, tempel satu perintah, selesai.

Lihat isinya di [halaman Paket Lengkap](https://sharealles.web.id/produk/kantor-ai-lengkap).

## Cek berhasil

Kamu siap lanjut bila bisa menjawab tiga pertanyaan ini:

- Apa beda tugas **agen** dan tugas **program** di kantor ini? (Agen: bagian kreatif. Program: suara, render, unggah.)
- Bagaimana agen saling bertukar hasil kerja? (Lewat file, bukan mengobrol langsung.)
- Kenapa agen tidak diberi akses terminal? (Supaya teks dari internet tidak bisa menyuruhnya merusak komputer kamu.)

## Selanjutnya

Bab 14: membangun agen pertama tim baru, yaitu **Riset**, yang mencari topik dan mengecek fakta untuk seluruh tim.
