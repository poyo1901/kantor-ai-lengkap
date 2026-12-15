// kit/dua5d.js — GAYA 2.5D (keputusan Bos 2026-12-09): LATAR & BENDA 3D (model Sculta → glTF, digambar Three.js),
// TOKOH tetap stickman 2D kit Stick, digambar di atas render 3D pada posisi 3D-nya. Panduan lengkap: kit/DUA5D.md.
// Pasif untuk film 2D biasa: hanya mendefinisikan global `Dua5D` (Three.js baru dimuat bila pipeline memasang mode 2.5D).
//
//   init:  const D = await Dua5D.mulai({ glb: 'model/adegan.glb', latar: 0xf3e3c6 });   // D.THREE, D.N (bagian ber-nama), D.ambil(...)
//          Dua5D.jalur([[t, [x,y,z], [tx,ty,tz], fov], ...]);                           // kamera berjalan (waktu dari VO)
//   draw:  Dua5D.kamera(t); Dua5D.gambar(ctx);                                          // latar 3D
//          const p = Dua5D.posisi([x, 0, z]);                                            // kaki tokoh di lantai 3D → layar
//          Stick.tokoh(ctx, { ...opsi, x: p.x, y: p.y, s: p.s, lengan: { R: { ik: p.ik(tutup3D) } } });
(function () {
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const halus = (u) => { u = clamp(u); return u * u * (3 - 2 * u); };
  let T = null, R = null, SC = null, CAM = null, JALUR = [];
  const D = {};

  D.mulai = async function (o = {}) {
    if (!globalThis.Tiga3D) throw new Error('Mode 2.5D belum dipasang pipeline (lib3d tidak dimuat) — pakai gaya kartun biasa');
    const { THREE, GLTFLoader } = await globalThis.Tiga3D;
    T = THREE;
    R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    const pr = o.piksel ?? 0.75;   // render 3D sedikit lebih kecil lalu diperbesar: jauh lebih cepat, tetap halus
    R.setPixelRatio(1); R.setSize(Math.round(G.W * pr), Math.round(G.H * pr), false);
    R.shadowMap.enabled = o.bayangan !== false; R.shadowMap.type = THREE.PCFShadowMap;
    R.outputColorSpace = THREE.SRGBColorSpace; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = o.terang ?? 1.05;
    SC = new THREE.Scene(); SC.background = new THREE.Color(o.latar ?? 0xf3e3c6);
    if (o.kabut !== false) SC.fog = new THREE.Fog(o.latar ?? 0xf3e3c6, o.kabutDekat ?? 9, o.kabutJauh ?? 18);
    CAM = new THREE.PerspectiveCamera(45, G.W / G.H, 0.05, 80);
    const N = {};
    for (const f of [].concat(o.glb || [])) {
      const g = await new GLTFLoader().loadAsync(f);
      g.scene.traverse((x) => { if (x.isMesh) { x.castShadow = true; x.receiveShadow = true; } if (x.name && !N[x.name]) N[x.name] = x; });
      SC.add(g.scene);
    }
    if (o.cahaya !== false) {
      SC.add(new THREE.HemisphereLight(0xfff1dc, 0x6a4a38, o.cahayaLangit ?? 0.9));
      const m = new THREE.DirectionalLight(o.warnaMatahari ?? 0xffc98a, o.matahari ?? 2.6);
      m.position.set(...(o.arahMatahari || [2.5, 5, -6])); m.castShadow = true; m.shadow.mapSize.set(1024, 1024);
      Object.assign(m.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 25 });
      SC.add(m, m.target);
      const isi = new THREE.DirectionalLight(0xfff3e0, 1.1); isi.position.set(-3, 4, 5); SC.add(isi);
      D.matahari = m;
    }
    // ambil bagian bernama dari glTF ke grup sendiri (untuk digerakkan; titik putar = titik 0 model Sculta)
    const ambil = (nama, induk, posisi) => {
      const x = N[nama]; if (!x) return null;
      if (x.parent) x.parent.remove(x);
      const gp = new THREE.Group(); gp.add(x);
      if (posisi) gp.position.set(...posisi);
      (induk || SC).add(gp); return gp;
    };
    Object.assign(D, { THREE, scene: SC, kameraObj: CAM, renderer: R, N, ambil });
    return D;
  };

  // jalur kamera: [[t, posisi, target, fov], ...] — antar titik dihaluskan, plus goyang tangan kecil
  D.jalur = (j) => { JALUR = (j || []).slice().sort((a, b) => a[0] - b[0]); };
  D.kamera = (t, goyang = 0.012) => {
    if (!CAM || !JALUR.length) return;
    let a = JALUR[0], b = JALUR[0];
    for (let i = 0; i < JALUR.length; i++) if (JALUR[i][0] <= t) { a = JALUR[i]; b = JALUR[i + 1] || JALUR[i]; }
    const u = b === a ? 1 : halus((t - a[0]) / Math.max(0.01, (b[0] - a[0]) * 0.6));
    const p = a[1].map((v, k) => lerp(v, b[1][k], u)), q = a[2].map((v, k) => lerp(v, b[2][k], u));
    CAM.position.set(p[0] + Math.sin(t * 1.3) * goyang, p[1] + Math.sin(t * 1.7 + 1) * goyang, p[2]);
    CAM.lookAt(q[0], q[1], q[2]);
    CAM.fov = lerp(a[3] ?? 45, b[3] ?? 45, u); CAM.updateProjectionMatrix();
  };
  D.guncang = (kuat = 0.02, t = 0) => { if (CAM) CAM.position.x += Math.sin(t * 47) * kuat; };
  D.gambar = (ctx) => { if (!R) return; R.render(SC, CAM); ctx.drawImage(R.domElement, 0, 0, G.W, G.H); };

  const vek = (v) => (v && v.isVector3 ? v.clone() : v && v.isObject3D ? v.getWorldPosition(new T.Vector3()) : new T.Vector3(...v));
  D.layar = (v) => { const q = vek(v).project(CAM); return [(q.x * 0.5 + 0.5) * G.W, (-q.y * 0.5 + 0.5) * G.H]; };

  // posisi stickman: kaki di titik 3D (lantai), tinggi tubuh `tinggi` meter → {x, y, s} untuk Stick.tokoh + ik(benda3D)
  D.posisi = (kaki, tinggi = 1.45, hadap = 1) => {
    const v = vek(kaki), [x, y] = D.layar(v), [, ya] = D.layar(v.clone().add(new T.Vector3(0, tinggi, 0)));
    const s = Math.max(40, (y - ya) / 0.98);
    return { x, y, s, ik: (benda, naik = 0) => { const w = vek(benda); w.y += naik; const [bx, by] = D.layar(w); return [(bx - x) / (s * hadap), (by - y) / s]; } };
  };
  globalThis.Dua5D = D;
})();
