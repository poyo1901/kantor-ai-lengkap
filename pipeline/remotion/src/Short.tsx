import React from 'react'
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion'
import type { Scene, ShortProps, Theme, Word } from './types'
import { Background, ProgressBar, SAFE, CONTENT_W } from './ui'
import { FactCard, HookScene, ListScene, OutroScene, QuoteScene, StatScene } from './scenes'
import { HEADING } from './fonts'

const MAX_WORDS_PER_PAGE = 3

type Page = { words: Word[]; start: number; end: number }

/** Kelompokkan kata menjadi halaman subtitle pendek (≤ 3 kata, putus di tanda baca / ganti kalimat). */
function buildPages(words: Word[], tail: number): Page[] {
  const pages: Page[] = []
  let cur: Word[] = []
  words.forEach((w, i) => {
    cur.push(w)
    const next = words[i + 1]
    const breakHere = !next || cur.length >= MAX_WORDS_PER_PAGE || /[.,!?;:…]$/.test(w.text) || next.sentence !== w.sentence
    if (breakHere) { pages.push({ words: cur, start: cur[0].start, end: 0 }); cur = [] }
  })
  pages.forEach((p, i) => { p.end = pages[i + 1]?.start ?? tail })
  return pages
}

function Subtitles({ words, theme, durationSec }: { words: Word[]; theme: Theme; durationSec: number }) {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const t = frame / fps
  const pages = React.useMemo(() => buildPages(words, durationSec), [words, durationSec])
  const page = pages.find(p => t >= p.start && t < p.end)
  if (!page) return null
  return (
    <div style={{
      position: 'absolute', left: SAFE.left, width: CONTENT_W, top: SAFE.subTop, height: SAFE.subBottom - SAFE.subTop,
      display: 'flex', alignItems: 'center', justifyContent: 'center', flexWrap: 'wrap', textAlign: 'center',
    }}>
      {page.words.map((w, i) => {
        const active = t >= w.start && (t < w.end || i === page.words.length - 1 || t < page.words[i + 1].start)
        return (
          <span key={i} style={{
            fontFamily: HEADING, fontWeight: 800, fontSize: 86, margin: '0 14px', lineHeight: 1.15,
            color: active ? theme.accent : theme.text,
            transform: `scale(${active ? 1.08 : 1})`, display: 'inline-block',
            textShadow: '0 6px 18px rgba(0,0,0,0.75)', WebkitTextStroke: '3px rgba(0,0,0,0.55)', paintOrder: 'stroke fill',
          }}>{w.text}</span>
        )
      })}
    </div>
  )
}

function SceneView({ scene, theme, dur, channelName }: { scene: Scene; theme: Theme; dur: number; channelName: string }) {
  const p = { scene, theme, dur }
  switch (scene.type) {
    case 'hook': return <HookScene {...p} />
    case 'fact_card': return <FactCard {...p} />
    case 'stat': return <StatScene {...p} />
    case 'list': return <ListScene {...p} />
    case 'quote': return <QuoteScene {...p} />
    case 'outro': return <OutroScene {...p} channelName={channelName} />
    default: return <FactCard {...p} />
  }
}

export const Short: React.FC<ShortProps> = ({ scenes, words, sentences, audio, durationSec, theme, channelName }) => {
  const { fps, durationInFrames } = useVideoConfig()
  // Durasi scene = dari kalimat pertamanya sampai kalimat pertama scene berikutnya (timestamp suara Bayu)
  const starts = scenes.map((s, i) => (i === 0 ? 0 : Math.round((sentences[s.kalimat[0] - 1]?.start ?? 0) * fps)))
  return (
    <AbsoluteFill>
      <Background theme={theme} />
      {scenes.map((s, i) => {
        const from = starts[i]
        const to = i + 1 < scenes.length ? starts[i + 1] : durationInFrames
        if (to <= from) return null
        return (
          <Sequence key={i} from={from} durationInFrames={to - from}>
            <SceneView scene={s} theme={theme} dur={to - from} channelName={channelName} />
          </Sequence>
        )
      })}
      <Subtitles words={words} theme={theme} durationSec={durationSec} />
      <ProgressBar theme={theme} />
      <Audio src={staticFile(audio)} />
    </AbsoluteFill>
  )
}
