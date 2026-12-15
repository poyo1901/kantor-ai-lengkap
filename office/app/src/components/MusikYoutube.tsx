import React from 'react'

/* Musik saat agen bekerja dari PLAYLIST YOUTUBE pilihan Bos (Bos 2026-11-22: "lagu barat yang ada liriknya").
   Diputar lewat pemutar resmi YouTube (IFrame API) — legal, tidak mengunduh lagu. Pemutar tetap terlihat (aturan YouTube:
   minimal 200×200 px) di pojok kiri bawah. Main saat ada agen bekerja, jeda saat semua
   selesai. Tautan playlist disimpan di browser ini. Tanpa playlist → musik sintesis bawaan (suaraAlur). */

const KUNCI = 'alur-yt'
type YTPlayer = { playVideo(): void; pauseVideo(): void; nextVideo(): void; setVolume(v: number): void; setShuffle(b: boolean): void; getVideoData(): { title?: string; author?: string }; getPlayerState(): number; destroy(): void }
declare global { interface Window { YT?: { Player: new (el: HTMLElement, o: unknown) => YTPlayer }; onYouTubeIframeAPIReady?: () => void } }

export function ambilPlaylist(): string {
  try { return localStorage.getItem(KUNCI) ?? '' } catch { return '' }
}

/** Tautan YouTube → {list} atau {video}. Menerima tautan playlist, tautan video, atau ID playlist langsung. */
function urai(teks: string): { list?: string; video?: string } | null {
  const t = teks.trim()
  if (!t) return null
  if (/^(PL|OL|RD|UU|FL)[\w-]{10,}$/.test(t)) return { list: t }
  try {
    const u = new URL(t.startsWith('http') ? t : `https://${t}`)
    if (!/(^|\.)youtube\.com$|(^|\.)youtu\.be$|(^|\.)music\.youtube\.com$/.test(u.hostname)) return null
    const list = u.searchParams.get('list') ?? undefined
    const video = u.hostname.endsWith('youtu.be') ? u.pathname.slice(1) : u.searchParams.get('v') ?? undefined
    return list || video ? { list, video } : null
  } catch { return null }
}

let muatApi: Promise<void> | null = null
function apiYoutube(): Promise<void> {
  if (window.YT?.Player) return Promise.resolve()
  if (!muatApi) muatApi = new Promise(res => {
    const lama = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => { lama?.(); res() }
    const s = document.createElement('script')
    s.src = 'https://www.youtube.com/iframe_api'
    document.head.appendChild(s)
  })
  return muatApi
}

export default function MusikYoutube({ putar, onGanti }: { putar: boolean; onGanti: (ada: boolean) => void }) {
  const [tautan, setTautan] = React.useState(ambilPlaylist)
  const [isian, setIsian] = React.useState(tautan)
  const [atur, setAtur] = React.useState(!tautan)
  const [judul, setJudul] = React.useState('')
  const [main, setMain] = React.useState(false)
  const [galat, setGalat] = React.useState<string | null>(null)
  const wadah = React.useRef<HTMLDivElement>(null)
  const pemutar = React.useRef<YTPlayer | null>(null)
  const siap = React.useRef(false)
  const putarRef = React.useRef(putar)
  putarRef.current = putar

  React.useEffect(() => { onGanti(!!urai(tautan)) }, [tautan, onGanti])

  React.useEffect(() => {
    const u = urai(tautan)
    if (!u || !wadah.current) return
    let batal = false
    siap.current = false
    apiYoutube().then(() => {
      if (batal || !wadah.current || !window.YT) return
      const el = document.createElement('div')
      wadah.current.replaceChildren(el)
      pemutar.current = new window.YT.Player(el, {
        width: 240, height: 200, videoId: u.video,
        playerVars: { listType: u.list ? 'playlist' : undefined, list: u.list, loop: 1, playsinline: 1, rel: 0, modestbranding: 1, origin: location.origin },
        events: {
          onReady: () => {
            siap.current = true
            pemutar.current?.setVolume(45)
            if (u.list) pemutar.current?.setShuffle(true)
            if (putarRef.current) pemutar.current?.playVideo()
          },
          onStateChange: (e: { data: number }) => {
            setMain(e.data === 1)
            const d = pemutar.current?.getVideoData()
            if (d?.title) setJudul(`${d.title}${d.author ? ' — ' + d.author : ''}`)
          },
          onError: () => { setGalat('Lagu ini tidak boleh diputar di luar YouTube — lanjut ke lagu berikutnya'); pemutar.current?.nextVideo() },
        },
      })
    }).catch(() => setGalat('Pemutar YouTube tidak bisa dimuat'))
    return () => { batal = true; try { pemutar.current?.destroy() } catch { /* abaikan */ } pemutar.current = null; siap.current = false }
  }, [tautan])

  React.useEffect(() => {
    if (!siap.current || !pemutar.current) return
    if (putar) pemutar.current.playVideo()
    else pemutar.current.pauseVideo()
  }, [putar])

  const simpan = (e: React.FormEvent) => {
    e.preventDefault()
    const u = urai(isian)
    if (isian.trim() && !u) { setGalat('Tautan belum dikenali — tempel tautan playlist YouTube (berisi list=…)'); return }
    try { localStorage.setItem(KUNCI, isian.trim()) } catch { /* abaikan */ }
    setGalat(null); setTautan(isian.trim()); setAtur(false)
  }

  return (
    <div className="my" aria-label="Musik kerja">
      <div className="my-kepala">
        <span className={`my-titik${main ? ' my-main' : ''}`} aria-hidden="true" />
        <span className="my-judul" title={judul}>{tautan ? (judul || (putar ? 'Memuat lagu…' : 'Musik main saat agen bekerja')) : 'Musik kerja dari YouTube'}</span>
        {tautan && <button onClick={() => pemutar.current?.nextVideo()} title="Lagu berikutnya">Lewati</button>}
        <button onClick={() => setAtur(a => !a)} title="Ganti playlist">{atur ? 'Tutup' : 'Playlist'}</button>
      </div>
      {atur && (
        <form className="my-atur" onSubmit={simpan}>
          <label htmlFor="my-tautan">Tempel tautan playlist YouTube</label>
          <input id="my-tautan" value={isian} onChange={e => setIsian(e.target.value)} placeholder="https://www.youtube.com/playlist?list=…" />
          <div><button type="submit">Simpan</button>{tautan && <button type="button" onClick={() => { setIsian(''); try { localStorage.removeItem(KUNCI) } catch { /* */ } setTautan(''); setAtur(false) }}>Hapus (pakai musik bawaan)</button>}</div>
        </form>
      )}
      {galat && <p className="my-galat">{galat}</p>}
      <div className="my-pemutar" ref={wadah} hidden={!tautan} />
      <style>{CSS_MY}</style>
    </div>
  )
}

const CSS_MY = `
.my{position:fixed;left:clamp(12px,2vw,24px);bottom:clamp(12px,2vw,24px);z-index:60;width:264px;padding:10px 12px 12px;border-radius:14px;background:var(--ak-raise);border:1px solid var(--ak-line-strong);box-shadow:var(--ak-shadow);color:var(--ak-ink);font-size:12px}
.my-kepala{display:flex;align-items:center;gap:6px}
.my-titik{width:8px;height:8px;border-radius:50%;background:var(--ak-faint);flex:none}
.my-main{background:#3ddc84;animation:my-denyut 1.2s ease-in-out infinite}
@keyframes my-denyut{50%{box-shadow:0 0 0 4px rgba(61,220,132,.25)}}
.my-judul{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600}
.my-kepala button{border:1px solid var(--ak-line);background:var(--ak-card);color:var(--ak-soft);border-radius:7px;padding:3px 8px;font-size:11px;cursor:pointer}
.my-kepala button:hover{color:var(--ak-ink)}
.my-pemutar{margin-top:10px;width:240px;height:200px;border-radius:10px;overflow:hidden;background:#000}
.my-atur{display:flex;flex-direction:column;gap:6px;margin-top:10px}
.my-atur label{font-size:11px;color:var(--ak-muted)}
.my-atur input{padding:7px 9px;border-radius:8px;border:1px solid var(--ak-line-strong);background:var(--ak-paper);color:var(--ak-ink);font-size:12px}
.my-atur div{display:flex;gap:6px;flex-wrap:wrap}
.my-atur button{padding:6px 10px;border-radius:8px;border:1px solid var(--ak-line-strong);background:var(--ak-card);color:var(--ak-ink);font-size:11.5px;font-weight:600;cursor:pointer}
.my-atur button[type=submit]{background:#1d4ed8;border-color:#1d4ed8;color:#fff}
.my-galat{margin:8px 0 0;color:#ef5350;font-size:11.5px}
.my button:focus-visible,.my input:focus-visible{outline:2px solid #5b9be6;outline-offset:2px}
@media (prefers-reduced-motion: reduce){.my-main{animation:none}}
`
