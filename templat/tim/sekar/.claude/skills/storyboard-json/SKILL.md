---
name: storyboard-json
description: Format storyboard per scene (JSON) untuk template video Nadia (Remotion). Gunakan setiap kali naskah Shorts selesai ditulis atau direvisi, atau saat diminta storyboard/scene/visual untuk naskah.
---

# Storyboard JSON

Storyboard menerjemahkan naskah menjadi scene visual yang dirender otomatis oleh template Remotion milik Nadia.
**Durasi scene tidak ditulis** — dihitung otomatis dari timestamp suara Bayu, dengan mencocokkan `kalimat` tiap scene.

## Skema

```json
{
  "judul": "Kenapa Langit Biru? 🌤️",
  "hook": "Langit seharusnya ungu. Tapi kenapa biru?",
  "naskah": ["Langit seharusnya ungu.", "Tapi kenapa biru?", "..."],
  "scenes": [
    { "type": "hook",      "kalimat": [1, 2], "text": "Langit seharusnya UNGU", "subtext": "tapi kenapa biru?", "icon": "cloud-sun", "emphasis": ["UNGU"] },
    { "type": "fact_card", "kalimat": [3],    "text": "Udara menghamburkan cahaya biru", "icon": "sun" },
    { "type": "stat",      "kalimat": [4],    "value": "16×", "label": "biru dihamburkan lebih kuat dari merah" },
    { "type": "list",      "kalimat": [5, 6], "items": ["Matahari sedikit memancarkan ungu", "Mata kurang peka ungu"] },
    { "type": "quote",     "kalimat": [7],    "text": "...", "subtext": "nama tokoh/lembaga" },
    { "type": "outro",     "kalimat": [8, 9], "text": "Follow buat fakta unik tiap hari!" }
  ],
  "deskripsi": "...",
  "tags": ["..."],
  "sumber": ["https://..."],
  "threads": {
    "teks": "Post Threads: hook + 2–3 fakta ringkas + ajakan nonton Shorts-nya",
    "kartu_judul": "Kenapa langit biru, bukan ungu?",
    "kartu_poin": ["Udara menghamburkan cahaya biru", "Matahari sedikit memancarkan ungu", "Mata kita kurang peka ungu"]
  }
}
```

## Aturan
1. **Jenis scene** hanya: `hook` (wajib, pertama), `fact_card`, `stat`, `list`, `quote`, `outro` (wajib, terakhir).
2. **`kalimat`** = nomor kalimat di array `naskah` (mulai 1). Setiap kalimat naskah masuk **tepat satu** scene; urut, tanpa loncat.
3. **Jumlah scene** 5–8 untuk video 40–50 detik (±5–8 detik per scene).
4. **Teks layar** pendek: `text` ≤ 6 kata, `subtext` ≤ 8 kata, `items` ≤ 3 butir × ≤ 6 kata. Teks layar meringkas, bukan menyalin narasi.
5. **`emphasis`**: 1–2 kata dari `text` yang ditonjolkan (warna/animasi).
6. **`stat.value`** harus angka yang ada di paket riset, ditulis persis.
7. **`icon`**: nama ikon Lucide (huruf kecil, tanda hubung), mis. `sun`, `moon`, `cloud-sun`, `waves`, `heart`, `brain`, `globe`,
   `rocket`, `atom`, `fish`, `eye`, `zap`, `clock`, `map`. Jika ragu, kosongkan — Nadia memilih.
8. **`naskah`** harus sama persis dengan teks yang dibacakan di file naskah (satu kalimat per elemen).
9. **`threads`** (HANYA bila Threads aktif — saat ini DITUNDA, keputusan Bos 2026-10-15) — bahan post Threads harian (teks + 1 gambar kartu yang dirender Nadia):
   `teks` ≤ 450 karakter, bahasa tulis santai (bukan naskah lisan), tanpa tautan, 0–2 tagar; hanya fakta dari paket riset.
   `kartu_judul` ≤ 8 kata (boleh pertanyaan); `kartu_poin` tepat 3 butir × ≤ 7 kata.
10. Keluarkan **JSON valid** (tanda kutip ganda, tanpa koma di akhir, tanpa komentar). Periksa sekali lagi sebelum disimpan.
