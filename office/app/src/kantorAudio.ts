/**
 * kantorAudio.ts — Kantor AI: suara kantor yang hidup (semua disintesis Web Audio, tanpa file audio).
 *
 * - Ketikan keyboard per karakter yang sedang bekerja (nada & arah stereo mengikuti karakter/posisinya)
 * - Musik latar menenangkan (pad akor + denting pentatonik, generatif)
 * Mengikuti volume/mute dari sounds.ts (masterVolume).
 */

import * as sfx from './sounds'

let ctx: AudioContext | null = null
let sfxBus: GainNode | null = null
let musicBus: GainNode | null = null
let musicDelay: DelayNode | null = null
let noiseBuffer: AudioBuffer | null = null

const SFX_LEVEL = 2.6
const MUSIC_LEVEL = 0.8
const MUSIC_KEY = 'kantor-music-on'

function audio(): AudioContext | null {
  try {
    if (!ctx) {
      ctx = new AudioContext()
      const limiter = ctx.createDynamicsCompressor()
      limiter.threshold.value = -10
      limiter.knee.value = 6
      limiter.ratio.value = 12
      limiter.attack.value = 0.003
      limiter.release.value = 0.15
      limiter.connect(ctx.destination)
      sfxBus = ctx.createGain()
      sfxBus.connect(limiter)
      musicBus = ctx.createGain()
      // gema halus untuk musik
      musicDelay = ctx.createDelay(1.0)
      musicDelay.delayTime.value = 0.42
      const fb = ctx.createGain()
      fb.gain.value = 0.32
      const damp = ctx.createBiquadFilter()
      damp.type = 'lowpass'
      damp.frequency.value = 1800
      musicDelay.connect(damp).connect(fb).connect(musicDelay)
      musicDelay.connect(limiter)
      musicBus.connect(limiter)
      musicBus.connect(musicDelay)
      // buffer noise 1 detik untuk ketikan
      noiseBuffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate)
      const d = noiseBuffer.getChannelData(0)
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
      syncLevels()
    }
    return ctx
  } catch {
    return null
  }
}

/** Panggil saat volume/mute berubah. */
export function syncLevels() {
  if (!ctx || !sfxBus || !musicBus) return
  const v = sfx.getVolume()
  const t = ctx.currentTime
  sfxBus.gain.setTargetAtTime(v * SFX_LEVEL, t, 0.05)
  musicBus.gain.setTargetAtTime(musicEnabled() ? v * MUSIC_LEVEL : 0, t, 0.6)
}

/** Browser mengizinkan audio hanya setelah interaksi pertama pengguna. */
export function installUnlock() {
  const unlock = () => {
    const c = audio()
    if (c && c.state === 'suspended') c.resume().catch(() => {})
    if (musicEnabled()) startMusic()
  }
  window.addEventListener('pointerdown', unlock)
  window.addEventListener('keydown', unlock)
}

function ready(): AudioContext | null {
  const c = audio()
  if (!c || c.state !== 'running' || sfx.isMuted()) return null
  return c
}

function panner(c: AudioContext, pan: number): StereoPannerNode {
  const p = c.createStereoPanner()
  p.pan.value = Math.max(-0.8, Math.min(0.8, pan))
  p.connect(sfxBus!)
  return p
}

/** Variasi nada stabil per karakter (dari id). */
function seedOf(id: string): number {
  let h = 0
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 1000
  return h / 1000
}

/** Posisi x karakter (0–100 %) → pan stereo (-1..1). */
export function panFromX(xPercent: number): number {
  return (xPercent / 100) * 2 - 1
}

/** Rangkaian klik keyboard (2–5 tombol) untuk karakter yang bekerja. */
export function typingBurst(id: string, pan: number) {
  const c = ready()
  if (!c || !noiseBuffer) return
  const seed = seedOf(id)
  const out = panner(c, pan)
  const keys = 2 + Math.floor(Math.random() * 4)
  let t = c.currentTime + 0.01
  for (let i = 0; i < keys; i++) {
    const n = c.createBufferSource()
    n.buffer = noiseBuffer
    const hp = c.createBiquadFilter()
    hp.type = 'bandpass'
    hp.frequency.value = 2200 + seed * 1600 + Math.random() * 600
    hp.Q.value = 2.5
    const g = c.createGain()
    const lvl = 0.09 + Math.random() * 0.04
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(lvl, t + 0.002)
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.03)
    n.connect(hp).connect(g).connect(out)
    n.start(t, Math.random() * 0.9, 0.04)
    t += 0.06 + Math.random() * 0.09
  }
}

// ---------------------------------------------------------------------------
// Musik latar generatif
// ---------------------------------------------------------------------------

const CHORDS = [
  [48, 52, 55, 59, 62], // Cmaj9
  [45, 48, 52, 55, 59], // Am9
  [41, 45, 48, 52, 55], // Fmaj7(9)
  [43, 47, 50, 52, 55], // G6
]
const PENTA = [72, 74, 76, 79, 81, 84] // C mayor pentatonik
const CHORD_SEC = 8

let musicTimer: number | null = null
let pluckTimer: number | null = null
let chordIndex = 0

const midiHz = (m: number) => 440 * Math.pow(2, (m - 69) / 12)

export function musicEnabled(): boolean {
  try { return localStorage.getItem(MUSIC_KEY) !== '0' } catch { return true }
}

export function setMusicEnabled(on: boolean) {
  try { localStorage.setItem(MUSIC_KEY, on ? '1' : '0') } catch { /* abaikan */ }
  if (on) startMusic()
  syncLevels()
}

function padChord(c: AudioContext, notes: number[]) {
  const t = c.currentTime
  const lp = c.createBiquadFilter()
  lp.type = 'lowpass'
  lp.frequency.value = 900
  const g = c.createGain()
  g.gain.setValueAtTime(0.0001, t)
  g.gain.exponentialRampToValueAtTime(0.13, t + 2.5)            // naik pelan
  g.gain.setValueAtTime(0.13, t + CHORD_SEC - 1.5)
  g.gain.exponentialRampToValueAtTime(0.0001, t + CHORD_SEC + 2) // turun, tumpang tindih dengan akor berikut
  lp.connect(g).connect(musicBus!)
  for (const m of notes) {
    for (const det of [-4, 4]) {
      const o = c.createOscillator()
      o.type = det < 0 ? 'sine' : 'triangle'
      o.frequency.value = midiHz(m)
      o.detune.value = det
      const og = c.createGain()
      og.gain.value = 1 / (notes.length * 2)
      o.connect(og).connect(lp)
      o.start(t)
      o.stop(t + CHORD_SEC + 2.2)
    }
  }
}

function pluck(c: AudioContext) {
  const t = c.currentTime
  const o = c.createOscillator()
  o.type = 'sine'
  o.frequency.value = midiHz(PENTA[Math.floor(Math.random() * PENTA.length)])
  const g = c.createGain()
  g.gain.setValueAtTime(0.0001, t)
  g.gain.exponentialRampToValueAtTime(0.08, t + 0.02)
  g.gain.exponentialRampToValueAtTime(0.0001, t + 2.2)
  o.connect(g).connect(musicBus!)
  o.start(t)
  o.stop(t + 2.3)
}

export function startMusic() {
  const c = audio()
  if (!c || c.state !== 'running' || musicTimer !== null) return
  const nextChord = () => {
    if (musicEnabled() && !sfx.isMuted() && document.visibilityState === 'visible') {
      padChord(c, CHORDS[chordIndex % CHORDS.length])
    }
    chordIndex++
  }
  nextChord()
  musicTimer = window.setInterval(nextChord, CHORD_SEC * 1000)
  const schedulePluck = () => {
    pluckTimer = window.setTimeout(() => {
      if (musicEnabled() && !sfx.isMuted() && document.visibilityState === 'visible' && Math.random() < 0.7) pluck(c)
      schedulePluck()
    }, 1500 + Math.random() * 2500)
  }
  schedulePluck()
  syncLevels()
}

export function stopMusic() {
  if (musicTimer !== null) { clearInterval(musicTimer); musicTimer = null }
  if (pluckTimer !== null) { clearTimeout(pluckTimer); pluckTimer = null }
}
