---
name: prinsip-animasi
description: Prinsip animasi (12 prinsip klasik Disney, diterjemahkan ke aturan kode) untuk gerak kartun Remotion Kantor AI — membuat gerak tokoh, kamera, dan efek terasa hidup, berbobot, dan mudah dibaca. Gunakan saat membuat/merevisi animasi kartun, saat gerakan terasa kaku/melayang/mekanis, atau saat memeriksa cuplikan adegan.
---

# Prinsip Animasi untuk Kartun dari Kode

Ditulis ulang oleh tim Kantor AI dari 12 prinsip animasi klasik (Thomas & Johnston, *The Illusion of Life*, 1981).
Tujuannya: penonton langsung paham **siapa melakukan apa, dengan tenaga seberapa, dan bagaimana perasaannya** —
dalam 2–4 detik per adegan Shorts.

## Aturan utama
1. **Satu aksi utama per adegan.** Tulis dulu dalam satu kalimat: tokoh, niat, tenaga, tujuan, perasaan
   ("Poon Lim membengkokkan pegas dengan susah payah, lalu lega"). Gerak lain hanya pendukung.
2. **Pilih 2–4 prinsip yang memperbaiki masalah adegan itu**, jangan memaksakan ke-12-nya.
3. **Gerak harus terbaca tanpa efek.** Partikel, guncangan, dan kilau hanya penegas — tidak boleh menutupi pose yang lemah.
4. **Deterministik:** state = f(frame). Tanpa acak tak berbenih (pakai `rnd(i)`), tanpa bergantung frame sebelumnya —
   Remotion merender frame paralel dan acak urutannya.

## 12 prinsip → aturan kode
| Prinsip | Artinya | Cara di kode |
|---|---|---|
| **Squash & stretch** | Benda lunak memipih saat tumbukan, memanjang saat cepat | `scaleY` 0,85 / `scaleX` 1,15 sesaat saat kontak; jaga volume (sx·sy ≈ 1) |
| **Anticipation** | Ancang-ancang sebelum aksi | 4–8 frame gerak kecil berlawanan arah sebelum aksi utama (mundur sebelum melompat) |
| **Staging** | Aksi terbaca jelas | Siluet tokoh tidak tertutup; aksi di tengah-atas layar (di atas subtitle); kamera mengarah ke aksi |
| **Straight ahead / pose to pose** | Rancang pose kunci dulu | Tentukan pose di frame kunci (awal, puncak, kontak, akhir), lalu interpolasi |
| **Follow-through & overlap** | Bagian tubuh tidak berhenti bersamaan | Rambut/kain/lengan tertinggal 2–6 frame dari badan (offset fase pada sin/interpolasi) |
| **Slow in & slow out** | Percepat dan perlambat | Easing (`Easing.inOut`, `spring`) — hindari gerak linear kecuali mesin/benda jatuh bebas |
| **Arcs** | Gerak alami melengkung | Tangan, lompatan, lemparan mengikuti busur, bukan garis lurus |
| **Secondary action** | Gerak tambahan yang memperkuat | Berkedip, napas, ombak, awan — kecil dan tidak bersaing dengan aksi utama |
| **Timing** | Jumlah frame menentukan bobot & emosi | Benda berat lambat mulai & lama berhenti; kaget = cepat (3–5 frame); sedih = lambat |
| **Exaggeration** | Lebih besar dari aslinya agar terbaca | Ekspresi dan pose dilebih-lebihkan 20–40 %, terutama di layar HP |
| **Solid drawing** | Bentuk konsisten & berbobot | Proporsi tokoh tetap antar adegan (pakai pustaka tokoh), garis & warna mengikuti gaya channel |
| **Appeal** | Tokoh menarik & mudah disukai | Siluet jelas, wajah ekspresif (mata besar, alis tebal), warna kontras dengan latar |

## Fase aksi (blok sebelum memoles)
Istirahat → **ancang-ancang** → komit/lepas → lewat → puncak/tahan → **kontak/tumbukan** → lewat batas (overshoot) → mengendap.
Untuk tiap fase tetapkan: durasi (frame), posisi/jalur, rotasi & titik putar (pivot), kontak yang harus diam,
bagian yang tertinggal, dan penegas opsional (kedip, guncangan, debu, kilau).

## Kamera di Shorts
- Satu gerak kamera per adegan (zoom pelan *atau* geser), selesai sebelum adegan berganti.
- Guncangan hanya untuk tumbukan/ledakan, ≤ 0,8 dtk, amplitudo menurun.
- Hindari zoom yang mendorong aksi ke area subtitle (bawah) atau ke zona tombol YouTube (kanan, atas).

## Periksa cuplikan (sebelum ke Laras)
- [ ] Aksi utama terbaca dari 1 frame tengah tanpa membaca subtitle.
- [ ] Tidak ada benda yang menutupi wajah/aksi, tidak ada bagian tubuh "patah" (siku ke atas, tangan melayang).
- [ ] Kontak diam saat harus diam (kaki di rakit, tangan di gagang).
- [ ] Ada ancang-ancang sebelum aksi besar dan pengendapan sesudahnya.
- [ ] Tokoh sama persis dengan adegan lain (warna, proporsi, pakaian).
