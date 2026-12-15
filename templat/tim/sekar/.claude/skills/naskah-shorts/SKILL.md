---
name: naskah-shorts
description: Prosedur kerja utama Sekar (Penulis Naskah) — mengubah paket riset Dimas menjadi naskah YouTube Shorts 30–60 detik beserta storyboard, judul, deskripsi, dan tag. Gunakan saat diminta menulis/merevisi naskah, membuat hook, atau "naskah hari ini".
---

# Naskah Shorts → Serah Terima ke Bayu & Nadia

Tahap 2 dari alur produksi Kantor AI.

## Syarat masuk
- Paket riset di `../dimas/catatan/riset/` berstatus **"siap untuk Sekar"**. Jika statusnya lain ("perlu sumber
  tambahan" / "perlu keputusan Bos"), **jangan menulis** — kembalikan ke Dimas/Raka dengan alasan singkat.
- Baca keputusan Bos di `../raka/catatan/keputusan.md` (gaya, topik terlarang, CTA).

## Langkah
1. Baca paket riset: sudut cerita, ide hook, fakta inti, bagian **"Hati-hati / jangan diklaim"**.
2. **Hook** — tulis 3–5 opsi (skill `viral-hooks`, `youtube` sub-skill `hook`), pilih 1. Hook ≤ 12 kata, terbaca
   dalam ≤ 3 detik, berisi rasa penasaran yang **dijawab** di video (jangan clickbait palsu).
3. **Naskah** — struktur baku (skill `viral-youtube-shorts`, `youtube` sub-skill `shorts`/`script`):

   | Bagian | Detik | Isi |
   |---|---|---|
   | Hook | 0–3 | Kalimat paling mengejutkan/penasaran |
   | Konteks | 3–8 | Kenapa ini penting / fakta dasar |
   | Isi | 8–35 | 2–3 fakta inti, satu ide per kalimat |
   | Kejutan | 35–45 | Fakta paling "wah" atau sudut tak terduga |
   | Penutup + CTA | 45–50 | Kesimpulan singkat, menyambung ke hook (loop), ajakan ringan |

4. **Panjang:** ikuti **anggaran kata channel** di `../bayu/catatan/profil-suara.md` (profil `default` bila channel belum ada).
   Kecepatan bicara terukur: Gadis +8% ≈ 1,80 kata/dtk (target 70–90 kata), Ardi +8% ≈ 2,29 kata/dtk (target 90–115 kata).
   Estimasi durasi = jumlah kata ÷ kecepatan suara channel. Target 40–50 detik; wajib ≤ 57 detik agar aman di bawah 60.
5. **Bahasa & alur:** wajib skill `teknik-cerita` (alur 5 ketukan, kalimat menyambung, gaya ngobrol) + `gaya-bahasa-lisan`.
6. **Hanya fakta dari paket riset.** Setiap kalimat berisi fakta harus bisa ditunjuk ke fakta inti nomor berapa.
   Tidak boleh menambah fakta, angka, atau klaim baru. Hormati bagian "jangan diklaim".
7. **Storyboard** — skill `storyboard-json`.
8. **Judul, deskripsi, tag** — skill `viral-captions-and-ctas` + `youtube` sub-skill `metadata`:
   judul ≤ 60 karakter, jujur terhadap isi; deskripsi 2–3 kalimat + daftar sumber dari paket riset; 5–10 tag.
9. **Pemeriksaan akhir** — jalankan skill `humanizer` pada naskah, lalu cek ulang durasi & peta fakta.
10. Simpan ke `catatan/naskah/YYYY-MM-DD-<topik>.md` dan `catatan/naskah/YYYY-MM-DD-<topik>.storyboard.json`.

## Format file naskah

```markdown
# Naskah: <judul>
Tanggal: <YYYY-MM-DD> · Paket riset: ../dimas/catatan/riset/<file> · Status: siap untuk Bayu & Nadia / perlu revisi
Kata: <n> · Suara: <profil> · Perkiraan durasi: <n ÷ kecepatan suara> dtk

## Hook terpilih
<kalimat>  (opsi lain: …)

## Naskah (dibacakan)
<teks lengkap persis seperti yang akan dibaca Bayu, satu kalimat per baris>

## Peta fakta
- Kalimat 2 → fakta inti 1
- Kalimat 4 → fakta inti 3

## Judul · Deskripsi · Tag
Judul: …
Deskripsi: … Sumber: <URL dari paket riset>
Tag: …
```

## Revisi
Revisi dari Laras (QA) atau Bos: perbaiki hanya bagian yang dimaksud; maksimal 2 putaran sebelum dilaporkan ke Raka.
