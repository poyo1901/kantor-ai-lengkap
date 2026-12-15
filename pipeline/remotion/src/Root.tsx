import React from 'react'
import { Composition, Still } from 'remotion'
import { Short } from './Short'
import { ThreadsCard } from './ThreadsCard'
import { Story } from './Story'
import { Cartoon, type CartoonProps } from './cartoon/Cartoon'
import { DEFAULT_THEME, type CardProps, type ShortProps, type StoryProps } from './types'

const FPS = 30

// Data contoh untuk Remotion Studio; saat produksi semua data datang dari props.json pipeline.
const sampleShort: ShortProps = {
  scenes: [
    { type: 'hook', kalimat: [1], text: 'Langit seharusnya UNGU', subtext: 'tapi kenapa biru?', icon: 'cloud-sun', emphasis: ['UNGU'] },
    { type: 'stat', kalimat: [2], value: '16×', label: 'biru dihamburkan lebih kuat' },
    { type: 'outro', kalimat: [3], text: 'Follow buat fakta unik!', icon: 'bell-ring' },
  ],
  words: [
    { text: 'Langit', start: 0.1, end: 0.5, sentence: 0 }, { text: 'seharusnya', start: 0.5, end: 1.1, sentence: 0 },
    { text: 'ungu.', start: 1.1, end: 1.6, sentence: 0 }, { text: 'Biru', start: 2.0, end: 2.4, sentence: 1 },
    { text: 'menang.', start: 2.4, end: 3.0, sentence: 1 }, { text: 'Follow!', start: 3.4, end: 4.0, sentence: 2 },
  ],
  sentences: [{ start: 0.1, end: 1.6 }, { start: 2.0, end: 3.0 }, { start: 3.4, end: 4.0 }],
  audio: 'narasi.wav',
  durationSec: 4.5,
  theme: DEFAULT_THEME,
  channelName: '@kantorai',
}

const sampleCard: CardProps = {
  label: 'Fakta hari ini',
  title: 'Kenapa langit biru, bukan ungu?',
  points: ['Udara menghamburkan cahaya biru', 'Matahari sedikit memancarkan ungu', 'Mata kita kurang peka ungu'],
  footer: 'Tonton versi videonya di YouTube Shorts',
  theme: DEFAULT_THEME,
  channelName: '@kantorai',
}

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Short"
      component={Short as unknown as React.FC<Record<string, unknown>>}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 5}
      defaultProps={sampleShort as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props as unknown as ShortProps).durationSec * FPS) })}
    />
    <Composition
      id="Story"
      component={Story as unknown as React.FC<Record<string, unknown>>}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 5}
      defaultProps={{ ...sampleShort, scenes: [{ kalimat: [1, 2, 3], image: 'adegan-1.jpg', motion: 'zoom-in' }] } as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props as unknown as StoryProps).durationSec * FPS) })}
    />
    <Composition
      id="Cartoon"
      component={Cartoon as unknown as React.FC<Record<string, unknown>>}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 5}
      defaultProps={{ ...sampleShort, episode: 'contoh-poon-lim', scenes: [{ id: 'a1', kalimat: [1, 2, 3] }] } as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props as unknown as CartoonProps).durationSec * FPS) })}
    />
    <Composition
      id="CartoonLebar"
      component={Cartoon as unknown as React.FC<Record<string, unknown>>}
      width={1920}
      height={1080}
      fps={FPS}
      durationInFrames={FPS * 5}
      defaultProps={{ ...sampleShort, episode: 'contoh-poon-lim', scenes: [{ id: 'a1', kalimat: [1, 2, 3] }] } as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props as unknown as CartoonProps).durationSec * FPS) })}
    />
    <Still
      id="ThreadsCard"
      component={ThreadsCard as unknown as React.FC<Record<string, unknown>>}
      width={1080}
      height={1350}
      defaultProps={sampleCard as unknown as Record<string, unknown>}
    />
  </>
)
