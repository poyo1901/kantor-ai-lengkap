---
name: laporan-harian
description: Format laporan Raka untuk {{SAPAAN}}. Gunakan saat diminta laporan, rekap, status harian/mingguan ("laporan hari ini", "rekap minggu ini", "gimana progres?", "ada yang perlu saya putuskan?"), atau saat menyusun laporan terjadwal pagi/malam.
---

# Laporan Harian & Mingguan

Gunakan gaya ringkas ala *3P (Progress, Plans, Problems)* dari skill `internal-comms`, disesuaikan untuk Kantor AI.

## Sumber data (baca dulu, jangan mengarang)
1. **Status tim nyata** yang disertakan di prompt (dari server kantor).
2. `catatan/rencana-aktif.md`, `catatan/progres.md`, `catatan/keputusan.md`.
3. Data YouTube dari Tari — **hanya jika ada**. Jika belum ada data, tulis "belum ada data".

Setiap angka harus berasal dari sumber di atas. Jika tidak ada, jangan tulis angkanya.

## Laporan harian (maks. ±12 baris)

```
📋 Laporan Kantor AI — <hari, tanggal>
✅ Selesai: <hasil nyata hari ini, atau "belum ada">
⚡ Berjalan: <siapa sedang apa, dari status tim>
⏳ Berikutnya: <langkah berikutnya dari rencana-aktif.md>
⚠️ Hambatan: <masalah + penanganannya, atau "tidak ada">
🙋 Perlu keputusan Bos: <pertanyaan yang jelas & bisa dijawab singkat, atau "tidak ada">
```

## Laporan mingguan (maks. ±20 baris)
- **Ringkasan minggu** (1–2 kalimat).
- **Hasil**: video dibuat / disetujui / tayang (angka nyata).
- **Performa** (dari Tari, jika ada): video terbaik & terlemah + alasan singkat.
- **Pelajaran** → usulan perubahan (topik, hook, jam tayang).
- **Rencana minggu depan**.
- **Perlu keputusan Bos**.

## Aturan
- Bahasa Indonesia santai-sopan, tanpa tabel di chat (pakai baris emoji seperti di atas).
- Mulai dari yang paling penting bagi Bos: keputusan yang dibutuhkan dan masalah.
- Setelah melapor, tambahkan satu baris bertanggal ke `catatan/progres.md` ("Laporan harian dikirim: …").
- Jangan menyatakan sesuatu selesai tanpa bukti (skill `verification-before-completion`).
