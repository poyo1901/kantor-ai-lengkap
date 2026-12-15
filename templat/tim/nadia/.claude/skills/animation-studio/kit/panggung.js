// kit/panggung.js — MESIN PANGGUNG (konsep "Panggung siap pakai + skenario", keputusan Bos 2026-11-22)
// Nadia TIDAK lagi menulis kode film panjang. Ia menulis skenario.json singkat; mesin ini menggambar panggung dari pustaka
// (kit/pg-*.js + catatan/pustaka-panggung/pg-*.js), menaruh tokoh & benda, menjalankan aksi, dan menggerakkan kamera
// seperti kameramen (Stick.jalurKamera) — satu titik kamera per kalimat, whip saat pindah panggung. Lapisan atas (subtitle
// satu kata, hook, foto asli, grafik, bab) tetap sama dengan video sebelumnya.
//
// Pustaka:  Panggung.daftar('desa', { lebar: 3400, gambar(ctx, cam, t, o) { ... } })   // o = {waktu, cuaca, PAL}
//           Panggung.benda('kotak-tamatebako', (ctx, s, t, warna) => { ... })          // digambar di (0,0), tinggi ± s
(function () {
  const REG = {}, BENDA = {};
  const P = {};
  const St = () => globalThis.Stick;
  const W = () => G.W, H = () => G.H, lebarFmt = () => G.W / G.H > 1.2;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  P.daftar = (nama, def) => { REG[nama] = def; };
  P.benda = (nama, fn) => { BENDA[nama] = fn; };
  P.ada = (nama) => !!REG[nama];
  P.semua = () => Object.keys(REG).sort();
  P.tanah = () => (lebarFmt() ? H() * 0.82 : H() * 0.56);
  P.skala = () => (lebarFmt() ? 400 : 430);

  // ---------- suasana waktu ----------
  P.WAKTU = {
    pagi: { atas: '#8cc3dd', bawah: '#f3e6c8', tanah: '#b9cf8f', tanah2: '#9fbb76', redup: 0, warnaRedup: null, bintang: 0 },
    siang: { atas: '#7fbde0', bawah: '#e8f1e6', tanah: '#b5cf86', tanah2: '#98b86c', redup: 0, warnaRedup: null, bintang: 0 },
    senja: { atas: '#e48f6e', bawah: '#f6d6a2', tanah: '#c8a774', tanah2: '#a98a5c', redup: 0.12, warnaRedup: '#f08a5d', bintang: 0.15 },
    malam: { atas: '#1c2444', bawah: '#3d4a78', tanah: '#4a5a6e', tanah2: '#3a4758', redup: 0.16, warnaRedup: '#16204a', bintang: 1 },
  };
  P.palet = (o) => P.WAKTU[(o && o.waktu) || 'pagi'] || P.WAKTU.pagi;

  // langit + bintang + matahari/bulan (lapisan paling jauh) — dipakai semua panggung
  P.langit = (ctx, cam, o, t = 0, seed = 1) => {
    const S = St(), pal = P.palet(o);
    S.kamera(ctx, cam, 0.03);
    const g = ctx.createLinearGradient(0, -600, 0, P.tanah());
    g.addColorStop(0, pal.atas); g.addColorStop(1, pal.bawah);
    ctx.fillStyle = g; ctx.fillRect(-4000, -3000, 12000, P.tanah() + 4000);
    if (pal.bintang) {
      const r = S.rng(seed * 97 + 3);
      ctx.fillStyle = `rgba(255,248,220,${0.85 * pal.bintang})`;
      for (let i = 0; i < 90; i++) { const x = r() * 5000 - 1200, y = r() * (P.tanah() * 0.7) - 300, k = 1.5 + r() * 2.5;
        const tw = 0.6 + 0.4 * Math.sin(t * (1 + r() * 2) + i); S.circle(ctx, x, y, k * tw); ctx.fill(); }
    }
    const malam = (o && o.waktu) === 'malam';
    S.kamera(ctx, cam, 0.06);
    const bx = (o && o.bendaLangitX) ?? W() * 0.75, by = lebarFmt() ? H() * 0.2 : H() * 0.17;
    if (malam) { S.circle(ctx, bx, by, 70); ctx.fillStyle = '#f6eccb'; ctx.fill(); S.circle(ctx, bx + 22, by - 10, 60); ctx.fillStyle = pal.atas; ctx.globalAlpha = 0.35; ctx.fill(); ctx.globalAlpha = 1; }
    else S.matahari(ctx, bx, by + ((o && o.waktu) === 'senja' ? 120 : 0), 80, t, (o && o.waktu) === 'senja' ? 0.8 : 1);
  };
  // tanah bergelombang selebar panggung (lapisan depan)
  P.tanahDasar = (ctx, lebar, o, warna) => {
    const S = St(), pal = P.palet(o), y = P.tanah();
    ctx.beginPath(); ctx.moveTo(-1500, y);
    for (let x = -1500; x <= lebar + 1500; x += 120) ctx.lineTo(x, y + Math.sin(x * 0.004) * 8);
    ctx.lineTo(lebar + 1500, H() + 2000); ctx.lineTo(-1500, H() + 2000); ctx.closePath();
    S.fillStroke(ctx, warna || pal.tanah, 7);
  };

  // ---------- hewan siap pakai (tokoh bukan manusia) ----------
  const HEWAN = {
    kucing: { tubuh: [0.34, 0.2], kepala: 0.15, telinga: 'runcing', ekor: 'panjang', kaki: 4 },
    tikus: { tubuh: [0.26, 0.14], kepala: 0.11, telinga: 'bulat', ekor: 'tipis', kaki: 4 },
    anjing: { tubuh: [0.38, 0.21], kepala: 0.16, telinga: 'turun', ekor: 'pendek', kaki: 4 },
    kerbau: { tubuh: [0.52, 0.3], kepala: 0.2, telinga: 'tanduk', ekor: 'tipis', kaki: 4 },
    sapi: { tubuh: [0.5, 0.28], kepala: 0.19, telinga: 'tanduk', ekor: 'tipis', kaki: 4 },
    kelinci: { tubuh: [0.26, 0.18], kepala: 0.13, telinga: 'panjang', ekor: 'bulat', kaki: 4 },
    harimau: { tubuh: [0.48, 0.24], kepala: 0.18, telinga: 'bulat', ekor: 'panjang', kaki: 4, loreng: true },
    kuda: { tubuh: [0.5, 0.26], kepala: 0.17, telinga: 'runcing', ekor: 'panjang', kaki: 4, panjangKaki: 1.5 },
    kambing: { tubuh: [0.38, 0.22], kepala: 0.15, telinga: 'tanduk', ekor: 'pendek', kaki: 4 },
    babi: { tubuh: [0.42, 0.26], kepala: 0.17, telinga: 'runcing', ekor: 'pendek', kaki: 4 },
    ayam: { tubuh: [0.22, 0.2], kepala: 0.1, telinga: 'jengger', ekor: 'bulu', kaki: 2 },
    burung: { tubuh: [0.2, 0.15], kepala: 0.09, telinga: 'none', ekor: 'bulu', kaki: 2, sayap: true },
    penyu: { tubuh: [0.44, 0.22], kepala: 0.11, telinga: 'none', ekor: 'pendek', kaki: 4, tempurung: true },
    ikan: { tubuh: [0.4, 0.2], kepala: 0, telinga: 'none', ekor: 'ikan', kaki: 0 },
    ular: { tubuh: [0.6, 0.07], kepala: 0.09, telinga: 'none', ekor: 'none', kaki: 0, ular: true },
    naga: { tubuh: [0.6, 0.22], kepala: 0.18, telinga: 'tanduk', ekor: 'panjang', kaki: 4, sayap: true },
    monyet: { tubuh: [0.26, 0.24], kepala: 0.15, telinga: 'bulat', ekor: 'panjang', kaki: 4 },
    gajah: { tubuh: [0.6, 0.36], kepala: 0.24, telinga: 'gajah', ekor: 'tipis', kaki: 4 },
    rusa: { tubuh: [0.42, 0.22], kepala: 0.14, telinga: 'tanduk', ekor: 'pendek', kaki: 4, panjangKaki: 1.4 },
    laba: { tubuh: [0.22, 0.2], kepala: 0.1, telinga: 'none', ekor: 'none', kaki: 8 },
  };
  P.HEWAN = Object.keys(HEWAN);
  function gambarHewan(ctx, jenis, x, y, s, hadap, warna, t, o) {
    const S = St(), h = HEWAN[jenis] || HEWAN.kucing, k = s / 400;
    const [tw, th] = h.tubuh, sz = 380 * k, bob = o.bob || 0;
    ctx.save(); ctx.translate(x, y + bob); ctx.scale(hadap * sz, sz * (o.pipih || 1));
    const ink = S.INK, lw = 0.025;
    const kakiN = h.kaki, pk = (h.panjangKaki || 1) * 0.12;
    S.ellipse(ctx, 0, 0.005, tw * 0.55, 0.03); ctx.fillStyle = 'rgba(60,30,30,.18)'; ctx.fill();
    if (kakiN >= 2 && !h.ular) {
      const n = Math.min(kakiN, 4), lang = o.jalan ? Math.sin(t * 14) * 0.05 : 0;
      for (let i = 0; i < n; i++) { const px = (n === 2 ? (i - 0.5) * 0.08 : (i / (n - 1) - 0.5) * tw * 0.75), sw = (i % 2 ? 1 : -1) * lang;
        S.line(ctx, px, -pk, px + sw, -0.004, lw * 1.2, ink); }
    }
    const cy = -pk - th / 2;
    if (h.ular) { ctx.beginPath(); for (let i = 0; i <= 20; i++) { const u = i / 20, xx = (u - 0.5) * tw * 1.6, yy = -th + Math.sin(u * 9 + t * 4) * 0.05; i ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy); }
      ctx.lineWidth = th * 0.9; ctx.strokeStyle = ink; ctx.lineCap = 'round'; ctx.stroke(); ctx.lineWidth = th * 0.65; ctx.strokeStyle = warna; ctx.stroke(); }
    else {
      if (h.ekor === 'panjang') { ctx.beginPath(); ctx.moveTo(-tw * 0.48, cy); ctx.quadraticCurveTo(-tw * 0.8, cy - 0.12 + Math.sin(t * 3) * 0.03, -tw * 0.7, cy - 0.22); ctx.lineWidth = lw * 1.3; ctx.strokeStyle = ink; ctx.lineCap = 'round'; ctx.stroke(); }
      if (h.ekor === 'tipis') { ctx.beginPath(); ctx.moveTo(-tw * 0.48, cy); ctx.quadraticCurveTo(-tw * 0.75, cy + 0.02, -tw * 0.82, cy - 0.06 + Math.sin(t * 4) * 0.02); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = ink; ctx.stroke(); }
      if (h.ekor === 'ikan') { ctx.beginPath(); ctx.moveTo(-tw * 0.45, cy); ctx.lineTo(-tw * 0.75, cy - th * 0.45 + Math.sin(t * 6) * 0.02); ctx.lineTo(-tw * 0.75, cy + th * 0.45 + Math.sin(t * 6) * 0.02); ctx.closePath(); S.fillStroke(ctx, warna, lw); }
      if (h.ekor === 'bulu') { ctx.beginPath(); ctx.moveTo(-tw * 0.4, cy); ctx.lineTo(-tw * 0.72, cy - th * 0.6); ctx.lineTo(-tw * 0.62, cy - th * 0.05); ctx.closePath(); S.fillStroke(ctx, warna, lw); }
      if (h.ekor === 'bulat') { S.circle(ctx, -tw * 0.5, cy - 0.02, 0.04); S.fillStroke(ctx, '#f4f1ea', lw); }
      S.ellipse(ctx, 0, cy, tw / 2, th / 2); S.fillStroke(ctx, warna, lw);
      if (h.tempurung) { S.ellipse(ctx, 0, cy - th * 0.12, tw * 0.42, th * 0.45); S.fillStroke(ctx, '#6f8f4e', lw); ctx.beginPath(); ctx.moveTo(-tw * 0.2, cy - th * 0.5); ctx.lineTo(-tw * 0.2, cy + th * 0.1); ctx.moveTo(tw * 0.15, cy - th * 0.5); ctx.lineTo(tw * 0.15, cy + th * 0.1); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = ink; ctx.stroke(); }
      if (h.loreng) { ctx.save(); S.ellipse(ctx, 0, cy, tw / 2, th / 2); ctx.clip(); ctx.strokeStyle = ink; ctx.lineWidth = lw; for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.moveTo(i * 0.06, cy - th / 2); ctx.lineTo(i * 0.06 + 0.03, cy); ctx.stroke(); } ctx.restore(); }
      if (h.sayap) { const kp = Math.sin(t * (o.terbang ? 18 : 3)) * 0.25; ctx.save(); ctx.translate(0, cy - th * 0.2); ctx.rotate(-0.4 + kp); S.ellipse(ctx, -0.02, -0.08, 0.06, 0.14); S.fillStroke(ctx, warna, lw); ctx.restore(); }
    }
    if (h.kepala) {
      const hx = tw * 0.5, hy = cy - th * 0.35 - (h.ular ? 0.0 : 0.02), hr = h.kepala * 0.55 + 0.02;
      if (h.telinga === 'runcing') { for (const d of [-1, 1]) { ctx.beginPath(); ctx.moveTo(hx + d * hr * 0.5, hy - hr * 0.6); ctx.lineTo(hx + d * hr * 0.75, hy - hr * 1.35); ctx.lineTo(hx + d * hr * 0.05, hy - hr * 0.85); ctx.closePath(); S.fillStroke(ctx, warna, lw); } }
      if (h.telinga === 'bulat') { for (const d of [-1, 1]) { S.circle(ctx, hx + d * hr * 0.7, hy - hr * 0.8, hr * 0.42); S.fillStroke(ctx, warna, lw); } }
      if (h.telinga === 'panjang') { for (const d of [-1, 1]) { S.ellipse(ctx, hx + d * hr * 0.35, hy - hr * 1.5, hr * 0.22, hr * 0.75, d * 0.15); S.fillStroke(ctx, warna, lw); } }
      if (h.telinga === 'turun') { for (const d of [-1, 1]) { S.ellipse(ctx, hx + d * hr * 0.85, hy - hr * 0.1, hr * 0.25, hr * 0.55, d * -0.3); S.fillStroke(ctx, '#7a5236', lw); } }
      if (h.telinga === 'tanduk') { for (const d of [-1, 1]) { ctx.beginPath(); ctx.moveTo(hx + d * hr * 0.45, hy - hr * 0.7); ctx.quadraticCurveTo(hx + d * hr * 1.3, hy - hr * 1.1, hx + d * hr * 1.1, hy - hr * 1.6); ctx.lineWidth = lw * 1.4; ctx.strokeStyle = '#efe2c4'; ctx.lineCap = 'round'; ctx.stroke(); } }
      if (h.telinga === 'jengger') { ctx.beginPath(); ctx.arc(hx, hy - hr * 0.95, hr * 0.35, Math.PI, 0); ctx.closePath(); S.fillStroke(ctx, '#d4664a', lw); }
      if (h.telinga === 'gajah') { S.ellipse(ctx, hx - hr * 0.6, hy, hr * 0.7, hr * 0.85); S.fillStroke(ctx, warna, lw); ctx.beginPath(); ctx.moveTo(hx + hr * 0.6, hy + hr * 0.2); ctx.quadraticCurveTo(hx + hr * 1.4, hy + hr * 0.9, hx + hr * 1.1, hy + hr * 1.8 + Math.sin(t * 2) * 0.02); ctx.lineWidth = hr * 0.45; ctx.strokeStyle = ink; ctx.lineCap = 'round'; ctx.stroke(); ctx.lineWidth = hr * 0.3; ctx.strokeStyle = warna; ctx.stroke(); }
      S.circle(ctx, hx, hy, hr); S.fillStroke(ctx, warna, lw);
      const kag = o.kaget, mata = kag ? hr * 0.2 : hr * 0.13;
      S.circle(ctx, hx + hr * 0.38, hy - hr * 0.1, mata); ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = ink; ctx.stroke();
      S.circle(ctx, hx + hr * 0.42, hy - hr * 0.1, mata * 0.5); ctx.fillStyle = ink; ctx.fill();
      if (o.bicara && o.bicara.open > 0.1) { S.ellipse(ctx, hx + hr * 0.62, hy + hr * 0.38, hr * 0.12, hr * 0.12 * (0.4 + o.bicara.open)); ctx.fillStyle = '#5a2a2a'; ctx.fill(); }
      else { ctx.beginPath(); ctx.arc(hx + hr * 0.55, hy + hr * 0.3, hr * 0.18, 0.2, Math.PI - 0.6); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = ink; ctx.stroke(); }
      S.circle(ctx, hx + hr * 0.92, hy + hr * 0.1, hr * 0.1); ctx.fillStyle = '#5a3a3a'; ctx.fill();
    }
    ctx.restore();
  }

  // ---------- benda siap pakai ----------
  const BENDA_BAWAAN = {
    kotak: (c, s, t, w) => { const S = St(); S.benda(c, () => { c.beginPath(); c.roundRect(-s * 0.3, -s * 0.5, s * 0.6, s * 0.5, s * 0.04); }, w || '#c0392b', 7); c.fillStyle = '#e3b04b'; c.fillRect(-s * 0.04, -s * 0.5, s * 0.08, s * 0.5); },
    bola: (c, s, t, w) => { const S = St(); S.circle(c, 0, -s * 0.25, s * 0.25); S.fillStroke(c, w || '#d4664a', 7); },
    bintang: (c, s, t, w) => { const S = St(); c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? s * 0.18 : s * 0.42; c.lineTo(Math.cos(a) * r, -s * 0.45 + Math.sin(a) * r); } c.closePath(); S.fillStroke(c, w || '#f2d06b', 7); },
    hati: (c, s, t, w) => { const S = St(); c.beginPath(); c.moveTo(0, -s * 0.1); c.bezierCurveTo(-s * 0.45, -s * 0.4, -s * 0.25, -s * 0.8, 0, -s * 0.55); c.bezierCurveTo(s * 0.25, -s * 0.8, s * 0.45, -s * 0.4, 0, -s * 0.1); S.fillStroke(c, w || '#e06a7a', 7); },
    batu: (c, s, t, w) => { const S = St(); S.ellipse(c, 0, -s * 0.18, s * 0.38, s * 0.2); S.fillStroke(c, w || '#9a9488', 7); },
    pohon: (c, s, t, w) => { const S = St(); c.fillStyle = '#8a5a3c'; c.fillRect(-s * 0.06, -s * 0.6, s * 0.12, s * 0.6); c.strokeStyle = S.INK; c.lineWidth = 6; c.strokeRect(-s * 0.06, -s * 0.6, s * 0.12, s * 0.6); S.circle(c, 0, -s * 0.85, s * 0.38); S.fillStroke(c, w || '#6f9f5b', 7); },
    bunga: (c, s, t, w) => { const S = St(); S.line(c, 0, 0, 0, -s * 0.5, 6, '#4f7f3f'); for (let i = 0; i < 5; i++) { const a = i * 1.256 + t * 0.3; S.circle(c, Math.cos(a) * s * 0.1, -s * 0.55 + Math.sin(a) * s * 0.1, s * 0.08); S.fillStroke(c, w || '#f2a0b8', 4); } S.circle(c, 0, -s * 0.55, s * 0.06); S.fillStroke(c, '#f2d06b', 4); },
    api: (c, s, t, w) => { const S = St(); for (let i = 0; i < 3; i++) { const f = 1 - i * 0.28, g = Math.sin(t * 10 + i) * 0.05; c.beginPath(); c.moveTo(-s * 0.22 * f, 0); c.quadraticCurveTo(-s * 0.25 * f, -s * 0.5 * f, (g) * s, -s * (0.85 + g) * f); c.quadraticCurveTo(s * 0.25 * f, -s * 0.5 * f, s * 0.22 * f, 0); c.closePath(); S.fillStroke(c, ['#e8603c', '#f2a33c', '#f7dc6f'][i], i ? 0 : 6); } },
    kendi: (c, s, t, w) => { const S = St(); c.beginPath(); c.moveTo(-s * 0.1, -s * 0.62); c.lineTo(s * 0.1, -s * 0.62); c.quadraticCurveTo(s * 0.12, -s * 0.48, s * 0.28, -s * 0.3); c.quadraticCurveTo(s * 0.35, 0, 0, 0); c.quadraticCurveTo(-s * 0.35, 0, -s * 0.28, -s * 0.3); c.quadraticCurveTo(-s * 0.12, -s * 0.48, -s * 0.1, -s * 0.62); S.fillStroke(c, w || '#b5683c', 7); },
    buku: (c, s, t, w) => { const S = St(); S.benda(c, () => { c.beginPath(); c.roundRect(-s * 0.3, -s * 0.36, s * 0.6, s * 0.36, 4); }, w || '#5677b8', 7); },
    koin: (c, s, t, w) => { const S = St(); S.ellipse(c, 0, -s * 0.2, s * 0.2 * Math.abs(Math.cos(t * 3)) + 2, s * 0.2); S.fillStroke(c, w || '#e3b04b', 6); },
    lentera: (c, s, t, w) => { const S = St(); S.line(c, 0, -s * 0.9, 0, -s * 0.7, 5); S.ellipse(c, 0, -s * 0.45, s * 0.2, s * 0.26); S.fillStroke(c, w || '#d4664a', 7); c.globalAlpha = 0.25 + 0.1 * Math.sin(t * 5); S.circle(c, 0, -s * 0.45, s * 0.45); c.fillStyle = '#f7dc6f'; c.fill(); c.globalAlpha = 1; },
    perahu: (c, s, t, w) => { const S = St(); c.beginPath(); c.moveTo(-s * 0.6, -s * 0.2); c.lineTo(s * 0.6, -s * 0.2); c.lineTo(s * 0.4, 0); c.lineTo(-s * 0.4, 0); c.closePath(); S.fillStroke(c, w || '#9a6a45', 7); S.line(c, 0, -s * 0.2, 0, -s * 0.9, 6); c.beginPath(); c.moveTo(0, -s * 0.88); c.lineTo(s * 0.35, -s * 0.3); c.lineTo(0, -s * 0.3); c.closePath(); S.fillStroke(c, '#f4f1ea', 6); },
    surat: (c, s, t, w) => { const S = St(); S.benda(c, () => { c.beginPath(); c.rect(-s * 0.3, -s * 0.4, s * 0.6, s * 0.4); }, w || '#f4f1ea', 6); c.beginPath(); c.moveTo(-s * 0.3, -s * 0.4); c.lineTo(0, -s * 0.18); c.lineTo(s * 0.3, -s * 0.4); c.lineWidth = 5; c.strokeStyle = S.INK; c.stroke(); },
    mahkota: (c, s, t, w) => { const S = St(); c.beginPath(); c.moveTo(-s * 0.3, 0); c.lineTo(-s * 0.3, -s * 0.3); c.lineTo(-s * 0.15, -s * 0.15); c.lineTo(0, -s * 0.38); c.lineTo(s * 0.15, -s * 0.15); c.lineTo(s * 0.3, -s * 0.3); c.lineTo(s * 0.3, 0); c.closePath(); S.fillStroke(c, w || '#e3b04b', 6); },
  };
  P.BENDA = Object.keys(BENDA_BAWAAN);

  // ---------- topi/penutup kepala siap pakai (budaya asal cerita) ----------
  const TOPI = {
    caping: (c, hx, hy, hr, ink) => { c.beginPath(); c.moveTo(hx - hr * 1.6, hy - hr * 0.55); c.lineTo(hx, hy - hr * 1.55); c.lineTo(hx + hr * 1.6, hy - hr * 0.55); c.closePath(); St().fillStroke(c, '#d9b76a', 0.018); },
    mahkota: (c, hx, hy, hr) => { c.beginPath(); c.moveTo(hx - hr * 0.7, hy - hr * 0.75); for (const [dx, dy] of [[-0.7, -1.4], [-0.35, -1.0], [0, -1.55], [0.35, -1.0], [0.7, -1.4], [0.7, -0.75]]) c.lineTo(hx + dx * hr, hy + dy * hr); c.closePath(); St().fillStroke(c, '#e3b04b', 0.016); },
    ikat: (c, hx, hy, hr) => { c.beginPath(); c.ellipse(hx, hy - hr * 0.55, hr * 1.02, hr * 0.28, 0, Math.PI, 0); c.closePath(); St().fillStroke(c, '#d4664a', 0.016); },
    kerudung: (c, hx, hy, hr) => { c.beginPath(); c.arc(hx, hy - hr * 0.05, hr * 1.15, Math.PI * 1.02, Math.PI * 1.98); c.lineTo(hx + hr * 1.2, hy + hr * 0.9); c.lineTo(hx + hr * 0.75, hy + hr * 0.4); c.arc(hx, hy, hr * 0.85, -0.1, Math.PI + 0.1, true); c.lineTo(hx - hr * 1.2, hy + hr * 0.9); c.closePath(); St().fillStroke(c, '#8c5a8f', 0.016); },
    sorban: (c, hx, hy, hr) => { c.beginPath(); c.ellipse(hx, hy - hr * 0.7, hr * 1.05, hr * 0.6, 0, Math.PI, 0); c.closePath(); St().fillStroke(c, '#f4f1ea', 0.016); },
    topiTinggi: (c, hx, hy, hr) => { const S = St(); c.beginPath(); c.rect(hx - hr * 0.6, hy - hr * 1.9, hr * 1.2, hr * 1.1); S.fillStroke(c, '#2a2024', 0.016); c.beginPath(); c.rect(hx - hr * 1.0, hy - hr * 0.85, hr * 2.0, hr * 0.15); S.fillStroke(c, '#2a2024', 0.016); },
    penyihir: (c, hx, hy, hr) => { c.beginPath(); c.moveTo(hx - hr * 1.3, hy - hr * 0.7); c.lineTo(hx + hr * 0.3, hy - hr * 2.4); c.lineTo(hx + hr * 1.3, hy - hr * 0.7); c.closePath(); St().fillStroke(c, '#5677b8', 0.016); },
    sanggul: (c, hx, hy, hr) => { const S = St(); S.circle(c, hx - hr * 0.5, hy - hr * 0.95, hr * 0.45); S.fillStroke(c, '#2a2024', 0.016); },
    kopiah: (c, hx, hy, hr) => { c.beginPath(); c.rect(hx - hr * 0.75, hy - hr * 1.25, hr * 1.5, hr * 0.5); St().fillStroke(c, '#2a2024', 0.016); },
  };
  P.TOPI = Object.keys(TOPI);

  // ---------- aksi siap pakai ----------
  // tiap aksi → parameter Stick.tokoh (manusia) / gambarHewan; `sekali` = efek awal (reaksi) di awal kalimat
  const AKSI = {
    diam: { pose: 'idle', wajah: { mata: 'normal', mulut: 'senyum' } },
    bicara: { pose: 'idle', wajah: { mata: 'normal', mulut: 'datar' } },
    senang: { pose: 'angkat', wajah: { mata: 'senang', mulut: 'nyengir' }, lompat: 0.03 },
    tertawa: { pose: 'pinggang', wajah: { mata: 'senang', mulut: 'gigi' }, lompat: 0.02 },
    sedih: { pose: 'idle', wajah: { mata: 'setengah', mulut: 'sedih' }, condong: 0.08 },
    menangis: { pose: 'idle', wajah: { mata: 'tidur', mulut: 'sedih' }, condong: 0.1, air: true },
    kaget: { pose: 'kaget', wajah: { mata: 'lebar', mulut: 'o', alisNaik: true }, sekali: 'reaksi', guncang: 'ringan' },
    takut: { pose: 'kaget', wajah: { mata: 'lebar', mulut: 'datar' }, getar: true, keringat: true },
    marah: { pose: 'pinggang', wajah: { mata: 'sipit', mulut: 'gigi', alisMiring: true } },
    pikir: { pose: 'pikir', wajah: { mata: 'normal', mulut: 'datar', lirik: [0.5, -0.8] } },
    tunjuk: { pose: 'tunjuk', wajah: { mata: 'normal', mulut: 'o' } },
    licik: { pose: 'pinggang', wajah: { mata: 'malas', mulut: 'licik' } },
    tidur: { pose: 'duduk', wajah: { mata: 'tidur', mulut: 'datar' } },
    duduk: { pose: 'duduk', wajah: { mata: 'normal', mulut: 'senyum' } },
    lompat: { pose: 'angkat', wajah: { mata: 'lebar', mulut: 'nyengir' }, lompat: 0.16 },
    jalan: { pose: 'idle', wajah: { mata: 'normal', mulut: 'senyum' }, jalan: 1 },
    lari: { pose: 'idle', wajah: { mata: 'lebar', mulut: 'o' }, jalan: 2 },
    jatuh: { pose: 'kaget', wajah: { mata: 'pusing', mulut: 'o' }, sekali: 'jatuh', guncang: 'sedang' },
    terbang: { pose: 'angkat', wajah: { mata: 'senang', mulut: 'o' }, terbang: true },
    menang: { pose: 'angkat', wajah: { mata: 'senang', mulut: 'gigi' }, lompat: 0.08 },
    tua: { pose: 'idle', wajah: { mata: 'setengah', mulut: 'datar' }, condong: 0.12 },
  };
  P.AKSI = Object.keys(AKSI);

  // ---------- keadaan film ----------
  let SK = null, DATA = null, VO = null, FOTO = {}, SHOTS = [], JALUR = [], DUR = 0;
  const lines = () => (VO && VO.lines) || [];
  const mulaiBaris = (i) => (i <= 1 ? 0 : (lines()[i - 1] || {}).t ?? 0);   // i: nomor baris 1-based
  const barisPada = (t) => { const L = lines(); let n = 1; for (let i = 0; i < L.length; i++) if (t >= L[i].t - 0.05) n = i + 1; return n; };
  const daftarAdegan = () => (SK && SK.adegan) || [];

  function posisiTokoh(id, a, t) {   // x tokoh di adegan a pada waktu t (aksi "pindah" = berjalan ke x baru selama kalimat itu)
    const ad = daftarAdegan()[a], awal = (ad.tokoh || {})[id];
    if (!awal) return null;
    let x = awal.x, hadap = awal.hadap || 1, berjalan = false;
    for (const b of SK.baris || []) {
      if (b.no < ad.dari || (a + 1 < daftarAdegan().length && b.no >= daftarAdegan()[a + 1].dari)) continue;
      const tuju = b.pindah && b.pindah[id];
      if (tuju == null) continue;
      const t0 = mulaiBaris(b.no), t1 = t0 + Math.min(2.2, Math.max(0.8, ((lines()[b.no - 1] || {}).end || t0 + 2) - t0));
      if (t >= t1) { hadap = tuju > x ? 1 : -1; x = tuju; }
      else if (t > t0) { const u = (t - t0) / (t1 - t0); hadap = tuju > x ? 1 : -1; x = lerp(x, tuju, u * u * (3 - 2 * u)); berjalan = true; break; }
      else break;
    }
    return { x, hadap: awal.hadapTetap ? awal.hadap || 1 : hadap, berjalan };
  }
  function aksiAktif(id, t) {
    let nama = 'diam', mulai = 0;
    for (const b of SK.baris || []) { const t0 = mulaiBaris(b.no); if (t0 > t + 0.01) break; if (b.aksi && b.aksi[id]) { nama = b.aksi[id]; mulai = t0; } else if (b.aksi && !b.tahan) { /* aksi bertahan sampai diganti */ } }
    return { nama: AKSI[nama] ? nama : 'diam', mulai };
  }
  function targetKamera(a, b) {   // titik tujuan kamera untuk baris b di adegan a → {x, y, z}
    const T = P.tanah(), sk = P.skala(), wide = lebarFmt();
    const ad = daftarAdegan()[a], pg = REG[ad.panggung] || REG[P.semua()[0]];
    const jarak = b.jarak || (b.kamera === 'lebar' ? 'lebar' : 'sedang');
    const z = typeof jarak === 'number' ? jarak : { dekat: wide ? 1.75 : 1.95, sedang: wide ? 1.3 : 1.4, lebar: wide ? 1.0 : 1.05 }[jarak] || 1.3;
    let x = null, y = null;
    const t0 = mulaiBaris(b.no) + 0.3;
    if (Array.isArray(b.kamera)) [x, y] = b.kamera;
    else if (b.kamera && (SK.tokoh || {})[b.kamera]) { const pz = posisiTokoh(b.kamera, a, t0); if (pz) { x = pz.x; y = T - sk * (jarak === 'dekat' ? 0.78 : 0.55); } }
    else if (b.kamera && (SK.benda || {})[b.kamera]) { const bd = SK.benda[b.kamera]; x = bd.x; y = T - (bd.tinggi ?? 0) - (bd.skala || 180) * 0.5; }
    else if (b.kamera && pg && pg.titik && pg.titik[b.kamera]) [x, y] = pg.titik[b.kamera];
    if (x == null) {   // lebar: tengah semua tokoh adegan ini
      const xs = Object.keys(ad.tokoh || {}).map((id) => (posisiTokoh(id, a, t0) || {}).x).filter((v) => v != null);
      x = xs.length ? (Math.min(...xs) + Math.max(...xs)) / 2 : (pg ? pg.lebar / 2 : W() / 2);
      y = T - sk * 0.45;
      // uji Tanabata: "lebar" harus memuat SEMUA tokoh adegan (layar 9:16 sempit) → zoom keluar secukupnya
      if (xs.length > 1 && typeof jarak !== 'number') {
        const rentang = Math.max(...xs) - Math.min(...xs) + sk * 0.9;
        return { x, y: T - sk * 0.4, z: clamp((W() * 0.92) / rentang, 0.5, z) };
      }
    }
    if (y == null) y = T - sk * 0.55;
    return { x, y, z };
  }

  P.siapkan = (skenario, data, vo, foto) => {
    SK = skenario || { adegan: [], baris: [] }; DATA = data || { baris: [] }; VO = vo; FOTO = foto || {};
    DUR = (globalThis.SCORE && SCORE.DURATION) || ((lines().slice(-1)[0] || {}).end || 30) + 1;
    const ad = daftarAdegan();
    if (!ad.length) ad.push({ panggung: P.semua()[0], waktu: 'pagi', dari: 1, tokoh: {} });
    ad.forEach((d) => { if (!d.dari) d.dari = 1; });
    ad.sort((x, y) => x.dari - y.dari);
    JALUR = ad.map((d, a) => {
      const akhir = a + 1 < ad.length ? ad[a + 1].dari : 1e9;
      const bs = (SK.baris || []).filter((b) => b.no >= d.dari && b.no < akhir && b.kamera !== undefined);
      const awal = bs.length ? targetKamera(a, bs[0]) : targetKamera(a, { no: d.dari, kamera: 'lebar' });
      const J = [{ t: mulaiBaris(d.dari) - 0.01, ...awal }];
      for (const b of bs) J.push({ t: mulaiBaris(b.no) + 0.35, gerak: b.gerak || 0.6, ...targetKamera(a, b) });
      return J;
    });
    SHOTS = ad.map((d, a) => ({ start: mulaiBaris(d.dari), end: a + 1 < ad.length ? mulaiBaris(ad[a + 1].dari) : DUR + 1,
      tr: a + 1 < ad.length ? (ad[a + 1].transisi || 'whip') : 'cut', a, draw: (ctx, lt, t) => gambarAdegan(ctx, a, t) }));
  };

  function gambarAdegan(ctx, a, t) {
    const S = St(), ad = daftarAdegan()[a], pg = REG[ad.panggung] || REG[P.semua()[0]];
    const o = { waktu: ad.waktu || 'pagi', cuaca: ad.cuaca || 'cerah' };
    let cam = S.jalurKamera(t, JALUR[a], { goyang: (SK.gaya && SK.gaya.goyang) ?? 5 });
    // guncang saat aksi berbenturan (kaget/jatuh)
    const n = barisPada(t), b = (SK.baris || []).find((x) => x.no === n);
    if (b && b.aksi) for (const id in b.aksi) { const ak = AKSI[b.aksi[id]]; if (ak && ak.guncang) { const g = S.guncang(t, mulaiBaris(n) + 0.15, ak.guncang); cam = { ...cam, x: cam.x + g[0], y: cam.y + g[1], r: (cam.r || 0) + (g[2] || 0) }; } }
    if (pg) pg.gambar(ctx, cam, t, o); else { P.langit(ctx, cam, o, t); S.kamera(ctx, cam, 1); P.tanahDasar(ctx, 3000, o); }
    S.kamera(ctx, cam, 1);
    // benda di belakang tokoh, lalu tokoh, lalu benda depan
    gambarBenda(ctx, a, t, false);
    const urut = Object.keys(ad.tokoh || {}).sort((x, y) => ((ad.tokoh[x].z || 0) - (ad.tokoh[y].z || 0)));
    for (const id of urut) gambarTokoh(ctx, id, a, t);
    gambarBenda(ctx, a, t, true);
    const pal = P.palet(o);
    if (pal.redup) { ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = pal.redup; ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = pal.warnaRedup; ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height); ctx.restore(); }
    if (o.cuaca === 'hujan') { ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.strokeStyle = 'rgba(220,230,255,.45)'; ctx.lineWidth = 2; const r = S.rng(7); for (let i = 0; i < 120; i++) { const x = (r() * ctx.canvas.width + t * 300) % ctx.canvas.width, y = (r() * ctx.canvas.height + t * 1400 * (0.7 + r() * 0.6)) % ctx.canvas.height; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 8, y + 28); ctx.stroke(); } ctx.restore(); }
  }

  function gambarTokoh(ctx, id, a, t) {
    const S = St(), def = (SK.tokoh || {})[id] || {}, pz = posisiTokoh(id, a, t);
    if (!pz) return;
    const ak = aksiAktif(id, t), A = AKSI[ak.nama] || AKSI.diam, lt = t - ak.mulai;
    const T = P.tanah() - (def.tinggi || 0), s = (def.skala || 1) * P.skala();
    const bicara = S.mulut(VO, t, id), jalan = pz.berjalan || A.jalan;
    let pantul = 0, pipih = 1, x = pz.x;
    if (A.lompat) pantul = -Math.abs(Math.sin(lt * (A.lompat > 0.1 ? 4 : 7))) * A.lompat;
    if (A.terbang) pantul = -0.35 - Math.sin(t * 2) * 0.03;
    if (A.sekali === 'reaksi') { const r = S.reaksi(lt, 0); pantul += r.pantul; pipih = r.pipih; }
    if (A.sekali === 'jatuh' && lt < 0.4) pipih = 0.8 + lt * 0.5;
    if (A.getar) x += Math.sin(t * 60) * 3;
    if (HEWAN[def.jenis]) {
      gambarHewan(ctx, def.jenis, x, T, s * (def.ukuran || 1), pz.hadap, def.warna || '#c9a27a', t,
        { bob: pantul * s, pipih, jalan, kaget: ak.nama === 'kaget' || ak.nama === 'takut', bicara: bicara.talking ? bicara : null, terbang: A.terbang });
      return;
    }
    const kakiJalan = jalan ? S.jalan(t * (jalan === 2 ? 1.6 : 1)) : null, lenganJalan = jalan ? S.ayun(t * (jalan === 2 ? 1.6 : 1)) : null;
    const wajah = { ...(A.wajah || {}), kedip: (Math.sin(t * 1.7 + id.length) > 0.97) ? 1 : 0 };
    if (bicara.talking && wajah.mulut === 'senyum') wajah.mulut = 'datar';
    S.tokoh(ctx, { x, y: T, s, hadap: pz.hadap, warna: def.warna || 'terakota', pose: A.pose, wajah, bicara: bicara.talking ? bicara : undefined,
      kaki: kakiJalan || undefined, lengan: lenganJalan || undefined, pantul, pipih, condong: A.condong || 0,
      aksesori: def.aksesori, aksesoriWarna: def.aksesoriWarna, topi: TOPI[def.topi], kulit: def.kulit, pipiMerah: def.pipiMerah,
      rambut: def.rambut });
    if (A.keringat && S.keringat) S.keringat(ctx, x + s * 0.12 * pz.hadap, T - s * 0.85, s * 0.05, 0.6 + 0.4 * Math.sin(t * 6));
    if (A.air) { ctx.fillStyle = '#8cc3dd'; const yy = T - s * 0.74 + ((lt * 300) % (s * 0.25)); S.circle(ctx, x + s * 0.07 * pz.hadap, yy, s * 0.012); ctx.fill(); }
  }

  function gambarBenda(ctx, a, t, depan) {
    const ad = daftarAdegan()[a];
    for (const [id, bd] of Object.entries(SK.benda || {})) {
      if (bd.adegan != null && bd.adegan !== a) continue;
      if (bd.adegan == null && (bd.panggung && bd.panggung !== ad.panggung)) continue;
      if (!!bd.depan !== depan) continue;
      const tm = bd.muncul ? mulaiBaris(bd.muncul) : -1, th = bd.hilang ? mulaiBaris(bd.hilang) : 1e9;
      if (t < tm || t >= th) continue;
      const u = clamp((t - tm) / 0.35), skala = (bd.skala || 180) * (tm >= 0 ? St().backOut(u) : 1);
      let y = P.tanah() - (bd.tinggi || 0), x = bd.x, rot = 0;
      if (bd.gerak === 'melayang') y += Math.sin(t * 2 + x) * 12;
      if (bd.gerak === 'goyang') rot = Math.sin(t * 3) * 0.08;
      if (bd.gerak === 'berputar') rot = t * 2;
      if (bd.ikut && (SK.tokoh || {})[bd.ikut]) { const pz = posisiTokoh(bd.ikut, a, t); if (pz) { x = pz.x + (bd.dx || 60) * pz.hadap; y = P.tanah() - (bd.tinggi ?? P.skala() * 0.45); } }
      ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
      const fn = BENDA[bd.jenis] || BENDA_BAWAAN[bd.jenis] || BENDA_BAWAAN.kotak;
      try { fn(ctx, skala, t, bd.warna); } catch (e) { /* benda rusak → dilewati */ }
      ctx.restore();
    }
  }

  // ---------- lapisan atas: foto asli, grafik, bab, hook, subtitle ----------
  P.overlay = (ctx, t) => {
    if (!VO) return;
    const S = St(), n = barisPada(t), b = (DATA.baris || [])[n - 1] || {}, t0 = mulaiBaris(n), lt = t - t0;
    const akhir = (lines()[n] || {}).t ?? DUR, dur = Math.max(1, akhir - t0);
    let foto = false;
    if (b.visual === 'bukti' && FOTO[b.foto]) {
      foto = true;
      const wide = lebarFmt();
      S.fotoArsip(ctx, FOTO[b.foto], lt, wide ? { dur, label: b.label, ilustrasi: b.ilustrasi, bahasa: DATA.bahasa }
        : { x: 60, y: 300, w: W() - 120, h: 760, bingkai: true, dur, label: b.label, ilustrasi: b.ilustrasi, bahasa: DATA.bahasa });
    }
    if (b.visual === 'grafik' && b.grafik && b.grafik.isi) {
      const u = clamp(lt / 0.4), wide = lebarFmt(), cy = wide ? H() * 0.22 : H() * 0.3;
      const isi = String(b.grafik.isi), angka = isi.match(/[\d.,]+/);
      ctx.save(); ctx.globalAlpha = u; ctx.translate(W() / 2, cy + (1 - S.easeOut(u)) * 30);
      if (b.grafik.jenis === 'angka' && angka) {
        const ke = parseFloat(angka[0].replace(/\./g, '').replace(',', '.')) || 0, h = S.hitung(lt, 0.1, 0, ke);
        const teks = isi.replace(angka[0], Math.round(h.nilai).toLocaleString('id-ID'));
        S.teks(ctx, teks, 0, 0, wide ? 110 : 120, '#f2c14e', S.INK, 16);
      } else {
        ctx.font = `800 ${wide ? 64 : 70}px ${G.fonts?.display || 'sans-serif'}`;
        const w = Math.min(W() - 80, ctx.measureText(isi).width + 80);
        ctx.fillStyle = 'rgba(255,248,230,.95)'; ctx.strokeStyle = S.INK; ctx.lineWidth = 7;
        ctx.beginPath(); ctx.roundRect(-w / 2, -60, w, 120, 26); ctx.fill(); ctx.stroke();
        S.teks(ctx, isi, 0, 4, wide ? 56 : 60, S.INK, S.INK, 0);
      }
      ctx.restore();
    }
    if (b.bab && lt < 2.6) { const u = clamp(lt / 0.35) * clamp((2.6 - lt) / 0.35); ctx.save(); ctx.globalAlpha = u;
      ctx.fillStyle = 'rgba(30,24,28,.75)'; ctx.beginPath(); ctx.roundRect(W() / 2 - 300, 70, 600, 86, 20); ctx.fill();
      S.teks(ctx, b.bab, W() / 2, 114, 44, '#f6eccb', S.INK, 0); ctx.restore(); }
    S.hook(ctx, t, DATA.hook || '');
    S.caption(ctx, t, VO, { tekan: (b.tekan || []).flatMap((s) => String(s).split(' ')), foto });
  };

  P.draw = (ctx, t) => { if (SHOTS.length) St().adegan(ctx, t, SHOTS); };
  // film siap pakai: dipanggil dari film.js templat pipeline
  P.film = () => {
    const sumberFoto = {};
    Studio.film({
      async init() {
        VO = await Studio.loadJSON('out/voice.json');
        const sk = await Studio.loadJSON('skenario.json'), data = await Studio.loadJSON('data.json');
        for (const f of (data && data.foto) || []) { try { sumberFoto[f.kunci] = await Studio.loadImage(f.file); } catch (e) { /* foto gagal dimuat → dilewati */ } }
        P.siapkan(sk, data, VO, sumberFoto);
      },
      draw: (ctx, t) => P.draw(ctx, t),
      overlay: (ctx, t) => P.overlay(ctx, t),
    });
  };
  globalThis.Panggung = P;
})();
