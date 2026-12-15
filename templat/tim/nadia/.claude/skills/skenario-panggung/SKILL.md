---
name: skenario-panggung
description: Dipakai untuk video gaya TEATER (narator + dialog tokoh) — gaya cat air dongeng (Animation Studio) dan Kartun Bulat Penemu (Remotion). Nadia menulis SKENARIO PANGGUNG (JSON), bukan kode; mesin `panggung.py` yang merakit dan merender 9:16 & 16:9.
---

# Skenario panggung (gaya teater)

Kamu tidak menggambar dari nol. Tokoh, latar, properti, dan efek sudah ada di pustaka; tugasmu menata **panggung**
untuk setiap baris dialog: di mana tokoh berdiri, pose & ekspresinya, ke mana kamera bergerak, efek apa yang muncul.
Kontrak lengkap: `docs/kontrak-panggung.md` (bagian 4).

## Bentuk file `<slug>.panggung.json`
```json
{"gaya": "konon", "musik": "misterius", "pemeran": {"lambung": "bangsawan", "bayi": "bayi"},
 "judul": "Babak 1 · Buih di Tengah Sungai",
 "adegan": [
  {"baris": 2, "latar": "sungai-subuh", "kamera": {"dari": [470, 1060, 1.55], "ke": [520, 1080, 1.62], "getar": 7},
   "properti": [{"id": "rakit", "x": 400, "y": 1300}],
   "tokoh": [{"id": "lambung", "x": 400, "y": 1282, "s": 0.82, "di": "rakit", "duduk": true,
              "pose": [[0, "duduk"], [0.22, "tunjuk"]], "ekspresi": [[0, "kaget"], [0.6, "bingung"]]}],
   "efek": [{"id": "simbol-!", "x": 560, "y": 820, "t": 0.04}],
   "sfx": [{"file": "kartun-pop.mp3", "t": 0.05, "volume": 0.6}]}
 ]}
```
- **Satu adegan per baris dialog** (`baris` = nomor baris di naskah babak, mulai 1). Kamera berganti tiap baris.
- Waktu (`pose`, `ekspresi`, `efek.t`, `sfx.t`) = pecahan durasi adegan 0..1. Bentuk berubah: `[[0, "a"], [0.5, "b"]]`.
- Tokoh yang `id`-nya sama dengan `siapa` di baris itu **otomatis bicara** (mulut mengikuti suara). `id` tokoh =
  `siapa` di naskah; `pemeran` memetakan id itu ke pemeran stok.
- Kamera `[x, y, zoom]` = titik dunia di tengah layar. Dunia lebih lebar dari layar (x −420..1500) supaya versi 16:9
  tidak kosong; jangan menaruh tokoh penting di luar x 150..930.
- `sfx.file` dari pustaka Bayu (`../bayu/catatan/sfx/`, lihat DAFTAR.md). Musik latar dipilih dari `musik` (suasana).

## Aturan sutradara (agar video hidup)
1. Baris pertama = gambar lebar yang langsung menunjukkan keanehan (hook visual sama dengan kalimat pertama).
2. Ganti sudut kamera tiap baris: lebar → close-up pembicara → reaksi lawan bicara → dua tokoh. Close-up zoom 1.5–1.9.
3. Setiap baris punya aksi: pose atau ekspresi berubah minimal sekali; kejutan = `getar` + `simbol-!`; bingung = `simbol-?`.
4. Tokoh melihat lawan bicaranya (`hadap`, `lihat`). Tokoh yang sedang tidak bicara tetap bereaksi.
5. Efek suara pada momen aksi (whoosh saat pindah sudut, pop saat simbol muncul), jangan lebih dari 2 per adegan.
6. Kode khusus hanya bila tokoh/benda tidak ada di stok — tulis di catatan agar diusulkan masuk stok.

## Stok per gaya
- **konon** (cat air): lihat `animation-studio/kit/KONON.md` — pemeran (kakek-bijak, bangsawan, raja, putri, pemuda,
  ibu, anak, nenek, warga-1..3, makhluk-ajaib, bayi), pose, ekspresi, latar `nama[-dalam][-waktu]`, properti, efek.
- **bulat** (Kartun Bulat Penemu): lihat `pipeline/remotion/src/cartoon/bulat/index.ts` — pemeran (penemu, asisten,
  pedagang, anak, bos-pabrik, polisi), pose (diam, jalan, duduk, tunjuk, lambai, kaget, pikir, sorak, ulur, angkat,
  tunduk), ekspresi (biasa, senang, kaget, sedih, marah, takut, bingung, tenang), latar (laboratorium, bengkel,
  pabrik, kota-lama, dapur, jalan), properti (labu-kaca, meja, mesin, papan-tulis, bola-lampu-ide, roda-gigi, kotak,
  pegas), efek (simbol-!, simbol-?, kejut, bintang, ide, asap, panah, label, lingkar). Lantai di y ≈ 1600–1660.
