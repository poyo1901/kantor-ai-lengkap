import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import AlurKerja from './components/AlurKerja'

// Kantor AI: jendela memenuhi layar; ruangan (desain 756x564) di-zoom agar mengisi area kantor.
const ROOM_W = 756, ROOM_H = 756 * 3584 / 4800
function fitRoom() {
  const view = document.querySelector('.office-view') as HTMLElement | null
  if (!view || !view.clientWidth || !view.clientHeight) return  // tersembunyi (halaman panel lain) — pertahankan skala
  const s = Math.min(view.clientWidth / ROOM_W, view.clientHeight / ROOM_H)
  document.documentElement.style.setProperty('--room-scale', String(Math.max(0.3, s)))
}
const roomObserver = new ResizeObserver(fitRoom)
const waitView = setInterval(() => {
  const view = document.querySelector('.office-view')
  if (view) { roomObserver.observe(view); fitRoom(); clearInterval(waitView) }
}, 100)

// Pratinjau halaman Alur Kerja (prototipe): /?pratinjau=alur — tidak mengubah panel yang sedang dipakai
const pratinjau = new URLSearchParams(location.search).get('pratinjau')

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    {pratinjau === 'alur' ? <AlurKerja demo /> : pratinjau === 'alur-asli' ? <AlurKerja demo={false} /> : <App />}
  </React.StrictMode>,
)
