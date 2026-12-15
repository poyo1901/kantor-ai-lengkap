// CONTOH GAYA 2.5D (uji Bos 2026-12-09, disetujui): Pandora membuka guci. Model latar & benda: contoh-25d/adegan.forma
// (pipeline mengubahnya jadi model/adegan.glb). Tokoh = stickman 2D (Stick.tokoh) di posisi 3D. Waktu dari out/voice.json.
let VO = null, L = [], K = {}, D = null, gGuci, gTutup, MUS = [];
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, u) => a + (b - a) * u;
const antara = (t, a, d) => { const u = clamp((t - a) / d); return u * u * (3 - 2 * u); };
const kw = (i, w) => { const l = L[i]; if (!l) return 0; const h = l.words.find((x) => x.w.toLowerCase().replace(/[^\p{L}]/gu, '') === w); return (h || l.words[0]).t; };

Studio.film({
  async init() {
    VO = await Studio.loadJSON('out/voice.json');
    L = (VO && VO.lines) || [];
    K = { isinya: kw(0, 'isinya'), tutupnya: kw(1, 'tutupnya'), penyakit: kw(1, 'penyakit'), dunia: kw(1, 'dunia'),
      aduh: kw(2, 'aduh'), tutup: kw(2, 'tutup'), zeus: kw(3, 'zeus'), harapan: kw(3, 'harapan'), bibir: kw(3, 'bibir') };
    D = await Dua5D.mulai({ glb: 'model/adegan.glb', latar: 0xf3e3c6 });
    const T = D.THREE;
    // benda yang bergerak diambil dari model ke grup sendiri (titik 0 model = titik putar)
    gGuci = D.ambil('guci', null, [0.45, 0, -1.5]);
    for (const n of ['hias1', 'hias2', 'hias3']) D.ambil(n, gGuci);
    gTutup = D.ambil('tutup', gGuci, [0, 1.38, 0]);
    // makhluk musibah: bola ungu kecil bermata (dibuat langsung di Three.js)
    const geo = new T.IcosahedronGeometry(0.09, 1);
    for (let k = 0; k < 24; k++) {
      const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color: 0x3a1f4a, emissive: 0x401060, transparent: true }));
      m.visible = false; D.scene.add(m);
      MUS.push({ m, t0: K.penyakit - 0.15 + k * 0.07, dur: 1.8, akhir: new T.Vector3(1.9 + (k % 5 - 2) * 0.25, 2.2, -3.6),
        tengah: new T.Vector3(0.4 + (k % 7 - 3) * 0.35, 2.6, -1.2) });
    }
    Dua5D.jalur([
      [0.0, [-0.2, 1.7, 3.6], [-0.1, 1.15, -1.2], 50],              // lebar: tokoh masuk
      [K.isinya - 0.4, [-0.45, 1.6, 1.4], [0.05, 1.25, -1.3], 44],  // lebih dekat: penasaran
      [K.tutupnya, [0.5, 1.95, 1.6], [0.2, 1.45, -1.4], 46],        // tutup diangkat
      [K.penyakit, [0.4, 1.2, 3.6], [0.5, 2.2, -1.8], 56],          // mundur & mendongak
      [K.aduh - 0.1, [-0.75, 1.55, 0.85], [-0.25, 1.35, -1.05], 42],// close-up panik
      [K.zeus, [0.1, 2.0, 2.9], [0.15, 1.5, -1.3], 50],
      [K.harapan - 0.2, [0.6, 1.95, 1.6], [0.45, 1.45, -1.4], 40],  // dorong ke bibir guci
    ]);
  },

  draw(ctx, t) {
    if (!D) return;
    // benda 3D bergerak
    const naik = antara(t, K.tutupnya, 0.45) * (1 - antara(t, K.tutup - 0.05, 0.25));
    const lempar = antara(t, K.penyakit, 0.3) * (1 - antara(t, K.tutup - 0.05, 0.25));
    gTutup.position.set(-0.45 * lempar, 1.38 + 0.28 * naik + 0.25 * lempar, 0); gTutup.rotation.z = 0.9 * lempar + 0.15 * naik;
    for (const u of MUS) {
      const k = (t - u.t0) / u.dur; u.m.visible = k > 0 && k < 1; if (!u.m.visible) continue;
      const a = new D.THREE.Vector3(0.45, 1.45, -1.5);
      u.m.position.copy(a.multiplyScalar((1 - k) ** 2).add(u.tengah.clone().multiplyScalar(2 * k * (1 - k))).add(u.akhir.clone().multiplyScalar(k * k)));
      u.m.scale.setScalar(Math.min(1, k * 6)); u.m.material.opacity = 1 - antara(k, 0.85, 0.15);
    }
    Dua5D.kamera(t);
    if (t > K.penyakit && t < K.aduh) Dua5D.guncang(0.02, t);
    Dua5D.gambar(ctx);

    // tokoh stickman 2D di lantai 3D (kaki di x,z), tangan memegang tutup 3D lewat p.ik(...)
    const p = Dua5D.posisi([lerp(-1.5, -0.3, antara(t, 0, 1.6)), 0, -1.05]);
    const pegang = t >= K.tutupnya - 0.3 && t < K.penyakit;
    Stick.tokoh(ctx, {
      x: p.x, y: p.y, s: p.s, hadap: 1, nama: 'pandora', bicara: Stick.mulut(VO, t, 'pandora'),
      kaki: t < 1.6 ? Stick.jalan(t) : null,
      lengan: pegang ? { L: { ik: p.ik(gTutup, 0.05) }, R: { ik: p.ik(gTutup, 0.05) } } : t < 1.6 ? Stick.ayun(t) : null,
      wajah: t > K.penyakit && t < K.harapan ? { mata: 'lebar', mulut: 'o', alisNaik: 1.4 } : { mata: 'normal', mulut: 'senyum', lirik: [0.5, -0.4] },
      warna: ['#f7f1e3', '#f7f1e3'], panjangLengan: 1.6,
    });
  },

  overlay(ctx, t) { if (VO) Stick.caption(ctx, t, VO, { tekan: ['Harapan'] }); },   // balon dialog & subtitle otomatis
});
