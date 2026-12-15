---
name: kartun-cerita
description: Prosedur Nadia membuat video KARTUN 2D dari storyboard kartun Sekar — menulis file episode (React/SVG untuk Remotion) memakai pustaka kartun, aturan teknis, dan cara memeriksa cuplikan. Gunakan saat tugas produksi berformat kartun, saat merevisi episode kartun, atau saat diminta menggambar/menganimasikan adegan.
---

# Kartun Cerita — Menulis Episode

Kamu menulis **satu file episode** berisi komponen adegan. Pipeline memasangnya ke template `Cartoon`, memeriksa
TypeScript, merender cuplikan tiap adegan untukmu, lalu merender video penuh. Narasi, subtitle, caption, transisi
silang, dan progress bar sudah ditangani template — **jangan** menggambarnya di episode.

## Lokasi file
- Tulis ke: `catatan/kartun/<slug>/episode.tsx` (slug dari tugas).
- Baca dulu (wajib):
  - **Pustaka**: `<REMOTION>/src/cartoon/parts.tsx` (tokoh `Hero`, latar & properti) dan `<REMOTION>/src/cartoon/kit.tsx`
    (`Camera`, `OnRaft`). Path `<REMOTION>` diberikan di tugas.
  - **Contoh episode lengkap**: `<REMOTION>/src/cartoon/episodes/contoh-poon-lim.tsx` — tiru strukturnya.
- Saat file dipasang, ia berada di `src/cartoon/episodes/`, jadi impor pustaka memakai `'../parts'` dan `'../kit'`.

## Kontrak file (wajib)
```tsx
import React from 'react'
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing } from 'remotion'
import { Sky, Sea, Sun, Cloud, Hero, Raft, HORIZON, bob, tilt, rnd } from '../parts'
import { Camera, OnRaft, RAFT_Y } from '../kit'

function A1({ dur }: { dur: number }) {
  const f = useCurrentFrame()            // frame lokal adegan, mulai 0; dur = panjang adegan (30 fps)
  return (
    <Camera dur={dur} from={[540, 960, 1.3]} to={[540, 900, 1.0]}>   {/* [fokusX, fokusY, zoom] */}
      <Sky mood="sunset" />
      <Sea mood="sunset" frame={f} />
      <OnRaft frame={f} pose="sit" />
    </Camera>
  )
}

export const SCENES: Record<string, React.FC<{ dur: number }>> = { a1: A1 /* , a2: A2, … sesuai id storyboard */ }
```
- **Impor yang diizinkan hanya**: `react`, `remotion`, `'../parts'`, `'../kit'`. Tidak boleh `fetch`, `require`,
  `process`, `window`/`document`, `import()` dinamis, file/gambar luar, atau `Math.random()` (pakai `rnd(i)`).
  Pipeline menolak file yang melanggar.
- Setiap `id` di storyboard wajib ada di `SCENES`.
- Kanvas SVG 1080×1920 (`Camera` sudah membungkus `<svg viewBox="0 0 1080 1920">`). Semua elemen di dalam `Camera` adalah SVG.

## Komposisi layar (Shorts)
- **Aksi utama di y 300–1130** (di atas subtitle). Area subtitle y 1170–1500 — jangan taruh wajah/aksi penting di sana.
- Atas ±170 px untuk caption; kanan ±150 px tertutup tombol YouTube.
- `HORIZON` = 840 (garis laut/tanah). `RAFT_Y` = 1060.
- **Tokoh harus besar & terbaca di HP**: tinggi tokoh di layar minimal ±1/3 tinggi layar (≥ 600 px setelah zoom kamera);
  pakai zoom kamera 1,4–2,2 pada adegan aksi/ekspresi, wide shot hanya untuk adegan pembuka/latar.
- **Kaki/lantai tokoh berdiri harus di atas y 1130** (tidak tertimpa subtitle) — sesuaikan titik fokus kamera.
  (Temuan Laras, uji kartun #2: sepatu tertimpa subtitle di 8 adegan; tokoh terlalu kecil, setengah layar bawah kosong.)
- Hati-hati dengan zoom kamera: titik fokus menjadi pusat layar (540, 960); zoom 2× menggandakan jarak dari fokus.
  Contoh: benda di y = fokus + 100 akan tampil di y 960 + 200.

## Tokoh
- `Hero` = manusia kartun duduk, berkedip & bernapas sendiri. Pose: `sit`, `bend`, `canvas`, `reach`, `weak`, `cling`.
  Ganti warna untuk tokoh lain: `look={{ skin, skinShade, hair, shirt, pants }}` — pakai warna yang SAMA di semua adegan.
- Butuh tokoh/pose/properti/latar yang belum ada? **Gambar sendiri di file episode** sebagai fungsi SVG kecil
  (mis. `function Camel(...)`). Ikuti gaya pustaka: bentuk datar, sudut membulat, warna dari palet yang sama.
  Skill gaya: `illustration-flat` (tanpa garis tepi, seperti pustaka). Untuk channel bergaya garis tinta: `illustration-outlined-cartoon`.
- Properti buatanmu yang bagus akan dipindahkan ke pustaka oleh pengembang — tulis rapi dan beri komentar singkat.

## Gerak
Ikuti skill `prinsip-animasi`: satu aksi utama per adegan, ancang-ancang sebelum aksi besar, easing (bukan linear),
bagian tubuh/kain tertinggal sedikit, kamera satu gerak per adegan. Semua gerak dihitung dari `f` (deterministik).

## Cuplikan & revisi
- Pipeline merender 1 cuplikan per adegan ke `catatan/render/<slug>/adegan-N.jpg` dan memintamu memeriksanya dengan Read.
- Periksa dengan daftar di `prinsip-animasi` + **adegan cocok dengan storyboard** + tidak ada benda menutupi wajah +
  tidak ada yang terpotong/keluar layar + tokoh konsisten. Jika ada masalah, perbaiki file episode (Edit) lalu laporkan.
- Kesalahan TypeScript dari pipeline: perbaiki tepat baris yang disebut, jangan menulis ulang seluruh file.

## Hemat kuota
Tulis seefisien mungkin: pakai ulang pustaka & helper, jangan menggambar detail yang tidak terlihat di layar HP,
7–10 adegan × ±30–60 baris sudah cukup; pakai ulang latar & tokoh antar adegan.
