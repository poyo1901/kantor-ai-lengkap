/**
 * Pustaka gaya TEATER: tokoh berkostum (kepala besar, badan berbaju, garis tinta tebal + tepi putih) dan latar
 * "properti panggung" yang digambar dengan garis & warna yang sama, berlapis dan ikut bergerak.
 * Tanpa filter SVG per frame (tepi putih = garis putih tebal di belakang garis tinta) supaya render cepat.
 * Kanvas 1080×1920; semua animasi dihitung dari frame (deterministik).
 */
import React from 'react'
import { Easing, interpolate } from 'remotion'

export const INK = '#1B1A22'
const CL = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const
const EIO = Easing.inOut(Easing.cubic)
export const iv = (f: number, inp: number[], out: number[], easing: (t: number) => number = EIO) =>
  interpolate(f, inp.reduce<number[]>((a, v, i) => { a.push(i > 0 && v <= a[i - 1] ? a[i - 1] + 0.01 : v); return a }, []),
    out, { ...CL, easing })
export const pop = (f: number, mulai: number, lama = 8) => iv(f, [mulai, mulai + lama], [0, 1], Easing.out(Easing.back(2.2)))
const D = Math.PI / 180
const rnd = (i: number) => { const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x) }

/** Garis bertepi putih (gaya stiker) tanpa filter: putih tebal di belakang, tinta di depan. */
function Tepi({ d, w = 12, fill = 'none', putih = 10 }: { d: string; w?: number; fill?: string; putih?: number }) {
  return <>
    <path d={d} fill="none" stroke="#FFFFFF" strokeWidth={w + putih * 2} strokeLinecap="round" strokeLinejoin="round" />
    <path d={d} fill={fill} stroke={INK} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" />
  </>
}

// ───────────────────────── Tokoh ─────────────────────────
export type Ekspresi = 'biasa' | 'kaget' | 'senang' | 'bingung' | 'tenang' | 'harap'
export type Kostum = {
  baju: string; bajuGelap: string; bawah: string; kulit?: string
  topi?: 'peci' | 'ikat' | 'mahkota' | null; selendang?: string
}
export type Gerak = {
  ka?: [number, number]; kb?: [number, number] // lengan depan/belakang: sudut atas & bawah (0 = lurus ke bawah)
  duduk?: boolean; condong?: number; tolehan?: number; loncat?: number
}

/** Tokoh berkostum. (x, y) = titik tanah di bawah kaki (atau di bawah pantat bila duduk). Tinggi ±560 px pada s=1. */
export function Tokoh({ x, y, f, s = 1, hadap = 1, kostum, gerak = {}, ekspresi = 'biasa', mulut = 0, lihat = 0, bayangan = true }: {
  x: number; y: number; f: number; s?: number; hadap?: 1 | -1; kostum: Kostum; gerak?: Gerak
  ekspresi?: Ekspresi; mulut?: number; lihat?: number; bayangan?: boolean
}) {
  const { ka = [14, 10], kb = [-12, -8], duduk = false, condong = 0, tolehan = 0, loncat = 0 } = gerak
  const napas = Math.sin(f / 13) * 4
  const pinggul = duduk ? -40 : -230
  const leherY = pinggul - 200 + napas
  const cd = condong * D
  const leher: [number, number] = [Math.sin(cd) * 200, pinggul - Math.cos(cd) * 200 + napas]
  const bahu: [number, number] = [leher[0] * 0.93, pinggul + (leher[1] - pinggul) * 0.9]
  const lengan = (a: [number, number]) => {
    const p1: [number, number] = [bahu[0] + Math.sin(a[0] * D) * 100, bahu[1] + Math.cos(a[0] * D) * 100]
    const p2: [number, number] = [p1[0] + Math.sin(a[1] * D) * 95, p1[1] + Math.cos(a[1] * D) * 95]
    return { d: `M${bahu[0]} ${bahu[1]} L${p1[0]} ${p1[1]} L${p2[0]} ${p2[1]}`, tangan: p2 }
  }
  const L1 = lengan(kb), L2 = lengan(ka)
  const kedip = (f % 89) < 4 ? 0.12 : 1
  const kaget = ekspresi === 'kaget'
  const mataH = (kaget ? 22 : ekspresi === 'tenang' ? 3 : 16) * (ekspresi === 'tenang' ? 1 : kedip)
  const geleng = ekspresi === 'bingung' ? Math.sin(f / 5) * 4 : 0
  const kepalaRot = tolehan + geleng + Math.sin(f / 21) * 2 + (ekspresi === 'harap' ? -6 : 0)
  const kulit = kostum.kulit ?? '#FFFFFF'
  return (
    <g transform={`translate(${x} ${y - loncat})`}>
      {bayangan && <ellipse cx={0} cy={loncat * 0.9 + 4} rx={(duduk ? 150 : 95) * s * (1 - loncat / 600)} ry={22 * s} fill="#000" opacity={0.22} />}
      <g transform={`scale(${s * hadap} ${s})`}>
        {/* lengan belakang */}
        <Tepi d={L1.d} w={16} />
        {/* kaki */}
        {duduk
          ? <Tepi d="M-120 -10 Q-60 -60 0 -40 Q60 -60 120 -10 Q60 20 0 6 Q-60 20 -120 -10 Z" w={10} fill={kostum.bawah} />
          : <>
            <Tepi d={`M-26 ${pinggul + 30} L-34 -6`} w={18} />
            <Tepi d={`M26 ${pinggul + 30} L34 -6`} w={18} />
            <Tepi d={`M-58 ${pinggul + 20} L58 ${pinggul + 20} L66 ${pinggul + 140} L-66 ${pinggul + 140} Z`} w={10} fill={kostum.bawah} />
          </>}
        {/* badan berbaju */}
        <g transform={`rotate(${condong} 0 ${pinggul})`}>
          <Tepi d={`M-70 ${pinggul + 30} Q-82 ${leherY + 70} -46 ${leherY + 18} Q0 ${leherY} 46 ${leherY + 18} Q82 ${leherY + 70} 70 ${pinggul + 30} Q0 ${pinggul + 48} -70 ${pinggul + 30} Z`}
            w={10} fill={kostum.baju} />
          <path d={`M-8 ${leherY + 22} L-8 ${pinggul + 30}`} stroke={kostum.bajuGelap} strokeWidth={10} />
          {kostum.selendang && <path d={`M-50 ${leherY + 26} Q10 ${leherY + 90} 60 ${pinggul + 10}`} stroke={kostum.selendang} strokeWidth={26} fill="none" strokeLinecap="round" />}
        </g>
        {/* kepala */}
        <g transform={`translate(${leher[0]} ${leher[1] - 92}) rotate(${kepalaRot})`}>
          <circle r={108} fill="#FFFFFF" />
          <circle r={98} fill={kulit} stroke={INK} strokeWidth={11} />
          {kostum.topi === 'peci' && <path d="M-80 -46 L-74 -104 Q0 -124 74 -104 L80 -46 Q0 -64 -80 -46 Z" fill={INK} />}
          {kostum.topi === 'ikat' && <path d="M-96 -34 Q0 -72 96 -34 L94 -12 Q0 -50 -94 -12 Z" fill="#B23A2E" stroke={INK} strokeWidth={7} />}
          {kostum.topi === 'mahkota' && <path d="M-60 -84 L-60 -134 L-30 -106 L0 -144 L30 -106 L60 -134 L60 -84 Z" fill="#F2C744" stroke={INK} strokeWidth={8} />}
          <g transform={`translate(${18 + lihat * 14} 8)`}>
            {/* alis */}
            <path d={kaget ? 'M-46 -52 Q-28 -66 -10 -54 M20 -54 Q38 -66 56 -52' : ekspresi === 'bingung' ? 'M-46 -40 L-10 -48 M20 -54 Q38 -44 56 -46' : ekspresi === 'harap' ? 'M-46 -42 Q-28 -52 -10 -48 M20 -48 Q38 -52 56 -42' : 'M-44 -44 Q-28 -50 -12 -46 M22 -46 Q38 -50 54 -44'}
              stroke={INK} strokeWidth={8} fill="none" strokeLinecap="round" />
            {ekspresi === 'tenang'
              ? <path d="M-40 -12 Q-28 -2 -16 -12 M26 -12 Q38 -2 50 -12" stroke={INK} strokeWidth={8} fill="none" strokeLinecap="round" />
              : <><ellipse cx={-28} cy={-14} rx={kaget ? 15 : 11} ry={mataH} fill={INK} />
                <ellipse cx={38} cy={-14} rx={kaget ? 15 : 11} ry={mataH} fill={INK} />
                {mataH > 8 && <><circle cx={-24} cy={-20} r={4} fill="#FFF" /><circle cx={42} cy={-20} r={4} fill="#FFF" /></>}</>}
            {/* mulut: bicara mengikuti suara */}
            {mulut > 0.08
              ? <path d={`M-14 34 Q6 ${30 - 4 * mulut} 26 34 Q24 ${44 + 30 * mulut} 6 ${46 + 32 * mulut} Q-12 ${44 + 30 * mulut} -14 34 Z`} fill="#5A1E24" stroke={INK} strokeWidth={7} strokeLinejoin="round" />
              : kaget ? <ellipse cx={6} cy={44} rx={12} ry={16} fill="#5A1E24" stroke={INK} strokeWidth={7} />
                : <path d={ekspresi === 'bingung' ? 'M-12 42 Q6 34 24 44' : 'M-14 36 Q6 54 26 36'} stroke={INK} strokeWidth={8} fill="none" strokeLinecap="round" />}
            {(ekspresi === 'senang' || ekspresi === 'harap') && <><circle cx={-52} cy={20} r={12} fill="#F4A3A3" opacity={0.6} /><circle cx={64} cy={20} r={12} fill="#F4A3A3" opacity={0.6} /></>}
          </g>
        </g>
        {/* lengan depan + tangan */}
        <Tepi d={L2.d} w={16} />
        <circle cx={L2.tangan[0]} cy={L2.tangan[1]} r={15} fill={kulit} stroke={INK} strokeWidth={8} />
        <circle cx={L1.tangan[0]} cy={L1.tangan[1]} r={14} fill={kulit} stroke={INK} strokeWidth={8} />
      </g>
    </g>
  )
}

/** Simbol emosi yang meletup di atas kepala: '!' atau '?'. */
export function Simbol({ x, y, f, mulai, jenis }: { x: number; y: number; f: number; mulai: number; jenis: '!' | '?' }) {
  const p = pop(f, mulai)
  if (p <= 0) return null
  return (
    <g transform={`translate(${x} ${y + Math.sin(f / 6) * 6}) scale(${p}) rotate(${jenis === '!' ? -8 : 10})`}>
      <text x={0} y={0} textAnchor="middle" fontFamily="Arial Black, Arial, sans-serif" fontWeight={900} fontSize={170}
        fill={jenis === '!' ? '#FFD23F' : '#FFFFFF'} stroke={INK} strokeWidth={12} paintOrder="stroke">{jenis}</text>
    </g>
  )
}

/** Garis kejut (seperti komik) mengelilingi titik. */
export function Kejut({ x, y, f, mulai }: { x: number; y: number; f: number; mulai: number }) {
  const p = iv(f, [mulai, mulai + 6, mulai + 16], [0, 1, 0])
  if (p <= 0) return null
  return <g opacity={p}>{Array.from({ length: 10 }, (_, i) => {
    const a = i * 36 * D, r1 = 150, r2 = 150 + 70 * p
    return <line key={i} x1={x + Math.cos(a) * r1} y1={y + Math.sin(a) * r1} x2={x + Math.cos(a) * r2} y2={y + Math.sin(a) * r2}
      stroke={INK} strokeWidth={12} strokeLinecap="round" />
  })}</g>
}

// ───────────────────────── Properti panggung: sungai subuh ─────────────────────────
/** Langit subuh + matahari terbit + bukit jauh (lapisan paling belakang, bergeser paling lambat). */
export function LangitSubuh({ f, geser = 0 }: { f: number; geser?: number }) {
  return (
    <g transform={`translate(${geser * 0.15} 0)`}>
      <defs>
        <linearGradient id="t-langit" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#7C8FD0" /><stop offset="0.55" stopColor="#F2A9A0" /><stop offset="1" stopColor="#FFD9A0" />
        </linearGradient>
        <radialGradient id="t-mentari"><stop offset="0" stopColor="#FFF4C8" /><stop offset="0.4" stopColor="#FFE08A" stopOpacity="0.7" /><stop offset="1" stopColor="#FFE08A" stopOpacity="0" /></radialGradient>
      </defs>
      <rect x={-400} y={-400} width={1900} height={1500} fill="url(#t-langit)" />
      <circle cx={700} cy={760} r={300} fill="url(#t-mentari)" />
      <circle cx={700} cy={760} r={86} fill="#FFF1C2" stroke={INK} strokeWidth={8} />
      {[0, 1, 2].map((i) => {
        const cx = ((i * 420 + f * (0.6 + i * 0.2)) % 1700) - 300
        return <path key={i} d={`M${cx} ${300 + i * 110} q40 -50 90 -10 q40 -40 90 0 q50 0 40 40 h-230 q-30 -20 10 -30 z`}
          fill="#FFF3E8" stroke={INK} strokeWidth={7} strokeLinejoin="round" opacity={0.95} />
      })}
      <path d="M-400 900 Q-150 740 120 860 Q380 720 640 850 Q900 740 1500 880 L1500 1100 L-400 1100 Z" fill="#8E86B8" stroke={INK} strokeWidth={8} />
    </g>
  )
}

function Pohon({ x, y, s, f, i, warna }: { x: number; y: number; s: number; f: number; i: number; warna: string }) {
  const sw = Math.sin(f / 24 + i) * 3
  return (
    <g transform={`translate(${x} ${y}) scale(${s}) rotate(${sw} 0 0)`}>
      <path d="M-14 0 L-10 -170 L10 -170 L14 0 Z" fill="#6B4A33" stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      <path d="M-110 -150 Q-130 -250 -40 -270 Q-10 -350 70 -300 Q150 -300 130 -210 Q170 -150 90 -130 Q0 -110 -110 -150 Z"
        fill={warna} stroke={INK} strokeWidth={9} strokeLinejoin="round" />
      <path d="M-60 -200 Q-30 -230 0 -210 M30 -250 Q60 -270 80 -240" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" opacity={0.5} />
    </g>
  )
}

/** Hutan tepi sungai kiri & kanan (lapisan tengah). */
export function TepiHutan({ f, geser = 0 }: { f: number; geser?: number }) {
  return (
    <g transform={`translate(${geser * 0.45} 0)`}>
      <path d="M-400 1010 Q-100 960 260 1010 L260 1060 L-400 1060 Z" fill="#4E7A4A" stroke={INK} strokeWidth={8} />
      <path d="M820 1010 Q1100 960 1500 1000 L1500 1060 L820 1060 Z" fill="#4E7A4A" stroke={INK} strokeWidth={8} />
      {[[-250, 1010, 1.15], [-60, 1020, 0.95], [140, 1015, 0.8], [880, 1015, 0.85], [1060, 1010, 1.05], [1270, 1020, 1.2]].map(([x, y, s], i) =>
        <Pohon key={i} x={x} y={y} s={s} f={f} i={i} warna={i % 2 ? '#6FA35A' : '#5E9150'} />)}
    </g>
  )
}

/** Air sungai: gradasi + riak bergerak + kilau matahari + kabut mengalir. */
export function AirSungai({ f, geser = 0 }: { f: number; geser?: number }) {
  return (
    <g transform={`translate(${geser * 0.7} 0)`}>
      <defs>
        <linearGradient id="t-air" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#E7B4A8" /><stop offset="0.25" stopColor="#8FA9C9" /><stop offset="1" stopColor="#4E6E96" />
        </linearGradient>
      </defs>
      <rect x={-400} y={1040} width={1900} height={1100} fill="url(#t-air)" />
      <path d="M-400 1040 L1500 1040" stroke={INK} strokeWidth={8} />
      {/* pantulan matahari */}
      {Array.from({ length: 7 }, (_, i) => <rect key={i} x={700 - 70 + Math.sin(f / 7 + i) * 18 - i * 6} y={1070 + i * 34} width={140 + i * 12} height={9} rx={5} fill="#FFF1C2" opacity={0.75 - i * 0.08} />)}
      {/* riak */}
      {Array.from({ length: 18 }, (_, i) => {
        const yy = 1110 + (i % 9) * 90 + (i > 8 ? 45 : 0)
        const xx = ((rnd(i) * 1700 + f * (1.2 + (i % 3) * 0.4)) % 1900) - 400
        return <path key={i} d={`M${xx} ${yy} q30 -14 60 0 q30 14 60 0`} stroke="#FFFFFF" strokeWidth={6} fill="none" strokeLinecap="round" opacity={0.55} />
      })}
    </g>
  )
}

/** Kabut tipis yang mengalir pelan di atas air. */
export function Kabut({ f, y = 1060, opacity = 0.55 }: { f: number; y?: number; opacity?: number }) {
  return <g opacity={opacity}>{[0, 1, 2].map((i) => {
    const xx = ((i * 650 + f * (1 + i * 0.5)) % 2200) - 600
    return <ellipse key={i} cx={xx} cy={y + i * 40} rx={420} ry={46} fill="#FFFFFF" opacity={0.6} />
  })}</g>
}

/** Lapisan depan: alang-alang & daun besar di tepi bawah (bergerak paling cepat saat kamera bergeser). */
export function RumputDepan({ f, geser = 0, sisi = 'dua' }: { f: number; geser?: number; sisi?: 'kiri' | 'kanan' | 'dua' }) {
  const helai = (bx: number, i: number) => {
    const g = Math.sin(f / 12 + i * 0.7) * 10
    return <path key={`${bx}-${i}`} d={`M${bx + i * 26} 1960 Q${bx + i * 26 + g} 1760 ${bx + i * 26 + 20 + g * 1.6} ${1600 + (i % 3) * 60}`}
      stroke="#2F5A35" strokeWidth={22} fill="none" strokeLinecap="round" />
  }
  return (
    <g transform={`translate(${geser * 1.3} 0)`}>
      {(sisi !== 'kanan') && Array.from({ length: 7 }, (_, i) => helai(-80, i))}
      {(sisi !== 'kiri') && Array.from({ length: 7 }, (_, i) => helai(960, i))}
    </g>
  )
}

/** Rakit bambu tampak samping di atas air, ikut ombak. */
export function Rakit({ x, y, f, w = 460 }: { x: number; y: number; f: number; w?: number }) {
  return (
    <g transform={`translate(${x} ${y + Math.sin(f / 18) * 5}) rotate(${Math.sin(f / 25) * 1.2})`}>
      <ellipse cx={0} cy={30} rx={w * 0.6} ry={22} fill="#2E4A6E" opacity={0.35} />
      {[0, 1, 2].map((i) => <rect key={i} x={-w / 2} y={-14 + i * 14} width={w} height={26} rx={13} fill={i === 1 ? '#C9A45C' : '#D9B66E'} stroke={INK} strokeWidth={8} />)}
      {[-0.35, 0, 0.35].map((k) => <path key={k} d={`M${k * w} -16 L${k * w} 36`} stroke="#8A5A34" strokeWidth={10} />)}
    </g>
  )
}

/** Buih bercahaya (gumpalan putih bergaris tinta) + pendar. */
export function BuihAjaib({ x, y, f, s = 1, nyala = 1 }: { x: number; y: number; f: number; s?: number; nyala?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <circle cx={0} cy={-60} r={260} fill="url(#t-mentari)" opacity={nyala * 0.9} />
      {Array.from({ length: 9 }, (_, i) => {
        const a = i * 40 * D + f / 30
        return <circle key={i} cx={Math.cos(a) * 110} cy={Math.sin(a) * 26} r={34 + (i % 3) * 10 + Math.sin(f / 7 + i) * 4}
          fill="#FFFFFF" stroke={INK} strokeWidth={7} />
      })}
      {Array.from({ length: 5 }, (_, i) => {
        const tw = 0.5 + 0.5 * Math.sin(f / 5 + i * 2)
        return <path key={i} transform={`translate(${-140 + i * 70} ${-120 - (i % 2) * 60}) scale(${0.7 + tw * 0.7})`}
          d="M0 -18 L4 -4 L18 0 L4 4 L0 18 L-4 4 L-18 0 L-4 -4 Z" fill="#FFF6C9" stroke={INK} strokeWidth={4} opacity={tw} />
      })}
    </g>
  )
}

/** Bayi bercahaya berbungkus kain, ekspresif. */
export function BayiAjaib({ x, y, f, s = 1, mulut = 0, ekspresi = 'tenang' as 'tenang' | 'senyum' }: {
  x: number; y: number; f: number; s?: number; mulut?: number; ekspresi?: 'tenang' | 'senyum'
}) {
  const b = Math.sin(f / 15) * 6
  return (
    <g transform={`translate(${x} ${y + b}) scale(${s})`}>
      <Tepi d="M-80 10 Q-96 120 0 132 Q96 120 80 10 Q40 -16 0 -10 Q-40 -16 -80 10 Z" w={10} fill="#FFF0D0" />
      <circle cy={-56} r={74} fill="#FFFFFF" />
      <circle cy={-56} r={64} fill="#FFFFFF" stroke={INK} strokeWidth={10} />
      <path d="M-6 -118 Q10 -138 22 -120" stroke={INK} strokeWidth={8} fill="none" strokeLinecap="round" />
      {ekspresi === 'tenang'
        ? <path d="M-34 -62 Q-24 -54 -14 -62 M14 -62 Q24 -54 34 -62" stroke={INK} strokeWidth={7} fill="none" strokeLinecap="round" />
        : <><ellipse cx={-22} cy={-62} rx={8} ry={11} fill={INK} /><ellipse cx={24} cy={-62} rx={8} ry={11} fill={INK} /></>}
      {mulut > 0.08
        ? <ellipse cx={2} cy={-26} rx={10} ry={4 + 12 * mulut} fill="#5A1E24" stroke={INK} strokeWidth={5} />
        : <path d="M-10 -30 Q2 -20 14 -30" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />}
      <circle cx={-40} cy={-38} r={9} fill="#F4A3A3" opacity={0.6} /><circle cx={44} cy={-38} r={9} fill="#F4A3A3" opacity={0.6} />
    </g>
  )
}

/** Riak cahaya melebar saat tokoh ajaib bicara. */
export function RiakCahaya({ x, y, f, kuat = 1 }: { x: number; y: number; f: number; kuat?: number }) {
  return <g>{Array.from({ length: 3 }, (_, i) => {
    const p = ((f + i * 18) % 54) / 54
    return <ellipse key={i} cx={x} cy={y} rx={80 + p * 340} ry={20 + p * 80} fill="none" stroke="#FFF3C4" strokeWidth={7} opacity={(1 - p) * 0.8 * kuat} />
  })}</g>
}

/** Kamera: [titik fokus x, y, zoom] + getar. Membungkus seluruh panggung. */
export function Kamera({ cam, getar = 0, f, children }: { cam: [number, number, number]; getar?: number; f: number; children: React.ReactNode }) {
  const [cx, cy, s] = cam
  const gx = getar ? Math.sin(f * 2.3) * getar : 0, gy = getar ? Math.cos(f * 2.9) * getar * 0.7 : 0
  return (
    <svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
      <g transform={`translate(${540 + gx} ${960 + gy}) scale(${s}) translate(${-cx} ${-cy})`}>{children}</g>
    </svg>
  )
}
