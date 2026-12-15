import React from 'react'
import { AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion'
import type { StoryProps, StoryScene, Theme, Word } from './types'
import { ProgressBar, SAFE, CONTENT_W } from './ui'
import { HEADING } from './fonts'

const FADE = 8 // frame transisi silang antar adegan

/** Gerak kamera (Ken Burns) per adegan — gambar diam terasa hidup. */
const MOVES: Record<string, { s: [number, number]; x: [number, number]; y: [number, number] }> = {
  'zoom-in':   { s: [1.05, 1.22], x: [0, 0], y: [0, 0] },
  'zoom-out':  { s: [1.25, 1.06], x: [0, 0], y: [0, 0] },
  'pan-left':  { s: [1.18, 1.18], x: [4, -4], y: [0, 0] },
  'pan-right': { s: [1.18, 1.18], x: [-4, 4], y: [0, 0] },
  'pan-up':    { s: [1.18, 1.18], x: [0, 0], y: [4, -4] },
  'pan-down':  { s: [1.18, 1.18], x: [0, 0], y: [-4, 4] },
}

function SceneImage({ scene, dur, isFirst }: { scene: StoryScene; dur: number; isFirst: boolean }) {
  const frame = useCurrentFrame()
  const m = MOVES[scene.motion ?? 'zoom-in'] ?? MOVES['zoom-in']
  const p = interpolate(frame, [0, dur], [0, 1], { extrapolateRight: 'clamp' })
  const ease = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2
  const s = m.s[0] + (m.s[1] - m.s[0]) * ease
  const x = m.x[0] + (m.x[1] - m.x[0]) * ease
  const y = m.y[0] + (m.y[1] - m.y[0]) * ease
  const opacity = isFirst ? 1 : interpolate(frame, [0, FADE], [0, 1], { extrapolateRight: 'clamp' })
  // guncangan singkat untuk momen tegang (mis. ledakan torpedo)
  const shake = scene.shake && frame < 18 ? Math.sin(frame * 2.3) * (18 - frame) * 0.9 : 0
  return (
    <AbsoluteFill style={{ opacity, overflow: 'hidden' }}>
      <Img src={staticFile(scene.image)} style={{
        width: '100%', height: '100%', objectFit: 'cover',
        transform: `translate(${x + shake * 0.1}%, ${y}%) scale(${s}) rotate(${shake * 0.05}deg)`,
      }} />
    </AbsoluteFill>
  )
}

/** Teks keterangan singkat di atas (mis. "23 November 1942"). */
export function Caption({ text, theme }: { text: string; theme: Theme }) {
  const frame = useCurrentFrame()
  const o = interpolate(frame, [4, 12], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  return (
    <div style={{ position: 'absolute', top: SAFE.top + 20, left: SAFE.left, width: CONTENT_W, display: 'flex', justifyContent: 'center', opacity: o }}>
      <div style={{
        fontFamily: HEADING, fontWeight: 800, fontSize: 52, color: theme.bg, background: theme.accent,
        padding: '14px 34px', borderRadius: 18, boxShadow: '0 10px 30px rgba(0,0,0,0.4)', textAlign: 'center',
      }}>{text}</div>
    </div>
  )
}

export function Subtitles({ words, theme }: { words: Word[]; theme: Theme }) {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const t = frame / fps
  // halaman ≤ 3 kata, putus di tanda baca / ganti kalimat
  const pages = React.useMemo(() => {
    const out: Word[][] = []
    let cur: Word[] = []
    words.forEach((w, i) => {
      cur.push(w)
      const n = words[i + 1]
      if (!n || cur.length >= 3 || /[.,!?;:…]$/.test(w.text) || n.sentence !== w.sentence) { out.push(cur); cur = [] }
    })
    return out
  }, [words])
  const idx = pages.findIndex((p, i) => t >= p[0].start && t < (pages[i + 1]?.[0].start ?? Infinity))
  if (idx < 0) return null
  const page = pages[idx]
  return (
    <div style={{
      position: 'absolute', left: SAFE.left, width: CONTENT_W, top: SAFE.subTop, height: SAFE.subBottom - SAFE.subTop,
      display: 'flex', alignItems: 'center', justifyContent: 'center', flexWrap: 'wrap', textAlign: 'center',
    }}>
      {page.map((w, i) => {
        const active = t >= w.start && (i === page.length - 1 || t < page[i + 1].start)
        return (
          <span key={i} style={{
            fontFamily: HEADING, fontWeight: 800, fontSize: 88, margin: '0 14px', lineHeight: 1.15, display: 'inline-block',
            color: active ? theme.accent : '#FFFFFF', transform: `scale(${active ? 1.08 : 1})`,
            textShadow: '0 6px 20px rgba(0,0,0,0.9)', WebkitTextStroke: '4px rgba(0,0,0,0.7)', paintOrder: 'stroke fill',
          }}>{w.text}</span>
        )
      })}
    </div>
  )
}

export const Story: React.FC<StoryProps> = ({ scenes, words, sentences, audio, theme }) => {
  const { fps, durationInFrames } = useVideoConfig()
  const starts = scenes.map((s, i) => (i === 0 ? 0 : Math.max(0, Math.round((sentences[s.kalimat[0] - 1]?.start ?? 0) * fps) - FADE)))
  return (
    <AbsoluteFill style={{ backgroundColor: '#000' }}>
      {scenes.map((s, i) => {
        const from = starts[i]
        const to = i + 1 < scenes.length ? starts[i + 1] + FADE : durationInFrames
        if (to <= from) return null
        return (
          <Sequence key={i} from={from} durationInFrames={to - from}>
            <SceneImage scene={s} dur={to - from} isFirst={i === 0} />
            {s.caption && <Caption text={s.caption} theme={theme} />}
          </Sequence>
        )
      })}
      {/* gradasi gelap atas & bawah agar teks terbaca */}
      <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 52%, rgba(0,0,0,0.65) 100%)' }} />
      <Subtitles words={words} theme={theme} />
      <ProgressBar theme={theme} />
      <Audio src={staticFile(audio)} />
    </AbsoluteFill>
  )
}
