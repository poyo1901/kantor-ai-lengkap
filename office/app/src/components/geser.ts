import React from 'react'

/** Jendela yang bisa digeser: tahan klik di mana saja pada jendela (bukan tombol/isian/media/teks naskah) lalu seret.
 *  Kursor "grab" saat bisa digeser, "grabbing" saat sedang ditahan. Posisi kembali ke awal saat `reset` berubah. */
export function useGeser(reset?: unknown) {
  const [pos, setPos] = React.useState({ x: 0, y: 0 })
  const [seret, setSeret] = React.useState(false)
  const awal = React.useRef<{ px: number; py: number; x: number; y: number } | null>(null)
  React.useEffect(() => { setPos({ x: 0, y: 0 }) }, [reset])
  const turun = (e: React.PointerEvent<HTMLElement>) => {
    if (e.button !== 0) return
    if ((e.target as HTMLElement).closest('button,a,input,textarea,select,audio,video,label,pre,[role="tab"],[data-tanpa-geser]')) return
    awal.current = { px: e.clientX, py: e.clientY, x: pos.x, y: pos.y }
    e.currentTarget.setPointerCapture(e.pointerId)
    setSeret(true)
    e.preventDefault()
  }
  const gerak = (e: React.PointerEvent<HTMLElement>) => {
    const a = awal.current
    if (!a) return
    const x = a.x + e.clientX - a.px, y = a.y + e.clientY - a.py
    setPos({ x, y: Math.max(y, a.y - (a.py - 20)) })  // kursor tidak boleh lewat 20 px dari atas layar
  }
  const naik = (e: React.PointerEvent<HTMLElement>) => {
    if (!awal.current) return
    awal.current = null
    setSeret(false)
    try { e.currentTarget.releasePointerCapture(e.pointerId) } catch { /* abaikan */ }
  }
  return {
    gaya: { translate: `${pos.x}px ${pos.y}px` } as React.CSSProperties,
    kelas: seret ? ' geser-tahan' : ' geser-bisa',
    pegangan: { onPointerDown: turun, onPointerMove: gerak, onPointerUp: naik, onPointerCancel: naik },
  }
}

export const CSS_GESER = `
.geser-bisa{cursor:grab}
.geser-tahan{cursor:grabbing;user-select:none;-webkit-user-select:none;box-shadow:0 30px 70px -20px rgba(0,0,0,.85)!important}
.geser-tahan *{cursor:grabbing!important}
.geser-bisa button,.geser-bisa a,.geser-bisa [role="tab"]{cursor:pointer}
.geser-bisa input,.geser-bisa textarea,.geser-bisa pre{cursor:text}
`
