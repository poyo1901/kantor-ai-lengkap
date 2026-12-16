import React from 'react'
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing } from 'remotion'
import { rnd, Sun } from '../parts'
import { Camera } from '../kit'

// Rani — warna sama di semua adegan
const RANI = { skin: '#E3AE84', skinShade: '#CB916A', hair: '#1C1B22', shirt: '#E1A43A', pants: '#3D5A8C' }
const FLOOR = 1040
const RX = 380 // titik duduk Rani
const S = 1.4
const CAM: [number, number, number] = [560, 940, 1.5]
const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const
const ease = Easing.inOut(Easing.cubic)

const usePop = (start: number) => {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  return spring({ frame: f - start, fps, config: { damping: 9, stiffness: 140 } })
}

type Mood = 'pagi' | 'siang' | 'malam'
/** Kamar kerja: dinding, jendela, lantai, kalender. */
function Room({ mood, cal = 0, calY = 330 }: { mood: Mood; cal?: number; calY?: number }) {
  const wall = mood === 'malam' ? '#3B3A5C' : mood === 'siang' ? '#F1E3C8' : '#F6E9D2'
  const sky = mood === 'malam' ? '#1B2550' : mood === 'siang' ? '#8CC8F2' : '#FFD9A8'
  return (
    <g>
      <rect x={-300} y={-300} width={1700} height={FLOOR + 300} fill={wall} />
      <rect x={-300} y={FLOOR} width={1700} height={1300} fill={mood === 'malam' ? '#4A3A30' : '#B88A5C'} />
      <rect x={-300} y={FLOOR} width={1700} height={14} fill="#000" opacity={0.12} />
      {/* jendela */}
      <rect x={110} y={300} width={300} height={330} rx={16} fill={sky} />
      {mood !== 'malam' ? <Sun x={170} y={380} r={44} color="#FFE6A0" /> : <circle cx={330} cy={370} r={30} fill="#F4F1E8" />}
      <rect x={110} y={458} width={300} height={12} fill="#FFFFFF" />
      <rect x={254} y={300} width={12} height={330} fill="#FFFFFF" />
      <rect x={96} y={622} width={328} height={22} rx={8} fill="#FFFFFF" />
      {mood !== 'malam' && <path d="M 410 300 L 700 1040 L 520 1040 L 110 630 Z" fill="#FFF4D6" opacity={0.18} />}
      {/* kalender dinding; cal 0..1 = lembar lama sobek & jatuh */}
      <g transform={`translate(760 ${calY})`}>
        <rect x={-80} y={0} width={160} height={180} rx={10} fill="#FFFFFF" />
        <rect x={-80} y={0} width={160} height={40} rx={10} fill="#D9534F" />
        {cal > 0 && (
          <g transform={`translate(${cal * 60} ${cal * cal * 500}) rotate(${cal * 70})`} opacity={1 - cal}>
            <rect x={-80} y={40} width={160} height={140} fill="#FFFFFF" stroke="#DDD" strokeWidth={3} />
            <text x={0} y={140} textAnchor="middle" fontSize={84} fontWeight={800} fill="#333" fontFamily="sans-serif">16</text>
          </g>
        )}
      </g>
    </g>
  )
}

/** Meja kayu + kursi. */
function Desk({ lamp = false }: { lamp?: boolean }) {
  return (
    <g>
      <rect x={290} y={1000} width={190} height={26} rx={10} fill="#6E4A2A" />
      <rect x={300} y={1020} width={16} height={22} fill="#6E4A2A" />
      <rect x={452} y={1020} width={16} height={22} fill="#6E4A2A" />
      <rect x={540} y={880} width={22} height={160} fill="#6E4A2A" />
      <rect x={960} y={880} width={22} height={160} fill="#6E4A2A" />
      <rect x={520} y={864} width={490} height={32} rx={10} fill="#9A6B3F" />
      {lamp && (
        <g>
          <circle cx={930} cy={760} r={150} fill="#FFD27A" opacity={0.22} />
          <rect x={920} y={760} width={12} height={104} fill="#444" />
          <ellipse cx={926} cy={864} rx={44} ry={10} fill="#444" />
          <path d="M 880 770 L 972 770 L 950 720 L 902 720 Z" fill="#F2C14E" />
        </g>
      )}
    </g>
  )
}

/** Ponsel di tripod kecil hitam (properti baru). `rec` = titik merah merekam. */
function Tripod({ x, y = 864, rec = false, f = 0 }: { x: number; y?: number; rec?: boolean; f?: number }) {
  return (
    <g>
      <path d={`M ${x} ${y - 90} L ${x - 40} ${y} M ${x} ${y - 90} L ${x + 40} ${y} M ${x} ${y - 90} L ${x} ${y}`} stroke="#222" strokeWidth={8} strokeLinecap="round" />
      <rect x={x - 40} y={y - 230} width={80} height={140} rx={14} fill="#222" />
      <rect x={x - 32} y={y - 220} width={64} height={120} rx={8} fill="#8FB6D9" />
      {rec && <circle cx={x} cy={y - 160} r={12} fill="#E53935" opacity={f % 30 < 18 ? 1 : 0.3} />}
    </g>
  )
}

/** Laptop terbuka (properti baru). */
function Laptop({ x, y = 864 }: { x: number; y?: number }) {
  return (
    <g>
      <rect x={x - 120} y={y - 170} width={240} height={160} rx={12} fill="#3A4458" />
      <rect x={x - 106} y={y - 158} width={212} height={136} rx={6} fill="#CDEBFB" />
      <path d={`M ${x - 140} ${y - 10} L ${x + 140} ${y - 10} L ${x + 156} ${y} L ${x - 156} ${y} Z`} fill="#8A93A6" />
    </g>
  )
}

type Hands = [number, number, number, number] // [kiriX, kiriY, kananX, kananY] koordinat badan
type Face = 'smile' | 'happy' | 'puzzled' | 'panic' | 'tired' | 'focus'
const LAP: Hands = [40, -70, 80, -62]
const mix = (a: Hands, b: Hands, t: number): Hands => a.map((v, i) => v + (b[i] - v) * t) as Hands
/** Titik dunia → koordinat badan Rani (pinggul 0,0; sebelum condong `lean`). */
const toBody = (wx: number, wy: number, lean = 0, x = RX, hipY = 1000, s = S): [number, number] => {
  const hx = (wx - x) / s, hy = (wy - hipY) / s + 20
  const a = (lean * Math.PI) / 180
  return [hx * Math.cos(a) + hy * Math.sin(a), -hx * Math.sin(a) + hy * Math.cos(a) - 20]
}

/** Ekspresi wajah Rani (koordinat kepala, pusat 0,0). */
function FaceMarks({ face, f, c }: { face: Face; f: number; c: string }) {
  const blink = f % 96 < 4
  const st = { stroke: c, strokeWidth: 5, fill: 'none', strokeLinecap: 'round' as const }
  const eye = (ex: number) =>
    face === 'tired' ? <path key={ex} d={`M ${ex - 10} 4 Q ${ex} 11 ${ex + 10} 4`} {...st} />
    : face === 'happy' ? <path key={ex} d={`M ${ex - 10} 8 Q ${ex} -4 ${ex + 10} 8`} {...st} />
    : <ellipse key={ex} cx={ex} cy={face === 'focus' ? 9 : 4} rx={7} ry={blink ? 1.5 : face === 'panic' ? 11 : face === 'focus' ? 6 : 9} fill={c} />
  const mouth = {
    smile: <path d="M -14 26 Q 0 36 14 26" {...st} />,
    happy: <path d="M -16 24 Q 0 46 16 24 Z" fill="#7A2E2E" />,
    puzzled: <path d="M -14 32 Q -7 25 0 31 Q 7 37 14 29" {...st} />,
    panic: <ellipse cx={0} cy={33} rx={9} ry={12} fill="#7A2E2E" />,
    tired: <path d="M -12 34 Q 0 28 12 34" {...st} />,
    focus: <path d="M -8 30 Q 0 34 8 30" {...st} />,
  }[face]
  return (
    <g>
      {eye(-20)}{eye(20)}
      {mouth}
      {face === 'puzzled' && <path d="M -30 -14 L -10 -17 M 10 -26 Q 20 -31 30 -22" {...st} />}
      {face === 'panic' && <path d="M -30 -14 L -10 -22 M 10 -22 L 30 -14" {...st} />}
      {face === 'panic' && <path d="M 56 -44 Q 46 -24 56 -20 Q 66 -24 56 -44 Z" fill="#8FD3FF" />}
      <ellipse cx={-36} cy={20} rx={9} ry={5} fill="#E58C7A" opacity={0.5} />
      <ellipse cx={36} cy={20} rx={9} ry={5} fill="#E58C7A" opacity={0.5} />
    </g>
  )
}

/** Rani (proporsi & gaya sama dengan Hero pustaka) — duduk atau berdiri/berlari, tangan bebas, ekspresi.
 *  Duduk: (x,y) = titik duduk. Berdiri: (x,y) = telapak kaki di lantai. `run` = fase lari (−1 = diam).
 *  Lengan belakang di belakang badan (tidak ada bulatan tangan lepas di dada) kecuali `backFront`. */
function RaniFig({ x = RX, y = 1000, f, s = S, stand = false, run = -1, lean = 0, hands = LAP, elbow, face = 'smile', shirt, backFront = false, pencil = false, point = false, children }: {
  x?: number; y?: number; f: number; s?: number; stand?: boolean; run?: number; lean?: number; hands?: Hands; elbow?: [number, number]
  face?: Face; shirt?: string; backFront?: boolean; pencil?: boolean; point?: boolean; children?: React.ReactNode
}) {
  const L = { ...RANI, ...(shirt ? { shirt } : {}) }
  const breathe = Math.sin(f / 18) * 2
  const tilt = face === 'tired' ? 14 : face === 'puzzled' ? 8 + Math.sin(f / 10) * 3 : Math.sin(f / 40) * 3
  const sway = Math.sin(f / 9) * 4
  const [lx, ly, rx, ry] = hands
  const [ex, ey] = elbow ?? [(rx + 34) / 2 + 24, (ry - 150) / 2 + 26]
  const hipY = stand ? y - 184 * s : y
  const back = (
    <g>
      <path d={`M -34 -150 Q ${(lx - 34) / 2 - 20} ${(ly - 150) / 2 + 30} ${lx} ${ly}`} stroke={L.skinShade} strokeWidth={26} fill="none" strokeLinecap="round" />
      <circle cx={lx} cy={ly} r={16} fill={L.skinShade} />
    </g>
  )
  const legs = stand ? (
    <g>
      {[0, 1].map(i => {
        const ph = run + i * Math.PI
        const hx = i ? 16 : -16
        const fx = hx + (run >= 0 ? Math.sin(ph) * 62 : i ? 6 : -6)
        const fy = 164 - (run >= 0 ? Math.max(0, Math.cos(ph)) * 44 : 0)
        return (
          <g key={i}>
            <path d={`M ${hx} -10 L ${(hx + fx) / 2 + 14} ${(fy - 10) / 2} L ${fx} ${fy}`} stroke={L.pants} strokeWidth={i ? 44 : 42} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={i ? 1 : 0.92} />
            {/* sandal rumah */}
            <ellipse cx={fx + 8} cy={fy + 13} rx={27} ry={7} fill="#7A4E2E" />
            <ellipse cx={fx + 8} cy={fy + 5} rx={22} ry={10} fill={i ? L.skin : L.skinShade} />
          </g>
        )
      })}
    </g>
  ) : (
    <g>
      <path d="M -36 -18 L 74 -22 L 66 20" stroke={L.pants} strokeWidth={46} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M -10 -14 L 96 -12 L 104 22" stroke={L.pants} strokeWidth={42} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={0.92} />
      <ellipse cx={70} cy={26} rx={22} ry={11} fill={L.skinShade} />
      <ellipse cx={108} cy={28} rx={22} ry={11} fill={L.skin} />
    </g>
  )
  return (
    <g transform={`translate(${x} ${hipY}) scale(${s})`}>
      {legs}
      <g transform={`rotate(${lean} 0 -20)`}>
        {!backFront && back}
        <rect x={-50} y={-176 + breathe} width={100} height={164 - breathe} rx={34} fill={L.shirt} />
        <path d="M -30 -176 Q 0 -140 30 -176" fill={L.skin} transform={`translate(0 ${breathe})`} />
        <g transform={`translate(0 ${-236 + breathe}) rotate(${tilt})`}>
          {/* kuncir kuda */}
          <ellipse cx={-62} cy={-26} rx={22} ry={42} fill={L.hair} transform={`rotate(${30 + sway} -50 -44)`} />
          <rect x={-14} y={30} width={28} height={30} fill={L.skinShade} />
          <circle r={58} fill={L.skin} />
          <path d="M -60 -6 Q -62 -66 0 -66 Q 62 -66 60 -6 Q 46 -40 0 -38 Q -30 -40 -60 -6 Z" fill={L.hair} />
          <FaceMarks face={face} f={f} c={L.hair} />
        </g>
        {children}
        {backFront && back}
        <path d={`M 34 -150 Q ${ex} ${ey} ${rx} ${ry}`} stroke={L.skin} strokeWidth={26} fill="none" strokeLinecap="round" />
        {pencil && (
          <g transform={`translate(${rx} ${ry}) rotate(-30)`}>
            <rect x={-5} y={-50} width={10} height={50} rx={3} fill="#F2C14E" />
            <path d="M -5 0 L 5 0 L 0 14 Z" fill="#333" />
          </g>
        )}
        {point && <path d={`M ${rx} ${ry} l 30 -8`} stroke={L.skin} strokeWidth={11} strokeLinecap="round" />}
        <circle cx={rx} cy={ry} r={16} fill={L.skin} />
      </g>
    </g>
  )
}

/** Lengan terlipat di meja saat badan condong 50° (a3/a4). */
const DESK_ARMS = [...toBody(570, 848, 50), ...toBody(690, 850, 50)] as Hands

const headY = 1000 - 236 * S

function A1({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const q = usePop(dur * 0.55)
  const blinkQ = f > dur * 0.55 && Math.floor(f / 8) % 2 === 0 ? 1 : 0.75
  // lengan depan (tersambung ke bahu) naik dari pangkuan ke sisi kepala, lalu menggaruk
  const raise = interpolate(f, [dur * 0.15, dur * 0.3], [0, 1], { ...clamp, easing: ease })
  const sc = Math.sin(f / 3) * 6 * raise
  const hands = mix(LAP, [40, -70, 40 + sc, -284 + sc * 0.5], raise)
  return (
    <Camera dur={dur} from={[560, 900, 1.2]} to={[520, 925, 1.6]}>
      <Room mood="pagi" />
      <Desk />
      <Tripod x={720} />
      <RaniFig f={f} face="puzzled" hands={hands} elbow={[81 + 39 * raise, -80 - 120 * raise]} />
      <text x={RX + 20} y={headY - 120} fontSize={200} fontWeight={900} fill="#D9534F" textAnchor="middle" fontFamily="sans-serif"
        transform={`translate(${RX + 20} ${headY - 180}) scale(${q * blinkQ}) translate(${-RX - 20} ${-headY + 180})`}>?</text>
    </Camera>
  )
}

function A2({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  // titik: tripod (paling kiri) · buku (meja kiri) · laptop (meja kanan). Tripod di ujung → Rani tak pernah melintas di depan ponsel.
  const stops = [360, 680, 770]
  const seg = dur / 6
  const i = Math.floor(f / seg) % 4
  const path = [0, 1, 2, 1]
  const from = path[i], to = path[(i + 1) % 4]
  const t = interpolate(f % seg, [0, seg * 0.65], [0, 1], { ...clamp, easing: ease })
  const x = stops[from] + (stops[to] - stops[from]) * t
  const moving = t < 1
  const dir = stops[to] > stops[from] ? 1 : -1
  const p = f * 0.7
  const bob = moving ? -Math.abs(Math.sin(p)) * 14 : 0
  const swing = Math.sin(p) * 40
  // saat berhenti: meraih ponsel / buku / keyboard
  const reach: Hands[] = [[-100, -130, 50, -60], [-80, 10, 50, -60], [-40, -60, 104, 18]]
  const hands: Hands = moving ? [-40 + swing, -90, 40 - swing, -90] : reach[to]
  return (
    <Camera dur={dur} from={[560, 930, 1.2]} to={[600, 930, 1.2]}>
      <Room mood="siang" />
      <rect x={520} y={864} width={490} height={32} rx={10} fill="#9A6B3F" />
      <rect x={540} y={880} width={22} height={160} fill="#6E4A2A" />
      <rect x={960} y={880} width={22} height={160} fill="#6E4A2A" />
      {/* meja kecil tripod */}
      <rect x={150} y={900} width={150} height={20} rx={6} fill="#9A6B3F" />
      <rect x={165} y={916} width={14} height={124} fill="#6E4A2A" />
      <rect x={272} y={916} width={14} height={124} fill="#6E4A2A" />
      {Array.from({ length: 8 }, (_, k) => <rect key={`l${k}`} x={150 + rnd(k + 3) * 800} y={FLOOR + 10 + rnd(k) * 40} width={70} height={30} rx={4} fill="#FFFFFF" opacity={0.85} />)}
      {/* kertas beterbangan di belakang Rani */}
      {Array.from({ length: 8 }, (_, k) => {
        const px = x - dir * (90 + rnd(k) * 220) - dir * ((f * 3 + k * 40) % 60)
        const py = 640 + rnd(k + 9) * 300 + Math.sin(f / 6 + k) * 30
        return <rect key={k} x={px} y={py} width={56} height={72} rx={4} fill="#FFFFFF" stroke="#CCC" strokeWidth={3} transform={`rotate(${f * 4 + k * 37} ${px + 28} ${py + 36})`} />
      })}
      <Tripod x={220} y={900} />
      <rect x={540} y={846} width={80} height={18} rx={3} fill="#5BA35B" />
      <rect x={546} y={838} width={68} height={10} rx={2} fill="#F4F1E8" />
      <Laptop x={870} />
      <RaniFig x={x} y={FLOOR + bob} f={f} s={1.15} stand run={moving ? p : -1} lean={moving ? dir * 10 : 0} hands={hands} face="panic" />
    </Camera>
  )
}

function A3({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const slump = interpolate(f, [0, dur * 0.35], [0, 1], { ...clamp, easing: ease })
  const cal = interpolate(f, [dur * 0.3, dur * 0.65], [0, 1], { ...clamp, easing: Easing.in(Easing.quad) })
  return (
    <Camera dur={dur} from={[640, 930, 1.45]} to={[580, 930, 1.2]}>
      {/* kalender diturunkan agar tidak tertimpa caption */}
      <Room mood="malam" cal={cal} calY={470} />
      <Desk lamp />
      <Tripod x={790} />
      {/* kaki tetap di kursi; hanya badan atas rebah ke meja, kepala di atas lipatan tangan */}
      <RaniFig f={f} face="tired" lean={50 * slump} hands={mix(LAP, DESK_ARMS, slump)} backFront={slump > 0.6} />
      {/* napas capek */}
      <path d="M 700 740 q 30 -20 60 0" stroke="#CFE3FF" strokeWidth={8} fill="none" strokeLinecap="round" opacity={interpolate(f, [dur * 0.7, dur * 0.8, dur], [0, 1, 0], clamp)} />
    </Camera>
  )
}

function A4({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  // lanjutan a3: badan bangkit dari meja ke duduk tegak (sedikit lewat = overshoot)
  const up = interpolate(f, [0, dur * 0.3], [1, 0], { ...clamp, easing: Easing.out(Easing.back(2)) })
  const b = usePop(dur * 0.4)
  const by = headY - 150
  return (
    <Camera dur={dur} from={[560, 900, 1.3]} to={[460, 935, 1.6]}>
      <Room mood="malam" calY={470} />
      <Desk lamp />
      <Tripod x={790} />
      <RaniFig f={f} face={up > 0.5 ? 'tired' : 'happy'} lean={50 * up} hands={mix(LAP, DESK_ARMS, Math.max(0, up))} backFront={up > 0.6} />
      <g transform={`translate(${RX} ${by}) scale(${b})`}>
        <circle r={110} fill="#FFE27A" opacity={0.3} />
        {Array.from({ length: 8 }, (_, k) => {
          const a = (k / 8) * Math.PI * 2
          return <line key={k} x1={Math.cos(a) * 80} y1={Math.sin(a) * 80} x2={Math.cos(a) * 120} y2={Math.sin(a) * 120} stroke="#FFD23F" strokeWidth={10} strokeLinecap="round" />
        })}
        <circle r={56} fill="#FFE066" />
        <rect x={-24} y={48} width={48} height={34} rx={8} fill="#8A93A6" />
      </g>
    </Camera>
  )
}

function A5({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  // tangan kanan + pensil bergerak menulis di buku di meja; tangan kiri menahan buku
  const w = Math.sin(f / 2.5) * 8
  const hands = [...toBody(588, 856, 15), ...toBody(640 + w, 846 + Math.cos(f / 2.5) * 3, 15)] as Hands
  return (
    <Camera dur={dur} from={CAM} to={CAM}>
      <Room mood="pagi" />
      <Desk />
      {/* buku catatan terbuka di meja */}
      <rect x={556} y={846} width={150} height={20} rx={4} fill="#5BA35B" />
      <rect x={562} y={838} width={66} height={18} rx={3} fill="#F4F1E8" />
      <rect x={634} y={838} width={66} height={18} rx={3} fill="#F4F1E8" />
      {/* sisipan: halaman buku diperbesar, daftar 1–7 */}
      <path d="M 640 710 L 600 836 M 760 710 L 690 836" stroke="#9AA5B8" strokeWidth={4} strokeDasharray="10 10" />
      <g transform="translate(600 460)">
        <rect width={200} height={250} rx={16} fill="#FFFFFF" />
        <rect width={200} height={30} rx={16} fill="#5BA35B" />
        {Array.from({ length: 7 }, (_, k) => {
          const st = dur * (0.12 + k * 0.1)
          const o = interpolate(f, [st, st + 6], [0, 1], clamp)
          const bw = interpolate(f, [st, st + 12], [0, 110], { ...clamp, easing: ease })
          return (
            <g key={k} opacity={o}>
              <text x={16} y={66 + k * 28} fontSize={24} fontWeight={800} fill="#3D5A8C" fontFamily="sans-serif">{k + 1}.</text>
              <rect x={52} y={56 + k * 28} width={bw} height={8} rx={4} fill="#9AA5B8" />
            </g>
          )
        })}
      </g>
      <RaniFig f={f} face="focus" lean={15} hands={hands} pencil />
    </Camera>
  )
}

const OUTFITS = ['#E1A43A', '#D9534F', '#3A7CC0', '#5BA35B', '#9B59B6', '#F2C14E', '#E07AA0']
// 7 gaya di depan kamera: tangan di pinggang, melambai, dua tangan ke atas, menunjuk, dst.
const POSES: Hands[] = [[-60, -20, 60, -20], [40, -70, 120, -300], [-120, -300, 120, -300], [-40, -60, 170, -190], [-60, -20, 100, -250], [-150, -160, 60, -20], [-110, -280, 40, -70]]

function A6({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const n = Math.min(7, 1 + Math.floor((f / dur) * 7))
  const local = f - ((n - 1) * dur) / 7
  const sq = interpolate(local, [0, 4, 10], [1.08, 0.94, 1], clamp)
  return (
    <AbsoluteFill>
      <Camera dur={dur} from={[580, 919, 1.4]} to={[580, 919, 1.4]}>
        <Room mood="pagi" />
        <circle cx={260} cy={560} r={120} fill="#FFF4D6" opacity={0.4} />
        <Tripod x={820} y={FLOOR} rec f={f} />
        <rect x={812} y={FLOOR - 90} width={16} height={90} fill="#222" />
        {/* berdiri di depan tripod, tiap take ganti kaus + gaya */}
        <g transform={`translate(480 ${FLOOR}) scale(1 ${sq}) translate(-480 ${-FLOOR})`}>
          <RaniFig x={480} y={FLOOR} s={1.25} stand f={f} hands={POSES[n - 1]} face={n % 2 ? 'happy' : 'smile'} shirt={OUTFITS[n - 1]} />
        </g>
        {/* kilau ganti gaya */}
        {local < 8 && Array.from({ length: 6 }, (_, k) => <circle key={k} cx={480 + Math.cos(k) * (60 + local * 12)} cy={700 + Math.sin(k) * (60 + local * 12)} r={10} fill="#FFFFFF" opacity={1 - local / 8} />)}
      </Camera>
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0 }}>
        <rect x={60} y={230} width={200} height={130} rx={24} fill="#1C1B22" opacity={0.85} />
        <circle cx={105} cy={295} r={16} fill="#E53935" />
        <text x={190} y={325} textAnchor="middle" fontSize={90} fontWeight={900} fill="#FFFFFF" fontFamily="sans-serif">{n}</text>
      </svg>
    </AbsoluteFill>
  )
}

function A7({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const pat = f < dur * 0.45
  // tangan menepuk leher tripod (dekat bahu, lengan wajar); tripod bergetar saat kena
  const lift = pat ? Math.abs(Math.sin(f / 4)) * 22 : 0
  const hit = pat && lift < 6 ? 4 : 0
  const back = interpolate(f, [dur * 0.42, dur * 0.52], [0, 1], { ...clamp, easing: ease })
  const hands = mix([40, -70, ...toBody(538, 792 - lift)] as Hands, LAP, back)
  const conv = interpolate(f, [dur * 0.4, dur * 0.85], [1, 0], { ...clamp, easing: ease })
  return (
    <Camera dur={dur} from={[560, 920, 1.35]} to={[480, 935, 1.6]}>
      <Room mood="pagi" />
      <Desk />
      <g transform={`translate(0 ${hit})`}><Tripod x={560} /></g>
      <RaniFig f={f} face={pat ? 'smile' : 'happy'} hands={hands} />
      {/* garis fokus: cincin putus-putus rapi yang mengecil ke kepala */}
      {!pat && (
        <g opacity={0.35 + 0.5 * (1 - conv)}>
          <circle cx={RX} cy={headY} r={120 + 220 * conv} fill="none" stroke="#3A7CC0" strokeWidth={8} strokeDasharray="34 22" strokeLinecap="round" transform={`rotate(${f * 2} ${RX} ${headY})`} />
          <circle cx={RX} cy={headY} r={150 + 260 * conv} fill="none" stroke="#3A7CC0" strokeWidth={5} strokeDasharray="20 26" strokeLinecap="round" opacity={0.6} transform={`rotate(${-f * 2} ${RX} ${headY})`} />
        </g>
      )}
    </Camera>
  )
}

/** Ikon kartu: 0 jam, 1 hati, 2 pesawat kertas. */
function Card({ kind, x, y, s }: { kind: number; x: number; y: number; s: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <rect x={-80} y={-80} width={160} height={160} rx={28} fill="#FFFFFF" />
      {kind === 0 && <g><circle r={50} fill="#3A7CC0" /><path d="M 0 -32 L 0 0 L 24 14" stroke="#FFF" strokeWidth={10} fill="none" strokeLinecap="round" /></g>}
      {kind === 1 && <path d="M 0 44 C -70 0 -50 -50 0 -20 C 50 -50 70 0 0 44 Z" fill="#E53935" />}
      {kind === 2 && <path d="M -50 10 L 54 -40 L 10 50 L 0 16 Z M 0 16 L 54 -40" fill="#5BA35B" stroke="#3F7D4E" strokeWidth={4} strokeLinejoin="round" />}
    </g>
  )
}

function A8({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  const flip = interpolate(f, [0, dur * 0.12], [1, 0], clamp)
  return (
    <Camera dur={dur} from={[590, 940, 1.55]} to={[620, 925, 1.35]}>
      <Room mood="pagi" />
      <Desk />
      <Laptop x={680} />
      <RaniFig f={f} face="happy" lean={8} hands={[...toBody(545, 855, 8), ...toBody(585, 852, 8)] as Hands} />
      {/* kartu naik lebih tinggi (y≈500) supaya tidak menutupi kepala Rani */}
      {[0, 1, 2].map(k => {
        const p = spring({ frame: f - dur * (0.3 + k * 0.17), fps, config: { damping: 11 } })
        return <Card key={k} kind={k} x={680 + (k - 1) * 130 * p} y={760 - 260 * p + Math.sin(f / 12 + k) * 8} s={0.8 * p} />
      })}
      {flip > 0 && <text x={680} y={560} textAnchor="middle" fontSize={70} fontWeight={800} fill="#D9534F" opacity={flip} fontFamily="sans-serif">+7 hari</text>}
    </Camera>
  )
}

function A9({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const tap = usePop(dur * 0.25)
  const rise = interpolate(f, [dur * 0.4, dur * 0.85], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.6)) })
  // grafik lebih dekat & rendah → lengan menunjuk dengan panjang wajar; batang terpendek (k=1) di ujung jari
  const hs = [220, 80 + 140 * rise, 240]
  return (
    <Camera dur={dur} from={CAM} to={CAM}>
      <Room mood="pagi" />
      <Desk />
      <Laptop x={680} />
      <RaniFig f={f} face="happy" hands={[40, -70, ...toBody(545, 712)] as Hands} point />
      {hs.map((h, k) => (
        <rect key={k} x={480 + k * 90} y={780 - h + Math.sin(f / 15 + k) * 5} width={70} height={h} rx={12}
          fill={k === 1 ? (rise > 0.9 ? '#5BA35B' : '#E07A5F') : '#3A7CC0'} />
      ))}
      <circle cx={605} cy={770 - hs[1]} r={30 * tap} fill="#FFFFFF" opacity={interpolate(f, [dur * 0.25, dur * 0.45], [0.9, 0], clamp)} />
    </Camera>
  )
}

function A10({ dur }: { dur: number }) {
  const f = useCurrentFrame()
  const m = interpolate(f, [dur * 0.45, dur * 0.8], [0, 1], { ...clamp, easing: ease })
  return (
    <Camera dur={dur} from={[480, 935, 1.6]} to={[600, 925, 1.3]}>
      <Room mood="pagi" />
      {/* tumpukan kertas berantakan → 7 kotak rapi */}
      {Array.from({ length: 7 }, (_, k) => {
        const mx = 580 + rnd(k) * 200, my = 760 + rnd(k + 20) * 200, mr = rnd(k + 40) * 80 - 40
        const nx = 540 + (k % 4) * 92, ny = 580 + Math.floor(k / 4) * 120
        const x = mx + (nx - mx) * m, y = my + (ny - my) * m
        return <rect key={k} x={x} y={y} width={80} height={95} rx={12} fill={m > 0.95 ? OUTFITS[k] : '#FFFFFF'} stroke="#CCC" strokeWidth={3}
          transform={`rotate(${mr * (1 - m)} ${x + 45} ${y + 50})`} />
      })}
      {m > 0 && m < 1 && Array.from({ length: 8 }, (_, k) => <circle key={`s${k}`} cx={600 + rnd(k + 5) * 400} cy={600 + rnd(k + 6) * 300} r={8} fill="#FFE066" opacity={Math.sin(m * Math.PI)} />)}
      <rect x={290} y={1000} width={190} height={26} rx={10} fill="#6E4A2A" />
      {/* memeluk buku catatan: kedua lengan menyilang di depan buku */}
      <RaniFig f={f} face="happy" hands={[30, -100, -24, -112]} backFront>
        <g transform="rotate(-8 0 -110)">
          <rect x={-44} y={-165} width={88} height={112} rx={8} fill="#5BA35B" />
          <rect x={-36} y={-157} width={10} height={96} rx={3} fill="#3F7D4E" />
        </g>
      </RaniFig>
    </Camera>
  )
}

export const SCENES: Record<string, React.FC<{ dur: number }>> = {
  a1: A1, a2: A2, a3: A3, a4: A4, a5: A5, a6: A6, a7: A7, a8: A8, a9: A9, a10: A10,
}
