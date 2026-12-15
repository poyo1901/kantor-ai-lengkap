// Panggung "istana" — halaman istana bergaya Asia (atap bertingkat, tiang merah, tangga, lentera, bendera, gunung jauh).
// Titik: gerbang, tangga, takhta, taman. Waktu: pagi | siang | senja | malam. Lebar dunia 3600.
(function () {
  const S = () => globalThis.Stick;
  const tanah = () => Panggung.tanah();
  function atap(c, x, y, w, h, warna) {
    const k = S();
    c.beginPath(); c.moveTo(x - w * 0.62, y + h * 0.15); c.quadraticCurveTo(x - w * 0.5, y + h * 0.05, x - w * 0.42, y - h * 0.35);
    c.lineTo(x + w * 0.42, y - h * 0.35); c.quadraticCurveTo(x + w * 0.5, y + h * 0.05, x + w * 0.62, y + h * 0.15); c.closePath(); k.fillStroke(c, warna, 7);
  }
  Panggung.daftar('istana', {
    lebar: 3600,
    titik: { gerbang: [700, null], tangga: [1800, null], takhta: [1800, null], taman: [2900, null] },
    gambar(c, cam, t, o) {
      const k = S(), T = tanah(), pal = Panggung.palet(o), malam = o.waktu === 'malam';
      Panggung.langit(c, cam, o, t, 23);
      k.kamera(c, cam, 0.15);   // gunung jauh
      c.beginPath(); c.moveTo(-1500, T); for (const [x, y] of [[-600, 520], [200, 380], [900, 560], [1700, 300], [2600, 540], [3500, 360], [4600, 560]]) c.lineTo(x, T - y); c.lineTo(5200, T); c.closePath(); k.fillStroke(c, malam ? '#2c3658' : '#9bb3c9', 6);
      k.kamera(c, cam, 0.5);    // bangunan utama
      const bx = 1800, bw = 1300, by = T - 420;
      k.benda(c, () => { c.beginPath(); c.rect(bx - bw * 0.45, by, bw * 0.9, 420); }, '#efe0c2', 7, [bx - bw * 0.45, by, bw * 0.9, 420]);
      for (let i = 0; i < 6; i++) { const px = bx - bw * 0.4 + i * bw * 0.16; k.benda(c, () => { c.beginPath(); c.rect(px - 22, by + 20, 44, 400); }, '#b5413a', 6); }
      atap(c, bx, by - 10, bw, 220, '#3f6f68'); atap(c, bx, by - 250, bw * 0.7, 180, '#3f6f68'); atap(c, bx, by - 450, bw * 0.42, 150, '#3f6f68');
      k.circle(c, bx, by - 560, 22); k.fillStroke(c, '#e3b04b', 6);
      k.kamera(c, cam, 1);      // halaman depan
      Panggung.tanahDasar(c, 3600, o, malam ? '#5a5f6e' : '#d8c6a2');
      for (let i = 0; i < 4; i++) { const w = 900 - i * 120; k.benda(c, () => { c.beginPath(); c.rect(1800 - w / 2, T - i * 34, w, 34); }, i % 2 ? '#cbb48c' : '#d9c39a', 6); }   // tangga
      for (const x of [600, 3000]) {   // gerbang & lentera
        k.benda(c, () => { c.beginPath(); c.rect(x - 230, T - 520, 50, 520); }, '#b5413a', 7); k.benda(c, () => { c.beginPath(); c.rect(x + 180, T - 520, 50, 520); }, '#b5413a', 7);
        k.benda(c, () => { c.beginPath(); c.rect(x - 280, T - 560, 560, 50); }, '#2f3a40', 7);
        const ay = Math.sin(t * 2 + x) * 6; k.line(c, x, T - 510, x, T - 440 + ay, 4);
        k.ellipse(c, x, T - 400 + ay, 40, 52); k.fillStroke(c, '#d4664a', 6);
        if (malam || o.waktu === 'senja') { c.globalAlpha = 0.3 + 0.08 * Math.sin(t * 5 + x); k.circle(c, x, T - 400 + ay, 120); c.fillStyle = '#f7dc6f'; c.fill(); c.globalAlpha = 1; }
      }
      for (const x of [250, 3350]) { k.line(c, x, T, x, T - 600, 8, '#5a4636'); const f = Math.sin(t * 4 + x) * 18;
        c.beginPath(); c.moveTo(x, T - 600); c.quadraticCurveTo(x + 90, T - 590 + f, x + 170, T - 560 + f * 0.6); c.lineTo(x, T - 500); c.closePath(); k.fillStroke(c, '#e3b04b', 6); }
    },
  });
})();
