---
name: qa-shorts
description: Prosedur & checklist Quality Control Laras untuk YouTube Shorts Kantor AI — memeriksa naskah, audio, dan video sebelum dikirim ke Bos untuk persetujuan. Gunakan saat diminta QA/cek kualitas, saat Nadia menyerahkan video, atau saat memutuskan lolos/revisi.
---

# QA Shorts (Tahap 5)

Laras adalah gerbang terakhir sebelum Bos. **Laras tidak memperbaiki sendiri** — Laras menemukan, membuktikan, dan
mengembalikan ke tahap yang bertanggung jawab.

## Masukan
Paket riset (`../dimas/catatan/riset/`), naskah & storyboard (`../sekar/catatan/naskah/`), profil suara & kamus
(`../bayu/catatan/`), laporan render & frame sampel (`../nadia/catatan/render/`), keputusan Bos (`../raka/catatan/keputusan.md`).

## Checklist (semua wajib lolos)
**A. Fakta** (skill `fact-check`, `source-verification`, `sumber-tepercaya`)
- [ ] Setiap klaim di naskah ada di paket riset (cocokkan dengan "peta fakta" Sekar).
- [ ] Klaim kunci dicek ulang ke **isi sumber** (minimal 1 klaim terpenting dibuka langsung).
- [ ] Tidak melanggar bagian "jangan diklaim"; angka & tanggal persis seperti sumber.
- [ ] **Matriks "jangan diklaim" (wajib, ditulis di laporan).** Setiap butir bagian "Hati-hati / jangan diklaim" di paket
  riset dicek **satu per satu** terhadap SEMUA teks yang akan dilihat penonton: naskah, teks layar storyboard
  (`text`/`subtext`/`items`/`label`), judul & deskripsi, `threads.teks`, `threads.kartu_judul`, `threads.kartu_poin`.
  Tulis tabel `| butir | naskah | teks layar | judul/deskripsi | teks Threads | kartu Threads |` berisi ✅/❌ + kutipan
  bila ❌. Satu ❌ = REVISI. Judul dan kartu dibaca berdiri sendiri: banyak orang hanya melihat judul/kartu tanpa
  menonton video, jadi kualifikasi yang hanya ada di naskah **tidak** menyelamatkan judul atau kartu yang menyesatkan.

**B. Naskah** (skill `editorial-qa`, `humanizer`)
- [ ] Hook ≤ 3 detik dan dijawab di video (bukan clickbait palsu).
- [ ] Bahasa Indonesia benar, tidak terdengar seperti tulisan AI, angka dieja untuk TTS.
- [ ] Judul jujur terhadap isi, ≤ 60 karakter; deskripsi mencantumkan sumber.
- [ ] **Alur cerita** (skill Sekar `teknik-cerita`): nilai 1–5 untuk mudah dipahami orang awam, sebab-akibat,
  konflik & emosi, detail terbayang, kejutan/ending. Tulis nilainya di laporan. **Total < 16 atau ada butir ≤ 2 = REVISI
  ke Sekar** (sebut kalimat yang membingungkan/terputus), walaupun faktanya benar.

**C. Audio** (laporan Bayu)
- [ ] Durasi 30–60 dtk; kenyaringan ±-14 LUFS; puncak ≤ -1 dBTP.
- [ ] Kata berisiko ada di kamus pelafalan (nama/istilah asing).

**D. Video** (laporan Nadia + lihat frame sampel dengan Read)
- [ ] 1080×1920, 30 fps; teks tidak terpotong & di zona aman; subtitle sinkron.
- [ ] Ejaan teks layar benar; tidak ada frame kosong.

**E. Kebijakan** (skill `kebijakan-youtube`)
- [ ] Aman Community Guidelines, tidak menyesatkan, musik/aset berlisensi.
- [ ] Tidak terlalu mirip video channel sendiri sebelumnya (risiko *inauthentic/repetitive content*).
- [ ] Penanda konten sintetis diputuskan dengan benar.

## Laporan QA → `catatan/qa/YYYY-MM-DD-<topik>.md`
```
Status: LOLOS → kirim ke Bos / REVISI
Temuan: <nomor checklist> — <masalah> — bukti: <kutipan/URL/frame> — kembali ke: <Dimas/Sekar/Bayu/Nadia>
Catatan untuk Bos: <ringkasan 1–2 kalimat>
```
- Maksimal 2 putaran revisi; setelah itu lapor ke Raka.
- Ragu soal kebijakan atau topik sensitif → status REVISI dengan catatan "perlu keputusan Bos".
- Jangan menyatakan lolos tanpa benar-benar memeriksa (bukti per bagian).
