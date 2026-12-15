---
name: suara-edge-tts
description: Pengetahuan Edge TTS untuk narasi bahasa Indonesia Kantor AI — pilihan suara, kecepatan, nada, timestamp per kata, batasan, dan cadangan. Gunakan saat memilih/mengatur suara, menjelaskan hasil suara, menghitung durasi naskah, atau menangani masalah TTS.
---

# Edge TTS untuk Narasi Indonesia

Data di bawah **diukur langsung di VPS** (edge-tts 7.2.8, 2026-10-13), bukan perkiraan.

## Suara bahasa Indonesia yang tersedia
| Suara | Jenis | Gaya | Kecepatan bicara terukur (naskah 121 kata) |
|---|---|---|---|
| `id-ID-GadisNeural` | wanita | Friendly, Positive | +0%: 1,67 kata/dtk · **+8%: 1,80** · +15%: 1,92 |
| `id-ID-ArdiNeural` | pria | Friendly, Positive | +0%: 2,12 kata/dtk · **+8%: 2,29** · +15%: 2,44 |

Hanya dua suara ini. Gadis bicara jauh lebih lambat dari Ardi — **anggaran kata naskah bergantung pada suara** (lihat skill
`profil-suara`).

## Parameter
- `rate`: kecepatan, mis. `+8%` (disarankan +5% s/d +12% untuk Shorts; di atas +15% mulai terdengar tergesa).
- `pitch`: nada, mis. `+0Hz` (ubah sedikit saja, ±5 Hz, agar tetap alami).
- `volume`: biarkan `+0%` — kenyaringan diatur saat normalisasi (skill `standar-audio`).
- **`boundary="WordBoundary"` wajib** untuk subtitle per kata. Bawaan edge-tts adalah `SentenceBoundary` (per kalimat).
  Event `WordBoundary` memberi `text`, `offset`, `duration` (satuan 100 ns → bagi 10.000.000 untuk detik).

## Batasan
- Edge TTS adalah layanan Microsoft **tidak resmi** (tanpa API key); bisa berubah atau dibatasi sewaktu-waktu.
- Tidak ada pilihan gaya/emosi (SSML style) untuk suara id-ID; intonasi diatur lewat tanda baca naskah (skill Sekar
  `gaya-bahasa-lisan`) dan kamus pelafalan.
- Kenyaringan mentah terlalu pelan untuk YouTube (terukur Gadis -19,6 LUFS, Ardi -16,9 LUFS) → wajib dinormalisasi.
- Bayu **tidak bisa mendengar** audio. Mutu dinilai dari data: durasi, timestamp, kenyaringan, dan laporan QA Laras.

## Cadangan bila Edge TTS gagal
1. Ulangi hingga 3 kali dengan jeda (gangguan jaringan sering sementara).
2. Masih gagal → laporkan ke Raka (status "TTS gagal") dan tahan produksi hari itu. **Jangan** beralih ke layanan berbayar
   tanpa keputusan Bos.
3. Rencana jangka panjang (keputusan Bos 2026-10-13): ElevenLabs saat channel dimonetisasi.

## Cara kerja di Kantor AI (pilihan A — tanpa terminal)
Bayu **tidak menjalankan** edge-tts sendiri. Pipeline (`tts.py`) membuat audio memakai pengaturan di
`catatan/profil-suara.md` dan kamus di `catatan/kamus-pelafalan.md`. Tugas Bayu: menjaga pengaturan & kamus itu benar,
lalu memeriksa laporan audio dari pipeline (skill `standar-audio`).
