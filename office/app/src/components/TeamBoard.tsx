/**
 * TeamBoard — Kantor AI: papan status tim di atas panel chat.
 * Menampilkan setiap karyawan tetap, statusnya, dan tugas saat ini / hasil terakhir.
 */

import React from 'react'
import { Agent } from '../types'
import { STAFF, STATUS_LABEL, computeStaffStatuses, isQuietTask } from '../staff'

interface TeamBoardProps {
  agents: Agent[]
}

const TeamBoard: React.FC<TeamBoardProps> = ({ agents }) => {
  const byId = new Map(agents.map(a => [a.id, a]))
  const statuses = computeStaffStatuses(agents)
  const busyCount = STAFF.filter(s => {
    const a = byId.get(s.id)
    return a?.busy && !isQuietTask(a.currentTask)
  }).length

  return (
    <section className="team-board" aria-label="Status tim">
      <header className="team-board-header">
        <span className="team-board-title">TIM KANTOR</span>
        <span className="team-board-count">{busyCount}/{STAFF.length} bekerja</span>
      </header>
      <ul className="team-board-list">
        {STAFF.map(s => {
          const a = byId.get(s.id)
          const status = statuses.get(s.id) ?? 'istirahat'
          const detail = a?.busy ? a.currentTask : (a?.lastResult ? `selesai: ${a.lastResult}` : undefined)
          return (
            <li key={s.id} className={`team-row status-${status}`} title={detail ?? ''}>
              <span className="team-dot" aria-hidden="true" />
              <span className="team-who">
                <span className="team-name" style={{ color: s.color }}>{s.name}</span>
                <span className="team-role">{s.jabatan}</span>
              </span>
              <span className="team-detail">{detail ?? '—'}</span>
              <span className="team-status">{STATUS_LABEL[status]}</span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

export default TeamBoard
