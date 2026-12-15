import React from 'react'
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion'
import type { Scene, Theme } from './types'
import { ContentArea, EmphText, Icon, bodyStyle, headingStyle, useEnter } from './ui'
import { HEADING } from './fonts'

type P = { scene: Scene; theme: Theme; dur: number }

function Pop({ children, delay = 0 }: { children: React.ReactNode; delay?: number }) {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const s = spring({ frame: frame - delay, fps, config: { damping: 12, stiffness: 160 } })
  return <div style={{ transform: `scale(${s})`, opacity: Math.min(1, s * 1.5) }}>{children}</div>
}

function IconBadge({ name, theme, fallback }: { name?: string; theme: Theme; fallback: string }) {
  return (
    <div style={{
      width: 200, height: 200, borderRadius: 56, background: `${theme.accent}22`, border: `4px solid ${theme.accent}66`,
      display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 56,
    }}>
      <Icon name={name} size={120} color={theme.accent} fallback={fallback} />
    </div>
  )
}

export function HookScene({ scene, theme }: P) {
  const enter = useEnter(0, 8) // cepat (≤ 0,3 dtk)
  const sub = useEnter(8, 8)
  return (
    <ContentArea>
      <Pop><IconBadge name={scene.icon} theme={theme} fallback="sparkles" /></Pop>
      <div style={{ ...headingStyle(112, theme), ...enter }}>
        <EmphText text={scene.text ?? ''} emphasis={scene.emphasis} theme={theme} />
      </div>
      {scene.subtext && <div style={{ ...bodyStyle(60, theme.muted), marginTop: 40, ...sub }}>{scene.subtext}</div>}
    </ContentArea>
  )
}

export function FactCard({ scene, theme }: P) {
  const enter = useEnter(0, 12)
  return (
    <ContentArea>
      <div style={{
        ...enter, width: '100%', background: theme.card, borderRadius: 32, padding: '64px 56px',
        display: 'flex', flexDirection: 'column', alignItems: 'flex-start', textAlign: 'left',
        borderLeft: `14px solid ${theme.accent}`, boxShadow: '0 30px 80px rgba(0,0,0,0.35)',
      }}>
        <Pop delay={4}><Icon name={scene.icon} size={130} color={theme.accent} fallback="lightbulb" /></Pop>
        <div style={{ ...headingStyle(84, theme), marginTop: 40 }}>
          <EmphText text={scene.text ?? ''} emphasis={scene.emphasis} theme={theme} />
        </div>
        {scene.subtext && <div style={{ ...bodyStyle(54, theme.muted), marginTop: 28 }}>{scene.subtext}</div>}
      </div>
    </ContentArea>
  )
}

/** Angka dengan hitungan naik; mendukung format Indonesia (titik ribuan, koma desimal). */
function CountUp({ value, progress }: { value: string; progress: number }) {
  const m = value.match(/^(\D*?)(\d[\d.,]*)(.*)$/)
  if (!m) return <>{value}</>
  const [, pre, num, post] = m
  const decimals = num.includes(',') ? num.split(',')[1].length : 0
  const target = parseFloat(num.replace(/\./g, '').replace(',', '.'))
  if (!isFinite(target)) return <>{value}</>
  const cur = target * progress
  const shown = progress >= 1 ? num : cur.toLocaleString('id-ID', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
  return <>{pre}{shown}{post}</>
}

export function StatScene({ scene, theme }: P) {
  const frame = useCurrentFrame()
  const p = interpolate(frame, [0, 24], [0, 1], { extrapolateRight: 'clamp' })
  const eased = 1 - Math.pow(1 - p, 3)
  const label = useEnter(10, 10)
  const value = scene.value ?? ''
  const size = value.length > 7 ? 170 : value.length > 4 ? 220 : 280
  return (
    <ContentArea>
      <Pop><div style={{ fontFamily: HEADING, fontWeight: 800, fontSize: size, color: theme.accent, lineHeight: 1, letterSpacing: -4 }}>
        <CountUp value={value} progress={eased} />
      </div></Pop>
      <div style={{ ...bodyStyle(64, theme.text), marginTop: 48, maxWidth: 820, ...label }}>{scene.label}</div>
    </ContentArea>
  )
}

export function ListScene({ scene, theme, dur }: P) {
  const items = (scene.items ?? []).slice(0, 3)
  const gap = Math.max(8, Math.floor((dur * 0.6) / Math.max(1, items.length)))
  const head = useEnter(0, 8)
  return (
    <ContentArea>
      {scene.text && <div style={{ ...headingStyle(72, theme), marginBottom: 48, ...head }}>{scene.text}</div>}
      <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 32 }}>
        {items.map((it, i) => <ListItem key={i} n={i + 1} text={it} theme={theme} delay={i * gap} />)}
      </div>
    </ContentArea>
  )
}

function ListItem({ n, text, theme, delay }: { n: number; text: string; theme: Theme; delay: number }) {
  const enter = useEnter(delay, 10)
  return (
    <div style={{
      ...enter, display: 'flex', alignItems: 'center', gap: 36, background: theme.card, borderRadius: 32,
      padding: '40px 44px', textAlign: 'left',
    }}>
      <div style={{
        minWidth: 96, height: 96, borderRadius: 48, background: theme.accent, color: theme.bg,
        fontFamily: HEADING, fontWeight: 800, fontSize: 56, display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}>{n}</div>
      <div style={{ ...headingStyle(62, theme) }}>{text}</div>
    </div>
  )
}

export function QuoteScene({ scene, theme }: P) {
  const enter = useEnter(0, 12)
  const by = useEnter(10, 10)
  return (
    <ContentArea>
      <div style={{ fontFamily: HEADING, fontSize: 260, color: theme.accent, lineHeight: 0.6, height: 140 }}>“</div>
      <div style={{ ...headingStyle(80, theme), fontStyle: 'italic', ...enter }}>
        <EmphText text={scene.text ?? ''} emphasis={scene.emphasis} theme={theme} />
      </div>
      {scene.subtext && <div style={{ ...bodyStyle(52, theme.accent), marginTop: 44, ...by }}>— {scene.subtext}</div>}
    </ContentArea>
  )
}

export function OutroScene({ scene, theme, channelName }: P & { channelName: string }) {
  const enter = useEnter(0, 10)
  const pill = useEnter(14, 10)
  return (
    <ContentArea>
      <Pop><IconBadge name={scene.icon} theme={theme} fallback="bell-ring" /></Pop>
      <div style={{ ...headingStyle(96, theme), ...enter }}>
        <EmphText text={scene.text ?? ''} emphasis={scene.emphasis} theme={theme} />
      </div>
      {scene.subtext && <div style={{ ...bodyStyle(56, theme.muted), marginTop: 32 }}>{scene.subtext}</div>}
      <div style={{
        marginTop: 64, padding: '20px 44px', borderRadius: 999, border: `4px solid ${theme.accent}`,
        ...bodyStyle(48, theme.accent), ...pill,
      }}>{channelName}</div>
    </ContentArea>
  )
}
