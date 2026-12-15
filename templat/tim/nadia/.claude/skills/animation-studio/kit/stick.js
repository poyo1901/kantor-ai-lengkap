// kit/stick.js — TOKOH STICK FIGURE + GERAK untuk gaya "kartun" (keputusan Bos 2026-11-21).
// Dimuat di index.html SETELAH engine dan SEBELUM film.js → global `Stick`. Tidak mengubah engine/.
//
// Rangka tokoh, wajah, IK lengan, pose, kamera berlapis, whip pan, benturan & efek kecil diadaptasi dari
// "claude-animation-skills / stick-figure" karya Artem Novitckii (MIT License, lihat kit/LICENSE-stick.txt).
// Tampilan disesuaikan ke gaya kartun hangat (garis tinta tebal, warna lembut, kertas tipis) + gerak bibir dari suara kita.
//
// Ringkas (lengkap: kit/STICK.md):
//   Stick.tokoh(ctx, {x, y, s, warna:'terakota', pose:'idle', wajah:{mata:'normal', mulut:'senyum', lirik:[.5,0]},
//                     bicara: Stick.mulut(VO, t, 'narator'), topi:(ctx,hx,hy,hr)=>{...}, aksesori:'janggut'})
//   Stick.jalan(t) / Stick.ayun(t)        → kaki / lengan siklus jalan
//   Stick.kamera(ctx, cam, kedalaman)      → cam {x, y, z, r} titik dunia (kanvas 1080x1920 / 1920x1080), lapisan parallax
//   Stick.goyang(t, amp)                   → [dx, dy] kamera tangan
//   Stick.adegan(ctx, t, SHOTS)            → compositor: SHOTS = [{start, end, tr:'whip'|'cut', draw(ctx, lt, t)}]
//   Stick.dentum(ctx, x, y, r, lt)         → benturan: ledakan + kilat (pakai bersama Stick.guncang)
//   Stick.awan / matahari / langit / asap / kilau / bintang / keringat / ledakan / teks
(function () {
  const G = globalThis.G, Subs = globalThis.Subs;
  const INK = '#2a2024';
  const TAU = Math.PI * 2;
  // PENGAMAN (Bos 2026-11-22: "maksimalkan tidak gagal"): gambar yang belum termuat / rusak tidak boleh menggagalkan render —
  // drawImage dengan gambar kosong cukup dilewati (sebelumnya render Tanabata gagal karena ini).
  if (typeof CanvasRenderingContext2D !== 'undefined' && !CanvasRenderingContext2D.prototype.__amanGambar) {
    const asli = CanvasRenderingContext2D.prototype.drawImage;
    CanvasRenderingContext2D.prototype.drawImage = function (img, ...rest) {
      if (!img || ((img.width === 0 || img.height === 0) && !(img.naturalWidth > 0))) return;
      try { return asli.call(this, img, ...rest); } catch (e) { /* gambar rusak → dilewati */ }
    };
    CanvasRenderingContext2D.prototype.__amanGambar = true;
  }
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const inv = (a, b, v) => clamp((v - a) / (b - a));
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);
  const easeIn = (t) => t * t * t;
  const backOut = (t) => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
  const elastic = (t) => (t === 0 ? 0 : t === 1 ? 1 : Math.pow(2, -10 * t) * Math.sin(((t * 10 - 0.75) * TAU) / 3) + 1);
  const W = () => G.W, H = () => G.H;

  function kf(t, keys, fn = ease) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 0; i < keys.length - 1; i++) {
      const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
      if (t <= t1) {
        const e = (keys[i + 1][2] || fn)(inv(t0, t1, t));
        return Array.isArray(v0) ? v0.map((x, j) => lerp(x, v1[j], e)) : lerp(v0, v1, e);
      }
    }
    return keys[keys.length - 1][1];
  }
  function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 100000) / 100000; }; }
  function shake(t, amp, freq = 1, seed = 0) {
    return [amp * (Math.sin(t * 13.1 * freq + seed) * 0.6 + Math.sin(t * 7.3 * freq + 1.3 + seed) * 0.4),
      amp * (Math.sin(t * 11.7 * freq + 2.1 + seed) * 0.6 + Math.sin(t * 5.9 * freq + 0.4 + seed) * 0.4)];
  }

  // ---------- primitif ----------
  function path(ctx, pts, close = true) { ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); if (close) ctx.closePath(); }
  function rrect(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }
  function fillStroke(ctx, fill, lw = 6, stroke = INK) {
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (lw > 0) { ctx.lineWidth = lw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
  }
  function circle(ctx, x, y, r) { ctx.beginPath(); ctx.arc(x, y, Math.max(0.01, r), 0, TAU); }
  function ellipse(ctx, x, y, rx, ry, rot = 0) { ctx.beginPath(); ctx.ellipse(x, y, Math.max(0.01, rx), Math.max(0.01, ry), rot, 0, TAU); }
  function line(ctx, x1, y1, x2, y2, lw, col = INK) { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.lineWidth = lw; ctx.strokeStyle = col; ctx.lineCap = 'round'; ctx.stroke(); }
  function shadeShape(ctx, drawPath, side, amt, w, bbox) {
    ctx.save(); drawPath(); ctx.clip();
    const [x, y, bw, bh] = bbox; ctx.fillStyle = `rgba(60,25,30,${amt})`;
    if (side > 0) ctx.fillRect(x + bw * (1 - w), y, bw * w + 2, bh); else ctx.fillRect(x - 2, y, bw * w, bh);
    ctx.restore();
  }

  // ---------- palet hangat (kartun) ----------
  const WARNA = {
    terakota: ['#d4664a', '#d4664a'], mustard: ['#e3b04b', '#e3b04b'], teal: ['#5fa39a', '#5fa39a'], biru: ['#5677b8', '#5677b8'],
    plum: ['#8c5a8f', '#8c5a8f'], hijau: ['#7aa86a', '#7aa86a'], krem: ['#efe2c4', '#efe2c4'], coklat: ['#9a6a45', '#9a6a45'],
    merahGaris: ['#d4664a', '#f4ead6'], biruGaris: ['#5677b8', '#f4ead6'],
  };
  const KULIT = '#f6ecdc', KULIT_SH = '#e2d3bd';
  const LATAR = { dinding: '#efe0c2', dinding2: '#dbe6d6', lantai: '#c99a6b', langitAtas: '#8cc3dd', langitBawah: '#f3e6c8', malam: '#2f3557' };

  // ---------- rangka ----------
  function limbPts(ox, oy, side, a1, a2, l1, l2) {
    const ex = ox + side * Math.sin(a1) * l1, ey = oy + Math.cos(a1) * l1;
    const b = a1 + a2; const hx = ex + side * Math.sin(b) * l2, hy = ey + Math.cos(b) * l2;
    return [[ox, oy], [ex, ey], [hx, hy], b];
  }
  function ik(side, sx, sy, tx, ty, l1, l2, bend = 1) {
    const vx = tx - sx, vy = ty - sy; let d = Math.hypot(vx, vy);
    d = Math.min(d, (l1 + l2) * 0.999); d = Math.max(d, Math.abs(l1 - l2) + 1e-4);
    const at = Math.atan2(side * vx, vy);
    const al = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
    const be = Math.acos(clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1));
    return [at + bend * al, -bend * (Math.PI - be)];
  }
  const POSE = {
    idle: { arms: { L: [0.3, -0.1], R: [0.3, -0.1] }, legs: { L: [0.1, -0.04], R: [0.1, -0.04] } },
    angkat: { arms: { L: [2.5, 0.3], R: [2.5, 0.3] }, legs: { L: [0.2, -0.1], R: [0.2, -0.1] } },
    pinggang: { arms: { L: [0.9, -2.2], R: [0.9, -2.2] }, legs: { L: [0.14, -0.04], R: [0.14, -0.04] } },
    tunjuk: { arms: { L: [0.3, -0.1], R: [1.75, -0.05] }, legs: { L: [0.1, -0.04], R: [0.1, -0.04] } },
    pikir: { arms: { L: [0.4, -0.2], R: [1.0, -2.5] }, legs: { L: [0.1, -0.04], R: [0.1, -0.04] } },
    kaget: { arms: { L: [2.0, 0.8], R: [2.0, 0.8] }, legs: { L: [0.25, -0.15], R: [0.25, -0.15] } },
    duduk: { arms: { L: [0.6, -0.6], R: [0.6, -0.6] }, legs: { L: [1.5, -1.5], R: [1.5, -1.5] } },
  };
  const jalan = (t, sp = 9, amp = 0.55) => ({ L: [Math.sin(t * sp) * amp + 0.05, -Math.max(0, Math.sin(t * sp + 1)) * 0.7], R: [-Math.sin(t * sp) * amp + 0.05, -Math.max(0, Math.sin(t * sp + 1 + Math.PI)) * 0.7] });
  const ayun = (t, sp = 9, amp = 0.6) => ({ L: [0.3 - Math.sin(t * sp) * amp, -0.3], R: [0.3 + Math.sin(t * sp) * amp, -0.3] });

  function wajah(ctx, hx, hy, hr, f, o) {
    const turn = f.hadap || 0, ex = 0.072, ey = hy - 0.005, er = f.besarMata || 0.042;
    const look = f.lirik || [0, 0], kind = f.mata || 'normal';
    for (const side of [-1, 1]) {
      const x = hx + side * ex + turn * 0.06, y = ey, k = kind;
      ctx.lineWidth = 0.015; ctx.strokeStyle = INK; ctx.lineCap = 'round';
      if (k === 'sipit') { ctx.beginPath(); ctx.moveTo(x - side * 0.035, y - 0.03); ctx.lineTo(x + side * 0.03, y); ctx.lineTo(x - side * 0.035, y + 0.03); ctx.stroke(); continue; }
      if (k === 'senang') { ctx.beginPath(); ctx.arc(x, y + 0.015, 0.032, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); continue; }
      if (k === 'tidur') { line(ctx, x - 0.03, y + 0.005, x + 0.03, y + 0.005, 0.014); continue; }
      if (k === 'pusing') {
        ctx.beginPath(); const rot = (o.t || 0) * 9 * side;
        for (let a = 0; a < 14; a += 0.3) { const r = 0.004 + a * 0.0032; const px = x + Math.cos(a + rot) * r, py = y + Math.sin(a + rot) * r; a ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
        ctx.lineWidth = 0.011; ctx.stroke(); continue;
      }
      if (k === 'x') { line(ctx, x - 0.03, y - 0.03, x + 0.03, y + 0.03, 0.018); line(ctx, x + 0.03, y - 0.03, x - 0.03, y + 0.03, 0.018); continue; }
      const r = k === 'lebar' ? er * 1.3 : er, pr = k === 'lebar' ? r * 0.3 : (f.pupil || 0.45) * r, blink = f.kedip || 0;
      ctx.save();
      ellipse(ctx, x, y, r, r * (1 - blink * 0.92)); ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = 0.013; ctx.strokeStyle = INK; ctx.stroke();
      ellipse(ctx, x, y, r, r * (1 - blink * 0.92)); ctx.clip();
      const px = x + look[0] * r * 0.45, py = y + look[1] * r * 0.45;
      circle(ctx, px, py, pr); ctx.fillStyle = INK; ctx.fill();
      if (pr > 0.012) { circle(ctx, px - pr * 0.35, py - pr * 0.35, pr * 0.3); ctx.fillStyle = '#fff'; ctx.fill(); }
      if (k === 'malas' || k === 'setengah') { ctx.fillStyle = KULIT; ctx.fillRect(x - r - 0.01, y - r - 0.01, r * 2 + 0.02, r * (k === 'setengah' ? 0.9 : 1.05)); line(ctx, x - r, y - r * (k === 'setengah' ? 0.1 : -0.05), x + r, y - r * (k === 'setengah' ? 0.1 : -0.05), 0.014); }
      ctx.restore();
    }
    if (f.alis !== false) {
      const by = ey - 0.07 - (f.alisNaik || 0) * 0.03, ba = f.alisMiring || 0;
      for (const side of [-1, 1]) {
        const x = hx + side * ex + turn * 0.06;
        ctx.save(); ctx.translate(x, by); ctx.rotate(side * ba);
        ctx.beginPath(); ctx.moveTo(-0.03, 0.006); ctx.quadraticCurveTo(0, -0.01, 0.03, 0.006); ctx.lineWidth = 0.014; ctx.strokeStyle = INK; ctx.lineCap = 'round'; ctx.stroke(); ctx.restore();
      }
    }
    // mulut: bila sedang bicara (dari suara), mulut membuka sesuai keras-pelan suara
    const mx = hx + turn * 0.06, my = hy + 0.085;
    let m = f.mulut || 'senyum';
    const b = o.bicara;
    if (b && b.talking && b.open > 0.08) {
      const h = 0.012 + b.open * 0.04, w = 0.03 + (b.wide || 0) * 0.02;
      ellipse(ctx, mx, my + 0.005, w, h); fillStroke(ctx, '#6a2630', 0.012);
      return;
    }
    ctx.lineWidth = 0.014; ctx.strokeStyle = INK; ctx.lineCap = 'round';
    if (m === 'senyum') { ctx.beginPath(); ctx.arc(mx, my - 0.04, 0.045, 0.5, Math.PI - 0.5); ctx.stroke(); }
    else if (m === 'datar') line(ctx, mx - 0.03, my, mx + 0.03, my, 0.014);
    else if (m === 'sedih') { ctx.beginPath(); ctx.arc(mx, my + 0.04, 0.04, Math.PI + 0.6, -0.6); ctx.stroke(); }
    else if (m === 'licik') { ctx.beginPath(); ctx.moveTo(mx - 0.035, my + 0.005); ctx.quadraticCurveTo(mx + 0.01, my + 0.02, mx + 0.045, my - 0.02); ctx.stroke(); }
    else if (m === 'o') { ellipse(ctx, mx, my + 0.005, 0.02, 0.026); fillStroke(ctx, '#6a2630', 0.012); }
    else if (m === 'kucing') { ctx.beginPath(); ctx.arc(mx - 0.018, my - 0.01, 0.018, 0.2, Math.PI - 0.2); ctx.arc(mx + 0.018, my - 0.01, 0.018, 0.2, Math.PI - 0.2); ctx.stroke(); }
    else if (m === 'nyengir' || m === 'gigi') {
      const w = m === 'gigi' ? 0.06 : 0.058, h = m === 'gigi' ? 0.045 : 0.042;
      const mp = () => { ctx.beginPath(); if (m === 'nyengir') { ctx.moveTo(mx - w, my - 0.015); ctx.quadraticCurveTo(mx, my - 0.005, mx + w, my - 0.015); ctx.quadraticCurveTo(mx + w * 0.8, my + h * 1.5, mx, my + h * 1.3); ctx.quadraticCurveTo(mx - w * 0.8, my + h * 1.5, mx - w, my - 0.015); ctx.closePath(); } else ctx.roundRect(mx - (w / 2) * 1.4, my - h / 2, w * 1.4, h, 0.012); };
      mp(); ctx.fillStyle = m === 'nyengir' ? '#7a2630' : '#fff'; ctx.fill(); ctx.save(); mp(); ctx.clip();
      if (m === 'gigi') { line(ctx, mx - w, my, mx + w, my, 0.008); for (let i = -2; i <= 2; i++) line(ctx, mx + i * 0.017, my - h, mx + i * 0.017, my + h, 0.008); }
      else { ctx.fillStyle = '#fff'; ctx.fillRect(mx - w, my - 0.03, w * 2, 0.03); ellipse(ctx, mx, my + h * 1.25, w * 0.5, h * 0.45); ctx.fillStyle = '#e8707a'; ctx.fill(); }
      ctx.restore(); mp(); ctx.lineWidth = 0.013; ctx.strokeStyle = INK; ctx.stroke();
    }
  }

  // o: {x, y, s, hadap(1|-1), warna, pose, kaki, lengan:{L:[a1,a2]|{ik:[x,y]}}, wajah, bicara, condong, pantul, pipih,
  //     topi(ctx,hx,hy,hr), aksesori:'janggut'|'kumis'|'rambut', aksesoriWarna, pegang(ctx,sisi,tangan,sudut,side), alpha, bayangan}
  function tokoh(ctx, o) {
    const s = o.s || 400, flip = o.hadap || 1, lw = 0.019, limbW = 0.03;
    const pose = POSE[o.pose] || POSE.idle;
    ctx.save(); ctx.translate(o.x, o.y);
    if (o.alpha != null) ctx.globalAlpha = o.alpha;
    if (o.bayangan !== false) { ctx.save(); ctx.scale(s, s); ellipse(ctx, 0, 0, 0.2, 0.035); ctx.fillStyle = 'rgba(60,30,30,.2)'; ctx.fill(); ctx.restore(); }
    ctx.scale(s * flip, s * (o.pipih || 1)); ctx.rotate(o.condong || 0); ctx.translate(0, o.pantul || 0);
    const legs = o.kaki || pose.legs, arms = o.lengan || pose.arms, hipY = -0.3, shY = -0.535;
    for (const [k, side] of [['L', -1], ['R', 1]]) {
      const [a1, a2] = legs[k]; const p = limbPts(side * 0.055, hipY, side, a1, a2, 0.155, 0.155);
      ctx.beginPath(); ctx.moveTo(...p[0]); ctx.lineTo(...p[1]); ctx.lineTo(...p[2]); ctx.lineWidth = limbW; ctx.strokeStyle = INK; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke();
      ellipse(ctx, p[2][0] + side * 0.022, p[2][1] + 0.004, 0.042, 0.022, 0); ctx.fillStyle = INK; ctx.fill();
    }
    const tw = 0.25, tTop = -0.62, tBot = -0.27;
    const torso = () => { ctx.beginPath(); ctx.roundRect(-tw / 2, tTop, tw, tBot - tTop, [0.1, 0.1, 0.12, 0.12]); };
    const cols = WARNA[o.warna] || (Array.isArray(o.warna) ? o.warna : WARNA.terakota);
    torso(); ctx.fillStyle = cols[0]; ctx.fill();
    if (cols[1] !== cols[0]) { ctx.save(); torso(); ctx.clip(); ctx.fillStyle = cols[1]; for (let i = 0; i < 6; i++) ctx.fillRect(-tw, tTop + 0.035 + i * 0.07, tw * 2, 0.035); ctx.restore(); }
    if (o.baju) o.baju(ctx, torso, [-tw / 2, tTop, tw, tBot - tTop]);
    shadeShape(ctx, torso, 1, 0.16, 0.38, [-tw / 2, tTop, tw, tBot - tTop]);
    torso(); fillStroke(ctx, null, lw);
    for (const [k, side] of [['L', -1], ['R', 1]]) {
      const al = o.panjangLengan || 1; let a1, a2;
      if (arms[k].ik) [a1, a2] = ik(side, side * 0.1, shY, arms[k].ik[0], arms[k].ik[1], 0.14 * al, 0.13 * al, arms[k].tekuk || 1); else [a1, a2] = arms[k];
      const p = limbPts(side * 0.1, shY, side, a1, a2, 0.14 * al, 0.13 * al);
      ctx.beginPath(); ctx.moveTo(...p[0]); ctx.lineTo(...p[1]); ctx.lineTo(...p[2]); ctx.lineWidth = limbW; ctx.strokeStyle = INK; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke();
      if (o.pegang) o.pegang(ctx, k, p[2], p[3], side);
      circle(ctx, p[2][0], p[2][1], 0.03); ctx.fillStyle = INK; ctx.fill();
    }
    const hr = 0.19, hx = 0, hy = -0.765;
    ctx.save(); ctx.translate(hx, hy); ctx.rotate(o.miringKepala || 0); ctx.translate(-hx, -hy);
    circle(ctx, hx, hy, hr); ctx.fillStyle = o.kulit || KULIT; ctx.fill();
    ctx.save(); circle(ctx, hx, hy, hr); ctx.clip(); ctx.beginPath(); ctx.arc(hx, hy, hr + 0.01, 0, TAU); ctx.arc(hx - 0.045, hy - 0.04, hr, 0, TAU, true); ctx.fillStyle = KULIT_SH; ctx.fill(); ctx.restore();
    if (o.pipiMerah) { ellipse(ctx, hx - 0.1, hy + 0.06, 0.035, 0.02); ellipse(ctx, hx + 0.1, hy + 0.06, 0.035, 0.02); ctx.fillStyle = 'rgba(230,110,110,.35)'; ctx.fill(); }
    const aks = o.aksesori, ac = o.aksesoriWarna || '#f4f1ea';
    if (aks === 'janggut') { ctx.beginPath(); ctx.moveTo(hx - hr * 0.8, hy + 0.02); ctx.quadraticCurveTo(hx - hr * 0.6, hy + hr * 1.9, hx, hy + hr * 2.1); ctx.quadraticCurveTo(hx + hr * 0.6, hy + hr * 1.9, hx + hr * 0.8, hy + 0.02); ctx.quadraticCurveTo(hx, hy + hr * 0.75, hx - hr * 0.8, hy + 0.02); fillStroke(ctx, ac, lw); }
    if (aks === 'kumis') { ctx.beginPath(); ctx.ellipse(hx - 0.04, hy + 0.06, 0.045, 0.018, 0.2, 0, TAU); ctx.ellipse(hx + 0.04, hy + 0.06, 0.045, 0.018, -0.2, 0, TAU); fillStroke(ctx, ac === '#f4f1ea' ? '#4a3228' : ac, 0.01); }
    circle(ctx, hx, hy, hr); fillStroke(ctx, null, lw);
    if (aks === 'rambut') { ctx.beginPath(); ctx.arc(hx, hy, hr + 0.01, Math.PI * 1.05, Math.PI * 1.95); ctx.quadraticCurveTo(hx, hy - hr * 0.55, hx - hr * 0.98, hy - hr * 0.2); fillStroke(ctx, ac === '#f4f1ea' ? '#3b2a24' : ac, lw); }
    if (o.topi) o.topi(ctx, hx, hy, hr, INK);
    wajah(ctx, hx, hy, hr, o.wajah || {}, o);
    const nama = o.nama || (o.bicara && o.bicara.who);
    if (nama) catatKepala(ctx, String(nama), hx, hy - hr * (o.topi ? 1.9 : 1.15), hr);
    ctx.restore(); ctx.restore();
  }

  // posisi kepala tiap tokoh di layar (piksel kanvas) pada bingkai ini → balon dialog di atas kepala pembicara
  const KEPALA = {}; let BINGKAI = 0;
  function catatKepala(ctx, nama, x, y, r) {
    const m = ctx.getTransform();
    KEPALA[nama.toLowerCase()] = { x: m.a * x + m.c * y + m.e, y: m.b * x + m.d * y + m.f, r: r * Math.hypot(m.a, m.b), fr: BINGKAI };
  }

  // gerak bibir dari suara kita (out/voice.json): Stick.mulut(VO, t, 'id') → {open, wide, talking}
  const mulut = (VO, t, who) => Object.assign({}, VO && Subs && Subs.mouth ? Subs.mouth(VO, t, who) : { open: 0, wide: 0, talking: false }, { who });

  // ---------- kamera berlapis (parallax) ----------
  // cam: {x, y, z, r} = titik dunia di tengah layar. kedalaman 0 = jauh (langit), 1 = depan.
  function kamera(ctx, cam, kedalaman = 1) {
    const cw = W(), ch = H();
    ctx.setTransform(G.scale || 1, 0, 0, G.scale || 1, 0, 0);
    const z = 1 + ((cam.z || 1) - 1) * kedalaman;
    ctx.translate(cw / 2, ch / 2); ctx.rotate((cam.r || 0) * kedalaman); ctx.scale(z, z);
    ctx.translate(-(cw / 2 + ((cam.x ?? cw / 2) - cw / 2) * kedalaman), -(ch / 2 + ((cam.y ?? ch / 2) - ch / 2) * kedalaman));
  }
  const goyang = (t, a = 4) => shake(t * 0.35, a, 1, 2);

  // ---------- KAMERA BERJALAN (Bos 2026-11-22: "seperti kameramen yang memegang kamera, bukan cut-cut") ----------
  // Stick.jalurKamera(t, JALUR, {goyang:5}) → cam {x, y, z, r, kabur}. JALUR = titik tujuan kamera di SATU dunia:
  //   [{t: 0, x, y, z: 1.1}, {t: VO.lines[2].t, x, y, z: 1.6, gerak: 0.6}, ...]  (t = saat kamera TIBA; gerak = lama perjalanan)
  // Antartitik kamera berjalan dengan percepatan-perlambatan + sedikit kebablasan lalu mantap (seperti orang), saat diam
  // kamera tetap "bernapas" (dorong pelan + goyang tangan). `kabur` 0..1 = kecepatan → pakai untuk blur gerak bila mau.
  function jalurKamera(t, J, o = {}) {
    const g = o.goyang ?? 5;
    if (!Array.isArray(J) || !J.length) J = [{ t: 0, x: W() / 2, y: H() / 2, z: 1 }];
    J = J.filter((p) => p && isFinite(p.x) && isFinite(p.y) && isFinite(p.t)); if (!J.length) J = [{ t: 0, x: W() / 2, y: H() / 2, z: 1 }];
    let a = J[0], b = null;
    for (let i = 1; i < J.length; i++) { if (t < J[i].t) { b = J[i]; break; } a = J[i]; }
    let x = a.x, y = a.y, z = a.z ?? 1, r = a.r ?? 0, kabur = 0;
    const tiba = J.indexOf(a) > 0 ? a.t : 0, sejak = Math.max(0, t - tiba);
    z *= 1 + Math.min(0.06, sejak * 0.012);                        // dorong pelan selama menahan
    if (b) {
      const lama = b.gerak ?? 0.55, m = b.t - lama;
      if (t > m) {
        const u = clamp((t - m) / lama), e = u < 1 ? 1 - Math.pow(1 - u, 3) * (1 - 0.9 * u) : 1;   // cepat lalu mengendap
        const os = Math.sin(u * Math.PI) * 0.06 * (1 - u);            // sedikit kebablasan
        x = lerp(x, b.x, e + os); y = lerp(y, b.y, e + os); z = lerp(z, b.z ?? 1, ease(u)); r = lerp(r, b.r ?? 0, ease(u));
        kabur = Math.sin(u * Math.PI) * Math.min(1, Math.hypot(b.x - a.x, b.y - a.y) / 600);
      }
    }
    const n1 = noise1(t * 0.9, 3), n2 = noise1(t * 0.9 + 40, 7), n3 = noise1(t * 0.6 + 90, 11);
    const sk = shake(t, g * 0.25, 2.3, 5);
    return { x: x + n1 * g + sk[0], y: y + n2 * g * 0.8 + sk[1], z, r: r + n3 * 0.006, kabur };
  }

  // ---------- compositor: potong, whip (blur gerak sub-bingkai), coretan ----------
  // Blur gerak (HyperFrames motion-blur.mdx, Apache-2.0 — diadaptasi): rata-rata beberapa sampel posisi sepanjang
  // "rana" 2/3 bingkai, hanya saat bergerak cepat. Whip: kedua adegan pada SATU pita, B tepat satu lebar layar di
  // sebelahnya; pita bergeser dengan power3.inOut, blur horizontal memuncak di tengah, tajam di kedua ujung.
  let BUF = null, BUF2 = null;
  const p3io = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
  function kanvas(ctx, nama) {
    const cw = ctx.canvas.width, chh = ctx.canvas.height;
    let c = nama === 1 ? BUF : BUF2;
    if (!c) { c = G.makeCanvas(cw, chh); if (nama === 1) BUF = c; else BUF2 = c; }
    if (c.width !== cw || c.height !== chh) { c.width = cw; c.height = chh; }
    return c;
  }
  function lukisKe(c, shot, lt, t) {
    const b = c.getContext('2d'), sc = G.scale || 1;
    b.setTransform(sc, 0, 0, sc, 0, 0); b.globalAlpha = 1; b.globalCompositeOperation = 'source-over'; b.fillStyle = '#050508'; b.fillRect(0, 0, W(), H());
    b.save(); shot.draw(b, lt, t); b.restore();
  }
  // tr per adegan: 'cut' (potong keras) | 'whip' (pindah tempat/waktu) | 'coret' (pergantian babak)
  function adegan(ctx, t, SHOTS, { whip = 0.45, coret = 1.1 } = {}) {
    let i = SHOTS.findIndex((s) => t >= s.start && t < s.end); if (i < 0) i = t < SHOTS[0].start ? 0 : SHOTS.length - 1;
    const s = SHOTS[i], prev = SHOTS[i - 1], next = SHOTS[i + 1];
    // whip di sekitar batas s.end (keluar) atau s.start (masuk); u 0..1 sepanjang whip, potongan di tengah (u = .5)
    let u = null, A = null, B = null;
    if (s.tr === 'whip' && next && t > s.end - whip / 2) { u = 0.5 + (t - s.end) / whip; A = s; B = next; }
    if (prev && prev.tr === 'whip' && t < s.start + whip / 2) { u = 0.5 + (t - s.start) / whip; A = prev; B = s; }
    if (u !== null) {
      u = clamp(u);
      const ca = kanvas(ctx, 1), cb = kanvas(ctx, 2), cw = ctx.canvas.width;
      lukisKe(ca, A, t - A.start, t); lukisKe(cb, B, t - B.start, t);
      const geser = p3io(u) * cw;                                        // posisi pita (px kanvas)
      const kec = Math.abs(p3io(clamp(u + 0.01)) - p3io(clamp(u - 0.01))) / 0.02;   // kecepatan relatif
      const blur = Math.min(0.06 * cw, kec * 0.045 * cw);              // memuncak di tengah
      const n = blur > 2 ? 12 : 1;
      ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
      for (let k = 0; k < n; k++) {
        const off = n > 1 ? (k / (n - 1) - 0.5) * blur : 0, x = -geser + off;
        ctx.globalAlpha = 1 / (k + 1);                                    // rata-rata berjalan = blur sungguhan
        ctx.drawImage(ca, x, 0); ctx.drawImage(cb, x + cw, 0);
      }
      ctx.restore();
      return i;
    }
    // coretan: pita zigzag menutup layar, potong di bawahnya, lalu terhapus ke arah lain (HyperFrames hw-scribble, diadaptasi)
    let v = null;
    if (s.tr === 'coret' && next && t > s.end - coret / 2) v = 0.5 + (t - s.end) / coret;
    if (prev && prev.tr === 'coret' && t < s.start + coret / 2) v = 0.5 + (t - s.start) / coret;
    ctx.save(); s.draw(ctx, t - s.start, t); ctx.restore();
    if (v !== null) coretan(ctx, clamp(v), s.warnaCoret || prev?.warnaCoret);
    return i;
  }
  function coretan(ctx, v, warna = '#d4664a') {
    const cw = W(), ch = H(), N = 7, bh = ch / N;
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = warna; ctx.lineWidth = bh * 0.85;
    for (let b = 0; b < N; b++) {
      const masuk = clamp((v / 0.5 - b * 0.04 / 0.55) / 1), keluar = clamp(((v - 0.5) / 0.5 - b * 0.04 / 0.55) / 1);
      const a0 = keluar > 0 ? easeIn(keluar) : 0, a1 = easeIn(masuk);
      if (a1 <= a0) continue;
      const y = bh * (b + 0.5), dir = b % 2 ? -1 : 1;
      const x0 = dir > 0 ? -cw * 0.1 : cw * 1.1, x1 = dir > 0 ? cw * 1.1 : -cw * 0.1;
      ctx.beginPath(); ctx.moveTo(lerp(x0, x1, a0), y + Math.sin(b * 3.1) * bh * 0.08); ctx.lineTo(lerp(x0, x1, a1), y - Math.sin(b * 2.3) * bh * 0.08); ctx.stroke();
    }
    if (v > 0.36 && v < 0.64) { ctx.globalAlpha = 1; ctx.fillStyle = warna; ctx.fillRect(-10, -10, cw + 20, ch + 20); }   // penahan padat di potongan
    ctx.restore();
  }

  // ---------- guncangan kamera: 3 oktaf per sumbu, seed & fase sendiri (angka dari preset sinematik umum) ----------
  const PROFIL_GUNCANG = { ringan: [[7, 0.15], [4, 0.8], [1, 1.2]], sedang: [[10, 0.3], [6, 1.6], [2, 3]], kuat: [[16, 0.6], [10, 3.2], [4, 6]] };
  function noise1(x, seed) { const i = Math.floor(x), f = x - i, s = (n) => { const v = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; }; const e = f * f * f * (f * (f * 6 - 15) + 10); return lerp(s(i), s(i + 1), e); }
  // Stick.guncang(lt, t0, 'sedang'|kuat px, lama) → [dx, dy, putar]; meluruh setelah t0
  function guncang(lt, t0 = 0, profil = 'sedang', lama = 0.45) {
    const u = (lt - t0) / lama; if (u < 0 || u > 1) return [0, 0, 0];
    const P = typeof profil === 'number' ? [[profil, 2.4], [profil * 0.5, 5], [profil * 0.2, 9]] : PROFIL_GUNCANG[profil] || PROFIL_GUNCANG.sedang;
    const decay = (1 - u) * (1 - u), sum = (seed, off) => P.reduce((a, [amp, hz], k) => a + amp * noise1(lt * hz * 6 + off + k * 17, seed + k), 0);
    return [sum(11, 0) * decay * 2.2, sum(29, 5.3) * decay * 2.2, sum(47, 9.1) * decay * 0.0015];
  }

  // ---------- akting: ancang-ancang → tertekan → ekspresi baru → mengendap ----------
  // Stick.reaksi(lt, t0) → {pipih, pantul, berganti(bool), miring} — pakai di saat emosi berubah (kaget, sadar, senang)
  function reaksi(lt, t0) {
    const d = lt - t0;
    if (d < -0.08 || d > 0.6) return { pipih: 1, pantul: 0, berganti: d >= 0, miring: 0 };
    if (d < 0) return { pipih: 1.04, pantul: 0.01, berganti: false, miring: -0.04 };                // ancang-ancang
    if (d < 0.1) return { pipih: 0.86, pantul: 0, berganti: true, miring: 0.03 };                    // tertekan
    const e = (d - 0.1) / 0.5;
    return { pipih: 1 + 0.08 * Math.sin(e * Math.PI) * (1 - e), pantul: -0.04 * Math.sin(e * Math.PI) * (1 - e), berganti: true, miring: 0.02 * (1 - e) };
  }
  // keadaan berkunci: Stick.keadaan(lt, [[0,'normal'],[1.4,'kaget']]) → nama keadaan saat ini
  const keadaan = (lt, kunci) => kunci.reduce((a, [tt, v]) => (lt >= tt ? v : a), kunci[0][1]);
  // kepala memimpin: badan menyusul 0.08 dtk → pakai Stick.tunda(lt, 0.08) untuk badan, lt untuk kepala/mata

  // ---------- gaya tangan: garis bergetar, panah, lingkaran, garis bawah (HyperFrames hw-*, diadaptasi) ----------
  // getar per 3 bingkai (12 fps), ber-seed: Stick.getar(t, seed, 'tenang'|'hidup') → [dx, dy, rot]
  function getar(t, seed = 1, mode = 'tenang') {
    const f = Math.floor(t * 10), [px, deg] = mode === 'hidup' ? [2.6, 0.9] : [1.6, 0.5];
    const h = (n) => { const v = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; };
    return [h(f) * px, h(f + 91) * px, (h(f + 33) * deg * Math.PI) / 180];
  }
  // garis tangan yang tergambar sepanjang u (0..1), melambat di tikungan
  function garisTangan(ctx, pts, u, { lw = 8, warna = INK, seed = 1, t = 0 } = {}) {
    if (u <= 0 || pts.length < 2) return;
    const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const target = L[L.length - 1] * easeOut(clamp(u)), [gx, gy] = getar(t, seed);
    ctx.save(); ctx.translate(gx, gy); ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) {
      if (L[i] <= target) ctx.lineTo(pts[i][0], pts[i][1]);
      else { const k = (target - L[i - 1]) / (L[i] - L[i - 1]); ctx.lineTo(lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)); break; }
    }
    ctx.lineWidth = lw; ctx.strokeStyle = warna; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke(); ctx.restore();
  }
  function panah(ctx, x0, y0, x1, y1, u, o = {}) {
    const mx = (x0 + x1) / 2 - (y1 - y0) * 0.2, my = (y0 + y1) / 2 + (x1 - x0) * 0.2, pts = [];
    for (let i = 0; i <= 24; i++) { const s = i / 24; pts.push([(1 - s) * (1 - s) * x0 + 2 * (1 - s) * s * mx + s * s * x1, (1 - s) * (1 - s) * y0 + 2 * (1 - s) * s * my + s * s * y1]); }
    garisTangan(ctx, pts, u * 1.15, o);
    if (u > 0.85) { const a = Math.atan2(y1 - my, x1 - mx), k = (o.lw || 8) * 3.2; garisTangan(ctx, [[x1 - Math.cos(a - 0.5) * k, y1 - Math.sin(a - 0.5) * k], [x1, y1], [x1 - Math.cos(a + 0.5) * k, y1 - Math.sin(a + 0.5) * k]], (u - 0.85) / 0.15, o); }
  }
  function lingkari(ctx, x, y, rx, ry, u, o = {}) {
    const pts = []; for (let i = 0; i <= 40; i++) { const a = -2.2 + (i / 40) * TAU * 1.08; pts.push([x + Math.cos(a) * rx * (1 + i * 0.002), y + Math.sin(a) * ry]); }
    garisTangan(ctx, pts, u, { warna: '#d4664a', lw: 9, ...o });
  }
  function garisBawah(ctx, x0, x1, y, u, o = {}) { garisTangan(ctx, [[x0, y], [lerp(x0, x1, 0.5), y + 6], [x1, y - 2]], u, { warna: '#d4664a', lw: 10, ...o }); }

  // ---------- foto arsip: tampilan film lama untuk FOTO ASLI (di overlay) ----------
  // Stick.fotoArsip(ctx, img, lt, {x, y, w, h, zoom:[1,1.12], geser:[0,0.03], bingkai:true, miring:-1.2})
  let GRAIN = null;
  function teksturButir() {
    if (GRAIN) return GRAIN; GRAIN = [];
    for (let k = 0; k < 4; k++) { const c = G.makeCanvas(256, 256), g = c.getContext('2d'), d = g.createImageData(256, 256), R = rng(k + 21);
      for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (R() - 0.5) * 140; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); GRAIN.push(c); }
    return GRAIN;
  }
  function fotoArsip(ctx, img, lt, o = {}) {
    if (!img) return;
    const x = o.x ?? 0, y = o.y ?? 0, w = o.w ?? W(), h = o.h ?? H(), bingkai = !!o.bingkai;
    const dur = o.dur || 4, u = clamp(lt / dur), z = lerp((o.zoom || [1, 1.12])[0], (o.zoom || [1, 1.12])[1], ease(u));
    const gs = o.geser || [0, 0.03], short = Math.min(w, h);
    const weave = [noise1(lt * 6, 3) * short * 0.0015, noise1(lt * 6, 8) * short * 0.0015], rot = noise1(lt * 5, 13) * 0.0005;
    const flick = 1 + 0.03 * Math.sin(lt * TAU / (0.45 + 0.35 * ((Math.floor(lt / 0.6) * 7) % 5) / 5));
    ctx.save();
    if (bingkai) { const [gx, gy, gr] = getar(lt, 5); ctx.translate(x + w / 2 + gx, y + h / 2 + gy); ctx.rotate(((o.miring ?? -1.2) * Math.PI) / 180 + gr); ctx.translate(-(x + w / 2), -(y + h / 2)); }
    ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    const s = Math.max(w / img.width, h / img.height) * z * 1.01, iw = img.width * s, ih = img.height * s;
    ctx.translate(x + w / 2 + weave[0] + gs[0] * w * (u - 0.5), y + h / 2 + weave[1] + gs[1] * h * (u - 0.5)); ctx.rotate(rot);
    ctx.filter = `brightness(${flick.toFixed(3)}) contrast(1.04) saturate(0.9)`;
    ctx.drawImage(img, -iw / 2, -ih / 2, iw, ih); ctx.filter = 'none';
    ctx.setTransform(G.scale || 1, 0, 0, G.scale || 1, 0, 0);
    const T = teksturButir()[Math.floor(lt * 30) % 4]; ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.1;
    for (let yy = y; yy < y + h; yy += 256) for (let xx = x; xx < x + w; xx += 256) ctx.drawImage(T, xx, yy);
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
    const vg = ctx.createRadialGradient(x + w / 2, y + h / 2, short * 0.35, x + w / 2, y + h / 2, Math.hypot(w, h) * 0.6);
    vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(20,10,5,0.32)'); ctx.fillStyle = vg; ctx.fillRect(x, y, w, h);
    ctx.restore();
    // label & disclaimer (keputusan Bos 2026-11-21: foto yang tidak persis WAJIB diberi tulisan "foto ilustrasi")
    const catat = [o.label, o.ilustrasi ? (o.bahasa === 'en' ? 'Illustrative photo, not the actual one' : 'Foto ilustrasi, bukan foto asli') : ''].filter(Boolean);
    if (catat.length && lt > 0.15) {
      ctx.save(); const fam = G.fonts?.display || 'sans-serif', sz = Math.max(22, Math.round(Math.min(w, H()) * 0.026));
      ctx.globalAlpha = clamp((lt - 0.15) / 0.3); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      let yy = y + (bingkai ? 30 : Math.max(60, H() * 0.17)) ;
      for (let i = 0; i < catat.length; i++) {
        const kecil = i > 0, s2 = kecil ? Math.round(sz * 0.82) : sz;
        ctx.font = `${kecil ? 600 : 700} ${s2}px ${fam}`;
        const tw = ctx.measureText(catat[i]).width, xx = x + (bingkai ? 24 : 40);
        ctx.fillStyle = kecil ? 'rgba(242,193,78,0.92)' : 'rgba(20,14,16,0.62)'; ctx.beginPath(); ctx.roundRect(xx - 14, yy - s2 * 0.75, tw + 28, s2 * 1.5, s2 * 0.75); ctx.fill();
        ctx.fillStyle = kecil ? '#2a2024' : '#fff'; ctx.fillText(catat[i], xx, yy);
        yy += s2 * 1.75;
      }
      ctx.restore();
    }
    if (bingkai) {
      ctx.save(); const [gx, gy, gr] = getar(lt, 5); ctx.translate(x + w / 2 + gx, y + h / 2 + gy); ctx.rotate(((o.miring ?? -1.2) * Math.PI) / 180 + gr); ctx.translate(-(x + w / 2), -(y + h / 2));
      ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.strokeRect(x, y, w, h);
      ctx.lineWidth = 5; ctx.strokeStyle = '#f4ead6'; ctx.strokeRect(x + 10, y + 10, w - 20, h - 20); ctx.restore();
    }
  }

  // ---------- angka berhitung: sine.inOut ± 1.4 dtk, mendarat lalu berdenyut kecil, lalu diam ----------
  // Stick.hitung(lt, t0, dari, ke, {dur:1.4}) → {nilai, skala}
  function hitung(lt, t0, dari, ke, { dur = 1.4 } = {}) {
    const u = clamp((lt - t0) / dur), e = -(Math.cos(Math.PI * u) - 1) / 2;
    const nilai = Math.round(lerp(dari, ke, e)), d = lt - t0 - dur;
    const skala = d > 0 && d < 0.33 ? 1 + 0.07 * Math.sin((d / 0.33) * Math.PI) : 1;
    return { nilai, skala };
  }

  // ---------- caption karaoke bawaan (aturan sudah tertanam: tidak bisa salah ukuran/zona) ----------
  // Stick.caption(ctx, t, VO, {tekan:['kata'], foto:bool, aksen:'#f2c14e', font}) — panggil di overlay
  function potongCaption(VO, maxKata) {
    const out = [];
    for (const L of VO.lines || []) {
      const ws = L.words || []; let cur = null;
      ws.forEach((w, i) => {
        const prev = ws[i - 1];
        const brk = !cur || cur.words.length >= maxKata || (prev && /[.,?!;:]$/.test(prev.w));
        if (brk) { cur = { words: [w], s: w.t, e: w.end }; out.push(cur); } else { cur.words.push(w); cur.e = w.end; }
      });
    }
    out.forEach((c, i) => { const n = out[i + 1]; c.e = n && n.s - c.e < 0.5 ? n.s : c.e + 0.25; });
    return out;
  }
  const CAP_CACHE = new WeakMap();
  const kunciKata = (w) => String(w).toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
  function potongan(VO, maxKata) {
    let chunks = CAP_CACHE.get(VO) || {};
    if (!chunks[maxKata]) { chunks[maxKata] = potongCaption(VO, maxKata); CAP_CACHE.set(VO, chunks); }
    return chunks[maxKata];
  }
  // Bos 2026-11-24: subtitle narator TIDAK besar di tengah — pita kecil di bawah seperti video panjang (9:16 & 16:9);
  // kalimat tokoh tampil sebagai BALON DIALOG di atas kepala tokoh yang bicara (posisi dari Stick.tokoh bingkai ini).
  function caption(ctx, t, VO, o = {}) {
    if (!VO) return;
    const fr = BINGKAI; BINGKAI++;
    const wide = W() / H() > 1.2;
    const baris = (VO.lines || []).find((L) => t >= L.t - 0.05 && t < (L.end ?? L.t) + 0.35);
    const who = baris && baris.who ? String(baris.who).toLowerCase() : 'narator';
    const kp = who !== 'narator' && !o.foto ? KEPALA[who] : null;
    const tekan = (o.tekan || []).map(kunciKata);
    const fam = o.font || G.fonts?.display || 'sans-serif', aksen = o.aksen || '#f2c14e';
    const bersih = (x) => String(x).replace(/[–—]/g, ' ');
    if (kp && kp.fr === fr) {   // ---- balon dialog
      const c = potongan(VO, 7).find((c) => t >= c.s && t < c.e); if (!c) return;
      const inv = ctx.getTransform().inverse(), hx = inv.a * kp.x + inv.c * kp.y + inv.e, hy = inv.b * kp.x + inv.d * kp.y + inv.f;
      const size = wide ? 42 : 48, maxW = wide ? 640 : 600, padX = size * 0.6, padY = size * 0.45, lh = size * 1.18;
      ctx.save(); ctx.font = `800 ${size}px ${fam}`;
      const rows = [[]]; let lebar = 0;
      for (const w of c.words) {
        const r = rows[rows.length - 1], uji = [...r, w].map((x) => bersih(x.w)).join(' ');
        if (r.length && ctx.measureText(uji).width > maxW) rows.push([w]); else r.push(w);
      }
      for (const r of rows) lebar = Math.max(lebar, ctx.measureText(r.map((x) => bersih(x.w)).join(' ')).width);
      const bw = lebar + padX * 2, bh = rows.length * lh + padY * 2, tepi = 40, atas = wide ? 40 : 300;
      const k = clamp((t - c.s) / 0.14), sc = 0.85 + 0.15 * easeOut(k);
      let bx = clamp(hx - bw / 2, tepi, W() - tepi - bw), by = hy - 28 - bh;
      if (by < atas) by = atas;
      const ekorX = clamp(hx, bx + 40, bx + bw - 40), ekorY = Math.min(hy - 6, by + bh + 34);
      ctx.translate(ekorX, by + bh); ctx.scale(sc, sc); ctx.translate(-ekorX, -(by + bh));
      ctx.lineJoin = 'round'; ctx.lineWidth = 6; ctx.strokeStyle = '#1b1416'; ctx.fillStyle = '#fffaf0';
      ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, Math.min(34, bh / 2));
      ctx.moveTo(ekorX - 22, by + bh - 1); ctx.lineTo(ekorX + (hx > ekorX ? 10 : -10), ekorY); ctx.lineTo(ekorX + 22, by + bh - 1);
      ctx.stroke(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(ekorX - 19, by + bh - 4); ctx.lineTo(ekorX + 19, by + bh - 4); ctx.lineWidth = 8; ctx.strokeStyle = '#fffaf0'; ctx.stroke();
      ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
      rows.forEach((r, i) => {
        const txt = r.map((x) => bersih(x.w)).join(' '); let x = bx + (bw - ctx.measureText(txt).width) / 2;
        const y = by + padY + lh * (i + 0.5);
        for (const w of r) {
          const on = t >= w.t && t < Math.max(w.end, w.t + 0.12), em = tekan.includes(kunciKata(w.w));
          ctx.fillStyle = em ? '#c2452d' : on ? '#1b1416' : 'rgba(27,20,22,0.72)';
          ctx.fillText(bersih(w.w), x, y); x += ctx.measureText(bersih(w.w) + ' ').width;
        }
      });
      ctx.restore();
      return;
    }
    // ---- subtitle narator (dan tokoh yang tidak tampil di layar): kecil, bawah, frasa pendek
    const maxKata = o.maxKata > 1 ? o.maxKata : 5;
    const c = potongan(VO, maxKata).find((c) => t >= c.s && t < c.e); if (!c) return;
    const maxW = wide ? 1400 : 900, base = wide ? 56 : 54, min = wide ? 34 : 34;
    let size = base; const ukur = (sz) => { ctx.font = `700 ${sz}px ${fam}`; return c.words.reduce((a, w) => a + ctx.measureText(bersih(w.w) + ' ').width, 0) - ctx.measureText(' ').width; };
    while (size > min && ukur(size) > maxW) size -= 2;
    const total = ukur(size), y = wide ? H() - 110 : 1185;   // 9:16: di bawah kaki tokoh, tepi bawah tetap di zona aman (≤ 1248)
    const k = clamp((t - c.s) / 0.12);
    ctx.save(); ctx.globalAlpha = 0.4 + 0.6 * easeOut(k); ctx.translate(W() / 2, y);
    ctx.fillStyle = 'rgba(0,0,0,0.42)'; ctx.beginPath(); ctx.roundRect(-total / 2 - 22, -size * 0.72, total + 44, size * 1.44, 14); ctx.fill();
    ctx.globalAlpha = 1;
    let x = -total / 2; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
    for (const w of c.words) {
      const on = t >= w.t && t < Math.max(w.end, w.t + 0.12), em = tekan.includes(kunciKata(w.w));
      ctx.font = `700 ${size}px ${fam}`;
      const txt = bersih(w.w), tw = ctx.measureText(txt + ' ').width;
      ctx.lineWidth = size * 0.12; ctx.strokeStyle = '#1b1416'; ctx.strokeText(txt, x, 0);
      ctx.fillStyle = em ? aksen : on ? '#ffffff' : 'rgba(255,255,255,0.82)'; ctx.fillText(txt, x, 0);
      x += tw;
    }
    ctx.restore();
  }
  // teks hook besar di 2 dtk pertama (mendarat lalu diam, tanpa pantul)
  function hook(ctx, t, teksHook, o = {}) {
    if (!teksHook || t > 2.3) return;
    const a = clamp(t / 0.25) * (1 - clamp((t - 2.0) / 0.3)), wide = W() / H() > 1.2;
    const fam = o.font || G.fonts?.display || 'sans-serif'; let size = wide ? 92 : 104;
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const kata = String(teksHook).split(' '), baris = []; let cur = '';
    ctx.font = `900 ${size}px ${fam}`;
    for (const w of kata) { const c2 = cur ? cur + ' ' + w : w; if (ctx.measureText(c2).width > (wide ? 1500 : 900) && cur) { baris.push(cur); cur = w; } else cur = c2; }
    baris.push(cur);
    const y0 = (wide ? 260 : 420) + (1 - easeOut(clamp(t / 0.4))) * 30;
    baris.forEach((b, i) => { ctx.lineWidth = size * 0.18; ctx.strokeStyle = '#1b1416'; ctx.strokeText(b, W() / 2, y0 + i * size * 1.1); ctx.fillStyle = i === baris.length - 1 ? '#f2c14e' : '#fff'; ctx.fillText(b, W() / 2, y0 + i * size * 1.1); });
    ctx.restore();
  }

  // ---------- latar & efek kecil ----------
  function langit(ctx, atas = LATAR.langitAtas, bawah = LATAR.langitBawah, y0 = -400, y1 = 1100) { const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, atas); g.addColorStop(1, bawah); ctx.fillStyle = g; ctx.fillRect(-2000, y0 - 2000, 6000, y1 - y0 + 6000); }
  function matahari(ctx, x, y, r, t, kuat = 1) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(t * 0.15); ctx.fillStyle = `rgba(255,236,170,${0.35 * kuat})`;
    for (let i = 0; i < 12; i++) { ctx.rotate(TAU / 12); ctx.beginPath(); ctx.moveTo(-r * 0.18, r * 1.2); ctx.lineTo(r * 0.18, r * 1.2); ctx.lineTo(0, r * 1.75); ctx.fill(); }
    ctx.restore(); circle(ctx, x, y, r); fillStroke(ctx, '#f6d77a', r * 0.06);
  }
  function awanBentuk(ctx, x, y, s, seed) {
    const r = rng(seed); ctx.beginPath();
    for (const [bx, by, br] of [[-1.1, 0.15, 0.45], [-0.55, -0.2, 0.62], [0.1, -0.38, 0.72], [0.75, -0.12, 0.55], [1.2, 0.18, 0.4]]) { const k = 0.85 + r() * 0.3; ctx.moveTo(x + (bx + br * k) * s, y + by * s); ctx.arc(x + bx * s, y + by * s, br * k * s, 0, TAU); }
    ctx.rect(x - 1.3 * s, y + 0.05 * s, 2.6 * s, 0.4 * s);
  }
  function awan(ctx, x, y, s, seed = 1, alpha = 1) {
    ctx.save(); ctx.globalAlpha = alpha;
    awanBentuk(ctx, x, y, s, seed); ctx.lineWidth = Math.max(3, s * 0.05); ctx.strokeStyle = INK; ctx.stroke();
    awanBentuk(ctx, x, y, s, seed); ctx.fillStyle = '#fbf6ec'; ctx.fill();
    ctx.save(); awanBentuk(ctx, x, y, s, seed); ctx.clip(); ctx.fillStyle = '#e7dccb'; ctx.fillRect(x - 1.5 * s, y + 0.12 * s, 3 * s, 0.5 * s); ctx.restore();
    ctx.restore();
  }
  function asap(ctx, x, y, r, col = '#f1ead9', seed = 3, alpha = 1) {
    if (alpha <= 0) return; const R = rng(seed); ctx.save(); ctx.globalAlpha = alpha; const blobs = [];
    for (let i = 0; i < 6; i++) { const a = R() * TAU, d = r * (0.3 + R() * 0.5); blobs.push([x + Math.cos(a) * d, y + Math.sin(a) * d * 0.7, r * (0.35 + R() * 0.3)]); }
    ctx.beginPath(); blobs.forEach((b) => { ctx.moveTo(b[0] + b[2], b[1]); ctx.arc(b[0], b[1], b[2], 0, TAU); }); ctx.lineWidth = r * 0.12; ctx.strokeStyle = INK; ctx.stroke();
    ctx.beginPath(); blobs.forEach((b) => { ctx.moveTo(b[0] + b[2], b[1]); ctx.arc(b[0], b[1], b[2], 0, TAU); }); ctx.fillStyle = col; ctx.fill();
    ctx.restore();
  }
  function ledakan(ctx, x, y, r, n = 11, fill = '#f2c14e', seed = 5, inner = 0.55) {
    const R = rng(seed), pts = [];
    for (let i = 0; i < n * 2; i++) { const a = (i / (n * 2)) * TAU, rr = i % 2 ? r * inner * (0.85 + R() * 0.3) : r * (0.8 + R() * 0.4); pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]); }
    path(ctx, pts); fillStroke(ctx, fill, r * 0.07);
  }
  function bintang(ctx, x, y, r, rot = 0, fill = '#f2d06b') { const pts = []; for (let i = 0; i < 10; i++) { const a = rot - Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]); } path(ctx, pts); fillStroke(ctx, fill, r * 0.18); }
  function kilau(ctx, x, y, r, a = 1) {
    if (a <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.beginPath();
    ctx.moveTo(x, y - r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.quadraticCurveTo(x, y, x, y + r); ctx.quadraticCurveTo(x, y, x - r, y); ctx.quadraticCurveTo(x, y, x, y - r);
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = r * 0.08; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore();
  }
  function keringat(ctx, x, y, s, a = 1) {
    ctx.save(); ctx.globalAlpha = a; ctx.beginPath(); ctx.moveTo(x, y - s); ctx.quadraticCurveTo(x + s * 0.7, y, x, y + s * 0.55); ctx.quadraticCurveTo(x - s * 0.7, y, x, y - s);
    fillStroke(ctx, '#9fd3e8', s * 0.16); ctx.restore();
  }
  // benturan: ledakan kuning + kilat putih singkat (pakai Stick.guncang untuk kamera)
  function dentum(ctx, x, y, r, lt, t0 = 0) {
    const u = (lt - t0) / 0.45; if (u < 0 || u > 1) return;
    ledakan(ctx, x, y, r * backOut(clamp(u * 2.2)), 12, '#f2c14e', 9);
    if (u < 0.15) { ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 0.55 * (1 - u / 0.15); ctx.fillStyle = '#fff8e6'; ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height); ctx.restore(); }
  }
  function teks(ctx, str, x, y, size, fill = '#fff', stroke = INK, sw = 0, weight = 800, align = 'center') {
    ctx.font = `${weight} ${size}px ${G.fonts?.display || 'sans-serif'}`; ctx.textAlign = align; ctx.textBaseline = 'middle';
    if (sw) { ctx.lineWidth = sw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.strokeText(str, x, y); }
    ctx.fillStyle = fill; ctx.fillText(str, x, y);
  }
  // benda dengan garis tinta tebal + bayangan sisi (gaya kartun): Stick.benda(ctx, ()=>{ctx.beginPath(); ...}, '#d4664a', 7, bbox)
  function benda(ctx, bentuk, warna, lw = 7, bbox = null) { bentuk(); ctx.fillStyle = warna; ctx.fill(); if (bbox) shadeShape(ctx, bentuk, 1, 0.14, 0.35, bbox); bentuk(); fillStroke(ctx, null, lw); }

  globalThis.Stick = {
    INK, WARNA, LATAR, KULIT, POSE, tokoh, wajah, ik, jalan, ayun, mulut, kamera, jalurKamera, goyang, guncang, adegan,
    coretan, reaksi, keadaan, tunda: (lt, d = 0.08) => Math.max(0, lt - d), getar, garisTangan, panah, lingkari, garisBawah, fotoArsip, hitung, caption, hook,
    langit, matahari, awan, asap, ledakan, bintang, kilau, keringat, dentum, teks, benda,
    kf, rng, shake, clamp, lerp, inv, ease, easeIn, easeOut, backOut, elastic, path, rrect, fillStroke, circle, ellipse, line,
  };
})();
