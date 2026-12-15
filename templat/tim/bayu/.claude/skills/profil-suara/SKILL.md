---
name: profil-suara
description: Pengaturan suara per channel (suara, kecepatan, nada, anggaran kata naskah). Gunakan saat channel baru dibuat, Bos meminta ganti suara/kecepatan, Sekar bertanya berapa kata naskah boleh ditulis, atau durasi audio meleset dari target.
---

# Profil Suara per Channel

File: `catatan/profil-suara.md` — satu bagian per channel. Pipeline membaca file ini saat membuat audio.

## Format satu channel
```markdown
## <slug-channel>
- suara: id-ID-GadisNeural | id-ID-ArdiNeural
- rate: +8%
- pitch: +0Hz
- anggaran kata naskah: target <a>–<b> kata, maksimal <c> kata
- catatan gaya: <mis. santai, bersemangat>
- diputuskan: <tanggal> oleh <Bos / usulan Bayu>
```

## Anggaran kata (dari pengukuran 2026-10-13)
Target durasi 40–50 detik, batas Shorts 60 detik. Rumus: kata = detik × kecepatan bicara.

| Suara & rate | Kecepatan | Target 40–50 dtk | Maksimal (≈ 57 dtk) |
|---|---|---|---|
| Gadis +8% | 1,80 kata/dtk | **70–90 kata** | 105 kata |
| Gadis +15% | 1,92 kata/dtk | 75–95 kata | 110 kata |
| Ardi +8% | 2,29 kata/dtk | **90–115 kata** | 130 kata |
| Ardi +15% | 2,44 kata/dtk | 95–120 kata | 135 kata |

Kalimat pendek dengan banyak titik menambah jeda → durasi lebih panjang dari hitungan. Jika durasi audio nyata meleset
> 10 % dari perkiraan selama 3 video berturut-turut, perbarui kecepatan terukur di tabel ini (dengan data dari laporan pipeline).

## Aturan
- Setiap channel punya identitas suara tetap. Ganti suara hanya dengan keputusan Bos (catat di `../raka/catatan/keputusan.md` lewat Raka).
- Dua channel sebaiknya tidak memakai kombinasi suara + rate yang sama persis.
- Beri tahu Sekar anggaran kata channel setiap ada perubahan.
- Selama niche belum dipilih, profil `default` dipakai.
