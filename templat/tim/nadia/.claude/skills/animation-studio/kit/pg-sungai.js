// Panggung "sungai" — tepi sungai lebar (air beriak, ilalang, batu, jembatan kayu, perahu kecil di seberang).
// Tokoh berdiri di tepi depan. Titik: tepi, jembatan, air, seberang. Waktu: pagi | siang | senja | malam. Lebar 3800.
(function () {
  const S = () => globalThis.Stick;
  const tanah = () => Panggung.tanah();
  Panggung.daftar('sungai', {
    lebar: 3800,
    titik: { tepi: [1200, null], jembatan: [2600, null], air: [1900, null], seberang: [1900, null] },
    gambar(c, cam, t, o) {
      const k = S(), T = tanah(), pal = Panggung.palet(o), malam = o.waktu === 'malam';
      const airA = malam ? '#2e4b72' : o.waktu === 'senja' ? '#d99a7a' : '#6fa9c9', airB = malam ? '#24395a' : '#5b95b8';
      Panggung.langit(c, cam, o, t, 31);
      k.kamera(c, cam, 0.12); for (let i = 0; i < 3; i++) k.awan(c, ((i * 1300 + t * 14) % 4600) - 700, T * 0.22 + i * 60, 140, i + 4, malam ? 0.3 : 0.9);
      k.kamera(c, cam, 0.3);   // tepi seberang + pepohonan jauh
      c.beginPath(); c.moveTo(-1500, T - 280); for (let x = -1500; x <= 5400; x += 160) c.lineTo(x, T - 300 - Math.sin(x * 0.003) * 50); c.lineTo(5400, T - 150); c.lineTo(-1500, T - 150); c.closePath(); k.fillStroke(c, pal.tanah2, 6);
      for (let x = -1200; x < 5200; x += 260) { k.circle(c, x, T - 330 - Math.sin(x) * 20, 70); k.fillStroke(c, malam ? '#2f4a44' : '#6e9a5a', 6); }
      k.kamera(c, cam, 0.6);   // air
      c.fillStyle = airA; c.fillRect(-2000, T - 200, 8000, 240); c.strokeStyle = k.INK; c.lineWidth = 6; c.beginPath(); c.moveTo(-2000, T - 200); c.lineTo(6000, T - 200); c.stroke();
      c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = 5; c.lineCap = 'round';
      for (let i = 0; i < 40; i++) { const x = ((i * 173 + t * 60) % 4600) - 400, y = T - 170 + (i % 4) * 45; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + 30, y - 10, x + 60, y); c.stroke(); }
      c.fillStyle = airB; c.globalAlpha = 0.25; c.fillRect(-2000, T - 60, 8000, 100); c.globalAlpha = 1;
      // perahu terombang-ambing
      c.save(); c.translate(2000 + Math.sin(t * 0.4) * 60, T - 140 + Math.sin(t * 1.6) * 6); c.rotate(Math.sin(t * 1.3) * 0.04);
      c.beginPath(); c.moveTo(-120, -30); c.lineTo(120, -30); c.lineTo(85, 10); c.lineTo(-85, 10); c.closePath(); k.fillStroke(c, '#9a6a45', 6); c.restore();
      if (malam) { c.globalAlpha = 0.35; c.fillStyle = '#f6eccb'; for (let i = 0; i < 6; i++) c.fillRect(2700 + Math.sin(t * 2 + i) * 20, T - 180 + i * 28, 90 - i * 10, 6); c.globalAlpha = 1; }
      k.kamera(c, cam, 1);     // tepi depan
      c.beginPath(); c.moveTo(-1500, T); for (let x = -1500; x <= 5400; x += 120) c.lineTo(x, T - 10 + Math.sin(x * 0.006) * 10); c.lineTo(5400, H2()); c.lineTo(-1500, H2()); c.closePath(); k.fillStroke(c, pal.tanah, 7);
      // jembatan kayu
      k.benda(c, () => { c.beginPath(); c.rect(2350, T - 170, 520, 34); }, '#a9774e', 7);
      for (const x of [2370, 2850]) k.line(c, x, T - 170, x, T - 260, 8, '#8a5a3c'); k.line(c, 2370, T - 250, 2850, T - 250, 7, '#8a5a3c');
      for (let x = 400; x < 3600; x += 140) { const g = Math.sin(t * 2 + x) * 8; k.line(c, x, T + 5, x + g, T - 70 - (x % 3) * 15, 6, '#6f8f4e'); }
      for (const [x, r] of [[700, 60], [1600, 45], [3300, 70]]) { k.ellipse(c, x, T + 4, r, r * 0.45); k.fillStroke(c, '#9a9488', 6); }
    },
  });
  function H2() { return (G.H || 1920) + 2000; }
})();
