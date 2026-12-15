/**
 * Pustaka gaya "KARTUN BULAT PENEMU" (channel kisah penemuan & turunannya).
 * Dikunci Bos 2026-11-18 dari contoh `episodes/contoh-gaya.tsx` (adegan `bulat`). Kontrak: docs/kontrak-panggung.md.
 *
 * Cara pakai di episode (Nadia cukup menulis data adegan):
 *   import { Adegan, mulutDariEnv, type Skenario } from '../bulat'
 *   const S1: Skenario = { latar: 'laboratorium', kamera: { dari: [540, 1200, 1], ke: [600, 1150, 1.3] },
 *     tokoh: [{ id: 'penemu', x: 420, y: 1560, pose: [[0, 'pikir'], [0.6, 'sorak']], ekspresi: [[0, 'bingung'], [0.6, 'senang']] }],
 *     properti: [{ id: 'meja', x: 760, y: 1150 }, { id: 'labu-kaca', x: 760, y: 1144, buih: 1 }],
 *     efek: [{ id: 'ide', x: 420, y: 880, t: 0.6 }, { id: 'label', x: 760, y: 900, teks: 'lengket?!', t: 0.7 }] }
 *   export const SCENES = { s1: ({ dur }) => <Adegan data={S1} dur={dur} siapa="penemu" mulut={mulutDariEnv(ENV, 0)} /> }
 *
 * Isi: PEMERAN (penemu, asisten, pedagang, anak, bos-pabrik, polisi) · POSE (diam, jalan, duduk, tunjuk, lambai, kaget,
 * pikir, sorak, ulur, angkat, tunduk) · EKSPRESI (biasa, senang, kaget, sedih, marah, takut, bingung, tenang) ·
 * LATAR (laboratorium, bengkel, pabrik, kota-lama, dapur, jalan) · PROPERTI (labu-kaca, meja, mesin, papan-tulis,
 * bola-lampu-ide, roda-gigi, kotak, pegas) · EFEK (simbol-!, simbol-?, kejut, bintang, ide, asap, panah, label, lingkar).
 */
export * from './dasar'
export * from './pemeran'
export * from './properti'
export * from './latar'
export * from './panggung'
