// Panggung "langit-malam" — bukit terbuka di bawah langit penuh bintang + pita Bima Sakti + bulan besar + kunang-kunang.
// Untuk legenda bintang/langit (Tanabata, rasi, dewa langit) atau adegan malam yang sunyi. Titik: bukit, pohon, langit.
// Waktu bawaan malam (pagi/senja juga bisa: langit fajar). Lebar 3400.
(function () {
  const S = () => globalThis.Stick;
  const tanah = () => Panggung.tanah();
  Panggung.daftar('langit-malam', {
    lebar: 3400,
    titik: { bukit: [1500, null], pohon: [2500, null], langit: [1700, 300] },
    gambar(c, cam, t, o0) {
      const o = { ...o0, waktu: o0.waktu && o0.waktu !== 'pagi' && o0.waktu !== 'siang' ? o0.waktu : 'malam' };
      const k = S(), T = tanah();
      Panggung.langit(c, cam, o, t, 41);
      k.kamera(c, cam, 0.05);   // pita Bima Sakti
      c.save(); c.translate(1700, T * 0.35); c.rotate(-0.35);
      for (let i = 0; i < 5; i++) { c.globalAlpha = 0.07; c.fillStyle = '#e9e4ff'; c.beginPath(); c.ellipse(0, 0, 2600 - i * 300, 160 - i * 25, 0, 0, Math.PI * 2); c.fill(); }
      c.globalAlpha = 1; const r = k.rng(5); c.fillStyle = '#fffbe8';
      for (let i = 0; i < 160; i++) { const x = (r() - 0.5) * 4800, y = (r() - 0.5) * 260, s = 1 + r() * 2.2; k.circle(c, x, y, s * (0.7 + 0.3 * Math.sin(t * 2 + i))); c.fill(); }
      c.restore();
      k.kamera(c, cam, 0.25);   // bukit jauh
      c.beginPath(); c.moveTo(-1500, T); for (let x = -1500; x <= 5000; x += 180) c.lineTo(x, T - 180 - Math.sin(x * 0.0018 + 1) * 110); c.lineTo(5000, T + 300); c.lineTo(-1500, T + 300); c.closePath(); k.fillStroke(c, '#2a3550', 6);
      k.kamera(c, cam, 1);
      Panggung.tanahDasar(c, 3400, o, '#3c4a5e');
      // pohon tunggal + rumput
      k.line(c, 2500, T, 2480, T - 380, 18, '#3a2a24');
      for (const [dx, dy, rr] of [[-120, -400, 150], [110, -420, 140], [0, -520, 170]]) { k.circle(c, 2500 + dx, T + dy + Math.sin(t + dx) * 4, rr); k.fillStroke(c, '#2f4a44', 7); }
      for (let x = 200; x < 3300; x += 110) { const g = Math.sin(t * 1.5 + x) * 6; k.line(c, x, T + 6, x + g, T - 40 - (x % 4) * 8, 5, '#4f6a58'); }
      // kunang-kunang
      for (let i = 0; i < 18; i++) { const x = 400 + ((i * 197) % 2700) + Math.sin(t * 0.7 + i) * 60, y = T - 120 - ((i * 53) % 260) + Math.cos(t * 0.9 + i) * 30, a = 0.5 + 0.5 * Math.sin(t * 3 + i * 1.7);
        c.globalAlpha = a * 0.35; k.circle(c, x, y, 16); c.fillStyle = '#f7f0a0'; c.fill(); c.globalAlpha = a; k.circle(c, x, y, 4); c.fill(); c.globalAlpha = 1; }
    },
  });
})();
