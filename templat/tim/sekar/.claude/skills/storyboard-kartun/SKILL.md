---
name: storyboard-kartun
description: Format naskah + storyboard untuk video KARTUN 2D bercerita (40–50 detik) yang dianimasikan Nadia dari kode. Gunakan saat tugas produksi berformat kartun, saat diminta storyboard kartun/adegan animasi, atau saat merevisi storyboard kartun.
---

# Storyboard Kartun (40–50 detik)

Nadia menggambar & menganimasikan setiap adegan dengan kode (SVG/Remotion). Deskripsi adeganmu adalah **brief
animasi**: harus jelas, bisa digambar, dan bisa digerakkan. Durasi adegan dihitung otomatis dari suara Bayu.

## Naskah
- **85–105 kata** (suara utama Gemini Achird ≈ 2,1–2,6 kata/dtk tergantung model → ±40–50 dtk; cadangan Edge ≈ 2,29). Wajib 35–55 dtk.
- **Wajib skill `teknik-cerita`**: alur perkenalan → masalah → usaha → hasil → kejutan, kalimat saling menyambung,
  gaya ngobrol. Tanpa CTA panjang di akhir — ending adalah kejutan cerita.
- Fakta hanya dari paket riset Dimas (kisah nyata) — hormati bagian "jangan diklaim".

## Aturan adegan (agar bisa dianimasikan dengan baik)
1. **7–10 adegan**, satu adegan = 1–2 kalimat (ikuti ketukan cerita). Setiap kalimat masuk tepat satu adegan, urut.
2. **Satu aksi utama yang terlihat** per adegan (duduk lemas, membengkokkan pegas, melambai, berlari, menunjuk).
   Hindari aksi rumit yang sulit digambar: banyak orang berinteraksi, tangan memegang benda kecil yang detail,
   perkelahian, close-up wajah realistis.
3. **Latar sederhana & berulang**: laut, pantai, hutan, gunung, gurun, salju, langit/malam, kota kecil, rumah.
   Satu video sebaiknya ≤ 3 latar berbeda.
4. **Tokoh** sedikit (1 tokoh utama, maks 2 tokoh pendukung). Tulis ciri tokoh yang konsisten di field `tokoh`.
5. **Tidak ada adegan sadis/gore**: kematian, darah, luka parah tidak digambarkan — cukup disiratkan.
6. **Kamera**: pilih satu — `zoom-in`, `zoom-out`, `geser-kiri`, `geser-kanan`, `diam`, `guncang` (hanya tumbukan/ledakan).
7. **Caption** (opsional, ≤ 4 kata): tanggal/angka penting, mis. "1942", "133 hari".
8. **Suara — WAJIB LENGKAP di setiap adegan** (paket ElevenLabs berbayar sejak 2026-10-20; keputusan Bos: jangan diirit,
   semua efek disimpan ke pustaka untuk dipakai ulang). Tiap adegan: **1 efek `latar`** (suasana tempat: angin, hujan,
   dapur, laboratorium, pabrik, keramaian, hutan, ombak) **+ 1–3 efek `sekali`** untuk aksi yang terdengar (pintu, langkah,
   benda jatuh, sobek, letusan, tawa, kaget, mesin menyala). Maks 4 per adegan.
   - `kata`: untuk efek `sekali`, tulis kata di naskah yang memicu bunyinya (mis. "sobek", "jatuh") → bunyi tepat di kata itu.
     Tanpa `kata`, bunyi disebar merata di adegan.
   - **Pakai ulang `id` dari pustaka** yang diberikan di tugas bila suaranya benar-benar cocok; bila tidak ada yang pas,
     buat efek baru: `id` singkat (kata-hubung, bahasa Indonesia) + `prompt` bahasa Inggris yang spesifik dan berkualitas
     (sumber bunyi, bahan, jarak, suasana — mis. "heavy wooden door creaking open slowly in a quiet stone hallway").
   - Efek baru tidak perlu dihemat: setiap efek baru menambah pustaka permanen.
9. **Musik** (satu untuk seluruh video): `tegang`, `sedih`, `ceria`, `misterius`, `heroik`, atau `tenang`.

## Skema → `catatan/naskah/<slug>.storyboard.json`

```json
{
  "format": "kartun",
  "judul": "Bertahan 133 Hari di Rakit 🌊",
  "naskah": ["Pria ini bertahan 133 hari sendirian di laut.", "..."],
  "tokoh": [
    {"id": "poon", "nama": "Poon Lim", "ciri": "pria Tionghoa 24 tahun, rambut hitam pendek, kaus dalam putih, celana gelap, tanpa alas kaki"}
  ],
  "scenes": [
    {"id": "a1", "kalimat": [1], "latar": "laut lepas saat senja, matahari besar di cakrawala",
     "aksi": "Poon Lim duduk sendirian di rakit kayu kecil, bergoyang pelan mengikuti ombak",
     "suasana": "sepi, megah", "kamera": "zoom-out", "caption": "133 hari",
     "suara": [{"id": "ombak-tenang", "jenis": "latar"}, {"id": "angin-laut", "jenis": "sekali", "kata": "sendirian",
                "prompt": "a strong gust of sea wind sweeping over open water"}]},
    {"id": "a2", "kalimat": [2], "latar": "laut malam berbintang",
     "aksi": "kapal kargo meledak terkena torpedo, bola api, kapal miring dan tenggelam",
     "suasana": "tegang", "kamera": "guncang", "caption": "1942",
     "suara": [{"id": "laut-malam", "jenis": "latar", "prompt": "calm open sea at night, soft waves, faint creaking ship hull"},
               {"id": "ledakan-kapal", "jenis": "sekali", "kata": "torpedo", "prompt": "distant ship explosion at sea, deep boom with water splash"},
               {"id": "logam-berderit", "jenis": "sekali", "kata": "tenggelam", "prompt": "huge steel ship hull groaning and creaking as it tilts"}]}
  ],
  "musik": "tegang",
  "deskripsi": "2–3 kalimat + Sumber: <URL>",
  "tags": ["..."],
  "sumber": ["https://..."],
  "threads": {"teks": "≤ 450 karakter", "kartu_judul": "≤ 8 kata", "kartu_poin": ["≤ 7 kata", "…", "…"]}
}
```
- `id` adegan: `a1`, `a2`, … berurutan. `kalimat` = nomor kalimat di `naskah` (mulai 1).
- `naskah` harus persis sama dengan teks yang dibacakan (file `.md`).
- `threads`: HANYA bila Threads aktif (saat ini DITUNDA); formatnya sama seperti skill `storyboard-json` (teks ≤ 450 karakter tanpa tautan, kartu 3 poin).
- Keluarkan JSON valid; periksa sekali lagi sebelum disimpan.
