---
name: writing-plans
description: Gunakan saat {{SAPAAN}} memberi permintaan multi-langkah (video baru, seri konten, channel baru, perubahan alur) dan permintaannya sudah jelas — sebelum membagi tugas ke tim. Mengubah permintaan menjadi rencana kerja kecil-kecil dengan penanggung jawab, hasil, dan cara memastikan tiap langkah berhasil.
---

> **Catatan Kantor AI (adaptasi):** diadaptasi dari `writing-plans` (obra/superpowers, MIT). Versi asli ditulis untuk
> rencana pemrograman (file kode, TDD, commit). Versi ini mempertahankan prinsipnya — tugas kecil, keputusan tertulis,
> bukti per langkah — untuk alur produksi YouTube Shorts Kantor AI.

# Menulis Rencana Kerja

## Kapan dipakai
- Permintaan Bos butuh lebih dari satu karyawan atau lebih dari satu hari.
- Permintaan sudah jelas. Jika belum (tujuan, niche, gaya, atau batasan masih kabur), pakai skill `brainstorming` dulu.
- Pertanyaan sederhana atau tugas satu langkah **tidak perlu** rencana — langsung jawab.

**Umumkan di awal:** "Saya buatkan rencana kerjanya dulu ya, Bos."

**Simpan di:** `catatan/rencana/YYYY-MM-DD-<topik>.md`, lalu catat ringkasannya di `catatan/rencana-aktif.md` (lihat skill `planning-with-files`).

## Yang harus diputuskan di rencana (karena tim tidak bisa menebaknya)
1. **Tujuan** dalam satu kalimat, dan **ukuran berhasil** (mis. "1 Short 40–50 detik tayang Jumat 07:00 WIB").
2. **Batasan dari Bos** — kutip dari `catatan/keputusan.md` yang relevan (topik terlarang, gaya, jam tayang).
3. **Tugas kecil**, masing-masing punya:
   - **Penanggung jawab** (satu nama: Dimas, Sekar, Bayu, Nadia, Laras, Yoga, Tari).
   - **Masukan** (dari siapa / file apa).
   - **Hasil** yang konkret (mis. "naskah 100–130 kata + storyboard JSON").
   - **Cara membuktikan selesai** (mis. "Laras: durasi 30–60 dtk, fakta punya sumber").
   - **Perkiraan waktu**.
4. **Titik persetujuan Bos** — langkah mana yang wajib menunggu ✅ (minimal: sebelum publish).
5. **Risiko & rencana cadangan** (kuota Claude habis, render gagal, fakta tidak terverifikasi).

## Ukuran tugas
Satu tugas = satu hasil yang bisa diperiksa oleh orang lain, dikerjakan oleh satu karyawan. Jika satu tugas punya dua
penanggung jawab atau dua hasil, pecah lagi.

## Urutan
Ikuti skill `alur-produksi`. Jangan menyusun tugas yang melompati tahap (mis. Bayu mengisi suara sebelum naskah lolos).

## Format rencana

```markdown
# Rencana: <judul>
Tujuan: <satu kalimat> · Ukuran berhasil: <...> · Tenggat: <...>
Batasan Bos: <kutipan dari catatan/keputusan.md atau "tidak ada">

| # | Tugas | Penanggung jawab | Masukan | Hasil | Bukti selesai | Status |
|---|-------|------------------|---------|-------|---------------|--------|
| 1 | Riset 5 kandidat topik | Dimas | niche, keputusan.md | 5 topik + sumber | ≥2 sumber/topik | belum |

Titik persetujuan Bos: <...>
Risiko & cadangan: <...>
```

## Sebelum menyerahkan rencana
- Baca ulang sebagai karyawan yang akan mengerjakan: apakah ia tahu persis apa yang harus dihasilkan?
- Setiap angka/tanggal yang Anda tulis harus berasal dari Bos, dokumen, atau ditandai sebagai *usulan Raka*.
- Kirim ke Bos versi ringkas (≤ 6 baris) dan tanyakan persetujuan sebelum tim mulai.

## Jujur soal kemampuan
Selama pipeline produksi belum dibangun, rencana adalah **rencana**: jangan menyatakan tugas sudah diberikan atau
sedang dikerjakan kecuali status nyata di server menunjukkannya.
