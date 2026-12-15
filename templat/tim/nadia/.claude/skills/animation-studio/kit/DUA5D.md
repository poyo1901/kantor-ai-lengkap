# Gaya 2.5D — latar & benda 3D, tokoh stickman 2D (keputusan Bos 2026-12-09)

Dipakai bila profil channel memilih **Jenis animasi: 2.5D**. Pipeline sudah memasang Three.js (`lib3d/`) dan
`kit/dua5d.js` (global `Dua5D`). Contoh lengkap yang disetujui Bos: `kit/contoh-25d/film.js` + `kit/contoh-25d/adegan.forma`.

## Yang kamu tulis
1. `model/adegan.forma` — latar & benda 3D dalam bahasa **Forma-Pipe** (Sculta). Pipeline mengubahnya jadi `model/adegan.glb`
   sebelum uji cepat; galat bahasa dikembalikan ke kamu. Boleh beberapa berkas (`model/rumah.forma`, `model/hutan.forma`).
2. `film.js` — seperti biasa (`Studio.film({init, draw, overlay})`), memakai `Dua5D` + `Stick`.
3. `isyarat.json` — seperti biasa (efek realistis & pelan saja).

## Forma-Pipe ringkas (Z ke atas, meter)
- Bentuk: `box(sx,sy,sz)` · `cyl(r,h,segs=32,z0=0)` (TANPA z0 silinder berpusat di tengah tingginya) · `cone(r0,r1,h)` · `sphere(r)` ·
  `torus(R,r)` · `revolve([(r,z),...],segs=)` (guci, vas, tiang bubut) · `extrude2d([(x,y),...],z0,z1)` (atap, papan) · `loft(...)`.
- Operasi berantai `|`: `move(x,y,z)` · `rot(rx,ry,rz)` · `scale(sx,sy,sz)` · `cut(bentuk, at=(x,y,z))` (lubang jendela/pintu) ·
  `bevel(top_rim, 0.03)` · `smooth(45)` · `mat("nama", color=(r,g,b), roughness=0.8, metallic=0, emissive=(r,g,b))`.
- Banyak salinan: `inst(_proto, at=[(x,y,z),...], name="pohon")` (awali bentuk bantu dengan `_`).
- **Benda yang akan digerakkan** (tutup, pintu, perahu): buat di titik 0 sebagai bagian bernama sendiri, lalu di film
  `D.ambil('tutup', induk, [x,y,z])` — titik 0 = titik putar.
- Koordinat di Three.js: x tetap, **z Forma → y Three (atas)**, **y Forma → -z Three**. Kamera biasanya di z positif melihat ke -z.
- Gaya: bentuk sederhana & bersih (low-poly hangat), warna lembut sesuai MEREK channel, latar tidak ramai. Cukup 1 ruang/tempat per
  adegan; jangan memodelkan tokoh (tokoh = stickman 2D).

## film.js dengan Dua5D
```js
const D = await Dua5D.mulai({ glb: 'model/adegan.glb', latar: 0xf3e3c6 });  // di init (opsi: matahari, arahMatahari, kabut, piksel)
const tutup = D.ambil('tutup', D.ambil('guci', null, [0.45, 0, -1.5]), [0, 1.38, 0]);
Dua5D.jalur([[t, [x,y,z], [tx,ty,tz], fov], ...]);     // kamera berjalan, waktu dari VO.lines[i].t / kata
// draw(ctx, t):
Dua5D.kamera(t); Dua5D.gambar(ctx);                    // latar 3D lebih dulu
const p = Dua5D.posisi([x, 0, z]);                     // kaki tokoh di lantai 3D → {x, y, s} layar
Stick.tokoh(ctx, { x: p.x, y: p.y, s: p.s, nama: 'pandora', bicara: Stick.mulut(VO, t, 'pandora'),
  lengan: { R: { ik: p.ik(tutup, 0.05) } } });          // tangan memegang benda 3D
// overlay: Stick.caption(ctx, t, VO, {tekan}) — balon dialog di atas kepala & subtitle narator otomatis
```
- Akses Three.js: `D.THREE` (jangan `import()` — dilarang pemeriksa kode). Efek kecil (debu, cahaya, makhluk ajaib) boleh dibuat
  langsung dengan `D.THREE` (Mesh + MeshStandardMaterial) dan `D.scene.add(...)`.
- Tokoh digambar SETELAH `Dua5D.gambar(ctx)` dan urut dari yang paling jauh ke paling dekat kamera.
- Kamera: pindah antar titik halus (sudah otomatis); `Dua5D.guncang(0.02, t)` untuk benturan. Jangan memotong kepala tokoh
  yang sedang bicara (balon dialog butuh ruang ± 200 px di atasnya).
- Render 3D lambat (± 2–3 dtk per bingkai di server): hindari ribuan objek, bayangan cukup satu cahaya matahari.
