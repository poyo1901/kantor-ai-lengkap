/**
 * KARTUN BULAT PENEMU — PROPERTI & EFEK stok. (x, y) = titik dasar benda (alas di lantai/meja).
 * Semua bergerak dari frame `f`; tanpa filter SVG.
 */
import React from 'react'
import { D, INK, KUNING, MERAH, TULISAN, iv, pop, rnd } from './dasar'

type Dasar = { x: number; y: number; f: number; s?: number }
const tr = (x: number, y: number, s = 1, r = 0) => `translate(${x} ${y}) rotate(${r}) scale(${s})`

/** Labu kaca berisi cairan berwarna + gelembung naik. `isi` 0..1, `buih` = gelembung meluap. */
export function LabuKaca({ x, y, f, s = 1, warna = '#7FD1B9', isi = 0.45, buih = 0, bentuk = 'kerucut' }: Dasar & {
  warna?: string; isi?: number; buih?: number; bentuk?: 'kerucut' | 'bulat' | 'tabung'
}) {
  const badan = bentuk === 'bulat' ? 'M-16 -150 L-16 -96 Q-70 -80 -70 -40 Q-70 6 0 6 Q70 6 70 -40 Q70 -80 16 -96 L16 -150 Z'
    : bentuk === 'tabung' ? 'M-26 -170 L-26 -10 Q-26 6 0 6 Q26 6 26 -10 L26 -170 Z'
      : 'M-16 -150 L-16 -88 L-64 0 L64 0 L16 -88 L16 -150 Z'
  const tinggi = bentuk === 'tabung' ? 170 : 150
  const permukaan = -tinggi * isi * (bentuk === 'kerucut' ? 0.62 : 0.8)
  return (
    <g transform={tr(x, y, s)}>
      <defs><clipPath id={`labu-${bentuk}`}><path d={badan} /></clipPath></defs>
      <g clipPath={`url(#labu-${bentuk})`}>
        <rect x={-80} y={permukaan + Math.sin(f / 6) * 2} width={160} height={200} fill={warna} />
        <path d={`M-80 ${permukaan} q20 -6 40 0 t40 0 t40 0 t40 0`} stroke="#FFFFFF" strokeWidth={5} fill="none" opacity={0.6} />
      </g>
      <path d={badan} fill="#FFFFFF" fillOpacity={0.25} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      <path d="M-30 -60 L-44 -24" stroke="#FFFFFF" strokeWidth={8} strokeLinecap="round" opacity={0.85} />
      <rect x={-24} y={-tinggi - 12} width={48} height={16} rx={6} fill="#FFFFFF" stroke={INK} strokeWidth={6} />
      {Array.from({ length: 4 }, (_, i) => {
        const p = ((f + i * 13) % 52) / 52
        return <circle key={i} cx={-8 + Math.sin(f / 6 + i) * 8} cy={-20 - p * (tinggi - 20) * Math.max(isi, 0.2)} r={5 + i % 2 * 3}
          fill="#FFFFFF" stroke={INK} strokeWidth={3} opacity={1 - p * 0.5} />
      })}
      {buih > 0 && Array.from({ length: 7 }, (_, i) => {
        const p = ((f * 1.3 + i * 11) % 60) / 60
        return <circle key={'b' + i} cx={(rnd(i) - 0.5) * 60 + Math.sin(f / 5 + i) * 12} cy={-tinggi - 20 - p * 180 * buih} r={(14 + rnd(i + 3) * 16) * (1 - p * 0.4) * buih}
          fill={warna} stroke={INK} strokeWidth={5} opacity={1 - p} />
      })}
    </g>
  )
}

/** Meja kerja kayu. (x, y) = tengah daun meja; kaki turun 230 px. */
export function Meja({ x, y, w = 460, s = 1, warna = '#C98A52' }: { x: number; y: number; w?: number; s?: number; warna?: string }) {
  return (
    <g transform={tr(x, y, s)}>
      <rect x={-w / 2 + 40} y={30} width={30} height={230} fill="#9A6538" stroke={INK} strokeWidth={7} />
      <rect x={w / 2 - 70} y={30} width={30} height={230} fill="#9A6538" stroke={INK} strokeWidth={7} />
      <rect x={-w / 2 + 50} y={150} width={w - 100} height={16} fill="#9A6538" stroke={INK} strokeWidth={6} />
      <rect x={-w / 2} y={-6} width={w} height={42} rx={10} fill={warna} stroke={INK} strokeWidth={8} />
      <path d={`M${-w / 2 + 30} 12 L${w / 2 - 60} 12`} stroke="#A86F3E" strokeWidth={5} strokeLinecap="round" />
    </g>
  )
}

/** Roda gigi berputar. */
export function RodaGigi({ x, y, f, r = 60, gigi = 10, warna = '#B9C2CC', laju = 1 }: { x: number; y: number; f: number; r?: number; gigi?: number; warna?: string; laju?: number }) {
  const pts: string[] = []
  for (let i = 0; i < gigi * 4; i++) {
    const a = (i / (gigi * 4)) * 360 * D, rr = i % 4 < 2 ? r : r * 0.78
    pts.push(`${(Math.cos(a) * rr).toFixed(1)} ${(Math.sin(a) * rr).toFixed(1)}`)
  }
  return (
    <g transform={`translate(${x} ${y}) rotate(${f * 2 * laju})`}>
      <path d={`M${pts.join(' L')} Z`} fill={warna} stroke={INK} strokeWidth={7} strokeLinejoin="round" />
      <circle r={r * 0.32} fill="#FFFFFF" stroke={INK} strokeWidth={6} />
    </g>
  )
}

/** Mesin aneh: badan berkotak, pengukur berjarum, lampu berkedip, roda gigi, cerobong uap. `aktif` 0..1. */
export function Mesin({ x, y, f, s = 1, warna = '#7FB8E6', aktif = 1 }: Dasar & { warna?: string; aktif?: number }) {
  const getar = Math.sin(f * 2.1) * 3 * aktif
  const jarum = -50 + 100 * (0.5 + 0.5 * Math.sin(f / 8)) * aktif
  return (
    <g transform={tr(x + getar, y, s)}>
      <ellipse cx={0} cy={6} rx={230} ry={24} fill="#000" opacity={0.15} />
      <rect x={-200} y={-330} width={400} height={330} rx={26} fill={warna} stroke={INK} strokeWidth={9} />
      <rect x={-170} y={-300} width={190} height={130} rx={14} fill="#FFF8E6" stroke={INK} strokeWidth={7} />
      <g transform="translate(-75 -195)">
        <path d="M-70 0 A70 70 0 0 1 70 0" fill="none" stroke={INK} strokeWidth={6} />
        {[-60, -30, 0, 30, 60].map((a) => <line key={a} x1={Math.sin(a * D) * 58} y1={-Math.cos(a * D) * 58} x2={Math.sin(a * D) * 70} y2={-Math.cos(a * D) * 70} stroke={INK} strokeWidth={5} />)}
        <line x1={0} y1={0} x2={Math.sin(jarum * D) * 60} y2={-Math.cos(jarum * D) * 60} stroke={MERAH} strokeWidth={7} strokeLinecap="round" />
        <circle r={9} fill={INK} />
      </g>
      {[0, 1, 2].map((i) => {
        const on = aktif > 0 && Math.floor(f / 6 + i) % 3 === 0
        return <circle key={i} cx={70 + i * 46} cy={-262} r={16} fill={on ? ['#FF6B6B', KUNING, '#7FD1B9'][i] : '#8A94A6'} stroke={INK} strokeWidth={6} />
      })}
      <rect x={52} y={-210} width={120} height={60} rx={10} fill="#5E7FA8" stroke={INK} strokeWidth={6} />
      <path d={`M64 -180 ${Array.from({ length: 6 }, (_, i) => `L${74 + i * 17} ${-180 + (i % 2 ? -14 : 14) * aktif * Math.sin(f / 3 + i)}`).join(' ')}`} stroke="#9CF7C0" strokeWidth={5} fill="none" />
      <RodaGigi x={-110} y={-80} f={f} r={56} laju={aktif} />
      <RodaGigi x={-10} y={-62} f={-f * 1.25} r={40} gigi={8} warna="#F2C744" laju={aktif} />
      <rect x={60} y={-120} width={110} height={90} rx={10} fill="#5E7FA8" stroke={INK} strokeWidth={6} />
      <circle cx={115} cy={-75} r={26} fill="#FFFFFF" stroke={INK} strokeWidth={6} />
      <rect x={120} y={-420} width={50} height={95} fill="#8A94A6" stroke={INK} strokeWidth={7} />
      {aktif > 0 && Array.from({ length: 4 }, (_, i) => {
        const p = ((f + i * 12) % 48) / 48
        return <circle key={i} cx={145 + Math.sin(f / 7 + i) * 18 + p * 40} cy={-430 - p * 170} r={(20 + p * 34) * aktif} fill="#FFFFFF" stroke={INK} strokeWidth={5} opacity={(1 - p) * 0.9} />
      })}
    </g>
  )
}

/** Papan tulis hijau dengan tulisan kapur (baris-baris) + coretan rumus. (x, y) = pojok kiri atas. */
export function PapanTulis({ x, y, w = 380, h = 240, baris = [], tulis = 1 }: {
  x: number; y: number; w?: number; h?: number; baris?: string[]; tulis?: number
}) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x={0} y={0} width={w} height={h} rx={14} fill="#2F4F46" stroke={INK} strokeWidth={10} />
      <rect x={10} y={10} width={w - 20} height={h - 20} rx={8} fill="none" stroke="#8A5A34" strokeWidth={8} />
      {baris.map((b, i) => {
        const n = Math.round(b.length * Math.min(1, Math.max(0, tulis * baris.length - i)))
        return <text key={i} x={30} y={70 + i * 56} fontFamily={TULISAN} fontSize={40} fill="#EAF6F0">{b.slice(0, n)}</text>
      })}
      <path d={`M30 ${h - 40} q40 -30 80 0 t80 0 t80 0`} stroke="#EAF6F0" strokeWidth={5} fill="none" opacity={0.8} />
      <rect x={w - 90} y={h - 22} width={50} height={14} rx={4} fill="#FFFFFF" stroke={INK} strokeWidth={4} />
    </g>
  )
}

/** Bola lampu ide: menyala + sinar merah berkedip. `nyala` 0..1. (x, y) = pusat bola. */
export function BolaLampu({ x, y, f, s = 1, nyala = 1 }: Dasar & { nyala?: number }) {
  const k = 0.85 + 0.15 * Math.sin(f / 3)
  return (
    <g transform={tr(x, y, s)}>
      {nyala > 0 && <circle r={110} fill="#FFF3A6" opacity={0.45 * nyala * k} />}
      <path d="M-58 0 A58 58 0 1 1 58 0 Q40 26 30 50 L-30 50 Q-40 26 -58 0 Z" fill={nyala > 0.2 ? '#FFE27A' : '#F2F2EC'} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      <path d="M-14 46 L-14 10 Q0 -10 14 10 L14 46" stroke={INK} strokeWidth={5} fill="none" />
      <path d="M-34 -24 Q-30 -44 -12 -50" stroke="#FFFFFF" strokeWidth={8} fill="none" strokeLinecap="round" />
      <rect x={-30} y={50} width={60} height={36} rx={6} fill="#B9C2CC" stroke={INK} strokeWidth={7} />
      <path d="M-30 62 L30 62 M-30 74 L30 74" stroke={INK} strokeWidth={4} />
      {nyala > 0 && [0, 45, 90, 135, -45, -90, -135].map((a, i) => {
        const r1 = 82, r2 = 82 + 40 * nyala * k
        const aa = (a - 90) * D
        return <line key={i} x1={Math.cos(aa) * r1} y1={Math.sin(aa) * r1} x2={Math.cos(aa) * r2} y2={Math.sin(aa) * r2} stroke={MERAH} strokeWidth={9} strokeLinecap="round" />
      })}
    </g>
  )
}

/** Garis yang tergambar perlahan (progres 0..1), gaya spidol merah. */
function Gores({ d, p, w = 9, warna = MERAH }: { d: string; p: number; w?: number; warna?: string }) {
  return <path d={d} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} stroke={warna} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
}

/** Coretan ide merah: panah melengkung dari (x,y) ke (kx,ky), tergambar mulai frame `mulai`. */
export function CoretPanah({ x, y, kx, ky, f, mulai = 0, lama = 12, lengkung = 0.3, warna = MERAH }: {
  x: number; y: number; kx: number; ky: number; f: number; mulai?: number; lama?: number; lengkung?: number; warna?: string
}) {
  const p = iv(f, [mulai, mulai + lama], [0, 1], (t) => t)
  if (p <= 0) return null
  const mx = (x + kx) / 2 - (ky - y) * lengkung, my = (y + ky) / 2 + (kx - x) * lengkung
  const a = Math.atan2(ky - my, kx - mx)
  const kepala = `M${kx - Math.cos(a - 0.5) * 42} ${ky - Math.sin(a - 0.5) * 42} L${kx} ${ky} L${kx - Math.cos(a + 0.5) * 42} ${ky - Math.sin(a + 0.5) * 42}`
  return <g>
    <Gores d={`M${x} ${y} Q${mx} ${my} ${kx} ${ky}`} p={p} warna={warna} />
    <Gores d={kepala} p={iv(f, [mulai + lama, mulai + lama + 4], [0, 1], (t) => t)} warna={warna} />
  </g>
}

/** Label tulisan tangan merah (+ garis bawah), meletup di frame `mulai`. */
export function CoretLabel({ x, y, teks, f, mulai = 0, rot = -6, ukuran = 54, warna = MERAH }: {
  x: number; y: number; teks: string; f: number; mulai?: number; rot?: number; ukuran?: number; warna?: string
}) {
  const p = pop(f, mulai)
  if (p <= 0) return null
  const lebar = teks.length * ukuran * 0.52
  return <g transform={`translate(${x} ${y}) rotate(${rot + Math.sin(f / 9) * 1.5}) scale(${p})`}>
    <text x={0} y={0} textAnchor="middle" fontFamily={TULISAN} fontSize={ukuran} fontWeight={700} fill={warna} stroke="#FFFFFF" strokeWidth={10} paintOrder="stroke">{teks}</text>
    <Gores d={`M${-lebar / 2} 18 Q0 30 ${lebar / 2} 14`} p={iv(f, [mulai + 4, mulai + 14], [0, 1], (t) => t)} w={7} warna={warna} />
  </g>
}

/** Lingkaran coretan mengelilingi sesuatu (rx, ry). */
export function CoretLingkar({ x, y, rx = 120, ry = 90, f, mulai = 0, lama = 14, warna = MERAH }: {
  x: number; y: number; rx?: number; ry?: number; f: number; mulai?: number; lama?: number; warna?: string
}) {
  const p = iv(f, [mulai, mulai + lama], [0, 1], (t) => t)
  if (p <= 0) return null
  const d = `M${x + rx} ${y} A${rx} ${ry} 0 1 1 ${x + rx * 0.96} ${y - ry * 0.3} L${x + rx * 1.06} ${y - ry * 0.5}`
  return <Gores d={d} p={p} />
}

/** Kotak kardus (barang pabrik). */
export function Kotak({ x, y, s = 1, warna = '#D9A86C', label }: { x: number; y: number; s?: number; warna?: string; label?: string }) {
  return <g transform={tr(x, y, s)}>
    <rect x={-70} y={-120} width={140} height={120} rx={6} fill={warna} stroke={INK} strokeWidth={7} />
    <path d="M-70 -90 L70 -90 M0 -120 L0 -90" stroke={INK} strokeWidth={5} />
    {label && <text x={0} y={-36} textAnchor="middle" fontFamily={TULISAN} fontSize={30} fontWeight={700} fill={INK}>{label}</text>}
  </g>
}

/** Pegas (contoh gaya). */
export function Pegas({ x, y, f, s = 1 }: Dasar) {
  return <g transform={tr(x, y, s)}>
    {Array.from({ length: 14 }, (_, i) => <ellipse key={i} cx={i * 9 + Math.sin(f / 5) * 4} cy={-i * 7} rx={56} ry={18} fill="none" stroke="#B9C2CC" strokeWidth={10} />)}
    {Array.from({ length: 14 }, (_, i) => <ellipse key={'g' + i} cx={i * 9 + Math.sin(f / 5) * 4} cy={-i * 7} rx={56} ry={18} fill="none" stroke={INK} strokeWidth={3} />)}
  </g>
}

// ───────────────────────── Efek ─────────────────────────
/** Simbol emosi meletup: '!' atau '?'. */
export function Simbol({ x, y, f, mulai = 0, jenis = '!' }: { x: number; y: number; f: number; mulai?: number; jenis?: '!' | '?' }) {
  const p = pop(f, mulai)
  if (p <= 0) return null
  return (
    <g transform={`translate(${x} ${y + Math.sin(f / 6) * 6}) scale(${p}) rotate(${jenis === '!' ? -8 : 10})`}>
      <text x={0} y={0} textAnchor="middle" fontFamily="Arial Black, Arial, sans-serif" fontWeight={900} fontSize={190}
        fill={jenis === '!' ? KUNING : '#FFFFFF'} stroke={INK} strokeWidth={12} paintOrder="stroke">{jenis}</text>
    </g>
  )
}

/** Garis kejut komik mengelilingi titik. */
export function Kejut({ x, y, f, mulai = 0, r = 200 }: { x: number; y: number; f: number; mulai?: number; r?: number }) {
  const p = iv(f, [mulai, mulai + 6, mulai + 18], [0, 1, 0])
  if (p <= 0) return null
  return <g opacity={p}>{Array.from({ length: 12 }, (_, i) => {
    const a = i * 30 * D, r1 = r, r2 = r + 80 * p
    return <line key={i} x1={x + Math.cos(a) * r1} y1={y + Math.sin(a) * r1} x2={x + Math.cos(a) * r2} y2={y + Math.sin(a) * r2} stroke={INK} strokeWidth={12} strokeLinecap="round" />
  })}</g>
}

/** Bintang-bintang kecil berputar (pusing / takjub). */
export function Bintang({ x, y, f, mulai = 0, r = 150 }: { x: number; y: number; f: number; mulai?: number; r?: number }) {
  const p = pop(f, mulai)
  if (p <= 0) return null
  return <g>{Array.from({ length: 5 }, (_, i) => {
    const a = i * 72 * D + f / 10
    return <path key={i} transform={`translate(${x + Math.cos(a) * r} ${y + Math.sin(a) * r * 0.35}) scale(${p * (0.9 + 0.3 * Math.sin(f / 4 + i))})`}
      d="M0 -26 L7 -8 L26 -6 L11 6 L16 26 L0 15 L-16 26 L-11 6 L-26 -6 L-7 -8 Z" fill={KUNING} stroke={INK} strokeWidth={5} strokeLinejoin="round" />
  })}</g>
}

/** Bola lampu ide meletup di atas kepala. */
export function IdeMuncul({ x, y, f, mulai = 0 }: { x: number; y: number; f: number; mulai?: number }) {
  const p = pop(f, mulai, 10)
  if (p <= 0) return null
  return <g transform={`translate(${x} ${y + Math.sin(f / 7) * 8}) scale(${p})`}><BolaLampu x={0} y={0} f={f} nyala={iv(f, [mulai + 6, mulai + 12], [0, 1])} /></g>
}

/** Kepulan asap/uap ("poof"). */
export function Asap({ x, y, f, mulai = 0, s = 1 }: { x: number; y: number; f: number; mulai?: number; s?: number }) {
  const p = iv(f, [mulai, mulai + 24], [0, 1], (t) => t)
  if (p <= 0 || p >= 1) return null
  return <g transform={tr(x, y, s)} opacity={1 - p}>{Array.from({ length: 6 }, (_, i) => {
    const a = i * 60 * D
    return <circle key={i} cx={Math.cos(a) * 90 * p} cy={Math.sin(a) * 60 * p - 40 * p} r={40 + 30 * p} fill="#FFFFFF" stroke={INK} strokeWidth={6} />
  })}</g>
}
