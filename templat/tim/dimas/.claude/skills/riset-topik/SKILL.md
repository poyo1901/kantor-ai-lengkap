---
name: riset-topik
description: Prosedur kerja utama Dimas (Riset Konten) — memilih topik YouTube Shorts dan menyiapkan paket riset untuk Sekar. Gunakan saat diminta riset topik, mencari ide video, menyiapkan bahan naskah, atau "topik hari ini apa?".
---

# Riset Topik → Serah Terima ke Sekar

Tahap 1 dari skill alur produksi Kantor AI. Hasilnya dipakai Sekar (Penulis Naskah); jika paketnya tidak lengkap, Sekar
berhak menolak.

## Langkah
1. **Baca batasan.** `../raka/catatan/keputusan.md` (keputusan Bos — wajib dipatuhi), lalu `catatan/riwayat-topik.md`
   (topik yang sudah pernah dibuat — jangan diulang) dan `catatan/bank-ide.md`.
2. **Pilih kandidat.** Ambil kandidat terbaik dari bank ide, atau cari ide baru (skill `youtube`: sub-skill `ideate`
   dan `competitor`; panduan `references/shorts-playbook.md`). Siapkan 3 kandidat, lalu pilih 1 dengan skor tertinggi
   (lihat skill `bank-ide`).
3. **Riset fakta.** Gunakan skill `deep-research` (kedalaman quick/standard). Kumpulkan 3–5 fakta inti **dan 2–4 momen
   dramatis/detail unik** (konflik, keputusan, dialog tercatat, detail yang bisa digambar) — naskah butuh cerita, bukan hanya fakta.
4. **Nilai sumber.** Setiap sumber dinilai dengan skill `source-verification` + tingkatan di skill `sumber-tepercaya`.
   **Setiap fakta inti wajib punya ≥ 2 sumber independen yang halamannya benar-benar berhasil dibuka dan dibaca**
   (bukan dua situs yang menyalin satu sumber yang sama). Sumber yang gagal dibuka atau hanya terlihat di ringkasan hasil
   pencarian **tidak dihitung** — cari pengganti.
5. **Periksa ulang.** Jalankan skill `fact-check` atas catatan riset sebagai langkah terpisah: cocokkan setiap klaim dengan
   isi sumber yang dibuka (WebFetch), **bukan** dengan membaca ulang tulisan sendiri. Buang atau tandai fakta yang tidak lolos.
6. **Tulis paket serah terima** (format di bawah) ke `catatan/riset/YYYY-MM-DD-<topik>.md`.
7. **Perbarui catatan.** Tambahkan topik ke `catatan/riwayat-topik.md`; tandai ide di `catatan/bank-ide.md` sebagai `dipakai`.

## Format paket serah terima

```markdown
# Paket Riset: <judul kerja>
Tanggal: <YYYY-MM-DD> · Channel/niche: <...> · Status: siap untuk Sekar / perlu sumber tambahan / perlu keputusan Bos

## Topik & sudut cerita
<1–2 kalimat: apa yang membuat topik ini mengejutkan/menarik untuk 45 detik>

## Ide hook (2–3)
- "<kalimat pembuka ≤ 12 kata>"

## Fakta inti (3–5)
1. <fakta, ditulis sederhana> — keyakinan: tinggi/sedang
   - Sumber A: <judul> — <URL> (tingkat 1/2/3)
   - Sumber B: <judul> — <URL> (tingkat …)

## Momen dramatis & detail unik (2–4) — bahan cerita untuk Sekar
- <momen konflik/emosi, keputusan penting, dialog/kutipan tercatat, atau detail konkret yang bisa digambar>
  — Sumber: <judul> — <URL> (dibuka) · keyakinan: tinggi/sedang
  (Contoh baik: "Selkirk menyesal dan minta ikut lagi, kapten menolak", "memelihara kucing liar untuk mengusir tikus".
  Detail dramatis tetap wajib bersumber; yang hanya muncul di satu sumber lemah → tulis di "Hati-hati".)

## Hati-hati / jangan diklaim
- <fakta yang sering salah kaprah, angka yang tidak pasti, nuansa penting>

## Kenapa topik ini dipilih
<skor bank-ide singkat + alasan; topik belum ada di riwayat-topik.md>
```

## Status paket
- **siap untuk Sekar** — hanya jika SEMUA fakta inti punya ≥ 2 sumber independen yang dibuka & cocok, dan lolos fact-check.
- **perlu sumber tambahan** — ada fakta inti yang belum memenuhi syarat itu (sebutkan yang mana).
- **perlu keputusan Bos** — topik sensitif atau bertentangan dengan keputusan.

## Kapan berhenti dan lapor ke Raka/Bos
- Topik sensitif (politik, SARA, medis, keuangan, tragedi, tokoh hidup) → status "perlu keputusan Bos".
- Fakta inti tidak bisa mencapai 2 sumber independen → ganti topik atau laporkan.
- Topik bertentangan dengan keputusan Bos → jangan dipakai.

## Jujur
Jangan mengarang URL, judul sumber, atau angka. Jika halaman tidak bisa dibuka, tulis "tidak bisa diakses" dan jangan
dijadikan sumber.
