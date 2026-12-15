/**
 * KARTUN BULAT PENEMU — LATAR stok berlapis & bergerak, warna cerah, garis tinta sama dengan tokoh.
 * Dunia x −420..1500 (dilebihkan ke −900..2000 untuk paralaks), lantai di y 1380.
 * `geser` = pergeseran kamera dari tengah (cx − 540): lapisan jauh ikut bergeser sebagian → terasa dalam.
 */
import React from 'react'
import { D, INK, KUNING, LANTAI, MERAH, TULISAN, rnd } from './dasar'
import { Asap, Kotak, LabuKaca, PapanTulis, RodaGigi } from './properti'

type L = { f: number; geser?: number }
const X0 = -900, LB = 2900 // kiri & lebar gambar latar (lebih lebar dari dunia)
const lapis = (geser: number, k: number) => `translate(${geser * k} 0)`

function Awan({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return <path transform={`translate(${x} ${y}) scale(${s})`} d="M0 0 q40 -60 100 -20 q40 -50 100 -6 q60 -10 50 40 h-260 q-40 -20 10 -14 z"
    fill="#FFFFFF" stroke={INK} strokeWidth={7} strokeLinejoin="round" />
}
function Langit({ atas = '#7EC8F2', bawah = '#CDEFFF', f, awan = true }: { atas?: string; bawah?: string; f: number; awan?: boolean }) {
  return <>
    <defs><linearGradient id={`langit-${atas.slice(1)}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={atas} /><stop offset="1" stopColor={bawah} /></linearGradient></defs>
    <rect x={X0} y={-200} width={LB} height={1700} fill={`url(#langit-${atas.slice(1)})`} />
    {awan && [0, 1, 2, 3].map((i) => <Awan key={i} x={((i * 760 + f * (0.5 + i * 0.15)) % LB) + X0} y={260 + (i % 2) * 180 + i * 30} s={0.9 + (i % 3) * 0.25} />)}
  </>
}
function Lampu({ x, y, f, tali = 260, warna = KUNING }: { x: number; y: number; f: number; tali?: number; warna?: string }) {
  const a = Math.sin(f / 22 + x) * 4
  return <g transform={`translate(${x} ${y}) rotate(${a})`}>
    <path d={`M0 0 L0 ${tali}`} stroke={INK} strokeWidth={6} />
    <circle cy={tali + 70} r={120} fill="#FFF3A6" opacity={0.22} />
    <path d={`M-70 ${tali + 60} Q-60 ${tali} 0 ${tali} Q60 ${tali} 70 ${tali + 60} Z`} fill={warna} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
    <circle cy={tali + 66} r={20} fill="#FFFBE0" stroke={INK} strokeWidth={6} />
  </g>
}
function Jendela({ x, y, w, h, f, id, langit = '#9FDcF5' }: { x: number; y: number; w: number; h: number; f: number; id: string; langit?: string }) {
  return <g>
    <defs><clipPath id={`jd-${id}`}><rect x={x} y={y} width={w} height={h} rx={18} /></clipPath></defs>
    <g clipPath={`url(#jd-${id})`}>
      <rect x={x} y={y} width={w} height={h} fill={langit} />
      <circle cx={x + w * 0.72} cy={y + h * 0.26} r={44} fill={KUNING} stroke={INK} strokeWidth={7} />
      <Awan x={x - 200 + ((f * 0.8) % (w + 300))} y={y + h * 0.55} s={0.7} />
      <path d={`M${x} ${y + h} Q${x + w * 0.3} ${y + h * 0.7} ${x + w * 0.6} ${y + h * 0.85} Q${x + w * 0.85} ${y + h * 0.72} ${x + w} ${y + h * 0.8} L${x + w} ${y + h} Z`} fill="#8FD18B" stroke={INK} strokeWidth={6} />
    </g>
    <rect x={x} y={y} width={w} height={h} rx={18} fill="none" stroke={INK} strokeWidth={10} />
    <path d={`M${x + w / 2} ${y} L${x + w / 2} ${y + h} M${x} ${y + h / 2} L${x + w} ${y + h / 2}`} stroke={INK} strokeWidth={9} />
    <rect x={x - 16} y={y + h - 4} width={w + 32} height={22} rx={6} fill="#FFFFFF" stroke={INK} strokeWidth={7} />
  </g>
}
function Ubin({ id, a, b, y = LANTAI, uk = 120 }: { id: string; a: string; b: string; y?: number; uk?: number }) {
  return <>
    <defs><pattern id={id} width={uk} height={uk} patternUnits="userSpaceOnUse">
      <rect width={uk} height={uk} fill={a} /><rect width={uk / 2} height={uk / 2} fill={b} /><rect x={uk / 2} y={uk / 2} width={uk / 2} height={uk / 2} fill={b} />
    </pattern></defs>
    <rect x={X0} y={y} width={LB} height={1920 - y + 200} fill={`url(#${id})`} />
    <path d={`M${X0} ${y} L${X0 + LB} ${y}`} stroke={INK} strokeWidth={10} />
  </>
}
function Jam({ x, y, f }: { x: number; y: number; f: number }) {
  const m = f * 3, j = f * 0.25
  return <g transform={`translate(${x} ${y})`}>
    <circle r={70} fill="#FFFFFF" stroke={INK} strokeWidth={9} />
    {Array.from({ length: 12 }, (_, i) => <circle key={i} cx={Math.sin(i * 30 * D) * 54} cy={-Math.cos(i * 30 * D) * 54} r={4} fill={INK} />)}
    <line x2={Math.sin(m * D) * 50} y2={-Math.cos(m * D) * 50} stroke={INK} strokeWidth={6} strokeLinecap="round" />
    <line x2={Math.sin(j * D) * 32} y2={-Math.cos(j * D) * 32} stroke={MERAH} strokeWidth={8} strokeLinecap="round" />
  </g>
}

// ───────────────────────── 1. Laboratorium ─────────────────────────
export function Laboratorium({ f, geser = 0 }: L) {
  return <>
    <g transform={lapis(geser, 0.35)}>
      <rect x={X0} y={-200} width={LB} height={LANTAI + 200} fill="#BFE6E0" />
      <rect x={X0} y={1160} width={LB} height={LANTAI - 1160} fill="#9ED3CA" stroke={INK} strokeWidth={8} />
      {[-560, 620, 1660].map((x, i) => <Jendela key={i} x={x} y={300} w={340} h={420} f={f + i * 90} id={`lab${i}`} />)}
      <path d={`M${X0} 160 L${X0 + LB} 160`} stroke="#8A94A6" strokeWidth={26} />
      <path d={`M${X0} 160 L${X0 + LB} 160`} stroke={INK} strokeWidth={4} strokeDasharray="4 90" />
    </g>
    <g>
      {/* rak kiri dengan labu kaca */}
      <rect x={80} y={560} width={440} height={22} fill="#B07A45" stroke={INK} strokeWidth={7} />
      {[[140, '#7FD1B9', 'kerucut'], [250, '#F7A6C1', 'bulat'], [360, KUNING, 'tabung'], [460, '#9FB7FF', 'kerucut']].map(([x, c, b], i) =>
        <LabuKaca key={i} x={x as number} y={556} f={f + i * 20} s={0.75} warna={c as string} bentuk={b as 'kerucut'} isi={0.5} />)}
      <PapanTulis x={90} y={640} baris={['pegas + jatuh = ?']} />
      {/* rak kanan & jam */}
      <rect x={1020} y={760} width={420} height={22} fill="#B07A45" stroke={INK} strokeWidth={7} />
      {[[1080, '#FFB26B'], [1180, '#7FD1B9'], [1290, '#C3A6FF'], [1390, '#F7A6C1']].map(([x, c], i) =>
        <LabuKaca key={i} x={x as number} y={756} f={f + i * 17} s={0.6} warna={c as string} bentuk={i % 2 ? 'bulat' : 'tabung'} />)}
      <Jam x={1220} y={430} f={f} />
      <rect x={-380} y={700} width={360} height={400} rx={16} fill="#FFFFFF" stroke={INK} strokeWidth={9} />
      {[0, 1, 2].map((i) => <rect key={i} x={-350} y={730 + i * 120} width={300} height={90} rx={8} fill="#E9F4F2" stroke={INK} strokeWidth={6} />)}
      {[0, 1, 2].map((i) => <circle key={'k' + i} cx={-200} cy={775 + i * 120} r={9} fill={INK} />)}
      <Lampu x={560} y={160} f={f} tali={120} />
      <Lampu x={1180} y={160} f={f + 40} tali={90} />
      <Lampu x={-120} y={160} f={f + 20} tali={120} />
    </g>
    <Ubin id="ubin-lab" a="#F3D9A4" b="#EBC98C" />
  </>
}

// ───────────────────────── 2. Bengkel ─────────────────────────
function Palu({ x, y, r = 0 }: { x: number; y: number; r?: number }) {
  return <g transform={`translate(${x} ${y}) rotate(${r})`}><rect x={-8} y={0} width={16} height={130} rx={6} fill="#B07A45" stroke={INK} strokeWidth={6} /><rect x={-40} y={-26} width={80} height={34} rx={6} fill="#8A94A6" stroke={INK} strokeWidth={6} /></g>
}
function Kunci({ x, y, r = 0 }: { x: number; y: number; r?: number }) {
  return <g transform={`translate(${x} ${y}) rotate(${r})`}><rect x={-10} y={0} width={20} height={130} rx={8} fill="#B9C2CC" stroke={INK} strokeWidth={6} />
    <path d="M-26 0 A28 28 0 1 1 26 0 L10 -4 L10 -26 L-10 -26 L-10 -4 Z" fill="#B9C2CC" stroke={INK} strokeWidth={6} strokeLinejoin="round" /></g>
}
function Gergaji({ x, y }: { x: number; y: number }) {
  return <g transform={`translate(${x} ${y})`}>
    <path d={`M0 0 L200 0 L200 40 ${Array.from({ length: 10 }, (_, i) => `L${190 - i * 20} ${i % 2 ? 40 : 54}`).join(' ')} L0 40 Z`} fill="#D5DBE2" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    <rect x={-70} y={-10} width={80} height={64} rx={20} fill={MERAH} stroke={INK} strokeWidth={6} />
  </g>
}
export function Bengkel({ f, geser = 0 }: L) {
  return <>
    <g transform={lapis(geser, 0.35)}>
      <rect x={X0} y={-200} width={LB} height={LANTAI + 200} fill="#F2C38A" />
      {Array.from({ length: 30 }, (_, i) => <path key={i} d={`M${X0 + i * 100} -200 L${X0 + i * 100} ${LANTAI}`} stroke="#D9A066" strokeWidth={6} />)}
      {Array.from({ length: 30 }, (_, i) => <circle key={'n' + i} cx={X0 + 50 + i * 100} cy={260 + (i % 3) * 360} r={5} fill="#B9844E" />)}
      <Jendela x={700} y={260} w={320} h={360} f={f} id="bkl" langit="#A8DDF7" />
      {[-300, 1300].map((x, i) => <RodaGigi key={i} x={x} y={360} f={f} r={110} gigi={12} warna={i ? '#F2C744' : '#B9C2CC'} laju={i ? -0.6 : 0.6} />)}
      <RodaGigi x={-150} y={480} f={-f * 1.3} r={70} gigi={9} laju={0.6} />
    </g>
    <g>
      {/* papan perkakas berlubang */}
      <defs><pattern id="lubang" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="#C98A52" /><circle cx="20" cy="20" r="5" fill="#9A6538" /></pattern></defs>
      <rect x={20} y={440} width={560} height={420} rx={14} fill="url(#lubang)" stroke={INK} strokeWidth={9} />
      <Palu x={110} y={540} r={-8} /><Kunci x={230} y={530} r={6} /><Kunci x={320} y={540} r={-4} /><Gergaji x={420} y={720} />
      <path d="M80 760 q30 -40 60 0 q30 -40 60 0" stroke={INK} strokeWidth={10} fill="none" />
      {/* rak kaleng */}
      <rect x={1080} y={820} width={380} height={20} fill="#9A6538" stroke={INK} strokeWidth={7} />
      {[0, 1, 2, 3].map((i) => <g key={i}><rect x={1100 + i * 90} y={720} width={70} height={100} rx={8} fill={['#7FB8E6', MERAH, '#7FD1B9', KUNING][i]} stroke={INK} strokeWidth={6} />
        <rect x={1100 + i * 90} y={750} width={70} height={30} fill="#FFFFFF" stroke={INK} strokeWidth={4} /></g>)}
      {/* meja kerja panjang */}
      <rect x={-380} y={1060} width={560} height={40} rx={8} fill="#B07A45" stroke={INK} strokeWidth={8} />
      <rect x={-350} y={1100} width={30} height={280} fill="#8A5A34" stroke={INK} strokeWidth={6} />
      <rect x={120} y={1100} width={30} height={280} fill="#8A5A34" stroke={INK} strokeWidth={6} />
      <rect x={-300} y={1000} width={140} height={60} rx={6} fill="#5E7FA8" stroke={INK} strokeWidth={6} />
      <Lampu x={560} y={-40} f={f} tali={330} warna="#FFB26B" />
      {/* serbuk kayu melayang */}
      {Array.from({ length: 14 }, (_, i) => {
        const xx = (rnd(i) * 1800 - 300 + Math.sin(f / 30 + i) * 40), yy = 300 + ((rnd(i + 9) * 1000 + f * (0.6 + rnd(i) * 0.6)) % 1000)
        return <circle key={i} cx={xx} cy={yy} r={4 + rnd(i + 2) * 4} fill="#FFF1C9" opacity={0.7} />
      })}
    </g>
    <rect x={X0} y={LANTAI} width={LB} height={740} fill="#CFC6B6" />
    <path d={`M${X0} ${LANTAI} L${X0 + LB} ${LANTAI}`} stroke={INK} strokeWidth={10} />
    {[[-200, 1520, 120], [700, 1640, 90], [1250, 1480, 70]].map(([x, y, r], i) => <ellipse key={i} cx={x} cy={y} rx={r} ry={r * 0.3} fill="#B7AD9B" />)}
    {Array.from({ length: 10 }, (_, i) => <path key={i} d={`M${X0 + i * 300} ${LANTAI} L${X0 + i * 300 - 200} 1920`} stroke="#BBB2A1" strokeWidth={5} />)}
  </>
}

// ───────────────────────── 3. Pabrik ─────────────────────────
export function Pabrik({ f, geser = 0 }: L) {
  const ban = (f * 3) % 60
  return <>
    <g transform={lapis(geser, 0.5)}>
      <Langit f={f} atas="#8CC9F0" bawah="#E3F4FF" awan={false} />
      {/* cerobong jauh berasap */}
      {[-200, 500, 1200].map((x, i) => <g key={i}>
        <rect x={x} y={300} width={90} height={500} fill="#C9704F" stroke={INK} strokeWidth={8} />
        <rect x={x - 10} y={290} width={110} height={30} fill="#A85A3E" stroke={INK} strokeWidth={7} />
        {Array.from({ length: 4 }, (_, k) => { const p = ((f + k * 20 + i * 9) % 80) / 80; return <circle key={k} cx={x + 45 + p * 120} cy={280 - p * 220} r={30 + p * 50} fill="#FFFFFF" stroke={INK} strokeWidth={6} opacity={1 - p} /> })}
      </g>)}
    </g>
    <g transform={lapis(geser, 0.2)}>
      {/* dinding bata dengan atap gergaji (jendela kaca) */}
      <defs><pattern id="bata" width="120" height="60" patternUnits="userSpaceOnUse">
        <rect width="120" height="60" fill="#E79B76" /><path d="M0 30 L120 30 M60 0 L60 30 M0 30 L0 60 M120 30 L120 60" stroke="#C97A57" strokeWidth="5" /></pattern></defs>
      <path d={`M${X0} 820 ${Array.from({ length: 10 }, (_, i) => `L${X0 + i * 290 + 290} 560 L${X0 + i * 290 + 290} 820`).join(' ')} L${X0 + LB} ${LANTAI} L${X0} ${LANTAI} Z`} fill="url(#bata)" stroke={INK} strokeWidth={8} />
      {Array.from({ length: 10 }, (_, i) => <path key={i} d={`M${X0 + i * 290 + 20} 810 L${X0 + i * 290 + 270} 600 L${X0 + i * 290 + 270} 810 Z`} fill="#BFE6F7" stroke={INK} strokeWidth={6} />)}
      {/* pipa besar */}
      <path d={`M${X0} 940 L${X0 + LB} 940`} stroke={INK} strokeWidth={58} /><path d={`M${X0} 940 L${X0 + LB} 940`} stroke="#7FB8E6" strokeWidth={42} />
      {Array.from({ length: 12 }, (_, i) => <rect key={i} x={X0 + i * 250} y={910} width={26} height={60} fill="#5E7FA8" stroke={INK} strokeWidth={5} />)}
      <RodaGigi x={-260} y={700} f={f} r={130} gigi={14} warna="#F2C744" laju={0.8} />
      <RodaGigi x={-60} y={760} f={-f * 1.6} r={80} gigi={9} laju={0.8} />
      <RodaGigi x={1340} y={720} f={f} r={110} gigi={12} laju={-0.7} />
    </g>
    <g>
      {/* ban berjalan dengan kotak */}
      <rect x={X0 + 300} y={1220} width={LB - 600} height={56} rx={28} fill="#4A4A5C" stroke={INK} strokeWidth={8} />
      {Array.from({ length: 40 }, (_, i) => <path key={i} d={`M${X0 + 320 + i * 60 + ban} 1228 L${X0 + 320 + i * 60 + ban} 1268`} stroke="#2E2E3A" strokeWidth={6} />)}
      {Array.from({ length: 18 }, (_, i) => <circle key={'r' + i} cx={X0 + 360 + i * 125} cy={1248} r={16} fill="#B9C2CC" stroke={INK} strokeWidth={5} />)}
      {Array.from({ length: 5 }, (_, i) => <Kotak key={i} x={((i * 480 + f * 3) % 2400) - 650} y={1222} s={0.8} label={i % 2 ? 'BARU' : ''} />)}
      {[-200, 300, 800, 1300].map((x) => <rect key={x} x={x} y={1276} width={30} height={LANTAI - 1276} fill="#5E5E70" stroke={INK} strokeWidth={6} />)}
    </g>
    <rect x={X0} y={LANTAI} width={LB} height={740} fill="#AEB7C4" />
    <path d={`M${X0} ${LANTAI} L${X0 + LB} ${LANTAI}`} stroke={INK} strokeWidth={10} />
    {Array.from({ length: 30 }, (_, i) => <path key={i} d={`M${X0 + i * 100} 1400 l50 0 l-30 40 l-50 0 Z`} fill={i % 2 ? KUNING : INK} />)}
  </>
}

// ───────────────────────── 4. Kota lama ─────────────────────────
const RUMAH = ['#F7A6C1', '#FFD66B', '#9FDCF5', '#B8E3A0', '#FFB26B', '#C3A6FF', '#F7E3B5']
function Gedung({ x, w, h, i, f }: { x: number; w: number; h: number; i: number; f: number }) {
  const top = LANTAI - h, warna = RUMAH[i % RUMAH.length]
  const kol = Math.max(2, Math.floor(w / 110))
  return <g>
    <rect x={x} y={top} width={w} height={h} fill={warna} stroke={INK} strokeWidth={8} />
    {i % 2 ? <path d={`M${x - 20} ${top} L${x + w / 2} ${top - 120} L${x + w + 20} ${top} Z`} fill="#C9704F" stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      : <rect x={x - 14} y={top - 34} width={w + 28} height={40} fill="#FFFFFF" stroke={INK} strokeWidth={7} />}
    {Array.from({ length: kol }, (_, c) => Array.from({ length: Math.floor((h - 260) / 170) }, (_, r) =>
      <g key={`${c}-${r}`}>
        <rect x={x + 30 + c * ((w - 60) / kol) + 8} y={top + 50 + r * 170} width={(w - 60) / kol - 16} height={110} rx={(w - 60) / kol / 2 - 8} fill="#FFF6D8" stroke={INK} strokeWidth={6} />
        <path d={`M${x + 30 + c * ((w - 60) / kol) + (w - 60) / kol / 2} ${top + 60 + r * 170} L${x + 30 + c * ((w - 60) / kol) + (w - 60) / kol / 2} ${top + 160 + r * 170}`} stroke={INK} strokeWidth={4} />
      </g>))}
    {/* tenda toko bergaris */}
    <path d={`M${x + 10} ${LANTAI - 230} L${x + w - 10} ${LANTAI - 230} L${x + w + 10} ${LANTAI - 170} ${Array.from({ length: 6 }, (_, k) => `Q${x + w + 10 - (k + 0.5) * (w + 20) / 6} ${LANTAI - 140 + Math.sin(f / 10 + k + i) * 4} ${x + w + 10 - (k + 1) * (w + 20) / 6} ${LANTAI - 170}`).join(' ')} Z`}
      fill={i % 2 ? MERAH : '#4FA3D9'} stroke={INK} strokeWidth={7} strokeLinejoin="round" />
    <rect x={x + w / 2 - 50} y={LANTAI - 150} width={100} height={150} rx={10} fill="#8A5A34" stroke={INK} strokeWidth={7} />
  </g>
}
export function KotaLama({ f, geser = 0 }: L) {
  const deret = [[-860, 300, 640], [-560, 360, 760], [-200, 300, 700], [100, 340, 820], [440, 280, 660], [720, 360, 780], [1080, 300, 700], [1380, 320, 800], [1700, 300, 680]]
  return <>
    <g transform={lapis(geser, 0.6)}>
      <Langit f={f} />
      <circle cx={900} cy={240} r={80} fill={KUNING} stroke={INK} strokeWidth={8} />
      <path d={`M${X0} 900 ${Array.from({ length: 14 }, (_, i) => `L${X0 + i * 210} ${700 + (i % 3) * 60} L${X0 + i * 210 + 120} ${700 + (i % 3) * 60} L${X0 + i * 210 + 120} 900`).join(' ')} L${X0 + LB} ${LANTAI} L${X0} ${LANTAI} Z`} fill="#B9C7E6" stroke={INK} strokeWidth={6} opacity={0.9} />
      {/* menara jam kota */}
      <rect x={560} y={420} width={160} height={600} fill="#D8C7E8" stroke={INK} strokeWidth={8} />
      <path d="M540 420 L640 290 L740 420 Z" fill="#8E7BB8" stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      <Jam x={640} y={520} f={f} />
    </g>
    {/* burung terbang */}
    {[0, 1, 2].map((i) => { const xx = ((f * (3 + i) + i * 600) % 2600) - 700, yy = 380 + i * 70 + Math.sin(f / 8 + i) * 20, k = Math.sin(f / 3 + i) * 14
      return <path key={i} d={`M${xx - 30} ${yy - k} Q${xx - 15} ${yy - 10} ${xx} ${yy} Q${xx + 15} ${yy - 10} ${xx + 30} ${yy - k}`} stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" /> })}
    <g transform={lapis(geser, 0.12)}>
      {deret.map(([x, w, h], i) => <Gedung key={i} x={x} w={w} h={h} i={i} f={f} />)}
      {/* bendera hias melintang */}
      <path d={`M-420 760 Q540 ${900 + Math.sin(f / 20) * 10} 1500 760`} stroke={INK} strokeWidth={5} fill="none" />
      {Array.from({ length: 16 }, (_, i) => { const t = (i + 0.5) / 16, xx = -420 + t * 1920, yy = 760 + Math.sin(t * Math.PI) * (140 + Math.sin(f / 20) * 10) * 1
        return <path key={i} d={`M${xx - 24} ${yy} L${xx + 24} ${yy} L${xx + Math.sin(f / 6 + i) * 6} ${yy + 56} Z`} fill={RUMAH[i % RUMAH.length]} stroke={INK} strokeWidth={5} strokeLinejoin="round" /> })}
      <text x={240} y={LANTAI - 252} textAnchor="middle" fontFamily={TULISAN} fontSize={40} fontWeight={700} fill={INK}>TOKO</text>
    </g>
    {/* jalan batu */}
    <defs><pattern id="batu" width="110" height="60" patternUnits="userSpaceOnUse">
      <rect width="110" height="60" fill="#D6C6A8" /><rect x="4" y="4" width="48" height="24" rx="10" fill="#E6D8BC" stroke="#B9A887" strokeWidth="3" />
      <rect x="58" y="4" width="48" height="24" rx="10" fill="#E6D8BC" stroke="#B9A887" strokeWidth="3" /><rect x="-24" y="32" width="48" height="24" rx="10" fill="#E6D8BC" stroke="#B9A887" strokeWidth="3" />
      <rect x="30" y="32" width="48" height="24" rx="10" fill="#E6D8BC" stroke="#B9A887" strokeWidth="3" /><rect x="86" y="32" width="48" height="24" rx="10" fill="#E6D8BC" stroke="#B9A887" strokeWidth="3" /></pattern></defs>
    <rect x={X0} y={LANTAI} width={LB} height={740} fill="url(#batu)" />
    <rect x={X0} y={LANTAI} width={LB} height={40} fill="#B9A887" stroke={INK} strokeWidth={8} />
    {/* lampu jalan */}
    {[-260, 1360].map((x) => <g key={x}>
      <rect x={x - 12} y={760} width={24} height={LANTAI - 760} fill="#3A3A4A" stroke={INK} strokeWidth={5} />
      <path d={`M${x - 50} 760 L${x + 50} 760 L${x + 30} 690 L${x - 30} 690 Z`} fill={KUNING} stroke={INK} strokeWidth={7} strokeLinejoin="round" />
      <path d={`M${x - 40} 690 L${x} 650 L${x + 40} 690`} fill="#3A3A4A" stroke={INK} strokeWidth={6} />
    </g>)}
  </>
}

// ───────────────────────── 5. Dapur ─────────────────────────
export function Dapur({ f, geser = 0 }: L) {
  const tirai = Math.sin(f / 18) * 10
  return <>
    <g transform={lapis(geser, 0.35)}>
      <defs><pattern id="keramik" width="80" height="80" patternUnits="userSpaceOnUse"><rect width="80" height="80" fill="#FFF3C9" /><rect x="3" y="3" width="74" height="74" rx="6" fill="#FFEAB0" /></pattern></defs>
      <rect x={X0} y={-200} width={LB} height={LANTAI + 200} fill="#FFE7A8" />
      <rect x={X0} y={820} width={LB} height={LANTAI - 820} fill="url(#keramik)" />
      <Jendela x={620} y={260} w={320} h={360} f={f} id="dpr" />
      <path d={`M600 240 Q${680 + tirai} 420 640 640 L600 640 Z M960 240 Q${880 - tirai} 420 920 640 L960 640 Z`} fill="#F28C8C" stroke={INK} strokeWidth={7} strokeLinejoin="round" />
      <path d="M580 240 L980 240" stroke={INK} strokeWidth={12} strokeLinecap="round" />
    </g>
    <g>
      {/* lemari atas */}
      {[-380, -120, 140, 1100].map((x, i) => <g key={i}><rect x={x} y={260} width={240} height={320} rx={12} fill="#7FC9B8" stroke={INK} strokeWidth={8} />
        <circle cx={x + (i % 2 ? 30 : 210)} cy={420} r={12} fill={KUNING} stroke={INK} strokeWidth={5} /></g>)}
      {/* panci & wajan tergantung */}
      {[[1180, 680], [1320, 690]].map(([x, y], i) => { const a = Math.sin(f / 20 + i) * 5
        return <g key={i} transform={`translate(${x} ${y - 70}) rotate(${a})`}><path d="M0 0 L0 60" stroke={INK} strokeWidth={5} />
          <rect x={-8} y={50} width={16} height={90} rx={6} fill="#8A5A34" stroke={INK} strokeWidth={5} /><circle cy={200} r={64} fill="#5E6470" stroke={INK} strokeWidth={8} /><circle cy={200} r={44} fill="#7A8290" /></g> })}
      {/* meja dapur panjang */}
      <rect x={-420} y={1060} width={1920} height={320} fill="#F7F3EA" stroke={INK} strokeWidth={8} />
      <rect x={-430} y={1030} width={1940} height={40} rx={8} fill="#C98A52" stroke={INK} strokeWidth={8} />
      {[-380, -100, 900, 1180].map((x) => <g key={x}><rect x={x} y={1100} width={240} height={240} rx={10} fill="#FFFFFF" stroke={INK} strokeWidth={6} /><rect x={x + 90} y={1130} width={60} height={14} rx={6} fill={INK} /></g>)}
      {/* kompor + oven */}
      <rect x={200} y={1080} width={460} height={290} rx={14} fill="#E8473B" stroke={INK} strokeWidth={8} />
      <rect x={250} y={1170} width={360} height={170} rx={14} fill="#FFDCC9" stroke={INK} strokeWidth={7} />
      {[290, 380, 470, 560].map((x) => <circle key={x} cx={x} cy={1120} r={16} fill="#FFFFFF" stroke={INK} strokeWidth={5} />)}
      <rect x={300} y={950} width={200} height={90} rx={14} fill="#B9C2CC" stroke={INK} strokeWidth={8} />
      <rect x={280} y={940} width={240} height={26} rx={10} fill="#8A94A6" stroke={INK} strokeWidth={7} />
      {[0, 22, 44].map((k) => <Asap key={k} x={400} y={900} f={(f + k) % 66} mulai={0} s={0.6} />)}
      {/* kulkas */}
      <rect x={1330} y={760} width={180} height={620} rx={24} fill="#9FDCF5" stroke={INK} strokeWidth={8} />
      <path d="M1330 980 L1510 980" stroke={INK} strokeWidth={7} /><rect x={1350} y={860} width={14} height={80} rx={6} fill={INK} /><rect x={1350} y={1010} width={14} height={110} rx={6} fill={INK} />
    </g>
    <Ubin id="ubin-dapur" a="#FFFFFF" b="#F28C8C" uk={140} />
  </>
}

// ───────────────────────── 6. Jalan ─────────────────────────
function Pohon({ x, y, s, f, i }: { x: number; y: number; s: number; f: number; i: number }) {
  return <g transform={`translate(${x} ${y}) scale(${s}) rotate(${Math.sin(f / 24 + i) * 2.5})`}>
    <path d="M-18 0 L-12 -200 L12 -200 L18 0 Z" fill="#8A5A34" stroke={INK} strokeWidth={8} strokeLinejoin="round" />
    <circle cx={0} cy={-290} r={130} fill={i % 2 ? '#7CC46A' : '#5FB05A'} stroke={INK} strokeWidth={9} />
    <circle cx={-80} cy={-220} r={80} fill={i % 2 ? '#7CC46A' : '#5FB05A'} stroke={INK} strokeWidth={9} />
    <circle cx={86} cy={-230} r={76} fill={i % 2 ? '#7CC46A' : '#5FB05A'} stroke={INK} strokeWidth={9} />
    <circle cx={-30} cy={-320} r={16} fill={MERAH} stroke={INK} strokeWidth={5} /><circle cx={50} cy={-260} r={16} fill={MERAH} stroke={INK} strokeWidth={5} />
  </g>
}
function Mobil({ x, y, f, warna = '#4FA3D9' }: { x: number; y: number; f: number; warna?: string }) {
  const r = f * 6
  return <g transform={`translate(${x} ${y + Math.abs(Math.sin(f / 3)) * -4})`}>
    <path d="M-170 -40 L-160 -110 Q-150 -130 -120 -130 L-90 -200 Q-80 -220 -50 -220 L60 -220 Q90 -220 110 -190 L150 -130 Q190 -128 196 -90 L200 -40 Z" fill={warna} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
    <path d="M-76 -136 L-56 -194 L0 -194 L0 -136 Z M18 -136 L18 -194 L74 -194 L112 -136 Z" fill="#E6F7FF" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    {[-100, 120].map((wx) => <g key={wx} transform={`translate(${wx} -40) rotate(${r})`}><circle r={44} fill={INK} /><circle r={20} fill="#B9C2CC" /><path d="M-20 0 L20 0" stroke={INK} strokeWidth={5} /></g>)}
    <circle cx={190} cy={-96} r={12} fill={KUNING} stroke={INK} strokeWidth={5} />
  </g>
}
export function Jalan({ f, geser = 0 }: L) {
  const mobilX = ((f * 9) % 3400) - 1100
  return <>
    <g transform={lapis(geser, 0.6)}>
      <Langit f={f} />
      <circle cx={260} cy={260} r={80} fill={KUNING} stroke={INK} strokeWidth={8} />
      <path d={`M${X0} 1000 Q-300 780 200 900 Q600 760 1000 880 Q1400 760 2000 900 L2000 1200 L${X0} 1200 Z`} fill="#A8D98F" stroke={INK} strokeWidth={8} />
      <path d={`M${X0} 1080 Q0 960 500 1040 Q1000 940 2000 1040 L2000 1200 L${X0} 1200 Z`} fill="#8CCB7A" stroke={INK} strokeWidth={8} />
    </g>
    <g transform={lapis(geser, 0.25)}>
      {[[-640, 1150, 0.9], [-260, 1160, 1.05], [180, 1150, 0.85], [980, 1155, 1], [1380, 1150, 0.9], [1780, 1160, 1]].map(([x, y, s], i) => <Pohon key={i} x={x} y={y} s={s} f={f} i={i} />)}
      {/* pagar kayu */}
      <rect x={X0} y={1110} width={LB} height={16} fill="#FFFFFF" stroke={INK} strokeWidth={5} />
      {Array.from({ length: 50 }, (_, i) => <path key={i} d={`M${X0 + i * 60 + 10} 1180 L${X0 + i * 60 + 10} 1080 L${X0 + i * 60 + 30} 1060 L${X0 + i * 60 + 50} 1080 L${X0 + i * 60 + 50} 1180 Z`} fill="#FFFFFF" stroke={INK} strokeWidth={5} strokeLinejoin="round" />)}
      <rect x={X0} y={1180} width={LB} height={200} fill="#8CCB7A" />
    </g>
    {/* trotoar + jalan raya */}
    <rect x={X0} y={LANTAI - 60} width={LB} height={60} fill="#E6DCCB" stroke={INK} strokeWidth={8} />
    {Array.from({ length: 30 }, (_, i) => <path key={i} d={`M${X0 + i * 100} ${LANTAI - 60} L${X0 + i * 100} ${LANTAI}`} stroke="#C9BCA6" strokeWidth={5} />)}
    <rect x={X0} y={LANTAI} width={LB} height={360} fill="#6E7180" />
    <path d={`M${X0} ${LANTAI} L${X0 + LB} ${LANTAI}`} stroke={INK} strokeWidth={10} />
    {Array.from({ length: 16 }, (_, i) => <rect key={i} x={X0 + i * 200} y={LANTAI + 160} width={110} height={18} rx={6} fill="#FFFFFF" />)}
    <Mobil x={mobilX} y={LANTAI + 130} f={f} warna={MERAH} />
    <rect x={X0} y={LANTAI + 360} width={LB} height={400} fill="#E6DCCB" stroke={INK} strokeWidth={8} />
    {Array.from({ length: 30 }, (_, i) => <path key={'b' + i} d={`M${X0 + i * 100} ${LANTAI + 360} L${X0 + i * 100} 1920`} stroke="#C9BCA6" strokeWidth={5} />)}
    {/* tiang rambu */}
    <g><rect x={1240} y={1000} width={20} height={LANTAI - 1000 - 40} fill="#8A94A6" stroke={INK} strokeWidth={5} />
      <circle cx={1250} cy={980} r={56} fill={MERAH} stroke={INK} strokeWidth={8} /><rect x={1214} y={970} width={72} height={20} fill="#FFFFFF" /></g>
  </>
}

/** Lapisan depan (opsional) untuk kedalaman: digambar SETELAH tokoh, bergeser paling cepat. */
export function Depan({ id, f, geser = 0 }: { id: string; f: number; geser?: number }) {
  const t = `translate(${geser * -0.35} 0)`
  if (id === 'jalan' || id === 'kota-lama') return <g transform={t}>
    {[-500, 1580].map((x, i) => <g key={x}>{Array.from({ length: 6 }, (_, k) => <circle key={k} cx={x + k * 50} cy={1880 - (k % 2) * 40 + Math.sin(f / 15 + k + i) * 4} r={90} fill={id === 'jalan' ? '#4E9E4A' : '#D99A5B'} stroke={INK} strokeWidth={9} />)}</g>)}
  </g>
  if (id === 'laboratorium') return <g transform={t}><LabuKaca x={-360} y={1900} f={f} s={1.6} warna="#F7A6C1" /><LabuKaca x={1560} y={1900} f={f + 30} s={1.4} warna={KUNING} bentuk="bulat" /></g>
  return null
}

export const LATAR: Record<string, React.FC<L>> = {
  laboratorium: Laboratorium, bengkel: Bengkel, pabrik: Pabrik, 'kota-lama': KotaLama, dapur: Dapur, jalan: Jalan,
}
export const DAFTAR_LATAR = Object.keys(LATAR)
