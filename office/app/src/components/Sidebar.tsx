/**
 * Sidebar — Kantor AI: 5 menu utama (keputusan Bos 2026-11-21: "terlalu banyak menu, susah dipetakan").
 * Tiap menu punya sub-halaman yang tampil sebagai tab di atas isi (SubMenu). Id halaman lama tetap berlaku (#/persetujuan …).
 * Desktop bisa diciutkan jadi deretan ikon; di layar kecil tersembunyi dan dibuka lewat tombol ☰ di bilah judul.
 */
import React from 'react'
import Ikon from './Ikon'

export type IdHalaman =
  | 'beranda' | 'workflow' | 'persetujuan'
  | 'jadwal' | 'produksi' | 'kinerja' | 'analisis'
  | 'konektor' | 'akun' | 'kunci'
  | 'peran' | 'pedoman' | 'jurnal'
  | 'setup' | 'lisensi' | 'kuota' | 'operasional' | 'pengaturan'

// Satu baris menu tanpa sub-menu (keputusan Bos 2026-11-21: "kenapa dalam menu ada menu?").
// Menu berisi beberapa halaman lama → halaman-halaman itu ditampilkan bertumpuk dalam satu layar.
// Keputusan Bos 2026-11-26: "simpel dan sederhana agar mudah dimengerti" — 6 menu, satu hal di satu tempat.
// Menu berisi beberapa halaman → halaman tampil sebagai TAB di atas isi (bukan ditumpuk).
export const MENU: { grup: string; ikon: string; ket: string; item: { id: IdHalaman; label: string; ikon: string; segera?: boolean }[] }[] = [
  { grup: 'Beranda', ikon: 'aktivitas', ket: 'Apa yang terjadi sekarang & apa yang perlu Bos lakukan', item: [
    { id: 'workflow', label: 'Hari ini', ikon: 'aktivitas' }, { id: 'beranda', label: 'Kantor & chat', ikon: 'beranda' }] },
  { grup: 'Video', ikon: 'film', ket: 'Video yang menunggu persetujuan, sedang dibuat & sudah tayang', item: [
    { id: 'persetujuan', label: 'Perlu disetujui', ikon: 'setuju' }, { id: 'produksi', label: 'Semua video', ikon: 'film' }] },
  { grup: 'Jadwal', ikon: 'kalender', ket: 'Topik, format & jam tayang ke depan', item: [{ id: 'jadwal', label: 'Jadwal', ikon: 'kalender' }] },
  { grup: 'Channel', ikon: 'grafik', ket: 'Setelan & kinerja tiap channel, akun YouTube/Instagram/Facebook', item: [
    { id: 'kinerja', label: 'Channel', ikon: 'grafik' }, { id: 'akun', label: 'Akun YouTube, Instagram & Facebook', ikon: 'colokan' }] },
  { grup: 'Tim', ikon: 'tim', ket: 'Karyawan AI, pedoman & catatan kerja', item: [
    { id: 'peran', label: 'Karyawan', ikon: 'tim' }, { id: 'pedoman', label: 'Keputusan & pedoman', ikon: 'buku' },
    { id: 'jurnal', label: 'Jurnal kerja', ikon: 'jurnal' }] },
  { grup: 'Pengaturan', ikon: 'atur', ket: 'Kesehatan sistem, kunci API, aturan kerja & lisensi', item: [
    { id: 'setup', label: 'Kesehatan', ikon: 'setuju' }, { id: 'kuota', label: 'Kuota', ikon: 'analisis' },
    { id: 'operasional', label: 'Layanan & log', ikon: 'aktivitas' }, { id: 'kunci', label: 'Kunci API', ikon: 'kunci' },
    { id: 'pengaturan', label: 'Aturan kerja', ikon: 'atur' }, { id: 'lisensi', label: 'Lisensi', ikon: 'kunci' }] },
]

/** Alamat lama tetap jalan (#/konektor → Akun, #/analisis → Kuota). */
export const ALIAS: Partial<Record<string, IdHalaman>> = { konektor: 'akun', analisis: 'kuota' }

export const SEMUA_ID = MENU.flatMap(g => g.item.map(i => i.id))
export const HALAMAN_AWAL: IdHalaman = 'workflow'
export const grupDari = (id: IdHalaman) => MENU.find(g => g.item.some(i => i.id === id)) ?? MENU[0]
export const utamaDari = (id: IdHalaman): IdHalaman => grupDari(id).item[0].id

interface Props {
  aktif: IdHalaman
  onPilih: (id: IdHalaman) => void
  ringkas: boolean
  terbukaHp: boolean
  onTutupHp: () => void
  badge: Partial<Record<IdHalaman, number>>
}

const Sidebar: React.FC<Props> = ({ aktif, onPilih, ringkas, terbukaHp, onTutupHp, badge }) => {
  const grupAktif = grupDari(aktif)
  return (
    <>
      {terbukaHp && <div className="sb-latar" onClick={onTutupHp} aria-hidden="true" />}
      <nav className={`sidebar${ringkas ? ' ringkas' : ''}${terbukaHp ? ' buka-hp' : ''}`} aria-label="Menu kantor">
        <div className="sb-grup">
          {MENU.map(g => {
            const on = g === grupAktif
            const jumlah = g.item.reduce((n, i) => n + (badge[i.id] ?? 0), 0)
            return (
              <button key={g.grup} className={`sb-item${on ? ' aktif' : ''}`} onClick={() => { onPilih(g.item[0].id); onTutupHp() }}
                title={`${g.grup} — ${g.ket}`} aria-current={on ? 'page' : undefined}>
                <span className="sb-ikon"><Ikon n={g.ikon} /></span>
                <span className="sb-label">{g.grup}</span>
                {!!jumlah && <span className="sb-badge">{jumlah > 99 ? '99+' : jumlah}</span>}
              </button>
            )
          })}
        </div>
      </nav>
    </>
  )
}

/** Tab sub-halaman dari menu yang sedang aktif. */
export const SubMenu: React.FC<{ aktif: IdHalaman; onPilih: (id: IdHalaman) => void; badge: Partial<Record<IdHalaman, number>> }> = ({ aktif, onPilih, badge }) => {
  const g = grupDari(aktif)
  return (
    <nav className="sb-tab" aria-label={`Bagian ${g.grup}`}>
      <span className="sb-tab-judul">{g.grup}</span>
      {g.item.map(i => (
        <button key={i.id} className={`sb-tab-item${i.id === aktif ? ' aktif' : ''}`} aria-current={i.id === aktif ? 'page' : undefined} onClick={() => onPilih(i.id)}>
          {i.label}{i.segera && <span className="sb-segera">segera</span>}{!!badge[i.id] && <span className="sb-badge">{badge[i.id]}</span>}
        </button>
      ))}
    </nav>
  )
}

/** Keterangan tiap halaman untuk kartu di panel dropdown menu atas. */
const KET_HALAMAN: Partial<Record<IdHalaman, string>> = {
  workflow: 'Siapa sedang mengerjakan apa & yang perlu Bos lakukan', beranda: 'Ruang kantor & chat dengan Raka',
  persetujuan: 'Video yang menunggu keputusan Bos', produksi: 'Produksi hari ini & semua video',
  kinerja: 'Setelan & kinerja tiap channel', akun: 'Hubungkan YouTube, Instagram & Facebook',
  peran: 'Karyawan AI & model masing-masing', pedoman: 'Keputusan Bos & pedoman kerja tim', jurnal: 'Catatan kerja harian seluruh tim',
  setup: 'Saklar utama & pemeriksaan kesiapan', kuota: 'Kuota Claude, Gemini, YouTube, disk', operasional: 'Layanan, timer & log produksi',
  kunci: 'Kunci layanan & aplikasi Meta', pengaturan: 'Mode persetujuan & aturan umum', lisensi: 'Status & aktivasi lisensi',
}

/** Menu atas (keputusan Bos 2026-11-21): bilah tipis dengan "notch" hitam menggantung di tengah. Menu berisi beberapa
 *  halaman membuka panel kartu (notch memanjang ke bawah); menu satu halaman langsung pindah. Layar kecil: tombol menu. */
export const MenuAtas: React.FC<{ aktif: IdHalaman; onPilih: (id: IdHalaman) => void; badge: Partial<Record<IdHalaman, number>>; kanan?: React.ReactNode }> = ({ aktif, onPilih, badge, kanan }) => {
  const grupAktif = grupDari(aktif)
  const [buka, setBuka] = React.useState<string | null>(null)
  const [hp, setHp] = React.useState(false)
  const [hpGrup, setHpGrup] = React.useState<string | null>(null)
  const akar = React.useRef<HTMLElement>(null)
  React.useEffect(() => {
    if (!buka && !hp) return
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') { setBuka(null); setHp(false) } }
    const luar = (e: MouseEvent) => { if (akar.current && !akar.current.contains(e.target as Node)) { setBuka(null); setHp(false) } }
    window.addEventListener('keydown', esc); window.addEventListener('mousedown', luar)
    return () => { window.removeEventListener('keydown', esc); window.removeEventListener('mousedown', luar) }
  }, [buka, hp])
  const pilih = (id: IdHalaman) => { onPilih(id); setBuka(null); setHp(false); setHpGrup(null) }
  const jumlahGrup = (g: typeof MENU[number]) => g.item.reduce((n, i) => n + (badge[i.id] ?? 0), 0)
  const panel = MENU.find(g => g.grup === buka)
  return (
    <header className="ma" ref={akar}>
      <span className="ma-merek"><i aria-hidden="true" />Kantor AI</span>
      <div className={`ma-notch${panel ? ' terbuka' : ''}`}>
        <svg className="ma-telinga ma-telinga-kiri" width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M20 20V0H0c11.046 0 20 11.046 20 20z" /></svg>
        <svg className="ma-telinga ma-telinga-kanan" width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M0 0h20C8.954 0 0 8.954 0 20z" /></svg>
        <nav className="ma-utama" aria-label="Menu utama">
          {MENU.map(g => {
            const on = g === grupAktif, banyak = false, jumlah = jumlahGrup(g)
            return (
              <button key={g.grup} className={`ma-item${on ? ' aktif' : ''}${buka === g.grup ? ' buka' : ''}`} title={g.ket}
                aria-current={on ? 'true' : undefined} aria-expanded={banyak ? buka === g.grup : undefined}
                onClick={() => (banyak ? setBuka(b => (b === g.grup ? null : g.grup)) : pilih(g.item[0].id))}>
                {g.grup}
                {!!jumlah && <span className="sb-badge">{jumlah > 99 ? '99+' : jumlah}</span>}
                {banyak && <svg className="ma-panah" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>}
              </button>
            )
          })}
        </nav>
        <div className="ma-panel-bungkus" aria-hidden={!panel}>
          <div className="ma-panel-dalam">
            {panel && (
              <div className="ma-panel" key={panel.grup} style={{ gridTemplateColumns: `repeat(${Math.min(panel.item.length, 4)}, minmax(0, 1fr))` }}>
                {panel.item.map(i => (
                  <button key={i.id} className={`ma-kartu${i.id === aktif ? ' aktif' : ''}`} onClick={() => pilih(i.id)}>
                    <span className="ma-kartu-ikon"><Ikon n={i.ikon} /></span>
                    <b>{i.label}{!!badge[i.id] && <span className="sb-badge">{badge[i.id]}</span>}</b>
                    <small>{KET_HALAMAN[i.id] ?? panel.ket}</small>
                    <span className="ma-kartu-buka">Buka <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg></span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
      <div className="ma-kanan">
        {kanan}
        <button className="ma-burger" aria-label={hp ? 'Tutup menu' : 'Buka menu'} aria-expanded={hp} onClick={() => setHp(h => !h)}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            {hp ? <path d="M6 6l12 12M18 6 6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}</svg>
        </button>
      </div>
      {hp && (
        <div className="ma-hp">
          {MENU.map(g => {
            const banyak = false, on = hpGrup === g.grup, jumlah = jumlahGrup(g)
            return (
              <div key={g.grup}>
                <button className={`ma-hp-item${g === grupAktif ? ' aktif' : ''}`} aria-expanded={banyak ? on : undefined}
                  onClick={() => (banyak ? setHpGrup(on ? null : g.grup) : pilih(g.item[0].id))}>
                  <span className="ma-ikon"><Ikon n={g.ikon} /></span>{g.grup}
                  {!!jumlah && <span className="sb-badge">{jumlah}</span>}
                  {banyak && <svg className={`ma-panah${on ? ' putar' : ''}`} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>}
                </button>
                {banyak && on && (
                  <div className="ma-hp-sub">
                    {g.item.map(i => (
                      <button key={i.id} className={i.id === aktif ? 'aktif' : ''} onClick={() => pilih(i.id)}>
                        <b>{i.label}</b><small>{KET_HALAMAN[i.id] ?? ''}</small>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </header>
  )
}

export default Sidebar
