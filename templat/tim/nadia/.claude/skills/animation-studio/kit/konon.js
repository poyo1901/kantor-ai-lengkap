// kit/konon.js — PUSTAKA GAYA DONGENG CAT AIR ("konon") untuk Animation Studio.
// Dimuat di index.html SETELAH engine/video/boot.js dan SEBELUM film.js → global `Konon`.
// Gaya = video Konon produksi (2026-11): sapuan cat air tembus pandang yang "dipekatkan" lewat lapisan offscreen,
// tokoh Ch.person berpakaian Nusantara, latar berlapis yang hidup (kabut, riak, daun), kertas + vinyet.
// Tidak mengubah engine/. Semua gambar fungsi murni dari t (tanpa Math.random / Date).
//
// Koordinat DUNIA = kanvas 9:16 (lebar 1080, tinggi 1920). Dunia digambar lebih lebar dari layar
// (x −700..1780) supaya 16:9 (layar 1920 lebar) tidak kosong. Kamera menunjuk TITIK DUNIA (fx, fy, zoom);
// Konon.terapkan() mengubahnya ke kanvas mana pun (9:16 atau 16:9) — data adegan yang sama untuk dua format.
//
// Ringkas pemakaian (lihat kit/KONON.md):
//   Konon.suara(VO)                                   // out/voice.json → mulut & subtitle per tokoh
//   Konon.tokoh(ctx, t, 'kakek-bijak', {x, y, s, hadap, pose:'duduk', ekspresi:'kaget', bicara:'lambung'})
//   Konon.latar('sungai', {waktu:'subuh'})            // → lapisan [{d, draw}] untuk Konon.lukis
//   Konon.properti(ctx, t, 'rakit', x, y, s)
//   Konon.efek(ctx, t, 'simbol-!', x, y, {t0})
//   Konon.kamera({dari:[x,y,z], ke:[x,y,z], getar})  // → cam(s) untuk Shots.film (pakai parallax: true)
//   Konon.panggung(skenario, {VO, pemeran})           // skenario panggung (kontrak §4) → draw(ctx, t)
(function () {
  const U = globalThis.U, G = globalThis.G, Ch = globalThis.Ch, Subs = globalThis.Subs, Shots = globalThis.Shots;
  const { lerp, ease } = U;
  const TAU = Math.PI * 2;
  const cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const tw = (t, a, b) => cl((t - a) / Math.max(1e-6, b - a));
  const hs = (...a) => U.hash(...a);
  const io = (u) => ease.inOutQuad(cl(u));
  const oc = (u) => ease.outCubic(cl(u));
  const bell = (t, a, b) => Math.sin(Math.PI * tw(t, a, b));
  const W = () => G.W, H = () => G.H;
  const WIDE = () => G.W / G.H > 1.2;
  const DUNIA = { x0: -700, x1: 1780, tengah: 540 };

  // =====================================================================================================
  // KUAS CAT AIR (sama dengan film Konon produksi)
  // =====================================================================================================
  const bufs = {};
  function buf(key, ctx) {
    const w = ctx.canvas.width, h = ctx.canvas.height;
    let c = bufs[key];
    if (!c || c.width !== w || c.height !== h) c = bufs[key] = G.makeCanvas(w, h);
    const x = c.getContext('2d');
    x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, w, h);
    x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.filter = 'none';
    return c;
  }
  let depth = 0;
  // cat air menumpuk tembus pandang → gambar sekali di lapisan, salin 2× supaya pekat (tokoh & properti)
  function opaque(ctx, fn, alpha = 1, blits = 2, tint = null) {
    if (alpha <= 0.002) return;
    const c = buf('L' + depth, ctx), x = c.getContext('2d');
    const mt = ctx.getTransform();
    x.setTransform(mt.a, mt.b, mt.c, mt.d, mt.e, mt.f);
    depth++;
    try { fn(x); } finally { depth--; }
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    for (let k = 0; k < blits; k++) x.drawImage(c, 0, 0);
    if (tint && tint[1] > 0.01) { x.globalCompositeOperation = 'source-atop'; x.globalAlpha = cl(tint[1]); x.fillStyle = tint[0]; x.fillRect(0, 0, c.width, c.height); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; }
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha *= alpha; ctx.drawImage(c, 0, 0); ctx.restore();
  }
  function grad(ctx, stops, y0, y1, a = 1) {
    const g = ctx.createLinearGradient(0, y0, 0, y1);
    for (const [o, c] of stops) g.addColorStop(o, c);
    ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = g; ctx.fillRect(-3200, y0, 7600, y1 - y0); ctx.restore();
  }
  function bloom(ctx, x, y, r, col, a) {
    if (a <= 0.002 || r <= 1) return;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, col.replace('A', a)); g.addColorStop(1, col.replace('A', 0));
    ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  function washes(ctx, seed, n, x0, x1, y0, y1, col, a, r0 = 160, r1 = 320) {
    for (let i = 0; i < n; i++) bloom(ctx, x0 + hs(seed, i, 1) * (x1 - x0), y0 + hs(seed, i, 2) * (y1 - y0), r0 + hs(seed, i, 3) * r1, col, a * (0.5 + hs(seed, i, 4)));
  }
  function motes(ctx, t, n, seed, { speed = -14, drift = 30, size = 3, a = 0.5, y0 = 300, y1 = 1500, x0 = DUNIA.x0, x1 = DUNIA.x1, col = '255,244,214' } = {}) {
    const span = y1 - y0, sw = x1 - x0;
    for (let i = 0; i < n; i++) {
      const v = speed * (0.6 + 0.8 * hs(seed, i, 3));
      const yy = y0 + ((((hs(seed, i, 2) * span + t * v) % span) + span) % span);
      const xx = x0 + ((((hs(seed, i, 1) * sw + Math.sin(t * 0.9 + i * 1.7) * drift) % sw) + sw) % sw);
      ctx.fillStyle = `rgba(${col},${a * (0.5 + 0.5 * hs(seed, i, 6))})`;
      ctx.beginPath(); ctx.arc(xx, yy, size * (0.5 + hs(seed, i, 4)), 0, TAU); ctx.fill();
    }
  }
  function shadow(ctx, x, y, r, a) { ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.16); bloom(ctx, 0, 0, r, 'rgba(20,16,24,A)', a); ctx.restore(); }
  function sparkle(ctx, x, y, r, a, col = '255,246,214') {
    if (a <= 0.01) return;
    ctx.save(); ctx.strokeStyle = `rgba(${col},${a})`; ctx.lineCap = 'round';
    ctx.lineWidth = Math.max(2, r * 0.12); ctx.beginPath(); ctx.moveTo(x - r, y); ctx.lineTo(x + r, y); ctx.moveTo(x, y - r); ctx.lineTo(x, y + r); ctx.stroke();
    ctx.lineWidth = Math.max(1.5, r * 0.07); ctx.beginPath(); ctx.moveTo(x - r * 0.5, y - r * 0.5); ctx.lineTo(x + r * 0.5, y + r * 0.5); ctx.moveTo(x + r * 0.5, y - r * 0.5); ctx.lineTo(x - r * 0.5, y + r * 0.5); ctx.stroke();
    ctx.restore();
  }
  function flash(ctx, a, col = '255,248,226') { if (a > 0.01) { ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = `rgba(${col},${a})`; ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height); ctx.restore(); } }
  function ring(ctx, x, y, r, a, col = '255,255,255', lw = 3, sq = 0.3) {
    if (a <= 0.01 || r <= 1) return;
    ctx.save(); ctx.strokeStyle = `rgba(${col},${a})`; ctx.lineWidth = lw;
    ctx.beginPath(); ctx.ellipse(x, y, r, r * sq, 0, 0, TAU); ctx.stroke(); ctx.restore();
  }
  function mist(ctx, t, y0, y1, a, seed, n = 8, r = 260, col = '236,240,238') {
    const sw = DUNIA.x1 - DUNIA.x0 + 800;
    for (let i = 0; i < n; i++) { const x = DUNIA.x0 - 400 + (((hs(seed, i) * sw + t * (14 + i * 4)) % sw) + sw) % sw; bloom(ctx, x, y0 + hs(seed, i, 2) * (y1 - y0), r, `rgba(${col},A)`, a); }
  }
  const KUAS = { opaque, grad, bloom, washes, motes, shadow, sparkle, flash, ring, mist };

  // =====================================================================================================
  // PALET WAKTU (subuh, siang, senja, malam) — dipakai semua latar
  // =====================================================================================================
  const GOLD = '#E0B848', INK = '#2A2430', WOOD = '#5A4232', WOOD2 = '#8A6444', ROOF = '#4E3E34';
  const WAKTU = {
    subuh: { sky: [[0, '#9AB0C2'], [0.6, '#D6DCDA'], [1, '#F2E2CA']], air: [[0, '#C2D2D0'], [0.18, '#86AEAA'], [1, '#2C585C']], jauh: '#9AAAA8', hutan: '#7C968E', tanah: '#7E8C62', kabut: 0.4, kabutCol: '236,240,238', sun: { x: 820, y: 640, col: '255,232,200' }, motes: '240,250,255', tint: null },
    siang: { sky: [[0, '#AEC0BC'], [1, '#E4E6DC']], air: [[0, '#AAC6BA'], [0.22, '#5C9484'], [1, '#1C4842']], jauh: '#92A8A0', hutan: '#6A8676', tanah: '#7A8A5A', kabut: 0.28, kabutCol: '236,240,238', sun: null, motes: '255,250,230', tint: null },
    senja: { sky: [[0, '#5E6290'], [0.45, '#C48A84'], [0.8, '#EAB07A'], [1, '#F4CC8C']], air: [[0, '#E6B488'], [0.2, '#8C7484'], [1, '#2A2E48']], jauh: '#8A7484', hutan: '#5A5266', tanah: '#6E5E4E', kabut: 0.22, kabutCol: '250,214,180', sun: { x: 260, y: 650, col: '255,190,120' }, motes: '255,220,170', tint: ['#C86A3A', 0.08] },
    malam: { sky: [[0, '#0E1628'], [0.55, '#22324A'], [1, '#3E4E66']], air: [[0, '#3A4A62'], [0.2, '#22324A'], [1, '#0C1424']], jauh: '#2C3A4E', hutan: '#1E2836', tanah: '#2E343C', kabut: 0.14, kabutCol: '150,170,200', sun: null, moon: { x: 800, y: 380 }, motes: '255,236,170', tint: ['#2A2450', 0.28] },
  };
  const waktuOf = (o) => WAKTU[(o && o.waktu) || 'siang'] || WAKTU.siang;

  // =====================================================================================================
  // PROPERTI (gaya yang sama dengan film Konon): rakit, perahu, obor, pelita, singgasana, sumur, pohon-besar,
  // rumah (rumah panggung), istana (rumah bubungan tinggi), kelapa, pagar
  // =====================================================================================================
  const bob = (t, s = 1, k = 0) => Math.sin(t * 1.3 + k) * 4 * s;
  function rakit(ctx, t, x, y, s = 1) {
    const b = bob(t, s);
    ctx.save(); ctx.translate(x, y + b); ctx.scale(s, s);
    ctx.save(); ctx.scale(1, 0.22); bloom(ctx, 0, 140, 380, 'rgba(10,40,40,A)', 0.35); ctx.restore();
    for (let k = 0; k < 7; k++) {
      const yy = -46 + k * 13, w = 600 - k * 6;
      G.rrect(ctx, -w / 2, yy, w, 18, 9, { fill: k % 2 ? '#BCA266' : '#CDB476', lw: 2.5, seed: 8950 + k });
      G.ellipse(ctx, w / 2 - 4, yy + 9, 6, 9, { fill: '#E8D6A0', lw: 1.5, seed: 8960 + k });
    }
    for (const lx of [-220, 0, 220]) G.line(ctx, [[lx, -48], [lx + 6, 46]], { color: '#5A4428', lw: 6, seed: 8970 + lx });
    ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(-310, 50); ctx.quadraticCurveTo(0, 62 + Math.sin(t * 2) * 4, 310, 50); ctx.stroke();
    ctx.restore();
    return b;
  }
  // jukung Banjar: perahu kayu ramping, haluan & buritan naik, ada dayung
  function perahu(ctx, t, x, y, s = 1, o = {}) {
    const b = bob(t, s, 0.7), rk = Math.sin(t * 1.1) * 0.02;
    ctx.save(); ctx.translate(x, y + b); ctx.scale(s * (o.hadap || 1), s); ctx.rotate(rk);
    ctx.save(); ctx.scale(1, 0.2); bloom(ctx, 0, 170, 420, 'rgba(10,40,40,A)', 0.35); ctx.restore();
    G.poly(ctx, [[-360, -70], [-300, -20], [-200, 18], [200, 18], [300, -20], [372, -84], [330, -40], [-330, -36]], { fill: '#6E4A30', lw: 3.5, seed: 9101, step: 16, hatch: { color: 'rgba(30,16,8,0.2)', gap: 10 } });
    G.line(ctx, [[-320, -38], [320, -40]], { color: '#A07850', lw: 6, seed: 9102 });
    G.line(ctx, [[-250, -12], [250, -12]], { color: 'rgba(40,24,12,0.5)', lw: 3, seed: 9103 });
    for (const px of [-120, 60]) G.line(ctx, [[px, -40], [px + 4, 14]], { color: '#4A3020', lw: 5, seed: 9104 + px });
    if (o.dayung !== false) { const a = Math.sin(t * 2.2) * 0.25; ctx.save(); ctx.translate(230, -40); ctx.rotate(0.9 + a); G.line(ctx, [[0, 0], [0, 200]], { color: '#7A5634', lw: 7, seed: 9110 }); G.ellipse(ctx, 0, 220, 16, 40, { fill: '#8A6444', lw: 3, seed: 9111 }); ctx.restore(); }
    ctx.strokeStyle = 'rgba(255,255,255,0.5)'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(-330, 22); ctx.quadraticCurveTo(0, 36 + Math.sin(t * 2) * 4, 330, 22); ctx.stroke();
    ctx.restore();
    return b;
  }
  function api(ctx, t, x, y, s, seed, a = 1) {
    const fl = 1 + 0.14 * Math.sin(t * 13 + seed) + 0.08 * Math.sin(t * 21 + seed * 2);
    bloom(ctx, x, y - 20 * s, 220 * s, 'rgba(255,170,80,A)', 0.42 * a);
    bloom(ctx, x, y - 20 * s, 90 * s, 'rgba(255,230,160,A)', 0.6 * a);
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s * fl);
    const sw = Math.sin(t * 7 + seed) * 5;
    G.poly(ctx, [[-22, 0], [-16, -40], [sw, -86], [16, -40], [22, 0], [0, 10]], { fill: '#F2903A', lw: 0, seed: seed + 1, step: 8 });
    G.poly(ctx, [[-11, 0], [-7, -28], [sw * 0.6, -56], [8, -28], [11, 0]], { fill: '#FFE08A', lw: 0, seed: seed + 2, step: 6 });
    ctx.restore();
  }
  function obor(ctx, t, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    G.line(ctx, [[0, 0], [4, -300]], { color: '#5A3E26', lw: 14, seed: 9201 });
    G.rrect(ctx, -22, -338, 48, 46, 10, { fill: '#7A5A3A', lw: 3, seed: 9202, hatch: { color: 'rgba(0,0,0,0.25)', gap: 7 } });
    ctx.restore();
    api(ctx, t, x + 2 * s, y - 336 * s, 1.1 * s, 9203 + Math.round(x), o.nyala ?? 1);
  }
  function pelita(ctx, t, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    G.ellipse(ctx, 0, -14, 46, 18, { fill: '#8A5A34', lw: 3, seed: 9301 });
    G.poly(ctx, [[-46, -16], [46, -16], [60, -30], [-24, -26]], { fill: '#A06A3E', lw: 3, seed: 9302, step: 10 });
    G.rrect(ctx, -10, -8, 20, 22, 4, { fill: '#6A4A2E', lw: 2, seed: 9303 });
    ctx.restore();
    api(ctx, t, x + 44 * s, y - 30 * s, 0.42 * s, 9304 + Math.round(x), o.nyala ?? 1);
  }
  function singgasana(ctx, t, x, y, s = 1) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    bloom(ctx, 0, -300, 360, 'rgba(255,214,140,A)', 0.25);
    G.rrect(ctx, -240, -20, 480, 40, 8, { fill: '#7A2E2A', lw: 3, seed: 9401, hatch: { color: 'rgba(0,0,0,0.2)', gap: 10 } }); // undakan
    G.rrect(ctx, -200, -60, 400, 44, 8, { fill: '#9A3A32', lw: 3, seed: 9402 });
    G.poly(ctx, [[-160, -60], [-170, -520], [-110, -600], [0, -640], [110, -600], [170, -520], [160, -60]], { fill: '#C89A3A', lw: 4, seed: 9403, step: 16, hatch: { color: 'rgba(120,70,10,0.25)', gap: 9 } });
    G.poly(ctx, [[-120, -200], [-124, -500], [0, -560], [124, -500], [120, -200]], { fill: '#8A2A34', lw: 3, seed: 9404, step: 14 });
    for (let k = 0; k < 5; k++) G.ellipse(ctx, -80 + k * 40, -530 + Math.abs(k - 2) * 12, 9, 9, { fill: '#F2D27A', lw: 2, seed: 9405 + k });
    G.rrect(ctx, -190, -230, 380, 50, 12, { fill: '#B5862E', lw: 3, seed: 9410 }); // dudukan
    for (const sd of [-1, 1]) { G.rrect(ctx, sd * 170 - 22, -330, 44, 280, 10, { fill: '#B08030', lw: 3, seed: 9411 + sd }); G.ellipse(ctx, sd * 170, -340, 30, 22, { fill: '#E0B848', lw: 3, seed: 9413 + sd }); }
    ctx.restore();
  }
  function sumur(ctx, t, x, y, s = 1) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    shadow(ctx, 0, 6, 260, 0.35);
    G.rrect(ctx, -170, -150, 340, 150, 14, { fill: '#9A948A', lw: 3.5, seed: 9501, hatch: { color: 'rgba(40,40,40,0.18)', gap: 11 } });
    for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) G.rrect(ctx, -166 + k * 85 + (r % 2) * 40, -146 + r * 50, 80, 44, 8, { fill: r % 2 ? '#A8A296' : '#B4AEA2', lw: 2, seed: 9502 + r * 4 + k, alpha: 0.6 });
    G.ellipse(ctx, 0, -150, 172, 34, { fill: '#5E5A54', lw: 3.5, seed: 9520 });
    G.ellipse(ctx, 0, -146, 140, 22, { fill: '#1E2A30', lw: 0, seed: 9521 });
    for (const sd of [-1, 1]) G.line(ctx, [[sd * 150, -150], [sd * 140, -420]], { color: WOOD, lw: 14, seed: 9522 + sd });
    G.line(ctx, [[-170, -420], [170, -420]], { color: WOOD, lw: 14, seed: 9525 });
    G.poly(ctx, [[-210, -410], [0, -520], [210, -410]], { fill: ROOF, lw: 3, seed: 9526, step: 12, hatch: { color: 'rgba(0,0,0,0.2)', gap: 9 } });
    const sw = Math.sin(t * 1.4) * 6;
    G.line(ctx, [[0, -420], [sw, -250]], { color: '#C8B48A', lw: 3, seed: 9527 });
    G.rrect(ctx, sw - 30, -250, 60, 56, 8, { fill: '#7A5634', lw: 3, seed: 9528 });
    ctx.restore();
  }
  // beringin: batang besar, akar gantung bergoyang, tajuk berlapis
  function pohonBesar(ctx, t, x, y, s = 1, o = {}) {
    const daun = o.daun || '#5E7E5A', daun2 = G.tint ? G.tint(daun, 0.18) : '#7E9A72';
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    shadow(ctx, 0, 8, 520, 0.4);
    G.poly(ctx, [[-120, 0], [-90, -260], [-70, -520], [-150, -700], [-40, -620], [0, -760], [40, -620], [150, -700], [70, -520], [90, -260], [130, 0], [40, -30], [0, 10], [-50, -30]], { fill: '#5A4636', lw: 4, seed: 9601, step: 18, hatch: { color: 'rgba(20,10,0,0.25)', gap: 10, angle: 1.4 } });
    for (let k = 0; k < 4; k++) G.line(ctx, [[-60 + k * 40, -40], [-50 + k * 36, -400]], { color: 'rgba(30,20,10,0.35)', lw: 4, seed: 9602 + k });
    for (let i = 0; i < 9; i++) {
      const cx = -480 + i * 120 + (hs(9610, i) - 0.5) * 60, cy = -800 - Math.sin((i / 8) * Math.PI) * 220 + hs(9611, i) * 60, r = 170 + hs(9612, i) * 90;
      const sw = Math.sin(t * 0.8 + i) * 6;
      G.ellipse(ctx, cx + sw, cy, r, r * 0.72, { fill: i % 2 ? daun : daun2, lw: 3, seed: 9620 + i, hatch: { color: 'rgba(20,40,20,0.15)', gap: 12 } });
    }
    for (let i = 0; i < 12; i++) { // akar gantung
      const ax = -420 + i * 76, top = -700 + Math.abs(i - 6) * 26, len = 300 + hs(9640, i) * 260, sw = Math.sin(t * 1.1 + i * 0.7) * 10;
      G.line(ctx, [[ax, top], [ax + sw * 0.5, top + len * 0.5], [ax + sw, top + len]], { color: 'rgba(80,64,44,0.8)', lw: 3, seed: 9650 + i });
    }
    ctx.restore();
  }
  function kelapa(ctx, t, x, y, s = 1, seed = 9700) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const lean = (hs(seed) - 0.5) * 120;
    G.line(ctx, [[0, 0], [lean * 0.4, -300], [lean, -620]], { color: '#7A6448', lw: 22, seed });
    for (let k = 0; k < 7; k++) {
      const a = -Math.PI / 2 + (k - 3) * 0.48 + Math.sin(t * 1.2 + k) * 0.05, L = 260;
      const ex = lean + Math.cos(a) * L, ey = -620 + Math.sin(a) * L * 0.6 + 80;
      G.line(ctx, [[lean, -620], [lean + Math.cos(a) * L * 0.5, -660 + Math.sin(a) * L * 0.3], [ex, ey]], { color: '#5E7A4A', lw: 16, seed: seed + k });
    }
    for (let k = 0; k < 3; k++) G.ellipse(ctx, lean - 16 + k * 16, -600, 16, 16, { fill: '#7A6A3A', lw: 2, seed: seed + 20 + k });
    ctx.restore();
  }
  // rumah panggung Banjar (atap bubungan tinggi); istana = versi besar bersayap & berlis emas
  const LAMPS = [[-360, -190], [-250, -190], [250, -190], [360, -190], [-200, -330], [200, -330]];
  function rumah(ctx, t, x, y, s, seed, o = {}) {
    const pal = !!o.istana, wall = o.wall || WOOD2, lit = o.lit || 0;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const span = pal ? 330 : 230;
    for (let k = 0; k <= 8; k++) G.line(ctx, [[-span + k * span / 4, 6], [-span + k * span / 4, -128]], { color: '#3E2E24', lw: 11, seed: seed + k });
    if (o.air) for (let k = 0; k <= 8; k++) { ctx.strokeStyle = 'rgba(255,255,255,0.4)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(-span + k * span / 4, 6, 14, 4, 0, 0, TAU); ctx.stroke(); }
    G.rrect(ctx, -span - 30, -142, 2 * span + 60, 18, 4, { fill: WOOD, lw: 3, seed: seed + 10 });
    if (pal) for (const sd of [-1, 1]) {
      const ax = sd * 300, wh = 150;
      G.rrect(ctx, ax - 80, -142 - wh, 160, wh, 3, { fill: wall, lw: 3, seed: seed + 12 + sd, hatch: { color: 'rgba(50,30,20,0.18)', gap: 12 } });
      G.poly(ctx, [[ax - 108, -142 - wh + 6], [ax, -142 - wh - 120], [ax + 108, -142 - wh + 6]], { fill: ROOF, lw: 3, seed: seed + 14 + sd, step: 12, hatch: { color: 'rgba(0,0,0,0.2)', gap: 9 } });
      G.line(ctx, [[ax - 108, -142 - wh + 6], [ax, -142 - wh - 120], [ax + 108, -142 - wh + 6]], { color: GOLD, lw: 5, seed: seed + 16 + sd });
    }
    G.rrect(ctx, -200, -352, 400, 210, 3, { fill: wall, lw: 3.5, seed: seed + 20, hatch: { color: 'rgba(50,30,20,0.18)', gap: 12 } });
    const win = lit > 0.01 ? '#F2C878' : '#3A2C24';
    for (const wx of [-130, 130]) { G.rrect(ctx, wx - 34, -300, 68, 86, 4, { fill: win, lw: 3, seed: seed + 22 + wx }); G.line(ctx, [[wx, -300], [wx, -214]], { color: WOOD, lw: 4, seed: seed + 24 + wx }); }
    G.rrect(ctx, -42, -298, 84, 156, 4, { fill: lit > 0.01 ? '#E8B060' : '#4A3426', lw: 3, seed: seed + 26 });
    if (lit > 0.01) { bloom(ctx, -130, -258, 110, 'rgba(255,200,110,A)', 0.5 * lit); bloom(ctx, 130, -258, 110, 'rgba(255,200,110,A)', 0.5 * lit); bloom(ctx, 0, -220, 140, 'rgba(255,200,110,A)', 0.5 * lit); }
    G.line(ctx, [[-span - 30, -190], [-200, -190]], { color: WOOD, lw: 6, seed: seed + 28 });
    G.line(ctx, [[200, -190], [span + 30, -190]], { color: WOOD, lw: 6, seed: seed + 29 });
    for (let k = 0; k < 5; k++) { G.line(ctx, [[-span - 20 + k * 30, -190], [-span - 20 + k * 30, -142]], { color: WOOD, lw: 4, seed: seed + 30 + k }); G.line(ctx, [[210 + k * 30, -190], [210 + k * 30, -142]], { color: WOOD, lw: 4, seed: seed + 36 + k }); }
    G.line(ctx, [[120, -142], [210, 6]], { color: WOOD, lw: 7, seed: seed + 42 }); G.line(ctx, [[170, -142], [260, 6]], { color: WOOD, lw: 7, seed: seed + 43 });
    for (let k = 1; k < 5; k++) G.line(ctx, [[120 + k * 18, -142 + k * 30], [170 + k * 18, -142 + k * 30]], { color: WOOD, lw: 5, seed: seed + 44 + k });
    const top = -352;
    G.poly(ctx, [[-300, top + 34], [-190, top - 110], [190, top - 110], [300, top + 34]], { fill: ROOF, lw: 3.5, seed: seed + 50, step: 14, hatch: { color: 'rgba(0,0,0,0.18)', gap: 10 } });
    G.poly(ctx, [[-150, top - 80], [0, top - 330], [150, top - 80]], { fill: '#3E322A', lw: 3.5, seed: seed + 52, step: 12, hatch: { color: 'rgba(0,0,0,0.2)', gap: 9 } });
    G.poly(ctx, [[-70, top - 90], [0, top - 270], [70, top - 90]], { fill: '#9A7450', lw: 2.5, seed: seed + 54, step: 10 });
    for (let k = 1; k < 4; k++) G.line(ctx, [[-70 + k * 12, top - 90 - k * 30], [70 - k * 12, top - 90 - k * 30]], { color: 'rgba(60,40,24,0.6)', lw: 3, seed: seed + 56 + k });
    G.line(ctx, [[-26, top - 300], [22, top - 360]], { color: pal ? GOLD : '#3E322A', lw: 7, seed: seed + 60 });
    G.line(ctx, [[26, top - 300], [-22, top - 360]], { color: pal ? GOLD : '#3E322A', lw: 7, seed: seed + 61 });
    if (pal) { G.line(ctx, [[-300, top + 34], [-190, top - 110], [190, top - 110], [300, top + 34]], { color: GOLD, lw: 5, seed: seed + 62 }); G.line(ctx, [[-150, top - 80], [0, top - 330], [150, top - 80]], { color: GOLD, lw: 5, seed: seed + 63 }); }
    if (lit > 0.01) for (const [i, [lx, ly]] of LAMPS.entries()) {
      bloom(ctx, lx, ly - 20, 120, 'rgba(255,196,110,A)', 0.55 * lit);
      G.rrect(ctx, lx - 6, ly - 10, 12, 18, 3, { fill: '#6A4A2E', lw: 2, seed: seed + 70 + i });
      G.ellipse(ctx, lx, ly - 22, 7, 13 * (1 + 0.15 * Math.sin(t * 12 + i * 2)), { fill: '#FFD878', lw: 0, seed: seed + 80 + i });
    }
    ctx.restore();
  }
  // umbul-umbul (panji) yang berkibar
  function panji(ctx, t, x, y, s = 1, col = '#E0B040', seed = 9800) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    G.line(ctx, [[0, 0], [0, -520]], { color: '#5A3E26', lw: 9, seed });
    const pts = []; for (let k = 0; k <= 10; k++) { const yy = -510 + k * 34; pts.push([8 + Math.sin(t * 3 - k * 0.6) * 10 * (k / 10) + 60, yy]); }
    const back = []; for (let k = 10; k >= 0; k--) { const yy = -510 + k * 34; back.push([8 + Math.sin(t * 3 - k * 0.6) * 10 * (k / 10), yy]); }
    G.poly(ctx, [...pts, [30 + Math.sin(t * 3 - 6) * 10, -110], ...back], { fill: col, lw: 3, seed: seed + 1, step: 12 });
    ctx.restore();
  }
  const PROPERTI = {
    rakit: (ctx, t, x, y, s, o) => rakit(ctx, t, x, y, s),
    perahu: (ctx, t, x, y, s, o) => perahu(ctx, t, x, y, s, o),
    obor: (ctx, t, x, y, s, o) => obor(ctx, t, x, y, s, o),
    pelita: (ctx, t, x, y, s, o) => pelita(ctx, t, x, y, s, o),
    singgasana: (ctx, t, x, y, s, o) => singgasana(ctx, t, x, y, s),
    sumur: (ctx, t, x, y, s, o) => sumur(ctx, t, x, y, s),
    'pohon-besar': (ctx, t, x, y, s, o) => pohonBesar(ctx, t, x, y, s, o),
    kelapa: (ctx, t, x, y, s, o) => kelapa(ctx, t, x, y, s, (o && o.seed) || 9700),
    rumah: (ctx, t, x, y, s, o) => rumah(ctx, t, x, y, s, (o && o.seed) || 6100, o || {}),
    istana: (ctx, t, x, y, s, o) => rumah(ctx, t, x, y, s, (o && o.seed) || 6200, Object.assign({ istana: true }, o || {})),
    panji: (ctx, t, x, y, s, o) => panji(ctx, t, x, y, s, (o && o.warna) || '#E0B040', (o && o.seed) || 9800),
  };
  // properti digambar dengan lapisan pekat (opaque) supaya sama dengan tokoh; kembalikan ayunan (bob) bila ada
  function properti(ctx, t, id, x, y, s = 1, o = {}) {
    const f = PROPERTI[id];
    if (!f) { console.warn('Konon: properti tidak dikenal', id); return 0; }
    let r = 0;
    if (o.tipis) r = f(ctx, t, x, y, s, o) || 0;
    else opaque(ctx, (c) => { r = f(c, t, x, y, s, o) || 0; }, o.alpha ?? 1, 1, o.tint || null);
    return r;
  }

  // =====================================================================================================
  // LATAR — tiap latar = lapisan [{d, draw(ctx, t), depan?}] (d = kedalaman parallax horizontal: 0 jauh, 1 tanah,
  // >1 latar depan yang digambar SETELAH tokoh). Pilihan umum: {waktu:'subuh'|'siang'|'senja'|'malam', hz (garis
  // cakrawala, bawaan 720), seed}.
  // =====================================================================================================
  function langit(ctx, t, P, hz, seed, o = {}) {
    grad(ctx, P.sky, -2200, hz + 6);
    washes(ctx, seed, 7, DUNIA.x0, DUNIA.x1, -1200, hz, 'rgba(255,255,255,A)', P.moon ? 0.03 : 0.08);
    if (P.moon || o.bintang) {
      for (let i = 0; i < 120; i++) {
        const x = DUNIA.x0 + hs(seed, i, 11) * (DUNIA.x1 - DUNIA.x0), y = -1400 + hs(seed, i, 12) * (hz - 200 + 1400);
        const tw2 = 0.5 + 0.5 * Math.sin(t * (1.5 + 2 * hs(seed, i, 13)) + i);
        ctx.fillStyle = `rgba(255,248,226,${(0.25 + 0.6 * hs(seed, i, 14)) * (0.4 + 0.6 * tw2)})`;
        ctx.beginPath(); ctx.arc(x, y, 1.5 + 2.5 * hs(seed, i, 15), 0, TAU); ctx.fill();
      }
    }
    if (P.moon) { const m = o.bulan || P.moon; bloom(ctx, m.x, m.y, 420, 'rgba(210,220,255,A)', 0.3); G.ellipse(ctx, m.x, m.y, 70, 70, { fill: '#F4EEDA', lw: 0, seed: seed + 3 }); G.ellipse(ctx, m.x - 20, m.y - 12, 14, 12, { fill: 'rgba(200,196,180,0.5)', lw: 0, seed: seed + 4 }); }
    if (P.sun) { const sn = o.matahari || P.sun; bloom(ctx, sn.x, sn.y, 520, `rgba(${sn.col},A)`, 0.45); bloom(ctx, sn.x, sn.y, 90, 'rgba(255,250,236,A)', 0.8); }
    // awan cat air yang hanyut
    for (let i = 0; i < 5; i++) {
      const x = DUNIA.x0 - 300 + ((hs(seed, i, 21) * 2900 + t * (6 + 4 * hs(seed, i, 22))) % 2900), y = -300 + hs(seed, i, 23) * (hz - 500);
      bloom(ctx, x, y, 220, P.moon ? 'rgba(120,140,170,A)' : 'rgba(255,255,255,A)', 0.14);
      bloom(ctx, x + 140, y + 20, 170, P.moon ? 'rgba(120,140,170,A)' : 'rgba(255,255,255,A)', 0.12);
    }
  }
  function tajuk(ctx, hz, seed, col, amp = 34, tall = 70, lift = 26) {
    const pts = [[DUNIA.x0 - 300, hz + 400]];
    for (let k = 0; k <= 80; k++) { const x = DUNIA.x0 - 300 + k * 42; pts.push([x, hz - lift - amp * hs(seed, k) - (k % 9 === 4 ? tall : 0) - (k % 13 === 7 ? tall * 0.7 : 0)]); }
    pts.push([DUNIA.x1 + 400, hz + 400]);
    G.poly(ctx, pts, { fill: col, lw: 0, seed: seed + 1, step: 30 });
  }
  function air(ctx, t, P, hz, seed, o = {}) {
    grad(ctx, P.air, hz, 3600);
    const sn = P.sun && (o.matahari || P.sun), mn = P.moon && (o.bulan || P.moon);
    const pt = sn || mn;
    if (pt) for (let k = 0; k < 7; k++) bloom(ctx, pt.x + Math.sin(t * 1.5 + k) * 14, hz + 40 + k * 70, 90 - k * 8, sn ? `rgba(${sn.col},A)` : 'rgba(220,226,255,A)', 0.35 - k * 0.04);
    ctx.save(); ctx.lineCap = 'round';
    for (let i = 0; i < 110; i++) {
      const d = Math.pow(hs(seed, i, 7), 1.5), y = hz + 8 + d * 2600, len = 18 + d * 260;
      const x = DUNIA.x0 + ((hs(seed, i, 8) * 2900 + t * (6 + d * 30) * (o.arus ?? 1)) % 2900) - 200;
      ctx.strokeStyle = `rgba(255,255,255,${(0.1 + 0.18 * hs(seed, i, 9)) * (mn ? 0.5 : 1)})`; ctx.lineWidth = 1.5 + d * 7;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + len / 2, y - 3 - d * 6, x + len, y); ctx.stroke();
    }
    ctx.restore();
  }
  function rumput(ctx, t, x0, x1, y, seed, col = 'rgba(40,60,30,0.45)', n = 60, h = 40) {
    ctx.save(); ctx.lineCap = 'round'; ctx.strokeStyle = col;
    for (let i = 0; i < n; i++) {
      const x = x0 + hs(seed, i) * (x1 - x0), yy = y + hs(seed, i, 2) * 60, hh = h * (0.5 + hs(seed, i, 3)), sw = Math.sin(t * 1.6 + i) * 4;
      ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, yy); ctx.quadraticCurveTo(x + sw, yy - hh * 0.6, x + sw * 2 + 6, yy - hh); ctx.stroke();
    }
    ctx.restore();
  }
  const L = (d, draw, depan = false) => ({ d, draw, depan });

  const LATAR = {
    // sungai lebar berkabut, hutan tepi seberang, rumah panggung kecil di kejauhan (Konon: Putri Junjung Buih)
    sungai(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 720, seed = o.seed ?? 5000;
      return [
        L(0.15, (c, t) => langit(c, t, P, hz, seed, o)),
        L(0.4, (c, t) => { tajuk(c, hz, seed + 10, P.jauh, 22, 40, 50); mist(c, t, hz - 140, hz, P.kabut * 0.7, seed + 2, 9, 240, P.kabutCol); }),
        L(0.7, (c, t) => {
          tajuk(c, hz, seed, P.hutan);
          if (o.rumah !== false) { opaque(c, (x) => { rumah(x, t, 140, 735 + (hz - 720), 0.16, 5200, { lit: P.moon ? 1 : 0 }); rumah(x, t, 300, 730 + (hz - 720), 0.12, 5220, { lit: P.moon ? 1 : 0 }); rumah(x, t, 1240, 734 + (hz - 720), 0.14, 5240, {}); }, 0.9, 1); }
        }),
        L(1, (c, t) => { air(c, t, P, hz, seed, o); mist(c, t, hz, hz + 500, P.kabut * 0.5, seed + 3, 8, 300, P.kabutCol); }),
        L(1, (c, t) => { motes(c, t, 18, seed + 300, { speed: -10, a: 0.4, y0: 400, y1: 1700, col: P.motes }); if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5); }, true),
      ];
    },
    // hutan tropis: batang jauh berkabut, pohon dekat, jalan setapak, pakis di depan, berkas cahaya
    hutan(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 900, seed = o.seed ?? 5400;
      const pohon = (c, t, n, s0, col, y, sd) => { for (let i = 0; i < n; i++) { const x = DUNIA.x0 + (i + hs(sd, i) * 0.6) * (DUNIA.x1 - DUNIA.x0) / n, w = (40 + 40 * hs(sd, i, 2)) * s0; G.rrect(c, x - w / 2, -1200, w, y + 1200 + 20, w / 3, { fill: col, lw: 0, seed: sd + i }); const r = (240 + 120 * hs(sd, i, 3)) * s0; G.ellipse(c, x + Math.sin(t * 0.6 + i) * 4, y - 900 * s0 - hs(sd, i, 4) * 300, r, r * 0.8, { fill: col, lw: 0, seed: sd + 50 + i }); } };
      return [
        L(0.1, (c, t) => { langit(c, t, P, hz, seed, o); }),
        L(0.35, (c, t) => { c.save(); c.globalAlpha *= 0.6; pohon(c, t, 12, 0.7, P.jauh, hz, seed + 20); c.restore(); mist(c, t, hz - 600, hz, P.kabut, seed + 2, 10, 320, P.kabutCol); }),
        L(0.65, (c, t) => { pohon(c, t, 8, 1, P.hutan, hz + 60, seed + 40); mist(c, t, hz - 300, hz + 80, P.kabut * 0.6, seed + 3, 8, 260, P.kabutCol); }),
        L(1, (c, t) => {
          grad(c, [[0, P.tanah], [1, G.tint(P.tanah, -0.35)]], hz, 3600);
          G.poly(c, [[300, hz], [780, hz], [1300, 3600], [-200, 3600]], { fill: G.tint(P.tanah, 0.25), lw: 0, seed: seed + 60, step: 40 }); // jalan setapak
          rumput(c, t, DUNIA.x0, DUNIA.x1, hz - 10, seed + 61, 'rgba(40,60,30,0.4)', 90, 50);
          if (!P.moon) { c.save(); c.globalCompositeOperation = 'lighter'; for (let k = 0; k < 4; k++) { const x = 100 + k * 330 + Math.sin(t * 0.3 + k) * 20; const g = c.createLinearGradient(x, -400, x + 300, hz + 400); g.addColorStop(0, 'rgba(255,240,200,0.12)'); g.addColorStop(1, 'rgba(255,240,200,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(x, -400); c.lineTo(x + 90, -400); c.lineTo(x + 390, hz + 400); c.lineTo(x + 220, hz + 400); c.fill(); } c.restore(); }
        }),
        L(1.3, (c, t) => { // pakis & daun di depan, tepi kiri-kanan
          for (const [bx, sd] of [[DUNIA.x0 + 520, 1], [DUNIA.x1 - 520, -1], [-180, 1], [1260, -1]]) for (let k = 0; k < 6; k++) {
            const a = -Math.PI / 2 + sd * (0.3 + k * 0.22) + Math.sin(t * 1.1 + k) * 0.04, Lf = 360 - k * 30;
            G.line(c, [[bx, 2000], [bx + Math.cos(a) * Lf * 0.5, 2000 + Math.sin(a) * Lf * 0.6], [bx + Math.cos(a) * Lf, 2000 + Math.sin(a) * Lf]], { color: G.tint(P.hutan, -0.25), lw: 18, seed: seed + 80 + k });
          }
          motes(c, t, 16, seed + 90, { speed: -6, a: 0.45, y0: hz - 600, y1: hz + 600, col: P.motes });
          if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5);
        }, true),
      ];
    },
    // istana Banjar (rumah bubungan tinggi besar) di halaman; {dalam:true} = balairung (ruang singgasana)
    istana(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 1000, seed = o.seed ?? 5800;
      const lit = P.moon || o.waktu === 'senja' ? 1 : 0;
      if (o.dalam) return [
        L(0.6, (c, t) => {
          grad(c, [[0, '#4A3426'], [1, '#6A4A32']], -2200, hz + 200);
          for (let k = 0; k < 16; k++) G.rrect(c, DUNIA.x0 + k * 160, -1200, 150, hz + 1200, 4, { fill: k % 2 ? '#6A4A34' : '#5E4230', lw: 2, seed: seed + k, hatch: { color: 'rgba(0,0,0,0.15)', gap: 14 }, alpha: 0.9 });
          for (let k = 0; k < 6; k++) { const x = -300 + k * 330; G.rrect(c, x - 40, -1200, 80, hz + 1200, 10, { fill: '#7A5634', lw: 3, seed: seed + 30 + k }); G.line(c, [[x - 40, hz - 520], [x + 40, hz - 520]], { color: GOLD, lw: 6, seed: seed + 40 + k }); }
          // tirai kuning (warna kerajaan Banjar)
          for (const sd of [-1, 1]) { const x = 540 + sd * 360; G.poly(c, [[x - 140 * sd, -400], [x + 40 * sd, -400], [x + (60 + Math.sin(t) * 6) * sd, hz - 200], [x - 160 * sd, hz - 160]], { fill: '#D8AE3E', lw: 3, seed: seed + 50 + sd, step: 18, hatch: { color: 'rgba(120,70,0,0.2)', gap: 12, angle: 1.5 } }); }
          for (let k = 0; k < 6; k++) bloom(c, -200 + k * 300, hz - 640, 200, 'rgba(255,200,110,A)', 0.25);
        }),
        L(1, (c, t) => {
          grad(c, [[0, '#7A5A3E'], [1, '#3E2E22']], hz, 3600);
          for (let k = 0; k < 14; k++) G.line(c, [[DUNIA.x0, hz + 40 + k * k * 9], [DUNIA.x1, hz + 40 + k * k * 9]], { color: 'rgba(30,20,10,0.25)', lw: 3, seed: seed + 60 + k });
          G.poly(c, [[300, hz + 10], [780, hz + 10], [1160, 3600], [-80, 3600]], { fill: '#8A2E30', lw: 3, seed: seed + 70, step: 40, hatch: { color: 'rgba(240,200,120,0.18)', gap: 16 } }); // permadani
          if (o.singgasana !== false) opaque(c, (x) => singgasana(x, t, 540, hz + 40, 0.9), 1, 1);
          for (const px of [80, 1000]) opaque(c, (x) => pelita(x, t, px, hz + 30, 1.2), 1, 1);
        }),
        L(1.2, (c, t) => { motes(c, t, 14, seed + 90, { speed: -4, a: 0.35, y0: 200, y1: 1700, col: '255,220,160' }); }, true),
      ];
      return [
        L(0.12, (c, t) => langit(c, t, P, hz, seed, o)),
        L(0.4, (c, t) => { tajuk(c, hz - 120, seed + 10, P.jauh, 30, 60, 40); mist(c, t, hz - 300, hz - 60, P.kabut * 0.6, seed + 2, 8, 260, P.kabutCol); }),
        L(0.8, (c, t) => {
          tajuk(c, hz - 40, seed + 20, P.hutan, 24, 50, 10);
          opaque(c, (x) => { rumah(x, t, 540, hz + 30, 0.95, 6200, { istana: true, lit }); for (const px of [-260, 1340]) rumah(x, t, px, hz + 10, 0.5, 6260 + px, { lit }); }, 1, 1);
        }),
        L(1, (c, t) => {
          grad(c, [[0, P.tanah], [1, G.tint(P.tanah, -0.3)]], hz + 20, 3600);
          G.poly(c, [[380, hz + 30], [700, hz + 30], [980, 3600], [100, 3600]], { fill: '#B8A888', lw: 2, seed: seed + 40, step: 40, alpha: 0.8 }); // jalan batu
          opaque(c, (x) => { panji(x, t, 120, hz + 120, 0.9, '#E0B040', seed + 50); panji(x, t, 960, hz + 120, 0.9, '#3E7A5A', seed + 51); panji(x, t, -300, hz + 140, 0.9, '#A83A2E', seed + 52); panji(x, t, 1380, hz + 140, 0.9, '#E0B040', seed + 53); }, 1, 1);
          rumput(c, t, DUNIA.x0, DUNIA.x1, hz + 30, seed + 55, 'rgba(40,60,30,0.35)', 60, 34);
        }),
        L(1, (c, t) => { motes(c, t, 14, seed + 90, { speed: -6, a: 0.4, y0: 300, y1: 1700, col: P.motes }); if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5); }, true),
      ];
    },
    // desa rumah panggung di tepi sungai, pohon kelapa, asap dapur, titian
    'desa-panggung'(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 760, seed = o.seed ?? 6000;
      const lit = P.moon || o.waktu === 'senja' ? 1 : 0;
      return [
        L(0.12, (c, t) => langit(c, t, P, hz, seed, o)),
        L(0.4, (c, t) => { tajuk(c, hz, seed + 10, P.jauh, 22, 40, 40); mist(c, t, hz - 140, hz, P.kabut * 0.6, seed + 2, 8, 240, P.kabutCol); }),
        L(0.7, (c, t) => {
          grad(c, P.air, hz, hz + 300);
          opaque(c, (x) => { for (const [i, px] of [-380, 0, 420, 860, 1300].entries()) rumah(x, t, px, hz + 120, 0.42, 6300 + i * 30, { air: true, lit }); for (const [i, px] of [-200, 640, 1100].entries()) kelapa(x, t, px, hz + 140, 0.55, 6500 + i * 10); }, 1, 1);
          for (const px of [-380, 420, 1300]) for (let k = 0; k < 5; k++) { const u = ((t * 0.12 + k / 5) % 1); bloom(c, px + 60 + Math.sin(u * 6 + k) * 30 + u * 60, hz - 60 - u * 400, 50 + u * 80, 'rgba(230,230,228,A)', 0.25 * (1 - u)); }
        }),
        L(1, (c, t) => {
          air(c, t, P, hz + 300, seed, o);
          G.poly(c, [[DUNIA.x0 - 300, 3600], [DUNIA.x0 - 300, 1180], [200, 1160], [700, 1190], [1300, 1150], [DUNIA.x1 + 300, 1170], [DUNIA.x1 + 300, 3600]], { fill: P.tanah, lw: 3, seed: seed + 20, step: 40, hatch: { color: 'rgba(40,50,20,0.16)', gap: 12 } });
          grad(c, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(20,16,10,0.35)']], 1160, 3000);
          rumput(c, t, DUNIA.x0, DUNIA.x1, 1150, seed + 21, 'rgba(40,60,30,0.4)', 90, 40);
          G.line(c, [[DUNIA.x0, 1230], [DUNIA.x1, 1240]], { color: 'rgba(90,70,50,0.35)', lw: 30, seed: seed + 22 }); // jalan tanah
        }),
        L(1.25, (c, t) => { opaque(c, (x) => { kelapa(x, t, DUNIA.x0 + 380, 2050, 1.2, 6600); kelapa(x, t, DUNIA.x1 - 380, 2080, 1.2, 6610); }, 1, 1); if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5); }, true),
      ];
    },
    // laut lepas: ombak berlapis yang bergulung, pulau jauh, camar, pantai (o.pantai)
    laut(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 760, seed = o.seed ?? 6700;
      const ombak = (c, t, y, amp, col, sp, sd) => { const pts = [[DUNIA.x0 - 400, 3600]]; for (let k = 0; k <= 70; k++) { const x = DUNIA.x0 - 400 + k * 46; pts.push([x, y + Math.sin(k * 0.55 + t * sp + sd) * amp + Math.sin(k * 1.3 - t * sp * 0.7) * amp * 0.4]); } pts.push([DUNIA.x1 + 400, 3600]); G.poly(c, pts, { fill: col, lw: 0, seed: sd, step: 30 }); const crest = pts.slice(1, -1); G.line(c, crest, { color: 'rgba(255,255,255,0.45)', lw: 4, seed: sd + 1 }); };
      return [
        L(0.1, (c, t) => langit(c, t, P, hz, seed, o)),
        L(0.3, (c, t) => { G.poly(c, [[1000, hz + 4], [1120, hz - 60], [1260, hz - 90], [1400, hz - 40], [1500, hz + 4]], { fill: P.jauh, lw: 0, seed: seed + 5, step: 20 }); G.poly(c, [[-500, hz + 4], [-380, hz - 40], [-220, hz + 4]], { fill: P.jauh, lw: 0, seed: seed + 6, step: 20 });
          for (let i = 0; i < 4; i++) { const u = ((t * 0.04 + i * 0.27) % 1), x = lerp(DUNIA.x0, DUNIA.x1, u), y = 300 + i * 80 + Math.sin(t * 2 + i) * 10, f = Math.sin(t * 7 + i * 2) * 12; G.line(c, [[x - 30, y + f], [x, y], [x + 30, y + f]], { color: 'rgba(40,40,50,0.6)', lw: 4, seed: seed + 10 + i }); } }),
        L(1, (c, t) => {
          air(c, t, P, hz, seed, Object.assign({ arus: 2 }, o));
          for (let r = 0; r < 5; r++) { const y = hz + 120 + r * r * 90; ombak(c, t, y, 10 + r * 9, G.tint(P.air[Math.min(2, P.air.length - 1)][1], 0.08 * (2 - r)), 0.8 + r * 0.2, seed + 20 + r * 3); }
          if (o.pantai) { G.poly(c, [[DUNIA.x0 - 300, 3600], [DUNIA.x0 - 300, 1500], [400, 1440], [1000, 1480], [DUNIA.x1 + 300, 1420], [DUNIA.x1 + 300, 3600]], { fill: '#D8C49A', lw: 3, seed: seed + 40, step: 40, hatch: { color: 'rgba(120,90,40,0.15)', gap: 12 } }); const u = 0.5 + 0.5 * Math.sin(t * 0.9); G.line(c, [[DUNIA.x0, 1450 + u * 30], [DUNIA.x1, 1440 + u * 30]], { color: 'rgba(255,255,255,0.7)', lw: 8, seed: seed + 41 }); }
        }),
        L(1, (c, t) => { mist(c, t, hz - 40, hz + 200, P.kabut * 0.5, seed + 3, 7, 300, P.kabutCol); if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5); }, true),
      ];
    },
    // pegunungan berlapis berkabut, lembah, bukit berumput di depan
    gunung(o = {}) {
      const P = waktuOf(o), hz = o.hz ?? 1100, seed = o.seed ?? 6900;
      const range = (c, y, amp, col, sd, n = 9) => { const pts = [[DUNIA.x0 - 400, 3600]]; for (let k = 0; k <= n * 4; k++) { const x = DUNIA.x0 - 400 + k * (DUNIA.x1 - DUNIA.x0 + 800) / (n * 4); const pk = Math.abs(Math.sin(k * Math.PI / 4 + sd)); pts.push([x, y - amp * pk - amp * 0.3 * hs(sd, k)]); } pts.push([DUNIA.x1 + 400, 3600]); G.poly(c, pts, { fill: col, lw: 0, seed: sd, step: 30 }); };
      return [
        L(0.08, (c, t) => langit(c, t, P, hz - 400, seed, o)),
        L(0.2, (c, t) => { range(c, hz - 380, 520, G.tint(P.jauh, 0.15), seed + 1, 3); G.poly(c, [[440, hz - 860], [520, hz - 900], [600, hz - 860], [560, hz - 820], [480, hz - 820]], { fill: 'rgba(255,255,255,0.6)', lw: 0, seed: seed + 2, step: 10 }); mist(c, t, hz - 500, hz - 200, P.kabut, seed + 3, 10, 320, P.kabutCol); }),
        L(0.45, (c, t) => { range(c, hz - 160, 300, P.jauh, seed + 4, 5); mist(c, t, hz - 260, hz, P.kabut * 0.8, seed + 5, 9, 280, P.kabutCol); }),
        L(0.75, (c, t) => { range(c, hz + 40, 200, P.hutan, seed + 6, 7); }),
        L(1, (c, t) => {
          G.poly(c, [[DUNIA.x0 - 300, 3600], [DUNIA.x0 - 300, hz + 260], [200, hz + 200], [700, hz + 240], [1300, hz + 180], [DUNIA.x1 + 300, hz + 220], [DUNIA.x1 + 300, 3600]], { fill: P.tanah, lw: 3, seed: seed + 7, step: 40, hatch: { color: 'rgba(40,50,20,0.16)', gap: 12 } });
          grad(c, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(20,16,10,0.35)']], hz + 200, 3000);
          rumput(c, t, DUNIA.x0, DUNIA.x1, hz + 220, seed + 8, 'rgba(40,60,30,0.45)', 100, 44);
          G.line(c, [[540, hz + 230], [500, hz + 600], [620, hz + 1000], [480, 3600]], { color: 'rgba(170,140,100,0.5)', lw: 60, seed: seed + 9 });
        }),
        L(1, (c, t) => { motes(c, t, 12, seed + 90, { speed: -8, a: 0.35, y0: 300, y1: 1700, col: P.motes }); if (P.tint) grad(c, [[0, P.tint[0]], [1, P.tint[0]]], -2200, 3600, P.tint[1] * 0.5); }, true),
      ];
    },
    // langit malam berbintang & bulan, siluet pepohonan & atap, kunang-kunang
    'langit-malam'(o = {}) {
      const P = WAKTU.malam, hz = o.hz ?? 1250, seed = o.seed ?? 7100;
      return [
        L(0.05, (c, t) => { langit(c, t, P, hz, seed, Object.assign({ bintang: true, bulan: o.bulan || { x: 700, y: 520 } }, o)); for (let k = 0; k < 3; k++) { const u = ((t * 0.05 + k * 0.4) % 1); if (u < 0.04) { const x = DUNIA.x0 + hs(seed, k, 40) * 2400, y = -200 + k * 200; c.strokeStyle = `rgba(255,250,230,${0.8 * (1 - u / 0.04)})`; c.lineWidth = 3; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 160, y + 60); c.stroke(); } } }),
        L(0.5, (c, t) => { tajuk(c, hz, seed + 10, '#1A2232', 50, 120, 40); mist(c, t, hz - 200, hz, 0.12, seed + 2, 7, 260, '150,170,200'); }),
        L(1, (c, t) => {
          G.poly(c, [[DUNIA.x0 - 300, 3600], [DUNIA.x0 - 300, hz + 80], [400, hz + 60], [1000, hz + 90], [DUNIA.x1 + 300, hz + 70], [DUNIA.x1 + 300, 3600]], { fill: '#141A26', lw: 0, seed: seed + 20, step: 40 });
          opaque(c, (x) => { rumah(x, t, -200, hz + 90, 0.38, 7200, { lit: 1 }); rumah(x, t, 1280, hz + 80, 0.32, 7230, { lit: 1 }); }, 0.9, 1, ['#141A30', 0.55]);
          motes(c, t, 26, seed + 30, { speed: -4, drift: 50, size: 4, a: 0.8, y0: hz - 400, y1: hz + 500, col: '255,236,150' });
        }),
      ];
    },
    // gua batu: dinding gelap berlapis, stalaktit, tetesan air, genangan berkilau; cahaya dari mulut gua / obor
    gua(o = {}) {
      const hz = o.hz ?? 1150, seed = o.seed ?? 7400, mulut = o.mulut ?? { x: 540, y: 520 };
      const batu = (c, sd, col, side, inset) => {
        const pts = []; const x0 = side < 0 ? DUNIA.x0 - 400 : DUNIA.x1 + 400;
        pts.push([x0, -2200]);
        for (let k = 0; k <= 16; k++) { const y = -800 + k * 220; const base = side < 0 ? 60 + inset : 1020 - inset; pts.push([base + side * (-120 + 160 * hs(sd, k)) + side * Math.sin(k * 0.8) * 80, y]); }
        pts.push([x0, 3600]);
        G.poly(c, pts, { fill: col, lw: 3, seed: sd, step: 30, hatch: { color: 'rgba(0,0,0,0.25)', gap: 12 } });
      };
      return [
        L(0.3, (c, t) => {
          grad(c, [[0, '#1A1A20'], [1, '#2A2A30']], -2200, 3600);
          bloom(c, mulut.x, mulut.y, 700, 'rgba(200,214,220,A)', 0.55); bloom(c, mulut.x, mulut.y, 260, 'rgba(240,246,240,A)', 0.7);
          G.ellipse(c, mulut.x, mulut.y, 260, 360, { fill: 'rgba(190,206,206,0.5)', lw: 0, seed: seed + 1 });
        }),
        L(0.6, (c, t) => { batu(c, seed + 2, '#34323A', -1, -200); batu(c, seed + 3, '#34323A', 1, -200);
          for (let k = 0; k < 14; k++) { const x = DUNIA.x0 + 200 + k * 160, h = 140 + 200 * hs(seed, k, 5); G.poly(c, [[x - 40, -100], [x + 40, -100], [x + 4, -100 + h]], { fill: '#2A282E', lw: 2, seed: seed + 10 + k, step: 10 }); } }),
        L(1, (c, t) => {
          batu(c, seed + 4, '#423E44', -1, 60); batu(c, seed + 5, '#423E44', 1, 60);
          grad(c, [[0, '#3A363A'], [1, '#18161A']], hz, 3600);
          G.ellipse(c, 540, hz + 260, 520, 90, { fill: 'rgba(120,150,160,0.35)', lw: 0, seed: seed + 6 }); // genangan
          for (let k = 0; k < 3; k++) { const u = ((t * 0.6 + k / 3) % 1); ring(c, 400 + k * 140, hz + 260, 20 + 120 * u, 0.5 * (1 - u), '220,236,240', 2, 0.25); }
          for (let k = 0; k < 5; k++) { const u = ((t * 0.5 + hs(seed, k, 7)) % 1), x = 200 + k * 180; c.fillStyle = `rgba(200,226,236,${0.7 * (1 - u)})`; c.beginPath(); c.ellipse(x, lerp(0, hz + 200, u * u), 4, 8, 0, 0, TAU); c.fill(); }
          if (o.obor) for (const [i, p] of o.obor.entries()) opaque(c, (x) => obor(x, t, p[0], p[1], p[2] || 0.8), 1, 1);
        }),
        L(1.2, (c, t) => { motes(c, t, 10, seed + 90, { speed: -3, a: 0.3, y0: 200, y1: 1600, col: '220,230,240' }); grad(c, [[0, 'rgba(10,10,14,0.0)'], [1, 'rgba(10,10,14,0.4)']], 1400, 3600); }, true),
      ];
    },
  };
  function latar(nama, o = {}) {
    // nama boleh "sungai-subuh" / "istana-dalam-malam": akhiran waktu & "dalam" dibaca otomatis
    let n = nama, opt = Object.assign({}, o);
    if (!LATAR[n]) for (const w of Object.keys(WAKTU)) if (n.endsWith('-' + w)) { opt.waktu = opt.waktu || w; n = n.slice(0, -w.length - 1); }
    if (n.endsWith('-dalam')) { opt.dalam = true; n = n.slice(0, -6); }
    const f = LATAR[n];
    if (!f) { console.warn('Konon: latar tidak dikenal', nama); return LATAR.sungai(opt); }
    return f(opt);
  }

  // =====================================================================================================
  // KAMERA: titik dunia (fx, fy, zoom). 9:16 memperlihatkan lebar 1080; 16:9 lebar 1920 (×0.9 → lebih lega).
  // =====================================================================================================
  const ZOOM_LEBAR = 0.9;
  function lensa(cam) {
    const c = cam || { fx: 540, fy: 960, zoom: 1 };
    let z = (c.zoom || 1) * (WIDE() ? ZOOM_LEBAR : 1);
    const hw = W() / (2 * z);
    if (2 * hw > DUNIA.x1 - DUNIA.x0) z = W() / (DUNIA.x1 - DUNIA.x0);
    const hw2 = W() / (2 * z);
    const fx = cl(c.fx ?? 540, DUNIA.x0 + hw2, DUNIA.x1 - hw2);
    return { fx, fy: c.fy ?? 960, zoom: z, rot: c.rot || 0, gx: c.gx || 0, gy: c.gy || 0 };
  }
  // pasang transform kamera untuk lapisan berkedalaman d (parallax horizontal; tinggi & zoom penuh supaya
  // garis cakrawala semua lapisan tetap sejajar)
  function terapkan(ctx, cam, d = 1) {
    const c = lensa(cam);
    const fxL = DUNIA.tengah + (c.fx - DUNIA.tengah) * d;
    Shots.cam(ctx, { x: fxL - W() / 2 + c.gx, y: c.fy - H() / 2 + c.gy, zoom: c.zoom, rot: c.rot });
  }
  // kamera dari → ke sepanjang adegan; getar = amplitudo (px) yang meluruh dari awal adegan (atau dari `getarDi` 0..1)
  function kamera({ dari = [540, 960, 1], ke = null, getar = 0, getarDi = 0, ease: e = io, mulai = 0, akhir = 1 } = {}) {
    const B = ke || dari;
    return (s) => {
      const u = e(tw(s.u, mulai, akhir));
      const c = { fx: lerp(dari[0], B[0], u), fy: lerp(dari[1], B[1], u), zoom: lerp(dari[2] ?? 1, B[2] ?? 1, u) };
      if (getar) { const dt = Math.max(0, s.t - lerp(s.t0, s.t1, getarDi)); const k = getar * Math.exp(-dt * 3) * (s.u >= getarDi ? 1 : 0); c.gx = Math.sin(s.t * 47) * k; c.gy = Math.cos(s.t * 39) * k * 0.7; }
      c.zoom *= 1 + 0.004 * Math.sin(s.t * 0.7); // napas kamera genggam yang halus
      return c;
    };
  }
  function lukis(ctx, t, cam, layers, depan = false) {
    for (const Ly of layers) {
      if (!!Ly.depan !== depan) continue;
      ctx.save(); terapkan(ctx, cam, Ly.d); Ly.draw(ctx, t); ctx.restore();
    }
  }

  // =====================================================================================================
  // PEMERAN (stok) — gaya Ch.person + hiasan Nusantara. warna = warna subtitle saat tokoh bicara.
  // =====================================================================================================
  const kain = (col, line = 'rgba(30,14,20,0.35)') => (d, p) => { // sarung di pangkuan (duduk) / di pinggang (berdiri)
    if (p.pose === 'floor') { G.ellipse(d, 0, -14, 112, 40, { fill: col, lw: 3, seed: 8901, hatch: { color: 'rgba(240,200,120,0.35)', gap: 14 } }); for (let k = -2; k <= 2; k++) G.line(d, [[k * 40, -48], [k * 44, 22]], { color: line, lw: 4, seed: 8902 + k }); }
    else if (p.pose !== 'sit') opaque(d, (c) => { G.poly(c, [[-78, -190], [78, -190], [86, -96], [-86, -96]], { fill: col, lw: 3, seed: 8910, step: 12, hatch: { color: 'rgba(240,200,120,0.3)', gap: 12 } }); G.line(c, [[-80, -150], [80, -150]], { color: line, lw: 4, seed: 8911 }); }, 1, 3);
  };
  const kepala = (p) => { const seated = p.pose === 'floor' || p.pose === 'sit'; const sh = (seated ? 0 : -150) - 172; return [p.headX || 0, sh - 82 + (p.headY || 0)]; };
  const diKepala = (d, p, fn) => { const [hx, hy] = kepala(p); d.save(); d.translate(hx, hy); d.rotate(p.headRot || 0); fn(d); d.restore(); };
  const mahkota = (besar = 1, seed = 8800) => (d, p) => diKepala(d, p, (c) => {
    c.save(); c.scale(besar, besar);
    G.poly(c, [[-58, -52], [-66, -118], [-38, -86], [-20, -136], [0, -96], [20, -136], [38, -86], [66, -118], [58, -52]], { fill: '#E0B848', lw: 3.5, seed, step: 8, hatch: { color: 'rgba(140,90,10,0.25)', gap: 7 } });
    G.rrect(c, -60, -66, 120, 18, 5, { fill: '#C8962E', lw: 3, seed: seed + 1 });
    for (const [gx, gc] of [[-30, '#B83A3A'], [0, '#3E7A5A'], [30, '#B83A3A']]) G.ellipse(c, gx, -57, 6, 6, { fill: gc, lw: 1.5, seed: seed + 2 + gx });
    c.restore();
  });
  const sunting = (seed = 8820) => (d, p) => diKepala(d, p, (c) => { // hiasan kepala putri (sunting emas + bunga)
    G.poly(c, [[-52, -60], [-40, -96], [-18, -80], [0, -110], [18, -80], [40, -96], [52, -60]], { fill: '#E6C058', lw: 3, seed, step: 8 });
    for (let k = -2; k <= 2; k++) G.ellipse(c, k * 22, -66 - (2 - Math.abs(k)) * 6, 7, 7, { fill: k % 2 ? '#F4E8D0' : '#D84A4A', lw: 1.5, seed: seed + 3 + k });
    for (const sd of [-1, 1]) { G.line(c, [[sd * 60, -40], [sd * 72, 10]], { color: '#E6C058', lw: 3, seed: seed + 10 + sd }); G.ellipse(c, sd * 72, 16, 6, 8, { fill: '#E6C058', lw: 1.5, seed: seed + 12 + sd }); }
  });
  const destar = (col = '#7A2E3A', seed = 8840) => (d, p) => diKepala(d, p, (c) => { // ikat kepala (laung/destar)
    G.poly(c, [[-68, -26], [-62, -64], [0, -80], [62, -64], [68, -26], [0, -44]], { fill: col, lw: 3, seed, step: 10, hatch: { color: 'rgba(240,200,120,0.3)', gap: 9 } });
    const sw = Math.sin((G.t || 0) * 3) * 4;
    G.poly(c, [[56, -50], [96 + sw, -76], [100 + sw, -50], [62, -34]], { fill: col, lw: 3, seed: seed + 1, step: 8 });
  });
  const selendang = (col = '#C8A050', seed = 8860) => (d, p) => { if (p.pose === 'floor' || p.pose === 'sit') return; G.poly(d, [[-70, -322], [-40, -330], [80, -160], [60, -140]], { fill: col, lw: 3, seed, step: 10, alpha: 0.9 }); };
  const tongkat = (seed = 8870) => (d, p) => { if (p._pose !== 'diam' && p._pose !== 'jalan') return; const h = p.handR || [96, -180]; G.line(d, [[h[0] + 6, h[1] - 60], [h[0] + 14, 4]], { color: '#6A4A2E', lw: 11, seed }); G.ellipse(d, h[0] + 6, h[1] - 66, 13, 11, { fill: '#8A6444', lw: 2.5, seed: seed + 1 }); };
  const semua = (...fs) => (d, p) => fs.forEach((f) => f && f(d, p));

  const PEMERAN = {
    'kakek-bijak': { nama: 'Kakek bijak', warna: '#E8D6A8', style: { skin: '#B07A56', hair: '#D8D4CC', hairStyle: 'short', facialHair: 'beard', outfit: 'kameez', shirt: '#ECE4D0', trim: '#B8A070', sleeves: 'long', bottoms: 'shalwar', pants: '#5A4A3A', shorts: '#5A4A3A', build: 'slim', shoes: '#4A3A2C', headwear: 'topi', headwearColor: '#2A2622' }, hiasan: semua(kain('#4A3A5A'), tongkat()) },
    // bangsawan / patih (mis. Lambung Mangkurat): baju putih, kopiah hitam, kumis, sarung merah kotak-kotak
    bangsawan: { nama: 'Bangsawan / patih', warna: '#F2DCA0', style: { skin: '#B9825A', hair: '#1E1A18', hairStyle: 'short', facialHair: 'mustache', outfit: 'kameez', shirt: '#ECE4D0', trim: '#B8A070', sleeves: 'long', bottoms: 'shalwar', pants: '#6A2E3A', shorts: '#6A2E3A', build: 'regular', shoes: '#4A3A2C', headwear: 'topi', headwearColor: '#2A2622' }, hiasan: kain('#7A2E3A') },
    raja: { nama: 'Raja', warna: '#F2C860', style: { skin: '#B9825A', hair: '#1E1A18', hairStyle: 'short', facialHair: 'trimmed', outfit: 'sherwani', robe: '#7A2A34', trim: '#E0B848', pants: '#E8DCC0', build: 'broad', shoes: '#3A2A1E' }, hiasan: mahkota(1.05) },
    putri: { nama: 'Putri', warna: '#FFD27A', style: { skin: '#D8A57C', hair: '#221A18', hairStyle: 'long', outfit: 'lehenga', robe: '#D8AE3E', shirt: '#B8842E', trim: '#F4E0A0', jewelry: true, bangles: '#E0B848', build: 'slim', shoes: '#8A5A3A' }, hiasan: sunting() },
    pemuda: { nama: 'Pemuda', warna: '#A8D8C8', style: { skin: '#A87250', hair: '#1E1A18', hairStyle: 'short', outfit: 'kameez', shirt: '#3E6A7A', trim: '#E0B860', sleeves: 'long', bottoms: 'shalwar', pants: '#2E2A28', shorts: '#2E2A28', build: 'regular', shoes: '#3A2E24' }, hiasan: semua(destar('#A83A2E'), kain('#A83A2E')) },
    ibu: { nama: 'Ibu', warna: '#F0B8B0', style: { skin: '#C08A62', hair: '#2B211E', hairStyle: 'hijab', hijab: '#E2D3A8', outfit: 'dress', shirt: '#B5584A', trim: '#E0B860', sleeves: 'long', build: 'regular', shoes: '#3A2E24' }, hiasan: selendang('#E6C878') },
    anak: { nama: 'Anak', warna: '#FFE8A0', skala: 0.66, style: { skin: '#C08A62', hair: '#221C1A', hairStyle: 'buzz', outfit: 'tee', shirt: '#E0A040', trim: '#A86A20', sleeves: 'short', bottoms: 'shorts', shorts: '#4E6E5A', build: 'slim', shoes: '#3A2E24' } },
    'warga-1': { nama: 'Warga 1', warna: '#E0D0A0', style: { skin: '#A87250', hair: '#221C1A', hairStyle: 'short', outfit: 'kameez', shirt: '#C9A25A', trim: '#8A6A3A', sleeves: 'long', bottoms: 'shalwar', pants: '#3E3A36', shorts: '#3E3A36', build: 'regular', headwear: 'topi', headwearColor: '#2A2622', shoes: '#3A2E24' } },
    'warga-2': { nama: 'Warga 2', warna: '#E8B8A8', style: { skin: '#C08A62', hair: '#2B211E', hairStyle: 'bun', outfit: 'dress', shirt: '#B5584A', trim: '#E0B860', sleeves: 'long', build: 'slim', shoes: '#3A2E24' } },
    'warga-3': { nama: 'Warga 3', warna: '#B8D0C8', style: { skin: '#9A6646', hair: '#1E1A18', hairStyle: 'short', facialHair: 'stubble', outfit: 'kameez', shirt: '#6E9284', trim: '#3E5A50', sleeves: 'long', bottoms: 'shalwar', pants: '#4A3A30', shorts: '#4A3A30', build: 'broad', shoes: '#3A2E24' }, hiasan: kain('#3E5A50') },
    nenek: { nama: 'Nenek', warna: '#D8C8E0', style: { skin: '#B07A56', hair: '#B8B4AC', hairStyle: 'bun', outfit: 'dress', shirt: '#7E5E8E', trim: '#C8A860', sleeves: 'long', build: 'slim', shoes: '#3A2E24' }, hiasan: selendang('#C8A860') },
    // makhluk ajaib / dewa: melayang, bercahaya, tubuh bawah memudar jadi kabut
    'makhluk-ajaib': { nama: 'Makhluk ajaib', warna: '#C8F0FF', ajaib: true, style: { skin: '#D8E8E8', skinDark: '#B8CCD0', hair: '#F4F8FA', hairStyle: 'long', facialHair: 'beard', outfit: 'thobe', robe: '#E8F4F2', trim: '#8ED0D8', build: 'regular', shoes: '#E8F4F2' }, hiasan: mahkota(0.8, 8890) },
    bayi: { nama: 'Bayi buih (putri)', warna: '#FFE6B0', gambar: 'bayi' },
  };

  // POSE → target tangan (dalam satuan tubuh: sh = garis bahu, hip = pinggul), plus condong & arah kepala
  const POSE = {
    diam: { base: 'stand', hands: (sh, hip) => ({ L: [-92, hip - 30], R: [92, hip - 30] }) },
    jalan: { base: 'walk', hands: () => ({}) },
    duduk: { base: 'floor', hands: () => ({ L: [-62, -62], R: [62, -62] }) },
    tunjuk: { base: 'stand', hands: (sh, hip, t) => ({ L: [-92, hip - 30], ...Ch.gestureHands('point', { sh, hip, t }) }) },
    lambai: { base: 'stand', hands: (sh, hip, t) => ({ L: [-92, hip - 30], ...Ch.gestureHands('wave', { sh, hip, t }) }) },
    kaget: { base: 'stand', hands: (sh) => ({ L: [-150, sh - 40], R: [150, sh - 40] }), lean: -0.04 },
    pikir: { base: 'stand', hands: (sh, hip, t) => ({ L: [-40, sh + 120], ...Ch.gestureHands('think', { sh, hip, t }) }), lookY: -0.2 },
    sorak: { base: 'stand', hands: (sh, hip, t) => Ch.gestureHands('cheer', { sh, hip, t }) },
    tunduk: { base: 'stand', hands: (sh) => ({ L: [-30, sh + 110], R: [30, sh + 110] }), lean: 0.1, lookY: 0.8, headRot: 0.1 },
    ulur: { base: 'stand', hands: (sh) => ({ L: [-92, sh + 140], R: [200, sh + 40] }), lean: 0.05 },
    sembah: { base: 'stand', hands: (sh) => ({ L: [-8, sh - 40], R: [8, sh - 40] }), lean: 0.06, lookY: 0.4 },
    // versi duduk dari gestur (dipakai otomatis bila pose dasar adegan duduk)
    'duduk-tunjuk': { base: 'floor', hands: (sh) => ({ L: [-62, -62], R: [205, sh + 18] }) },
    'duduk-ulur': { base: 'floor', hands: (sh) => ({ L: [-62, -62], R: [190, sh + 70] }), lean: 0.06 },
    'duduk-kaget': { base: 'floor', hands: (sh) => ({ L: [-140, sh - 30], R: [140, sh - 30] }), lean: -0.05 },
    'duduk-pikir': { base: 'floor', hands: (sh, hip, t) => ({ L: [-62, -62], ...Ch.gestureHands('think', { sh, hip, t }) }), lookY: -0.2 },
    'duduk-sembah': { base: 'floor', hands: (sh) => ({ L: [-8, sh - 30], R: [8, sh - 30] }), lookY: 0.4 },
    'duduk-lambai': { base: 'floor', hands: (sh, hip, t) => ({ L: [-62, -62], ...Ch.gestureHands('wave', { sh, hip, t }) }) },
    'duduk-sorak': { base: 'floor', hands: (sh, hip, t) => Ch.gestureHands('cheer', { sh, hip, t }) },
    'duduk-tunduk': { base: 'floor', hands: () => ({ L: [-62, -62], R: [62, -62] }), lean: 0.08, lookY: 0.8 },
  };
  const EKSPRESI = {
    biasa: { eyes: 'normal', brows: 'neutral', mouth: 'flat' },
    senang: { eyes: 'happy', brows: 'up', mouth: 'grin', blush: 0.5 },
    kaget: { eyes: 'wide', brows: 'up', mouth: 'o' },
    sedih: { eyes: 'normal', brows: 'worried', mouth: 'wavy', lookY: 0.35 },
    marah: { eyes: 'normal', brows: 'determined', mouth: 'flat' },
    takut: { eyes: 'wide', brows: 'worried', mouth: 'wavy', sweat: 1 },
    bingung: { eyes: 'normal', brows: 'worried', mouth: 'smirk', look: 0.35, headRot: 0.08 },
    tenang: { eyes: 'closed', brows: 'neutral', mouth: 'smile' },
    harap: { eyes: 'normal', brows: 'up', mouth: 'smile', lookY: -0.15 },
  };
  const blinkAt = (t, k) => (((t + k * 1.37) % 3.9) < 0.12 ? 1 : 0);
  let VO = null;
  function suara(vo) { VO = vo || null; return VO; }
  function mulut(t, who) { if (!VO || !who) return null; const m = Subs.mouth(VO, t, who); return m.talking ? m : null; }

  // pose & ekspresi boleh string, atau keyframe [[u, nama], …] dengan u = pecahan adegan 0..1 (o.u wajib)
  function pilih(v, u, dur) {
    if (!Array.isArray(v)) return { cur: v, prev: null, mix: 1 };
    let i = 0; for (let k = 0; k < v.length; k++) if (u >= v[k][0]) i = k;
    const blend = dur > 0 ? 0.28 / dur : 0.08; // ±0.28 dtk transisi
    return { cur: v[i][1], prev: i > 0 ? v[i - 1][1] : null, mix: i > 0 ? oc(tw(u, v[i][0], v[i][0] + blend)) : 1 };
  }

  function tokoh(ctx, t, id, o = {}) {
    const P = PEMERAN[id] || PEMERAN[o.aset] || null;
    if (!P) { console.warn('Konon: pemeran tidak dikenal', id); return; }
    const u = o.u ?? 0, dur = o.dur ?? 3;
    if (P.gambar === 'bayi') return bayi(ctx, t, o.x, o.y, (o.s ?? 1), Object.assign({}, o, { ekspresiNama: pilih(o.ekspresi || 'biasa', u, dur).cur, m: mulut(t, o.bicara) }));
    const ps = pilih(o.pose || 'diam', u, dur), ex = pilih(o.ekspresi || 'biasa', u, dur);
    const duduk = (n) => n === 'duduk' || (n && n.startsWith('duduk-'));
    // gestur saat pose dasar duduk → versi duduk
    const resolve = (n, prevBase) => (n && !duduk(n) && prevBase === 'floor' && POSE['duduk-' + n] ? 'duduk-' + n : n);
    const baseSeated = o.duduk || duduk(ps.prev) && !POSE[ps.cur]?.base;
    const curN = resolve(ps.cur, (o.duduk || duduk(ps.prev) || duduk(ps.cur)) ? 'floor' : null);
    const prevN = ps.prev ? resolve(ps.prev, o.duduk ? 'floor' : null) : null;
    const PC = POSE[curN] || POSE.diam, PP = prevN ? POSE[prevN] || POSE.diam : null;
    const base = PC.base;
    const seated = base === 'floor';
    const hip = seated ? 0 : -150, sh = hip - 172;
    let hands = PC.hands(sh, hip, t);
    if (PP && ps.mix < 1 && PP.base === base) {
      const hp = PP.hands(sh, hip, t), mixP = (a, b) => (a && b ? [lerp(a[0], b[0], ps.mix), lerp(a[1], b[1], ps.mix)] : b || a);
      hands = { L: mixP(hp.L, hands.L), R: mixP(hp.R, hands.R) };
    }
    const lean = lerp(PP && PP.base === base ? PP.lean || 0 : PC.lean || 0, PC.lean || 0, ps.mix);
    const E = EKSPRESI[ex.cur] || EKSPRESI.biasa;
    const hadap = o.hadap ?? 1;
    const style = Object.assign({}, P.style, o.gaya || {});
    const s = (o.s ?? 0.6) * (P.skala || 1);
    const m = mulut(t, o.bicara);
    const seed = o.seed ?? (300 + (hs(id.length, id.charCodeAt(0), id.charCodeAt(id.length - 1)) * 400 | 0));
    const po = {
      x: o.x, y: o.y + (o.naik || 0), s, sx: hadap, pose: base, style, seed, shadow: false,
      eyes: E.eyes, brows: E.brows, mouth: m || E.mouth, blush: E.blush || 0, sweat: E.sweat || 0,
      look: (o.look ?? E.look ?? 0), lookY: (o.lookY ?? PC.lookY ?? E.lookY ?? 0), headRot: (o.headRot ?? PC.headRot ?? E.headRot ?? 0) + (m ? Math.sin(t * 5.3) * 0.03 : 0),
      blink: E.eyes === 'closed' ? 0 : blinkAt(t, seed), handL: hands.L, handR: hands.R, rot: lean,
      walk: base === 'walk' ? (o.walk ?? (t * 1.4) % 1) : 0, _pose: curN,
    };
    if (o.mataTutup) po.eyes = 'closed';
    if (!seated && !o.tanpaBayangan && !P.ajaib) shadow(ctx, o.x, o.y + 4, 120 * s, 0.3);
    const ajaib = !!P.ajaib;
    const fl = ajaib ? Math.sin(t * 1.6) * 14 * s - 40 * s : 0;
    po.y += fl;
    if (ajaib) { bloom(ctx, o.x, po.y - 330 * s, 460 * s, 'rgba(200,240,255,A)', 0.4); bloom(ctx, o.x, po.y - 330 * s, 240 * s, 'rgba(255,255,240,A)', 0.35); }
    opaque(ctx, (c) => {
      const wb = base === 'walk' ? -Math.abs(Math.sin(TAU * (po.walk || 0))) * 12 * s : 0;
      Ch.person(c, po);
      c.save(); c.translate(po.x, po.y + wb); c.scale(s * hadap, s); c.rotate(lean); if (P.hiasan) P.hiasan(c, po); c.restore();
      if (ajaib) { // tubuh bawah memudar jadi kabut
        c.save(); c.globalCompositeOperation = 'destination-out';
        const g = c.createLinearGradient(0, po.y - 200 * s, 0, po.y + 10);
        g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,1)');
        c.fillStyle = g; c.fillRect(po.x - 300 * s, po.y - 200 * s, 600 * s, 260 * s); c.restore();
      }
    }, o.alpha ?? 1, 2, o.tint || null);
    if (ajaib) for (let k = 0; k < 6; k++) { const a = t * 0.9 + k * TAU / 6; sparkle(ctx, o.x + Math.cos(a) * 170 * s, po.y - 300 * s + Math.sin(a) * 60 * s, 16 * s, 0.6 + 0.3 * Math.sin(t * 3 + k)); }
    if (m && o.lingkar !== false) { /* lingkar suara halus saat bicara */ const r = 40 * s * (1 + m.open); bloom(ctx, o.x + 90 * s * hadap, po.y - (seated ? 260 : 410) * s, r * 3, 'rgba(255,250,230,A)', 0.08 * m.open); }
  }

  // sang bayi dalam bedong (asal di dasar bedong); bisa bicara (mulut dari suara) & bercahaya
  function bayi(ctx, t, x, y, s, o = {}) {
    const a = o.alpha ?? 1; if (a <= 0.01) return;
    const glow = o.glow ?? 1, look = o.look || 0, ek = o.ekspresiNama || 'biasa', m = o.m;
    const eyes = o.mata || (ek === 'senang' ? 'happy' : ek === 'tenang' ? 'closed' : 'open');
    bloom(ctx, x, y - 130 * s, 240 * s, 'rgba(255,248,226,A)', 0.55 * glow * a);
    bloom(ctx, x, y - 130 * s, 150 * s, 'rgba(255,224,160,A)', 0.3 * glow * a);
    opaque(ctx, (c) => {
      c.save(); c.translate(x, y); c.scale(s, s);
      G.ellipse(c, 0, -78, 76, 90, { fill: '#F7F2E6', lw: 3, seed: 8801 });
      G.line(c, [[-60, -130], [-10, -60], [58, -20]], { color: '#E4DAC2', lw: 4, seed: 8802 });
      G.line(c, [[64, -120], [10, -40]], { color: '#E4DAC2', lw: 4, seed: 8803 });
      G.line(c, [[-72, -96], [0, -70], [72, -100]], { color: GOLD, lw: 9, seed: 8804 });
      const wv = Math.sin(t * 3.2) * 5 + (m ? Math.sin(t * 6) * 8 : 0);
      G.ellipse(c, 34 + wv, -128, 15, 13, { fill: '#E8BE96', lw: 2.5, seed: 8805 });
      c.save(); c.translate(0, -182); c.rotate((o.headRot || 0) + (m ? Math.sin(t * 5.3) * 0.05 : 0));
      G.ellipse(c, -55, 4, 11, 14, { fill: '#E2B58C', lw: 2.5, seed: 8806 });
      G.ellipse(c, 55, 4, 11, 14, { fill: '#E2B58C', lw: 2.5, seed: 8807 });
      G.ellipse(c, 0, 0, 56, 54, { fill: '#EBC39C', lw: 3, seed: 8808 });
      G.line(c, [[-14, -50], [-4, -64], [8, -56], [2, -48]], { color: '#3A2A22', lw: 5, seed: 8809 });
      const lx = look * 9, ey = -2, bl = eyes === 'open' && blinkAt(t, 7);
      for (const sd of [-1, 1]) {
        const ex = sd * 20 + lx;
        if (eyes === 'open' && !bl) { G.ellipse(c, ex, ey, 8, 9.5, { fill: '#2A2028', lw: 0, seed: 8810 + sd }); c.fillStyle = '#fff'; c.beginPath(); c.arc(ex - 2.5, ey - 3, 2.8, 0, TAU); c.fill(); }
        else if (eyes === 'happy') G.line(c, [[ex - 9, ey + 3], [ex, ey - 6], [ex + 9, ey + 3]], { color: INK, lw: 4, seed: 8812 + sd });
        else G.line(c, [[ex - 9, ey - 1], [ex, ey + 5], [ex + 9, ey - 1]], { color: INK, lw: 4, seed: 8814 + sd });
        bloom(c, sd * 32 + lx * 0.5, 18, 16, 'rgba(240,130,120,A)', 0.4);
      }
      if (m) G.ellipse(c, lx * 0.6, 27, 6 + 4 * m.wide, 3 + 9 * m.open, { fill: '#9A4A44', lw: 2, seed: 8816 });
      else if (ek === 'kaget') G.ellipse(c, lx * 0.6, 26, 6, 7, { fill: '#9A4A44', lw: 2, seed: 8816 });
      else G.line(c, [[lx * 0.6 - 9, 23], [lx * 0.6, 29], [lx * 0.6 + 9, 23]], { color: '#8A3A34', lw: 3.5, seed: 8817 });
      c.restore();
      c.restore();
    }, a);
  }

  // =====================================================================================================
  // EFEK: simbol-! simbol-? kilau riak cahaya buih (t0 = waktu muncul, detik)
  // =====================================================================================================
  function buih(ctx, t, x, y, s, o = {}) {
    const glow = o.glow || 0, spin = o.spin ?? 0.5, spread = o.spread ?? 1, melt = o.melt || 0, a0 = o.alpha ?? 1, n = o.n || 28, sd = o.seed || 77;
    if (a0 <= 0.01 || s <= 0.01) return;
    if (glow > 0.01) { bloom(ctx, x, y - 30 * s, 330 * s * (0.8 + 0.4 * glow), 'rgba(255,252,240,A)', 0.5 * glow * a0); bloom(ctx, x, y - 30 * s, 220 * s, `rgba(${o.emas ? '255,214,140' : '200,236,240'},A)`, 0.35 * glow * a0); }
    ctx.save(); ctx.globalAlpha *= a0 * (1 - melt);
    ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.3); bloom(ctx, 0, 0, 175 * s * spread, 'rgba(250,252,250,A)', 0.6); ctx.restore();
    for (let i = 0; i < n; i++) {
      const a = hs(sd, i) * TAU + t * spin * (0.6 + 0.8 * hs(sd, i, 2));
      const r = (0.2 + 0.8 * Math.sqrt(hs(sd, i, 3))) * 150 * s * spread * (1 + melt * 1.6);
      const bx = x + Math.cos(a) * r, by = y + Math.sin(a) * r * 0.32 - hs(sd, i, 4) * 34 * s - melt * 40 * s * hs(i, 5);
      const br = (7 + 17 * hs(sd, i, 5)) * s * (1 - 0.5 * melt) * (1 + 0.08 * Math.sin(t * 4 + i));
      ctx.fillStyle = 'rgba(255,255,255,0.72)'; ctx.strokeStyle = 'rgba(190,222,228,0.95)'; ctx.lineWidth = Math.max(1.2, 2.2 * s);
      ctx.beginPath(); ctx.arc(bx, by, br, 0, TAU); ctx.fill(); ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,0.95)'; ctx.beginPath(); ctx.arc(bx - br * 0.35, by - br * 0.35, br * 0.28, 0, TAU); ctx.fill();
    }
    ctx.restore();
    for (let k = 0; k < 5; k++) { const u = (t * 0.7 + k / 5) % 1; sparkle(ctx, x + (hs(sd, k, 9) - 0.5) * 300 * s, y - 20 * s - u * 70 * s, 14 * s, (0.4 + 0.5 * glow) * Math.sin(Math.PI * u) * a0); }
  }
  function simbol(ctx, t, ch, x, y, t0, s = 1) {
    const age = t - t0; if (age < 0 || age > 2.2) return;
    const p = U.ease.outBack(cl(age / 0.3), 2.2), fade = 1 - tw(age, 1.6, 2.2);
    opaque(ctx, (c) => {
      c.save(); c.translate(x, y - 10 * Math.sin(age * 3)); c.scale(s * p, s * p); c.rotate(0.12 * Math.sin(age * 5));
      G.ellipse(c, 0, 0, 62, 62, { fill: '#F6ECD6', lw: 4, seed: 9900 + ch.charCodeAt(0) });
      G.text(c, ch, 0, 24, { size: 84, align: 'center', color: ch === '!' ? '#A83A2E' : '#3E5A7A', weight: 800, boil: 0.3 });
      c.restore();
    }, fade, 1);
  }
  const EFEK = {
    'simbol-!': (ctx, t, x, y, o) => simbol(ctx, t, '!', x, y, o.t0 ?? 0, o.s ?? 1),
    'simbol-?': (ctx, t, x, y, o) => simbol(ctx, t, '?', x, y, o.t0 ?? 0, o.s ?? 1),
    kilau: (ctx, t, x, y, o) => { const age = t - (o.t0 ?? 0); if (age < 0 || age > 1.6) return; const a = bell(age, 0, 1.6); sparkle(ctx, x, y, 40 * (o.s ?? 1) * (0.6 + 0.6 * a), a); for (let k = 0; k < 6; k++) { const an = k * TAU / 6 + age; sparkle(ctx, x + Math.cos(an) * 90 * age * (o.s ?? 1), y + Math.sin(an) * 90 * age * (o.s ?? 1), 14 * (o.s ?? 1), a * 0.8); } bloom(ctx, x, y, 200 * (o.s ?? 1), 'rgba(255,240,200,A)', 0.4 * a); },
    riak: (ctx, t, x, y, o) => { const age = t - (o.t0 ?? 0); if (age < 0) return; for (let k = 0; k < 3; k++) { const u = (((age * 0.5) + k / 3) % 1); ring(ctx, x, y, (40 + 220 * oc(u)) * (o.s ?? 1), 0.55 * (1 - u), '255,255,255', 3, 0.28); } },
    cahaya: (ctx, t, x, y, o) => { const a = (o.kuat ?? 1) * (0.85 + 0.15 * Math.sin(t * 2)); bloom(ctx, x, y, 420 * (o.s ?? 1), `rgba(${o.warna || '255,232,180'},A)`, 0.45 * a); bloom(ctx, x, y, 160 * (o.s ?? 1), 'rgba(255,252,240,A)', 0.6 * a); },
    buih: (ctx, t, x, y, o) => buih(ctx, t, x, y, o.s ?? 1, o),
  };
  const EFEK_DEPAN = new Set(['simbol-!', 'simbol-?', 'kilau']);
  function efek(ctx, t, id, x, y, o = {}) { const f = EFEK[id]; if (!f) { console.warn('Konon: efek tidak dikenal', id); return; } f(ctx, t, x, y, o); }

  // =====================================================================================================
  // TEKS: kartu judul kertas (bergaris sasirangan) & subtitle per kata berwarna per pembicara
  // =====================================================================================================
  const STRIPE = ['#E0B040', '#3E7A5A', '#A83A2E'];
  function wrap(ctx, text, size, maxW) {
    const words = text.split(' '), lines = [''];
    for (const w of words) { const tryL = lines[lines.length - 1] ? lines[lines.length - 1] + ' ' + w : w; if (G.measure(ctx, tryL, size) > maxW && lines[lines.length - 1]) lines.push(w); else lines[lines.length - 1] = tryL; }
    return lines;
  }
  function kartu(ctx, t, c) {
    if (t < c.t || t > c.end + 0.3) return;
    const SAFE = G.SAFE, a = tw(t, c.t, c.t + 0.25) * (1 - tw(t, c.end, c.end + 0.3));
    const size = c.size || (WIDE() ? 50 : 56), lines = wrap(ctx, c.text, size, Math.min(SAFE.w - 150, 1000));
    const tw0 = Math.max(...lines.map((l) => G.measure(ctx, l, size)));
    const bw = tw0 + 100, bh = lines.length * size * 1.15 + 46;
    const cx = SAFE.x + SAFE.w / 2, y0 = SAFE.y + 24 + 16 * (1 - oc(tw(t, c.t, c.t + 0.35)));
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
    opaque(ctx, (x) => {
      x.save(); x.translate(cx, y0 + bh / 2); x.rotate(-0.012);
      G.tornPaper(x, -bw / 2, -bh / 2, bw, bh, { fill: '#F6ECD6', seed: Math.round(c.t * 10) });
      STRIPE.forEach((col, i) => G.rrect(x, -bw / 2 + 14 + i * 9, -bh / 2 + 14, 6, bh - 28, 2, { fill: col, lw: 0, seed: 2700 + i }));
      lines.forEach((l, i) => G.text(x, l, 18, -bh / 2 + 23 + size * 0.9 + i * size * 1.15, { size, align: 'center', color: '#2A2218', boil: 0.3 }));
      x.restore();
    }, a, 0);
    ctx.restore();
  }
  let SUBS = [], WARNA = {};
  function siapkanSubtitle(vo, pemeran = {}) {
    SUBS = vo && vo.lines ? Subs.fromVoice(vo) : [];
    WARNA = { narator: '#FFE08A' };
    for (const [who, aset] of Object.entries(pemeran)) if (PEMERAN[aset]) WARNA[who] = PEMERAN[aset].warna;
    return SUBS;
  }
  function subtitle(ctx, t) {
    if (!SUBS.length) return;
    const SAFE = G.SAFE, line = VO && (VO.lines || []).find((l) => t >= l.t - 0.05 && t <= l.end + 0.3);
    const sy = SAFE.y + SAFE.h - 8;
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
    const g = ctx.createLinearGradient(0, sy - 260, 0, H());
    g.addColorStop(0, 'rgba(14,12,24,0)'); g.addColorStop(0.35, 'rgba(14,12,24,0.45)'); g.addColorStop(0.7, 'rgba(14,12,24,0.5)'); g.addColorStop(1, 'rgba(14,12,24,0.3)');
    ctx.fillStyle = g; ctx.fillRect(0, sy - 260, W(), H() - sy + 260);
    const so = { style: 'pop', y: sy, x: WIDE() ? W() / 2 : SAFE.x + SAFE.w / 2, maxW: Math.min(SAFE.w, WIDE() ? 1400 : SAFE.w), highlight: (line && WARNA[line.who]) || '#FFE08A' };
    if (WIDE()) so.size = 64;
    Subs.draw(ctx, t, SUBS, so);
    ctx.restore();
  }

  // =====================================================================================================
  // PANGGUNG: skenario (kontrak §4) → fungsi draw(ctx, t). Satu adegan per baris dialog; waktu di dalam adegan
  // = pecahan 0..1. Tokoh yang `id`-nya = `siapa` baris itu otomatis bicara (mulut dari suara).
  //   Konon.panggung(skenario, {VO, pemeran: {lambung: 'bangsawan'}, judul: [{t, end, text}], transisi: 'fade'})
  // =====================================================================================================
  function panggung(skenario, opts = {}) {
    const vo = opts.VO || VO; if (vo) suara(vo);
    const lines = (vo && vo.lines) || [];
    const end = opts.durasi ?? (globalThis.SCORE && SCORE.DURATION) ?? (lines.length ? lines[lines.length - 1].end + 1 : 10);
    const pem = opts.pemeran || {};
    const adegan = skenario.map((a, i) => {
      const ln = lines[(a.baris || i + 1) - 1];
      const at = a.mulai ?? (i === 0 ? 0 : ln ? Math.max(0, ln.t - 0.18) : i * 3);
      return Object.assign({}, a, { at, who: ln ? ln.who : null, lapis: latar(a.latar || 'sungai-siang', a.latarOpsi || {}) });
    });
    const shots = adegan.map((a, i) => ({
      at: a.at, parallax: true,
      in: i === 0 ? 'cut' : (a.transisi || opts.transisi || (a.latar !== adegan[i - 1].latar ? { type: 'fade', dur: 0.5 } : 'cut')),
      cam: a.kamera && typeof a.kamera === 'function' ? a.kamera : kamera(a.kamera || {}),
      draw: (ctx, t, s) => {
        const cam = s.cam, dur = s.t1 - s.t0;
        lukis(ctx, t, cam, a.lapis, false);
        ctx.save(); terapkan(ctx, cam, 1);
        const bobs = {};
        for (const p of a.properti || []) if (!p.depan) bobs[p.id] = properti(ctx, t, p.id, p.x, p.y, p.s ?? 1, p);
        const efDepan = (e) => e.depan ?? EFEK_DEPAN.has(e.id), efT = (e) => Object.assign({}, e, { t0: s.t0 + (e.t || 0) * dur });
        for (const e of a.efek || []) if (!efDepan(e)) efek(ctx, t, e.id, e.x, e.y, efT(e)); // buih, cahaya, riak: di belakang tokoh
        const daftar = (a.tokoh || []).slice().sort((A, B) => A.y - B.y);
        for (const k of daftar) {
          const aset = k.aset || pem[k.id] || k.id;
          const naik = k.di && bobs[k.di] != null ? bobs[k.di] : 0;
          tokoh(ctx, t, aset, Object.assign({}, k, { u: s.u, dur, bicara: k.bicara ?? k.id, naik: (k.naik || 0) + naik }));
        }
        for (const p of a.properti || []) if (p.depan) properti(ctx, t, p.id, p.x, p.y, p.s ?? 1, p);
        for (const e of a.efek || []) if (efDepan(e)) efek(ctx, t, e.id, e.x, e.y, efT(e)); // simbol & kilau: di depan
        if (a.gambar) a.gambar(ctx, t, s); // kode khusus cerita (Nadia), di koordinat dunia
        ctx.restore();
        lukis(ctx, t, cam, a.lapis, true);
      },
    }));
    const film = Shots.film(shots, { end });
    return { film, adegan, draw: (ctx, t) => { film(ctx, t); for (const j of opts.judul || []) kartu(ctx, t, j); if (opts.subtitle !== false) subtitle(ctx, t); } };
  }

  // lembar pemeran (pengganti `render.js cast` yang juga menggambar hiasan, bayi & makhluk ajaib)
  function lembarPemeran(ctx, t, { ids = Object.keys(PEMERAN), kolom = 7, ekspresi = 'senang' } = {}) {
    const w = W(), h = H(); G.bg(ctx, '#F4EDE0'); ctx.fillStyle = '#F4EDE0'; ctx.fillRect(0, 0, w, h);
    const rows = Math.ceil(ids.length / kolom), cw = w / kolom, ch = (h - 60) / rows;
    G.text(ctx, 'Pemeran stok gaya dongeng', w / 2, 46, { size: 34, align: 'center', color: '#2A2320', weight: 800 });
    ids.forEach((id, i) => {
      const r = Math.floor(i / kolom), k = i % kolom, cx = k * cw + cw / 2, by = 60 + (r + 1) * ch - 50;
      ctx.fillStyle = (r + k) % 2 ? '#EFE6D6' : '#F4EDE0'; ctx.fillRect(k * cw, 60 + r * ch, cw, ch);
      const s = Math.min(0.55, ch / 900);
      if (PEMERAN[id].gambar === 'bayi') tokoh(ctx, t, id, { x: cx, y: by - 40, s: s * 1.6, ekspresi: 'senang' });
      else tokoh(ctx, t, id, { x: cx, y: by - 10, s, pose: i % 3 === 1 ? 'lambai' : 'diam', ekspresi: i % 2 ? ekspresi : 'biasa', hadap: 1 });
      G.text(ctx, id, cx, by + 30, { size: 24, align: 'center', color: '#2A2320', weight: 700 });
    });
  }
  function lembarGerak(ctx, t, id = 'pemuda') {
    const w = W(), h = H(); ctx.fillStyle = '#F4EDE0'; ctx.fillRect(0, 0, w, h);
    const poses = ['diam', 'jalan', 'duduk', 'tunjuk', 'lambai', 'kaget', 'pikir', 'sorak', 'tunduk', 'ulur'];
    const eks = ['biasa', 'senang', 'kaget', 'sedih', 'marah', 'takut', 'bingung', 'tenang', 'harap'];
    G.text(ctx, `Pose & ekspresi bawaan (${id})`, w / 2, 46, { size: 34, align: 'center', color: '#2A2320', weight: 800 });
    const cw = w / poses.length, s = Math.min(0.42, (h / 2 - 80) / 620);
    poses.forEach((p, i) => { const cx = i * cw + cw / 2, by = h / 2 - 30; tokoh(ctx, t, id, { x: cx, y: p === 'duduk' ? by - 40 : by, s, pose: p, ekspresi: 'biasa' }); G.text(ctx, p, cx, by + 34, { size: 24, align: 'center', color: '#2A2320', weight: 700 }); });
    const cw2 = w / eks.length;
    eks.forEach((e, i) => { const cx = i * cw2 + cw2 / 2, by = h - 70; tokoh(ctx, t, id, { x: cx, y: by, s: s * 1.05, pose: 'diam', ekspresi: e }); G.text(ctx, e, cx, by + 34, { size: 24, align: 'center', color: '#2A2320', weight: 700 }); });
  }

  globalThis.Konon = {
    versi: '1.0', DUNIA, WAKTU, PEMERAN, POSE, EKSPRESI, LATAR, PROPERTI, EFEK, KUAS,
    suara, mulut, tokoh, bayi, latar, lukis, terapkan, lensa, kamera, properti, efek, buih,
    kartu, siapkanSubtitle, subtitle, panggung, lembarPemeran, lembarGerak,
    // gaya CAST untuk `node engine/render.js cast` (tanpa hiasan; lembarPemeran lebih lengkap)
    cast: () => Object.fromEntries(Object.entries(PEMERAN).filter(([, p]) => p.style).map(([k, p]) => [k, p.style])),
  };
})();
