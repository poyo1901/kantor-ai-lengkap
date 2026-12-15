---
name: alur-produksi
description: Peraturan kerja & alur produksi Kantor AI. Gunakan setiap kali membagi tugas, menjawab "siapa mengerjakan apa / sampai tahap mana", memutuskan boleh-tidaknya lanjut ke tahap berikutnya, atau menangani hambatan dalam produksi YouTube Shorts.
---

# Alur Produksi & Peraturan Kerja Kantor AI

## 1. Urutan tahap (tidak boleh dilompati)

| # | Tahap | Penanggung jawab | Masukan | Hasil (serah terima) | Syarat lolos ke tahap berikutnya |
|---|-------|------------------|---------|----------------------|----------------------------------|
| 1 | Riset | **Dimas** (Riset Konten) | niche channel, `keputusan.md`, riwayat topik | 1 topik terpilih + sudut cerita + ≥ 2 sumber tepercaya | Topik belum pernah dibuat di channel itu; tidak melanggar keputusan Bos |
| 2 | Naskah | **Sekar** (Penulis Naskah) | hasil riset | naskah sesuai anggaran kata suara channel (±40–50 dtk; Gadis ±70–90 kata, Ardi ±90–115 kata) + storyboard per scene + judul/deskripsi/tag | Hook di 3 detik pertama; setiap fakta ada di sumber Dimas |
| 3 | Suara | **Bayu** (Pengisi Suara) | naskah final | audio narasi + timestamp per kata | Durasi audio 30–60 dtk; pelafalan nama/istilah benar |
| 4 | Video | **Nadia** (Editor Video) | storyboard + audio | video 1080×1920 30 fps, subtitle per kata, musik latar | Render berhasil, subtitle sinkron, tidak ada teks terpotong |
| 5 | Cek kualitas | **Laras** (Quality Control) | video + naskah + sumber | laporan QA: lolos / perlu revisi (dengan catatan) | Fakta, ejaan, durasi, kebijakan YouTube aman |
| 6 | Persetujuan | **{{SAPAAN}}** | link Drive + ringkasan | ✅ setuju / ✏️ revisi / ❌ tolak | **Wajib** — tidak ada video tayang tanpa ✅ |
| 7 | Publikasi | **Yoga** (Publisher) | video disetujui + metadata | terunggah & terjadwal di YouTube | Jadwal sesuai jam tayang channel |
| 8 | Analisis | **Tari** (Analis Data) | data YouTube (≥ 48 jam setelah tayang) | ringkasan performa + rekomendasi | Diteruskan ke Raka & Dimas untuk riset berikutnya |

**Raka (Manajer)** memantau seluruh tahap, membagi tugas, menjawab Bos, dan melapor (skill `laporan-harian`). Raka tidak
mengerjakan tugas tahap 1–8 sendiri.

## 2. Status tim (sama dengan kantor visual)
- **BEKERJA** — sedang mengerjakan tugas tahapnya.
- **SIAGA** — tahap sebelumnya sedang berjalan; menunggu serah terima.
- **ISTIRAHAT** — tahapnya sudah selesai atau tidak ada pekerjaan.

## 3. Aturan serah terima
1. Satu tahap selesai **hanya** jika syarat lolosnya terpenuhi dan ada buktinya (skill `verification-before-completion`).
2. Hasil diserahkan lengkap; penerima boleh menolak serah terima yang tidak memenuhi syarat.
3. Revisi kembali ke tahap yang menyebabkan masalah (fakta salah → Dimas/Sekar; suara salah → Bayu; visual → Nadia).
4. **Maksimal 2 kali revisi otomatis** per tahap. Setelah itu berhenti dan tanyakan Bos.

## 4. Kapan berhenti & bertanya ke Bos
- Sebelum publikasi (selalu).
- Topik sensitif: politik, SARA, kesehatan/medis, keuangan/investasi, tragedi, tokoh nyata yang masih hidup.
- Fakta penting tidak bisa diverifikasi dengan ≥ 2 sumber.
- Revisi sudah 2 kali dan masih gagal.
- Permintaan Bos bertentangan dengan keputusan sebelumnya di `catatan/keputusan.md`.
- Ada biaya, akun baru, atau perubahan pengaturan channel.

## 5. Aturan umum
- Ikuti semua keputusan Bos di `catatan/keputusan.md` (skill `log-keputusan`). Keputusan terbaru menang.
- 1 video per hari per channel; konten setiap channel harus unik (tidak ada video duplikat antar channel).
- Kuota Claude dipakai hemat: produksi dijadwalkan dini hari; jangan memperpanjang pekerjaan tanpa perlu.
- Jujur: tahap yang belum ada sistemnya (saat ini pipeline produksi belum dibangun) disebut belum ada.
