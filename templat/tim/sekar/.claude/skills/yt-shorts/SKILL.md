---
name: yt-shorts
description: >-
  Memastikan tiap babak naskah teater bisa tayang sebagai Short 30–40 detik yang berdiri sendiri:
  hook sendiri, gantungan ke babak berikutnya, teks layar 2 detik pertama, judul Short, dan titik
  sambung ke video panjang. Pakai saat memecah cerita jadi babak, "Short babak 1/2", "potong jadi
  Shorts", atau saat Short babak 2 sepi.
---

# yt-shorts — babak yang berdiri sendiri

Diadaptasi dari `yt-shorts` di youtube-agent-skill (MIT, lihat `ASAL.md`). Repo aslinya memotong Short dari
rekaman video panjang. Kita kebalikannya: **babak ditulis dulu sebagai Short**, video panjang dirakit dari
babak-babak itu. Jadi syarat "berdiri sendiri" dipenuhi saat menulis, bukan saat memotong.

## Syarat tiap babak (cek sebelum diserahkan)
1. **Dibuka dengan pikiran utuh.** Kalimat 1 babak tidak boleh butuh babak sebelumnya. Babak 2 yang dibuka
   "Setelah itu…" gagal; babak 2 yang dibuka dengan kejadian baru + nama tokoh dalam satu klausa lulus.
   Contoh: ✗ "Lalu ia sampai di istana." ✓ "Bayi dari buih sungai itu kini tumbuh jadi putri yang dilamar tujuh raja."
2. **Ada belokan** di tengah: kejadian, lalu sesuatu yang memperumit.
3. **Ditutup dengan kalimat, bukan menggantung tanpa arah.**
   - Babak 1: gantungan — pertanyaan terbuka / kejadian belum selesai yang dijawab babak 2.
   - Babak 2: kejutan atau makna, lalu satu baris narator yang menyebut cerita utuh ada di video panjang
     (tanpa "klik link" — Short tidak bisa memberi tautan yang bisa diklik di API; tautan ada di deskripsi
     dan komentar sematan, diurus Yoga).
4. **Aturan kalimat 2–4 berlaku di setiap babak** (lihat `../yt-script/SKILL.md`) — penonton pergi di 10–30%
   Short, jadi babak 2 butuh kalimat 2–3 lanjut-aksi sama ketatnya dengan babak 1.
5. **Panjang:** 5–7 baris, ID ± 55–75 kata, EN ± 70–95 kata (target 30–40 dtk). Periksa dengan
   `../yt-script/cek_hook.py` (dijalankan pipeline).

## Yang ditulis untuk tiap Short (pelengkap naskah)
- **Teks layar 2 detik pertama**: kata berbeda dari kalimat 1 yang diucapkan, ≤ 4 kata.
- **Titik loop** (opsional): baris terakhir yang membuat kalimat 1 terasa menjawabnya bila Short berulang.
- **Usulan judul Short** (final oleh Yoga lewat `yt-package`): babak 1 dan 2 berbeda judul, keduanya memuat
  nama tokoh/legenda; tanpa "Bagian 1/2" di depan judul (taruh di akhir bila perlu).
- **Framing**: catat bila ada benda penting yang hanya terlihat di 16:9 (Nadia memakai data adegan yang sama
  untuk 9:16 dan 16:9).

## Batasan
- Fakta hanya dari paket riset Dimas. Tidak ada yang tayang tanpa ✅ Bos.
- Akhiri dengan pertanyaan: **lanjut, atau diubah?**
