// Panggung "desa" — kampung kecil (rumah beratap, pohon, sumur, pagar, asap dapur). Titik: rumah, sumur, pohon, jalan, ujung.
// Dipakai cerita dongeng/legenda & cerita lain yang butuh kampung. Waktu: pagi | siang | senja | malam. Lebar dunia 3600.
(function () {
  const S = () => globalThis.Stick;
  const tanah = () => Panggung.tanah();
  function rumah(c, x, s, atap, dinding, t, asap) {
    const k = S(), T = tanah();
    k.benda(c, () => { c.beginPath(); c.rect(x - s * 0.5, T - s * 0.62, s, s * 0.62); }, dinding, 7, [x - s * 0.5, T - s * 0.62, s, s * 0.62]);
    c.beginPath(); c.moveTo(x - s * 0.66, T - s * 0.6); c.lineTo(x, T - s * 1.12); c.lineTo(x + s * 0.66, T - s * 0.6); c.closePath(); k.fillStroke(c, atap, 7);
    k.benda(c, () => { c.beginPath(); c.roundRect(x - s * 0.1, T - s * 0.36, s * 0.2, s * 0.36, [s * 0.1, s * 0.1, 0, 0]); }, '#7a5236', 6);
    k.benda(c, () => { c.beginPath(); c.rect(x + s * 0.2, T - s * 0.46, s * 0.17, s * 0.15); }, '#f6e2a8', 5);
    if (asap) for (let i = 0; i < 3; i++) { const u = ((t * 0.25 + i / 3) % 1); k.asap(c, x + s * 0.32 + Math.sin(u * 6) * 10, T - s * 1.0 - u * s * 0.9, s * 0.09 * (0.6 + u), '#efe9df', 3 + i, (1 - u) * 0.8); }
  }
  function pohon(c, x, s, t, warna) {
    const k = S(), T = tanah(), g = Math.sin(t * 1.3 + x) * 0.03;
    c.fillStyle = '#8a5a3c'; c.beginPath(); c.moveTo(x - s * 0.06, T); c.lineTo(x - s * 0.04, T - s * 0.55); c.lineTo(x + s * 0.04, T - s * 0.55); c.lineTo(x + s * 0.06, T); c.closePath(); k.fillStroke(c, '#8a5a3c', 6);
    c.save(); c.translate(x, T - s * 0.6); c.rotate(g);
    for (const [dx, dy, r] of [[-0.18, 0.02, 0.26], [0.18, 0.0, 0.25], [0, -0.2, 0.3]]) { k.circle(c, dx * s, dy * s, r * s); k.fillStroke(c, warna, 7); }
    c.restore();
  }
  Panggung.daftar('desa', {
    lebar: 3600,
    titik: { rumah: [900, null], sumur: [1750, null], pohon: [2400, null], jalan: [1350, null], ujung: [3100, null] },
    gambar(c, cam, t, o) {
      const k = S(), T = tanah(), pal = Panggung.palet(o), malam = o.waktu === 'malam';
      Panggung.langit(c, cam, o, t, 11);
      k.kamera(c, cam, 0.12); for (let i = 0; i < 4; i++) k.awan(c, ((i * 900 + t * 18) % 4200) - 600, T * 0.25 + (i % 2) * 90, 120 + i * 20, i + 1, malam ? 0.35 : 0.95);
      k.kamera(c, cam, 0.25);   // bukit jauh
      c.beginPath(); c.moveTo(-1500, T); for (let x = -1500; x <= 5200; x += 200) c.lineTo(x, T - 260 - Math.sin(x * 0.0021) * 140); c.lineTo(5200, T + 400); c.lineTo(-1500, T + 400); c.closePath(); k.fillStroke(c, pal.tanah2, 6);
      k.kamera(c, cam, 0.55);   // rumah & pohon belakang
      rumah(c, 300, 300, '#a8553f', '#e8d3a8', t, false); pohon(c, 1250, 280, t, '#6e9a5a'); rumah(c, 2150, 280, '#8f4a3a', '#efdcb5', t, false); pohon(c, 2900, 300, t, '#78a463');
      k.kamera(c, cam, 1);      // depan
      Panggung.tanahDasar(c, 3600, o);
      c.fillStyle = 'rgba(0,0,0,0.06)'; c.beginPath(); c.ellipse(1350, T + 40, 900, 40, 0, 0, Math.PI * 2); c.fill();   // jalan tanah
      rumah(c, 900, 440, '#b5583f', '#f0dcb0', t, !malam);
      // sumur
      k.benda(c, () => { c.beginPath(); c.roundRect(1650, T - 120, 200, 120, 12); }, '#a9a196', 7, [1650, T - 120, 200, 120]);
      k.line(c, 1665, T - 120, 1665, T - 270, 8); k.line(c, 1835, T - 120, 1835, T - 270, 8);
      c.beginPath(); c.moveTo(1630, T - 255); c.lineTo(1750, T - 330); c.lineTo(1870, T - 255); c.closePath(); k.fillStroke(c, '#8f4a3a', 7);
      pohon(c, 2400, 480, t, '#6f9f5b');
      for (let x = 2700; x < 3500; x += 90) { k.line(c, x, T, x, T - 90, 7, '#9a6a45'); } k.line(c, 2680, T - 60, 3500, T - 60, 7, '#9a6a45');   // pagar
      if (malam) for (const [x, y] of [[970, T - 175], [2230, T - 150]]) { c.globalAlpha = 0.35; k.circle(c, x, y, 90); c.fillStyle = '#f7dc6f'; c.fill(); c.globalAlpha = 1; }
    },
  });
})();
