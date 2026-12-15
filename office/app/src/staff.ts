/**
 * staff.ts — Kantor AI: tim karyawan tetap.
 *
 * Setiap karyawan selalu ada di kantor. Event dari Claude Code / pipeline diarahkan ke
 * karyawan yang sesuai — tidak ada karakter baru yang datang & pergi.
 *
 * Pipeline mengirim event ke POST /event dengan agentId = `staff-<key>`, contoh:
 *   { "type": "agent_working",   "agentId": "staff-penulis", "status": "Menulis naskah: Laut dalam" }
 *   { "type": "agent_completed", "agentId": "staff-penulis", "result": "Naskah 118 kata" }
 *
 * Status:
 *   BEKERJA   — sedang mengerjakan tugas (satu-satunya saat duduk di meja)
 *   SIAGA     — ada tahap SEBELUMNYA yang sedang berjalan; menunggu giliran (bergerak di sekitar kantor)
 *   ISTIRAHAT — tidak ada pekerjaan untuknya (tahapnya selesai / seluruh tim kosong); jalan-jalan bebas
 */

import { AGENT_CONFIGS } from './types'
import { ROLE_TO_CHAR } from './config'

export interface StaffDef {
  key: string
  id: string
  role: string
  name: string
  jabatan: string
  sprite: string
  color: string
  spotId: string
  /** Role subagent Claude Code yang ditangani karyawan ini */
  handles: string[]
}

export const MANAGER_ID = 'assistant-claude'

export const STAFF: StaffDef[] = [
  { key: 'manajer',   id: MANAGER_ID,        role: 'assistant',       name: 'Raka',  jabatan: 'Manajer',        sprite: 'employee-3',       color: '#cc785c', spotId: 'spot-2', handles: ['general-purpose', 'architect-reviewer'] },
  { key: 'riset',     id: 'staff-riset',     role: 'staff-riset',     name: 'Dimas', jabatan: 'Riset Konten',          sprite: 'explore-1',        color: '#4caf50', spotId: 'spot-3', handles: ['Explore'] },
  { key: 'penulis',   id: 'staff-penulis',   role: 'staff-penulis',   name: 'Sekar', jabatan: 'Penulis Naskah', sprite: 'dev-2',            color: '#ab47bc', spotId: 'spot-4', handles: ['prompt-engineer'] },
  { key: 'suara',     id: 'staff-suara',     role: 'staff-suara',     name: 'Bayu',  jabatan: 'Pengisi Suara',  sprite: 'dev-1',            color: '#ff6f00', spotId: 'spot-5', handles: ['ai-engineer'] },
  { key: 'editor',    id: 'staff-editor',    role: 'staff-editor',    name: 'Nadia', jabatan: 'Editor Video',   sprite: 'employee-2',       color: '#2ecc71', spotId: 'spot-6', handles: ['frontend-developer'] },
  { key: 'qa',        id: 'staff-qa',        role: 'staff-qa',        name: 'Laras', jabatan: 'Quality Control',             sprite: 'Frontend-dev-1',   color: '#3498db', spotId: 'spot-7', handles: ['code-reviewer', 'test-engineer'] },
  { key: 'publisher', id: 'staff-publisher', role: 'staff-publisher', name: 'Yoga',  jabatan: 'Publisher',      sprite: 'Claude-1',         color: '#607d8b', spotId: 'spot-8', handles: ['devops-engineer'] },
  { key: 'analis',    id: 'staff-analis',    role: 'staff-analis',    name: 'Tari',  jabatan: 'Analis Data',         sprite: 'security-audit-1', color: '#e91e63', spotId: 'spot-9', handles: ['performance-engineer'] },
]

export const STAFF_BY_ID = new Map(STAFF.map(s => [s.id, s]))

// Daftarkan sprite & warna/nama agar dipakai komponen bawaan (chat, avatar, karakter).
for (const s of STAFF) {
  ROLE_TO_CHAR[s.role] = s.sprite
  AGENT_CONFIGS[s.role] = { color: s.color, emoji: '', title: s.name }
}

/** Karyawan yang menangani role subagent tertentu; default ke Manajer. */
export function staffForRole(role: string | undefined): StaffDef {
  if (role) {
    const byRole = STAFF.find(s => s.role === role || s.handles.includes(role))
    if (byRole) return byRole
  }
  return STAFF_BY_ID.get(MANAGER_ID)!
}

/** Batas waktu sibuk sebelum otomatis selesai (mis. event selesai tidak terkirim). */
export const AUTO_IDLE_MS = 45_000          // aktivitas tool tanpa tugas eksplisit
export const EXPLICIT_IDLE_MS = 30 * 60_000 // tugas eksplisit dari pipeline/subagent

/** Status yang tidak perlu diumumkan di chat (mis. Raka sedang membalas chat). */
export function isQuietTask(text: string | undefined): boolean {
  return !!text && /^(Membalas chat|Gagal membalas chat)/i.test(text)
}

// ---------------------------------------------------------------------------
// Status berdasarkan alur produksi
// ---------------------------------------------------------------------------

/** Urutan alur produksi: hasil karyawan sebelumnya dipakai karyawan berikutnya. */
export const PIPELINE_ORDER = ['staff-riset', 'staff-penulis', 'staff-suara', 'staff-editor', 'staff-qa', 'staff-publisher']

export function upstreamOf(id: string): string | null {
  const i = PIPELINE_ORDER.indexOf(id)
  return i > 0 ? PIPELINE_ORDER[i - 1] : null
}

export interface LiveAgent {
  id: string
  name: string
  busy?: boolean
  currentTask?: string
  state: string
  position: { x: number; y: number }
  deskPosition: { x: number; y: number }
}

export type StaffStatus = 'bekerja' | 'menuju-meja' | 'siaga' | 'istirahat'

export const STATUS_LABEL: Record<StaffStatus, string> = {
  'bekerja': 'BEKERJA',
  'menuju-meja': 'KE MEJA',
  'siaga': 'SIAGA',
  'istirahat': 'ISTIRAHAT',
}

/** Pekerjaan nyata yang sedang berjalan (tugas "membalas chat" tidak dihitung). */
function realWork(a: LiveAgent): boolean {
  return !!a.busy && !isQuietTask(a.currentTask)
}

/** Hitung status setiap karyawan dari kondisi seluruh tim. */
export function computeStaffStatuses(all: LiveAgent[]): Map<string, StaffStatus> {
  const staff = all.filter(a => STAFF_BY_ID.has(a.id))
  const activeStages = staff.filter(realWork).map(a => PIPELINE_ORDER.indexOf(a.id)).filter(i => i >= 0)
  const anyWork = staff.some(realWork)
  const result = new Map<string, StaffStatus>()
  for (const a of staff) {
    if (a.busy) {
      result.set(a.id, a.state === 'working' || a.state === 'idle' ? 'bekerja' : 'menuju-meja')
      continue
    }
    if (a.id === MANAGER_ID) {
      result.set(a.id, anyWork ? 'siaga' : 'istirahat')
      continue
    }
    const idx = PIPELINE_ORDER.indexOf(a.id)
    const waiting = idx >= 0 && activeStages.some(i => i < idx)
    result.set(a.id, waiting ? 'siaga' : 'istirahat')
  }
  return result
}

// ---------------------------------------------------------------------------
// Kehidupan kantor (murni animasi di browser — tidak memanggil Claude, tidak memakai kuota)
// ---------------------------------------------------------------------------

function pick<T>(xs: T[]): T { return xs[Math.floor(Math.random() * xs.length)] }
function lower(s: string): string { return s.charAt(0).toLowerCase() + s.slice(1) }

/** Kalimat update untuk karyawan yang sedang bekerja. */
export function busyLine(a: LiveAgent, all: LiveAgent[]): string | null {
  const task = a.currentTask
  if (!task || isQuietTask(task)) return null
  if (a.id === MANAGER_ID) return pick([`koordinasi tim: ${lower(task)}`, `mantau progres tim — ${lower(task)}`])
  return pick([
    `masih ${lower(task)}…`,
    `${task} — progres aman, sebentar lagi`,
    `fokus dulu ya, lagi ${lower(task)}`,
  ])
}

/** Kalimat untuk karyawan SIAGA (menunggu tahap sebelumnya). */
export function waitingLine(a: LiveAgent, all: LiveAgent[]): string {
  const working = all.filter(x => realWork(x) && x.id !== a.id)
  if (a.id === MANAGER_ID) {
    const names = working.map(x => x.name).join(', ')
    return pick([`mantau progres ${names}`, `${names} lagi jalan, saya pantau dulu`])
  }
  const upId = upstreamOf(a.id)
  const up = upId ? all.find(x => x.id === upId) : undefined
  if (up && realWork(up)) return pick([`standby, nunggu hasil ${up.name}`, `${up.name}, kabari ya kalau sudah selesai`])
  const first = working.find(x => PIPELINE_ORDER.indexOf(x.id) >= 0)
  return first ? `standby, nunggu giliran — ${first.name} masih jalan` : 'standby, nunggu giliran'
}

const REST_LINES: Record<string, string[]> = {
  'assistant-claude': ['tim lagi santai, nunggu arahan {{SAPAAN}}', 'belum ada tugas, saya keliling dulu'],
  'staff-riset':      ['ngintip tren Shorts hari ini 👀', 'otak lagi diistirahatkan dulu'],
  'staff-penulis':    ['nyari inspirasi kata pembuka ✍️', 'jalan-jalan biar ide ngalir'],
  'staff-suara':      ['tes mic… satu, dua 🎙️', 'pemanasan suara dulu'],
  'staff-editor':     ['stretching dulu sebelum render panjang', 'mata istirahat dulu dari layar 🎬'],
  'staff-qa':         ['checklist QA sudah siap di clipboard 📋', 'santai dulu, belum ada yang dicek'],
  'staff-publisher':  ['jadwal tayang masih kosong 📅', 'belum ada video buat diupload'],
  'staff-analis':     ['nunggu data pertama masuk 📊', 'grafik masih kosong, sabar ya'],
}
const GENERIC_REST = ['ada yang mau kopi? ☕', 'jalan-jalan dulu ah', 'kantor sepi, enaknya ngopi']

/** Kalimat untuk karyawan ISTIRAHAT. */
export function restLine(a: LiveAgent, finishedTask?: string): string {
  if (finishedTask && Math.random() < 0.4) return `bagianku beres (${lower(finishedTask)}), istirahat dulu`
  return pick([...(REST_LINES[a.id] ?? []), ...GENERIC_REST])
}

export const CHAT_REPLIES = ['haha iya 😄', 'setuju!', 'nanti kita bahas lagi', 'oke siap', 'boleh juga tuh 👍']

/** Jeda (ms) sebelum karyawan yang tidak bekerja meninggalkan meja — sedikit acak per orang. */
export function leaveDeskDelay(id: string): number {
  let h = 0
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 997
  return 1500 + (h % 7) * 500
}

/** Lama berhenti di satu titik sebelum pindah lagi. */
export function dwellMs(status: StaffStatus): number {
  return status === 'siaga' ? 3000 + Math.random() * 4000 : 4000 + Math.random() * 7000
}

export type RoamKind = 'coffee' | 'water' | 'printer' | 'filing' | 'visit' | 'wander'

export interface RoamActivity {
  kind: RoamKind
  target: { x: number; y: number }
  icon: string
  message: string
  partnerId?: string
}

function jitter(p: { x: number; y: number }, amount = 1.4) {
  return { x: p.x + (Math.random() - 0.5) * amount * 2, y: p.y + (Math.random() - 0.5) * amount }
}

/**
 * Pilih tujuan berikutnya untuk karyawan yang tidak bekerja.
 * SIAGA: tetap dekat area kerja (printer, arsip, minum, lihat progres rekan yang bekerja).
 * ISTIRAHAT: bebas (kopi, minum, ngobrol, keliling kantor).
 */
export function pickRoamActivity(
  a: LiveAgent,
  status: StaffStatus,
  all: LiveAgent[],
  spots: { type: string; x: number; y: number }[],
  waypoints: { x: number; y: number }[],
): RoamActivity | null {
  const at = (type: string) => spots.filter(s => s.type === type)
  const opts: RoamActivity[] = []
  const add = (act: RoamActivity, weight = 1) => { for (let i = 0; i < weight; i++) opts.push(act) }

  const water = at('water')
  if (water.length) add({ kind: 'water', target: jitter(pick(water)), icon: '💧', message: pick(['ambil minum', 'isi botol air']) })
  const printer = at('printer')[0]
  if (printer) add({ kind: 'printer', target: jitter(printer), icon: '🖨️', message: pick(['ambil print-an', 'cek printer']) })
  const filing = at('filing')[0]
  if (filing) add({ kind: 'filing', target: jitter(filing), icon: '🗂️', message: pick(['cari arsip lama', 'rapikan berkas']) })
  if (waypoints.length) {
    add({ kind: 'wander', target: jitter(pick(waypoints), 1), icon: '🚶', message: pick(['keliling kantor', 'jalan-jalan sebentar', 'lihat-lihat ke jendela']) }, 3)
  }

  const working = all.filter(x => x.id !== a.id && STAFF_BY_ID.has(x.id) && realWork(x))
  const others = all.filter(x => x.id !== a.id && STAFF_BY_ID.has(x.id) && !x.busy)

  if (status === 'siaga') {
    if (working.length) {
      const w = pick(working)
      add({ kind: 'visit', partnerId: w.id, icon: '👀', target: jitter({ x: w.deskPosition.x + 2.5, y: w.deskPosition.y + 1.2 }, 0.6), message: `lihat progres ${w.name}` }, 2)
    }
  } else {
    const coffee = at('coffee')
    if (coffee.length) add({ kind: 'coffee', target: jitter(pick(coffee)), icon: '☕', message: pick(['ngopi sebentar', 'bikin kopi dulu', 'isi ulang kopi']) }, 2)
    if (others.length) {
      const m = pick(others)
      add({ kind: 'visit', partnerId: m.id, icon: '💬', target: jitter({ x: m.position.x + 2, y: m.position.y + 0.8 }, 0.6), message: pick([`ngobrol sama ${m.name}`, `nyamperin ${m.name}`]) })
    }
  }
  return opts.length ? pick(opts) : null
}
