import React from 'react'
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion'
import { icons, type LucideIcon } from 'lucide-react'
import type { Theme } from './types'
import { BODY, HEADING } from './fonts'

/** Zona aman Shorts (px pada kanvas 1080×1920): atas 120, bawah 380, kanan 140. */
export const SAFE = { top: 170, left: 90, right: 150, contentBottom: 1140, subTop: 1170, subBottom: 1500 }
export const CONTENT_W = 1080 - SAFE.left - SAFE.right

/** Ikon Lucide dari nama kebab-case (mis. "cloud-sun"); kosong/tidak dikenal → ikon cadangan. */
export function Icon({ name, size, color, fallback = 'sparkles' }: { name?: string; size: number; color: string; fallback?: string }) {
  const toPascal = (n: string) => n.split('-').map(p => p.charAt(0).toUpperCase() + p.slice(1)).join('')
  const lib = icons as Record<string, LucideIcon>
  const Cmp = (name && lib[toPascal(name)]) || lib[toPascal(fallback)]
  return Cmp ? <Cmp size={size} color={color} strokeWidth={2.2} /> : null
}

const clean = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')

/** Teks dengan kata `emphasis` berwarna aksen. */
export function EmphText({ text, emphasis = [], theme }: { text: string; emphasis?: string[]; theme: Theme }) {
  const keys = new Set(emphasis.flatMap(e => e.split(/\s+/)).map(clean))
  return (
    <>
      {text.split(/\s+/).map((w, i) => (
        <span key={i} style={{ color: keys.has(clean(w)) ? theme.accent : undefined }}>{w}{' '}</span>
      ))}
    </>
  )
}

/** Latar: gradasi lembut yang bergerak pelan + pola titik halus. */
export function Background({ theme }: { theme: Theme }) {
  const frame = useCurrentFrame()
  const a = Math.sin(frame / 90) * 120
  const b = Math.cos(frame / 120) * 140
  return (
    <AbsoluteFill style={{ backgroundColor: theme.bg, overflow: 'hidden' }}>
      <div style={{
        position: 'absolute', width: 1300, height: 1300, borderRadius: '50%', left: -500 + a, top: -300 + b,
        background: `radial-gradient(circle, ${theme.secondary}40 0%, transparent 65%)`,
      }} />
      <div style={{
        position: 'absolute', width: 1200, height: 1200, borderRadius: '50%', right: -520 - a, bottom: -200 - b,
        background: `radial-gradient(circle, ${theme.accent}26 0%, transparent 65%)`,
      }} />
      <AbsoluteFill style={{
        backgroundImage: `radial-gradient(${theme.text}14 2px, transparent 2px)`,
        backgroundSize: '48px 48px',
      }} />
    </AbsoluteFill>
  )
}

export function ProgressBar({ theme }: { theme: Theme }) {
  const frame = useCurrentFrame()
  const { durationInFrames } = useVideoConfig()
  return (
    <div style={{ position: 'absolute', top: 0, left: 0, height: 10, width: '100%', background: `${theme.text}1A` }}>
      <div style={{ height: '100%', width: `${(frame / durationInFrames) * 100}%`, background: theme.accent }} />
    </div>
  )
}

/** Animasi masuk standar: geser dari bawah + muncul. */
export function useEnter(delayFrames = 0, durationFrames = 10) {
  const frame = useCurrentFrame()
  const p = interpolate(frame - delayFrames, [0, durationFrames], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  const eased = 1 - Math.pow(1 - p, 3)
  return { opacity: eased, transform: `translateY(${(1 - eased) * 60}px) scale(${0.94 + eased * 0.06})` }
}

export const headingStyle = (size: number, theme: Theme): React.CSSProperties => ({
  fontFamily: HEADING, fontWeight: 800, fontSize: size, lineHeight: 1.12, color: theme.text, letterSpacing: -1,
})

export const bodyStyle = (size: number, color: string): React.CSSProperties => ({
  fontFamily: BODY, fontWeight: 600, fontSize: size, lineHeight: 1.3, color,
})

/** Area konten scene (di atas subtitle, di dalam zona aman). */
export function ContentArea({ children }: { children: React.ReactNode }) {
  return (
    <div style={{
      position: 'absolute', left: SAFE.left, top: SAFE.top, width: CONTENT_W, height: SAFE.contentBottom - SAFE.top,
      display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center',
    }}>
      {children}
    </div>
  )
}
