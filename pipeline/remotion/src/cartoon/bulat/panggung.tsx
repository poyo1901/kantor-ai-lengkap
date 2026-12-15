/**
 * KARTUN BULAT PENEMU — KAMERA & PERAKIT ADEGAN.
 * Kamera membaca ukuran video: 1080×1920 (9:16) atau 1920×1080 (16:9) dari data adegan yang SAMA.
 * `Adegan` merakit skenario panggung (docs/kontrak-panggung.md bagian 4) → Nadia cukup menulis data, bukan gambar.
 */
import React from 'react'
import { useCurrentFrame, useVideoConfig } from 'remotion'
import { DUNIA, angka, iv, pada, type Kunci } from './dasar'
import { Depan, LATAR } from './latar'
import { Tokoh, ambilPose, campurPose, type Pose } from './pemeran'
import {
  Asap, Bintang, BolaLampu, CoretLabel, CoretLingkar, CoretPanah, IdeMuncul, Kejut, Kotak, LabuKaca, Meja, Mesin, PapanTulis,
  Pegas, RodaGigi, Simbol,
} from './properti'

export type Cam = [number, number, number] // [fokus x, fokus y, zoom]
/** Zoom 16:9 sedikit lebih longgar supaya tokoh utuh di layar yang lebih pendek. */
const LONGGAR_16_9 = 0.8

/** Hitung kamera efektif (dijepit agar tidak keluar dunia) untuk ukuran layar W×H. */
export function kameraEfektif([cx, cy, z]: Cam, W: number, H: number) {
  const lebar = W > H
  const zz = Math.max(z * (lebar ? LONGGAR_16_9 : 1), W / (DUNIA.x1 - DUNIA.x0), H / (DUNIA.y1 - DUNIA.y0))
  const hw = W / 2 / zz, hh = H / 2 / zz
  const jepit = (v: number, a: number, b: number) => (a > b ? (a + b) / 2 : Math.min(b, Math.max(a, v)))
  return { x: jepit(cx, DUNIA.x0 + hw, DUNIA.x1 - hw), y: jepit(cy, DUNIA.y0 + hh, DUNIA.y1 - hh), z: zz }
}

/** Bungkus panggung dengan kamera. `getar` = besar guncangan (px). */
export function Kamera({ cam, getar = 0, f, children }: { cam: Cam; getar?: number; f: number; children: React.ReactNode }) {
  const { width: W, height: H } = useVideoConfig()
  const k = kameraEfektif(cam, W, H)
  const gx = getar ? Math.sin(f * 2.3) * getar : 0, gy = getar ? Math.cos(f * 2.9) * getar * 0.7 : 0
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: 'absolute', inset: 0 }}>
      <g transform={`translate(${W / 2 + gx} ${H / 2 + gy}) scale(${k.z}) translate(${-k.x} ${-k.y})`}>{children}</g>
    </svg>
  )
}

/** Kamera bergerak halus dari `dari` ke `ke` sepanjang adegan. */
export const gerakKamera = (dari: Cam, ke: Cam | undefined, f: number, dur: number): Cam =>
  ke ? [iv(f, [0, dur], [dari[0], ke[0]]), iv(f, [0, dur], [dari[1], ke[1]]), iv(f, [0, dur], [dari[2], ke[2]])] : dari

// ───────────────────────── Skenario panggung ─────────────────────────
type Nilai = number | Kunci<number>
export type BendaData = { id: string; [k: string]: unknown }
export type TokohData = {
  id: string; siapa?: string; x: Nilai; y: Nilai; s?: number; hadap?: 1 | -1 | Kunci<1 | -1>
  pose?: string | Kunci<string>; ekspresi?: string | Kunci<string>; lihat?: number; benda?: BendaData
}
export type PropertiData = { id: string; x: Nilai; y: Nilai; s?: number; depan?: boolean; [k: string]: unknown }
export type EfekData = { id: string; x: number; y: number; t?: number; [k: string]: unknown }
export type Skenario = {
  latar: string
  kamera: { dari: Cam; ke?: Cam; getar?: number; getarSampai?: number }
  tokoh?: TokohData[]; properti?: PropertiData[]; efek?: EfekData[]
  /** lapisan depan (semak / labu besar) untuk kedalaman; bawaan true */
  depan?: boolean
}

const str = (v: unknown, d = '') => (typeof v === 'string' ? v : d)
const nm = (v: unknown, d = 0) => (typeof v === 'number' ? v : d)

/** Gambar satu properti stok dari data. */
export function Properti({ p, f, t }: { p: PropertiData | BendaData; f: number; t: number }) {
  const x = angka((p as PropertiData).x ?? 0, t), y = angka((p as PropertiData).y ?? 0, t), s = nm(p.s, 1)
  switch (p.id) {
    case 'labu-kaca': return <LabuKaca x={x} y={y} f={f} s={s} warna={str(p.warna, '#7FD1B9')} isi={nm(p.isi, 0.45)} buih={nm(p.buih)} bentuk={str(p.bentuk, 'kerucut') as 'kerucut'} />
    case 'meja': return <Meja x={x} y={y} s={s} w={nm(p.w, 460)} warna={str(p.warna, '#C98A52')} />
    case 'mesin': return <Mesin x={x} y={y} f={f} s={s} warna={str(p.warna, '#7FB8E6')} aktif={nm(p.aktif, 1)} />
    case 'papan-tulis': return <PapanTulis x={x} y={y} w={nm(p.w, 380)} h={nm(p.h, 240)} baris={(p.baris as string[]) ?? []} tulis={nm(p.tulis, 1)} />
    case 'bola-lampu-ide': return <BolaLampu x={x} y={y} f={f} s={s} nyala={nm(p.nyala, 1)} />
    case 'roda-gigi': return <RodaGigi x={x} y={y} f={f} r={nm(p.r, 60)} warna={str(p.warna, '#B9C2CC')} />
    case 'kotak': return <Kotak x={x} y={y} s={s} label={str(p.label)} />
    case 'pegas': return <Pegas x={x} y={y} f={f} s={s} />
    default: return null
  }
}

/** Gambar satu efek (muncul pada pecahan waktu `t` adegan). */
export function Efek({ e, f, dur }: { e: EfekData; f: number; dur: number }) {
  const mulai = Math.round(nm(e.t) * dur)
  switch (e.id) {
    case 'simbol-!': return <Simbol x={e.x} y={e.y} f={f} mulai={mulai} jenis="!" />
    case 'simbol-?': return <Simbol x={e.x} y={e.y} f={f} mulai={mulai} jenis="?" />
    case 'kejut': return <Kejut x={e.x} y={e.y} f={f} mulai={mulai} r={nm(e.r, 200)} />
    case 'bintang': return <Bintang x={e.x} y={e.y} f={f} mulai={mulai} />
    case 'ide': return <IdeMuncul x={e.x} y={e.y} f={f} mulai={mulai} />
    case 'asap': return <Asap x={e.x} y={e.y} f={f} mulai={mulai} s={nm(e.s, 1)} />
    case 'panah': return <CoretPanah x={e.x} y={e.y} kx={nm(e.kx, e.x + 200)} ky={nm(e.ky, e.y + 200)} f={f} mulai={mulai} lengkung={nm(e.lengkung, 0.3)} />
    case 'label': return <CoretLabel x={e.x} y={e.y} teks={str(e.teks, '?!')} f={f} mulai={mulai} rot={nm(e.rot, -6)} ukuran={nm(e.ukuran, 54)} />
    case 'lingkar': return <CoretLingkar x={e.x} y={e.y} rx={nm(e.rx, 120)} ry={nm(e.ry, 90)} f={f} mulai={mulai} />
    default: return null
  }
}

/** Pose pada waktu t (dilebur dari pose sebelumnya). */
export function poseDi(kunci: string | Kunci<string> | undefined, t: number): Pose {
  const { dari, ke, k } = pada<string>(kunci ?? 'diam', t)
  return k >= 1 ? ambilPose(ke) : campurPose(ambilPose(dari), ambilPose(ke), k)
}
/** Ekspresi pada waktu t (berganti di tengah lebur). */
export function ekspresiDi(kunci: string | Kunci<string> | undefined, t: number): string {
  const { dari, ke, k } = pada<string>(kunci ?? 'biasa', t)
  return k < 0.5 ? dari : ke
}

/**
 * Rakit satu adegan dari skenario. `siapa` = id pemeran yang sedang bicara (mulutnya digerakkan oleh `mulut`).
 * `mulut` boleh angka tetap atau fungsi frame → 0..1 (mis. dari env.json).
 */
export function Adegan({ data, dur, siapa, mulut }: { data: Skenario; dur: number; siapa?: string; mulut?: number | ((f: number) => number) }) {
  const f = useCurrentFrame()
  const t = dur > 0 ? Math.min(1, f / dur) : 0
  const { width: W, height: H } = useVideoConfig()
  const cam = gerakKamera(data.kamera.dari, data.kamera.ke, f, dur)
  const geser = kameraEfektif(cam, W, H).x - 540
  const L = LATAR[data.latar] ?? LATAR.laboratorium
  const m = typeof mulut === 'function' ? mulut(f) : mulut ?? 0
  const tokoh = [...(data.tokoh ?? [])].sort((a, b) => angka(a.y, t) - angka(b.y, t))
  const getar = data.kamera.getar && f < (data.kamera.getarSampai ?? 1) * dur ? data.kamera.getar : 0
  return (
    <Kamera f={f} cam={cam} getar={getar}>
      <L f={f} geser={geser} />
      {(data.properti ?? []).filter((p) => !p.depan).map((p, i) => <Properti key={i} p={p} f={f} t={t} />)}
      {tokoh.map((k, i) => {
        const hadap = typeof k.hadap === 'number' || k.hadap === undefined ? (k.hadap ?? 1) : pada<1 | -1>(k.hadap, t).ke
        return <Tokoh key={i} id={k.id} x={angka(k.x, t)} y={angka(k.y, t)} f={f + i * 17} s={k.s ?? 1} hadap={hadap}
          pose={poseDi(k.pose, t)} ekspresi={ekspresiDi(k.ekspresi, t)} lihat={k.lihat ?? 0}
          mulut={(k.siapa ?? k.id) === siapa ? m : 0}
          benda={k.benda ? <Properti p={{ ...k.benda, x: 0, y: 0 }} f={f} t={t} /> : undefined} />
      })}
      {(data.properti ?? []).filter((p) => p.depan).map((p, i) => <Properti key={'d' + i} p={p} f={f} t={t} />)}
      {(data.efek ?? []).map((e, i) => <Efek key={i} e={e} f={f} dur={dur} />)}
      {data.depan !== false && <Depan id={data.latar} f={f} geser={geser} />}
    </Kamera>
  )
}

/** Mulut dari env.json: nilai per frame video; `mulai` = frame awal adegan di video. */
export const mulutDariEnv = (env: number[], mulai: number) => (f: number) => env[Math.min(env.length - 1, Math.max(0, mulai + f))] ?? 0
/** Mulut tiruan (tanpa suara) untuk pratinjau: buka-tutup seperti bicara. */
export const mulutTiruan = (f: number) => Math.max(0, Math.sin(f / 2.2) * 0.6 + Math.sin(f / 5.3) * 0.4)
