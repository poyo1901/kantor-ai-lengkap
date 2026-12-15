/**
 * KARTUN BULAT PENEMU — PEMERAN stok: kepala besar bulat, ekspresi berlebihan, garis tinta tebal.
 * (x, y) = titik tanah di bawah kaki. Tinggi ±610 px pada s = 1 (kepala r 170 di y −440).
 * POSE = angka (sudut lengan, duduk, condong, …) sehingga dua pose bisa dilebur halus.
 * Mulut bicara: angka 0..1 (keras-pelan suara per frame dari env.json).
 */
import React from 'react'
import { D, INK, lerp } from './dasar'

// ───────────────────────── Gaya tokoh ─────────────────────────
export type Rambut = 'rapi' | 'jabrik' | 'ekor' | 'poni' | 'botak'
export type Baju = 'jas-lab' | 'jas' | 'kaos' | 'celemek' | 'setelan' | 'seragam'
export type Gaya = {
  nama: string
  kulit: string; rambut: Rambut; warnaRambut: string
  baju: Baju; warnaBaju: string; aksen: string; celana: string; sepatu?: string
  topi?: 'pet' | 'tinggi' | 'polisi'; warnaTopi?: string
  kumis?: 'tebal' | 'lengkung'; kacamata?: boolean; gendut?: boolean
  /** skala bawaan (anak lebih kecil). */
  skala?: number
}

export const PEMERAN: Record<string, Gaya> = {
  penemu: { nama: 'Penemu', kulit: '#F6C9A3', rambut: 'jabrik', warnaRambut: '#EDEDF2', baju: 'jas-lab', warnaBaju: '#FFFFFF', aksen: '#7FB8E6', celana: '#3E5C8A', kumis: 'tebal', kacamata: true },
  asisten: { nama: 'Asisten', kulit: '#C98E64', rambut: 'ekor', warnaRambut: '#2A1E1A', baju: 'jas', warnaBaju: '#FFD66B', aksen: '#E8473B', celana: '#6A4C93' },
  pedagang: { nama: 'Pedagang', kulit: '#E0A878', rambut: 'rapi', warnaRambut: '#3B2A20', baju: 'celemek', warnaBaju: '#F28C38', aksen: '#FFF4DE', celana: '#5C4433', topi: 'pet', warnaTopi: '#8A5A3C', kumis: 'tebal', gendut: true },
  anak: { nama: 'Anak', kulit: '#F2BE94', rambut: 'poni', warnaRambut: '#7A4A2A', baju: 'kaos', warnaBaju: '#E8473B', aksen: '#FFFFFF', celana: '#4F7BC0', sepatu: '#E8473B', skala: 0.78 },
  'bos-pabrik': { nama: 'Bos Pabrik', kulit: '#F4C7A6', rambut: 'botak', warnaRambut: '#5B5B66', baju: 'setelan', warnaBaju: '#4A4A5C', aksen: '#D63B3B', celana: '#3A3A4A', topi: 'tinggi', warnaTopi: '#26242E', kumis: 'lengkung', gendut: true },
  polisi: { nama: 'Polisi', kulit: '#B9805A', rambut: 'rapi', warnaRambut: '#1E1814', baju: 'seragam', warnaBaju: '#2F4C86', aksen: '#F2C744', celana: '#22365F', topi: 'polisi', warnaTopi: '#22365F' },
}

// ───────────────────────── Pose ─────────────────────────
/** Sudut lengan [atas, bawah] dalam derajat: 0 = lurus ke bawah, 90 = ke depan/samping, 180 = ke atas. */
export type Pose = {
  ka: [number, number]; kb: [number, number]
  duduk?: number; condong?: number; loncat?: number
  langkah?: number; lambai?: number; gemetar?: number; lompat?: number; tunjuk?: number
}
export type NamaPose = 'diam' | 'jalan' | 'duduk' | 'tunjuk' | 'lambai' | 'kaget' | 'pikir' | 'sorak' | 'ulur' | 'angkat' | 'tunduk'
export const POSE: Record<NamaPose, Pose> = {
  diam: { ka: [14, 6], kb: [-14, -6] },
  jalan: { ka: [14, 6], kb: [-14, -6], langkah: 1 },
  duduk: { ka: [38, 70], kb: [-38, -70], duduk: 1 },
  tunjuk: { ka: [94, 88], kb: [-16, -8], tunjuk: 1, condong: 4 },
  lambai: { ka: [118, 165], kb: [-14, -6], lambai: 1 },
  kaget: { ka: [125, 150], kb: [-125, -150], loncat: 26, gemetar: 0.4 },
  pikir: { ka: [10, 205], kb: [-48, 40] },
  sorak: { ka: [125, 162], kb: [-125, -162], lompat: 1 },
  ulur: { ka: [86, 92], kb: [-22, -10], condong: 10 },
  angkat: { ka: [115, 165], kb: [-20, -8] },
  tunduk: { ka: [6, 2], kb: [-6, -2], condong: 7 },
}
const num = (v: number | undefined) => v ?? 0
export function campurPose(a: Pose, b: Pose, k: number): Pose {
  const m = (x?: number, y?: number) => lerp(num(x), num(y), k)
  return {
    ka: [m(a.ka[0], b.ka[0]), m(a.ka[1], b.ka[1])], kb: [m(a.kb[0], b.kb[0]), m(a.kb[1], b.kb[1])],
    duduk: m(a.duduk, b.duduk), condong: m(a.condong, b.condong), loncat: m(a.loncat, b.loncat), langkah: m(a.langkah, b.langkah),
    lambai: m(a.lambai, b.lambai), gemetar: m(a.gemetar, b.gemetar), lompat: m(a.lompat, b.lompat), tunjuk: m(a.tunjuk, b.tunjuk),
  }
}
export const ambilPose = (p: NamaPose | Pose | string): Pose => (typeof p === 'string' ? POSE[p as NamaPose] ?? POSE.diam : p)

// ───────────────────────── Ekspresi ─────────────────────────
export type Ekspresi = 'biasa' | 'senang' | 'kaget' | 'sedih' | 'marah' | 'takut' | 'bingung' | 'tenang'
export const EKSPRESI: Ekspresi[] = ['biasa', 'senang', 'kaget', 'sedih', 'marah', 'takut', 'bingung', 'tenang']
const ALIAS: Record<string, Ekspresi> = { harap: 'senang', heran: 'bingung', kesal: 'marah', cemas: 'takut', lega: 'tenang' }
export const ambilEkspresi = (e: string): Ekspresi => (EKSPRESI as string[]).includes(e) ? e as Ekspresi : ALIAS[e] ?? 'biasa'

const MULUT_GELAP = '#7A2430'

/** Wajah di koordinat kepala (pusat 0,0; r 170). */
function Wajah({ e, mulut, f, seed, lihat, kulit, kacamata }: {
  e: Ekspresi; mulut: number; f: number; seed: number; lihat: number; kulit: string; kacamata?: boolean
}) {
  const kedip = (f + seed * 37) % 97 < 4
  const E = e === 'kaget' || e === 'takut' ? 44 : 34
  const P = e === 'kaget' ? 11 : e === 'takut' ? 9 : 15
  const lx = lihat * 9 + (e === 'takut' ? Math.sin(f * 1.7) * 3 : 0)
  const mata = [[-55, 1], [55, -1]] as const // [cx, arah luar (1 = kiri)]
  const tutup = e === 'senang' || e === 'tenang'
  const sw = 9

  const alis = (cx: number, sisi: number) => {
    // titik luar (ox) & dalam (ix) alis; sisi = 1 untuk mata kiri (luar = kiri)
    const ox = cx - sisi * (E + 6), ix = cx + sisi * (E * 0.7)
    const top = -E - 26
    switch (e) {
      case 'kaget': return `M${ox} ${top - 12} Q${cx} ${top - 44} ${ix} ${top - 16}`
      case 'senang': return `M${ox} ${top + 4} Q${cx} ${top - 22} ${ix} ${top + 2}`
      case 'sedih': return `M${ox} ${top + 18} Q${cx} ${top + 4} ${ix} ${top - 14}`
      case 'takut': return `M${ox} ${top + 10} Q${cx} ${top - 6} ${ix} ${top - 22}`
      case 'marah': return `M${ox} ${top - 12} L${ix} ${top + 24}`
      case 'bingung': return sisi === 1 ? `M${ox} ${top + 12} L${ix} ${top + 12}` : `M${ox} ${top - 18} Q${cx} ${top - 44} ${ix} ${top - 14}`
      case 'tenang': return `M${ox} ${top + 12} Q${cx} ${top} ${ix} ${top + 12}`
      default: return `M${ox} ${top + 4} Q${cx} ${top - 10} ${ix} ${top + 4}`
    }
  }
  // kelopak (warna kulit di atas garis miring) untuk sedih/marah/bingung
  const kelopak = (cx: number, sisi: number) => {
    let yo = 0, yi = 0
    if (e === 'sedih') { yo = -E * 0.05; yi = -E * 0.75 } else if (e === 'marah') { yo = -E * 0.75; yi = -E * 0.05 } else if (e === 'bingung' && sisi === 1) { yo = -E * 0.3; yi = -E * 0.3 } else return null
    const ox = cx - sisi * (E + 6), ix = cx + sisi * (E + 6)
    return <>
      <path d={`M${ox} ${yo} L${ix} ${yi} L${ix} ${-E - 12} L${ox} ${-E - 12} Z`} fill={kulit} />
      <path d={`M${ox} ${yo} L${ix} ${yi}`} stroke={INK} strokeWidth={8} strokeLinecap="round" />
    </>
  }

  const bicara = mulut > 0.08
  const m = Math.min(1, mulut)
  const sudutTurun = e === 'sedih' || e === 'takut' || e === 'marah' ? 16 : 0
  let mulutEl: React.ReactNode
  if (bicara) {
    const y0 = 80 + sudutTurun, atas = e === 'senang' ? y0 + 6 : y0 - 6 - sudutTurun * 0.6
    const lebar = e === 'kaget' ? 34 : 46
    const bawah = y0 + 16 + 74 * m
    mulutEl = <>
      <path d={`M${-lebar} ${y0} Q5 ${atas} ${lebar + 10} ${y0} Q${lebar} ${bawah} 5 ${bawah + 6} Q${-lebar + 4} ${bawah} ${-lebar} ${y0} Z`}
        fill={MULUT_GELAP} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      {m > 0.35 && <ellipse cx={8} cy={bawah - 8} rx={20} ry={8 + 6 * m} fill="#E36A78" />}
    </>
  } else {
    switch (e) {
      case 'senang': mulutEl = <><path d="M-62 68 Q5 160 72 68 Z" fill={MULUT_GELAP} stroke={INK} strokeWidth={8} strokeLinejoin="round" /><path d="M-30 118 Q5 100 40 118 Q5 140 -30 118 Z" fill="#E36A78" /></>; break
      case 'kaget': mulutEl = <ellipse cx={5} cy={100} rx={30} ry={44} fill={MULUT_GELAP} stroke={INK} strokeWidth={8} />; break
      case 'sedih': mulutEl = <path d="M-38 112 Q5 74 48 112" stroke={INK} strokeWidth={sw} fill="none" strokeLinecap="round" />; break
      case 'marah': mulutEl = <g><rect x={-50} y={80} width={110} height={36} rx={14} fill="#FFFFFF" stroke={INK} strokeWidth={8} />
        <path d="M-46 98 L56 98 M-20 82 L-20 114 M5 82 L5 114 M30 82 L30 114" stroke={INK} strokeWidth={5} /></g>; break
      case 'takut': mulutEl = <path d={`M-48 100 ${Array.from({ length: 6 }, (_, i) => `l17 ${i % 2 ? 12 : -12}`).join(' ')}`} stroke={INK} strokeWidth={8} fill="none" strokeLinecap="round" strokeLinejoin="round" />; break
      case 'bingung': mulutEl = <path d="M-34 100 Q-8 84 14 100 T62 92" stroke={INK} strokeWidth={sw} fill="none" strokeLinecap="round" />; break
      case 'tenang': mulutEl = <path d="M-30 86 Q5 108 40 86" stroke={INK} strokeWidth={sw} fill="none" strokeLinecap="round" />; break
      default: mulutEl = <path d="M-34 82 Q5 112 44 82" stroke={INK} strokeWidth={sw} fill="none" strokeLinecap="round" />
    }
  }

  return (
    <g>
      {/* mata */}
      {mata.map(([cx, sisi]) => {
        if (tutup) {
          return e === 'senang'
            ? <path key={cx} d={`M${cx - 30} 8 Q${cx} -28 ${cx + 30} 8`} stroke={INK} strokeWidth={10} fill="none" strokeLinecap="round" />
            : <path key={cx} d={`M${cx - 28} -4 Q${cx} 18 ${cx + 28} -4`} stroke={INK} strokeWidth={9} fill="none" strokeLinecap="round" />
        }
        if (kedip) return <path key={cx} d={`M${cx - E} 0 Q${cx} 10 ${cx + E} 0`} stroke={INK} strokeWidth={9} fill="none" strokeLinecap="round" />
        const besar = e === 'bingung' && sisi === -1 ? 1.18 : 1
        return <g key={cx}>
          <ellipse cx={cx} cy={0} rx={E * besar} ry={E * besar * 1.08} fill="#FFFFFF" stroke={INK} strokeWidth={7} />
          <circle cx={cx + 5 + lx} cy={4} r={P} fill={INK} />
          <circle cx={cx + 10 + lx} cy={-2} r={P * 0.32} fill="#FFFFFF" />
          {kelopak(cx, sisi)}
        </g>
      })}
      {kacamata && <g fill="none" stroke={INK} strokeWidth={8}><circle cx={-55} cy={0} r={54} /><circle cx={55} cy={0} r={54} /><path d="M-1 -6 Q0 -14 1 -6" /><path d="M-109 -6 L-160 -20 M109 -6 L160 -20" /></g>}
      {mata.map(([cx, sisi]) => <path key={'a' + cx} d={alis(cx, sisi)} stroke={INK} strokeWidth={e === 'marah' ? 14 : 11} fill="none" strokeLinecap="round" />)}
      {/* hidung kecil */}
      <path d="M2 34 Q14 48 0 56" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" opacity={0.7} />
      {mulutEl}
      {(e === 'senang' || e === 'biasa' || e === 'tenang') && <><circle cx={-118} cy={52} r={22} fill="#F49A9A" opacity={0.55} /><circle cx={124} cy={52} r={22} fill="#F49A9A" opacity={0.55} /></>}
      {/* air mata sedih menetes berulang */}
      {e === 'sedih' && (() => { const p = (f % 40) / 40; return <path transform={`translate(-78 ${40 + p * 90})`} d="M0 -14 Q12 4 0 12 Q-12 4 0 -14 Z" fill="#8FD3FF" stroke={INK} strokeWidth={4} opacity={1 - p * 0.6} /> })()}
      {/* keringat takut */}
      {e === 'takut' && <path transform={`translate(150 ${-70 + (f % 30)})`} d="M0 -18 Q14 6 0 14 Q-14 6 0 -18 Z" fill="#8FD3FF" stroke={INK} strokeWidth={5} />}
      {/* urat kesal di dahi */}
      {e === 'marah' && <path transform={`translate(110 -120) scale(${1 + 0.12 * Math.sin(f / 3)})`} d="M-22 -6 Q-6 -6 -6 -22 M6 -22 Q6 -6 22 -6 M22 6 Q6 6 6 22 M-6 22 Q-6 6 -22 6" stroke={'#D62828'} strokeWidth={8} fill="none" strokeLinecap="round" />}
    </g>
  )
}

/** Rona wajah (di atas kulit, di bawah rambut): merah saat marah, kebiruan saat takut. */
function Rona({ e, f }: { e: Ekspresi; f: number }) {
  if (e === 'marah') return <circle r={163} fill="#E8473B" opacity={0.16 + 0.06 * Math.sin(f / 4)} />
  if (e === 'takut') return <path d="M-162 -20 Q-150 -168 0 -168 Q150 -168 162 -20 Q0 -70 -162 -20 Z" fill="#6E8BD6" opacity={0.35} />
  return null
}

// ───────────────────────── Rambut, topi, kumis ─────────────────────────
function RambutEl({ jenis, warna, belakang }: { jenis: Rambut; warna: string; belakang?: boolean }) {
  const p = { fill: warna, stroke: INK, strokeWidth: 8, strokeLinejoin: 'round' as const }
  if (belakang) {
    return jenis === 'ekor' ? <path d="M-150 -40 Q-270 -10 -230 140 Q-200 50 -140 20 Z" {...p} /> : null
  }
  switch (jenis) {
    case 'jabrik': {
      const pts: string[] = []
      for (let i = 0; i <= 14; i++) {
        const a = (-188 + i * (196 / 14)) * D, r = i % 2 ? 236 + (i % 3) * 10 : 168
        pts.push(`${(Math.cos(a) * r).toFixed(1)} ${(Math.sin(a) * r).toFixed(1)}`)
      }
      return <path d={`M${pts.join(' L')} C120 -70 60 -120 0 -110 C-60 -120 -120 -70 -166 24 Z`} {...p} />
    }
    case 'poni': return <path d="M-174 20 Q-186 -178 0 -182 Q186 -178 174 20 Q160 -40 128 -66 L104 -54 L84 -78 L56 -58 L28 -82 L0 -60 L-28 -82 L-56 -58 L-84 -78 L-106 -54 L-130 -66 Q-160 -40 -174 20 Z" {...p} />
    case 'botak': return <>
      <path d="M-166 -10 Q-196 -90 -136 -110 Q-150 -60 -132 -24 Z" {...p} />
      <path d="M166 -10 Q196 -90 136 -110 Q150 -60 132 -24 Z" {...p} />
      <path d="M-20 -170 Q-10 -200 10 -186 M10 -170 Q24 -204 40 -184" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
    </>
    default: return <path d="M-160 -60 Q-170 -190 -40 -180 Q20 -230 90 -170 Q170 -150 160 -50 Q120 -120 40 -120 Q-60 -150 -160 -60 Z" {...p} />
  }
}

function Topi({ jenis, warna, aksen }: { jenis: NonNullable<Gaya['topi']>; warna: string; aksen: string }) {
  const p = { stroke: INK, strokeWidth: 8, strokeLinejoin: 'round' as const }
  switch (jenis) {
    case 'pet': return <>
      <path d="M-168 -70 Q-170 -214 0 -214 Q170 -214 168 -70 Q0 -110 -168 -70 Z" fill={warna} {...p} />
      <path d="M-40 -205 Q0 -222 40 -205" stroke={INK} strokeWidth={6} fill="none" />
      <ellipse cx={20} cy={-78} rx={170} ry={28} fill={warna} {...p} />
    </>
    case 'tinggi': return <g transform="rotate(-6)">
      <rect x={-100} y={-330} width={200} height={180} rx={10} fill={warna} {...p} />
      <rect x={-104} y={-200} width={208} height={34} fill={aksen} {...p} />
      <ellipse cx={0} cy={-152} rx={170} ry={30} fill={warna} {...p} />
    </g>
    case 'polisi': return <>
      <path d="M-156 -104 Q-176 -236 0 -246 Q176 -236 156 -104 Z" fill={warna} {...p} />
      <rect x={-156} y={-132} width={312} height={42} rx={8} fill="#141B2E" {...p} />
      <ellipse cx={0} cy={-86} rx={164} ry={26} fill="#141B2E" {...p} />
      <path d="M0 -206 L11 -184 L35 -182 L17 -166 L23 -142 L0 -156 L-23 -142 L-17 -166 L-35 -182 L-11 -184 Z" fill={aksen} {...p} strokeWidth={5} />
    </>
  }
}

function Kumis({ jenis, warna }: { jenis: NonNullable<Gaya['kumis']>; warna: string }) {
  return jenis === 'tebal'
    ? <path d="M-64 62 Q-34 36 5 54 Q44 36 74 62 Q52 86 5 70 Q-42 86 -64 62 Z" fill={warna} stroke={INK} strokeWidth={7} strokeLinejoin="round" />
    : <path d="M5 58 Q-30 38 -70 58 Q-100 70 -92 36 M5 58 Q40 38 80 58 Q110 70 102 36" stroke={warna} strokeWidth={16} fill="none" strokeLinecap="round" />
}

// ───────────────────────── Badan & pakaian ─────────────────────────
function Pakaian({ g, top, bawah, w }: { g: Gaya; top: number; bawah: number; w: number }) {
  const badan = `M${-w} ${bawah} Q${-w - 20} ${top + 10} 0 ${top} Q${w + 20} ${top + 10} ${w} ${bawah} Q0 ${bawah + 20} ${-w} ${bawah} Z`
  const s = { stroke: INK, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const }
  const tengah = (top + bawah) / 2
  return <>
    <path d={badan} fill={g.warnaBaju} strokeWidth={8} {...s} />
    {g.baju === 'jas-lab' && <>
      <path d={`M0 ${top + 2} L0 ${bawah + 8} M-34 ${top + 18} L0 ${top + 70} L34 ${top + 18}`} strokeWidth={6} fill="none" {...s} />
      <rect x={-w + 26} y={tengah} width={40} height={34} rx={6} fill="none" strokeWidth={5} {...s} />
      <path d={`M${-w + 36} ${tengah + 4} L${-w + 36} ${tengah - 26}`} stroke={g.aksen} strokeWidth={8} strokeLinecap="round" />
      <circle cx={12} cy={tengah + 10} r={7} fill={g.aksen} strokeWidth={4} {...s} />
    </>}
    {g.baju === 'jas' && <>
      <path d={`M0 ${top + 2} L0 ${bawah + 8} M-30 ${top + 20} L0 ${top + 70} L30 ${top + 20}`} strokeWidth={6} fill="none" {...s} />
      <circle cx={-50} cy={tengah - 4} r={9} fill={g.aksen} strokeWidth={4} {...s} />
    </>}
    {g.baju === 'kaos' && <>
      {[0.42, 0.62, 0.82].map((k) => <path key={k} d={`M${-w + 6} ${top + (bawah - top) * k} L${w - 6} ${top + (bawah - top) * k}`} stroke={g.aksen} strokeWidth={14} />)}
      <path d={badan} fill="none" strokeWidth={8} {...s} />
      <path d={`M-30 ${top + 8} Q0 ${top + 34} 30 ${top + 8}`} strokeWidth={6} fill="none" {...s} />
    </>}
    {g.baju === 'celemek' && <>
      <path d={`M-52 ${top + 40} L52 ${top + 40} L${w - 14} ${bawah + 10} L${-w + 14} ${bawah + 10} Z`} fill={g.aksen} strokeWidth={6} {...s} />
      <rect x={-30} y={tengah + 6} width={60} height={30} rx={6} fill="none" strokeWidth={5} {...s} />
      <path d={`M-52 ${top + 40} L-40 ${top + 6} M52 ${top + 40} L40 ${top + 6}`} stroke={g.aksen} strokeWidth={10} />
    </>}
    {g.baju === 'setelan' && <>
      <path d={`M-40 ${top + 10} L0 ${top + 110} L40 ${top + 10} Z`} fill="#FFFFFF" strokeWidth={5} {...s} />
      <path d={`M0 ${top + 22} L-14 ${top + 38} L-8 ${top + 120} L0 ${top + 136} L8 ${top + 120} L14 ${top + 38} Z`} fill={g.aksen} strokeWidth={5} {...s} />
      <path d={`M-40 ${top + 10} L-12 ${top + 120} M40 ${top + 10} L12 ${top + 120}`} strokeWidth={6} fill="none" {...s} />
      <path d={`M${w - 46} ${tengah - 30} L${w - 18} ${tengah - 30}`} stroke="#FFFFFF" strokeWidth={8} />
      <path d={`M${w - 30} ${tengah - 26} Q${w - 10} ${tengah + 10} ${w - 40} ${tengah + 30}`} stroke="#E2B33D" strokeWidth={4} fill="none" />
    </>}
    {g.baju === 'seragam' && <>
      <path d={`M0 ${top + 4} L0 ${bawah + 8}`} strokeWidth={6} fill="none" {...s} />
      {[0.3, 0.5, 0.7].map((k) => <circle key={k} cx={14} cy={top + (bawah - top) * k} r={7} fill={g.aksen} strokeWidth={4} {...s} />)}
      <path d={`M-62 ${top + 70} l10 18 l20 2 l-15 13 l5 20 l-20 -11 l-20 11 l5 -20 l-15 -13 l20 -2 Z`} fill={g.aksen} strokeWidth={4} {...s} />
      <rect x={-w + 2} y={bawah - 34} width={2 * w - 4} height={22} fill="#141B2E" strokeWidth={5} {...s} />
      <rect x={-14} y={bawah - 36} width={28} height={26} rx={4} fill={g.aksen} strokeWidth={4} {...s} />
    </>}
  </>
}

// ───────────────────────── Tokoh ─────────────────────────
export type PropsTokoh = {
  /** id pemeran stok atau gaya lengkap */
  id: string | Gaya
  x: number; y: number; f: number
  s?: number; hadap?: 1 | -1
  pose?: NamaPose | Pose | string; ekspresi?: Ekspresi | string
  /** 0..1 dari keras-pelan suara */
  mulut?: number
  /** arah lirikan −1..1 (positif = ke arah hadap) */
  lihat?: number
  /** benda yang dipegang di tangan depan (koordinat tokoh, titik 0,0 = telapak) */
  benda?: React.ReactNode
  bayangan?: boolean
}

export function Tokoh({ id, x, y, f, s = 1, hadap = 1, pose = 'diam', ekspresi = 'biasa', mulut = 0, lihat = 0, benda, bayangan = true }: PropsTokoh) {
  const g = typeof id === 'string' ? PEMERAN[id] ?? PEMERAN.penemu : id
  const seed = typeof id === 'string' ? id.length * 7 + id.charCodeAt(0) : 3
  const P = ambilPose(pose)
  const e = ambilEkspresi(ekspresi)
  const sk = s * (g.skala ?? 1)
  const duduk = num(P.duduk), langkah = num(P.langkah)
  const fase = f / 4.5
  const ayun = Math.sin(fase) * 22 * langkah
  const lompat = Math.abs(Math.sin(f / 5)) * 42 * num(P.lompat)
  const angkat = num(P.loncat) + lompat + Math.abs(Math.sin(fase)) * 8 * langkah
  const gx = Math.sin(f * 2.7) * 5 * num(P.gemetar) + (e === 'takut' ? Math.sin(f * 2.3) * 3 : 0)
  const napas = Math.sin(f / 13 + seed) * 4
  const turun = 70 * duduk // badan turun saat duduk
  const pinggul = -90 + turun
  const w = g.gendut ? 126 : 100
  const top = -270 + turun + napas * 0.5, bawah = -60 + turun
  const bahuY = -230 + turun + napas * 0.5
  const condong = num(P.condong)
  const lambai = Math.sin(f / 3) * 28 * num(P.lambai)

  const lengan = (a: [number, number], ox: number, ayunan: number, warna: string, depan: boolean) => {
    const a1 = (a[0] + ayunan) * D, a2 = (a[1] + ayunan + (depan ? lambai : 0)) * D
    const ex = ox + Math.sin(a1) * 85, ey = bahuY + Math.cos(a1) * 85
    const hx = ex + Math.sin(a2) * 85, hy = ey + Math.cos(a2) * 85
    const d = `M${ox} ${bahuY} L${ex} ${ey} L${hx} ${hy}`
    const jari = num(P.tunjuk) > 0.5 && depan
    return {
      hx, hy,
      el: <g>
        <path d={d} stroke={INK} strokeWidth={46} strokeLinecap="round" strokeLinejoin="round" fill="none" />
        <path d={d} stroke={warna} strokeWidth={31} strokeLinecap="round" strokeLinejoin="round" fill="none" />
        {jari && <path d={`M${hx} ${hy} L${hx + Math.sin(a2) * 46} ${hy + Math.cos(a2) * 46}`} stroke={INK} strokeWidth={22} strokeLinecap="round" />}
        {jari && <path d={`M${hx} ${hy} L${hx + Math.sin(a2) * 46} ${hy + Math.cos(a2) * 46}`} stroke={g.kulit} strokeWidth={10} strokeLinecap="round" />}
        <circle cx={hx} cy={hy} r={26} fill={g.kulit} stroke={INK} strokeWidth={7} />
      </g>,
    }
  }
  const lenganBaju = g.baju === 'kaos' ? g.kulit : g.warnaBaju
  const kb = lengan(P.kb, -70, -ayun, lenganBaju, false)
  const ka = lengan(P.ka, 70, ayun, lenganBaju, true)
  const sepatu = g.sepatu ?? INK
  const kaki = (sisi: number, naikKaki: number) => {
    const tinggi = Math.max(20, 90 - turun) - naikKaki
    const xk = sisi * (duduk > 0.5 ? 50 : 37)
    return <g key={sisi}>
      <rect x={xk - 23} y={pinggul} width={46} height={tinggi + 6} rx={20} fill={g.celana} stroke={INK} strokeWidth={7} />
      <ellipse cx={xk + sisi * 4} cy={pinggul + tinggi + 2} rx={42 + 8 * duduk} ry={20 + 6 * duduk} fill={sepatu} stroke={INK} strokeWidth={sepatu === INK ? 0 : 6} />
    </g>
  }
  const miring = (e === 'bingung' ? Math.sin(f / 7) * 6 : 0) + Math.sin(f / 23 + seed) * 2 + condong * 0.4

  return (
    <g transform={`translate(${x + gx} ${y})`}>
      {bayangan && <ellipse cx={0} cy={6} rx={(g.gendut ? 170 : 150) * sk * (1 - Math.min(0.5, angkat / 300))} ry={22 * sk} fill="#000" opacity={0.16} />}
      <g transform={`translate(0 ${-angkat}) scale(${sk * hadap} ${sk})`}>
        {kb.el}
        {kaki(-1, Math.max(0, Math.sin(fase)) * 26 * langkah)}
        {kaki(1, Math.max(0, -Math.sin(fase)) * 26 * langkah)}
        <g transform={`rotate(${condong} 0 ${pinggul})`}>
          <Pakaian g={g} top={top} bawah={bawah} w={w} />
          {/* kepala bulat besar */}
          <g transform={`translate(0 ${-440 + turun + napas}) rotate(${miring})`}>
            <RambutEl jenis={g.rambut} warna={g.warnaRambut} belakang />
            <circle cx={-166} cy={20} r={30} fill={g.kulit} stroke={INK} strokeWidth={8} />
            <circle cx={166} cy={20} r={30} fill={g.kulit} stroke={INK} strokeWidth={8} />
            <circle r={170} fill={g.kulit} stroke={INK} strokeWidth={9} />
            <Rona e={e} f={f} />
            <RambutEl jenis={g.rambut} warna={g.warnaRambut} />
            <Wajah e={e} mulut={mulut} f={f} seed={seed} lihat={lihat} kulit={g.kulit} kacamata={g.kacamata} />
            {g.kumis && <Kumis jenis={g.kumis} warna={g.warnaRambut === '#EDEDF2' ? '#D9D9E2' : g.warnaRambut} />}
            {g.topi && <Topi jenis={g.topi} warna={g.warnaTopi ?? INK} aksen={g.aksen} />}
          </g>
        </g>
        {ka.el}
        {benda && <g transform={`translate(${ka.hx} ${ka.hy})`}>{benda}</g>}
      </g>
    </g>
  )
}

/** Titik di atas kepala tokoh (untuk simbol !/?, bola lampu ide). */
export const atasKepala = (x: number, y: number, s = 1, id = 'penemu') => {
  const sk = s * (PEMERAN[id]?.skala ?? 1)
  return { x, y: y - 680 * sk }
}
