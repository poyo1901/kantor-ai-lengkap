/**
 * Panel — Kantor AI: isi setiap menu sidebar selain Beranda (kantor visual).
 * Data dari layanan kantor-api (repo: web/kantor_api.py) lewat proxy Vite /kantor-api.
 * Panel hanya menampilkan & memicu aksi yang sama dengan Discord/`kantor` — alur kerja tim tidak berubah.
 */
import React, { useCallback, useEffect, useState } from 'react'
import { MENU, type IdHalaman } from './Sidebar'
import Ikon from './Ikon'
import AlurKerja from './AlurKerja'

const API = '/kantor-api'

async function minta<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API}${path}`, body === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Kantor': '1' }, body: JSON.stringify(body),
  })
  const isi = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error((isi as { error?: string }).error ?? `Gagal (${res.status})`)
  return isi as T
}

/** Ambil sekarang dan setiap `ms` selama halaman terbuka. */
export function useData<T>(path: string, ms = 0): [T | null, string | null, () => void] {
  const [data, setData] = useState<T | null>(null)
  const [galat, setGalat] = useState<string | null>(null)
  const muat = useCallback(() => {
    minta<T>(path).then(d => { setData(d); setGalat(null) }).catch(e => setGalat((e as Error).message))
  }, [path])
  useEffect(() => {
    muat()
    if (!ms) return
    const t = setInterval(muat, ms)
    return () => clearInterval(t)
  }, [muat, ms])
  return [data, galat, muat]
}

const WIB: Intl.DateTimeFormatOptions = { timeZone: 'Asia/Jakarta', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }
const waktu = (iso?: string | null) => (iso ? new Date(iso).toLocaleString('id-ID', WIB) + ' WIB' : '-')
const angka = (n?: number | null) => (n ?? 0).toLocaleString('id-ID')

const Kepala: React.FC<{ judul: string; sub?: string; kanan?: React.ReactNode }> = ({ judul, sub, kanan }) => (
  <header className="pn-kepala">
    <div>
      <h1>{judul}</h1>
      {sub && <p>{sub}</p>}
    </div>
    {kanan}
  </header>
)

const Muat: React.FC<{ galat: string | null }> = ({ galat }) =>
  galat ? <div className="pn-galat">⚠️ {galat}</div> : <p className="pn-redup">Memuat…</p>

const Chip: React.FC<{ jenis?: string; children: React.ReactNode }> = ({ jenis = 'abu', children }) =>
  <span className={`pn-chip ${jenis}`}>{children}</span>

// ===================================================================== tipe data
interface IgVideo {
  status: 'antre' | 'memproses' | 'terposting' | 'gagal' | 'dilewati'; jadwal?: string | null; akun?: string; username?: string | null
  permalink?: string | null; galat?: string | null; percobaan?: number; selesai?: string | null; caption?: string
  statistik?: { suka?: number | null; komentar?: number | null } | null
}
interface YouTube { id: string; url: string; status?: string; publish_at?: string | null; views?: number; likes?: number; comments?: number; judul?: string; slug?: string; diperbarui?: string }
interface Produksi {
  slug: string; label: string | null; format: string; topik: string | null; judul: string; tahap: string
  selesai: Record<string, boolean>; qa: string | null; keputusan: string | null; alasan_tolak?: string | null
  durasi?: number | null; mesin_suara?: string | null; jadwal?: string | null; deskripsi?: string | null; tags: string[]
  youtube: YouTube | null; diubah: number; video: string | null; thumb: string | null; youtube_embed?: string | null
  instagram?: IgVideo | null
  facebook?: (IgVideo & { jenis?: 'reels' | 'video' | null }) | null
  naskah?: string; riset?: string; qa_laporan?: string
}

const TAHAP: [string, string][] = [
  ['riset', 'Riset'], ['naskah', 'Naskah'], ['suara', 'Suara'], ['render', 'Animasi'],
  ['qc', 'QC'], ['paket', 'Paket'], ['keputusan', '✅ Bos'], ['youtube', 'YouTube'],
]

const statusVideo = (p: Produksi): [string, string] => {
  if (p.youtube?.status === 'public') return ['hijau', 'Tayang']
  if (p.youtube?.publish_at) return ['biru', 'Terjadwal']
  if (p.youtube) return ['abu', p.youtube.status ?? 'Terunggah']
  if (p.keputusan === 'tolak') return ['merah', 'Direvisi']
  if (p.selesai.paket && !p.keputusan) return ['kuning', 'Menunggu ✅']
  return ['abu', 'Dalam produksi']
}

const Langkah: React.FC<{ p: Produksi }> = ({ p }) => (
  <div className="pn-langkah" aria-label={`Tahap: ${p.tahap}`}>
    {TAHAP.map(([k, l]) => (
      <span key={k} className={`pn-titik ${p.selesai[k] ? 'ok' : p.tahap === k ? 'kini' : ''}`} title={l}>
        <i />{l}
      </span>
    ))}
  </div>
)

// Video yang sudah tayang > 7 hari dihapus dari VPS (bersih.py) → diputar langsung dari YouTube
/** "2026-10-27T20:00:00" (waktu kantor) → "27/10 20.00" */
const jamKantor = (s?: string | null) => (s ? `${s.slice(8, 10)}/${s.slice(5, 7)} ${s.slice(11, 16).replace(':', '.')}` : '-')
const chipSosmed = (k: string): Record<IgVideo['status'], [string, string]> => ({
  antre: ['biru', `${k} terjadwal`], memproses: ['biru', `${k} diproses`], terposting: ['hijau', `${k} tayang`],
  gagal: ['merah', `${k} gagal`], dilewati: ['abu', `${k} dilewati`],
})
const IG_CHIP = chipSosmed('IG'), FB_CHIP = chipSosmed('FB')

/** Status Reels satu video + tombol Kirim ulang / Lewati (hanya untuk video yang sudah ✅). */
const InstagramVideo: React.FC<{ slug: string; ig?: IgVideo | null; lengkap?: boolean; onBerubah?: () => void; fb?: boolean }> = ({ slug, ig, lengkap, onBerubah, fb }) => {
  const [sibuk, setSibuk] = useState(false)
  const [pesan, setPesan] = useState<string | null>(null)
  if (!ig) return null
  const nama = fb ? 'Facebook' : 'Instagram', pendek = fb ? 'FB' : 'IG', at = fb ? '' : '@'
  const [j, l] = (fb ? FB_CHIP : IG_CHIP)[ig.status] ?? ['abu', ig.status]
  const aksi = async (a: 'kirim' | 'lewati') => {
    if (!confirm(a === 'kirim' ? `Kirim video ini ke ${nama} sekarang (±5 menit)?` : `Jangan posting video ini ke ${nama}?`)) return
    setSibuk(true); setPesan(null)
    try { setPesan((await minta<{ pesan: string }>(`/${fb ? 'facebook' : 'instagram'}/${a}/${slug}`, {})).pesan); onBerubah?.() }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(false) }
  }
  const ket = ig.status === 'antre' ? `${at}${ig.username ?? ig.akun} · ${jamKantor(ig.jadwal)} WIB` : ig.status === 'terposting' ? `${at}${ig.username ?? ig.akun}` : ''
  return (
    <span className="pn-ig">
      <Chip jenis={j}>{l}</Chip>{ket && <span className="pn-redup kecil"> {ket}</span>}
      {ig.permalink && <> <a href={ig.permalink} target="_blank" rel="noreferrer">buka ↗</a></>}
      {ig.statistik && ig.status === 'terposting' && <span className="pn-redup kecil"> · {angka(ig.statistik.suka)} suka · {angka(ig.statistik.komentar)} komentar</span>}
      {lengkap && ig.galat && <span className="pn-galat kecil">⚠️ {ig.galat}</span>}
      {lengkap && (ig.status === 'gagal' || ig.status === 'dilewati' || ig.status === 'antre') && <span className="pn-aksi">
        {ig.status !== 'antre' && <button className="pn-tombol kecil" disabled={sibuk} onClick={() => aksi('kirim')}>Kirim ulang ke {pendek}</button>}
        {ig.status !== 'dilewati' && <button className="pn-tombol kecil" disabled={sibuk} onClick={() => aksi('lewati')}>Lewati {pendek}</button>}
      </span>}
      {pesan && <span className="pn-redup kecil"> {pesan}</span>}
    </span>
  )
}

const Video: React.FC<{ src: string | null; poster?: string | null; youtube?: string | null }> = ({ src, poster, youtube }) =>
  src ? <video className="pn-video" src={src} poster={poster ?? undefined} controls preload="metadata" playsInline /> :
    youtube ? <iframe className="pn-video" src={youtube} title="Video YouTube" allow="encrypted-media; picture-in-picture" allowFullScreen /> :
    <div className="pn-video kosong">Video belum dirender</div>

// ===================================================================== Persetujuan
const HalPersetujuan: React.FC = () => {
  const [daftar, galat, muat] = useData<Produksi[]>('/produksi', 10000)
  const [alasan, setAlasan] = useState<Record<string, string>>({})
  const [sibuk, setSibuk] = useState<string | null>(null)
  const [pesan, setPesan] = useState<string | null>(null)
  if (!daftar) return <div className="pn-isi"><Kepala judul="Persetujuan" /><Muat galat={galat} /></div>
  const menunggu = daftar.filter(p => p.selesai.paket && !p.keputusan)
  const riwayat = daftar.filter(p => p.keputusan).slice(0, 8)
  const putuskan = async (slug: string, aksi: 'setuju' | 'tolak') => {
    if (aksi === 'tolak' && !(alasan[slug] ?? '').trim()) { setPesan('Tulis alasan penolakan dulu, supaya tim tahu apa yang diperbaiki.'); return }
    if (!confirm(aksi === 'setuju' ? 'Setujui dan unggah ke YouTube (tayang 17.00 WIB)?' : 'Tolak dan kirim ke tim untuk revisi?')) return
    setSibuk(slug); setPesan(null)
    try {
      await minta(`/persetujuan/${slug}`, { aksi, alasan: alasan[slug] ?? '' })
      setPesan(aksi === 'setuju' ? '✅ Disetujui — Yoga mengunggah ke YouTube. Laporannya muncul di #aktivitas.' : '🔁 Ditolak — Raka meneruskan revisi ke tim.')
      muat()
    } catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(null) }
  }
  return (
    <div className="pn-isi">
      <Kepala judul="Persetujuan" sub="Tonton videonya, lalu setujui atau tolak dengan alasan — sama dengan tombol ✅/❌ di Discord." />
      {pesan && <div className="pn-info">{pesan}</div>}
      {menunggu.length === 0 && <div className="pn-kartu pn-kosong">Tidak ada video yang menunggu persetujuan. 🎉</div>}
      {menunggu.map(p => (
        <article key={p.slug} className="pn-kartu pn-setuju">
          <Video src={p.video} poster={p.thumb} youtube={p.youtube_embed} />
          <div className="pn-setuju-isi">
            <div className="pn-baris"><Chip jenis="kuning">Menunggu ✅</Chip>{p.qa && <Chip jenis={p.qa === 'LOLOS' ? 'hijau' : 'merah'}>QC {p.qa}</Chip>}{p.durasi && <Chip>{Math.round(p.durasi)} dtk</Chip>}</div>
            <h2>{p.judul}</h2>
            <p className="pn-redup">Jadwal tayang: {waktu(p.jadwal)}</p>
            {p.deskripsi && <pre className="pn-deskripsi">{p.deskripsi}</pre>}
            {p.tags.length > 0 && <div className="pn-tag">{p.tags.map(t => <span key={t}>#{t}</span>)}</div>}
            <textarea placeholder="Alasan bila ditolak (mis. hook kurang nendang, suara terlalu cepat)…" value={alasan[p.slug] ?? ''}
              onChange={e => setAlasan(a => ({ ...a, [p.slug]: e.target.value }))} rows={2} />
            <div className="pn-aksi">
              <button className="pn-tombol hijau" disabled={sibuk === p.slug} onClick={() => putuskan(p.slug, 'setuju')}>✅ Setujui & unggah</button>
              <button className="pn-tombol merah" disabled={sibuk === p.slug} onClick={() => putuskan(p.slug, 'tolak')}>❌ Tolak + alasan</button>
            </div>
          </div>
        </article>
      ))}
      {riwayat.length > 0 && <>
        <h3 className="pn-sub">Keputusan terakhir</h3>
        <div className="pn-tabel-wadah"><table className="pn-tabel">
          <thead><tr><th>Video</th><th>Keputusan</th><th>Status</th></tr></thead>
          <tbody>{riwayat.map(p => { const [j, l] = statusVideo(p); return (
            <tr key={p.slug}><td>{p.judul}</td><td>{p.keputusan === 'setuju' ? '✅ setuju' : `❌ tolak — ${p.alasan_tolak ?? ''}`}</td>
              <td><Chip jenis={j}>{l}</Chip> {p.youtube && <a href={p.youtube.url} target="_blank" rel="noreferrer">buka ↗</a>}
                {' '}<InstagramVideo slug={p.slug} ig={p.instagram} lengkap onBerubah={muat} />
                {' '}<InstagramVideo slug={p.slug} ig={p.facebook} lengkap onBerubah={muat} fb /></td></tr>) })}</tbody>
        </table></div>
      </>}
    </div>
  )
}

// ===================================================================== Jadwal (kalender bulanan)
interface EntriJadwal {
  kanal: string; kanal_judul: string; urutan: number; judul: string | null; judul_rencana: string | null; topik: string | null
  risiko: string | null; musik: string | null; status: string; mulai: string; selesai: string; perkiraan: boolean; tayang: string
  slug: string | null; youtube: string | null; views: number | null; thumb: string | null
  format?: 'short' | 'panjang' | null; otomatis?: boolean
  diubah?: { aksi: string; judul: string; topik: string; catatan: string; oleh: string } | null; bisa_ubah?: boolean
}
interface KanalJadwal { id: string; judul: string; foto: string | null; jam_tayang: string; urutan: number; utama: boolean; status: string; hari: string[]; jenis: string }
interface Kalender { bulan: string; hari_ini: string; mulai_produksi: string; rata_menit: number; kanal: KanalJadwal[]; hari: Record<string, EntriJadwal[]>; catatan: string; rencana_sampai: string | null }

const STATUS_JADWAL: Record<string, [string, string]> = {
  tayang: ['hijau', 'Tayang'], terjadwal: ['biru', 'Terjadwal'], menunggu: ['kuning', 'Menunggu ✅'], produksi: ['biru', 'Diproduksi'],
  revisi: ['merah', 'Direvisi'], terlewat: ['merah', 'Terlewat'], tertunda: ['merah', 'Tidak selesai'], rencana: ['abu', 'Rencana'],
  dilewati: ['abu', 'Dilewati'],
}
const WARNA_KANAL = ['#fbbf24', '#60a5fa', '#f472b6', '#4ade80', '#a78bfa', '#fb923c']
const HARI = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']
const jamWib = (j: string) => j.replace(':', '.')

const geserBulan = (bulan: string, n: number) => {
  const [t, b] = bulan.split('-').map(Number)
  const d = new Date(Date.UTC(t, b - 1 + n, 1))
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`
}

const HalJadwal: React.FC = () => {
  const [bulan, setBulan] = useState<string | null>(null)
  const [d, galat, muat] = useData<Kalender>(`/kalender${bulan ? `?bulan=${bulan}` : ''}`, 60000)
  const [pilih, setPilih] = useState<string | null>(null)
  const [buka, setBuka] = useState<string | null>(null)
  if (!d) return <div className="pn-isi"><Kepala judul="Jadwal Tayang" /><Muat galat={galat} /></div>
  const warna = Object.fromEntries(d.kanal.map((k, i) => [k.id, WARNA_KANAL[i % WARNA_KANAL.length]]))
  const [th, bl] = d.bulan.split('-').map(Number)
  const jumlahHari = new Date(Date.UTC(th, bl, 0)).getUTCDate()
  const geser = (new Date(Date.UTC(th, bl - 1, 1)).getUTCDay() + 6) % 7  // Senin = kolom pertama
  const sel: (string | null)[] = [...Array(geser).fill(null), ...Array.from({ length: jumlahHari }, (_, i) => `${d.bulan}-${String(i + 1).padStart(2, '0')}`)]
  while (sel.length % 7) sel.push(null)
  const namaBulan = new Date(Date.UTC(th, bl - 1, 1)).toLocaleDateString('id-ID', { month: 'long', year: 'numeric', timeZone: 'UTC' })
  return (
    <div className="pn-isi">
      <Kepala judul="Jadwal Tayang" kanan={<SusunRencana kanal={d.kanal.filter(k => k.jenis === 'baru' && k.status === 'aktif')} />} sub={`Produksi otomatis mulai ${jamWib(d.mulai_produksi)} WIB · rata-rata ${d.rata_menit} menit per video · rencana tersusun sampai ${d.rencana_sampai ? new Date(d.rencana_sampai).toLocaleDateString('id-ID', { day: 'numeric', month: 'long' }) : '-'} · jadwal baru otomatis tiap Kamis 20.00`} />
      <div className="pn-kal-atas">
        <div className="pn-baris">
          <button className="pn-tombol" onClick={() => setBulan(geserBulan(d.bulan, -1))} aria-label="Bulan sebelumnya">‹</button>
          <h2 className="pn-kal-judul">{namaBulan}</h2>
          <button className="pn-tombol" onClick={() => setBulan(geserBulan(d.bulan, 1))} aria-label="Bulan berikutnya">›</button>
          {d.bulan !== d.hari_ini.slice(0, 7) && <button className="pn-tombol kecil" onClick={() => setBulan(null)}>Bulan ini</button>}
        </div>
        <div className="pn-baris pn-kal-legenda">{d.kanal.map(k => <span key={k.id}><i style={{ background: warna[k.id] }} />{k.judul}</span>)}</div>
      </div>
      <div className="pn-kal" role="grid" aria-label={`Kalender ${namaBulan}`}>
        {HARI.map(h => <div key={h} className="pn-kal-hari" role="columnheader">{h}</div>)}
        {sel.map((tgl, i) => {
          if (!tgl) return <div key={`k${i}`} className="pn-kal-sel kosong" />
          const isi = d.hari[tgl] ?? []
          const kelas = `pn-kal-sel${tgl === d.hari_ini ? ' kini' : ''}${tgl < d.hari_ini ? ' lalu' : ''}${isi.length ? ' ada' : ''}`
          const tanggal = <span className="pn-kal-tgl">{Number(tgl.slice(8))}</span>
          if (!isi.length) return <div key={tgl} className={kelas}>{tanggal}</div>
          return (
            <button key={tgl} className={kelas} onClick={() => setPilih(tgl)} aria-label={`${tgl}: ${isi.length} video`}>
              {tanggal}
              <span className="pn-kal-isi">
                {isi.map(e => (
                  <span key={e.kanal} className={`pn-kal-entri ${e.status}`} style={{ borderLeftColor: warna[e.kanal] }}>
                    <b>{e.judul ?? e.topik ?? 'Video'}</b>
                    <small>{STATUS_JADWAL[e.status]?.[1] ?? e.status}{e.views != null ? ` · ${angka(e.views)} views` : ''}</small>
                  </span>
                ))}
              </span>
              <span className="pn-kal-titik">{isi.map(e => <i key={e.kanal} style={{ background: warna[e.kanal] }} />)}</span>
            </button>
          )
        })}
      </div>
      {d.catatan && <div className="pn-kartu"><h3>Topik cadangan</h3><pre className="pn-pre">{d.catatan}</pre></div>}
      {pilih && <ModalJadwal tgl={pilih} d={d} warna={warna} onTutup={() => setPilih(null)} onProduksi={setBuka} onBerubah={muat} />}
      {buka && <DetailProduksi slug={buka} onTutup={() => setBuka(null)} />}
    </div>
  )
}

const SusunRencana: React.FC<{ kanal: KanalJadwal[] }> = ({ kanal }) => {
  const [pesan, setPesan] = useState<string | null>(null)
  const susun = async (k: KanalJadwal) => {
    if (!confirm(`Minta tim menyusun rencana topik berikutnya untuk ${k.judul} sekarang?`)) return
    try { setPesan((await minta<{ pesan: string }>('/kalender/rencana', { kanal: k.id })).pesan) } catch (e) { setPesan((e as Error).message) }
  }
  return (
    <div className="pn-baris" style={{ flexDirection: 'column', alignItems: 'flex-end' }}>
      <div className="pn-baris">{kanal.map(k => <button key={k.id} className="pn-tombol kecil" onClick={() => susun(k)}><Ikon n="kalender" ukuran={15} />Susun rencana {k.judul}</button>)}</div>
      {pesan && <span className="pn-redup kecil">{pesan}</span>}
    </div>
  )
}

/** Ubah jadwal satu video (perubahan Bos menang atas rencana tim; versi bahasa lain mengikuti otomatis). */
const EditJadwal: React.FC<{ e: EntriJadwal; tgl: string; onSelesai: () => void }> = ({ e, tgl, onSelesai }) => {
  const [mode, setMode] = useState<'' | 'ganti' | 'tukar'>('')
  const [isi, setIsi] = useState({ judul: '', topik: '', catatan: '', ke: '' })
  const [sibuk, setSibuk] = useState(false)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const kirim = async (aksi: string, body: Record<string, string>) => {
    setSibuk(true); setPesan(null)
    try {
      const r = await minta<{ pesan: string }>(`/kalender/${aksi}`, { kanal: e.kanal, tanggal: tgl, ...body })
      setPesan({ ok: true, teks: r.pesan }); setMode(''); onSelesai()
    } catch (er) { setPesan({ ok: false, teks: (er as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <div>
      <div className="pn-edit-jadwal">
        <button className="pn-tombol kecil" disabled={sibuk} onClick={() => setMode(mode === 'ganti' ? '' : 'ganti')}><Ikon n="pensil" ukuran={15} />Ganti topik</button>
        <button className="pn-tombol kecil" disabled={sibuk} onClick={() => setMode(mode === 'tukar' ? '' : 'tukar')}><Ikon n="tukar" ukuran={15} />Tukar tanggal</button>
        {e.status !== 'dilewati' && <button className="pn-tombol kecil merah" disabled={sibuk}
          onClick={() => confirm(`Lewati ${e.kanal_judul} pada tanggal ini? Tidak ada produksi hari itu (versi bahasa lain ikut dilewati).`) && kirim('lewati', {})}>
          <Ikon n="lewati" ukuran={15} />Lewati</button>}
        {e.diubah && <button className="pn-tombol kecil datar" disabled={sibuk} onClick={() => kirim('batal', {})}><Ikon n="balik" ukuran={15} />Kembalikan ke rencana tim</button>}
      </div>
      {mode === 'ganti' && (
        <form className="pn-edit-form" onSubmit={ev => { ev.preventDefault(); kirim('ganti', { judul: isi.judul, topik: isi.topik, catatan: isi.catatan }) }}>
          <label className="pn-bidang"><span>Judul kerja baru</span><input value={isi.judul} onChange={x => setIsi(s => ({ ...s, judul: x.target.value }))} placeholder={e.judul ?? ''} /></label>
          <label className="pn-bidang"><span>Topik</span><input value={isi.topik} onChange={x => setIsi(s => ({ ...s, topik: x.target.value }))} placeholder="mis. Legenda Danau Toba" /></label>
          <label className="pn-bidang lebar"><span>Catatan untuk tim (opsional)</span><input value={isi.catatan} onChange={x => setIsi(s => ({ ...s, catatan: x.target.value }))} placeholder="mis. fokus versi Batak" /></label>
          <div className="pn-aksi lebar"><button className="pn-tombol hijau" disabled={sibuk || !(isi.judul || isi.topik)}>Simpan perubahan</button>
            <button type="button" className="pn-tombol datar" onClick={() => setMode('')}>Batal</button></div>
        </form>
      )}
      {mode === 'tukar' && (
        <form className="pn-edit-form" onSubmit={ev => { ev.preventDefault(); kirim('tukar', { ke: isi.ke }) }}>
          <label className="pn-bidang lebar"><span>Tukar dengan tanggal</span>
            <input type="date" value={isi.ke} min={new Date().toISOString().slice(0, 10)} onChange={x => setIsi(s => ({ ...s, ke: x.target.value }))} required /></label>
          <div className="pn-aksi lebar"><button className="pn-tombol hijau" disabled={sibuk || !isi.ke}>Tukar</button>
            <button type="button" className="pn-tombol datar" onClick={() => setMode('')}>Batal</button></div>
        </form>
      )}
      {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'} style={{ marginTop: 8 }}>{pesan.teks}</div>}
    </div>
  )
}

const ModalJadwal: React.FC<{ tgl: string; d: Kalender; warna: Record<string, string>; onTutup: () => void; onProduksi: (slug: string) => void; onBerubah: () => void }> = ({ tgl, d, warna, onTutup, onProduksi, onBerubah }) => {
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') onTutup() }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onTutup])
  const isi = d.hari[tgl] ?? []
  const tanpa = d.kanal.filter(k => !isi.some(e => e.kanal === k.id))
  const lalu = tgl < d.hari_ini
  const judul = new Date(`${tgl}T00:00:00`).toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  return (
    <div className="pn-modal-latar" onClick={onTutup}>
      <div className="pn-modal" role="dialog" aria-modal="true" aria-label={`Jadwal ${judul}`} onClick={e => e.stopPropagation()}>
        <button className="pn-tutup" onClick={onTutup} aria-label="Tutup">✕</button>
        <h2>{judul}{tgl === d.hari_ini && <Chip jenis="kuning">hari ini</Chip>}</h2>
        <p className="pn-redup">
          {isi.length} video · jam produksi tiap channel tertera di bawah{isi.length > 1 ? ' (satu channel per jam produksi; video panjang: Sabtu channel luar, Minggu channel Indonesia)' : ''}
        </p>
        <ol className="pn-urutan">
          {isi.map(e => { const [j, l] = STATUS_JADWAL[e.status] ?? ['abu', e.status]; return (
            <li key={e.kanal} style={{ borderLeftColor: warna[e.kanal] }}>
              <div className="pn-urutan-no" style={{ background: warna[e.kanal] }}>{e.urutan}</div>
              <div className="pn-urutan-isi">
                <div className="pn-baris"><b className="pn-urutan-kanal">{e.kanal_judul}</b><Chip jenis={j}>{l}</Chip>
                  {e.format && <Chip jenis={e.format === 'panjang' ? 'biru' : 'abu'}>{e.format === 'panjang' ? 'Video panjang' : 'Short'}</Chip>}</div>
                <div className="pn-urutan-waktu">
                  <span><Ikon n="jam" ukuran={15} /> Produksi <b>{jamWib(e.mulai)}–{jamWib(e.selesai)}</b>{e.perkiraan && <em> (perkiraan)</em>}</span>
                  <span><Ikon n="tayang" ukuran={15} /> Tayang <b>{jamWib(e.tayang)} WIB</b></span>
                </div>
                <h3>{e.judul ?? (e.otomatis ? 'Topik baru dipilih otomatis saat produksi' : 'Judul menyusul')}</h3>
                {e.otomatis && !e.judul && <p className="pn-redup kecil">Tim memilih topik yang belum pernah dibuat di channel mana pun, di jam produksinya.</p>}
                {e.judul_rencana && e.judul_rencana !== e.judul && <p className="pn-redup kecil">Rencana awal: {e.judul_rencana}</p>}
                {e.topik && <p><span className="pn-redup">Topik:</span> {e.topik}</p>}
                {e.risiko && <p><span className="pn-redup">Catatan risiko (Dimas):</span> {e.risiko}</p>}
                {e.musik && <p><span className="pn-redup">Musik:</span> {e.musik}</p>}
                {e.diubah && <p className="pn-diubah"><Ikon n="pensil" ukuran={14} /> Diubah {e.diubah.oleh}{e.diubah.catatan ? ` — ${e.diubah.catatan}` : ''}</p>}
                {e.bisa_ubah && <EditJadwal e={e} tgl={tgl} onSelesai={onBerubah} />}
                <div className="pn-aksi">
                  {e.slug && <button className="pn-tombol kecil" onClick={() => onProduksi(e.slug!)}>Lihat produksi</button>}
                  {e.youtube && <a className="pn-tombol kecil" href={e.youtube} target="_blank" rel="noreferrer">YouTube ↗{e.views != null ? ` · ${angka(e.views)} views` : ''}</a>}
                </div>
              </div>
            </li>) })}
        </ol>
        {tanpa.length > 0 && (
          <div className="pn-urutan-tanpa">
            <span className="pn-redup kecil">Tidak dijadwalkan hari ini:</span>
            {tanpa.map(k => <a key={k.id} className="pn-chip abu" href={`#/kinerja/${k.id}/profil`}><i style={{ background: warna[k.id] }} />{k.judul}
              <em>{k.status === 'aktif' ? 'bukan hari produksinya' : k.status === 'draf' ? 'masih draf' : 'dijeda'}</em></a>)}
          </div>
        )}
      </div>
    </div>
  )
}

// ===================================================================== Produksi
const DetailProduksi: React.FC<{ slug: string; onTutup: () => void }> = ({ slug, onTutup }) => {
  const [p, galat] = useData<Produksi>(`/produksi/${slug}`)
  const [tab, setTab] = useState<'naskah' | 'riset' | 'qa'>('naskah')
  return (
    <div className="pn-laci-latar" onClick={onTutup}>
      <aside className="pn-laci" onClick={e => e.stopPropagation()}>
        <button className="pn-tutup" onClick={onTutup} aria-label="Tutup">✕</button>
        {!p ? <Muat galat={galat} /> : <>
          <h2>{p.judul}</h2>
          <p className="pn-redup">{p.label} · {p.topik}</p>
          <Langkah p={p} />
          <div className="pn-laci-atas">
            <Video src={p.video} poster={p.thumb} youtube={p.youtube_embed} />
            <div className="pn-meta">
              <div><b>Durasi</b>{p.durasi ? `${Math.round(p.durasi)} dtk` : '-'}</div>
              <div><b>Suara</b>{p.mesin_suara ?? '-'}</div>
              <div><b>QC Laras</b>{p.qa ?? '-'}</div>
              <div><b>Keputusan</b>{p.keputusan ?? 'belum'}</div>
              <div><b>Jadwal</b>{waktu(p.jadwal)}</div>
              {p.youtube && <div><b>YouTube</b><a href={p.youtube.url} target="_blank" rel="noreferrer">{p.youtube.status} · {angka(p.youtube.views)} views ↗</a></div>}
              {p.instagram && <div><b>Instagram</b><InstagramVideo slug={p.slug} ig={p.instagram} lengkap /></div>}
              {p.facebook && <div><b>Facebook</b><InstagramVideo slug={p.slug} ig={p.facebook} lengkap fb /></div>}
            </div>
          </div>
          <div className="pn-tab">
            {(['naskah', 'riset', 'qa'] as const).map(t => <button key={t} className={tab === t ? 'aktif' : ''} onClick={() => setTab(t)}>{t === 'qa' ? 'Laporan QC' : t === 'riset' ? 'Paket riset' : 'Naskah'}</button>)}
          </div>
          <pre className="pn-pre">{tab === 'naskah' ? p.naskah : tab === 'riset' ? p.riset : p.qa_laporan || 'Belum ada laporan QC.'}</pre>
        </>}
      </aside>
    </div>
  )
}

// ===================================================================== Kendali produksi (hari ini)
interface KendaliKanal {
  kanal: string; nama: string; jenis: string; utama: boolean; status: string; keterangan: string; slug: string | null; judul: string | null
  selesai: Record<string, boolean> | null; tahap: string | null; thumb: string | null; log: string
  bisa: { mulai: boolean; hentikan: boolean; ulang: boolean }
}
const STATUS_KENDALI: Record<string, [string, string]> = {
  berjalan: ['biru', 'Sedang dikerjakan'], menunggu: ['kuning', 'Menunggu'], menunggu_bos: ['kuning', 'Menunggu persetujuan'],
  selesai: ['hijau', 'Selesai'], terhenti: ['merah', 'Terhenti'], dilewati: ['abu', 'Dilewati'], belum: ['abu', 'Belum mulai'],
}
const TAHAP_ULANG: [string, string][] = [['naskah', 'Naskah'], ['suara', 'Suara'], ['animasi', 'Animasi'], ['qc', 'QC']]

const KartuKendali: React.FC<{ k: KendaliKanal; onBerubah: () => void }> = ({ k, onBerubah }) => {
  const [sibuk, setSibuk] = useState(false)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const [log, setLog] = useState(false)
  const [dari, setDari] = useState('suara')
  const [j, l] = STATUS_KENDALI[k.status] ?? ['abu', k.status]
  const aksi = async (nama: string, tanya: string, body: Record<string, string> = {}) => {
    if (tanya && !confirm(tanya)) return
    setSibuk(true); setPesan(null)
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>(`/kendali/${nama}`, { kanal: k.kanal, ...body })).pesan }); setTimeout(onBerubah, 1500) }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <article className={`pn-kartu pn-kendali ${k.status}`}>
      <div className="pn-kendali-atas">
        <div>
          <b className="pn-kendali-nama">{k.nama}</b>
          <span className="pn-redup kecil">{k.jenis === 'turunan' ? 'Versi bahasa lain' : k.utama ? 'Channel utama' : 'Channel'}</span>
        </div>
        <Chip jenis={j}>{k.status === 'berjalan' && <span className="pn-denyut" aria-hidden="true" />}{l}</Chip>
      </div>
      {k.judul && <p className="pn-kendali-judul">{k.judul}</p>}
      <p className="pn-redup">{k.keterangan}</p>
      {k.selesai && <Langkah p={{ selesai: k.selesai, tahap: k.tahap ?? '' } as Produksi} />}
      <div className="pn-aksi">
        {k.bisa.mulai && <button className="pn-tombol hijau" disabled={sibuk} onClick={() => aksi('mulai', '')}>
          <Ikon n="main" ukuran={16} />{k.slug ? 'Lanjutkan' : 'Mulai sekarang'}</button>}
        {k.bisa.hentikan && <button className="pn-tombol merah" disabled={sibuk}
          onClick={() => aksi('hentikan', `Hentikan produksi ${k.nama} sekarang? Bisa dilanjutkan lagi dari tahap terakhir.`)}><Ikon n="henti" ukuran={16} />Hentikan</button>}
        {k.bisa.ulang && k.slug && <span className="pn-ulang">
          <select className="pn-pilih" value={dari} onChange={e => setDari(e.target.value)} aria-label="Ulang dari tahap">
            {TAHAP_ULANG.map(([v, t]) => <option key={v} value={v}>Ulang dari {t}</option>)}</select>
          <button className="pn-tombol" disabled={sibuk} onClick={() => aksi('ulang', `Ulang ${k.nama} dari tahap ${dari}? Hasil tahap itu dan sesudahnya dibuat ulang.`, { slug: k.slug!, tahap: dari })}>
            <Ikon n="balik" ukuran={16} />Ulang</button>
        </span>}
        {k.log && <button className="pn-tombol datar" onClick={() => setLog(!log)}><Ikon n="jurnal" ukuran={16} />{log ? 'Tutup log' : 'Lihat log'}</button>}
      </div>
      {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
      {log && <pre className="pn-pre gelap kecil">{k.log}</pre>}
    </article>
  )
}

const KendaliHariIni: React.FC = () => {
  const [d, galat, muat] = useData<KendaliKanal[]>('/kendali', 5000)
  if (!d) return <Muat galat={galat} />
  if (!d.length) return <div className="pn-kartu pn-kosong">Tidak ada channel yang dijadwalkan hari ini.</div>
  return <div className="pn-kendali-grid">{d.map(k => <KartuKendali key={k.kanal} k={k} onBerubah={muat} />)}</div>
}

const HalProduksi: React.FC = () => {
  const [daftar, galat] = useData<Produksi[]>('/produksi', 15000)
  const [buka, setBuka] = useState<string | null>(null)
  if (!daftar) return <div className="pn-isi"><Kepala judul="Semua video" /><Muat galat={galat} /></div>
  return (
    <div className="pn-isi">
      <Kepala judul="Semua video" sub="Produksi hari ini di atas, lalu semua video: sedang dibuat, menunggu, dan sudah tayang." />
      <h3 className="pn-sub" style={{ marginTop: 0 }}>Hari ini</h3>
      <KendaliHariIni />
      <h3 className="pn-sub">Semua produksi <span className="pn-redup">({daftar.length}) · klik kartu untuk video, naskah, riset &amp; QC</span></h3>
      <div className="pn-grid">
        {daftar.map(p => { const [j, l] = statusVideo(p); return (
          <button key={p.slug} className="pn-kartu pn-prod" onClick={() => setBuka(p.slug)}>
            <div className="pn-thumb">{p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : <span>▶</span>}</div>
            <div className="pn-prod-isi">
              <div className="pn-baris"><Chip jenis={j}>{l}</Chip>{p.youtube && <Chip>{angka(p.youtube.views)} views</Chip>}
                {p.instagram && <Chip jenis={IG_CHIP[p.instagram.status]?.[0]}>{IG_CHIP[p.instagram.status]?.[1]}</Chip>}
                {p.facebook && <Chip jenis={FB_CHIP[p.facebook.status]?.[0]}>{FB_CHIP[p.facebook.status]?.[1]}</Chip>}</div>
              <h3>{p.judul}</h3>
              <p className="pn-redup">{p.label ?? p.slug}</p>
              <Langkah p={p} />
            </div>
          </button>) })}
      </div>
      {buka && <DetailProduksi slug={buka} onTutup={() => setBuka(null)} />}
    </div>
  )
}

// ===================================================================== Kinerja (kartu channel → detail per video)
interface Kanal {
  id: string; judul?: string; handle?: string | null; deskripsi?: string; foto?: string | null; banner?: string | null
  negara?: string | null; dibuat?: string | null; statistik?: Record<string, number>; views28?: [string, number][] | null
  utama: boolean; produksi?: number; galat?: string; ditambahkan?: string; analitik?: { pesan: string; url: string | null }
  profil?: { status: string; jenis: string; bahasa: string; urutan: number; jam_tayang: string; hari: string[]; negara: string }
}
interface VideoKanal { id: string; judul: string; terbit?: string; url: string; thumb?: string | null; durasi: number; status?: string; publish_at?: string | null; views: number; likes: number; comments: number; slug?: string | null }
interface DetailKanal extends Omit<Kanal, 'profil'> { video: VideoKanal[]; profil: Profil; pilihan_induk: { id: string; nama: string }[] }

/** Sub-alamat setelah nama halaman: #/kinerja/<id> → "<id>". */
function useSub(): string {
  const baca = () => location.hash.replace(/^#\/?/, '').split('/').slice(1).join('/')
  const [sub, setSub] = useState(baca)
  useEffect(() => {
    const ubah = () => setSub(baca())
    window.addEventListener('hashchange', ubah)
    return () => window.removeEventListener('hashchange', ubah)
  }, [])
  return sub
}

/** Pesan hasil login Google (?hubung=ok|galat&pesan=…) — dibaca sekali lalu dibersihkan dari alamat. */
function usePesanHubung(): string | null {
  const [pesan] = useState(() => {
    const q = new URLSearchParams(location.search)
    if (!q.get('hubung')) return null
    history.replaceState(null, '', location.pathname + location.hash)
    return `${q.get('hubung') === 'ok' ? '✅' : '⚠️'} ${q.get('pesan') ?? ''}`
  })
  return pesan
}

async function hubungkanKanal(setPesan: (s: string) => void) {
  try {
    const r = await minta<{ url: string }>('/kanal/hubungkan', {})
    location.href = r.url
  } catch (e) { setPesan(`⚠️ ${(e as Error).message}`) }
}

// Channel tanpa YouTube (perubahan pemilik): video yang disetujui disimpan ke folder Desktop\Video Kantor AI.
async function buatKanalLokal(setPesan: (s: string) => void) {
  const nama = window.prompt('Nama channel baru (tanpa YouTube).\nVideo yang Bos setujui akan disimpan ke folder Desktop\\Video Kantor AI\\<nama channel>, lalu diunggah sendiri ke TikTok/Instagram/dll.')
  if (!nama || !nama.trim()) return
  try {
    const r = await minta<{ id: string; pesan: string }>('/kanal/lokal', { nama: nama.trim() })
    setPesan(`✅ ${r.pesan}`)
    location.hash = `/kinerja/${r.id}/profil`
  } catch (e) { setPesan(`⚠️ ${(e as Error).message}`) }
}

const Garis: React.FC<{ data?: [string, number][] | null; tinggi?: number; analitik?: Kanal['analitik'] }> = ({ data, tinggi = 34, analitik }) => {
  if (analitik) return <div className="pn-garis-kosong" style={{ height: tinggi }}>{analitik.url
    ? <a href={analitik.url} target="_blank" rel="noreferrer" onClick={e => e.stopPropagation()}>{analitik.pesan} — aktifkan ↗</a> : analitik.pesan}</div>
  if (!data || data.length < 2) return <div className="pn-garis-kosong" style={{ height: tinggi }}>data 28 hari belum tersedia</div>
  const maks = Math.max(1, ...data.map(d => d[1]))
  const titik = data.map((d, i) => `${(i / (data.length - 1)) * 100},${tinggi - (d[1] / maks) * (tinggi - 3) - 1.5}`).join(' ')
  return (
    <svg className="pn-garis" viewBox={`0 0 100 ${tinggi}`} preserveAspectRatio="none" style={{ height: tinggi }} role="img"
      aria-label={`Views 28 hari: ${angka(data.reduce((a, d) => a + d[1], 0))}`}>
      <polyline points={`0,${tinggi} ${titik} 100,${tinggi}`} className="isi" />
      <polyline points={titik} className="tepi" />
    </svg>
  )
}

const Foto: React.FC<{ src?: string | null; besar?: boolean }> = ({ src, besar }) =>
  <div className={`pn-kanal-foto${besar ? ' besar' : ''}`}>{src ? <img src={src} alt="" referrerPolicy="no-referrer" /> : <span>▶</span>}</div>

// Gambar YouTube (yt3.googleusercontent) ditolak bila ada Referer → pakai <img referrerPolicy="no-referrer">, bukan background CSS.
const Banner: React.FC<{ src?: string | null; tinggi?: number }> = ({ src, tinggi = 64 }) =>
  <div className="pn-kanal-banner" style={{ height: tinggi }}>
    {src && <img src={`${src}=w1060-fcrop64=1,00005a57ffffa5a8-k-c0xffffffff-no-nd-rj`} alt="" referrerPolicy="no-referrer" />}
  </div>

const durasi = (d: number) => `${Math.floor(d / 60)}:${String(d % 60).padStart(2, '0')}`

const HalKinerja: React.FC = () => {
  const [id, tab] = useSub().split('/')
  return id ? <DetailKanalHal id={id} tab={tab === 'profil' ? 'profil' : 'performa'} /> : <DaftarKanal />
}

const DaftarKanal: React.FC = () => {
  const [d, galat] = useData<Kanal[]>('/kanal', 120000)
  const awal = usePesanHubung()
  const [pesan, setPesan] = useState<string | null>(awal)
  if (!d) return <div className="pn-isi"><Kepala judul="Channel" /><Muat galat={galat} /></div>
  const total = d.reduce((a, k) => ({ sub: a.sub + (k.statistik?.subscriberCount ?? 0), views: a.views + (k.statistik?.viewCount ?? 0), video: a.video + (k.statistik?.videoCount ?? 0) }), { sub: 0, views: 0, video: 0 })
  return (
    <div className="pn-isi">
      <Kepala judul="Channel" sub={`${d.length} channel · klik kartu untuk mengatur channel (aktif/jeda, jadwal, gaya, Instagram & Facebook) dan melihat kinerjanya`} />
      {pesan && <div className="pn-info">{pesan}</div>}
      {d.length > 1 && <div className="pn-statistik">
        {([['Subscriber (semua channel)', total.sub], ['Total views', total.views], ['Video', total.video]] as [string, number][]).map(([l, n]) =>
          <div key={l} className="pn-kartu pn-angka"><b>{angka(n)}</b><span>{l}</span></div>)}
      </div>}
      <div className="pn-kanal-grid">
        {d.map(k => {
          const v28 = k.views28?.reduce((a, x) => a + x[1], 0)
          return (
            <button key={k.id} className="pn-kartu pn-kanal" onClick={() => { location.hash = `/kinerja/${k.id}${k.profil?.status === 'draf' ? '/profil' : ''}` }}>
              <Banner src={k.banner} />
              <div className="pn-kanal-isi">
                <div className="pn-kanal-kepala">
                  <Foto src={k.foto} />
                  <div className="pn-kanal-nama">
                    <b>{k.judul ?? k.id}</b>
                    <span>{k.handle ?? k.id}</span>
                  </div>
                  {k.profil && <Chip jenis={STATUS_PROFIL[k.profil.status]?.[0]}>{STATUS_PROFIL[k.profil.status]?.[1]}</Chip>}
                  {k.utama && <Chip jenis="kuning">utama</Chip>}
                </div>
                {k.galat ? <div className="pn-galat">⚠️ {k.galat}</div> : <p className="pn-kanal-desk">{k.deskripsi || 'Belum ada deskripsi channel.'}</p>}
                <div className="pn-kanal-angka">
                  <div><b>{angka(k.statistik?.subscriberCount)}</b><span>subscriber</span></div>
                  <div><b>{angka(k.statistik?.viewCount)}</b><span>views</span></div>
                  <div><b>{angka(k.statistik?.videoCount)}</b><span>video</span></div>
                </div>
                <div className="pn-kanal-tren">
                  <div className="pn-baris"><span className="pn-redup">Views 28 hari</span><b>{v28 === undefined ? '-' : angka(v28)}</b></div>
                  <Garis data={k.views28} analitik={k.analitik && { ...k.analitik, url: null }} />
                </div>
                {k.profil && <div className="pn-kanal-jadwal">
                  {k.profil.status === 'draf' ? <span>📝 Draf — klik untuk mengisi profil & jadwal</span>
                    : <span>🗓 {k.profil.hari.length === 7 ? 'Setiap hari' : k.profil.hari.join(', ') || '-'} · tayang {k.profil.jam_tayang} WIB · urutan {k.profil.urutan}</span>}
                  <span>🎯 {k.profil.negara} · {k.profil.bahasa === 'en' ? 'English' : 'Indonesia'}{k.profil.jenis === 'turunan' ? ' · turunan' : ''}</span>
                </div>}
                <div className="pn-baris">{!!k.produksi && <Chip jenis="biru">{k.produksi} video buatan kantor</Chip>}{k.negara && <Chip>{k.negara}</Chip>}</div>
              </div>
            </button>
          )
        })}
        <button className="pn-kartu pn-kanal tambah" onClick={() => hubungkanKanal(setPesan)}>
          <span className="pn-kanal-plus">＋</span>
          <b>Hubungkan channel</b>
          <span className="pn-redup">Login Google lalu pilih channel. Satu akun Google bisa punya beberapa channel (Brand Account).</span>
        </button>
        <button className="pn-kartu pn-kanal tambah" onClick={() => buatKanalLokal(setPesan)}>
          <span className="pn-kanal-plus">＋</span>
          <b>Channel tanpa YouTube</b>
          <span className="pn-redup">Tim tetap membuat video; setelah disetujui, video + caption disimpan ke folder Desktop\Video Kantor AI untuk diunggah sendiri.</span>
        </button>
      </div>
    </div>
  )
}

const DetailKanalHal: React.FC<{ id: string; tab: 'performa' | 'profil' }> = ({ id, tab }) => {
  const [k, galat, muat] = useData<DetailKanal>(`/kanal/${id}`, 120000)
  const [urut, setUrut] = useState<'baru' | 'views'>('baru')
  const [buka, setBuka] = useState<string | null>(null)
  const kembali = <button className="pn-tombol" onClick={() => { location.hash = '/kinerja' }}>← Semua channel</button>
  if (!k) return <div className="pn-isi"><Kepala judul="Channel" kanan={kembali} /><Muat galat={galat} /></div>
  const vids = [...k.video].sort((a, b) => urut === 'views' ? b.views - a.views : 0)
  const maks = Math.max(1, ...k.video.map(v => v.views))
  const v28 = k.views28?.reduce((a, x) => a + x[1], 0)
  const kartu: [string, number | undefined][] = [
    ['Subscriber', k.statistik?.subscriberCount], ['Total views', k.statistik?.viewCount], ['Video', k.statistik?.videoCount],
    ['Views 28 hari', v28], ['Like (50 video terakhir)', k.video.reduce((a, v) => a + v.likes, 0)],
  ]
  return (
    <div className="pn-isi">
      <div className="pn-baris pn-kanal-nav">{kembali}<a className="pn-tombol" href={`https://youtube.com/channel/${k.id}`} target="_blank" rel="noreferrer">Buka di YouTube ↗</a></div>
      <div className="pn-kartu pn-kanal-header">
        <Banner src={k.banner} tinggi={120} />
        <div className="pn-kanal-isi">
          <div className="pn-kanal-kepala">
            <Foto src={k.foto} besar />
            <div className="pn-kanal-nama"><b>{k.judul ?? k.id}</b><span>{k.handle ?? k.id}{k.dibuat ? ` · sejak ${new Date(k.dibuat).toLocaleDateString('id-ID', { month: 'long', year: 'numeric' })}` : ''}</span></div>
            <Chip jenis={STATUS_PROFIL[k.profil.status][0]}>{STATUS_PROFIL[k.profil.status][1]}</Chip>
            {k.utama && <Chip jenis="kuning">channel utama</Chip>}
          </div>
          {k.galat && <div className="pn-galat">⚠️ {k.galat}</div>}
          {k.deskripsi && tab === 'performa' && <p className="pn-kanal-desk penuh">{k.deskripsi}</p>}
        </div>
      </div>
      <div className="pn-tab" role="tablist">
        <button role="tab" aria-selected={tab === 'performa'} className={tab === 'performa' ? 'aktif' : ''} onClick={() => { location.hash = `/kinerja/${id}` }}><Ikon n="grafik" ukuran={16} />Performa</button>
        <button role="tab" aria-selected={tab === 'profil'} className={tab === 'profil' ? 'aktif' : ''} onClick={() => { location.hash = `/kinerja/${id}/profil` }}><Ikon n="atur" ukuran={16} />Profil & Jadwal</button>
      </div>
      {tab === 'profil' ? <FormProfil awal={k.profil} pilihanInduk={k.pilihan_induk} onTersimpan={muat} /> : <>
      <div className="pn-statistik">{kartu.map(([l, n]) => <div key={l} className="pn-kartu pn-angka"><b>{n === undefined ? '-' : angka(n)}</b><span>{l}</span></div>)}</div>
      <div className="pn-kartu"><h3>Views harian · 28 hari terakhir</h3><Garis data={k.views28} tinggi={80} analitik={k.analitik} /></div>
      <div className="pn-baris pn-kanal-nav">
        <h3 className="pn-sub" style={{ margin: 0 }}>{k.video.length} video terbaru</h3>
        <select className="pn-pilih" value={urut} onChange={e => setUrut(e.target.value as 'baru' | 'views')} aria-label="Urutkan video">
          <option value="baru">Terbaru</option><option value="views">Views terbanyak</option>
        </select>
      </div>
      {vids.length === 0 ? <div className="pn-kartu pn-kosong">Belum ada video di channel ini.</div> : (
        <div className="pn-tabel-wadah"><table className="pn-tabel pn-tabel-video">
          <thead><tr><th>Video</th><th>Status</th><th>Views</th><th className="lebar">Sebaran</th><th>Like</th><th>Komentar</th><th>Kantor</th></tr></thead>
          <tbody>{vids.map(v => (
            <tr key={v.id}>
              <td><a className="pn-vid" href={v.url} target="_blank" rel="noreferrer">
                {v.thumb ? <img src={v.thumb} alt="" loading="lazy" referrerPolicy="no-referrer" /> : <span />}
                <span><b>{v.judul}</b><small>{waktu(v.publish_at ?? v.terbit)} · {durasi(v.durasi)}</small></span>
              </a></td>
              <td><Chip jenis={v.status === 'public' ? 'hijau' : v.publish_at ? 'biru' : 'abu'}>{v.status === 'public' ? 'Tayang' : v.publish_at ? 'Terjadwal' : v.status}</Chip></td>
              <td>{angka(v.views)}</td>
              <td className="lebar"><div className="pn-bar"><i style={{ width: `${(v.views / maks) * 100}%` }} /></div></td>
              <td>{angka(v.likes)}</td><td>{angka(v.comments)}</td>
              <td>{v.slug ? <button className="pn-tombol kecil" onClick={() => setBuka(v.slug!)}>Produksi</button> : <span className="pn-redup">-</span>}</td>
            </tr>))}</tbody>
        </table></div>
      )}
      </>}
      {buka && <DetailProduksi slug={buka} onTutup={() => setBuka(null)} />}
    </div>
  )
}

// ===================================================================== Profil Channel (brief + jadwal yang dibaca seluruh tim)
interface Profil {
  id: string; nama: string; status: 'draf' | 'aktif' | 'jeda'; jenis: 'baru' | 'turunan'; induk: string | null; bahasa: 'id' | 'en'
  target: { negara: string; zona: string; penonton: string }
  konten: { niche: string; format: string; durasi: string; gaya_cerita: string; gaya_visual: string; hindari: string; brief: string; mesin: string; gaya_studio: string; gaya_animasi?: string }
  suara: { mesin: string; voice: string; catatan: string }
  jadwal: { hari: string[]; jam_tayang: string; jam_produksi: string; urutan: number; persetujuan: string }
  riset_jam: { rekomendasi: string | null; jam_lokal: string | null; alasan: string; oleh: string | null; tanggal: string | null }
  instagram: { akun: string | null; aktif: boolean; waktu: 'jam_tayang' | 'setelah_setuju'; aktif_sejak?: string | null }
  facebook?: { akun: string | null; aktif: boolean; waktu: 'jam_tayang' | 'setelah_setuju'; aktif_sejak?: string | null }
  diubah?: string; diubah_oleh?: string
}
const HARI_ID: [string, string][] = [['sen', 'Sen'], ['sel', 'Sel'], ['rab', 'Rab'], ['kam', 'Kam'], ['jum', 'Jum'], ['sab', 'Sab'], ['min', 'Min']]
const ZONA: [string, string][] = [
  ['Asia/Jakarta', 'Indonesia (WIB)'], ['America/New_York', 'AS Timur (New York)'], ['America/Chicago', 'AS Tengah (Chicago)'],
  ['America/Los_Angeles', 'AS Barat (Los Angeles)'], ['Europe/London', 'Inggris (London)'], ['Europe/Berlin', 'Eropa Tengah'],
  ['Asia/Kolkata', 'India'], ['Asia/Manila', 'Filipina'], ['Asia/Singapore', 'Singapura/Malaysia'], ['Australia/Sydney', 'Australia (Sydney)'],
]
const STATUS_PROFIL: Record<string, [string, string, string]> = {
  draf: ['abu', 'Draf', 'Tim belum mengerjakan apa pun untuk channel ini.'],
  aktif: ['hijau', 'Aktif', 'Masuk rencana mingguan & produksi harian sesuai jadwal.'],
  jeda: ['kuning', 'Jeda', 'Sementara tidak diproduksi; profil tetap tersimpan.'],
}

/** Jam WIB → jam di zona penonton (mis. "06:00 WIB" → "19:00 EDT"). */
const jamDiZona = (jamWib: string, zona: string) => {
  try {
    const hari = new Date().toISOString().slice(0, 10)
    return new Date(`${hari}T${jamWib}:00+07:00`).toLocaleTimeString('id-ID', { timeZone: zona, hour: '2-digit', minute: '2-digit', timeZoneName: 'short' })
  } catch { return '' }
}

/** Ratakan objek profil jadi {"jadwal.jam_tayang": "06:00", ...} untuk membandingkan perubahan. */
const rata = (p: Profil): Record<string, unknown> => {
  const out: Record<string, unknown> = { status: p.status, jenis: p.jenis, induk: p.induk ?? '', bahasa: p.bahasa }
  for (const bag of ['target', 'konten', 'suara', 'jadwal'] as const)
    for (const [k, v] of Object.entries(p[bag])) out[`${bag}.${k}`] = Array.isArray(v) ? v.join(',') : v
  const ig = p.instagram ?? { akun: null, aktif: false, waktu: 'jam_tayang' }
  out['instagram.akun'] = ig.akun ?? ''; out['instagram.aktif'] = !!ig.aktif; out['instagram.waktu'] = ig.waktu
  const fb = p.facebook ?? { akun: null, aktif: false, waktu: 'jam_tayang' }
  out['facebook.akun'] = fb.akun ?? ''; out['facebook.aktif'] = !!fb.aktif; out['facebook.waktu'] = fb.waktu
  return out
}

const Bidang: React.FC<{ label: string; ket?: string; lebar?: boolean; children: React.ReactNode }> = ({ label, ket, lebar, children }) => (
  <label className={`pn-bidang${lebar ? ' lebar' : ''}`}><span>{label}</span>{children}{ket && <small>{ket}</small>}</label>
)

const FormProfil: React.FC<{ awal: Profil; pilihanInduk: { id: string; nama: string }[]; onTersimpan: () => void }> = ({ awal, pilihanInduk, onTersimpan }) => {
  const [p, setP] = useState<Profil>(awal)
  const [sibuk, setSibuk] = useState(false)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  useEffect(() => { setP(awal) }, [awal])
  const [igSt] = useData<IgStatus>('/instagram')
  const [fbSt] = useData<FbStatus>('/facebook')
  const ubah = <B extends 'target' | 'konten' | 'suara' | 'jadwal' | 'instagram'>(bag: B, k: keyof Profil[B], v: unknown) =>
    setP(x => ({ ...x, [bag]: { ...x[bag], [k]: v } }))
  const ubahFb = (perubahan: Partial<NonNullable<Profil['facebook']>>) =>
    setP(x => ({ ...x, facebook: { akun: null, aktif: false, waktu: 'jam_tayang', ...x.facebook, ...perubahan } }))
  const a = rata(awal), b = rata(p)
  const beda = Object.fromEntries(Object.entries(b).filter(([k, v]) => String(v) !== String(a[k])))
  const simpan = async (tambahan?: Record<string, unknown>) => {
    const perubahan = { ...beda, ...(tambahan ?? {}) }
    if (!Object.keys(perubahan).length) return
    setSibuk(true); setPesan(null)
    try {
      const r = await minta<{ pesan: string }>(`/kanal/${awal.id}/profil`, { perubahan })
      setPesan({ ok: true, teks: r.pesan }); onTersimpan()
    } catch (e) { setPesan({ ok: false, teks: (e as Error).message }) } finally { setSibuk(false) }
  }
  const risetJam = async () => {
    setSibuk(true); setPesan(null)
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>(`/kanal/${awal.id}/riset-jam`, {})).pesan }) }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) } finally { setSibuk(false) }
  }
  const r = p.riset_jam
  const setiapHari = p.jadwal.hari.length === 7
  return (
    <div className="pn-profil">
      <div className="pn-info"><Ikon n="info" />Semua isian ini juga bisa diperintahkan ke Raka dengan bahasa biasa, mis. <i>"Raka, aktifkan channel ini tiap hari jam 7 pagi"</i>. Tim membaca profil ini sebelum merencanakan &amp; memproduksi.</div>

      <details className="pn-bagian" open>
        <summary><span className="judul">Status</span><span className="ringkas">{STATUS_PROFIL[p.status][1]}</span></summary>
        <div className="isi">
          <div className="pn-segmen" role="radiogroup" aria-label="Status channel">
            {(['draf', 'aktif', 'jeda'] as const).map(s => (
              <button key={s} type="button" role="radio" aria-checked={p.status === s} className={p.status === s ? `pilih ${s}` : ''}
                onClick={() => setP(x => ({ ...x, status: s }))}>{STATUS_PROFIL[s][1]}</button>))}
          </div>
          <p className="pn-redup">{STATUS_PROFIL[p.status][2]}</p>
        </div>
      </details>

      <details className="pn-bagian" open>
        <summary><span className="judul">Jadwal &amp; produksi</span>
          <span className="ringkas">{setiapHari ? 'Setiap hari' : p.jadwal.hari.join(', ') || '—'} · {p.jenis === 'turunan' ? 'setelah induk' : `produksi ${p.jadwal.jam_produksi}`} · tayang {p.jadwal.jam_tayang} WIB</span></summary>
        <div className="isi">
          <div className="pn-bidang-grid">
            <Bidang label="Hari produksi & tayang" lebar>
              <div className="pn-hari">
                <button type="button" className={setiapHari ? 'pilih' : ''} onClick={() => ubah('jadwal', 'hari', setiapHari ? [] : HARI_ID.map(h => h[0]))}>Setiap hari</button>
                {HARI_ID.map(([h, l]) => (
                  <button key={h} type="button" aria-pressed={p.jadwal.hari.includes(h)} className={p.jadwal.hari.includes(h) ? 'pilih' : ''}
                    onClick={() => ubah('jadwal', 'hari', p.jadwal.hari.includes(h) ? p.jadwal.hari.filter(x => x !== h) : HARI_ID.map(x => x[0]).filter(x => x === h || p.jadwal.hari.includes(x)))}>{l}</button>))}
              </div>
            </Bidang>
            {p.jenis === 'baru' && <Bidang label="Jam mulai produksi (WIB)" ket="Tim mulai mengerjakan video channel ini pada jam ini">
              <input type="time" step={3600} value={p.jadwal.jam_produksi} onChange={e => ubah('jadwal', 'jam_produksi', e.target.value.slice(0, 2) + ':00')} />
            </Bidang>}
            <Bidang label="Jam tayang (WIB)" ket={p.target.zona !== 'Asia/Jakarta' ? `= ${jamDiZona(p.jadwal.jam_tayang, p.target.zona)} di ${p.target.negara || 'zona penonton'}` : undefined}>
              <input type="time" value={p.jadwal.jam_tayang} onChange={e => ubah('jadwal', 'jam_tayang', e.target.value)} />
            </Bidang>
            <Bidang label="Persetujuan Bos">
              <select value={p.jadwal.persetujuan} onChange={e => ubah('jadwal', 'persetujuan', e.target.value)}>
                <option value="terpisah">Disetujui terpisah untuk channel ini</option>
                {p.jenis === 'turunan' && <option value="ikut_induk">Ikut persetujuan channel induk</option>}
              </select>
            </Bidang>
            <Bidang label="Urutan" ket="Bila beberapa channel di jam yang sama: 1 dikerjakan pertama">
              <input type="number" min={1} max={99} value={p.jadwal.urutan} onChange={e => ubah('jadwal', 'urutan', Number(e.target.value))} />
            </Bidang>
          </div>
          <div className="pn-riset-jam">
            <div>
              <b>Riset jam tayang</b>
              {r.rekomendasi
                ? <p><span className="pn-jam">{r.rekomendasi} WIB</span>{r.jam_lokal && <> · {r.jam_lokal}</>} <span className="pn-redup kecil">— {r.oleh}, {r.tanggal}</span><br />{r.alasan}</p>
                : <p className="pn-redup">Belum ada. Tari bisa meriset kapan penonton {p.target.negara || 'target'} paling aktif menonton Shorts.</p>}
            </div>
            <div className="pn-aksi">
              <button type="button" className="pn-tombol" disabled={sibuk} onClick={risetJam}><Ikon n="cari" ukuran={16} />Minta Tari riset</button>
              {r.rekomendasi && r.rekomendasi !== p.jadwal.jam_tayang &&
                <button type="button" className="pn-tombol" onClick={() => ubah('jadwal', 'jam_tayang', r.rekomendasi!)}>Pakai {r.rekomendasi}</button>}
            </div>
          </div>
        </div>
      </details>

      <details className="pn-bagian">
        <summary><span className="judul">Jenis &amp; penonton</span>
          <span className="ringkas">{p.jenis === 'turunan' ? `Versi ${p.bahasa === 'en' ? 'Inggris' : 'Indonesia'} dari ${pilihanInduk.find(c => c.id === p.induk)?.nama ?? '—'}` : 'Konten baru'} · {p.target.negara}</span></summary>
        <div className="isi"><div className="pn-bidang-grid">
          <Bidang label="Jenis channel">
            <select value={p.jenis} onChange={e => setP(x => ({ ...x, jenis: e.target.value as Profil['jenis'] }))}>
              <option value="baru">Konten baru (topik sendiri)</option><option value="turunan">Versi bahasa lain dari channel lain</option>
            </select>
          </Bidang>
          {p.jenis === 'turunan' && <Bidang label="Channel induk" ket="Topik & gambar mengikuti induk; naskah diadaptasi">
            <select value={p.induk ?? ''} onChange={e => setP(x => ({ ...x, induk: e.target.value || null }))}>
              <option value="">— pilih —</option>{pilihanInduk.map(c => <option key={c.id} value={c.id}>{c.nama}</option>)}
            </select>
          </Bidang>}
          <Bidang label="Bahasa narasi">
            <select value={p.bahasa} onChange={e => setP(x => ({ ...x, bahasa: e.target.value as Profil['bahasa'] }))}>
              <option value="id">Indonesia</option><option value="en">English</option>
            </select>
          </Bidang>
          <Bidang label="Negara target"><input value={p.target.negara} onChange={e => ubah('target', 'negara', e.target.value)} placeholder="mis. Amerika Serikat" /></Bidang>
          <Bidang label="Zona waktu penonton" ket="Untuk menghitung jam tayang lokal">
            <select value={p.target.zona} onChange={e => ubah('target', 'zona', e.target.value)}>
              {!ZONA.some(z => z[0] === p.target.zona) && <option value={p.target.zona}>{p.target.zona}</option>}
              {ZONA.map(([z, l]) => <option key={z} value={z}>{l}</option>)}
            </select>
          </Bidang>
          <Bidang label="Penonton" lebar><input value={p.target.penonton} onChange={e => ubah('target', 'penonton', e.target.value)} placeholder="mis. dewasa muda 18–34" /></Bidang>
        </div></div>
      </details>

      <details className="pn-bagian">
        <summary><span className="judul">Isi &amp; gaya video</span>
          <span className="ringkas">{p.konten.gaya_animasi === '25d' ? '2.5D (latar 3D + stickman)' : p.jenis === 'turunan' && !p.konten.gaya_animasi ? 'Jenis animasi ikut induk' : 'Kartun 2D stickman'} · {p.konten.durasi}</span></summary>
        <div className="isi"><div className="pn-bidang-grid">
          <Bidang label="Jenis animasi" lebar ket="2.5D: ruangan & benda digambar 3D, tokoh tetap stickman 2D. Render ± 2–3× lebih lama dari kartun 2D">
            <select value={p.konten.gaya_animasi ?? ''} onChange={e => ubah('konten', 'gaya_animasi', e.target.value)}>
              <option value="">{p.jenis === 'turunan' ? 'Ikut channel induk' : 'Kartun 2D stickman (bawaan)'}</option>
              <option value="kartun">Kartun 2D stickman</option>
              <option value="25d">2.5D — latar &amp; benda 3D, tokoh stickman 2D</option>
            </select>
          </Bidang>
          <Bidang label="Mesin animasi">
            <select value={p.konten.mesin} onChange={e => ubah('konten', 'mesin', e.target.value)}>
              <option value="kartun">Kartun flat (Remotion)</option><option value="studio">Animation Studio (gambar &amp; musik dari kode)</option>
            </select>
          </Bidang>
          {p.konten.mesin === 'studio' && <Bidang label="Gaya visual studio">
            <select value={p.konten.gaya_studio} onChange={e => ubah('konten', 'gaya_studio', e.target.value)}>
              {[['watercolor', 'Cat air'], ['paper', 'Kertas guntingan'], ['chalk', 'Papan kapur'], ['flat', 'Flat vector'], ['pixel', 'Pixel art'], ['neon', 'Neon']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </Bidang>}
          <Bidang label="Niche / tema" lebar><input value={p.konten.niche} onChange={e => ubah('konten', 'niche', e.target.value)} placeholder={p.jenis === 'turunan' ? 'kosongkan bila sama dengan induk' : 'mis. legenda dari seluruh dunia'} /></Bidang>
          <Bidang label="Durasi"><input value={p.konten.durasi} onChange={e => ubah('konten', 'durasi', e.target.value)} /></Bidang>
          <Bidang label="Format"><input value={p.konten.format} onChange={e => ubah('konten', 'format', e.target.value)} /></Bidang>
          <Bidang label="Gaya bercerita" lebar><input value={p.konten.gaya_cerita} onChange={e => ubah('konten', 'gaya_cerita', e.target.value)} placeholder="mis. hangat, hook kuat" /></Bidang>
          <Bidang label="Gaya visual" lebar><input value={p.konten.gaya_visual} onChange={e => ubah('konten', 'gaya_visual', e.target.value)} placeholder="mis. warna cerah, tokoh konsisten" /></Bidang>
          <Bidang label="Hindari" lebar><input value={p.konten.hindari} onChange={e => ubah('konten', 'hindari', e.target.value)} placeholder="mis. klaim medis" /></Bidang>
          <Bidang label="Brief lengkap untuk tim (opsional)" lebar ket="Kosong = disusun dari isian di atas">
            <textarea rows={4} value={p.konten.brief} onChange={e => ubah('konten', 'brief', e.target.value)} />
          </Bidang>
        </div></div>
      </details>

      <details className="pn-bagian">
        <summary><span className="judul">Suara narasi</span><span className="ringkas">{p.suara.mesin === 'gemini' ? 'Gemini' : p.suara.mesin === 'elevenlabs' ? 'ElevenLabs' : 'Edge'} · {p.suara.voice} · cadangan ElevenLabs otomatis</span></summary>
        <div className="isi"><div className="pn-bidang-grid">
          <Bidang label="Mesin suara utama" ket="Bila gagal, otomatis pindah ke ElevenLabs (penutur asli bahasanya)">
            <select value={p.suara.mesin} onChange={e => ubah('suara', 'mesin', e.target.value)}>
              <option value="gemini">Gemini TTS (gratis)</option><option value="elevenlabs">ElevenLabs</option><option value="edge">Edge TTS</option>
            </select>
          </Bidang>
          <Bidang label="Suara"><input value={p.suara.voice} onChange={e => ubah('suara', 'voice', e.target.value)} placeholder="mis. Achird" /></Bidang>
          <Bidang label="Catatan untuk Bayu" lebar><input value={p.suara.catatan} onChange={e => ubah('suara', 'catatan', e.target.value)} placeholder="mis. tempo sedang" /></Bidang>
        </div></div>
      </details>

      <details className="pn-bagian">
        <summary><span className="judul">Instagram Reels</span>
          <span className="ringkas">{p.instagram?.aktif && p.instagram.akun
            ? `Aktif · @${igSt?.akun.find(a => a.id === p.instagram.akun)?.username ?? p.instagram.akun} · ${p.instagram.waktu === 'jam_tayang' ? `jam tayang ${p.jadwal.jam_tayang}` : 'setelah ✅'}`
            : 'Tidak diposting ke Instagram'}</span></summary>
        <div className="isi">
          {!igSt ? <p className="pn-redup">Memuat…</p> : !igSt.didukung ? <p className="pn-redup">{igSt.alasan}</p> : !igSt.akun.length ? (
            <p className="pn-redup">Belum ada akun Instagram terhubung. Hubungkan dulu di <a href="#/konektor">Channel → Akun</a>.</p>
          ) : <div className="pn-bidang-grid">
            <Bidang label="Akun Instagram" ket="Satu akun boleh dipakai beberapa channel">
              <select value={p.instagram?.akun ?? ''} onChange={e => { const v = e.target.value; setP(x => ({ ...x, instagram: { ...x.instagram, akun: v || null, aktif: v ? x.instagram?.aktif : false } })) }}>
                <option value="">— tidak ada —</option>
                {igSt.akun.map(a => <option key={a.id} value={a.id}>@{a.username ?? a.id}</option>)}
              </select>
            </Bidang>
            <Bidang label="Waktu posting">
              <select value={p.instagram?.waktu ?? 'jam_tayang'} onChange={e => ubah('instagram', 'waktu', e.target.value)}>
                <option value="jam_tayang">Di jam tayang channel ({p.jadwal.jam_tayang} WIB)</option>
                <option value="setelah_setuju">Langsung setelah Bos menekan ✅</option>
              </select>
            </Bidang>
            <Bidang label="Posting otomatis" lebar ket="Video yang disetujui sebelum diaktifkan tidak ikut diposting">
              <label className="pn-centang"><input type="checkbox" checked={!!p.instagram?.aktif} disabled={!p.instagram?.akun}
                onChange={e => ubah('instagram', 'aktif', e.target.checked)} /> Posting setiap video yang disetujui ke Instagram Reels</label>
            </Bidang>
          </div>}
        </div>
      </details>

      <details className="pn-bagian">
        <summary><span className="judul">Halaman Facebook</span>
          <span className="ringkas">{p.facebook?.aktif && p.facebook.akun
            ? `Aktif · ${fbSt?.akun.find(a => a.id === p.facebook?.akun)?.nama ?? p.facebook.akun} · ${p.facebook.waktu === 'jam_tayang' ? `jam tayang ${p.jadwal.jam_tayang}` : 'setelah disetujui'}`
            : 'Tidak diposting ke Facebook'}</span></summary>
        <div className="isi">
          {!fbSt ? <p className="pn-redup">Memuat…</p> : !fbSt.didukung ? <p className="pn-redup">{fbSt.alasan}</p> : !fbSt.akun.length ? (
            <p className="pn-redup">Belum ada Halaman Facebook terhubung. Hubungkan dulu di <a href="#/konektor">Channel → Akun</a>.</p>
          ) : <div className="pn-bidang-grid">
            <Bidang label="Halaman Facebook" ket="Satu Halaman boleh dipakai beberapa channel">
              <select value={p.facebook?.akun ?? ''} onChange={e => { const v = e.target.value; ubahFb(v ? { akun: v } : { akun: null, aktif: false }) }}>
                <option value="">— tidak ada —</option>
                {fbSt.akun.map(a => <option key={a.id} value={a.id}>{a.nama ?? a.id}</option>)}
              </select>
            </Bidang>
            <Bidang label="Waktu posting">
              <select value={p.facebook?.waktu ?? 'jam_tayang'} onChange={e => ubahFb({ waktu: e.target.value as 'jam_tayang' | 'setelah_setuju' })}>
                <option value="jam_tayang">Di jam tayang channel ({p.jadwal.jam_tayang} WIB)</option>
                <option value="setelah_setuju">Langsung setelah Bos menyetujui</option>
              </select>
            </Bidang>
            <Bidang label="Posting otomatis" lebar ket="Short jadi Reels, video panjang jadi video Halaman. Video yang disetujui sebelum diaktifkan tidak ikut diposting">
              <label className="pn-centang"><input type="checkbox" checked={!!p.facebook?.aktif} disabled={!p.facebook?.akun}
                onChange={e => ubahFb({ aktif: e.target.checked })} /> Posting setiap video yang disetujui ke Halaman Facebook</label>
            </Bidang>
          </div>}
        </div>
      </details>

      <div className="pn-simpan">
        {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
        <div className="pn-aksi">
          <button className="pn-tombol hijau" disabled={sibuk || !Object.keys(beda).length} onClick={() => simpan()}>
            {sibuk ? 'Menyimpan…' : Object.keys(beda).length ? `Simpan ${Object.keys(beda).length} perubahan` : 'Tersimpan'}</button>
          {!!Object.keys(beda).length && <button className="pn-tombol" onClick={() => { setP(awal); setPesan(null) }}>Batal</button>}
          {awal.diubah && <span className="pn-redup kecil">Terakhir diubah {waktu(awal.diubah)} oleh {awal.diubah_oleh}</span>}
        </div>
      </div>
    </div>
  )
}

// ===================================================================== Konektor (channel, kunci API, platform)
interface Kunci { id: string; nama: string; guna: string; opsional: boolean; ambil: string; bidang: { id: string; label: string; rahasia: boolean; jenis: string }[]; tersimpan: boolean; ujung: string; diubah: string | null; callback?: string; panduan?: string[]; boleh_hapus?: boolean }
interface Konektor { id: string; nama: string; status: string; detail: string }
interface IgAkun {
  id: string; username?: string | null; nama?: string | null; foto?: string | null; pengikut?: number | null; jenis?: string | null
  kedaluwarsa?: string | null; sisa_hari?: number | null; perlu_ulang: boolean; galat?: string | null
  channel: { kanal: string; nama: string; aktif: boolean }[]
}
interface IgStatus { didukung: boolean; alasan: string; aplikasi: boolean; app_id?: string | null; callback: string; akun: IgAkun[]; kanal?: { id: string; nama: string }[] }
interface FbAkun {
  id: string; nama?: string | null; foto?: string | null; pengikut?: number | null; tautan?: string | null; perlu_ulang: boolean; galat?: string | null
  channel: { kanal: string; nama: string; aktif: boolean }[]
}
interface FbStatus { didukung: boolean; alasan: string; aplikasi: boolean; app_id?: string | null; callback: string; akun: FbAkun[]; kanal?: { id: string; nama: string }[] }

/** Centang channel mana saja yang memposting lewat akun/Halaman ini (tambah, cabut, pindah — langsung tersimpan). */
const CentangChannel: React.FC<{ jenis: 'instagram' | 'facebook'; akunId: string; kanal: { id: string; nama: string }[]
  pakai: { kanal: string; aktif: boolean }[]; semua: { id: string; akun: string | null; aktif: boolean }[]; onSelesai: (pesan: string) => void }> =
  ({ jenis, akunId, kanal, semua, onSelesai }) => {
  const [sibuk, setSibuk] = useState<string | null>(null)
  if (!kanal.length) return null
  const ubah = async (kid: string, nyala: boolean) => {
    const kini = semua.find(x => x.id === kid)
    const pindah = nyala && kini?.akun && kini.akun !== akunId
    if (pindah && !confirm('Channel ini sedang memakai akun lain. Pindahkan ke akun ini?')) return
    setSibuk(kid)
    try {
      const perubahan = nyala ? { [`${jenis}.akun`]: akunId, [`${jenis}.aktif`]: true } : { [`${jenis}.aktif`]: false }
      const r = await minta<{ pesan: string }>(`/kanal/${kid}/profil`, { perubahan })
      onSelesai(r.pesan)
    } catch (e) { onSelesai(`⚠️ ${(e as Error).message}`) } finally { setSibuk(null) }
  }
  return (
    <div className="pn-centang-channel">
      {kanal.map(k => {
        const kini = semua.find(x => x.id === k.id)
        const nyala = !!kini && kini.akun === akunId && kini.aktif
        const lain = !!kini?.akun && kini.akun !== akunId && kini.aktif
        return <label key={k.id} className="pn-centang"><input type="checkbox" checked={nyala} disabled={sibuk === k.id}
          onChange={e => ubah(k.id, e.target.checked)} /> {k.nama}{lain ? <span className="pn-redup kecil"> (memakai akun lain)</span> : null}</label>
      })}
    </div>
  )
}

const KartuKunci: React.FC<{ k: Kunci; onBerubah: () => void }> = ({ k, onBerubah }) => {
  const [buka, setBuka] = useState(!k.tersimpan && !k.opsional)
  const [isi, setIsi] = useState<Record<string, string>>({})
  const [sibuk, setSibuk] = useState(false)
  const [hasil, setHasil] = useState<{ ok: boolean; pesan: string } | null>(null)
  const simpan = async (e: React.FormEvent) => {
    e.preventDefault(); setSibuk(true); setHasil(null)
    try {
      const r = await minta<{ ok: boolean; pesan: string }>(`/kunci/${k.id}`, isi)
      setHasil(r); setIsi({}); setBuka(false); onBerubah()
    } catch (er) { setHasil({ ok: false, pesan: (er as Error).message }) } finally { setSibuk(false) }
  }
  const uji = async () => {
    setSibuk(true); setHasil(null)
    try { setHasil(await minta(`/kunci/${k.id}/uji`, {})) } catch (er) { setHasil({ ok: false, pesan: (er as Error).message }) } finally { setSibuk(false) }
  }
  const bacaBerkas = (id: string, f?: File) => { if (f) f.text().then(t => setIsi(s => ({ ...s, [id]: t }))) }
  const hapus = async () => {
    if (!confirm(`Hapus kunci ${k.nama} dari server?\nFitur yang memakainya berhenti sampai kunci diisi lagi.`)) return
    setSibuk(true); setHasil(null)
    try { setHasil(await minta(`/kunci/${k.id}/hapus`, {})); onBerubah() } catch (er) { setHasil({ ok: false, pesan: (er as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <div className="pn-kartu pn-kunci">
      <div className="pn-baris"><b>{k.nama}</b>
        <Chip jenis={k.tersimpan ? 'hijau' : k.opsional ? 'abu' : 'kuning'}>{k.tersimpan ? 'tersimpan' : k.opsional ? 'opsional' : 'belum diisi'}</Chip></div>
      <p className="pn-redup">{k.guna}</p>
      {k.tersimpan && <p className="pn-kunci-info"><code>{k.ujung}</code> · diubah {k.diubah ? waktu(k.diubah) : '-'}</p>}
      {!k.callback && !!k.panduan?.length && (
        <details className="pn-petunjuk">
          <summary>Cara mendapatkan</summary>
          <ol>{k.panduan.map((l, i) => <li key={i}>{l}</li>)}</ol>
          <p><a href={k.ambil} target="_blank" rel="noreferrer">Buka halaman →</a></p>
        </details>
      )}
      {k.callback && k.id === 'instagram_app' && (
        <details className="pn-petunjuk">
          <summary>Cara membuat (sekali saja)</summary>
          <ol>
            <li>Ubah setiap akun Instagram channel menjadi akun <b>Professional (Creator)</b> di aplikasi Instagram.</li>
            <li>Buka <a href={k.ambil} target="_blank" rel="noreferrer">Meta for Developers → My Apps</a> → <b>Create app</b> (kasus penggunaan Instagram: kelola pesan &amp; konten).</li>
            <li>Di produk <b>Instagram → API setup with Instagram login</b>, bagian <b>Set up Instagram business login</b>, isi <b>OAuth redirect URI</b>: <code className="pilih">{k.callback}</code></li>
            <li>Bila diminta, tambahkan tiap akun di <b>App roles → Roles → Instagram Testers</b>, lalu terima undangannya di Instagram (Pengaturan → Aplikasi dan situs web).</li>
            <li>Salin <b>Instagram app ID</b> dan <b>Instagram app secret</b> (bukan App ID Facebook) ke formulir di bawah.</li>
          </ol>
        </details>
      )}
      {k.callback && k.id === 'facebook_app' && (
        <details className="pn-petunjuk">
          <summary>Cara membuat (sekali saja)</summary>
          <ol>
            <li>Pastikan tiap channel punya <b>Halaman Facebook</b> (bukan profil pribadi) dan akun Bos adalah admin Halaman itu.</li>
            <li>Buka <a href={k.ambil} target="_blank" rel="noreferrer">Meta for Developers → My Apps</a> → <b>Create app</b> → kasus penggunaan <b>Manage everything on your Page</b> (boleh aplikasi yang sama dengan Instagram).</li>
            <li>Di <b>Facebook Login → Settings</b>, isi <b>Valid OAuth Redirect URIs</b>: <code className="pilih">{k.callback}</code></li>
            <li>Di kasus penggunaan Halaman, tambahkan izin <b>pages_show_list</b>, <b>pages_read_engagement</b>, dan <b>pages_manage_posts</b>.</li>
            <li>Salin <b>App ID</b> dan <b>App secret</b> dari <b>App settings → Basic</b> ke formulir di bawah (bukan Instagram app ID).</li>
            <li>Selama aplikasi masih mode Development, hanya akun admin/tester aplikasi yang bisa menghubungkan Halaman — cukup untuk Halaman milik Bos sendiri.</li>
          </ol>
        </details>
      )}
      {k.callback && k.id === 'google_oauth' && (
        <details className="pn-petunjuk">
          <summary>Cara membuat (sekali saja)</summary>
          <ol>
            <li>Buka <a href="https://console.cloud.google.com" target="_blank" rel="noreferrer">console.cloud.google.com</a> dengan akun Google pemilik channel. Pastikan nama project di kiri atas sama dengan project YouTube Data API v3 Anda (bila belum ada: <b>New project</b>, lalu cari <b>YouTube Data API v3</b> → <b>Enable</b>).</li>
            <li><b>Atur layar izin dulu</b> (wajib sebelum membuat client): cari <b>Google Auth Platform</b> → <b>Get started</b>. Isi <b>App name</b> (bebas, mis. Kantor AI) dan email Anda → <b>Next</b> → <b>Audience: External</b> → <b>Next</b> → email kontak → centang setuju → <b>Create</b>. Bila layar ini sudah pernah dibuat (Bagian 1), lewati.</li>
            <li>Klik <b>Branding</b> dan lengkapi (wajib sebelum bisa publish): <b>App logo</b> kosongkan; <b>Application home page</b> <code className="pilih">https://sharealles.web.id</code>; <b>Privacy policy</b> <code className="pilih">https://sharealles.web.id/privasi</code>; <b>Terms of service</b> <code className="pilih">https://sharealles.web.id/syarat</code>; <b>Authorized domains → Add domain</b> <code className="pilih">sharealles.web.id</code>; <b>Developer contact</b> email Anda → <b>Save</b>, lalu muat ulang halaman.</li>
            <li>Klik <b>Audience</b> → <b>Publish app</b> → <b>Confirm</b> (status <b>In production</b>) agar izin channel tidak kedaluwarsa tiap 7 hari. Tombol masih abu-abu? Ada isian Branding yang belum terisi atau belum di-Save.</li>
            <li>Klik <b>Clients</b> → <b>Create client</b> → <b>Application type: Web application</b> (bukan Desktop app). Nama bebas.</li>
            <li>Di bawahnya ada bagian <b>Authorized redirect URIs</b> → <b>+ Add URI</b> → tempel persis: <code className="pilih">{k.callback}</code> → <b>Create</b>.</li>
            <li>Di jendela yang muncul klik <b>Download JSON</b>, lalu pilih file itu di formulir bawah. (Lupa unduh? Buka client-nya lagi → <b>Download JSON</b>.)</li>
            <li>Saat menekan <b>Hubungkan channel</b> nanti muncul <i>"Google hasn't verified this app"</i> — itu normal untuk aplikasi milik sendiri: klik <b>Advanced</b> → <b>Go to … (unsafe)</b> → centang semua izin → <b>Continue</b>.</li>
          </ol>
        </details>
      )}
      {hasil && <div className={hasil.ok ? 'pn-info' : 'pn-galat'}>{hasil.ok ? '✅' : '⚠️'} {hasil.pesan}</div>}
      {buka ? (
        <form className="pn-kunci-form" onSubmit={simpan} autoComplete="off">
          {k.bidang.map(b => (
            <label key={b.id}>
              <span>{b.label}</span>
              {b.jenis === 'berkas'
                ? <input type="file" accept="application/json,.json" onChange={e => bacaBerkas(b.id, e.target.files?.[0])} required />
                : <input type={b.rahasia ? 'password' : 'text'} value={isi[b.id] ?? ''} onChange={e => setIsi(s => ({ ...s, [b.id]: e.target.value }))}
                    autoComplete="off" spellCheck={false} required />}
            </label>
          ))}
          <p className="pn-redup kecil">Diuji ke layanannya dulu. Bila gagal, kunci lama tetap dipakai. Nilai kunci tidak pernah ditampilkan lagi.</p>
          <div className="pn-aksi">
            <button className="pn-tombol hijau" disabled={sibuk}>{sibuk ? 'Menguji…' : 'Uji & simpan'}</button>
            {k.tersimpan && <button type="button" className="pn-tombol" onClick={() => { setBuka(false); setIsi({}) }}>Batal</button>}
          </div>
        </form>
      ) : (
        <div className="pn-aksi">
          <button className="pn-tombol" onClick={() => setBuka(true)}>{k.tersimpan ? 'Ganti' : 'Isi'}</button>
          {k.tersimpan && <button className="pn-tombol" disabled={sibuk} onClick={uji}>{sibuk ? 'Menguji…' : 'Uji koneksi'}</button>}
          <a className="pn-tombol" href={k.ambil} target="_blank" rel="noreferrer">Ambil kunci ↗</a>
          {k.tersimpan && k.boleh_hapus && <button className="pn-tombol merah" disabled={sibuk} onClick={hapus}>Hapus kunci</button>}
        </div>
      )}
    </div>
  )
}

const HalKonektor: React.FC<{ bagian?: 'akun' | 'kunci' }> = ({ bagian = 'akun' }) => {
  const [kanal, g1, muatKanal] = useData<Kanal[]>('/kanal', 120000)
  const [kunci, g2, muatKunci] = useData<Kunci[]>('/kunci')
  const [lain] = useData<Konektor[]>('/konektor')
  const [pesan, setPesan] = useState<string | null>(null)
  const [sibuk, setSibuk] = useState<string | null>(null)
  const aksiKanal = async (k: Kanal, aksi: 'putuskan' | 'utama') => {
    if (aksi === 'putuskan' && !confirm(`Putuskan channel "${k.judul}" dari kantor?\nIzin di Google juga dicabut. Video yang sudah tayang tidak terpengaruh.`)) return
    setSibuk(k.id)
    try { setPesan(`✅ ${(await minta<{ pesan: string }>(`/kanal/${k.id}/${aksi}`, {})).pesan}`); muatKanal() }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(null) }
  }
  const oauthSiap = kunci?.find(k => k.id === 'google_oauth')?.tersimpan
  const pesanHubung = usePesanHubung()
  const [ig, g3, muatIg] = useData<IgStatus>('/instagram', 120000)
  const [fbs, g4, muatFb] = useData<FbStatus>('/facebook', 120000)
  const hubungkanFb = async () => {
    try { location.href = (await minta<{ url: string }>('/facebook/hubungkan', {})).url }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) }
  }
  const putuskanFb = async (a: FbAkun) => {
    const terkait = a.channel.length ? `\nPosting Facebook channel ${a.channel.map(c => c.nama).join(', ')} ikut dimatikan.` : ''
    if (!confirm(`Putuskan Halaman ${a.nama ?? a.id} dari kantor?${terkait}`)) return
    setSibuk(a.id)
    try { setPesan((await minta<{ pesan: string }>(`/facebook/${a.id}/putuskan`, {})).pesan); muatFb() }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(null) }
  }
  const hubungkanIg = async () => {
    try { location.href = (await minta<{ url: string }>('/instagram/hubungkan', {})).url }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) }
  }
  const putuskanIg = async (a: IgAkun) => {
    if (!confirm(`Putuskan @${a.username ?? a.id} dari kantor?${a.channel.length ? `\nPosting Instagram channel ${a.channel.map(c => c.nama).join(', ')} ikut dimatikan.` : ''}`)) return
    setSibuk(a.id)
    try { setPesan(`✅ ${(await minta<{ pesan: string }>(`/instagram/${a.id}/putuskan`, {})).pesan}`); muatIg() }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(null) }
  }
  return (
    <div className="pn-isi">
      {bagian === 'akun'
        ? <Kepala judul="Akun YouTube, Instagram & Facebook" sub="Tambah, cabut, dan atur channel mana memakai akun apa. Semua langsung tersimpan." />
        : <Kepala judul="Kunci API" sub="Kunci layanan kantor (suara, Google, aplikasi Meta, dll). Tersimpan aman di server dan tidak pernah ditampilkan lagi." />}
      {pesanHubung && <div className="pn-info">{pesanHubung}</div>}
      {pesan && <div className="pn-info">{pesan}</div>}

      {bagian === 'akun' && <>
      <h3 className="pn-sub">Channel YouTube</h3>
      <details className="pn-petunjuk">
        <summary>Cara menghubungkan channel YouTube</summary>
        <ol>
          <li>Sekali saja: isi <b>Google OAuth client (Web)</b> di <a href="#/kunci">Pengaturan → Kunci API</a> (panduannya ada di kartu itu).</li>
          <li>Tekan <b>Hubungkan channel</b> di bawah, lalu login dengan akun Google pemilik channel.</li>
          <li>Bila akun punya beberapa channel (Brand Account), pilih channel yang mau dihubungkan, lalu tekan <b>Izinkan</b> untuk semua izin.</li>
          <li>Channel muncul di daftar. Tekan <b>Ubah profil</b> untuk mengatur: aktif/jeda, jam produksi &amp; tayang, gaya video, Instagram &amp; Facebook.</li>
          <li>Ulangi untuk channel lain. <b>Putuskan</b> mencabut channel dari kantor (video yang sudah tayang tidak terpengaruh).</li>
        </ol>
      </details>
      {!kanal ? <Muat galat={g1} /> : (
        <div className="pn-kartu pn-daftar-kanal">
          {kanal.map(k => (
            <div key={k.id} className="pn-baris-kanal">
              <Foto src={k.foto} />
              <div className="pn-kanal-nama"><b>{k.judul ?? k.id}</b><span>{k.handle ?? k.id} · {angka(k.statistik?.subscriberCount)} subscriber</span></div>
              {k.galat ? <Chip jenis="merah">perlu dihubungkan ulang</Chip> : <Chip jenis="hijau">terhubung</Chip>}
              {k.utama ? <Chip jenis="kuning">utama</Chip> : <button className="pn-tombol kecil" disabled={sibuk === k.id} onClick={() => aksiKanal(k, 'utama')}>Jadikan utama</button>}
              <button className="pn-tombol kecil" onClick={() => { location.hash = `/kinerja/${k.id}` }}>Ubah profil</button>
              <button className="pn-tombol kecil merah" disabled={sibuk === k.id} onClick={() => aksiKanal(k, 'putuskan')}>Putuskan</button>
            </div>
          ))}
          <div className="pn-aksi">
            <button className="pn-tombol hijau" onClick={() => hubungkanKanal(setPesan)} disabled={!oauthSiap}>＋ Hubungkan channel</button>
            <button className="pn-tombol" onClick={() => buatKanalLokal(setPesan)}>＋ Channel tanpa YouTube</button>
            {!oauthSiap && <span className="pn-redup kecil">Isi dulu "Google OAuth client (Web)" di <a href="#/kunci">Pengaturan → Kunci API</a>.</span>}
          </div>
          <p className="pn-redup kecil">Tambah channel lewat Hubungkan channel, cabut lewat Putuskan, ubah profil (aktif/jeda, jam produksi & tayang, niche, Instagram & Facebook) lewat Ubah profil.</p>
        </div>
      )}

      <h3 className="pn-sub">Instagram Reels</h3>
      <details className="pn-petunjuk">
        <summary>Cara menghubungkan Instagram</summary>
        <ol>
          <li>Di aplikasi Instagram: Pengaturan → Jenis akun dan alat → ubah ke akun <b>Professional (Creator)</b>.</li>
          <li>Sekali saja: isi <b>Aplikasi Meta (Instagram)</b> di <a href="#/kunci">Pengaturan → Kunci API</a> (panduannya ada di kartu itu).</li>
          <li>Tekan <b>Hubungkan akun Instagram</b> di bawah, login ke Instagram, lalu izinkan semua akses.</li>
          <li>Centang channel yang videonya ikut diposting ke akun itu. Satu akun boleh dipakai semua channel.</li>
          <li>Video yang disetujui lalu tayang otomatis di Reels pada jam tayang channel. Token diperpanjang otomatis; bila tertulis "perlu dihubungkan ulang", tekan Hubungkan lagi.</li>
        </ol>
      </details>
      {!ig ? <Muat galat={g3} /> : (
        <div className="pn-kartu pn-daftar-kanal">
          {!ig.didukung && <p className="pn-redup">{ig.alasan}</p>}
          {ig.akun.map(a => (
            <React.Fragment key={a.id}>
            <div className="pn-baris-kanal">
              <Foto src={a.foto} />
              <div className="pn-kanal-nama"><b>@{a.username ?? a.id}</b>
                <span>{angka(a.pengikut)} pengikut · token berlaku {a.sisa_hari ?? '?'} hari lagi</span></div>
              {a.perlu_ulang ? <Chip jenis="merah">perlu dihubungkan ulang</Chip> : <Chip jenis="hijau">terhubung</Chip>}
              <button className="pn-tombol kecil merah" disabled={sibuk === a.id} onClick={() => putuskanIg(a)}>Putuskan</button>
            </div>
            <CentangChannel jenis="instagram" akunId={a.id} kanal={ig.kanal ?? []} pakai={a.channel}
              semua={ig.akun.flatMap(x => x.channel.map(c => ({ id: c.kanal, akun: x.id, aktif: c.aktif })))}
              onSelesai={t => { setPesan(t); muatIg() }} />
            </React.Fragment>
          ))}
          <div className="pn-aksi">
            <button className="pn-tombol hijau" onClick={hubungkanIg} disabled={!ig.aplikasi || !ig.didukung}>＋ Hubungkan akun Instagram</button>
            {!ig.aplikasi && <span className="pn-redup kecil">Isi dulu &quot;Aplikasi Meta (Instagram)&quot; di <a href="#/kunci">Pengaturan → Kunci API</a>.</span>}
          </div>
          <p className="pn-redup kecil">Setelah terhubung, pilih akunnya di <b>Profil Channel → Instagram Reels</b>. Video yang disetujui lalu otomatis tayang di Reels pada jam tayang channel. Token diperpanjang otomatis.</p>
        </div>
      )}

      <h3 className="pn-sub">Halaman Facebook</h3>
      <details className="pn-petunjuk">
        <summary>Cara menghubungkan Halaman Facebook</summary>
        <ol>
          <li>Pastikan punya <b>Halaman Facebook</b> (bukan profil pribadi) dan akun Facebook Bos adalah admin Halaman itu.</li>
          <li>Sekali saja: isi <b>Aplikasi Meta (Facebook)</b> di <a href="#/kunci">Pengaturan → Kunci API</a> (panduannya ada di kartu itu; boleh aplikasi yang sama dengan Instagram).</li>
          <li>Tekan <b>Hubungkan Halaman Facebook</b> di bawah, login ke Facebook, <b>pilih Halaman</b> yang dipakai, lalu izinkan semua akses.</li>
          <li>Centang channel yang videonya ikut diposting ke Halaman itu. Satu Halaman boleh dipakai semua channel.</li>
          <li>Video yang disetujui lalu tayang otomatis di jam tayang channel: Short sebagai Reels, video panjang sebagai video Halaman.</li>
        </ol>
      </details>
      {!fbs ? <Muat galat={g4} /> : (
        <div className="pn-kartu pn-daftar-kanal">
          {!fbs.didukung && <p className="pn-redup">{fbs.alasan}</p>}
          {fbs.akun.map(a => (
            <React.Fragment key={a.id}>
            <div className="pn-baris-kanal">
              <Foto src={a.foto} />
              <div className="pn-kanal-nama"><b>{a.nama ?? a.id}</b>
                <span>{angka(a.pengikut)} pengikut · centang channel yang memposting ke Halaman ini</span></div>
              {a.perlu_ulang ? <Chip jenis="merah">perlu dihubungkan ulang</Chip> : <Chip jenis="hijau">terhubung</Chip>}
              <button className="pn-tombol kecil merah" disabled={sibuk === a.id} onClick={() => putuskanFb(a)}>Putuskan</button>
            </div>
            <CentangChannel jenis="facebook" akunId={a.id} kanal={fbs.kanal ?? []} pakai={a.channel}
              semua={fbs.akun.flatMap(x => x.channel.map(c => ({ id: c.kanal, akun: x.id, aktif: c.aktif })))}
              onSelesai={t => { setPesan(t); muatFb() }} />
            </React.Fragment>
          ))}
          <div className="pn-aksi">
            <button className="pn-tombol hijau" onClick={hubungkanFb} disabled={!fbs.aplikasi || !fbs.didukung}>Hubungkan Halaman Facebook</button>
            {!fbs.aplikasi && <span className="pn-redup kecil">Isi dulu &quot;Aplikasi Meta (Facebook)&quot; di <a href="#/kunci">Pengaturan → Kunci API</a>.</span>}
          </div>
          <p className="pn-redup kecil">Setelah terhubung, pilih Halamannya di <b>Profil Channel → Halaman Facebook</b>. Video yang disetujui lalu otomatis tayang di Halaman pada jam tayang channel: Short sebagai Reels, video panjang sebagai video Halaman.</p>
        </div>
      )}

      </>}

      {bagian === 'kunci' && <>
      {!kunci ? <Muat galat={g2} /> : <div className="pn-grid">{kunci.map(k => <KartuKunci key={k.id} k={k} onBerubah={muatKunci} />)}</div>}

      <h3 className="pn-sub">Platform lain</h3>
      <div className="pn-grid kecil">{(lain ?? []).map(k => (
        <div key={k.id} className="pn-kartu pn-konektor">
          <div className="pn-baris"><b>{k.nama}</b><Chip jenis={k.status === 'ditunda' ? 'kuning' : 'abu'}>{k.status}</Chip></div>
          <p className="pn-redup">{k.detail}</p>
        </div>))}</div>
      </>}
    </div>
  )
}

// ===================================================================== Peran
interface Staf {
  id: string; nama: string; jabatan: string; keahlian: string; model: string; model_bawaan: string; skill: string[]; pedoman: string
  jurnal: string[]; avatar: string; riwayat: { versi: string; waktu: string; oleh: string; ukuran: number }[]
}
const PILIHAN_MODEL: [string, string, string][] = [
  ['haiku', 'Hemat', 'Cepat & paling irit kuota — untuk tugas ringan'],
  ['sonnet', 'Seimbang', 'Bagus untuk sebagian besar tugas'],
  ['opus', 'Terbaik', 'Paling pintar, paling boros kuota'],
]
const labelModel = (m: string) => m.includes('opus') ? 'Terbaik' : m.includes('haiku') ? 'Hemat' : m.includes('sonnet') ? 'Seimbang' : m

interface PengaturanSuara { cadangan_elevenlabs: boolean; eleven_en: [string, string]; eleven_id: [string, string]; suara_eleven: { id: string; nama: string; bahasa: string; logat: string; ket: string }[] }

const KartuSuara: React.FC = () => {
  const [d, galat, muat] = useData<PengaturanSuara>('/suara')
  const [pesan, setPesan] = useState<string | null>(null)
  if (!d) return <Muat galat={galat} />
  const simpan = async (perubahan: Partial<PengaturanSuara>) => {
    try { setPesan((await minta<{ pesan: string }>('/suara', perubahan)).pesan); muat() } catch (e) { setPesan((e as Error).message) }
  }
  const pilih = (bahasa: 'en' | 'id') => {
    const daftar = d.suara_eleven.filter(v => v.bahasa === bahasa || (bahasa === 'en' && v.bahasa === 'en'))
    const kini = bahasa === 'en' ? d.eleven_en : d.eleven_id
    return (
      <select value={kini[0]} onChange={e => { const v = d.suara_eleven.find(x => x.id === e.target.value); if (v) simpan({ [`eleven_${bahasa}`]: [v.id, `${v.nama}${v.logat ? ', ' + v.logat : ''}`] } as Partial<PengaturanSuara>) }}>
        {!daftar.some(v => v.id === kini[0]) && <option value={kini[0]}>{kini[1]}</option>}
        {daftar.map(v => <option key={v.id} value={v.id}>{v.nama}{v.logat ? ` · ${v.logat}` : ''}{v.ket ? ` · ${v.ket.replace(/_/g, ' ')}` : ''}</option>)}
      </select>
    )
  }
  return (
    <section className="pn-kartu">
      <h3><Ikon n="tayang" ukuran={17} /> Suara cadangan</h3>
      <p className="pn-redup">Bila suara utama (Gemini) gagal atau tidak bisa diselaraskan, Bayu otomatis memakai ElevenLabs dengan penutur asli bahasa itu.</p>
      <div className="pn-bidang-grid" style={{ marginTop: 12 }}>
        <label className="pn-bidang"><span>Cadangan ElevenLabs</span>
          <div className="pn-segmen">
            <button type="button" className={d.cadangan_elevenlabs ? 'pilih aktif' : ''} onClick={() => simpan({ cadangan_elevenlabs: true })}>Nyala</button>
            <button type="button" className={!d.cadangan_elevenlabs ? 'pilih draf' : ''} onClick={() => simpan({ cadangan_elevenlabs: false })}>Mati</button>
          </div>
        </label>
        <label className="pn-bidang"><span>Suara Inggris</span>{pilih('en')}</label>
        <label className="pn-bidang"><span>Suara Indonesia</span>{pilih('id')}</label>
      </div>
      {pesan && <p className="pn-redup kecil" style={{ marginTop: 8 }}>{pesan}</p>}
    </section>
  )
}

const EditorPedoman: React.FC<{ s: Staf; onTutup: () => void; onTersimpan: () => void }> = ({ s, onTutup, onTersimpan }) => {
  const [isi, setIsi] = useState(s.pedoman)
  const [lihat, setLihat] = useState<{ versi: string; isi: string } | null>(null)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const [sibuk, setSibuk] = useState(false)
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') onTutup() }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onTutup])
  const kirim = async (url: string, body: unknown) => {
    setSibuk(true); setPesan(null)
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>(url, body)).pesan }); onTersimpan() }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <div className="pn-laci-latar" onClick={onTutup}>
      <aside className="pn-laci" onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-label={`Pedoman ${s.nama}`}>
        <button className="pn-tutup" onClick={onTutup} aria-label="Tutup"><Ikon n="tutup" ukuran={16} /></button>
        <h2>Pedoman {s.nama}</h2>
        <p className="pn-redup">Aturan hasil belajar yang wajib dipatuhi {s.nama} di setiap pekerjaan &amp; chat (berlaku di atas skill). Setiap simpan membuat cadangan versi lama.</p>
        <textarea className="pn-editor" value={isi} onChange={e => setIsi(e.target.value)} rows={18} spellCheck={false} aria-label="Isi pedoman" />
        <div className="pn-aksi">
          <button className="pn-tombol hijau" disabled={sibuk || isi.trim() === s.pedoman.trim()} onClick={() => kirim(`/tim/${s.id}/pedoman`, { isi })}>Simpan pedoman</button>
          {isi !== s.pedoman && <button className="pn-tombol datar" onClick={() => setIsi(s.pedoman)}>Batalkan perubahan</button>}
        </div>
        {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'} style={{ marginTop: 10 }}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
        <h3 className="pn-sub">Riwayat versi</h3>
        {s.riwayat.length === 0 ? <p className="pn-redup">Belum ada versi lama.</p> : (
          <ul className="pn-riwayat">{s.riwayat.map(r => (
            <li key={r.versi}>
              <span><b>{r.waktu}</b> <span className="pn-redup kecil">· sebelum diubah {r.oleh}</span></span>
              <span className="pn-aksi" style={{ margin: 0 }}>
                <button className="pn-tombol kecil datar" onClick={async () => setLihat({ versi: r.versi, isi: (await minta<{ isi: string }>(`/tim/${s.id}/riwayat/${r.versi}`)).isi })}>Lihat</button>
                <button className="pn-tombol kecil" disabled={sibuk} onClick={() => confirm(`Kembalikan pedoman ${s.nama} ke versi ${r.waktu}?`) && kirim(`/tim/${s.id}/kembalikan`, { versi: r.versi })}>
                  <Ikon n="balik" ukuran={14} />Kembalikan</button>
              </span>
            </li>))}</ul>
        )}
        {lihat && <><h3 className="pn-sub">Isi versi {lihat.versi.split('_')[0].replace('T', ' ')}</h3><pre className="pn-pre">{lihat.isi}</pre></>}
      </aside>
    </div>
  )
}

const HalPeran: React.FC<{ onChat: (nama: string) => void }> = ({ onChat }) => {
  const [tim, galat, muat] = useData<Staf[]>('/tim', 60000)
  const [edit, setEdit] = useState<string | null>(null)
  const [pesan, setPesan] = useState<string | null>(null)
  if (!tim) return <div className="pn-isi"><Kepala judul="Karyawan" /><Muat galat={galat} /></div>
  const gantiModel = async (s: Staf, model: string) => {
    try { setPesan(`${s.nama}: ${(await minta<{ pesan: string }>(`/tim/${s.id}/model`, { model })).pesan}`); muat() } catch (e) { setPesan((e as Error).message) }
  }
  const staf = tim.find(s => s.id === edit)
  return (
    <div className="pn-isi">
      <Kepala judul="Karyawan" sub={`${tim.length} karyawan AI. Atur kepintaran (model) tiap karyawan, edit pedomannya, dan suara cadangan.`} />
      <KartuSuara />
      {pesan && <div className="pn-info"><Ikon n="info" />{pesan}</div>}
      <div className="pn-grid">{tim.map(s => (
        <article key={s.id} className={`pn-kartu pn-staf${s.nama === 'Raka' ? ' utama' : ''}`}>
          <div className="pn-staf-atas">
            <img src={s.avatar} alt="" width={44} height={44} onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} />
            <div><b>{s.nama}</b><span>{s.jabatan}</span></div>
            <button className="pn-tombol kecil" onClick={() => onChat(s.nama)}>Chat</button>
          </div>
          <p className="pn-redup">{s.keahlian.replace(/^Keahlianmu:\s*/, '').replace(/^Kamu /, '').slice(0, 170)}{s.keahlian.length > 170 ? '…' : ''}</p>
          <label className="pn-bidang"><span>Kepintaran AI</span>
            <select value={PILIHAN_MODEL.some(m => m[0] === s.model) ? s.model : s.model} onChange={e => gantiModel(s, e.target.value)}>
              {!PILIHAN_MODEL.some(m => m[0] === s.model) && <option value={s.model}>{labelModel(s.model)} ({s.model})</option>}
              {PILIHAN_MODEL.map(([v, l, k]) => <option key={v} value={v}>{l} — {k}</option>)}
            </select>
          </label>
          <div className="pn-baris"><Chip>{s.skill.length} skill</Chip><Chip jenis={s.pedoman.trim() ? 'biru' : 'abu'}>{s.pedoman.trim() ? 'ada pedoman' : 'pedoman kosong'}</Chip></div>
          <div className="pn-aksi"><button className="pn-tombol" onClick={() => setEdit(s.id)}><Ikon n="buku" ukuran={16} />Pedoman</button></div>
        </article>))}</div>
      {staf && <EditorPedoman s={staf} onTutup={() => setEdit(null)} onTersimpan={muat} />}
    </div>
  )
}

// ===================================================================== Kuota & Kesehatan
interface RingkasClaude { panggilan: number; keluar: number; masuk: number; biaya: number }
interface Kuota {
  diperbarui: string
  claude: { jam5: RingkasClaude; hari: RingkasClaude; minggu: RingkasClaude; per_staf: (RingkasClaude & { staf: string })[]; limit_minggu: number
    limit_terakhir: { waktu: string; siapa: string; reset: string } | null; catatan_sejak: string | null }
  elevenlabs: { pakai?: number; batas?: number; paket?: string; reset?: string | null; galat?: string }
  gemini: Record<string, { ok: number; gagal: number }>
  youtube: { upload: number; unit: number; batas: number }
  disk: { total: number; bebas: number; terpakai: number; output: number; studio: number }
  layanan: Record<string, string>; peringatan: [string, string][]
}
const LABEL_LAYANAN: Record<string, string> = {
  'office-ui': 'Panel kantor', 'office-server': 'Server kantor', 'kantor-gateway': 'Gerbang login', 'kantor-chat': 'Chat karyawan',
  'discord-bot': 'Bot Discord', caddy: 'HTTPS', 'kantor-api': 'API panel',
}
const gb = (b: number) => `${(b / 1e9).toFixed(1)} GB`
const ribu = (n: number) => n >= 1e6 ? `${(n / 1e6).toFixed(1)} jt` : n >= 1e3 ? `${(n / 1e3).toFixed(0)} rb` : String(n)

const Meter: React.FC<{ nilai: number; batas: number; label?: string }> = ({ nilai, batas, label }) => {
  const persen = batas ? Math.min(100, (nilai / batas) * 100) : 0
  const tingkat = persen >= 90 ? 'merah' : persen >= 70 ? 'kuning' : 'hijau'
  return (
    <div className="pn-meter-wadah">
      <div className="pn-meter" role="meter" aria-valuenow={Math.round(persen)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
        <i className={tingkat} style={{ width: `${persen}%` }} />
      </div>
      <span className="pn-redup kecil">{Math.round(persen)}% terpakai</span>
    </div>
  )
}

const HalKuota: React.FC = () => {
  const [d, galat] = useData<Kuota>('/kuota', 60000)
  if (!d) return <div className="pn-isi"><Kepala judul="Kuota" /><Muat galat={galat} /></div>
  const c = d.claude, e = d.elevenlabs
  const maksStaf = Math.max(1, ...c.per_staf.map(s => s.biaya))
  return (
    <div className="pn-isi">
      <Kepala judul="Kuota" sub={`Pemakaian kuota AI & layanan, dan kesehatan server. Diperbarui ${waktu(d.diperbarui)}.`} />
      {d.peringatan.length === 0
        ? <div className="pn-info pn-aman"><Ikon n="setuju" />Semua aman — tidak ada kuota yang menipis dan semua layanan berjalan.</div>
        : <div className="pn-peringatan">{d.peringatan.map(([j, t], i) => <div key={i} className={j === 'merah' ? 'pn-galat' : 'pn-info pn-waspada'}><Ikon n="peringatan" />{t}</div>)}</div>}

      <div className="pn-kuota-grid">
        <section className="pn-kartu">
          <h3>Claude (otak tim)</h3>
          <p className="pn-redup">Paket Pro tidak menampilkan sisa kuota, jadi ini dihitung dari catatan kerja tim{c.catatan_sejak ? ` sejak ${waktu(c.catatan_sejak)}` : ''}. Batas kuota direset tiap 5 jam, plus batas mingguan.</p>
          <div className="pn-kuota-angka">
            {([['5 jam terakhir', c.jam5], ['Hari ini', c.hari], ['7 hari', c.minggu]] as [string, RingkasClaude][]).map(([l, r]) => (
              <div key={l}><span>{l}</span><b>{r.panggilan}</b><small>pekerjaan · {ribu(r.keluar)} token tulis · ≈${r.biaya}</small></div>))}
          </div>
          <p className={c.limit_minggu ? 'pn-diubah' : 'pn-redup'}>
            {c.limit_minggu ? <>Kena limit {c.limit_minggu}× dalam 7 hari{c.limit_terakhir ? ` · terakhir ${waktu(c.limit_terakhir.waktu)} (${c.limit_terakhir.siapa})` : ''}</> : 'Tidak kena limit dalam 7 hari.'}
          </p>
        </section>

        <section className="pn-kartu">
          <h3>ElevenLabs</h3>
          {e.galat ? <p className="pn-galat">{e.galat}</p> : <>
            <p className="pn-kuota-besar"><b>{(e.batas! - e.pakai!).toLocaleString('id-ID')}</b> <span className="pn-redup">kredit tersisa dari {e.batas!.toLocaleString('id-ID')}</span></p>
            <Meter nilai={e.pakai!} batas={e.batas!} label="Kredit ElevenLabs" />
            <p className="pn-redup">Paket {e.paket}{e.reset ? ` · reset ${waktu(e.reset)}` : ''} · dipakai untuk efek suara & suara cadangan.</p>
          </>}
        </section>

        <section className="pn-kartu">
          <h3>Gemini (suara narasi)</h3>
          <p className="pn-redup">Kuota gratis ±10 permintaan per model per hari; bila habis otomatis pindah model, lalu ke ElevenLabs.</p>
          {Object.keys(d.gemini).length === 0 ? <p className="pn-redup">Belum ada permintaan hari ini.</p> :
            Object.entries(d.gemini).map(([m, g]) => (
              <div key={m} className="pn-baris-kuota"><span>{m}</span><Meter nilai={g.ok + g.gagal} batas={10} label={m} />
                <small className="pn-redup">{g.ok} berhasil{g.gagal ? ` · ${g.gagal} gagal` : ''}</small></div>))}
        </section>

        <section className="pn-kartu">
          <h3>YouTube (unggah)</h3>
          <p className="pn-kuota-besar"><b>{d.youtube.upload}</b> <span className="pn-redup">video diunggah hari ini</span></p>
          <Meter nilai={d.youtube.unit} batas={d.youtube.batas} label="Kuota YouTube" />
          <p className="pn-redup">Perkiraan {d.youtube.unit.toLocaleString('id-ID')} dari {d.youtube.batas.toLocaleString('id-ID')} unit harian (±6 unggahan per hari per project Google).</p>
        </section>

        <section className="pn-kartu">
          <h3>Ruang disk server</h3>
          <p className="pn-kuota-besar"><b>{gb(d.disk.bebas)}</b> <span className="pn-redup">kosong dari {gb(d.disk.total)}</span></p>
          <Meter nilai={d.disk.terpakai} batas={d.disk.total} label="Disk" />
          <p className="pn-redup">Video &amp; audio produksi {gb(d.disk.output)} · proyek film studio {gb(d.disk.studio)}. Video yang sudah tayang &gt; 7 hari dihapus otomatis.</p>
        </section>

        <section className="pn-kartu">
          <h3>Layanan</h3>
          <ul className="pn-layanan">{Object.entries(d.layanan).map(([u, st]) => (
            <li key={u}><span>{LABEL_LAYANAN[u] ?? u}</span><Chip jenis={st === 'active' ? 'hijau' : 'merah'}>{st === 'active' ? 'berjalan' : st}</Chip></li>))}</ul>
        </section>
      </div>

      <h3 className="pn-sub">Pemakaian Claude per karyawan (7 hari)</h3>
      {c.per_staf.length === 0 ? <div className="pn-kartu pn-kosong">Belum ada catatan — mulai terisi sejak pencatatan dipasang.</div> : (
        <div className="pn-tabel-wadah"><table className="pn-tabel">
          <thead><tr><th>Karyawan</th><th>Pekerjaan</th><th>Token tulis</th><th>Token baca</th><th className="lebar">Porsi pemakaian (setara biaya API)</th></tr></thead>
          <tbody>{c.per_staf.map(s => (
            <tr key={s.staf}><td>{s.staf}</td><td>{s.panggilan}</td><td>{ribu(s.keluar)}</td><td>{ribu(s.masuk)}</td>
              <td className="lebar"><div className="pn-bar"><i style={{ width: `${(s.biaya / maksStaf) * 100}%` }} /></div><small className="pn-redup">≈${s.biaya}</small></td></tr>))}</tbody>
        </table></div>
      )}
      <p className="pn-redup kecil">Angka "≈$" adalah perkiraan setara harga API untuk membandingkan siapa yang paling boros — paket Pro tidak ditagih per pemakaian. Untuk menghemat, turunkan model karyawan di menu Tim &amp; AI.</p>
    </div>
  )
}

// ===================================================================== Keputusan & Pedoman
const HalPedoman: React.FC = () => {
  const [kep, g1] = useData<Record<string, string>[]>('/keputusan', 60000)
  const [tim] = useData<Staf[]>('/tim', 60000)
  if (!kep) return <div className="pn-isi"><Kepala judul="Keputusan & Pedoman" /><Muat galat={g1} /></div>
  return (
    <div className="pn-isi">
      <Kepala judul="Keputusan & Pedoman" sub="Keputusan Bos dibaca semua karyawan sebelum bekerja; pedoman = aturan hasil belajar yang Bos setujui." />
      <div className="pn-tabel-wadah"><table className="pn-tabel">
        <thead><tr><th>Tanggal</th><th>Kategori</th><th className="lebar">Keputusan</th><th>Berlaku</th></tr></thead>
        <tbody>{kep.map((k, i) => <tr key={i}><td>{k['Tanggal']}</td><td><Chip>{k['Kategori']}</Chip></td><td className="lebar">{k['Keputusan']}</td><td>{k['Berlaku untuk']}</td></tr>)}</tbody>
      </table></div>
      <h3 className="pn-sub">Pedoman tiap karyawan</h3>
      {(tim ?? []).filter(s => s.pedoman.trim()).map(s => (
        <details key={s.id} className="pn-kartu pn-lipat"><summary><b>{s.nama}</b> · {s.jabatan}</summary><pre className="pn-pre">{s.pedoman}</pre></details>
      ))}
    </div>
  )
}

// ===================================================================== Jurnal
const HalJurnal: React.FC = () => {
  const [j, galat] = useData<string[]>('/jurnal?n=200', 10000)
  const [cari, setCari] = useState('')
  if (!j) return <div className="pn-isi"><Kepala judul="Jurnal Kerja" /><Muat galat={galat} /></div>
  const tampil = j.filter(x => x.toLowerCase().includes(cari.toLowerCase()))
  return (
    <div className="pn-isi">
      <Kepala judul="Jurnal Kerja" sub="Semua percakapan & hasil kerja tim (sama dengan #aktivitas). Karyawan membaca jurnal ini sebelum menjawab chat."
        kanan={<input className="pn-cari" placeholder="Cari…" value={cari} onChange={e => setCari(e.target.value)} />} />
      <ul className="pn-jurnal">{tampil.map((x, i) => {
        const m = x.match(/^(\S+ \S+) · (\w+): (.*)$/)
        return m ? <li key={i}><time>{m[1].slice(5)}</time><b>{m[2]}</b><span>{m[3]}</span></li> : <li key={i}><span>{x}</span></li>
      })}</ul>
    </div>
  )
}

// ===================================================================== Operasional
interface Operasional { layanan: Record<string, string>; timer: { unit: string; berikut: number; terakhir: number }[]; status: string; log: string }
const NAMA_LAYANAN: Record<string, string> = {
  'office-ui': 'Kantor web', 'office-server': 'Server kantor', 'kantor-gateway': 'Gerbang login', 'kantor-chat': 'Chat karyawan',
  'discord-bot': 'Bot Discord', caddy: 'HTTPS (Caddy)',
}
const NAMA_TIMER: Record<string, string> = {
  'kantor-harian.timer': 'Produksi harian (05.00)', 'kantor-rencana.timer': 'Jadwal mingguan (Kamis 20.00)', 'kantor-sync-youtube.timer': 'Sinkron YouTube (30 menit)',
}
const HalOperasional: React.FC = () => {
  const [d, galat, muat] = useData<Operasional>('/operasional', 10000)
  const [pesan, setPesan] = useState<string | null>(null)
  const [sibuk, setSibuk] = useState(false)
  const jalankan = async (aksi: string, tanya: string) => {
    if (!confirm(tanya)) return
    setSibuk(true); setPesan(null)
    try { const r = await minta<{ pesan: string }>(`/operasional/${aksi}`, {}); setPesan(r.pesan); muat() }
    catch (e) { setPesan(`⚠️ ${(e as Error).message}`) } finally { setSibuk(false) }
  }
  if (!d) return <div className="pn-isi"><Kepala judul="Layanan & log" /><Muat galat={galat} /></div>
  const jam = (t: number) => (t ? new Date(t).toLocaleString('id-ID', WIB) : '-')
  return (
    <div className="pn-isi">
      <Kepala judul="Layanan & log" sub="Layanan server, jadwal otomatis, kendali produksi, dan log hari ini." />
      <div className="pn-grid kecil">
        <div className="pn-kartu"><h3>Layanan</h3>{Object.entries(d.layanan).map(([u, s]) => (
          <div key={u} className="pn-baris pisah"><span>{NAMA_LAYANAN[u] ?? u}</span><Chip jenis={s === 'active' ? 'hijau' : 'merah'}>{s === 'active' ? 'aktif' : s}</Chip></div>))}</div>
        <div className="pn-kartu"><h3>Jadwal otomatis</h3>{d.timer.map(t => (
          <div key={t.unit} className="pn-baris pisah"><span>{NAMA_TIMER[t.unit] ?? t.unit}</span><span className="pn-redup">berikut: {jam(t.berikut)}</span></div>))}</div>
        <div className="pn-kartu"><h3>Kendali</h3>
          <div className="pn-aksi kolom">
            <button className="pn-tombol" disabled={sibuk} onClick={() => jalankan('lanjutkan', 'Lanjutkan produksi hari ini dari tahap terakhir?')}>▶ Lanjutkan produksi</button>
            <button className="pn-tombol" disabled={sibuk} onClick={() => jalankan('produksi', 'Mulai produksi hari ini (bila belum ada)?')}>＋ Mulai produksi</button>
            <button className="pn-tombol" disabled={sibuk} onClick={() => jalankan('jadwal', 'Minta tim menyusun jadwal 7 hari berikutnya?')}>◷ Susun jadwal minggu depan</button>
            <button className="pn-tombol" disabled={sibuk} onClick={() => jalankan('sinkron-youtube', 'Sinkronkan status & views YouTube sekarang?')}>↻ Sinkron YouTube</button>
          </div>
          {pesan && <pre className="pn-pre kecil">{pesan}</pre>}
        </div>
      </div>
      <div className="pn-kartu"><h3>Status produksi</h3><pre className="pn-pre">{d.status}</pre></div>
      <div className="pn-kartu"><h3>Log produksi hari ini</h3><pre className="pn-pre gelap">{d.log}</pre></div>
    </div>
  )
}

// ===================================================================== Segera hadir
const RENCANA: Partial<Record<IdHalaman, string>> = {
  analisis: 'Laporan mingguan Tari: video mana yang paling ditonton sampai habis, kapan penonton menggeser, dan usulan perbaikan yang menunggu persetujuan Bos.',
  pengaturan: 'Jam produksi & tayang, daftar penyetuju, notifikasi, dan platform tujuan unggah.',
}
// ===================================================================== Pengaturan umum
interface Umum { persetujuan: 'manual' | 'otomatis'; hapus_hari: number; pengguna: string | null; password_diubah: string | null }

const HalPengaturan: React.FC = () => {
  const [d, galat, muat] = useData<Umum>('/pengaturan')
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const [pw, setPw] = useState({ lama: '', baru: '', ulang: '' })
  const [pwPesan, setPwPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const [sibuk, setSibuk] = useState(false)
  if (!d) return <div className="pn-isi"><Kepala judul="Aturan kerja" /><Muat galat={galat} /></div>
  const simpan = async (data: Partial<Umum>, konfirmasi?: string) => {
    if (konfirmasi && !confirm(konfirmasi)) return
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>('/pengaturan/umum', data)).pesan }); muat() }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) }
  }
  const gantiPw = async (e: React.FormEvent) => {
    e.preventDefault(); setSibuk(true); setPwPesan(null)
    try { setPwPesan({ ok: true, teks: (await minta<{ pesan: string }>('/pengaturan/password', pw)).pesan }); setPw({ lama: '', baru: '', ulang: '' }); muat() }
    catch (er) { setPwPesan({ ok: false, teks: (er as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <div className="pn-isi pn-pengaturan">
      <Kepala judul="Aturan kerja" sub="Aturan kerja kantor secara umum. Perubahan langsung berlaku dan dicatat di jurnal tim." />
      {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}

      <section className="pn-kartu">
        <h3><Ikon n="setuju" ukuran={17} /> Persetujuan video</h3>
        <p className="pn-redup">Siapa yang memutuskan video boleh tayang.</p>
        <div className="pn-pilihan">
          <label className={`pn-opsi${d.persetujuan === 'manual' ? ' pilih' : ''}`}>
            <input type="radio" name="persetujuan" checked={d.persetujuan === 'manual'} onChange={() => simpan({ persetujuan: 'manual' })} />
            <span><b>Manual (disarankan)</b><small>Bos menonton & menekan ✅/❌ setiap video sebelum tayang.</small></span>
          </label>
          <label className={`pn-opsi${d.persetujuan === 'otomatis' ? ' pilih' : ''}`}>
            <input type="radio" name="persetujuan" checked={d.persetujuan === 'otomatis'}
              onChange={() => simpan({ persetujuan: 'otomatis' }, 'Aktifkan persetujuan otomatis? Video yang LOLOS QC Laras akan langsung dijadwalkan tayang tanpa ditonton Bos dulu.')} />
            <span><b>Otomatis bila lolos QC</b><small>Video yang lolos QC Laras langsung dijadwalkan tayang. Yang tidak lolos tetap menunggu ✅ Bos.</small></span>
          </label>
        </div>
      </section>

      <section className="pn-kartu">
        <h3><Ikon n="film" ukuran={17} /> Penyimpanan video</h3>
        <p className="pn-redup">Video yang sudah tayang di YouTube dihapus dari server setelah beberapa hari untuk menghemat disk; panel memutarnya dari YouTube. Naskah, laporan, & thumbnail tetap disimpan.</p>
        <label className="pn-bidang" style={{ maxWidth: 320, marginTop: 10 }}><span>Hapus dari server setelah</span>
          <select value={d.hapus_hari} onChange={e => simpan({ hapus_hari: Number(e.target.value) })}>
            {[3, 7, 14, 30].map(n => <option key={n} value={n}>{n} hari setelah tayang</option>)}
            <option value={0}>Jangan pernah dihapus</option>
          </select>
        </label>
      </section>

      <section className="pn-kartu">
        <h3><Ikon n="kunci" ukuran={17} /> Login panel</h3>
        <p className="pn-redup">Pengguna: <b>{d.pengguna ?? '—'}</b>{d.password_diubah ? ` · password terakhir diganti ${waktu(d.password_diubah)}` : ''}</p>
        <form className="pn-kunci-form" onSubmit={gantiPw} autoComplete="off" style={{ maxWidth: 420, marginTop: 10 }}>
          <label><span>Password lama</span><input type="password" value={pw.lama} onChange={e => setPw(x => ({ ...x, lama: e.target.value }))} autoComplete="current-password" required /></label>
          <label><span>Password baru (minimal 12 karakter)</span><input type="password" value={pw.baru} onChange={e => setPw(x => ({ ...x, baru: e.target.value }))} autoComplete="new-password" minLength={12} required /></label>
          <label><span>Ulangi password baru</span><input type="password" value={pw.ulang} onChange={e => setPw(x => ({ ...x, ulang: e.target.value }))} autoComplete="new-password" minLength={12} required /></label>
          <div className="pn-aksi"><button className="pn-tombol hijau" disabled={sibuk}>{sibuk ? 'Menyimpan…' : 'Ganti password'}</button></div>
        </form>
        {pwPesan && <div className={pwPesan.ok ? 'pn-info' : 'pn-galat'} style={{ marginTop: 10 }}><Ikon n={pwPesan.ok ? 'setuju' : 'peringatan'} />{pwPesan.teks}</div>}
      </section>

      <section className="pn-kartu">
        <h3><Ikon n="jam" ukuran={17} /> Zona waktu</h3>
        <p className="pn-redup">Semua jadwal memakai <b>WIB (Asia/Jakarta)</b>. Pilihan zona waktu lain menyusul bersama edisi lokal.</p>
      </section>
    </div>
  )
}

// ===================================================================== Saklar utama
interface Saklar {
  lampu: 'hijau' | 'kuning' | 'merah'; judul: string; alasan: { teks: string; halaman: string | null }[]; jeda: boolean; berjalan: number
  berikut: { unit: string; berikut: number } | null; layanan: Record<string, string>; selesai: number; total: number
  lisensi: { aktif: boolean; jenis?: string }; pc: boolean
}
const TIMER_SAKLAR: Record<string, string> = { 'kantor-harian.timer': 'Produksi harian', 'kantor-slot.timer': 'Produksi slot', 'kantor-rencana.timer': 'Rencana mingguan' }
const jamBerikut = (ms: number) => new Date(ms).toLocaleString('id-ID', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

/** Satu lampu + satu tombol untuk seluruh kantor. `ringkas` = kartu kecil di Beranda. */
export const SaklarUtama: React.FC<{ ringkas?: boolean }> = ({ ringkas }) => {
  const [d, galat, muat] = useData<Saklar>('/saklar', 6000)
  const [sibuk, setSibuk] = useState<string | null>(null)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const aksi = async (a: string, konfirmasi?: string) => {
    if (konfirmasi && !confirm(konfirmasi)) return
    setSibuk(a); setPesan(null)
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>(`/saklar/${a}`, {})).pesan }); setTimeout(muat, 1500) }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) } finally { setSibuk(null) }
  }
  if (!d) return ringkas ? null : <Muat galat={galat} />
  const tombol = (
    <div className="pn-aksi">
      {d.jeda
        ? <button className="pn-tombol hijau besar" disabled={!!sibuk} onClick={() => aksi('jalan')}><Ikon n="main" ukuran={18} />Jalankan semua</button>
        : <button className="pn-tombol besar" disabled={!!sibuk} onClick={() => aksi('jeda', 'Jeda semua jadwal produksi? Produksi yang sedang berjalan dibiarkan selesai; jadwal berikutnya tidak dimulai sampai Anda menekan Jalankan semua.')}><Ikon n="jeda" ukuran={18} />Jeda semua</button>}
      <button className="pn-tombol" disabled={!!sibuk} onClick={() => aksi('mulai-ulang', 'Nyalakan ulang semua layanan kantor? Panel terputus sebentar (±15 detik).')}><Ikon n="balik" ukuran={16} />Mulai ulang</button>
      {ringkas && <a className="pn-tombol" href="#/setup">Detail</a>}
    </div>
  )
  return (
    <section className={`pn-saklar ${d.lampu}${ringkas ? ' ringkas' : ''}`} aria-live="polite">
      <div className="pn-saklar-kepala">
        <span className="pn-saklar-lampu" aria-hidden="true" />
        <div className="pn-saklar-judul">
          <b>{d.judul}</b>
          <span className="pn-redup">
            {d.berjalan ? `${d.berjalan} pekerjaan produksi sedang berjalan · ` : ''}
            {d.jeda ? 'jadwal dijeda' : d.berikut ? `${TIMER_SAKLAR[d.berikut.unit] ?? 'Jadwal'} berikutnya ${jamBerikut(d.berikut.berikut)}` : 'belum ada jadwal'}
            {` · setup ${d.selesai}/${d.total}`}
          </span>
        </div>
        {!ringkas && tombol}
      </div>
      {d.alasan.length > 0 && (
        <ul className="pn-saklar-alasan">
          {d.alasan.slice(0, ringkas ? 2 : 6).map((a, i) => (
            <li key={i}>{a.halaman ? <a href={`#/${a.halaman}`}>{a.teks}</a> : a.teks}</li>
          ))}
        </ul>
      )}
      {!ringkas && (
        <div className="pn-saklar-komponen">
          <Chip jenis={d.lisensi.aktif ? 'hijau' : 'merah'}>Lisensi {d.lisensi.jenis === 'pemilik' ? 'pemilik' : d.lisensi.aktif ? 'aktif' : 'tidak aktif'}</Chip>
          {Object.entries(d.layanan).map(([u, v]) => <Chip key={u} jenis={v === 'active' ? 'hijau' : 'merah'}>{u}</Chip>)}
        </div>
      )}
      {ringkas && tombol}
      {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
    </section>
  )
}

// ===================================================================== Cek Setup (wizard)
interface LangkahSetup { id: string; grup: string; judul: string; status: 'ok' | 'belum' | 'peringatan' | 'opsional'; keterangan: string; halaman: IdHalaman | null; petunjuk: string | null; aksi: { id: string; label: string } | null }
interface Setup { langkah: LangkahSetup[]; selesai: number; total: number }
const IKON_SETUP: Record<string, [string, string]> = { ok: ['setuju', 'Beres'], belum: ['lewati', 'Perlu diisi'], peringatan: ['peringatan', 'Perhatikan'], opsional: ['info', 'Opsional'] }

const HalSetup: React.FC = () => {
  const [d, galat, muat] = useData<Setup>('/setup', 8000)  // deteksi otomatis: kunci/akun yang baru dihubungkan langsung terlihat
  const [memeriksa, setMemeriksa] = useState(false)
  const [pesanAksi, setPesanAksi] = useState<{ ok: boolean; teks: string } | null>(null)
  const jalankan = async (a: string) => {
    try { setPesanAksi({ ok: true, teks: (await minta<{ pesan: string }>(`/saklar/${a}`, {})).pesan }) }
    catch (e) { setPesanAksi({ ok: false, teks: (e as Error).message }) }
  }
  if (!d) return <div className="pn-isi"><Kepala judul="Kesehatan" /><Muat galat={galat} /></div>
  const grup = [...new Set(d.langkah.map(l => l.grup))]
  const beres = d.selesai === d.total
  const periksa = async () => { setMemeriksa(true); await muat(); setTimeout(() => setMemeriksa(false), 600) }
  const pertama = d.langkah.find(l => l.status === 'belum')
  return (
    <div className="pn-isi pn-setup">
      <Kepala judul="Kesehatan" sub="Saklar utama kantor dan pemeriksaan semua bagian — hijau berarti beres. Diperiksa ulang otomatis tiap beberapa detik."
        kanan={<button className="pn-tombol" onClick={periksa} disabled={memeriksa}><Ikon n="balik" ukuran={16} />{memeriksa ? 'Memeriksa…' : 'Periksa ulang'}</button>} />
      <SaklarUtama />
      {pesanAksi && <div className={pesanAksi.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesanAksi.ok ? 'setuju' : 'peringatan'} />{pesanAksi.teks}</div>}
      <div className={`pn-kartu pn-setup-ringkas${beres ? ' beres' : ''}`}>
        <div>
          <b>{beres ? 'Semua beres — kantor siap bekerja otomatis' : `${d.selesai} dari ${d.total} langkah wajib beres`}</b>
          <span className="pn-redup">{beres ? 'Langkah bertanda "Opsional" boleh dilewati.' : pertama ? `Berikutnya: ${pertama.judul}` : 'Periksa langkah bertanda kuning.'}</span>
        </div>
        <Meter nilai={d.selesai} batas={d.total} label="Kemajuan setup" />
      </div>
      {grup.map((g, gi) => (
        <section key={g} className="pn-setup-grup">
          <h3 className="pn-sub"><span className="pn-setup-no">{gi + 1}</span>{g}</h3>
          <ol className="pn-setup-daftar">{d.langkah.filter(l => l.grup === g).map(l => {
            const [ik, label] = IKON_SETUP[l.status]
            return (
              <li key={l.id} className={`pn-setup-langkah ${l.status}`}>
                <span className="pn-setup-ikon" aria-label={label}><Ikon n={ik} ukuran={20} /></span>
                <div className="pn-setup-isi">
                  <b>{l.judul}</b>
                  <span className="pn-redup">{l.keterangan}</span>
                  {l.petunjuk && l.status !== 'ok' && <span className="pn-setup-petunjuk"><Ikon n="info" ukuran={14} />{l.petunjuk}</span>}
                </div>
                <Chip jenis={l.status === 'ok' ? 'hijau' : l.status === 'belum' ? 'merah' : l.status === 'peringatan' ? 'kuning' : 'abu'}>{label}</Chip>
                {l.aksi && <button className="pn-tombol kecil hijau" onClick={() => jalankan(l.aksi!.id)}>{l.aksi.label}</button>}
                {l.halaman && l.status !== 'ok' && <a className="pn-tombol kecil" href={`#/${l.halaman}`}>Buka</a>}
              </li>)
          })}</ol>
        </section>
      ))}
    </div>
  )
}

// ===================================================================== Lisensi
interface StatusLisensi { aktif: boolean; jenis: 'pemilik' | 'lisensi'; alasan: string; label?: string; berlaku_sampai?: number; segar_sampai?: number; kunci_akhir?: string | null; komputer: string; admin: boolean }
interface Aktivasi { id: number; komputer: string; versi: string; pertama: string; terakhir: string; ip: string }
interface LisensiPembeli { id: number; kunci_akhir: string; label: string; kontak: string; dibuat: string; berlaku_sampai: string; dicabut: number; catatan: string; status: 'aktif' | 'habis' | 'dicabut'; aktivasi: Aktivasi[]; total_bayar: number }
const tgl = (detik?: number) => (detik ? new Date(detik * 1000).toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' }) : '-')
const rupiah = (n: number) => 'Rp' + n.toLocaleString('id-ID')

const HalLisensi: React.FC = () => {
  const [d, galat, muat] = useData<StatusLisensi>('/lisensi')
  const [kunci, setKunci] = useState('')
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const [sibuk, setSibuk] = useState(false)
  if (!d) return <div className="pn-isi"><Kepala judul="Lisensi" /><Muat galat={galat} /></div>
  const aktifkan = async (e: React.FormEvent) => {
    e.preventDefault(); setSibuk(true); setPesan(null)
    try { setPesan({ ok: true, teks: (await minta<{ pesan: string }>('/lisensi/aktivasi', { kunci })).pesan }); setKunci(''); muat() }
    catch (er) { setPesan({ ok: false, teks: (er as Error).message }) } finally { setSibuk(false) }
  }
  return (
    <div className="pn-isi pn-lisensi">
      <Kepala judul="Lisensi" sub="Lisensi mengaktifkan produksi & jadwal otomatis di komputer ini. Data Anda tetap aman walau lisensi habis." />
      <section className={`pn-kartu pn-lisensi-status ${d.aktif ? 'aktif' : 'mati'}`}>
        <span className="pn-setup-ikon"><Ikon n={d.aktif ? 'setuju' : 'kunci'} ukuran={22} /></span>
        <div>
          <b>{d.jenis === 'pemilik' ? 'Server pemilik — tidak memerlukan lisensi' : d.aktif ? `Aktif sampai ${tgl(d.berlaku_sampai)}` : 'Lisensi tidak aktif'}</b>
          <span className="pn-redup">{d.jenis === 'pemilik' ? 'Komputer ini memegang kunci tanda tangan lisensi.' : d.aktif
            ? `${d.label ? d.label + ' · ' : ''}kunci …${d.kunci_akhir} · diperiksa ulang otomatis tiap hari (boleh offline sampai ${tgl(d.segar_sampai)})`
            : d.alasan}</span>
          <span className="pn-redup">ID komputer: {d.komputer}</span>
        </div>
        <Chip jenis={d.aktif ? 'hijau' : 'merah'}>{d.aktif ? 'Aktif' : 'Berhenti'}</Chip>
      </section>
      {d.jenis !== 'pemilik' && (
        <section className="pn-kartu">
          <h3><Ikon n="kunci" ukuran={17} /> {d.aktif ? 'Ganti / perpanjang lisensi' : 'Aktifkan lisensi'}</h3>
          <p className="pn-redup">Masukkan kunci lisensi yang Anda terima (diawali <b>KAI-</b>). Satu kunci untuk 2 komputer (mis. laptop + VPS); ganti komputer → minta penjual mereset aktivasi.</p>
          <form className="pn-kunci-form" onSubmit={aktifkan} autoComplete="off" style={{ maxWidth: 460, marginTop: 10 }}>
            <label><span>Kunci lisensi</span><input value={kunci} onChange={e => setKunci(e.target.value)} placeholder="KAI-XXXXX-XXXXX-XXXXX-XXXXX" spellCheck={false} required /></label>
            <div className="pn-aksi"><button className="pn-tombol hijau" disabled={sibuk || kunci.trim().length < 10}>{sibuk ? 'Menghubungi server…' : 'Aktifkan'}</button></div>
          </form>
          {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'} style={{ marginTop: 10 }}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
        </section>
      )}
      {d.admin && <AdminLisensi />}
    </div>
  )
}

const AdminLisensi: React.FC = () => {
  const [d, galat, muat] = useData<{ tersedia: boolean; daftar: LisensiPembeli[] }>('/admin-lisensi')
  const [baru, setBaru] = useState({ label: '', kontak: '', hari: 30, catatan: '' })
  const [kunciBaru, setKunciBaru] = useState<string | null>(null)
  const [pesan, setPesan] = useState<{ ok: boolean; teks: string } | null>(null)
  const aksi = async (path: string, body: object, konfirmasi?: string) => {
    if (konfirmasi && !confirm(konfirmasi)) return
    try { const r = await minta<{ pesan: string; kunci?: string }>(path, body); setPesan({ ok: true, teks: r.pesan }); if (r.kunci) setKunciBaru(r.kunci); muat() }
    catch (e) { setPesan({ ok: false, teks: (e as Error).message }) }
  }
  if (!d) return <Muat galat={galat} />
  return (
    <>
      <h3 className="pn-sub" style={{ marginTop: 28 }}>Lisensi pembeli (khusus server pemilik)</h3>
      {pesan && <div className={pesan.ok ? 'pn-info' : 'pn-galat'}><Ikon n={pesan.ok ? 'setuju' : 'peringatan'} />{pesan.teks}</div>}
      {kunciBaru && (
        <div className="pn-kartu pn-kunci-baru">
          <b>Kunci baru — salin sekarang (tidak bisa ditampilkan lagi):</b>
          <code>{kunciBaru}</code>
          <div className="pn-aksi"><button className="pn-tombol" onClick={() => navigator.clipboard?.writeText(kunciBaru)}>Salin</button>
            <button className="pn-tombol" onClick={() => setKunciBaru(null)}>Sudah disalin</button></div>
        </div>
      )}
      <section className="pn-kartu">
        <h3><Ikon n="plus" ukuran={17} /> Buat kunci lisensi</h3>
        <form className="pn-kunci-form pn-lisensi-buat" onSubmit={e => { e.preventDefault(); aksi('/admin-lisensi/buat', baru); setBaru({ label: '', kontak: '', hari: 30, catatan: '' }) }}>
          <label><span>Nama pembeli</span><input value={baru.label} onChange={e => setBaru(x => ({ ...x, label: e.target.value }))} required /></label>
          <label><span>Kontak (WA/email)</span><input value={baru.kontak} onChange={e => setBaru(x => ({ ...x, kontak: e.target.value }))} /></label>
          <label><span>Masa aktif</span><select value={baru.hari} onChange={e => setBaru(x => ({ ...x, hari: Number(e.target.value) }))}>
            {[7, 30, 90, 180, 365].map(n => <option key={n} value={n}>{n} hari</option>)}</select></label>
          <label><span>Catatan</span><input value={baru.catatan} onChange={e => setBaru(x => ({ ...x, catatan: e.target.value }))} placeholder="mis. tanda jadi Rp77.000" /></label>
          <div className="pn-aksi"><button className="pn-tombol hijau">Buat kunci</button></div>
        </form>
      </section>
      {d.daftar.length === 0 ? <p className="pn-redup">Belum ada lisensi.</p> : d.daftar.map(l => (
        <section key={l.id} className="pn-kartu pn-lisensi-item">
          <div className="pn-lisensi-kepala">
            <div><b>{l.label}</b><span className="pn-redup">…{l.kunci_akhir} · {l.kontak || 'tanpa kontak'} · dibuat {waktu(l.dibuat)}</span></div>
            <Chip jenis={l.status === 'aktif' ? 'hijau' : l.status === 'habis' ? 'kuning' : 'merah'}>{l.status === 'aktif' ? `Aktif s.d. ${l.berlaku_sampai}` : l.status === 'habis' ? `Habis ${l.berlaku_sampai}` : 'Dicabut'}</Chip>
          </div>
          <p className="pn-redup">Komputer: {l.aktivasi.length ? l.aktivasi.map(a => `${a.komputer || '?'} (terakhir ${waktu(a.terakhir)})`).join(', ') : 'belum diaktifkan'} · Dibayar: {rupiah(l.total_bayar)}{l.catatan ? ` · ${l.catatan}` : ''}</p>
          <div className="pn-aksi">
            <button className="pn-tombol kecil" onClick={() => { const s = prompt('Berlaku sampai (YYYY-MM-DD):', l.berlaku_sampai); if (s) aksi(`/admin-lisensi/${l.id}/masa`, { sampai: s }) }}>Ubah masa aktif</button>
            <button className="pn-tombol kecil" onClick={() => { const j = prompt('Jumlah pembayaran (angka, rupiah):'); if (j) aksi(`/admin-lisensi/${l.id}/bayar`, { jumlah: Number(j.replace(/\D/g, '')), catatan: prompt('Catatan (opsional):') || '' }) }}>Catat bayar</button>
            <button className="pn-tombol kecil" disabled={!l.aktivasi.length} onClick={() => aksi(`/admin-lisensi/${l.id}/reset`, {}, `Lepas komputer ${l.label}? Pembeli bisa mengaktifkan di komputer baru.`)}>Reset komputer</button>
            <button className="pn-tombol kecil merah" onClick={() => aksi(`/admin-lisensi/${l.id}/cabut`, { ya: !l.dicabut }, l.dicabut ? undefined : `Cabut lisensi ${l.label}? Produksinya berhenti paling lambat 3 hari (masa tenggang offline).`)}>{l.dicabut ? 'Pulihkan' : 'Cabut'}</button>
          </div>
        </section>
      ))}
    </>
  )
}

// ===================================================================== Workflow (alur kerja hari ini)
interface Simpul {
  id: string; judul: string; siapa: string; status: 'selesai' | 'berjalan' | 'menunggu' | 'belum' | 'dilewati'; tugas: string; keluaran: string
  menit: number | null; mulai: string | null; selesai: string | null; perkiraan_mulai: string | null; berikut: string | null; model: string | null
}
interface AlurKanal { kanal: string; nama: string; jenis: string; status: string; keterangan: string; judul: string | null; topik: string | null; risiko: string | null; tayang: string | null; berjalan: boolean; simpul: Simpul[] }
interface Workflow { sekarang: string; aktif: boolean; jadwal_aktif: boolean; lampu: string; kanal: AlurKanal[] }

const IKON_SIMPUL: Record<string, string> = { riset: 'cari', naskah: 'pensil', adaptasi: 'tukar', suara: 'aktivitas', animasi: 'film', qc: 'setuju', paket: 'buku', persetujuan: 'kunci', tayang: 'tayang' }
const LABEL_STATUS: Record<Simpul['status'], [string, string]> = { selesai: ['hijau', 'Selesai'], berjalan: ['biru', 'Sedang dikerjakan'], menunggu: ['kuning', 'Menunggu Bos'], belum: ['abu', 'Belum mulai'], dilewati: ['abu', 'Dilewati'] }
const jam = (iso: string | null) => (iso ? new Date(iso).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' }) : '-')
const durasiAlur = (dtk: number) => {
  const d = Math.max(0, Math.floor(dtk)), h = Math.floor(d / 3600), m = Math.floor((d % 3600) / 60), s = d % 60
  return h ? `${h}j ${String(m).padStart(2, '0')}m` : `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

/** Teks timer satu kotak — bergerak tiap detik hanya bila AI sedang aktif / jadwal berjalan. */
function timerSimpul(n: Simpul, k: AlurKanal, w: Workflow, kini: number, selisih: number): { teks: string; progres?: number; mati?: boolean } {
  const t = (iso: string) => new Date(iso).getTime() + selisih
  if (n.status === 'selesai') return { teks: n.mulai && n.selesai ? `selesai ${jam(n.selesai)} · ${Math.max(1, Math.round((t(n.selesai) - t(n.mulai)) / 60000))} mnt` : 'selesai' }
  if (n.status === 'dilewati') return { teks: 'dilewati hari ini', mati: true }
  if (n.status === 'berjalan' && n.mulai) {
    const jalan = (kini - t(n.mulai)) / 1000
    const total = (n.menit ?? 10) * 60
    return { teks: `berjalan ${durasiAlur(jalan)}${jalan < total ? ` · ±${Math.ceil((total - jalan) / 60)} mnt lagi` : ' · hampir selesai'}`, progres: Math.min(0.97, jalan / total) }
  }
  if (n.status === 'berjalan') return { teks: 'sedang dikerjakan…', progres: 0.1 }
  if (n.status === 'menunggu') return { teks: 'menunggu Bos menonton & memutuskan' }
  if (n.id === 'persetujuan') return { teks: 'setelah paket siap' }
  if (!n.perkiraan_mulai) return { teks: 'menunggu tahap sebelumnya' }
  if (!w.jadwal_aktif) return { teks: 'tidak aktif — jadwal dijeda / lisensi', mati: true }
  const sisa = (t(n.perkiraan_mulai) - kini) / 1000
  if (n.id === 'tayang') return { teks: sisa > 0 ? `tayang dalam ${durasiAlur(sisa)} (${jam(n.perkiraan_mulai)})` : `jadwal tayang ${jam(n.perkiraan_mulai)}` }
  if (sisa <= 0) return { teks: k.berjalan ? 'menunggu giliran' : 'segera dimulai', mati: !k.berjalan && !w.aktif }
  return { teks: `mulai dalam ${durasiAlur(sisa)} · ±${jam(n.perkiraan_mulai)}` }
}

const HalWorkflow: React.FC = () => {
  const [w, galat] = useData<Workflow>('/workflow', 10000)
  const [pilih, setPilih] = useState<string | null>(null)
  const [buka, setBuka] = useState<string | null>(null)
  const [kini, setKini] = useState(Date.now())
  useEffect(() => { const t = setInterval(() => setKini(Date.now()), 1000); return () => clearInterval(t) }, [])
  if (!w) return <div className="pn-isi"><Kepala judul="Workflow" /><Muat galat={galat} /></div>
  const k = w.kanal.find(x => x.kanal === pilih) ?? w.kanal.find(x => x.berjalan) ?? w.kanal[0]
  const selisih = Date.now() - new Date(w.sekarang).getTime()  // samakan jam browser dengan jam server
  const n = k?.simpul.find(x => x.id === buka) ?? null
  return (
    <div className="pn-isi pn-alur">
      <Kepala judul="Workflow" sub="Alur kerja tim hari ini, kotak demi kotak. Tekan kotak untuk melihat apa yang dikerjakan & ke mana hasilnya diteruskan."
        kanan={<span className={`pn-alur-aktif ${w.aktif ? 'ya' : ''}`}><span className="titik" />{w.aktif ? 'AI sedang bekerja' : w.jadwal_aktif ? 'AI tidak aktif — menunggu jadwal' : 'Tidak aktif'}</span>} />
      {w.kanal.length === 0 ? <p className="pn-redup">Tidak ada produksi terjadwal hari ini.</p> : (
        <>
          <div className="pn-tab" role="tablist">
            {w.kanal.map(x => (
              <button key={x.kanal} role="tab" aria-selected={x.kanal === k.kanal} className={x.kanal === k.kanal ? 'aktif' : ''} onClick={() => setPilih(x.kanal)}>
                {x.berjalan && <span className="pn-alur-denyut" aria-label="sedang bekerja" />}{x.nama}
              </button>
            ))}
          </div>
          <div className="pn-alur-info">
            <b>{k.judul || k.topik || 'Topik belum ditentukan'}</b>
            <span className="pn-redup">{k.keterangan}{k.topik && k.judul !== k.topik ? ` · topik: ${k.topik}` : ''}{k.tayang ? ` · tayang ${k.tayang}` : ''}</span>
          </div>
          <div className="pn-alur-papan" role="list">
            {k.simpul.map((s, i) => {
              const tm = timerSimpul(s, k, w, kini, selisih)
              const [warna, label] = LABEL_STATUS[s.status]
              return (
                <React.Fragment key={s.id}>
                  <button role="listitem" className={`pn-alur-kotak ${s.status}${tm.mati ? ' mati' : ''}`} onClick={() => setBuka(s.id)} aria-label={`${s.judul}, ${label}. ${tm.teks}`}>
                    <span className="pn-alur-ikon"><Ikon n={IKON_SIMPUL[s.id] ?? 'info'} ukuran={18} /></span>
                    <span className="pn-alur-teks">
                      <b>{s.judul}</b>
                      <small>{s.siapa}{s.model ? ` · ${s.model}` : ''}</small>
                    </span>
                    <Chip jenis={warna}>{label}</Chip>
                    <span className="pn-alur-timer"><Ikon n="jam" ukuran={13} />{tm.teks}</span>
                    {tm.progres !== undefined && <span className="pn-alur-progres"><i style={{ width: `${tm.progres * 100}%` }} /></span>}
                  </button>
                  {i < k.simpul.length - 1 && <span className={`pn-alur-panah ${s.status === 'selesai' ? 'lewat' : ''}`} aria-hidden="true"><svg viewBox="0 0 40 16"><path d="M0 8h32M26 2l8 6-8 6" /></svg></span>}
                </React.Fragment>
              )
            })}
          </div>
          <p className="pn-redup pn-alur-catatan">Timer bergerak saat AI bekerja. Durasi adalah perkiraan dari rata-rata produksi sebelumnya; QC yang menemukan masalah bisa mengembalikan video ke tahap sebelumnya.</p>
        </>
      )}
      {n && k && (
        <div className="pn-modal-latar" onClick={() => setBuka(null)}>
          <div className="pn-modal pn-alur-modal" role="dialog" aria-modal="true" aria-label={n.judul} onClick={e => e.stopPropagation()}>
            <button className="pn-tutup" onClick={() => setBuka(null)} aria-label="Tutup">✕</button>
            <h2><Ikon n={IKON_SIMPUL[n.id] ?? 'info'} ukuran={18} />{n.judul}<Chip jenis={LABEL_STATUS[n.status][0]}>{LABEL_STATUS[n.status][1]}</Chip></h2>
            <p className="pn-redup">{k.nama} · dikerjakan <b>{n.siapa}</b>{n.model ? ` (model ${n.model})` : ''}</p>
            <dl className="pn-alur-detail">
              <dt>Waktu</dt>
              <dd>{n.status === 'selesai' ? `${jam(n.mulai)} – ${jam(n.selesai)}` : n.status === 'berjalan' ? `mulai ${jam(n.mulai)} · perkiraan ${n.menit ?? '?'} menit` :
                n.perkiraan_mulai ? `perkiraan mulai ${jam(n.perkiraan_mulai)}${n.menit ? ` · ±${n.menit} menit` : ''}` : 'menunggu tahap sebelumnya'}
                <span className="pn-alur-timer besar"><Ikon n="jam" ukuran={14} />{timerSimpul(n, k, w, kini, selisih).teks}</span></dd>
              <dt>Yang dikerjakan</dt>
              <dd>{n.tugas}{(k.judul || k.topik) && n.id !== 'tayang' && <><br /><span className="pn-redup">Topik hari ini: <b>{k.judul || k.topik}</b>{k.risiko ? ` · risiko ${k.risiko}` : ''}</span></>}</dd>
              <dt>Hasil</dt><dd>{n.keluaran}</dd>
              <dt>Diteruskan ke</dt>
              <dd>{n.berikut
                ? <button className="pn-tombol kecil" onClick={() => setBuka(n.berikut)}>→ {k.simpul.find(x => x.id === n.berikut)?.judul}</button>
                : <span>Akhir alur — video tayang di YouTube{k.tayang ? ` pukul ${k.tayang}` : ''}.</span>}</dd>
            </dl>
          </div>
        </div>
      )}
    </div>
  )
}

const SegeraHadir: React.FC<{ id: IdHalaman }> = ({ id }) => {
  const label = MENU.flatMap(g => g.item).find(m => m.id === id)?.label ?? id
  return (
    <div className="pn-isi">
      <Kepala judul={label} />
      <div className="pn-kartu pn-segera"><div className="pn-segera-label">Segera hadir</div><p>{RENCANA[id] ?? 'Halaman ini sedang disiapkan.'}</p></div>
    </div>
  )
}

// ===================================================================== Beranda: perlu tindakan Bos
interface RingkasBeranda { menunggu: number }
interface AlurRingkas {
  kanal: { nama: string; status: string; mode_aman?: boolean; gagal?: { galat: string } | null }[]
  sehat?: { claude?: { habis: boolean; reset?: string | null } }
}
interface SetupRingkas { langkah: { id: string; judul: string; status: string; keterangan: string; halaman: IdHalaman | null }[] }

const PerluTindakan: React.FC = () => {
  const [r] = useData<RingkasBeranda>('/ringkasan', 30000)
  const [a] = useData<AlurRingkas>('/alur', 30000)
  const [st] = useData<SetupRingkas>('/setup', 60000)
  const daftar: { teks: string; ke: string; jenis: 'kuning' | 'merah' }[] = []
  if (r?.menunggu) daftar.push({ teks: `${r.menunggu} video menunggu persetujuan`, ke: '#/persetujuan', jenis: 'kuning' })
  for (const k of a?.kanal ?? []) {
    if (k.status === 'terhenti' || k.gagal) daftar.push({ teks: `Produksi ${k.nama} terhenti${k.gagal ? ' — dicoba lagi otomatis' : ''}`, ke: '#/produksi', jenis: 'merah' })
    else if (k.mode_aman) daftar.push({ teks: `${k.nama} memakai mode aman (film sederhana) — cek hasilnya`, ke: '#/produksi', jenis: 'kuning' })
  }
  if (a?.sehat?.claude?.habis) daftar.push({ teks: `Kuota Claude habis${a.sehat.claude.reset ? ` — lanjut otomatis ±${a.sehat.claude.reset.slice(11, 16)}` : ''}`, ke: '#/kuota', jenis: 'kuning' })
  for (const l of st?.langkah ?? []) {
    if (l.status === 'belum' || l.status === 'peringatan')
      daftar.push({ teks: `${l.judul}: ${l.keterangan}`, ke: l.halaman ? `#/${l.halaman}` : '#/setup', jenis: l.status === 'belum' ? 'merah' : 'kuning' })
  }
  if (!daftar.length) return null
  return (
    <div className="pn-tindakan" role="status">
      <b>Perlu tindakan Bos</b>
      <ul>{daftar.slice(0, 6).map((d, i) => <li key={i}><Chip jenis={d.jenis}>{d.jenis === 'merah' ? 'penting' : 'cek'}</Chip> <a href={d.ke}>{d.teks}</a></li>)}</ul>
    </div>
  )
}

// ===================================================================== router
const Panel: React.FC<{ id: IdHalaman; onChat: (nama: string) => void }> = ({ id, onChat }) => {
  switch (id) {
    case 'persetujuan': return <HalPersetujuan />
    case 'jadwal': return <HalJadwal />
    case 'produksi': return <HalProduksi />
    case 'kinerja': return <HalKinerja />
    case 'konektor': case 'akun': return <HalKonektor bagian="akun" />
    case 'kunci': return <HalKonektor bagian="kunci" />
    case 'peran': return <HalPeran onChat={onChat} />
    case 'pedoman': return <HalPedoman />
    case 'jurnal': return <HalJurnal />
    case 'operasional': return <HalOperasional />
    case 'kuota': return <HalKuota />
    case 'pengaturan': return <HalPengaturan />
    case 'setup': return <HalSetup />
    case 'workflow': return new URLSearchParams(location.search).get('demo') === '1'   // ?demo=1 → simulasi (rekaman demo situs)
      ? <AlurKerja demo /> : <><PerluTindakan /><AlurKerja demo={false} /></>
    case 'lisensi': return <HalLisensi />
    default: return <SegeraHadir id={id} />
  }
}

export default Panel
