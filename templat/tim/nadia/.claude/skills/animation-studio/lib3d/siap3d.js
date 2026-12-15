// lib3d/siap3d.js — dipasang pipeline untuk film 2.5D (classic script, sebelum film.js).
// Three.js dimuat skrip modul lib3d/muat3d.js; film memakai `await Tiga3D` (bukan import()).
globalThis.Tiga3D = new Promise((ok) => { globalThis.__tiga3dSiap = ok; if (globalThis.Tiga) ok(globalThis.Tiga); });
