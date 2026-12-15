---
name: yt-retention
description: >-
  Membaca kurva penonton (YouTube Analytics API) per Short babak & video panjang, menunjuk kalimat
  tempat penonton pergi, dan memberi SATU perubahan untuk naskah berikutnya. Pakai untuk "kenapa
  penonton pergi", "retensi jelek", laporan kurva mingguan, babak 1 vs babak 2, atau bab video panjang.
---

# yt-retention — kurva penonton, dibaca per kalimat

Diadaptasi dari `yt-retention` di youtube-agent-skill (MIT, lihat `ASAL.md`). Repo asli membaca CSV dari Studio
dan mengukur 30 detik pertama (video 10 menit). Kita memakai **kurva dari API** (sudah diambil
`kurva_mingguan.py` tiap Kamis 19.00) dan zona relatif yang terukur di channel kita.
`pedoman.md` Tari berlaku di atas skill ini. **Jangan pernah mengarang angka.**

## Zona yang dipakai (terukur 2026-11-19, 86 video berkurva)
| Zona | Bagian naskah | Ukuran | Catatan data |
|---|---|---|---|
| AWAL 0→10% | kalimat 1 (hook) | hilang 0→10% | — |
| **ZONA 10→30%** | **kalimat 2–4** | **sisa 10→30% = bertahan(30%) / bertahan(10%)** | membedakan laris/sepi: AUC 0,70; median laris 0,68 vs sepi 0,59; median semua ± 0,64 |
| TEBING | 3 penurunan tercuram | + kalimat yang sedang diucapkan | butuh durasi + `dialog.json`/`words.json` |
| LUNCUR 30→95% | isi tengah & akhir | laju turun per 10% video | — |

Bertahan bisa > 1 karena Short ditonton ulang — itu normal.

## Tiga masalah, tiga perbaikan berbeda
- **AWAL bocor** → kalimat 1 / bingkai pertama (Sekar + Nadia).
- **ZONA 10→30% rendah (< ± 0,60)** → kalimat 2–4 tidak lanjut aksi. Cek naskahnya dengan aturan
  `../sekar/.claude/skills/yt-script/SKILL.md` (kalimat 2–3 lanjut-aksi/keterangan) dan sebut kalimatnya.
- **TEBING** → satu momen: pergantian tokoh tanpa penanda, keterangan panjang, adegan yang membingungkan.
- **LUNCUR datar tapi tinggi** → tempo; perbaikannya memotong, bukan menulis ulang.
- Semua sehat tapi views rendah → masalahnya kemasan (judul/thumbnail, Yoga `yt-package`) atau cerita (Dimas).

## Khusus teater serial
- **Babak 1 vs babak 2**: bandingkan sisa 10→30% dan views 48 jam kedua Short. Babak 2 jauh lebih buruk
  → babak 2 tidak berdiri sendiri (`yt-shorts`).
- **Video panjang**: bertahan di awal tiap bab (dari `yt-chapters`). Penurunan tajam di awal babak 2 →
  gantungan babak 1 lemah. Pembuka yang kehilangan > separuh penonton → pembuka terlalu panjang.
- Jam tonton video panjang dicatat terus (jalur 4.000 jam).

## Alat
`retensi.py` (folder ini), dijalankan pipeline (Tari tidak punya terminal):
```
python3 retensi.py kurva.json --durasi 38 --kalimat babak-1/dialog.json
python3 retensi.py --semua data.json          # banyak video, diurutkan dari sisa 10→30% terburuk
```
Pengumpul data yang sudah ada: `pipeline/kurva_mingguan.py` (views, retensi, bertahan 10/30/95%, dugaan
kalimat 2–3). Perluasan per babak/bab masuk Fase 4.

## Yang diserahkan
**Satu** kebocoran terbesar + **satu** perubahan untuk naskah berikutnya (siapa: Sekar/Nadia/Yoga/Dimas). Daftar
lengkap hanya bila diminta. Perubahan aturan agen tetap lewat usulan ke Raka → ✅ Bos (`siklus-perbaikan`).
