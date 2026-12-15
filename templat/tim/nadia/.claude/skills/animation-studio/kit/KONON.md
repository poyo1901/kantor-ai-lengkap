# Pustaka gaya dongeng cat air (`kit/konon.js`)

Gaya video Konon produksi (cat air, tokoh `Ch.person` berpakaian Nusantara, latar berlapis yang hidup) dalam bentuk
pustaka. Pipeline (`studio.py → pasang_kit`) menyalin `kit/` ke tiap proyek dan memuatnya di `index.html` sebelum
`film.js` → global `Konon`. **Jangan menggambar ulang** tokoh/latar/properti yang ada di stok; tulis kode baru hanya
untuk tokoh/benda yang belum ada (lalu usulkan masuk stok).

score.js: `STYLE = 'watercolor'`. post: `{ paper: 0.95, vignette: 0.3, grain: 0.03 }`.

## Koordinat & format
Dunia = kanvas 9:16 (lebar 1080, tinggi 1920), digambar lebar x −700..1780. Kamera menunjuk **titik dunia**
`[fx, fy, zoom]`; data adegan yang sama dirender 9:16 (lebar 1080 terlihat) dan 16:9 (lebar 1920 terlihat, zoom ×0.9).
Render 16:9: `node engine/render.js stills 12 --format 16:9` / `video 2 --format 16:9`.

## Cara tercepat: skenario panggung (kontrak §4)
```js
const K = Konon;
Studio.film({
  async init() {
    const VO = await Studio.loadJSON('out/voice.json');          // lines[].who = siapa
    K.suara(VO); K.siapkanSubtitle(VO, { lambung: 'bangsawan', bayi: 'bayi' });
    P = K.panggung(SKENARIO, { VO, pemeran: { lambung: 'bangsawan', bayi: 'bayi' },
                               judul: [{ t: 0.5, end: 5, text: 'Babak 1 · Buih di Tengah Sungai' }] });
  },
  draw(ctx, t) { P.draw(ctx, t); },          // latar + properti + tokoh + efek + kartu judul + subtitle
  post: { paper: 0.95, vignette: 0.3, grain: 0.03 },
});
```
Satu adegan per baris dialog (`baris` = nomor baris di voice.json; adegan mulai 0,18 dtk sebelum barisnya):
```js
{ baris: 2, latar: 'sungai-subuh', kamera: { dari: [470, 1060, 1.55], ke: [520, 1080, 1.62], getar: 7 },
  properti: [{ id: 'rakit', x: 400, y: 1300 }],
  tokoh: [{ id: 'lambung', x: 400, y: 1282, s: 0.82, hadap: 1, di: 'rakit',
            pose: [[0, 'duduk'], [0.22, 'tunjuk']], ekspresi: [[0, 'kaget'], [0.6, 'bingung']] }],
  efek: [{ id: 'buih', x: 820, y: 1330, s: 0.6, glow: 0.8, emas: true }, { id: 'simbol-!', x: 560, y: 820, t: 0.04 }],
  gambar: (ctx, t, s) => { /* kode khusus cerita, koordinat dunia */ } }
```
- Waktu `pose`/`ekspresi`/`efek.t` = pecahan adegan 0..1. Pose berganti halus (±0,28 dtk).
- Tokoh yang `id`-nya = `siapa` baris itu otomatis bicara (mulut dari suara). `aset` atau `pemeran:{}` memilih stok.
- `di: 'rakit'|'perahu'` → tokoh ikut mengayun dengan properti itu. `duduk: true` → gestur jadi versi duduk.
- Transisi: `cut` bila latar sama, `fade` bila latar berganti (ubah dengan `transisi`).

## Stok
- **PEMERAN**: `kakek-bijak` (tongkat), `bangsawan` (patih; kopiah, sarung merah), `raja` (mahkota), `putri` (sunting
  emas, kuning Banjar), `pemuda` (destar merah), `ibu` (kerudung, selendang), `anak`, `nenek`, `warga-1..3`,
  `makhluk-ajaib` (melayang, bercahaya, tubuh bawah jadi kabut), `bayi` (bayi buih dalam bedong, bisa bicara).
  Ubah sebagian: `gaya: { shirt: '#…' }`. Lembar periksa: `K.lembarPemeran(ctx, t)`, `K.lembarGerak(ctx, t, id)`.
- **POSE**: diam, jalan, duduk, tunjuk, lambai, kaget, pikir, sorak, tunduk, ulur, sembah (+ versi `duduk-…`).
- **EKSPRESI**: biasa, senang, kaget, sedih, marah, takut, bingung, tenang, harap.
- **LATAR** (`nama[-dalam][-waktu]`, waktu = subuh/siang/senja/malam): `sungai`, `hutan`, `istana`
  (`istana-dalam` = balairung + singgasana), `desa-panggung`, `laut` (`latarOpsi: { pantai: true }`), `gunung`,
  `langit-malam`, `gua` (`latarOpsi: { obor: [[x, y, s]] }`). Garis tanah kira-kira: sungai air ≥ 720, hutan 900,
  istana 1020, desa 1160, laut pantai 1450, gunung 1300, langit-malam 1330, gua 1150.
- **PROPERTI**: rakit, perahu, obor, pelita, singgasana, sumur, pohon-besar, kelapa, rumah, istana, panji.
- **EFEK**: buih, cahaya, riak (di belakang tokoh); simbol-!, simbol-?, kilau (di depan).

## Fungsi lepas (untuk adegan tulisan tangan)
`K.latar(nama, opsi)` → lapisan · `K.lukis(ctx, t, cam, lapisan, depan)` · `K.terapkan(ctx, cam, d)` ·
`K.kamera({dari, ke, getar, getarDi})` → `cam(s)` (pakai `parallax: true` di `Shots.film`) ·
`K.tokoh(ctx, t, id, {x, y, s, hadap, pose, ekspresi, bicara, u, dur})` · `K.properti(ctx, t, id, x, y, s, opsi)` ·
`K.efek(ctx, t, id, x, y, {t0})` · `K.kartu(ctx, t, {t, end, text})` · `K.subtitle(ctx, t)` · `K.KUAS` (bloom,
washes, mist, motes, opaque, …).
