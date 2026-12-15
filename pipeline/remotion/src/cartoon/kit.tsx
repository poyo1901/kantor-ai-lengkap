/**
 * Alat bantu adegan kartun (dipakai semua episode): kamera & tokoh di atas rakit.
 * Episode baru boleh menambah helper sendiri di file episodenya.
 */
import React from 'react'
import { interpolate, useCurrentFrame } from 'remotion'
import { Hero, Raft, bob, tilt } from './parts'

export const RAFT_Y = 1060

/** Kamera: zoom/geser di sekitar titik fokus, dari a ke b sepanjang adegan. */
export function Camera({ dur, from, to, children, shake = 0 }: {
  dur: number; from: [number, number, number]; to: [number, number, number]; children: React.ReactNode; shake?: number
}) {
  const frame = useCurrentFrame()
  const p = interpolate(frame, [0, dur], [0, 1], { extrapolateRight: 'clamp' })
  const e = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2
  const [cx, cy, s] = from.map((v, i) => v + (to[i] - v) * e)
  const sx = shake ? Math.sin(frame * 2.1) * shake : 0
  const sy = shake ? Math.cos(frame * 2.7) * shake * 0.6 : 0
  return (
    <svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
      <g transform={`translate(${540 + sx} ${960 + sy}) scale(${s}) translate(${-cx} ${-cy})`}>{children}</g>
    </svg>
  )
}

/** Tokoh di atas rakit, ikut naik-turun ombak. */
export function OnRaft({ frame, x = 540, pose = 'sit' as const }: { frame: number; x?: number; pose?: Parameters<typeof Hero>[0]['pose'] }) {
  return (
    <g>
      <Raft x={x} y={RAFT_Y} frame={frame} />
      <g transform={`translate(0 ${bob(frame)}) rotate(${tilt(frame)} ${x} ${RAFT_Y})`}>
        <Hero x={x - 30} y={RAFT_Y + 2} pose={pose} frame={frame} />
      </g>
    </g>
  )
}

