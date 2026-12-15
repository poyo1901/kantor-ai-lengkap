/**
 * Ikon — ikon garis SVG (gaya Lucide, lisensi ISC) untuk panel. Konsisten 24×24, stroke 2, warna mengikuti teks.
 * Pakai <Ikon n="kalender" /> ; dekoratif (aria-hidden) kecuali diberi `label`.
 */
import React from 'react'

const P: Record<string, React.ReactNode> = {
  beranda: <><path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V21h14V9.5" /><path d="M10 21v-6h4v6" /></>,
  setuju: <><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></>,
  kalender: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
  film: <><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M7 3v18M17 3v18M3 8h4M3 16h4M17 8h4M17 16h4" /></>,
  grafik: <><path d="M3 3v18h18" /><path d="m7 15 4-4 3 3 5-6" /></>,
  analisis: <><path d="M21 12A9 9 0 1 1 12 3" /><path d="M12 3a9 9 0 0 1 9 9h-9z" /></>,
  colokan: <><path d="M9 2v6M15 2v6" /><path d="M6 8h12v4a6 6 0 0 1-12 0z" /><path d="M12 18v4" /></>,
  tim: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><circle cx="17.5" cy="9" r="2.5" /><path d="M16 14.2a5 5 0 0 1 5.5 4.8" /></>,
  buku: <><path d="M2 5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16a2 2 0 0 0-2-2H2z" /><path d="M22 5a2 2 0 0 0-2-2h-6a2 2 0 0 0-2 2v16a2 2 0 0 1 2-2h8z" /></>,
  jurnal: <><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" /><path d="M14 3v6h6M8 13h8M8 17h5" /></>,
  aktivitas: <><path d="M3 12h4l3-8 4 16 3-8h4" /></>,
  atur: <><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0" /><circle cx="16" cy="6" r="2" /><circle cx="10" cy="12" r="2" /><circle cx="18" cy="18" r="2" /></>,
  plus: <><path d="M12 5v14M5 12h14" /></>,
  pensil: <><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z" /><path d="m13.5 6.5 4 4" /></>,
  lewati: <><circle cx="12" cy="12" r="9" /><path d="m5.6 5.6 12.8 12.8" /></>,
  tukar: <><path d="M7 4 3 8l4 4" /><path d="M3 8h14" /><path d="m17 20 4-4-4-4" /><path d="M21 16H7" /></>,
  balik: <><path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><path d="M3 3v5h5" /></>,
  tutup: <><path d="M18 6 6 18M6 6l12 12" /></>,
  main: <><path d="M7 4v16l13-8z" /></>,
  jeda: <><path d="M8 4v16M16 4v16" /></>,
  henti: <><rect x="5" y="5" width="14" height="14" rx="2" /></>,
  peringatan: <><path d="M12 3 2 21h20z" /><path d="M12 10v5M12 18h0" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5h0" /></>,
  cari: <><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>,
  luar: <><path d="M14 4h6v6" /><path d="M20 4 10 14" /><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /></>,
  jam: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  tayang: <><rect x="2" y="5" width="20" height="14" rx="3" /><path d="m10 9 5 3-5 3z" /></>,
  kunci: <><circle cx="8" cy="15" r="4" /><path d="m10.8 12.2 9.2-9.2M17 6l3 3M14 9l2 2" /></>,
}

export type NamaIkon = keyof typeof P

const Ikon: React.FC<{ n: string; ukuran?: number; label?: string; className?: string }> = ({ n, ukuran = 18, label, className }) => (
  <svg className={`ikon${className ? ' ' + className : ''}`} width={ukuran} height={ukuran} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" role={label ? 'img' : undefined} aria-label={label} aria-hidden={label ? undefined : true}
    focusable="false">
    {P[n] ?? P.info}
  </svg>
)

export default Ikon
