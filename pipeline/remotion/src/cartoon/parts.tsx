/**
 * Pustaka kartun 2D (SVG murni, digambar dengan kode) — dipakai ulang di semua video agar tokoh & properti konsisten.
 * Semua koordinat dalam kanvas 1080×1920. Animasi dihitung dari `frame` (deterministik → aman untuk render Remotion).
 */
import React from 'react'

export const SKIN = '#E9B98E'
export const SKIN_SHADE = '#D39C70'
export const HAIR = '#1C1B22'
export const SHIRT = '#F4F1E8'
export const PANTS = '#2F3E5C'
export const WOOD = '#9A6B3F'
export const WOOD_DARK = '#6E4A2A'
export const HORIZON = 840

/** Angka acak stabil per indeks. */
export const rnd = (i: number) => {
  const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453
  return x - Math.floor(x)
}

export type SkyMood = 'sunset' | 'night' | 'dawn' | 'storm' | 'day'
const SKIES: Record<SkyMood, [string, string, string]> = {
  sunset: ['#2B1E4F', '#E0607E', '#FFC46B'],
  night: ['#060B1F', '#14204A', '#2A3A6E'],
  dawn: ['#6C8FC7', '#F2B5A0', '#FFE3B3'],
  storm: ['#2E3440', '#4C566A', '#6B7586'],
  day: ['#3E8EDE', '#8CC8F2', '#CDEBFB'],
}
const SEAS: Record<SkyMood, [string, string, string]> = {
  sunset: ['#3E3A78', '#2C2A5E', '#1D1C44'],
  night: ['#0F1838', '#0B1229', '#070C1C'],
  dawn: ['#4F79A8', '#3B6290', '#2A4B74'],
  storm: ['#3B4656', '#2E3846', '#222A36'],
  day: ['#2D7BC4', '#2366A8', '#1A528C'],
}

export function Sky({ mood }: { mood: SkyMood }) {
  const [a, b, c] = SKIES[mood]
  return (
    <>
      <defs>
        <linearGradient id={`sky-${mood}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={a} />
          <stop offset="0.6" stopColor={b} />
          <stop offset="1" stopColor={c} />
        </linearGradient>
      </defs>
      <rect x={-200} y={-200} width={1480} height={HORIZON + 260} fill={`url(#sky-${mood})`} />
    </>
  )
}

export function Stars({ frame }: { frame: number }) {
  return (
    <g>
      {Array.from({ length: 60 }, (_, i) => {
        const tw = 0.5 + 0.5 * Math.sin(frame / 10 + i)
        return <circle key={i} cx={rnd(i) * 1080} cy={rnd(i + 99) * 900} r={1.5 + rnd(i + 7) * 2.5} fill="#FFFFFF" opacity={0.3 + tw * 0.6} />
      })}
    </g>
  )
}

export function Sun({ x, y, r = 110, color = '#FFD27A', glow = true }: { x: number; y: number; r?: number; color?: string; glow?: boolean }) {
  return (
    <g>
      {glow && <circle cx={x} cy={y} r={r * 2.4} fill={color} opacity={0.18} />}
      {glow && <circle cx={x} cy={y} r={r * 1.5} fill={color} opacity={0.3} />}
      <circle cx={x} cy={y} r={r} fill={color} />
    </g>
  )
}

export function Cloud({ x, y, s = 1, color = '#FFFFFF', opacity = 0.9 }: { x: number; y: number; s?: number; color?: string; opacity?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} opacity={opacity} fill={color}>
      <ellipse cx={0} cy={0} rx={120} ry={46} />
      <ellipse cx={-70} cy={8} rx={70} ry={36} />
      <ellipse cx={60} cy={-22} rx={80} ry={52} />
      <ellipse cx={120} cy={10} rx={60} ry={30} />
    </g>
  )
}

function wavePath(y: number, amp: number, len: number, phase: number) {
  let d = `M -200 ${y}`
  for (let x = -200; x <= 1280; x += 20) {
    d += ` L ${x} ${(y + Math.sin((x / len) * Math.PI * 2 + phase) * amp + Math.sin((x / (len * 0.43)) * Math.PI * 2 - phase * 1.3) * amp * 0.35).toFixed(1)}`
  }
  return d + ' L 1280 2200 L -200 2200 Z'
}

/** Laut berlapis dengan ombak bergerak. `rough` = badai. */
export function Sea({ mood, frame, rough = 1 }: { mood: SkyMood; frame: number; rough?: number }) {
  const [a, b, c] = SEAS[mood]
  const t = frame / 30
  return (
    <g>
      <path d={wavePath(HORIZON, 6 * rough, 260, t * 1.2)} fill={a} />
      <path d={wavePath(HORIZON + 160, 14 * rough, 340, -t * 1.6)} fill={b} />
      <path d={wavePath(HORIZON + 420, 22 * rough, 420, t * 2)} fill={c} />
      {Array.from({ length: 14 }, (_, i) => {
        const x = ((rnd(i) * 1300 + frame * (1 + rnd(i + 3))) % 1400) - 160
        const y = HORIZON + 40 + rnd(i + 5) * 700
        return <path key={i} d={`M ${x} ${y} q 20 -10 40 0`} stroke="#FFFFFF" strokeWidth={4} fill="none" opacity={0.25} strokeLinecap="round" />
      })}
    </g>
  )
}

/** Naik-turun mengikuti ombak. */
export const bob = (frame: number, amp = 12, speed = 1) => Math.sin((frame / 30) * Math.PI * speed) * amp
export const tilt = (frame: number, amp = 3, speed = 1) => Math.sin((frame / 30) * Math.PI * speed * 0.8 + 1) * amp

export function Raft({ x, y, w = 420, frame }: { x: number; y: number; w?: number; frame: number }) {
  const planks = 6
  const pw = w / planks
  return (
    <g transform={`translate(${x} ${y + bob(frame)}) rotate(${tilt(frame)})`}>
      <ellipse cx={0} cy={44} rx={w * 0.62} ry={26} fill="#000" opacity={0.18} />
      {Array.from({ length: planks }, (_, i) => (
        <rect key={i} x={-w / 2 + i * pw} y={0} width={pw - 6} height={44} rx={8} fill={i % 2 ? WOOD : '#A87A4B'} stroke={WOOD_DARK} strokeWidth={4} />
      ))}
      <rect x={-w / 2 - 10} y={12} width={w + 20} height={14} rx={6} fill={WOOD_DARK} />
    </g>
  )
}

export type Pose = 'sit' | 'bend' | 'canvas' | 'reach' | 'weak' | 'cling'

/** Tampilan tokoh — ganti warna untuk tokoh lain (default = Poon Lim). */
export type Look = { skin: string; skinShade: string; hair: string; shirt: string; pants: string }
export const DEFAULT_LOOK: Look = { skin: SKIN, skinShade: SKIN_SHADE, hair: HAIR, shirt: SHIRT, pants: PANTS }

/** Tokoh manusia kartun duduk (berkedip, bernapas, 6 pose tangan). (x,y) = titik duduk. */
export function Hero({ x, y, s = 1, pose = 'sit', frame, rot = 0, look }: {
  x: number; y: number; s?: number; pose?: Pose; frame: number; rot?: number; look?: Partial<Look>
}) {
  const L = { ...DEFAULT_LOOK, ...look }
  const blink = frame % 96 < 4
  const breathe = Math.sin(frame / 18) * 2
  const headTilt = pose === 'weak' || pose === 'cling' ? 14 : Math.sin(frame / 40) * 3
  const wiggle = Math.sin(frame / 5) * 6
  // posisi tangan [kiri, kanan] per pose (relatif terhadap titik duduk)
  const hands: Record<Pose, [number, number, number, number]> = {
    sit: [40, -70, 80, -62],
    bend: [-6 + wiggle * 0.4, -128, 44 - wiggle * 0.4, -128],
    canvas: [-120, -330, 120, -330],
    reach: [50, -70, 190 + Math.sin(frame / 8) * 14, -230],
    weak: [-30, -40, 50, -36],
    cling: [-130, -10, 150, -10],
  }
  const [lx, ly, rx, ry] = hands[pose]
  const lean = pose === 'cling' ? 58 : pose === 'weak' ? 12 : pose === 'bend' ? 8 : 0
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
      {/* kaki duduk */}
      <path d="M -36 -18 L 74 -22 L 66 20" stroke={L.pants} strokeWidth={46} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M -10 -14 L 96 -12 L 104 22" stroke={L.pants} strokeWidth={42} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={0.92} />
      <ellipse cx={70} cy={26} rx={22} ry={11} fill={L.skinShade} />
      <ellipse cx={108} cy={28} rx={22} ry={11} fill={L.skin} />
      <g transform={`rotate(${lean} 0 -20)`}>
        {/* lengan belakang */}
        <path d={`M -34 -150 Q ${(lx - 34) / 2 - 20} ${(ly - 150) / 2 + 30} ${lx} ${ly}`} stroke={L.skinShade} strokeWidth={26} fill="none" strokeLinecap="round" />
        {/* badan (kaus dalam putih) */}
        <rect x={-50} y={-176 + breathe} width={100} height={164 - breathe} rx={34} fill={L.shirt} />
        <path d="M -30 -176 Q 0 -140 30 -176" fill={L.skin} transform={`translate(0 ${breathe})`} />
        {/* kepala */}
        <g transform={`translate(0 ${-236 + breathe}) rotate(${headTilt})`}>
          <rect x={-14} y={30} width={28} height={30} fill={L.skinShade} />
          <circle cx={0} cy={0} r={58} fill={L.skin} />
          <path d="M -60 -6 Q -62 -66 0 -66 Q 62 -66 60 -6 Q 46 -40 0 -38 Q -30 -40 -60 -6 Z" fill={L.hair} />
          <ellipse cx={-20} cy={4} rx={7} ry={blink ? 1.5 : 9} fill={L.hair} />
          <ellipse cx={20} cy={4} rx={7} ry={blink ? 1.5 : 9} fill={L.hair} />
          <path d={pose === 'weak' || pose === 'cling' ? 'M -14 30 Q 0 24 14 30' : 'M -14 26 Q 0 36 14 26'} stroke={L.hair} strokeWidth={5} fill="none" strokeLinecap="round" />
          <ellipse cx={-36} cy={20} rx={9} ry={5} fill="#E58C7A" opacity={0.5} />
          <ellipse cx={36} cy={20} rx={9} ry={5} fill="#E58C7A" opacity={0.5} />
        </g>
        {/* lengan depan */}
        <path d={`M 34 -150 Q ${(rx + 34) / 2 + 24} ${(ry - 150) / 2 + 26} ${rx} ${ry}`} stroke={L.skin} strokeWidth={26} fill="none" strokeLinecap="round" />
        <circle cx={lx} cy={ly} r={16} fill={L.skinShade} />
        <circle cx={rx} cy={ry} r={16} fill={L.skin} />
        {pose === 'canvas' && (
          <path d={`M ${lx - 30} ${ly - 10} Q 0 ${ly + 40 + Math.sin(frame / 6) * 10} ${rx + 30} ${ry - 10} L ${rx + 10} ${ry + 30} Q 0 ${ly + 90} ${lx - 10} ${ly + 30} Z`} fill="#D9C9A0" stroke="#B8A57A" strokeWidth={5} />
        )}
      </g>
    </g>
  )
}

/** Kapal kargo 1940-an. `sink` 0..1 = tenggelam & miring. */
export function Ship({ x, y, s = 1, sink = 0 }: { x: number; y: number; s?: number; sink?: number }) {
  return (
    <g transform={`translate(${x} ${y + sink * 160}) rotate(${sink * 18}) scale(${s})`}>
      <path d="M -330 0 L 330 0 L 280 90 L -300 90 Z" fill="#3A4458" />
      <path d="M -330 0 L 330 0 L 326 8 L -328 8 Z" fill="#8FA3C4" opacity={0.6} />
      <rect x={-330} y={-12} width={660} height={16} fill="#8B2E2E" />
      <rect x={-120} y={-110} width={220} height={98} rx={6} fill="#D9D4C7" />
      <rect x={-90} y={-160} width={140} height={52} rx={6} fill="#C9C3B4" />
      {[-100, -60, -20, 20, 60].map(wx => <rect key={wx} x={wx} y={-90} width={24} height={20} rx={3} fill="#FFD27A" opacity={0.85} />)}
      <rect x={-20} y={-250} width={56} height={96} fill="#2A2A2A" />
      <rect x={-20} y={-236} width={56} height={16} fill="#8B2E2E" />
      <line x1={-260} y1={-12} x2={-260} y2={-200} stroke="#2A2A2A" strokeWidth={8} />
      <line x1={250} y1={-12} x2={250} y2={-170} stroke="#2A2A2A" strokeWidth={8} />
    </g>
  )
}

/** Ledakan: kilatan, bola api mengembang, asap naik. `t` = frame sejak ledakan. */
export function Explosion({ x, y, t }: { x: number; y: number; t: number }) {
  if (t < 0) return null
  const grow = Math.min(1, t / 14)
  const fade = Math.max(0, 1 - t / 70)
  return (
    <g>
      {Array.from({ length: 9 }, (_, i) => {
        const a = (i / 9) * Math.PI * 2
        const d = grow * (60 + rnd(i) * 90)
        return <circle key={`s${i}`} cx={x + Math.cos(a) * d * 0.8} cy={y - t * 2.2 - rnd(i + 4) * 80 + Math.sin(a) * d * 0.4} r={40 + t * 1.6 + rnd(i) * 30} fill="#3A3A44" opacity={0.32 * Math.min(1, t / 20)} />
      })}
      <circle cx={x} cy={y} r={200 * grow} fill="#FF7A2F" opacity={0.85 * fade} />
      <circle cx={x} cy={y} r={130 * grow} fill="#FFB43A" opacity={0.95 * fade} />
      <circle cx={x} cy={y} r={70 * grow} fill="#FFF2B0" opacity={fade} />
      {Array.from({ length: 12 }, (_, i) => {
        const a = (i / 12) * Math.PI * 2 + 0.3
        const d = t * (9 + rnd(i) * 6)
        return <circle key={`p${i}`} cx={x + Math.cos(a) * d} cy={y + Math.sin(a) * d * 0.7 + t * t * 0.08} r={8} fill="#FFC85A" opacity={fade} />
      })}
    </g>
  )
}

export function Rain({ frame, n = 120 }: { frame: number; n?: number }) {
  return (
    <g stroke="#CFE3FF" strokeWidth={4} strokeLinecap="round" opacity={0.6}>
      {Array.from({ length: n }, (_, i) => {
        const x = rnd(i) * 1300 - 100
        const y = ((rnd(i + 50) * 2000 + frame * (38 + rnd(i) * 14)) % 2100) - 120
        return <line key={i} x1={x} y1={y} x2={x - 12} y2={y + 46} />
      })}
    </g>
  )
}

export function Fish({ x, y, s = 1, flop = 0 }: { x: number; y: number; s?: number; flop?: number }) {
  return (
    <g transform={`translate(${x} ${y}) rotate(${flop}) scale(${s})`}>
      <ellipse cx={0} cy={0} rx={60} ry={24} fill="#9FB7C9" />
      <path d="M 50 0 L 92 -26 L 92 26 Z" fill="#7E99AE" />
      <circle cx={-34} cy={-6} r={6} fill="#1C1B22" />
      <path d="M -10 -22 Q 10 -40 30 -20" fill="#7E99AE" />
    </g>
  )
}

/** Perahu nelayan + 3 nelayan bertopi. */
export function FishingBoat({ x, y, frame, wave = 0 }: { x: number; y: number; frame: number; wave?: number }) {
  return (
    <g transform={`translate(${x} ${y + bob(frame + 20, 10)}) rotate(${tilt(frame + 20, 2)})`}>
      {[-120, 0, 120].map((fx, i) => (
        <g key={i} transform={`translate(${fx} -40)`}>
          <rect x={-28} y={-110} width={56} height={100} rx={20} fill={['#C0503A', '#3A7CC0', '#5BA35B'][i]} />
          <circle cx={0} cy={-140} r={34} fill={i === 1 ? '#C58C5E' : '#B07A4E'} />
          <ellipse cx={0} cy={-162} rx={58} ry={14} fill="#E4C77A" />
          <path d="M -30 -164 Q 0 -210 30 -164 Z" fill="#E4C77A" />
          {i === 0 && <path d={`M 20 -80 L ${-80 + wave} ${-110 - wave * 0.4}`} stroke="#B07A4E" strokeWidth={20} strokeLinecap="round" />}
        </g>
      ))}
      <path d="M -260 -40 L 260 -40 L 210 60 L -220 60 Z" fill="#E8E2D2" stroke="#7A5A3A" strokeWidth={6} />
      <rect x={-260} y={-48} width={520} height={14} rx={6} fill="#2E6FA8" />
    </g>
  )
}

export function Coast({ y = HORIZON }: { y?: number }) {
  return (
    <g>
      <path d={`M -200 ${y} Q 100 ${y - 120} 300 ${y - 60} Q 520 ${y - 160} 760 ${y - 70} Q 980 ${y - 130} 1280 ${y - 40} L 1280 ${y + 10} L -200 ${y + 10} Z`} fill="#3F7D4E" />
      <path d={`M -200 ${y} Q 200 ${y - 60} 500 ${y - 30} Q 800 ${y - 70} 1280 ${y - 20} L 1280 ${y + 10} L -200 ${y + 10} Z`} fill="#2F6440" />
    </g>
  )
}
