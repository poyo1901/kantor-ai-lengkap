/**
 * KARTUN BULAT PENEMU — dasar bersama: palet, garis tinta, alat waktu (keyframe), angka acak deterministik.
 * Semua animasi dihitung dari frame; tidak ada filter SVG (render cepat di VPS 2 core).
 */
import { Easing, interpolate } from 'remotion'
import { loadFont } from '@remotion/google-fonts/ComicNeue'

export const INK = '#232038'
export const MERAH = '#E8473B' // coretan ide
export const KUNING = '#FFD66B'
export const D = Math.PI / 180
/** Tulisan tangan coretan/label (Google Fonts, OFL). */
export const TULISAN = `${loadFont('normal', { weights: ['700'], subsets: ['latin'] }).fontFamily}, Comic Sans MS, sans-serif`

/** Batas dunia: kanvas 1080×1920, digambar lebih lebar supaya 16:9 tidak kosong. */
export const DUNIA = { x0: -420, x1: 1500, y0: 0, y1: 1920 }
/** Garis lantai bawaan semua latar (kaki tokoh berdiri di sekitar y 1420–1700). */
export const LANTAI = 1380

const CL = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const
export const EIO = Easing.inOut(Easing.cubic)
const naik = (inp: number[]) => inp.reduce<number[]>((a, v, i) => { a.push(i > 0 && v <= a[i - 1] ? a[i - 1] + 0.01 : v); return a }, [])
/** interpolate yang aman untuk keyframe tidak naik ketat & selalu dijepit. */
export const iv = (f: number, inp: number[], out: number[], easing: (t: number) => number = EIO) =>
  interpolate(f, naik(inp), out, { ...CL, easing })
/** Meletup 0 → 1 dengan pantulan. */
export const pop = (f: number, mulai: number, lama = 8) => iv(f, [mulai, mulai + lama], [0, 1], Easing.out(Easing.back(2.2)))
export const rnd = (i: number) => { const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x) }
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t

/** Keyframe waktu: [[t, nilai], …] dengan t pecahan durasi adegan (0..1). */
export type Kunci<T> = [number, T][]
/** Cari nilai aktif pada t; `dari` = nilai sebelumnya, `k` = 0..1 transisi (lama `lebur` pecahan durasi). */
export function pada<T>(kunci: Kunci<T> | T, t: number, lebur = 0.08): { dari: T; ke: T; k: number } {
  if (!Array.isArray(kunci) || kunci.length === 0 || !Array.isArray(kunci[0])) return { dari: kunci as T, ke: kunci as T, k: 1 }
  const ks = kunci as Kunci<T>
  let i = 0
  while (i + 1 < ks.length && ks[i + 1][0] <= t) i++
  if (t < ks[0][0] || i === 0) return { dari: ks[0][1], ke: ks[0][1], k: 1 }
  const k = Math.min(1, (t - ks[i][0]) / lebur)
  return { dari: ks[i - 1][1], ke: ks[i][1], k: EIO(k) }
}
/** Angka berkeyframe (mis. posisi x yang bergerak): dihaluskan antar kunci. */
export function angka(nilai: number | Kunci<number>, t: number): number {
  if (typeof nilai === 'number') return nilai
  if (nilai.length === 1) return nilai[0][1]
  return iv(t, nilai.map((k) => k[0]), nilai.map((k) => k[1]))
}
