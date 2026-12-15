/** Data yang dikirim pipeline ke template (props.json). */

export type Theme = {
  bg: string
  card: string
  text: string
  accent: string
  secondary: string
  muted: string
}

export type SceneType = 'hook' | 'fact_card' | 'stat' | 'list' | 'quote' | 'outro'

export type Scene = {
  type: SceneType
  kalimat: number[]
  text?: string
  subtext?: string
  icon?: string
  emphasis?: string[]
  value?: string
  label?: string
  items?: string[]
}

/** Satu kata narasi dengan waktu (detik, relatif terhadap audio akhir). */
export type Word = { text: string; start: number; end: number; sentence: number }

/** Waktu tiap kalimat naskah (indeks 0 = kalimat 1). */
export type Span = { start: number; end: number }

export type ShortProps = {
  scenes: Scene[]
  words: Word[]
  sentences: Span[]
  audio: string
  durationSec: number
  theme: Theme
  channelName: string
}

/** Adegan video cerita bergambar: gambar AI + gerak kamera, durasi dari kalimat narasi. */
export type StoryScene = {
  kalimat: number[]
  image: string
  motion?: 'zoom-in' | 'zoom-out' | 'pan-left' | 'pan-right' | 'pan-up' | 'pan-down'
  caption?: string
  shake?: boolean
}

export type StoryProps = {
  scenes: StoryScene[]
  words: Word[]
  sentences: Span[]
  audio: string
  durationSec: number
  theme: Theme
}

export type CardProps = {
  label: string
  title: string
  points: string[]
  footer: string
  theme: Theme
  channelName: string
}

export const DEFAULT_THEME: Theme = {
  bg: '#0F172A',
  card: '#1E293B',
  text: '#FFFFFF',
  accent: '#FBBF24',
  secondary: '#3B82F6',
  muted: '#94A3B8',
}
