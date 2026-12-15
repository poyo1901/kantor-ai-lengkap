import React from 'react'

/* Bagian atas halaman Alur Kerja (rancangan disetujui Bos 2026-11-21):
   status + sakelar daya global · kartu "Perlu tindakan Bos" · linimasa "Hari ini" (garis kursor jam)
   · widget sticky kanan-bawah: Jadwal hari ini & Kesehatan. Warna proses konsisten: hijau selesai, kuning
   diproses/tertahan, merah gagal, abu belum. Data: GET /kantor-api/alur (diperbarui tiap 5 detik). */

export interface PaLangkah { simpul: string; tahap: string; aksi: string; mulai: string | null; selesai: string | null }
export interface PaKanal {
  slot: string; id: string; nama: string; jenis: 'induk' | 'turunan'; bahasa: string; format: 'panjang' | 'short' | null; tayang: string | null
  slug: string; topik: string | null; judul: string | null; status: string; langkah: PaLangkah[]
  sekarang: { siapa: string; tahap: string; keterangan: string; sejak: string; tunggu_claude?: boolean; lanjut?: string | null; terhenti?: boolean } | null
  gagal: { waktu: string; coba: number; galat: string } | null; persetujuan: { keputusan: string | null; keputusan_waktu: string | null; lewat: string | null }
  youtube: { id: string; url: string; publish_at: string } | null; mode_aman?: boolean
}
export interface PaAlur {
  sekarang: string; tanggal: string; persetujuan: 'manual' | 'otomatis'; jadwal_aktif: boolean; kanal: PaKanal[]; rata_menit: Record<string, number>
  sehat: { claude: { panggilan_5jam: number | null; habis: boolean; reset: string | null }; gemini_cadangan: boolean; youtube: { upload: number; unit: number; batas: number } | null
    layanan: { aktif: number; total: number }; peringatan: [string, string][] }
}
/** perkiraan jam produksi per channel dari diagram (menit sejak 00.00) */
export interface PaLajur { id: string; mulai: number; akhir: number }

type Sb = 'ok' | 'jalan' | 'tunggu' | 'gagal' | 'antre' | 'jeda'
const WARNA_KANAL: Record<string, string> = { asal: '#f59e0b', happy: '#38bdf8', konon: '#a78bfa', old: '#34d399' }
const HIJAU = '#3ddc84', KUNING = '#f2c14e', MERAH = '#ff6b6b', ABU = '#8a8a92'
const TEKS = { hijau: '#2fbf71', kuning: '#d9a521', merah: '#ef5350', abu: 'var(--ak-muted)' }
const TAHAP: Record<string, string> = { riset: 'Riset', naskah: 'Naskah', adaptasi: 'Adaptasi', suara: 'Suara', animasi: 'Film', qc: 'QC', paket: 'Kemasan' }
const A0 = 270, A1 = 1440
const X = (m: number) => `${(Math.max(0, Math.min(1, (m - A0) / (A1 - A0))) * 100).toFixed(2)}%`
const J = (m: number) => { const t = ((Math.round(m) % 1440) + 1440) % 1440; return `${String(Math.floor(t / 60)).padStart(2, '0')}.${String(t % 60).padStart(2, '0')}` }
const jamMenit = (s?: string | null) => { if (!s) return NaN; const [h, m] = s.split(/[:.]/).map(Number); return h * 60 + (m || 0) }

async function kirim(path: string, body: unknown = {}) {
  const r = await fetch(`/kantor-api${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Kantor': '1' }, body: JSON.stringify(body) })
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error((d as { error?: string }).error ?? `Gagal (${r.status})`)
  return d as { pesan?: string }
}

interface Baris {
  k: PaKanal; warna: string; m0: number; m1: number; tm: number; sb: Sb; pr: number; sebelum: string | null
  status: string; statusWarna: string; waktu: string; sudahTayang: boolean; dekat: boolean
}

function hitung(api: PaAlur, lajur: PaLajur[]) {
  const hari0 = new Date(`${api.tanggal}T00:00:00`).getTime()
  const mnt = (iso?: string | null) => (iso ? (new Date(iso.replace(' ', 'T')).getTime() - hari0) / 60000 : NaN)
  const kini = mnt(api.sekarang)
  const adaJalan = api.kanal.some(k => k.status === 'jalan')
  const baris: Baris[] = api.kanal.map((k, i) => {
    const lj = lajur.find(l => l.id === k.slot)
    const asli0 = k.langkah.length ? mnt(k.langkah[0].mulai) : NaN
    const selesaiAsli = k.langkah.map(l => mnt(l.selesai)).filter(isFinite)
    let m0 = isFinite(asli0) ? asli0 : lj?.mulai ?? 300
    let m1 = lj?.akhir ?? m0 + 60
    const ok = !!k.youtube || k.persetujuan.keputusan === 'setuju' || k.status === 'siap' || k.status === 'unggah' || k.status === 'selesai'
    const sb: Sb = ok ? 'ok' : k.status === 'menunggu_bos' ? 'tunggu' : k.status === 'jalan' ? (k.sekarang?.tunggu_claude ? 'tunggu' : 'jalan')
      : k.status === 'terhenti' || k.status === 'ditolak' ? 'gagal' : !api.jadwal_aktif && !adaJalan ? 'jeda' : 'antre'
    if (sb === 'ok' || sb === 'gagal' || (sb === 'tunggu' && k.status === 'menunggu_bos')) m1 = selesaiAsli.length ? Math.max(...selesaiAsli) : Math.max(m1, m0 + 1)
    if (sb === 'tunggu' && k.sekarang?.lanjut) m1 = Math.max(m1, mnt(k.sekarang.lanjut))
    if (sb === 'jalan') m1 = Math.max(m1, kini + 1)
    if (sb === 'gagal' && k.gagal?.waktu) m1 = Math.max(m1, mnt(k.gagal.waktu))
    if (!(m1 > m0)) m1 = m0 + 1
    const tm = jamMenit(k.tayang)
    const pr = sb === 'jalan' ? Math.max(1, Math.min(99, Math.round(((kini - m0) / (m1 - m0)) * 100))) : 0
    const sudahTayang = ok && !!k.youtube && isFinite(tm) && kini >= tm
    const dekat = !sudahTayang && sb !== 'jeda' && isFinite(tm) && tm >= kini && tm - kini <= 120
    const sebelum = i > 0 ? api.kanal[i - 1].nama : null
    const tahap = TAHAP[k.sekarang?.tahap ?? ''] ?? 'Produksi'
    const lanjut = k.sekarang?.lanjut ? J(mnt(k.sekarang.lanjut)) : null
    const status = sb === 'ok' ? (sudahTayang ? 'Sudah tayang' : `Terjadwal ${J(tm)}`) : sb === 'jalan' ? `${tahap} ${pr}%`
      : sb === 'tunggu' ? (k.status === 'menunggu_bos' ? 'Menunggu Bos' : 'Tertahan kuota') : sb === 'gagal' ? (k.status === 'ditolak' ? 'Ditolak Bos' : `Gagal di ${tahap.toLowerCase()}`)
        : sb === 'jeda' ? 'Dijeda' : 'Antre'
    const statusWarna = sb === 'ok' ? TEKS.hijau : sb === 'jalan' || sb === 'tunggu' ? TEKS.kuning : sb === 'gagal' ? TEKS.merah : TEKS.abu
    const waktu = sb === 'antre' ? `${sebelum ? `setelah ${sebelum} selesai · ` : ''}±${J(m0)}–${J(m1)}`
      : sb === 'jalan' ? `mulai ${J(m0)} · estimasi selesai ±${J(m1)}`
        : sb === 'tunggu' ? (k.status === 'menunggu_bos' ? `paket siap ${J(m1)} · menunggu keputusan` : `mulai ${J(m0)} · lanjut otomatis ${lanjut ?? '-'}`)
          : sb === 'gagal' ? `mulai ${J(m0)} · berhenti ${J(m1)}${k.gagal ? ` · percobaan ke-${k.gagal.coba}` : ''}`
            : sb === 'jeda' ? 'menunggu sistem dinyalakan' : `produksi ${J(m0)}–${J(m1)}${sudahTayang ? ' · sudah tayang' : ''}`
    return { k, warna: WARNA_KANAL[k.slot] ?? '#9aa0ad', m0, m1, tm, sb, pr, sebelum, status, statusWarna, waktu, sudahTayang, dekat }
  })
  return { kini, baris, adaJalan, mnt }
}

/** keadaan channel pada menit m → [teks, warna titik] (untuk garis kursor) */
function saatItu(b: Baris, m: number, kini: number): [string, string] {
  if (b.sb === 'jeda') return ['dijeda, belum ada produksi', '#6b6b73']
  if (m < b.m0) return [b.sebelum ? `belum mulai, menunggu ${b.sebelum} selesai` : 'belum mulai, produksi dimulai 05.00', '#6b6b73']
  if (m <= b.m1) {
    if (b.sb === 'ok') return [`sedang dibuat (selesai ${J(b.m1)})`, HIJAU]
    if (b.sb === 'jalan') return [m <= kini ? 'sedang diproses' : `masih diproses, selesai ±${J(b.m1)}`, KUNING]
    if (b.sb === 'tunggu') return [b.k.status === 'menunggu_bos' ? 'menunggu keputusan Bos' : `tertahan, lanjut otomatis ${J(b.m1)}`, KUNING]
    if (b.sb === 'gagal') return [`diproses, lalu berhenti ${J(b.m1)}`, MERAH]
    return [`sedang dibuat (perkiraan ±${J(b.m0)}–${J(b.m1)})`, ABU]
  }
  if (b.sb === 'gagal') return ['berhenti, menunggu perbaikan', MERAH]
  if (b.sb === 'tunggu' && b.k.status === 'menunggu_bos') return ['menunggu keputusan Bos', KUNING]
  if (!isFinite(b.tm)) return ['selesai', HIJAU]
  if (m < b.tm) return [`video sudah jadi, tinggal tunggu tayang ${J(b.tm)}`, b.sb === 'ok' ? HIJAU : ABU]
  return [b.tm <= kini && b.k.youtube ? `sudah tayang ${J(b.tm)}` : `tayang ${J(b.tm)} (terjadwal)`, HIJAU]
}

/* ───────── ikon kecil (SVG garis) ───────── */
const Ik = ({ n }: { n: 'peringatan' | 'mata' | 'jeda' | 'daya' }) => {
  const p = { width: 20, height: 20, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true }
  if (n === 'peringatan') return <svg {...p}><path d="M12 3 2.5 20h19z" /><path d="M12 10v4M12 17.5v.01" /></svg>
  if (n === 'mata') return <svg {...p}><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
  if (n === 'jeda') return <svg {...p}><rect x="6" y="5" width="4" height="14" rx="1" /><rect x="14" y="5" width="4" height="14" rx="1" /></svg>
  return <svg {...p}><path d="M12 3v8" /><path d="M6.3 7.3a8 8 0 1 0 11.4 0" /></svg>
}

interface Aksi { w: 'merah' | 'kuning' | 'abu'; ikon: 'peringatan' | 'mata' | 'jeda'; judul: string; ket: string; utama: string; kedua?: string; klik: () => void; klik2?: () => void }

export default function PanelAtas({ api, lajur, galat, muatUlang, gelap, setGelap, suara, gantiSuara }: {
  api: PaAlur | null; lajur: PaLajur[]; galat: string | null; muatUlang: () => void; gelap: boolean; setGelap: (f: (g: boolean) => boolean) => void; suara?: boolean; gantiSuara?: () => void
}) {
  const [konfirm, setKonfirm] = React.useState(false)
  const [sibuk, setSibuk] = React.useState(false)
  const [pesan, setPesan] = React.useState<{ ok: boolean; teks: string } | null>(null)
  const [kursor, setKursor] = React.useState<number | null>(null)
  const [hover, setHover] = React.useState(-1)
  const [buka, setBuka] = React.useState<'jadwal' | 'sehat' | null>(null)
  const kotakDaya = React.useRef<HTMLDivElement>(null)

  React.useEffect(() => {
    if (!konfirm && !buka) return
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') { setKonfirm(false); setBuka(null) } }
    const luar = (e: MouseEvent) => { if (konfirm && kotakDaya.current && !kotakDaya.current.contains(e.target as Node)) setKonfirm(false) }
    window.addEventListener('keydown', esc); window.addEventListener('mousedown', luar)
    return () => { window.removeEventListener('keydown', esc); window.removeEventListener('mousedown', luar) }
  }, [konfirm, buka])

  if (!api) return (
    <section className="pa-kepala"><div><p className="pa-alis">Alur kerja</p><h1 className="pa-status">{galat ? 'Data belum bisa dimuat' : 'Memuat keadaan kantor…'}</h1>
      {galat && <p className="pa-sub">{galat} · <button className="pa-tautan" onClick={muatUlang}>Muat ulang</button></p>}</div></section>
  )

  const { kini, baris, adaJalan, mnt } = hitung(api, lajur)
  const daya: 'on' | 'nanti' | 'off' = api.jadwal_aktif ? 'on' : adaJalan ? 'nanti' : 'off'
  const jalanan = baris.filter(b => b.k.status === 'jalan')

  const lakukan = async (fn: () => Promise<string>) => {
    setSibuk(true); setPesan(null); setKonfirm(false)
    try { setPesan({ ok: true, teks: await fn() }) } catch (e) { setPesan({ ok: false, teks: (e as Error).message }) }
    finally { setSibuk(false); window.setTimeout(muatUlang, 800) }
  }
  const nyalakan = () => lakukan(async () => (await kirim('/saklar/jalan')).pesan ?? 'Sistem dinyalakan')
  const matiNanti = () => lakukan(async () => { await kirim('/saklar/jeda'); return 'Sistem berhenti setelah video yang sedang dikerjakan selesai' })
  const matiSekarang = () => lakukan(async () => {
    await kirim('/saklar/jeda')
    for (const b of jalanan) await kirim('/kendali/hentikan', { kanal: b.k.id }).catch(() => null)
    return 'Sistem dimatikan. Produksi yang dihentikan bisa dilanjutkan dari tahap terakhir.'
  })
  const lanjutkan = (b: Baris) => () => lakukan(async () => (await kirim('/kendali/mulai', { kanal: b.k.id })).pesan ?? 'Produksi dilanjutkan')
  const ke = (hal: string) => () => { location.hash = `#/${hal}` }

  /* ── kalimat status ── */
  const gagal = baris.find(b => b.sb === 'gagal'), bos = baris.find(b => b.k.status === 'menunggu_bos')
  const kuota = baris.find(b => b.sb === 'tunggu' && b.k.status === 'jalan'), jalan = baris.find(b => b.sb === 'jalan')
  const antre = baris.find(b => b.sb === 'antre')
  let w: keyof typeof TEKS = 'hijau', status = '', sub = ''
  if (daya === 'off') { w = 'abu'; status = 'Sistem mati'; sub = 'Tidak ada video yang dibuat sampai sistem dinyalakan lagi' }
  else if (gagal) { w = 'merah'; status = `${gagal.k.nama} berhenti${gagal.k.gagal ? ` setelah ${gagal.k.gagal.coba} percobaan` : ''}`; sub = gagal.k.gagal?.galat || gagal.k.sekarang?.keterangan || 'Proses berhenti sebelum selesai' }
  else if (bos) { w = 'merah'; status = `Video ${bos.k.nama} menunggu keputusan Bos`; sub = 'Mode persetujuan: periksa dulu' }
  else if (kuota) { w = 'kuning'; status = 'Tertahan kuota Claude'; sub = `Lanjut otomatis ${kuota.k.sekarang?.lanjut ? J(mnt(kuota.k.sekarang.lanjut)) : 'setelah reset'} dari langkah yang sama · tidak perlu tindakan` }
  else if (jalan) {
    status = `${jalan.k.sekarang?.siapa ?? 'Tim'} sedang ${(jalan.k.sekarang?.keterangan || 'mengerjakan').replace(/^./, c => c.toLowerCase())} · ${jalan.k.nama}`
    const berikut = baris.find(b => b.sb === 'antre')
    sub = `Perkiraan selesai ±${J(jalan.m1)}${berikut ? ` · lalu ${berikut.k.nama} mulai ±${J(berikut.m0)}` : ''}`
  } else if (baris.length && baris.every(b => b.sb === 'ok')) { status = 'Semua video hari ini selesai'; sub = 'Produksi berikutnya besok 05.00' }
  else if (kini < 300) { w = 'abu'; status = 'Kantor istirahat'; sub = 'Produksi harian mulai 05.00' }
  else if (antre) { status = `Menunggu giliran ${antre.k.nama}`; sub = `Perkiraan mulai ±${J(antre.m0)}` }
  else { w = 'abu'; status = 'Tidak ada yang berjalan' }
  if (daya === 'nanti') sub = 'Sistem akan berhenti setelah video yang sedang dikerjakan selesai'
  const titik = { hijau: HIJAU, kuning: KUNING, merah: MERAH, abu: '#9aa0ad' }[w]

  /* ── kartu tindakan ── */
  const aksi: Aksi[] = []
  if (daya === 'off') aksi.push({ w: 'abu', ikon: 'jeda', judul: 'Sistem sedang mati', ket: 'Tidak ada video yang dibuat sampai Bos menyalakannya lagi.', utama: 'Nyalakan sistem', klik: nyalakan })
  baris.filter(b => b.k.status === 'menunggu_bos').forEach(b => aksi.push({ w: 'merah', ikon: 'mata', judul: `Video ${b.k.nama} menunggu keputusan Bos`, ket: 'Mode periksa dulu aktif. Pratinjau juga dikirim ke Discord.', utama: 'Tonton dan putuskan', klik: ke('persetujuan') }))
  baris.filter(b => b.sb === 'gagal').forEach(b => aksi.push({ w: 'merah', ikon: 'peringatan', judul: b.k.status === 'ditolak' ? `Video ${b.k.nama} ditolak` : `${b.k.nama} berhenti${b.k.gagal ? ` setelah ${b.k.gagal.coba} percobaan` : ''}`,
    ket: (b.k.gagal?.galat || b.k.sekarang?.keterangan || 'Proses berhenti sebelum selesai.') + ' Video lain tidak terpengaruh.', utama: 'Lanjutkan dari tahap terakhir', kedua: 'Lihat log', klik: lanjutkan(b), klik2: ke('operasional') }))
  api.sehat.peringatan.filter(([wp]) => wp === 'merah').forEach(([, t]) => aksi.push(t.includes('youtube.com/verify')
    ? { w: 'merah', ikon: 'peringatan', judul: 'Thumbnail tidak terpasang', ket: t, utama: 'Buka youtube.com/verify', klik: () => { window.open('https://www.youtube.com/verify', '_blank', 'noopener') } }
    : { w: 'merah', ikon: 'peringatan', judul: 'Perlu dicek', ket: t, utama: 'Buka kuota & kesehatan', klik: ke('kuota') }))

  /* ── jadwal hari ini (to-do) ── */
  type StJ = 'ok' | 'jalan' | 'tunggu' | 'gagal' | 'nanti' | 'batal'
  const item: { m: number; jam: string; judul: string; konten?: string; ket: string; st: StJ }[] = []
  const mati = daya === 'off'
  const mulaiHari = baris.some(b => b.k.langkah.length) || kini >= 300
  item.push({ m: 300, jam: '05.00', judul: 'Mulai produksi harian', ket: `Penjadwal · urutan ${baris.map(b => b.k.nama).join(' → ')}`, st: mulaiHari ? 'ok' : mati ? 'batal' : 'nanti' })
  baris.forEach(b => {
    const st: StJ = b.sb === 'ok' ? 'ok' : b.sb === 'jalan' ? 'jalan' : b.sb === 'tunggu' ? 'tunggu' : b.sb === 'gagal' ? 'gagal' : mati || b.sb === 'jeda' ? 'batal' : 'nanti'
    item.push({ m: b.m0, jam: (st === 'nanti' ? '±' : '') + J(b.m0), judul: `Produksi ${b.k.nama} · ${b.k.format === 'panjang' ? 'video panjang' : 'Short'}`,
      konten: b.k.judul || b.k.topik || (st === 'nanti' ? 'topik dipilih saat produksi dimulai' : undefined),
      ket: st === 'ok' ? `selesai ${J(b.m1)} · lolos QC, dijadwalkan` : st === 'jalan' ? `sedang dikerjakan · selesai ±${J(b.m1)}`
        : st === 'tunggu' ? (b.k.status === 'menunggu_bos' ? 'menunggu keputusan Bos' : `tertahan · lanjut otomatis ${J(b.m1)}`) : st === 'gagal' ? `berhenti ${J(b.m1)}`
          : st === 'batal' ? 'sistem mati' : `${b.sebelum ? `setelah ${b.sebelum} selesai · ` : ''}estimasi selesai ±${J(b.m1)}`, st })
  })
  const perTayang = new Map<number, Baris[]>()
  baris.forEach(b => { if (isFinite(b.tm)) perTayang.set(b.tm, [...(perTayang.get(b.tm) ?? []), b]) })
  perTayang.forEach((bs, m) => item.push({ m, jam: J(m), judul: `Tayang ${bs.map(b => b.k.nama).join(' & ')}`, konten: bs.length === 1 ? (bs[0].k.judul ?? undefined) : undefined,
    ket: 'YouTube · otomatis sesuai jadwal', st: bs.every(b => b.sudahTayang) ? 'ok' : 'nanti' }))
  const sinkron = [420, 540, 660, 780, 900, 1020, 1140, 1260, 1380].find(m => m > kini)
  if (sinkron) item.push({ m: sinkron, jam: J(sinkron), judul: 'Sinkron views & unggahan tertunda', ket: 'tiap 2 jam · berikutnya', st: 'nanti' })
  item.push({ m: 900, jam: '±15.00', judul: 'Kuota Gemini & YouTube direset', ket: 'Google', st: kini >= 900 ? 'ok' : 'nanti' })
  item.sort((a, b) => a.m - b.m)
  const IKJ: Record<StJ, [string, string]> = { ok: ['✓', HIJAU], jalan: ['●', KUNING], tunggu: ['‖', KUNING], gagal: ['!', MERAH], nanti: ['', '#5a5a63'], batal: ['–', '#6b6b73'] }
  const selesaiN = item.filter(d => d.st === 'ok').length
  const berikutnya = item.find(d => d.st === 'nanti')

  /* ── kesehatan ── */
  const s = api.sehat, yt = s.youtube
  const ytPersen = yt ? Math.min(100, Math.round((yt.unit / yt.batas) * 100)) : 0
  const render = api.kanal.some(k => k.sekarang?.tahap === 'animasi' && !k.sekarang.tunggu_claude && !k.sekarang.terhenti)
  const sehat: { st: 'ok' | 'tunggu' | 'gagal'; nama: string; nilai: string; persen?: number }[] = [
    { st: s.claude.habis ? 'tunggu' : 'ok', nama: 'Claude', nilai: s.claude.habis ? `batas tercapai · reset ${s.claude.reset ? J(mnt(s.claude.reset)) : '-'}` : `${s.claude.panggilan_5jam ?? 0} panggilan · 5 jam` },
    { st: s.gemini_cadangan ? 'tunggu' : 'ok', nama: 'Suara', nilai: s.gemini_cadangan ? 'Gemini akun cadangan dipakai' : 'Gemini akun 1' },
    { st: ytPersen >= 80 ? 'tunggu' : 'ok', nama: 'YouTube', nilai: yt ? `${yt.unit.toLocaleString('id-ID')}/${yt.batas.toLocaleString('id-ID')} unit` : '-', persen: ytPersen },
    { st: 'ok', nama: 'Render', nilai: render ? '1 berjalan' : 'kosong' },
    { st: s.layanan.aktif < s.layanan.total ? 'gagal' : 'ok', nama: 'Layanan', nilai: `${s.layanan.aktif}/${s.layanan.total} aktif`, persen: s.layanan.total ? Math.round((s.layanan.aktif / s.layanan.total) * 100) : 0 },
  ]
  const sehatBuruk = sehat.some(x => x.st === 'gagal') ? MERAH : sehat.some(x => x.st === 'tunggu') || s.peringatan.length ? KUNING : HIJAU

  /* ── linimasa ── */
  const adaKini = kini >= A0
  const gerak = (i: number) => (e: React.MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect(), f = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width))
    const m = Math.round((A0 + f * (A1 - A0)) / 5) * 5
    if (m !== kursor) setKursor(m)
    if (i !== hover) setHover(i)
  }
  const keluar = () => { setKursor(null); setHover(-1) }
  const hari = new Intl.DateTimeFormat('id-ID', { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date(`${api.tanggal}T12:00:00`))

  return (
    <>
      <section className="pa-kepala">
        <div className="pa-kiri">
          <p className="pa-alis"><i style={{ background: titik, boxShadow: `0 0 0 4px ${titik}33` }} />{hari} · <b>{J(kini)}</b> · data langsung</p>
          <h1 className="pa-status" style={{ color: w === 'abu' ? undefined : { hijau: '#2fbf71', kuning: '#d9a521', merah: '#ef5350' }[w] }}>{status}</h1>
          <p className="pa-sub">{sub}</p>
        </div>
        <div className="pa-kanan">
          <div className="pa-daya-bungkus" ref={kotakDaya}>
            <button className={`pa-daya pa-daya-${daya}`} role="switch" aria-checked={daya !== 'off'} disabled={sibuk}
              onClick={() => (daya === 'on' ? setKonfirm(k => !k) : nyalakan())}>
              <Ik n="daya" />
              <span className="pa-daya-teks"><b>{daya === 'off' ? 'Sistem mati' : 'Sistem aktif'}</b>
                <small>{sibuk ? 'memproses…' : daya === 'off' ? 'klik untuk menyalakan' : daya === 'nanti' ? 'berhenti setelah video ini · klik untuk batal' : 'produksi otomatis berjalan'}</small></span>
              <span className="pa-sakelar" aria-hidden="true"><i /></span>
            </button>
            {konfirm && (
              <div className="pa-konfirm" role="dialog" aria-label="Matikan sistem">
                <b>Matikan sistem?</b>
                <p>Jadwal produksi berhenti. Pilih kapan berhenti:</p>
                <button className="pa-pilih" onClick={matiNanti}><b>Setelah video ini selesai</b><small>{jalanan.length ? `${jalanan.map(b => b.k.nama).join(', ')} dibiarkan selesai` : 'tidak ada yang sedang berjalan'}</small></button>
                <button className="pa-pilih pa-pilih-merah" onClick={matiSekarang}><b>Hentikan sekarang</b><small>bisa dilanjutkan nanti dari tahap terakhir</small></button>
                <button className="pa-batal" onClick={() => setKonfirm(false)}>Batal</button>
              </div>
            )}
          </div>
          <div className="pa-kecil">
            {gantiSuara && <button onClick={gantiSuara} aria-pressed={suara} title="Suara loading saat agen bekerja & bunyi saat selesai">{suara ? 'Suara nyala' : 'Suara mati'}</button>}
            <button onClick={muatUlang}>Muat ulang</button>
            <button onClick={() => setGelap(g => !g)}>{gelap ? 'Terang' : 'Gelap'}</button>
          </div>
        </div>
      </section>
      {pesan && <p className={`pa-pesan${pesan.ok ? '' : ' pa-pesan-galat'}`} role="status">{pesan.teks}</p>}
      {galat && <p className="pa-pesan pa-pesan-galat" role="alert">Data terakhir belum diperbarui: {galat}</p>}

      {aksi.length > 0 && (
        <section className="pa-aksi" aria-label="Perlu tindakan Bos">
          <p className="pa-alis">Perlu tindakan Bos · {aksi.length}</p>
          {aksi.map((a, i) => (
            <div key={i} className={`pa-kartu pa-kartu-${a.w}`}>
              <span className="pa-kartu-ikon"><Ik n={a.ikon} /></span>
              <div className="pa-kartu-teks"><b>{a.judul}</b><span>{a.ket}</span></div>
              <div className="pa-kartu-tombol">
                {a.kedua && <button className="pa-t2" onClick={a.klik2}>{a.kedua}</button>}
                <button className="pa-t1" onClick={a.klik} disabled={sibuk}>{a.utama}</button>
              </div>
            </div>
          ))}
        </section>
      )}

      <section className="pa-hari ak-bingkai" aria-label="Produksi hari ini">
        <div className="pa-hari-kepala">
          <span className="ak-tag">Hari ini · {baris.length} video</span>
          <span className="pa-legenda">
            <span><i className="pa-l pa-l-ok" />selesai</span><span><i className="pa-l pa-l-jalan" />sedang diproses</span>
            <span><i className="pa-l pa-l-tunggu" /><i className="pa-l-jeda" />tertahan (lanjut sendiri)</span><span><i className="pa-l pa-l-gagal" />gagal</span>
            <span><i className="pa-l pa-l-antre" />belum (estimasi)</span><span><i className="pa-l-tayang" />jam tayang</span><span><i className="pa-l-kini" />sekarang</span>
          </span>
        </div>
        <div className="pa-grid pa-sumbu">
          <span className="pa-petunjuk">geser kursor di linimasa</span>
          <span className="pa-rel-sumbu">
            {[6, 9, 12, 15, 18, 21, 24].map(h => <em key={h} style={{ left: X(h * 60) }}>{String(h % 24).padStart(2, '0')}.00</em>)}
            {adaKini && <b className="pa-kini-label" style={{ left: X(kini) }}>{J(kini)}</b>}
            {kursor != null && <b className="pa-kursor-label" style={{ left: X(kursor) }}>{J(kursor)}</b>}
          </span>
          <span />
        </div>
        {baris.map((b, i) => (
          <div key={b.k.slot} className={`pa-grid pa-baris${hover === i ? ' pa-baris-on' : ''}`}>
            <span className="pa-nama"><i style={{ background: b.warna }} /><span><b>{b.k.nama}</b><small>{b.k.format === 'panjang' ? 'Panjang' : 'Short'} · {(b.k.bahasa || '').toUpperCase()} · tayang {isFinite(b.tm) ? J(b.tm) : '-'}</small></span></span>
            <div className="pa-rel" onMouseMove={gerak(i)} onMouseLeave={keluar}>
              {[6, 9, 12, 15, 18, 21, 24].map(h => <span key={h} className="pa-garis-jam" style={{ left: X(h * 60) }} />)}
              <span className={`pa-blok pa-blok-${b.sb}`} style={{ left: X(b.m0), width: `calc(${X(b.m1)} - ${X(b.m0)})` }} />
              {b.sb === 'tunggu' && <span className="pa-jeda-ikon" style={{ left: `calc(${X(b.m1)} + 5px)` }} />}
              {isFinite(b.tm) && <>
                <span className={`pa-tunggu${b.sb === 'ok' ? ' pa-tunggu-ok' : ''}`} style={{ left: X(b.m1), width: `calc(${X(b.tm)} - ${X(b.m1)})` }} />
                <span className={`pa-tayang${b.sudahTayang ? ' pa-tayang-sudah' : ''}${b.dekat ? ' pa-tayang-dekat' : ''}`} style={{ left: `calc(${X(b.tm)} - 6px)` }} />
              </>}
              {adaKini && <span className="pa-kini" style={{ left: X(kini) }} />}
              {kursor != null && <>
                <span className="pa-kursor" style={{ left: X(kursor) }} />
                <span className="pa-kursor-titik" style={{ left: X(kursor), background: saatItu(b, kursor, kini)[1] }} />
              </>}
              {kursor != null && hover === i && (
                <div className={`pa-tip ${i < 2 ? 'pa-tip-bawah' : 'pa-tip-atas'}`} style={{ left: `clamp(0px, calc(${X(kursor)} + 12px), calc(100% - 380px))` }}>
                  <em>Pukul {J(kursor)} · {kursor > kini ? 'perkiraan' : kursor === Math.round(kini / 5) * 5 ? 'sekarang' : 'sudah lewat'}</em>
                  {baris.map((x, j) => { const [t, c] = saatItu(x, kursor, kini); return (
                    <span key={x.k.slot} className={j === i ? 'pa-tip-ini' : ''}><i style={{ background: c, boxShadow: `inset 3px 0 0 ${x.warna}` }} /><b>{x.k.nama}</b>{t}{x.k.mode_aman ? ' · mode aman' : ''}</span>) })}
                </div>
              )}
            </div>
            <span className="pa-ket"><b style={{ color: b.statusWarna }}>{b.status}{b.k.mode_aman && <em className="pa-aman" title="Film gagal 2× dengan kamera berjalan, dibuat ulang dengan cara sederhana (gaya kamera versi lama). Video tetap jadi.">mode aman</em>}</b><small>{b.waktu}</small></span>
          </div>
        ))}
        <p className="pa-catatan">Channel diproduksi berurutan ({baris.map(b => b.k.nama).join(' → ')}). Waktu bertanda ± adalah estimasi dan diperbarui otomatis.</p>
      </section>

      <div className="pa-widget">
        {buka === 'jadwal' && (
          <div className="pa-panel pa-gulir" role="dialog" aria-label="Jadwal hari ini">
            <div className="pa-panel-kepala"><b>Jadwal hari ini</b><small>{selesaiN}/{item.length} selesai</small></div>
            <div className="pa-progres"><i style={{ width: `${Math.round((selesaiN / item.length) * 100)}%` }} /></div>
            <small className="pa-ringkas">{berikutnya ? `Berikutnya ${berikutnya.jam} · ${berikutnya.judul}` : 'Semua agenda hari ini selesai'}</small>
            <ol className="pa-todo">
              {item.map((d, i) => { const [ik, c] = IKJ[d.st]; const aktif = d.st === 'jalan' || d.st === 'tunggu' || d.st === 'gagal'
                return (
                  <li key={i} className={`${aktif ? 'pa-todo-aktif ' : ''}${d.st === 'ok' || d.st === 'batal' ? 'pa-todo-lewat' : ''}`} style={{ ['--c' as string]: c }}>
                    <time>{d.jam}</time>
                    <span className={`pa-todo-ikon${d.st === 'nanti' ? ' pa-todo-nanti' : ''}`}>{ik}</span>
                    <span><b>{d.judul}</b>{d.konten && <em>“{d.konten}”</em>}<small>{d.ket}</small></span>
                  </li>) })}
            </ol>
          </div>
        )}
        {buka === 'sehat' && (
          <div className="pa-panel pa-gulir" role="dialog" aria-label="Kesehatan sistem">
            <div className="pa-panel-kepala"><b>Kesehatan</b></div>
            {sehat.map(x => (
              <div key={x.nama} className="pa-sehat-baris">
                <i style={{ background: x.st === 'ok' ? HIJAU : x.st === 'tunggu' ? KUNING : MERAH }} /><b>{x.nama}</b>
                <span>{x.nilai}{x.persen != null && <u><s style={{ width: `${x.persen}%`, background: x.st === 'ok' ? HIJAU : KUNING }} /></u>}</span>
              </div>
            ))}
            {s.peringatan.length > 0 && <ul className="pa-peringatan">{s.peringatan.map(([wp, t], i) => <li key={i} style={{ ['--c' as string]: wp === 'merah' ? MERAH : KUNING }}>{t}</li>)}</ul>}
            <button className="pa-tautan" onClick={ke('kuota')}>Buka Kuota & kesehatan</button>
          </div>
        )}
        <div className="pa-pil-baris">
          <button className={`pa-pil${buka === 'jadwal' ? ' pa-pil-on' : ''}`} aria-expanded={buka === 'jadwal'} onClick={() => setBuka(b => (b === 'jadwal' ? null : 'jadwal'))}>
            <i style={{ background: baris.some(b => b.sb === 'gagal') ? MERAH : baris.some(b => b.sb === 'jalan' || b.sb === 'tunggu') ? KUNING : HIJAU }} />Jadwal hari ini · {selesaiN}/{item.length}<span aria-hidden="true">{buka === 'jadwal' ? '▾' : '▴'}</span>
          </button>
          <button className={`pa-pil${buka === 'sehat' ? ' pa-pil-on' : ''}`} aria-expanded={buka === 'sehat'} onClick={() => setBuka(b => (b === 'sehat' ? null : 'sehat'))}>
            <i style={{ background: sehatBuruk }} />Kesehatan<span aria-hidden="true">{buka === 'sehat' ? '▾' : '▴'}</span>
          </button>
        </div>
      </div>
      <style>{CSS_PA}</style>
    </>
  )
}

const CSS_PA = `
.pa-kepala{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:16px 24px;margin-bottom:14px}
.pa-kiri{min-width:0;flex:1 1 420px}
.pa-alis{display:flex;align-items:center;gap:8px;margin:0 0 6px;font:500 11px var(--ak-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ak-faint)}
.pa-alis i{width:9px;height:9px;border-radius:50%;flex:none}.pa-alis b{color:var(--ak-ink);font-weight:500}
.pa-status{margin:0;font:650 clamp(20px,2.2vw,26px)/1.2 var(--ak-display);letter-spacing:-.02em;color:var(--ak-ink)}
.pa-sub{margin:6px 0 0;font-size:13.5px;color:var(--ak-muted)}
.pa-tautan{border:0;background:none;padding:0;color:#4f8fe0;font:inherit;font-size:12.5px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.pa-kanan{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.pa-daya-bungkus{position:relative}
.pa-daya{display:inline-flex;align-items:center;gap:12px;min-height:52px;padding:0 14px 0 16px;border-radius:14px;cursor:pointer;text-align:left;border:1px solid;transition:background-color .2s,border-color .2s}
.pa-daya-on{background:#0f2a1c;border-color:#1f6b43;color:#d6f5e3}
.pa-daya-nanti{background:#2a2210;border-color:#7a5a12;color:#fbefcf}
.pa-daya-off{background:var(--ak-card);border-color:var(--ak-line-strong);color:var(--ak-soft)}
.pa-daya:disabled{opacity:.7;cursor:progress}
.pa-daya-teks{display:flex;flex-direction:column;gap:1px}.pa-daya-teks b{font-size:14px}.pa-daya-teks small{font-size:11.5px;opacity:.8}
.pa-sakelar{position:relative;width:44px;height:24px;border-radius:12px;flex:none;margin-left:4px;background:#3a3b44;transition:background-color .2s}
.pa-sakelar i{position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;background:#fff;transition:left .2s}
.pa-daya-on .pa-sakelar{background:#3ddc84}.pa-daya-nanti .pa-sakelar{background:#f2c14e}
.pa-daya-on .pa-sakelar i,.pa-daya-nanti .pa-sakelar i{left:23px}
.pa-konfirm{position:absolute;z-index:40;top:calc(100% + 8px);right:0;width:300px;padding:14px;border-radius:12px;background:var(--ak-raise);border:1px solid var(--ak-line-strong);box-shadow:var(--ak-shadow);display:flex;flex-direction:column;gap:8px}
.pa-konfirm>b{font-size:14px}.pa-konfirm p{margin:0;font-size:12.5px;color:var(--ak-muted)}
.pa-pilih{display:flex;flex-direction:column;gap:2px;text-align:left;padding:9px 12px;border-radius:10px;border:1px solid var(--ak-line-strong);background:var(--ak-card);color:var(--ak-ink);cursor:pointer}
.pa-pilih small{color:var(--ak-muted);font-size:11.5px}.pa-pilih:hover{border-color:#f2c14e}
.pa-pilih-merah b{color:#ef5350}.pa-pilih-merah:hover{border-color:#ef5350}
.pa-batal{align-self:flex-end;border:0;background:none;color:var(--ak-muted);cursor:pointer;font-size:12.5px;padding:4px 6px}
.pa-kecil{display:inline-flex;border:1px solid var(--ak-line);background:var(--ak-paper)}
.pa-kecil button{border:0;background:none;color:var(--ak-soft);padding:8px 12px;font-size:12.5px;cursor:pointer}
.pa-kecil button+button{border-left:1px solid var(--ak-line)}.pa-kecil button:hover{background:var(--ak-card)}
.pa-pesan{margin:-4px 0 12px;font-size:12.5px;color:#2fbf71}.pa-pesan-galat{color:#ef5350}

.pa-aksi{display:flex;flex-direction:column;gap:8px;margin-bottom:14px}
.pa-kartu{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:14px;padding:12px 14px;border-radius:12px;border:1px solid}
.pa-kartu-merah{background:color-mix(in srgb,#ef5350 9%,var(--ak-paper));border-color:color-mix(in srgb,#ef5350 45%,transparent);--a:#ff7a7a}
.pa-kartu-kuning{background:color-mix(in srgb,#f2c14e 9%,var(--ak-paper));border-color:color-mix(in srgb,#f2c14e 45%,transparent);--a:#e0aa2a}
.pa-kartu-abu{background:var(--ak-paper);border-color:var(--ak-line-strong);--a:var(--ak-soft)}
.pa-kartu-ikon{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:10px;color:var(--a);background:color-mix(in srgb,var(--a) 16%,transparent)}
.pa-kartu-teks{display:flex;flex-direction:column;gap:2px;min-width:0}.pa-kartu-teks b{font-size:14px}.pa-kartu-teks span{font-size:12.5px;color:var(--ak-muted)}
.pa-kartu-tombol{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.pa-t1,.pa-t2{min-height:36px;padding:0 14px;border-radius:9px;font-size:12.5px;font-weight:700;cursor:pointer}
.pa-t1{border:0;background:var(--a);color:#1a1012}.pa-t2{border:1px solid var(--ak-line-strong);background:transparent;color:var(--ak-ink)}
@media (max-width:720px){.pa-kartu{grid-template-columns:auto minmax(0,1fr)}.pa-kartu-tombol{grid-column:1/-1;justify-content:flex-start}}

.pa-hari{padding:14px 16px 6px;margin-bottom:16px}
.pa-hari-kepala{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:6px}
.pa-legenda{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:var(--ak-muted)}
.pa-legenda>span{display:inline-flex;align-items:center;gap:6px}
.pa-l{display:inline-block;width:18px;height:8px;border-radius:3px;box-sizing:border-box}
.pa-l-ok{background:#3ddc84}.pa-l-gagal{background:#ff6b6b}.pa-l-antre{border:1.5px dashed #6b6b73}
.pa-l-jalan,.pa-blok-jalan{background:repeating-linear-gradient(135deg,#f2c14e 0 4px,#3d2f0e 4px 8px);background-size:16px 16px;animation:pa-garis .8s linear infinite}
.pa-l-tunggu{background:#3d2f0e;border:1.5px solid #f2c14e}
.pa-l-jeda{display:inline-block;width:6px;height:8px;margin-left:-3px;box-sizing:border-box;border-left:2px solid #f2c14e;border-right:2px solid #f2c14e}
.pa-l-tayang{display:inline-block;width:9px;height:9px;transform:rotate(45deg);border:2px solid var(--ak-soft);box-sizing:border-box}
.pa-l-kini{display:inline-block;width:2px;height:12px;background:var(--ak-ink)}
@keyframes pa-garis{to{background-position:16px 0}}
.pa-grid{display:grid;grid-template-columns:minmax(140px,200px) minmax(0,1fr) minmax(190px,290px);gap:16px;align-items:center;padding:0 6px}
.pa-sumbu{padding-top:4px;padding-bottom:2px}
.pa-petunjuk{font-size:11.5px;color:var(--ak-faint)}
.pa-rel-sumbu{position:relative;height:18px}
.pa-rel-sumbu em{position:absolute;top:1px;transform:translateX(-50%);font:10.5px var(--ak-mono);font-style:normal;color:var(--ak-faint)}
.pa-kini-label,.pa-kursor-label{position:absolute;top:0;transform:translateX(-50%);padding:0 6px;font:500 11px var(--ak-mono)}
.pa-kini-label{background:var(--ak-ink);color:var(--ak-paper);animation:pa-kedip 2s ease-in-out infinite}
.pa-kursor-label{z-index:3;background:#12253f;border:1px solid #8ec5ff;color:#d6e8ff}
@keyframes pa-kedip{0%,100%{opacity:1}50%{opacity:.65}}
.pa-baris{border-top:1px solid var(--ak-line);padding-top:5px;padding-bottom:5px;transition:background-color .15s}
.pa-baris-on{background:var(--ak-card)}
.pa-nama{display:flex;align-items:center;gap:10px;min-width:0}
.pa-nama>i{width:3px;height:26px;flex:none}
.pa-nama>span{display:flex;flex-direction:column;gap:1px;min-width:0}
.pa-nama b{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pa-nama small{font:11px var(--ak-mono);color:var(--ak-muted);white-space:nowrap}
.pa-rel{position:relative;height:22px;min-width:0;cursor:crosshair}
.pa-garis-jam{position:absolute;top:0;bottom:0;width:1px;background:var(--ak-line)}
.pa-blok{position:absolute;top:6px;height:10px;min-width:4px;border-radius:4px;box-sizing:border-box;animation:pa-muncul .6s cubic-bezier(.2,.8,.2,1) both}
@keyframes pa-muncul{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
.pa-blok-ok{background:#3ddc84}.pa-blok-gagal{background:#ff6b6b}
.pa-blok-tunggu{background:#3d2f0e;border:1.5px solid #f2c14e}
.pa-blok-antre{border:1.5px dashed #6b6b73}.pa-blok-jeda{border:1.5px dashed var(--ak-line-strong)}
.pa-jeda-ikon{position:absolute;top:6px;width:7px;height:10px;box-sizing:border-box;border-left:2px solid #f2c14e;border-right:2px solid #f2c14e}
.pa-tunggu{position:absolute;top:10px;height:0;border-top:2px dashed var(--ak-line-strong)}
.pa-tunggu-ok{border-top-color:var(--ak-faint)}
.pa-tayang{position:absolute;top:5px;width:12px;height:12px;box-sizing:border-box;transform:rotate(45deg);border:2.5px solid var(--ak-soft);background:var(--ak-paper)}
.pa-tayang-sudah{border-color:#3ddc84;background:#3ddc84}
.pa-tayang-dekat{animation:pa-intan 1.6s ease-in-out infinite}
@keyframes pa-intan{0%,100%{box-shadow:0 0 0 0 rgba(140,140,150,.5)}50%{box-shadow:0 0 0 7px rgba(140,140,150,0)}}
.pa-kini{position:absolute;top:-6px;bottom:-6px;width:2px;margin-left:-1px;background:var(--ak-ink);pointer-events:none}
.pa-kursor{position:absolute;z-index:2;top:-6px;bottom:-6px;width:0;border-left:1px dashed #5b9be6;pointer-events:none}
.pa-kursor-titik{position:absolute;z-index:3;top:7px;width:9px;height:9px;border-radius:50%;transform:translateX(-50%);box-sizing:border-box;border:2px solid var(--ak-paper);pointer-events:none}
.pa-tip{position:absolute;z-index:20;width:max-content;max-width:380px;padding:8px 11px;border-radius:9px;background:var(--ak-tip);border:1px solid var(--ak-tip-line);box-shadow:var(--ak-shadow);font-size:12px;line-height:1.35;pointer-events:none;-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
.pa-tip-bawah{top:26px}.pa-tip-atas{bottom:26px}
.pa-tip em{display:block;margin-bottom:5px;font:11px var(--ak-mono);font-style:normal;color:#4f8fe0}
.pa-tip span{display:flex;align-items:center;gap:8px;padding:2px 0;white-space:nowrap;color:var(--ak-muted)}
.pa-tip span b{min-width:116px;font-weight:600}
.pa-tip .pa-tip-ini{color:var(--ak-ink)}
.pa-tip span i{width:8px;height:8px;border-radius:50%;flex:none}
.pa-ket{display:flex;flex-direction:column;align-items:flex-end;text-align:right;line-height:1.3;min-width:0}
.pa-ket b{font-size:13px}.pa-aman{margin-left:6px;padding:1px 6px;border-radius:999px;border:1px solid #d9a521;color:#d9a521;font:600 10px var(--ak-mono);font-style:normal;text-transform:uppercase;letter-spacing:.04em;vertical-align:1px}.pa-ket small{font:11px var(--ak-mono);color:var(--ak-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.pa-catatan{margin:8px 4px 6px;font-size:11.5px;color:var(--ak-faint)}
@media (max-width:860px){.pa-grid{grid-template-columns:minmax(110px,150px) minmax(0,1fr)}.pa-ket,.pa-grid>span:last-child:empty{display:none}.pa-petunjuk{visibility:hidden}}

.pa-widget{position:fixed;right:clamp(12px,2vw,24px);bottom:clamp(12px,2vw,24px);z-index:60;display:flex;flex-direction:column;align-items:flex-end;gap:8px;max-width:calc(100vw - 24px)}
.pa-pil-baris{display:flex;gap:8px}
.pa-pil{display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:0 14px;border-radius:999px;border:1px solid var(--ak-line-strong);background:var(--ak-raise);color:var(--ak-ink);font-size:12.5px;font-weight:600;cursor:pointer;box-shadow:var(--ak-shadow)}
.pa-pil i{width:9px;height:9px;border-radius:50%}.pa-pil span{color:var(--ak-faint);font-size:11px}
.pa-pil-on{border-color:#5b9be6}
.pa-panel{width:min(400px,calc(100vw - 24px));max-height:70vh;overflow:auto;padding:14px 16px;border-radius:14px;background:var(--ak-raise);border:1px solid var(--ak-line-strong);box-shadow:var(--ak-shadow)}
.pa-panel-kepala{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:8px}
.pa-panel-kepala b{font:650 15px var(--ak-display)}.pa-panel-kepala small{font:11px var(--ak-mono);color:var(--ak-muted)}
.pa-progres{height:4px;border-radius:2px;background:var(--ak-line);overflow:hidden}.pa-progres i{display:block;height:100%;background:#3ddc84}
.pa-ringkas{display:block;margin:6px 0 4px;font-size:11.5px;color:var(--ak-muted)}
.pa-todo{list-style:none;margin:0;padding:0}
.pa-todo li{display:grid;grid-template-columns:52px 20px minmax(0,1fr);gap:10px;align-items:start;padding:9px 8px;border-top:1px solid var(--ak-line);border-radius:8px}
.pa-todo time{font:12.5px var(--ak-mono);color:var(--ak-soft);padding-top:1px}
.pa-todo-ikon{width:20px;height:20px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:var(--c);border:1.5px solid var(--c);box-sizing:border-box}
.pa-todo-nanti{border-style:dashed}
.pa-todo li>span:last-child{display:flex;flex-direction:column;gap:2px;min-width:0}
.pa-todo b{font-size:13px}.pa-todo em{font-size:12.5px;color:var(--ak-soft)}.pa-todo small{font-size:11.5px;color:var(--ak-muted)}
.pa-todo-aktif{background:color-mix(in srgb,var(--c) 10%,transparent)}.pa-todo-aktif time{color:var(--c)}
.pa-todo-lewat b,.pa-todo-lewat time{color:var(--ak-muted)}
.pa-sehat-baris{display:grid;grid-template-columns:10px 72px minmax(0,1fr);gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--ak-line);font-size:12.5px}
.pa-sehat-baris i{width:9px;height:9px;border-radius:50%}
.pa-sehat-baris>span{display:flex;flex-direction:column;gap:5px;color:var(--ak-soft)}
.pa-sehat-baris u{display:block;height:4px;border-radius:2px;background:var(--ak-line);overflow:hidden}.pa-sehat-baris s{display:block;height:100%}
.pa-peringatan{list-style:none;margin:6px 0 10px;padding:0;display:flex;flex-direction:column;gap:6px}
.pa-peringatan li{font-size:12px;color:var(--ak-soft);padding-left:10px;border-left:2px solid var(--c)}
.pa-gulir{scrollbar-width:thin;scrollbar-color:var(--ak-line-strong) transparent;scrollbar-gutter:stable}
.pa-gulir::-webkit-scrollbar{width:10px}
.pa-gulir::-webkit-scrollbar-track{background:transparent;margin:10px 0}
.pa-gulir::-webkit-scrollbar-thumb{background:var(--ak-line-strong);border-radius:10px;border:3px solid var(--ak-raise)}
.pa-gulir::-webkit-scrollbar-thumb:hover{background:var(--ak-faint)}
.pa-gulir::-webkit-scrollbar-thumb:active{background:#3ddc84}
.pa-root button:focus-visible,.pa-daya:focus-visible,.pa-pil:focus-visible,.pa-t1:focus-visible,.pa-t2:focus-visible{outline:2px solid #5b9be6;outline-offset:2px}
@media (prefers-reduced-motion: reduce){.pa-l-jalan,.pa-blok-jalan,.pa-kini-label,.pa-tayang-dekat,.pa-blok{animation:none}}
.ak-diam-gerak .pa-blok-jalan,.ak-diam-gerak .pa-l-jalan{animation:none}
`
