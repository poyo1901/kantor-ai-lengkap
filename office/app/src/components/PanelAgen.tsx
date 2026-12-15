import React from 'react'
import { useGeser, CSS_GESER } from './geser'

/* Panel samping di halaman Alur Kerja: Hasil · Log · Chat untuk satu agen, tanpa pindah halaman.
   Chat tersimpan per agen di server dan memakai sesi Claude agen itu sendiri (ingat obrolan sebelumnya). */

export type TabAgen = 'hasil' | 'log' | 'chat'
interface Item { jenis: 'teks' | 'audio' | 'video' | 'gambar' | 'tautan' | 'info'; label: string; isi?: string; url?: string; tautan?: string }
interface Grup { kanal: string | null; nama: string; judul: string | null; item: Item[] }
interface Pesan { dari: 'bos' | 'agen'; teks: string; waktu: string }

const WARNA_KANAL: Record<string, string> = { asal: '#f59e0b', happy: '#38bdf8', konon: '#a78bfa', old: '#34d399' }

async function ambil<T>(url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Kantor': '1' }, body: JSON.stringify(body) })
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error((d as { error?: string }).error ?? `Gagal (${r.status})`)
  return d as T
}

export default function PanelAgen({ id, nama, jabatan, inisial, warna, bisaChat, tab, onTutup, onDepan, urutan = 0, z = 70 }: {
  id: string; nama: string; jabatan: string; inisial?: string; warna?: string; bisaChat: boolean; tab: TabAgen; onTutup: () => void
  onDepan?: () => void; urutan?: number; z?: number
}) {
  const geser = useGeser()
  const [hasil, setHasil] = React.useState<Grup[] | null>(null)
  const [log, setLog] = React.useState<string[] | null>(null)
  const [chat, setChat] = React.useState<{ pesan: Pesan[]; mengetik: boolean } | null>(null)
  const [galat, setGalat] = React.useState<string | null>(null)
  const [teks, setTeks] = React.useState('')
  const [kirimKah, setKirimKah] = React.useState(false)
  const bawah = React.useRef<HTMLDivElement>(null)
  const tutupRef = React.useRef<HTMLButtonElement>(null)

  React.useEffect(() => { setHasil(null); setLog(null); setChat(null); setGalat(null); tutupRef.current?.focus() }, [id])
  React.useEffect(() => {
    setGalat(null)
    if (tab === 'hasil') ambil<Grup[]>(`/kantor-api/agen/${id}/hasil`).then(setHasil).catch(e => setGalat(e.message))
    if (tab === 'log') ambil<string[]>(`/kantor-api/agen/${id}/log`).then(setLog).catch(e => setGalat(e.message))
  }, [id, tab])
  const muatChat = React.useCallback(() => ambil<{ pesan: Pesan[]; mengetik: boolean }>(`/kantor-api/agen/${id}/chat`).then(setChat).catch(e => setGalat(e.message)), [id])
  React.useEffect(() => {
    if (tab !== 'chat' || !bisaChat) return
    muatChat()
    const t = setInterval(muatChat, 2500)
    return () => clearInterval(t)
  }, [tab, bisaChat, muatChat])
  React.useEffect(() => { bawah.current?.scrollIntoView({ block: 'end' }) }, [chat?.pesan.length, chat?.mengetik])

  const kirim = async () => {
    const t = teks.trim()
    if (!t || kirimKah) return
    setKirimKah(true); setGalat(null)
    try { await ambil(`/kantor-api/agen/${id}/chat`, { teks: t }); setTeks(''); await muatChat() } catch (e) { setGalat((e as Error).message) } finally { setKirimKah(false) }
  }
  const sesiBaru = async () => {
    if (!confirm(`Mulai sesi baru dengan ${nama}? Percakapan sekarang diarsipkan dan ${nama} memulai dari awal.`)) return
    try { await ambil(`/kantor-api/agen/${id}/sesi-baru`, {}); await muatChat() } catch (e) { setGalat((e as Error).message) }
  }
  const JUDUL: Record<TabAgen, string> = { hasil: 'Hasil', log: 'Log', chat: 'Chat' }

  return (
    <aside className={`pg${geser.kelas}`} role="dialog" aria-label={`${nama} — ${tab}`} onClick={e => e.stopPropagation()}
      style={{ zIndex: z, right: 16 + (urutan % 6) * 28, top: 64 + (urutan % 6) * 28, borderTop: `3px solid ${warna ?? 'var(--ak-line-strong)'}`, ...geser.gaya }}
      onPointerDownCapture={onDepan} {...geser.pegangan}>
      <header className="pg-kepala">
        {inisial ? <span className="ak-ava" style={{ color: warna }}>{inisial}</span> : <span className="ak-ava ak-ava-kotak" />}
        <div><b>{nama} <span className="pg-jenis">{JUDUL[tab]}</span></b><small>{jabatan}</small></div>
        <button ref={tutupRef} className="ak-tutup pg-tutup" onClick={onTutup} aria-label="Tutup panel">×</button>
      </header>
      {galat && <p className="pg-galat" role="alert">{galat}</p>}

      {tab === 'hasil' && (
        <div className="pg-isi pg-gulir">
          {!hasil ? <p className="pg-redup">Memuat hasil…</p> : !hasil.length ? <p className="pg-redup">Belum ada hasil.</p> : hasil.map((g, i) => (
            <section key={i} className="pg-grup" style={{ ['--w' as string]: g.kanal ? WARNA_KANAL[g.kanal] : 'var(--ak-line-strong)' }}>
              <h3>{g.nama}</h3>{g.judul && <p className="pg-judul">{g.judul}</p>}
              {g.item.map((it, j) => (
                <div key={j} className={`pg-item pg-${it.jenis}`}>
                  <span className="pg-label">{it.label}</span>
                  {it.jenis === 'teks' && <pre>{it.isi}</pre>}
                  {it.jenis === 'info' && <p>{it.isi}</p>}
                  {it.jenis === 'audio' && it.url && <audio controls preload="none" src={it.url} />}
                  {it.jenis === 'video' && it.url && <video controls preload="metadata" src={it.url} />}
                  {it.jenis === 'gambar' && it.url && <a href={it.tautan ?? it.url} target="_blank" rel="noopener noreferrer"><img src={it.url} alt={it.label} loading="lazy" /></a>}
                  {it.jenis === 'tautan' && it.url && <a href={it.url} target="_blank" rel="noopener noreferrer">{it.isi}</a>}
                </div>
              ))}
            </section>
          ))}
        </div>
      )}

      {tab === 'log' && (
        <div className="pg-isi pg-gulir">
          {!log ? <p className="pg-redup">Memuat log…</p> : !log.length ? <p className="pg-redup">Belum ada catatan.</p> : (
            <ol className="pg-log">{log.map((l, i) => { const [w, ...r] = l.split(' · '); return <li key={i}><time>{w}</time><span>{r.join(' · ').replace(/^[^:]+:\s*/, '')}</span></li> })}</ol>
          )}
        </div>
      )}

      {tab === 'chat' && bisaChat && (
        <>
          <div className="pg-isi pg-gulir pg-chat">
            {!chat ? <p className="pg-redup">Memuat percakapan…</p> : !chat.pesan.length && <p className="pg-redup">Belum ada percakapan. {nama} mengingat obrolan di sesi ini sampai Bos memulai sesi baru.</p>}
            {chat?.pesan.map((p, i) => (
              <div key={i} className={`pg-pesan pg-${p.dari}`}><span>{p.teks}</span><time>{p.waktu.slice(11, 16).replace(':', '.')}</time></div>
            ))}
            {chat?.mengetik && <div className="pg-pesan pg-agen pg-mengetik"><span>{nama} sedang mengetik<i /><i /><i /></span></div>}
            <div ref={bawah} />
          </div>
          <form className="pg-tulis" onSubmit={e => { e.preventDefault(); kirim() }}>
            <textarea value={teks} onChange={e => setTeks(e.target.value)} rows={2} placeholder={`Tulis pesan untuk ${nama}…`} aria-label={`Pesan untuk ${nama}`}
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); kirim() } }} disabled={chat?.mengetik} />
            <div><button type="button" className="pg-sesi" onClick={sesiBaru}>Sesi baru</button>
              <button type="submit" className="pg-kirim" disabled={!teks.trim() || kirimKah || chat?.mengetik}>Kirim</button></div>
          </form>
        </>
      )}
      <style>{CSS_PG}</style>
    </aside>
  )
}

const CSS_PG = `
${CSS_GESER}
.pg{position:fixed;height:min(620px,calc(100vh - 90px));width:min(420px,calc(100vw - 32px));display:flex;flex-direction:column;background:var(--ak-tip);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);border:1px solid var(--ak-tip-line);border-radius:16px;box-shadow:var(--ak-shadow);color:var(--ak-ink);animation:pg-masuk .22s cubic-bezier(.2,.8,.2,1)}
@keyframes pg-masuk{from{opacity:0;transform:translateX(16px)}to{opacity:1;transform:none}}
.pg-kepala{display:flex;align-items:center;gap:12px;padding:16px 18px 10px;position:relative}
.pg-kepala b{display:block;font-size:15px}.pg-jenis{margin-left:6px;padding:2px 8px;border-radius:999px;background:var(--ak-card);border:1px solid var(--ak-line);font:600 10.5px var(--ak-mono);text-transform:uppercase;letter-spacing:.06em;color:var(--ak-soft);vertical-align:2px}
.pg-kepala{border-bottom:1px solid var(--ak-tip-line);padding-bottom:12px}.pg-kepala small{color:var(--ak-muted);font-size:12px}
.pg-tutup{position:absolute;top:12px;right:12px}
.pg-tab{display:flex;gap:4px;padding:0 14px 10px;border-bottom:1px solid var(--ak-tip-line)}
.pg-tab button{padding:7px 14px;border:1px solid transparent;border-radius:8px;background:none;color:var(--ak-muted);font-size:12.5px;font-weight:600;cursor:pointer}
.pg-tab button:hover{color:var(--ak-ink)}.pg-tab button.on{color:var(--ak-ink);background:var(--ak-card);border-color:var(--ak-line)}
.pg-isi{flex:1;min-height:0;overflow:auto;padding:12px 18px 16px}
.pg-gulir{scrollbar-width:thin;scrollbar-color:var(--ak-line-strong) transparent}
.pg-gulir::-webkit-scrollbar{width:10px}.pg-gulir::-webkit-scrollbar-thumb{background:var(--ak-line-strong);border-radius:10px;border:3px solid transparent;background-clip:padding-box}
.pg-redup{color:var(--ak-muted);font-size:12.5px}
.pg-galat{margin:8px 18px 0;color:#ef5350;font-size:12.5px}
.pg-grup{margin-bottom:16px;padding-left:10px;border-left:3px solid var(--w)}
.pg-grup h3{margin:0;font-size:13.5px}.pg-judul{margin:2px 0 6px;font-size:12px;color:var(--ak-muted)}
.pg-item{margin-top:8px}.pg-label{display:block;margin-bottom:3px;font:500 10px var(--ak-mono);text-transform:uppercase;letter-spacing:.06em;color:var(--ak-faint)}
.pg-item p{margin:0;font-size:12.5px;line-height:1.5;overflow-wrap:anywhere}
.pg-item pre{margin:0;max-height:260px;overflow:auto;padding:10px;border-radius:8px;background:var(--ak-card);border:1px solid var(--ak-line);font:12.5px/1.55 var(--ak-sans);white-space:pre-wrap}
.pg-item audio{width:100%;height:36px}
.pg-item video{width:100%;max-height:360px;border-radius:8px;background:#000}
.pg-item img{display:block;max-width:100%;max-height:220px;border-radius:8px;border:1px solid var(--ak-line)}
.pg-item a{color:#4f8fe0;font-size:12.5px;overflow-wrap:anywhere}
.pg-log{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.pg-log li{display:grid;grid-template-columns:92px 1fr;gap:10px;font-size:12px;line-height:1.45;padding-bottom:8px;border-bottom:1px solid var(--ak-line)}
.pg-log time{font:10.5px var(--ak-mono);color:var(--ak-muted)}
.pg-chat{display:flex;flex-direction:column;gap:8px}
.pg-pesan{display:flex;flex-direction:column;max-width:86%}
.pg-pesan span{padding:8px 12px;border-radius:12px;font-size:13px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}
.pg-pesan time{margin-top:2px;font:10px var(--ak-mono);color:var(--ak-faint)}
.pg-bos{align-self:flex-end;align-items:flex-end}.pg-bos span{background:#1d4ed8;color:#fff;border-bottom-right-radius:4px}
.pg-agen{align-self:flex-start}.pg-agen span{background:var(--ak-card);border:1px solid var(--ak-line);border-bottom-left-radius:4px}
.pg-mengetik i{display:inline-block;width:4px;height:4px;margin-left:3px;border-radius:50%;background:var(--ak-muted);animation:pg-titik 1s infinite}
.pg-mengetik i:nth-child(2){animation-delay:.15s}.pg-mengetik i:nth-child(3){animation-delay:.3s}
@keyframes pg-titik{0%,100%{opacity:.3}50%{opacity:1}}
.pg-tulis{display:flex;flex-direction:column;gap:8px;padding:12px 14px 14px;border-top:1px solid var(--ak-tip-line)}
.pg-tulis textarea{width:100%;resize:none;padding:10px 12px;border-radius:10px;border:1px solid var(--ak-line-strong);background:var(--ak-paper);color:var(--ak-ink);font:13px var(--ak-sans)}
.pg-tulis textarea:focus{outline:2px solid #5b9be6;outline-offset:0}
.pg-tulis>div{display:flex;justify-content:space-between;gap:8px}
.pg-sesi,.pg-kirim{min-height:34px;padding:0 14px;border-radius:9px;font-size:12.5px;font-weight:700;cursor:pointer}
.pg-sesi{border:1px solid var(--ak-line-strong);background:none;color:var(--ak-soft)}
.pg-kirim{border:0;background:#1d4ed8;color:#fff}.pg-kirim:disabled{opacity:.5;cursor:default}
.pg-tab button:focus-visible,.pg-sesi:focus-visible,.pg-kirim:focus-visible{outline:2px solid #5b9be6;outline-offset:2px}
@media (prefers-reduced-motion: reduce){.pg,.pg-mengetik i{animation:none}}
`
