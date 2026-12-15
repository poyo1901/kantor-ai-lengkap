import React from 'react'
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion'
import type { Span, Theme, Word } from '../types'
import { ProgressBar } from '../ui'
import { Caption, Subtitles } from '../Story'
import { EPISODES } from './episodes'

/** Adegan storyboard kartun: `id` menunjuk komponen di SCENES episode. */
export type CartoonScene = { id: string; kalimat: number[]; caption?: string }
/** Efek suara per adegan (indeks adegan) & musik latar — file di public-dir.
 *  `t` (detik dari awal video, efek `sekali`): bunyi tepat di kata pemicunya; tanpa `t` → di awal adegan. */
export type CartoonSfx = { scene: number; file: string; loop: boolean; volume: number; t?: number }
export type CartoonProps = {
  episode: string
  sfx?: CartoonSfx[]
  music?: { file: string; volume: number }
  scenes: CartoonScene[]
  words: Word[]
  sentences: Span[]
  audio: string
  durationSec: number
  theme: Theme
}

const FADE = 8

function Fade({ children, first }: { children: React.ReactNode; first: boolean }) {
  const f = useCurrentFrame()
  return <AbsoluteFill style={{ opacity: first ? 1 : interpolate(f, [0, FADE], [0, 1], { extrapolateRight: 'clamp' }) }}>{children}</AbsoluteFill>
}

export const Cartoon: React.FC<CartoonProps> = ({ episode, scenes, words, sentences, audio, theme, sfx = [], music }) => {
  const SCENES = EPISODES[episode] ?? {}
  const { fps, durationInFrames, width, height } = useVideoConfig()
  // 16:9 (video panjang): subtitle & caption 9:16 diperkecil 75% dan diletakkan di bawah tengah
  const lebar = width > height
  const Teks = ({ children }: { children: React.ReactNode }) => lebar
    ? <div style={{ position: 'absolute', left: (width - 1080 * 0.75) / 2, top: height - 70 - 1500 * 0.75, width: 1080, height: 1920,
        transform: 'scale(0.75)', transformOrigin: 'top left' }}>{children}</div>
    : <>{children}</>
  const starts = scenes.map((s, i) => (i === 0 ? 0 : Math.max(0, Math.round((sentences[s.kalimat[0] - 1]?.start ?? 0) * fps) - FADE)))
  return (
    <AbsoluteFill style={{ backgroundColor: '#000' }}>
      {scenes.map((s, i) => {
        const from = starts[i]
        const to = i + 1 < scenes.length ? starts[i + 1] + FADE : durationInFrames
        const C = SCENES[s.id]
        if (!C || to <= from) return null
        return (
          <Sequence key={i} from={from} durationInFrames={to - from}>
            <Fade first={i === 0}><C dur={to - from} /></Fade>
            {s.caption && <Teks><Caption text={s.caption} theme={theme} /></Teks>}
            {sfx.filter(x => x.scene === i).map((x, k) => {
              const bunyi = <Audio src={staticFile(x.file)} loop={x.loop}
                volume={f => (x.loop ? Math.min(1, f / 10, (to - from - f) / 10) : 1) * x.volume} />
              const mulai = !x.loop && x.t != null ? Math.min(to - from - 1, Math.max(0, Math.round(x.t * fps) - from)) : 0
              return mulai > 0 ? <Sequence key={k} from={mulai}>{bunyi}</Sequence> : <React.Fragment key={k}>{bunyi}</React.Fragment>
            })}
          </Sequence>
        )
      })}
      <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0) 18%, rgba(0,0,0,0) 58%, rgba(0,0,0,0.5) 100%)' }} />
      <Teks><Subtitles words={words} theme={theme} /></Teks>
      {!lebar && <ProgressBar theme={theme} />}
      <Audio src={staticFile(audio)} />
      {music && <Audio src={staticFile(music.file)} loop
        volume={f => Math.min(1, f / 30, (durationInFrames - f) / 30) * music.volume} />}
    </AbsoluteFill>
  )
}
