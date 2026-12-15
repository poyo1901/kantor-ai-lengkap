import React from 'react'
import { AbsoluteFill } from 'remotion'
import type { CardProps } from './types'
import { Background, Icon, bodyStyle, headingStyle } from './ui'
import { HEADING } from './fonts'

/** Kartu gambar untuk post Threads (1080×1350, rasio 4:5). */
export const ThreadsCard: React.FC<CardProps> = ({ label, title, points, footer, theme, channelName }) => (
  <AbsoluteFill>
    <Background theme={theme} />
    <AbsoluteFill style={{ padding: '96px 88px', display: 'flex', flexDirection: 'column' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
        <div style={{
          padding: '14px 32px', borderRadius: 999, background: theme.accent, color: theme.bg,
          fontFamily: HEADING, fontWeight: 800, fontSize: 34, letterSpacing: 2,
        }}>{label.toUpperCase()}</div>
      </div>
      <div style={{ ...headingStyle(84, theme), marginTop: 56 }}>{title}</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 28, marginTop: 64, flex: 1 }}>
        {points.slice(0, 3).map((p, i) => (
          <div key={i} style={{
            display: 'flex', alignItems: 'center', gap: 32, background: theme.card, borderRadius: 28, padding: '32px 36px',
          }}>
            <div style={{
              minWidth: 76, height: 76, borderRadius: 38, background: `${theme.accent}26`, border: `3px solid ${theme.accent}`,
              color: theme.accent, fontFamily: HEADING, fontWeight: 800, fontSize: 40,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>{i + 1}</div>
            <div style={{ ...bodyStyle(44, theme.text), lineHeight: 1.25 }}>{p}</div>
          </div>
        ))}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 40 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <Icon name="play" size={44} color={theme.accent} />
          <div style={{ ...bodyStyle(34, theme.muted) }}>{footer}</div>
        </div>
        <div style={{ ...bodyStyle(34, theme.accent) }}>{channelName}</div>
      </div>
    </AbsoluteFill>
  </AbsoluteFill>
)
