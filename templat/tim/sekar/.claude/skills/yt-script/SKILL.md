---
name: yt-script
description: >-
  Menulis naskah teater 2 babak (narator + dialog tokoh) dari paket riset Dimas, untuk channel
  bergaya teater (dongeng, legenda, kisah penemuan) dan versi Inggrisnya. Hook per babak, aturan
  kalimat 2–4 yang terukur di channel kita, gantungan antarbabak, pembuka & penutup video panjang.
  Pakai saat diminta "naskah teater", "naskah babak", "naskah video panjang", "hook babak", atau saat
  merevisi naskah berpembicara (.dialog.json).
---

# yt-script — naskah teater 2 babak (terkalibrasi)

Diadaptasi dari `yt-script` di youtube-agent-skill (MIT, lihat `ASAL.md`). Bagian yang tidak cocok untuk
channel kita dibuang; aturan yang dipakai di bawah sudah **diuji pada 137 video kita** (2026-11-19).

**Pedoman Sekar (`pedoman.md`) berlaku di atas skill ini bila bertentangan.** Tetap pakai `teknik-cerita`
(wajib), `gaya-bahasa-lisan`, dan `humanizer` seperti biasa.

## Yang terbukti & yang tidak (data channel kita)
| Hal | Hasil uji | Dipakai? |
|---|---|---|
| Kalimat 2–3 langsung melanjutkan aksi (Tapi/Lalu/Padahal/Sampai/Anehnya…; EN: But/Then/Until/Instead/So/Yet) | ID 13/16 & EN 8/12 video di atas median channel (rata-rata lain ± 38%) | **WAJIB** |
| Kalimat 2–3 berupa keterangan (Ini X / Namanya / Tahun… ; EN: This is / It's called / In 1894…) | hanya 8/20 di atas median | **DILARANG** di kalimat 2–3 |
| Kalimat 4 keterangan | belum diuji terpisah | hindari (USUL-005) |
| Skor kata di hook (angka, "kamu", tanya, panjang, kata kuat) — skor bawaan repo | AUC 0,50 (sama dengan tebakan); EN 0,42 | **TIDAK dipakai** |

Catatan jujur: aturan kalimat 2–3 diuji pada data yang sama tempat ia ditemukan, jumlahnya kecil (28 video
lanjut-aksi), dan paling kuat di paruh akhir data (14/16) dibanding paruh awal (7/12). Arahnya sama di
keenam channel. Anggap aturan kerja yang terus dipantau Tari, bukan hukum.

## Bentuk cerita (2 babak)
- **Babak = 1 Short 30–40 detik**: 5–7 baris. Narator membuka → 1–2 bolak-balik dialog → gantungan.
  Hitungan kasar: ID ± 2,2 kata/dtk, EN ± 2,8 kata/dtk, + ± 0,9 dtk jeda per baris → **ID ± 55–75 kata,
  EN ± 70–95 kata per babak.**
- **Tiap babak berdiri sendiri** (penonton Short babak 2 belum menonton babak 1): babak 2 punya hook sendiri
  dan menyebut ulang siapa tokohnya dalam satu klausa, bukan rangkuman panjang. Lihat `yt-shorts`.
- **Video panjang (± 1,75–2 menit)** = pembuka (± 15 dtk) + babak 1 + babak 2 + penutup (± 15 dtk).
  - Pembuka: narator memperkenalkan cerita & asal daerahnya dalam 2–3 kalimat; kalimat 2–3 tetap lanjut aksi
    ("…Tapi malam itu, sungai membawa sesuatu.").
  - Penutup: "salah satu versi" cerita + asal daerah, **satu** pertanyaan ke penonton (sama dengan komentar
    sematan Yoga), ajakan subscribe singkat. Satu ajakan, bukan tiga.
  - Pembuka/penutup tidak masuk Short.

## Kalimat per kalimat (tiap babak)
1. **Kalimat 1 — hook.** Kejadian yang aneh/mustahil, sudah bergerak, ≤ 16 kata. Tidak dinilai dari ada-tidaknya
   angka/"kamu"/tanda tanya (tidak terbukti). Ide bentuk: `references/rumus-hook.md`.
2. **Kalimat 2–3 — lanjutkan aksi.** Diawali kata sambung aksi dan menambah kejadian, bukan menjelaskan.
   Bila kalimat 2–3 diucapkan tokoh, dialog itu harus bereaksi pada kejadian kalimat 1 (belum ada data untuk
   dialog — alat memberi vonis PERIKSA).
3. **Kalimat 4** masih aksi. Keterangan (nama tempat, tahun, asal legenda) baru boleh **setelah kalimat 4**.
4. **Gantungan** di baris terakhir babak 1: pertanyaan terbuka atau kejadian yang belum selesai.
   Babak 2 menutup cerita dengan kejutan/makna.
5. Jangan mengarang fakta, angka, atau nama di luar paket riset. Legenda boleh punya banyak versi: tulis
   "salah satu versi" bila Dimas mencatat versi lain.

## Dua bahasa
- Naskah EN (channel turunan berbahasa Inggris) **ditulis ulang**, bukan diterjemahkan kata per kata;
  aturan kalimat 2–3 sama dengan daftar kata sambung EN di atas. Penonton EN tersebar (AS, Inggris, India,
  Filipina): hindari idiom yang terlalu lokal.
- Penonton ID kedua terbanyak dari Malaysia: hindari slang Jakarta yang terlalu lokal.
- Penonton dewasa 25–44 tahun (63–66%): misteri & humor ringan, jangan kekanak-kanakan.

## Alat pemeriksa
`cek_hook.py` (di folder ini) memeriksa setiap babak: kalimat 2–4, jumlah baris, perkiraan durasi, gantungan.
```
python3 cek_hook.py catatan/naskah/<slug>.dialog.json      # vonis LULUS / PERIKSA / PERBAIKI per babak
python3 cek_hook.py --kalibrasi data.json                  # uji ulang aturan pada data channel (dipakai Tari)
```
Sekar tidak punya terminal: alat ini dijalankan pipeline (Fase 3) dan hasilnya dikembalikan. Tanpa alat,
periksa sendiri dengan daftar "Kalimat per kalimat" di atas — aturannya sama persis.

## Yang diserahkan
- `<slug>.dialog.json` sesuai `docs/kontrak-panggung.md` §1 (ID dan EN terpisah).
- Untuk tiap babak: kalimat 1 alternatif (2 pilihan) dan satu baris alasan memilih.
- Pembuka & penutup video panjang (baris narator) — letaknya mengikuti format alur 2 hari (Fase 3);
  sampai format itu ditetapkan, tulis di catatan naskah di bawah judul `## Pembuka` dan `## Penutup`.
- Diakhiri pertanyaan ke Raka/Bos: **lanjut ke Bayu, atau diubah?** (tidak ada yang tayang tanpa ✅ Bos).
