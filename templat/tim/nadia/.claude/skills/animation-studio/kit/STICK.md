# kit/stick.js — gaya KARTUN (stick figure)

Keputusan Bos 2026-11-21: gabungan **gerak & tempo stick figure** (rangka, wajah ekspresif, kamera tak pernah diam,
whip pan) dengan **tampilan kartun hangat** (garis tinta tebal `#2a2024`, warna lembut, kertas tipis). Score memakai
`STYLE = 'kartun'` (kertas 0.32 + butiran + vinyet tipis — hanya mengenai `draw`). Subtitle, teks, angka, dan foto
asli SELALU di `overlay` supaya mulus.

Rangka/wajah/kamera/whip diadaptasi dari skill stick-figure karya Artem Novitckii (MIT, `LICENSE-stick.txt`).
Contoh reel aslinya ada di `stick-contoh/` — baca `shots.js` untuk meniru tempo & cara menggerakkan tokoh.

## Kerangka film.js
```js
const VO = await Studio.loadJSON('out/voice.json');           // di init
const SHOTS = [
  { start: VO.lines[0].t, end: VO.lines[1].t, tr: 'whip', draw(ctx, lt, t) { ... } },   // waktu WAJIB dari VO
  ...
];
Studio.film({
  draw: (ctx, t) => Stick.adegan(ctx, t, SHOTS),            // dunia kartun (kena gaya kartun)
  overlay: (ctx, t) => { /* subtitle karaoke, HOOK, label foto, angka grafik, foto asli */ },
});
```
Satu adegan (`draw(ctx, lt, t)`; `lt` = detik di dalam adegan):
```js
const cam = { x: 540 + Stick.goyang(lt)[0], y: 980 + Stick.goyang(lt)[1], z: Stick.kf(lt, [[0, 1], [3, 1.08]]) };
Stick.kamera(ctx, cam, 0.08); Stick.langit(ctx);                       // jauh: hampir diam
Stick.kamera(ctx, cam, 0.15); Stick.awan(ctx, 200 + lt * 8, 300, 110, 2);
Stick.kamera(ctx, cam, 1);                                             // depan
Stick.tokoh(ctx, { x: 420, y: 1050, s: 420, warna: 'terakota', pose: 'tunjuk',
  wajah: { mata: 'lebar', mulut: 'o', lirik: [0.6, 0] }, bicara: Stick.mulut(VO, t, 'narator'), aksesori: 'janggut',
  topi: (ctx, hx, hy, hr) => { /* topi khas cerita, garis tebal */ } });
```

## API
| Fungsi | Isi |
|---|---|
| `Stick.tokoh(ctx, o)` | `x, y` (titik kaki), `s` tinggi (300–500 di 9:16), `hadap` 1/-1, `warna` (terakota, mustard, teal, biru, plum, hijau, krem, coklat, merahGaris, biruGaris atau `[isi, garis]`), `pose` (idle, angkat, pinggang, tunjuk, pikir, kaget, duduk), `kaki`/`lengan` manual `{L:[a1,a2],R:[...]}` atau `{ik:[x,y]}` (tangan meraih titik lokal), `wajah`, `bicara`, `condong`, `pantul` (lompat, negatif = naik), `pipih` (squash 0.85–1.15), `miringKepala`, `aksesori` (janggut, kumis, rambut) + `aksesoriWarna`, `topi(ctx,hx,hy,hr,ink)`, `baju(ctx, torso, bbox)`, `pegang(ctx, sisi, tangan, sudut, side)` untuk benda di tangan, `pipiMerah`, `kulit` |
| `wajah` | `mata`: normal, lebar, sipit, senang, tidur, pusing, x, malas, setengah · `mulut`: senyum, datar, sedih, licik, o, kucing, nyengir, gigi · `lirik [x,y]` (-1..1) · `kedip` 0..1 · `alisNaik`, `alisMiring`, `hadap` (-1..1 menoleh) |
| `Stick.mulut(VO, t, id)` | gerak bibir dari suara asli → isi `bicara` (mulut terbuka mengikuti keras-pelan) |
| `Stick.jalan(t)` / `Stick.ayun(t)` | siklus kaki / lengan berjalan (pakai `t` adegan × kecepatan) |
| `Stick.kamera(ctx, cam, d)` | lapisan berkedalaman: 0.08 langit · 0.15 awan · 0.3 bukit/gedung jauh · 0.45 tengah · 1 depan |
| `Stick.goyang(t, amp=4)` | goyang kamera tangan halus — pakai di SEMUA adegan |
| `Stick.jalurKamera(t, JALUR, {goyang})` | **kamera berjalan seperti kameramen**: JALUR `[{t, x, y, z, r, gerak}]` titik tujuan di satu dunia → `{x,y,z,r,kabur}` untuk `Stick.kamera` |
| `Stick.guncang(lt, t0)` | guncangan benturan (tambahkan ke cam.x/y) |
| `Stick.adegan(ctx, t, SHOTS)` | menyusun adegan + whip pan (blur gerak 0.2 dtk) atau potong |
| `Stick.dentum(ctx, x, y, r, lt, t0)` | benturan: ledakan kuning + kilat — selalu bersama `guncang` |
| Latar & efek | `langit, matahari, awan, asap, ledakan, bintang, kilau, keringat, benda(ctx, bentuk, warna, lw, bbox), teks` |
| Gerak | `kf(t, [[t0,v0],[t1,v1,easing]])`, `ease/easeIn/easeOut/backOut/elastic`, `rng(seed)` (JANGAN Math.random) |

## Aturan gaya (wajib)
- **Tempo Short**: 10–12 adegan, kebanyakan 2–4 dtk; hook sudah BERGERAK di bingkai pertama; satu ide baru = satu adegan
  baru; adegan penjelas (mekanisme) boleh paling panjang.
- **Kamera hidup, isi tenang**: kamera berpindah ANTARA hal penting (dari tokoh ke benda yang disebut), dorong pelan
  1 → 1.06–1.1 + `goyang` halus (amp 3–4). Elemen yang sudah mendarat DIAM; jangan tambah goyangan/“bernapas” pada benda
  atau teks (panduan HyperFrames: gerak tanpa sebab terlihat buatan mesin). Pergantian adegan/sudut (Bos 2026-11-22):
  KAMERA SEPERTI KAMERAMEN: di dalam satu ruang TIDAK ada potongan — pakai `Stick.jalurKamera(t, JALUR)` (kamera berjalan
  antartitik dengan percepatan-perlambatan + goyang tangan); `whip` hanya untuk pindah ruang (2–3× per Short). Tulis juga
  `isyarat.json` (efek suara per benda/gerak) — lihat aturan di tugas film.
- **Benturan / fakta mengejutkan** = `dentum` + `guncang` + tokoh `pipih`/`pantul` + mata `lebar`.
- **Tokoh**: kepala besar, ekspresi BESAR & berganti sesuai kalimat; tokoh bicara = `bicara: Stick.mulut(...)`; tokoh lain
  bereaksi (lirik ke pembicara, kedip). Warna baju beda per tokoh, sama sepanjang video.
- **Tampilan hangat**: garis tinta tebal (`Stick.INK`, lebar 6–9 px untuk benda), warna lembut dari `Stick.WARNA`/`Stick.LATAR`,
  bayangan sisi tipis (`benda(..., bbox)`), latar sederhana tapi berisi 2–4 benda khas cerita yang sesekali bergerak
  (uap, daun, kertas terbang) — "detail kecil yang hidup".
- **Tata letak 9:16 (zona aman Short y 288–1248)**: pita subtitle narator `Stick.caption` di y ± 1150–1220 → tanah/kaki tokoh di
  y ≈ 1040–1060, tokoh `s` 380–440 (kepala ± y 620–700), benda penting di y 300–1040. Di bawah y 1250 hanya lantai/latar
  (tertutup tombol & judul YouTube). Hook di y ± 420. 16:9: caption di bawah (H−150), tokoh berdiri di y ≈ H−230.
- 16:9 (video panjang): dunia digambar lebih lebar, cam.x tengah 960; tokoh `s` 380–460.

## Tambahan (paket HyperFrames, 2026-11-21) — WAJIB dipakai bila cocok
| Fungsi | Pakai untuk |
|---|---|
| `Stick.caption(ctx, t, VO, {tekan, foto})` | **SATU-SATUNYA cara menggambar teks ucapan** (di `overlay`). Bos 2026-11-24: baris NARATOR = subtitle kecil di bawah (frasa ± 5 kata, pita gelap tipis, seperti video panjang — juga di 9:16); baris TOKOH = **balon dialog di atas kepala tokoh yang bicara**, otomatis dari posisi `Stick.tokoh` bingkai itu. Syarat balon: tokoh pembicara digambar dengan `bicara: Stick.mulut(VO, t, '<id pemeran>')` (atau `nama: '<id>'`), terlihat di layar, dan ada ruang ± 200 px di atas kepalanya. Tokoh tak terlihat / foto asli sedang tampil → kalimatnya jadi subtitle bawah. Jangan tulis kode subtitle sendiri. |
| `Stick.hook(ctx, t, HOOK_TEKS)` | teks hook 2 detik pertama (di `overlay`). |
| `tr: 'whip'` / `'coret'` / `'cut'` di SHOTS | whip = blur gerak sungguhan 0.45 dtk (pindah tempat/waktu); coret = pita zigzag 1.1 dtk (pergantian babak, maks 1×); sisanya cut. |
| `Stick.guncang(lt, t0, 'ringan'|'sedang'|'kuat')` | → `[dx, dy, putar]`; tambahkan ke cam.x / cam.y / cam.r saat benturan/kaget. |
| `Stick.reaksi(lt, t0)` | akting saat emosi berubah: `{pipih, pantul, berganti, miring}` → ancang-ancang, tertekan, ekspresi baru (`berganti`), mengendap. |
| `Stick.keadaan(lt, [[0,'normal'],[1.4,'kaget']])` | ekspresi berkunci per waktu. Kepala/mata memimpin; badan pakai `Stick.tunda(lt)`. Jangan gerakkan kedua lengan atau kedua mata serempak. |
| `Stick.panah / lingkari / garisBawah(…, u)` | anotasi gaya tangan yang tergambar perlahan (u 0..1) — tunjuk benda yang disebut narasi. |
| `Stick.fotoArsip(ctx, img, lt, {x,y,w,h, bingkai:true, dur, label, ilustrasi, bahasa})` | FOTO ASLI di `overlay`: Ken Burns + getar film halus + butiran + kedip cahaya; `bingkai:true` = bingkai coretan miring −1.2° (menyatu dengan dunia kartun). |
| `Stick.hitung(lt, t0, dari, ke)` | angka/tahun berhitung 1.4 dtk, mendarat lalu diam → `{nilai, skala}` (gambar di `overlay`). |
