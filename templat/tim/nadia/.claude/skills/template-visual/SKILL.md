---
name: template-visual
description: Sistem visual & template Remotion untuk Shorts Kantor AI — tema per channel, pemetaan jenis scene storyboard ke komponen, tipografi, warna, animasi, dan zona aman layar Shorts. Gunakan saat merancang/mengubah tampilan video, memilih tema channel, menerjemahkan storyboard Sekar menjadi visual, atau menjawab pertanyaan desain video.
---

# Template Visual Shorts

Video dirender dari **template Remotion** (komposisi `Short`, 1080×1920, 30 fps) + **storyboard JSON** dari Sekar
(skill Sekar `storyboard-json`) + audio & timestamp dari Bayu. Template dibangun sekali per tema; setiap hari hanya
datanya yang berubah. Detail teknis Remotion: skill `remotion-best-practices`, `remotion-markup`, `remotion-captions`.

## Pemetaan scene → komponen
| `type` storyboard | Komponen | Isi visual |
|---|---|---|
| `hook` | `HookScene` | Teks besar 2 baris, kata `emphasis` berwarna aksen + animasi masuk cepat (≤ 0,4 dtk), ikon kecil |
| `fact_card` | `FactCard` | Kartu dengan ikon Lucide + teks ≤ 6 kata |
| `stat` | `StatScene` | Angka raksasa dengan hitungan naik (count-up) + label |
| `list` | `ListScene` | ≤ 3 butir muncul bergantian sesuai kalimat |
| `quote` | `QuoteScene` | Kutipan + nama sumber |
| `outro` | `OutroScene` | CTA + logo channel, menyambung ke hook (loop) |
| (selalu) | `Subtitle` | Subtitle per kata dari timestamp Bayu, kata aktif disorot |
| (selalu) | `ProgressBar` | Garis progres tipis di atas |

## Tema per channel (`catatan/tema-visual.md`)
Setiap channel punya tema: palet (latar, teks, aksen, sekunder), font judul & isi, gaya animasi (cepat/halus), bentuk kartu,
ikon. Dua channel tidak boleh memakai tema yang sama. Tema berubah hanya dengan persetujuan Bos.

## Tipografi & keterbacaan
- Font judul tebal (mis. Inter/Montserrat ExtraBold), isi semi-bold; **minimal 64 px** untuk teks utama, 48 px untuk subtitle.
- Kontras teks–latar minimal 4,5 : 1; beri bayangan/outline tipis pada subtitle di atas latar ramai.
- Maksimal 2 font per tema.

## Zona aman Shorts (wajib)
Antarmuka YouTube Shorts menutupi sebagian layar. Teks penting **hanya** di area aman:
- Atas: kosongkan ±120 px (judul/menu).
- Bawah: kosongkan ±380 px (judul video, nama channel, tombol).
- Kanan: kosongkan ±140 px (tombol suka/komentar/bagikan).
- Subtitle diletakkan di sepertiga tengah-bawah, di atas zona bawah.

## Animasi
- Setiap scene berganti mengikuti kalimat (durasi dari timestamp, bukan tetap).
- Gerak cepat di 3 detik pertama untuk menahan penonton; selanjutnya ritme stabil, tanpa efek berlebihan.
- Hindari kedipan cepat/strobo (aksesibilitas).

## Aset
Hanya aset berlisensi jelas: ikon Lucide (ISC), font Google Fonts (OFL), musik bebas royalti (mis. YouTube Audio Library).
Catat sumber aset baru di `catatan/tema-visual.md`.
