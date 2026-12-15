/* Suara halaman Alur Kerja (permintaan Bos 2026-11-22): denyut "loading" lembut selama ada agen yang bekerja,
   bunyi "selesai" saat seorang agen menyelesaikan tahapnya, bunyi rendah saat gagal. Disintesis Web Audio (tanpa berkas),
   bisa dimatikan (disimpan per browser). Browser baru mengizinkan suara setelah klik pertama di halaman. */

const KUNCI = 'alur-suara'
let ctx: AudioContext | null = null
let master: GainNode | null = null
let loop: number | null = null

function audio(): AudioContext | null {
  try {
    if (!ctx) {
      ctx = new AudioContext()
      master = ctx.createGain()
      master.gain.value = 0.5
      master.connect(ctx.destination)
    }
    if (ctx.state === 'suspended') void ctx.resume()
    return ctx.state === 'running' ? ctx : null
  } catch { return null }
}

export function suaraNyala(): boolean {
  try { return localStorage.getItem(KUNCI) !== '0' } catch { return true }
}

export function aturSuara(on: boolean) {
  try { localStorage.setItem(KUNCI, on ? '1' : '0') } catch { /* abaikan */ }
  if (!on) hentikanLoading()
}

/** Pasang sekali: klik/ketuk pertama membuka izin audio browser. */
export function pasangBuka() {
  const buka = () => { audio(); window.removeEventListener('pointerdown', buka) }
  window.addEventListener('pointerdown', buka)
}

function nada(c: AudioContext, frek: number, mulai: number, lama: number, kuat: number, jenis: OscillatorType = 'sine') {
  const o = c.createOscillator(), g = c.createGain()
  o.type = jenis
  o.frequency.setValueAtTime(frek, mulai)
  g.gain.setValueAtTime(0.0001, mulai)
  g.gain.exponentialRampToValueAtTime(kuat, mulai + 0.015)
  g.gain.exponentialRampToValueAtTime(0.0001, mulai + lama)
  o.connect(g).connect(master!)
  o.start(mulai)
  o.stop(mulai + lama + 0.05)
}

/* ───── musik pop selama agen bekerja (permintaan Bos 2026-11-22) ─────
   Lagu ORISINAL yang disintesis langsung (bukan lagu pop berhak cipta): 84 BPM (versi tenang), progresi I–V–vi–IV (C–G–Am–F),
   kick + clap + hi-hat, bass, chord stab, dan melodi pendek yang berulang tiap 4 birama. Mulai/berhenti dengan fade. */
const BPM = 76, LANGKAH = 60 / BPM / 4            // 1 langkah = 1/16 not
// LAGU "Senja di Kantor" (orisinal, Bos 2026-11-22: ganti lagu yang tenang): piano berdenting arpeggio di atas pad hangat,
// progresi akor ber-7 yang lembut Fmaj7 – Em7 – Dm7 – Cmaj7 (tiap akor 1 birama), melodi panjang dua frase, tanpa drum.
const AKOR = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]   // Fmaj7, Em7, Dm7, Cmaj7
const ARPEG = [0, 1, 2, 3, 2, 1, 2, 3]            // urutan nada akor per 1/8 not (naik-turun seperti air)
const MELODI = [  // 8 birama (2 putaran akor), per birama 16 langkah; null = diam
  [76, null, null, null, null, null, 72, null, 74, null, null, null, null, null, null, null],
  [71, null, null, null, null, null, null, null, 74, null, 76, null, null, null, null, null],
  [77, null, null, null, 76, null, null, null, 74, null, null, null, 72, null, null, null],
  [71, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
  [81, null, null, null, null, null, 79, null, 77, null, null, null, null, null, 76, null],
  [74, null, null, null, null, null, null, null, 76, null, 79, null, null, null, null, null],
  [77, null, null, null, 76, null, null, null, 74, null, null, null, 76, null, null, null],
  [72, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
]
const hz = (m: number) => 440 * Math.pow(2, (m - 69) / 12)
let bus: GainNode | null = null
let langkahKe = 0, waktuBerikut = 0
let derau: AudioBuffer | null = null

function bufDerau(c: AudioContext): AudioBuffer {
  if (!derau) {
    derau = c.createBuffer(1, c.sampleRate * 0.5, c.sampleRate)
    const d = derau.getChannelData(0)
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  }
  return derau
}

function suara1(c: AudioContext, t: number, frek: number, lama: number, kuat: number, jenis: OscillatorType, saring?: number) {
  const o = c.createOscillator(), g = c.createGain()
  o.type = jenis
  o.frequency.setValueAtTime(frek, t)
  g.gain.setValueAtTime(0.0001, t)
  g.gain.exponentialRampToValueAtTime(kuat, t + 0.01)
  g.gain.exponentialRampToValueAtTime(0.0001, t + lama)
  let akhir: AudioNode = g
  if (saring) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = saring; g.connect(f); akhir = f }
  o.connect(g)
  akhir.connect(bus!)
  o.start(t)
  o.stop(t + lama + 0.05)
}

function kick(c: AudioContext, t: number) {
  const o = c.createOscillator(), g = c.createGain()
  o.frequency.setValueAtTime(140, t)
  o.frequency.exponentialRampToValueAtTime(45, t + 0.12)
  g.gain.setValueAtTime(0.3, t)
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.28)
  o.connect(g).connect(bus!)
  o.start(t); o.stop(t + 0.3)
}

function derauSingkat(c: AudioContext, t: number, lama: number, kuat: number, jenis: BiquadFilterType, frek: number) {
  const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain()
  s.buffer = bufDerau(c)
  f.type = jenis; f.frequency.value = frek
  g.gain.setValueAtTime(kuat, t)
  g.gain.exponentialRampToValueAtTime(0.0001, t + lama)
  s.connect(f).connect(g).connect(bus!)
  s.start(t); s.stop(t + lama + 0.02)
}

/** Nada piano lembut: dentingan cepat lalu meluruh panjang (sinus + sedikit segitiga satu oktaf di atas). */
function piano(c: AudioContext, t: number, m: number, kuat: number, lama: number) {
  suara1(c, t, hz(m), lama, kuat, 'sine')
  suara1(c, t, hz(m + 12), lama * 0.4, kuat * 0.25, 'triangle', 3000)
}

function mainkanLangkah(c: AudioContext, n: number, t: number) {
  const birama = Math.floor(n / 16) % 8, s = n % 16, akor = AKOR[birama % 4]
  if (s === 0) {  // pad hangat sepanjang birama + bass akar
    akor.forEach(m => suara1(c, t, hz(m), LANGKAH * 16, 0.022, 'triangle', 900))
    suara1(c, t, hz(akor[0] - 12), LANGKAH * 14, 0.09, 'sine')
  }
  if (s % 2 === 0) piano(c, t, akor[ARPEG[s / 2]] + 12, 0.035, LANGKAH * 6)   // arpeggio 1/8
  const mel = MELODI[birama][s]
  if (mel) piano(c, t, mel, 0.06, LANGKAH * 12)
}

function jadwalkan() {
  const c = audio()
  if (!c || !bus) return
  if (waktuBerikut < c.currentTime) waktuBerikut = c.currentTime + 0.05
  while (waktuBerikut < c.currentTime + 0.25) {  // jadwal 250 ms ke depan → ketukan tetap rapi walau tab sibuk
    mainkanLangkah(c, langkahKe, waktuBerikut)
    langkahKe++
    waktuBerikut += LANGKAH
  }
}

export function mulaiLoading() {
  if (loop != null || !suaraNyala()) return
  const c = audio()
  if (!c) return
  bus = c.createGain()
  bus.gain.setValueAtTime(0.0001, c.currentTime)
  bus.gain.exponentialRampToValueAtTime(0.3, c.currentTime + 2)   // masuk perlahan
  bus.connect(master!)
  langkahKe = 0; waktuBerikut = c.currentTime + 0.05
  jadwalkan()
  loop = window.setInterval(jadwalkan, 60)
}

export function hentikanLoading() {
  if (loop != null) { window.clearInterval(loop); loop = null }
  const c = ctx, b = bus
  if (c && b) {  // keluar perlahan lalu lepas
    b.gain.cancelScheduledValues(c.currentTime)
    b.gain.setValueAtTime(Math.max(0.0001, b.gain.value), c.currentTime)
    b.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + 1)
    window.setTimeout(() => b.disconnect(), 1200)
  }
  bus = null
}

/** Agen selesai: satu "ting" bening seperti lonceng kecil (nada dasar + nada atas yang cepat hilang). */
export function bunyiSelesai() {
  const c = audio()
  if (!c || !suaraNyala()) return
  const t = c.currentTime
  nada(c, 1568, t, 1.2, 0.16)          // G6, gema panjang
  nada(c, 3951, t, 0.35, 0.04)         // kilau atas (B7), cepat hilang
}

/** Agen gagal/tertahan: dua nada turun yang rendah. */
export function bunyiGagal() {
  const c = audio()
  if (!c || !suaraNyala()) return
  const t = c.currentTime
  nada(c, 392, t, 0.35, 0.1, 'triangle')
  nada(c, 293.66, t + 0.18, 0.5, 0.1, 'triangle')
}
