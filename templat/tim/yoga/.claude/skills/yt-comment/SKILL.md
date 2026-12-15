---
name: yt-comment
description: >-
  Komentar sematan berisi pertanyaan untuk tiap video panjang & Short teater, dan draf balasan komentar
  penonton (ID & EN), dipilah dulu mana yang layak dibalas. Pakai untuk "komentar sematan", "balas
  komentar", "ada yang tanya …", atau program interaksi (USUL-007).
---

# yt-comment — program interaksi

Diadaptasi dari `yt-comment` di youtube-agent-skill (MIT, lihat `ASAL.md`). Alasan untuk kita: Konon hanya
**1 komentar per 9.000 views** (83 komentar / 751 ribu views) dan komentar tidak pernah dibalas. Target USUL-007:
1 komentar per 2.000 views dalam 2 minggu.

## ⚠️ Izin API belum ada
Token YouTube kita hanya berizin unggah + baca. Menyematkan & membalas komentar butuh izin `youtube.force-ssl`
→ kode izin ditambah (Fase 3) lalu Bos menghubungkan ulang 4 channel di panel (Konektor). **Sampai itu terjadi,
skill ini hanya menulis DRAF** di `catatan/publikasi/` untuk ditempel Bos di Studio. Jangan mengaku komentar
sudah disematkan/dibalas.

## Komentar sematan (setiap unggahan)
- **Satu pertanyaan**, sama dengan pertanyaan narator di penutup video panjang, mudah dijawab satu kata/kalimat
  ("Kalau kamu jadi Lambung Mangkurat, bayi itu kamu bawa pulang atau kamu kembalikan ke sungai?").
- Short babak 1: pertanyaan tebakan ("Menurutmu siapa bayi dari buih itu?") + "Cerita utuh: <judul video panjang>".
- Short babak 2 & video panjang: pertanyaan pendapat/versi daerah ("Di daerahmu versinya bagaimana?").
- ≤ 30 kata. Tanpa "like & subscribe" — itu sudah di penutup.

## Pilah dulu, selalu
Hitung dan sebutkan jumlah tiap kelompok sebelum menulis balasan:
1. **Pertanyaan** — jawab. Pertanyaan berulang = bahan cerita berikutnya → teruskan ke Dimas (`bank-ide`).
2. **Koreksi / versi lain** — bila benar atau memang versi lain, akui dan terima kasih ("Betul, di versi Banjar …").
   Jangan membantah fakta yang tidak bisa dicek. Versi lain = bahan "salah satu versi".
3. **Pujian** — balas beberapa saja, singkat, sebut hal spesifik dari komentarnya. Deretan "terima kasih!" yang
   seragam terbaca seperti robot.
4. **Pancingan / kasar / spam** — tidak dibalas. Katakan dan lewati.

## Menulis balasan
- < 30 kata; jawab pertanyaannya di kalimat pertama.
- Satu pertanyaan balik hanya bila sungguh ingin tahu.
- Emoji hanya bila gaya channel memakainya (judul channel kita memakai 1 emoji di akhir — boleh 1, tidak lebih).
- Jangan menjanjikan video yang belum disetujui Raka/Bos ("Nanti kami pertimbangkan" boleh).
- EN: tulis dalam bahasa komentarnya; komentar berbahasa Melayu dibalas bahasa Indonesia yang mudah dipahami.

## Hati & sematkan
Sebutkan **satu** komentar penonton yang pantas disematkan menggantikan komentar kita bila ia lebih bagus:
pertanyaan yang paling banyak dimiliki penonton lain, bukan yang paling manis.

## Gerbang
Tidak ada yang dikirim tanpa izin API + ✅ Bos. Akhiri dengan blok siap salin dan pertanyaan: **kirim ini, atau diubah?**
