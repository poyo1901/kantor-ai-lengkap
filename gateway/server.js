// Kantor AI — gateway login di depan Claude-Office.
// Mode "gerbang" (VPS): Caddy memanggil /_gw/verify (forward_auth) untuk setiap request ke kantor;
// halaman login, aset, dan proses login/logout dilayani langsung oleh server ini.
// Mode "lokal" (PC Windows, KANTOR_GW_MODE=lokal): server ini sekaligus melayani panel versi build
// (KANTOR_GW_STATIK), meneruskan /api & /ws ke office-server dan /kantor-api ke kantor_api.py, serta
// menyediakan formulir "buat akun pertama" bila password belum dibuat. Tanpa Caddy.
// Tanpa dependensi: hanya modul bawaan Node 22.

import http from 'node:http'
import net from 'node:net'
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { fileURLToPath } from 'node:url'

const DIR = path.dirname(fileURLToPath(import.meta.url))
const HOME = process.env.KANTOR_GW_HOME || path.join(process.env.HOME || '.', '.kantor-gateway')
const PORT = Number(process.env.KANTOR_GW_PORT || 3400)
const SESSION_DAYS = Number(process.env.KANTOR_GW_SESSION_DAYS || 7)
const COOKIE = 'kantor_session'
const MAX_FAILS = 5
const LOCK_MINUTES = 15
const MODE = process.env.KANTOR_GW_MODE === 'lokal' ? 'lokal' : 'gerbang'
const STATIK = process.env.KANTOR_GW_STATIK ? path.resolve(process.env.KANTOR_GW_STATIK) : ''
const PORT_OFFICE = Number(process.env.KANTOR_OFFICE_PORT || 3334)
const PORT_API = Number(process.env.KANTOR_API_PORT || 3500)

fs.mkdirSync(HOME, { recursive: true, mode: 0o700 })

// Kunci penandatangan sesi: dibuat sekali, izin 600. Menghapus file ini = logout semua perangkat.
const secretFile = path.join(HOME, 'session-secret')
if (!fs.existsSync(secretFile)) fs.writeFileSync(secretFile, crypto.randomBytes(48).toString('hex'), { mode: 0o600 })
const SECRET = fs.readFileSync(secretFile, 'utf8').trim()

// Kredensial dibuat lewat `node set-password.js` (format JSON: user, salt, hash scrypt).
const credFile = path.join(HOME, 'credentials.json')
function loadCreds() {
  try { return JSON.parse(fs.readFileSync(credFile, 'utf8')) } catch { return null }
}

const loginTemplate = fs.readFileSync(path.join(DIR, 'public', 'login.html'), 'utf8')
const MIME = { '.css': 'text/css; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon' }

// ---------- sesi ----------
function sign(payload) {
  return crypto.createHmac('sha256', SECRET).update(payload).digest('base64url')
}
function makeSession(user) {
  const exp = Date.now() + SESSION_DAYS * 86400_000
  const payload = Buffer.from(JSON.stringify({ u: user, exp })).toString('base64url')
  return `${payload}.${sign(payload)}`
}
function readSession(req) {
  const raw = parseCookies(req.headers.cookie || '')[COOKIE]
  if (!raw) return null
  const [payload, sig] = raw.split('.')
  if (!payload || !sig) return null
  const expected = sign(payload)
  if (sig.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) return null
  try {
    const data = JSON.parse(Buffer.from(payload, 'base64url').toString())
    return data.exp > Date.now() ? data : null
  } catch { return null }
}
function parseCookies(header) {
  return Object.fromEntries(header.split(';').map(c => c.trim().split('=')).filter(p => p[0]).map(([k, ...v]) => [k, decodeURIComponent(v.join('='))]))
}
function sessionCookie(value, maxAgeSec) {
  // Lokal: panel hanya terbuka di 127.0.0.1 lewat http → tanpa Secure (agar semua browser menyimpan sesinya)
  return `${COOKIE}=${value}; Path=/; HttpOnly;${MODE === 'lokal' ? '' : ' Secure;'} SameSite=Lax; Max-Age=${maxAgeSec}`
}

// ---------- pembatasan percobaan login (per IP, di memori) ----------
const fails = new Map() // ip -> { count, until }
function clientIp(req) {
  return (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket.remoteAddress
}
function isLocked(ip) {
  const f = fails.get(ip)
  return f && f.until > Date.now()
}
function recordFail(ip) {
  const f = fails.get(ip) || { count: 0, until: 0 }
  f.count += 1
  if (f.count >= MAX_FAILS) { f.until = Date.now() + LOCK_MINUTES * 60_000; f.count = 0 }
  fails.set(ip, f)
}

function verifyPassword(creds, user, password) {
  if (!creds) return false
  const hash = crypto.scryptSync(password, Buffer.from(creds.salt, 'hex'), 64)
  const expected = Buffer.from(creds.hash, 'hex')
  const userOk = crypto.timingSafeEqual(
    crypto.createHash('sha256').update(user).digest(),
    crypto.createHash('sha256').update(creds.user).digest(),
  )
  return crypto.timingSafeEqual(hash, expected) && userOk
}

// ---------- halaman ----------
const ERRORS = {
  invalid: 'Nama pengguna atau kata sandi salah.',
  locked: `Terlalu banyak percobaan. Coba lagi dalam ${LOCK_MINUTES} menit.`,
  setup: 'Akun belum dibuat. Jalankan set-password.js di server.',
  pendek: 'Kata sandi minimal 12 karakter, dan kedua isian harus sama.',
  origin: 'Permintaan ditolak. Muat ulang halaman lalu coba lagi.',
}
function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
}
function renderLogin(res, errorKey, status = 200) {
  const msg = ERRORS[errorKey]
  let tpl = loginTemplate.replace('SISTEM AKTIF · VPS JAKARTA', MODE === 'lokal' ? 'SISTEM AKTIF · KOMPUTER INI' : 'SISTEM AKTIF · VPS JAKARTA')
  if (MODE === 'lokal' && !loadCreds()) {  // pertama kali di PC: buat akun pemilik
    tpl = tpl.replace('action="/login"', 'action="/_gw/buat-akun"')
      .replace('Khusus pemilik kantor. Masuk untuk memantau karyawan secara langsung.', 'Pertama kali: buat akun pemilik untuk membuka kantor di komputer ini.')
      .replace('autocomplete="current-password" required minlength="12" {{ARIA_ERROR}}>',
        'autocomplete="new-password" required minlength="12" {{ARIA_ERROR}}>\n          </div>\n          <div class="field">\n            <label for="ulang">ULANGI KATA SANDI</label>\n            <input id="ulang" name="ulang" type="password" autocomplete="new-password" required minlength="12">')
      .replace('<span>MASUK KANTOR</span>', '<span>BUAT AKUN</span>')
  }
  const html = tpl
    .replace('{{ERROR_BLOCK}}', msg ? `<p class="form-error" role="alert" id="form-error">${escapeHtml(msg)}</p>` : '')
    .replace('{{ARIA_ERROR}}', msg ? 'aria-describedby="form-error" aria-invalid="true"' : '')
  send(res, status, html, 'text/html; charset=utf-8')
}

function send(res, status, body, type, extra = {}) {
  res.writeHead(status, {
    'Content-Type': type,
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'same-origin',
    'X-Frame-Options': 'DENY',
    'Content-Security-Policy': "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    ...extra,
  })
  res.end(body)
}
function redirect(res, location, extra = {}) {
  res.writeHead(302, { Location: location, 'Cache-Control': 'no-store', ...extra })
  res.end()
}

function readBody(req, limit = 4096) {
  return new Promise((resolve, reject) => {
    let data = ''
    req.on('data', chunk => {
      data += chunk
      if (data.length > limit) { reject(new Error('too large')); req.destroy() }
    })
    req.on('end', () => resolve(data))
    req.on('error', reject)
  })
}

// Login hanya diterima dari halaman di domain yang sama (perlindungan CSRF tambahan selain SameSite).
function sameOrigin(req) {
  const origin = req.headers.origin
  if (!origin) return true
  try { return new URL(origin).host === req.headers.host } catch { return false }
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost')

  // Dipanggil Caddy untuk setiap request ke kantor.
  if (url.pathname === '/_gw/verify') {
    if (readSession(req)) { res.writeHead(200); return res.end() }
    // Request websocket tidak bisa mengikuti redirect — cukup 401.
    if (req.headers.upgrade || (req.headers['x-forwarded-uri'] || '').startsWith('/ws')) { res.writeHead(401); return res.end() }
    return redirect(res, '/login')
  }

  if (url.pathname.startsWith('/_gw/assets/')) {
    const file = path.normalize(path.join(DIR, 'public', 'assets', url.pathname.slice('/_gw/assets/'.length)))
    if (!file.startsWith(path.join(DIR, 'public', 'assets'))) return send(res, 404, 'Not found', 'text/plain')
    return fs.readFile(file, (err, buf) => {
      if (err) return send(res, 404, 'Not found', 'text/plain')
      res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'public, max-age=86400', 'X-Content-Type-Options': 'nosniff' })
      res.end(buf)
    })
  }

  if (url.pathname === '/login' && req.method === 'GET') {
    if (readSession(req)) return redirect(res, '/')
    return renderLogin(res, null)
  }

  if (url.pathname === '/login' && req.method === 'POST') {
    const ip = clientIp(req)
    if (!sameOrigin(req)) return renderLogin(res, 'origin', 403)
    if (isLocked(ip)) return renderLogin(res, 'locked', 429)
    const creds = loadCreds()
    if (!creds) return renderLogin(res, 'setup', 503)
    let form
    try { form = new URLSearchParams(await readBody(req)) } catch { return renderLogin(res, 'invalid', 400) }
    const user = (form.get('username') || '').trim()
    const password = form.get('password') || ''
    if (!verifyPassword(creds, user, password)) {
      recordFail(ip)
      console.log(`[login] gagal dari ${ip}`)
      return renderLogin(res, isLocked(ip) ? 'locked' : 'invalid', 401)
    }
    fails.delete(ip)
    console.log(`[login] berhasil: ${user} dari ${ip}`)
    return redirect(res, '/', { 'Set-Cookie': sessionCookie(makeSession(user), SESSION_DAYS * 86400) })
  }

  if (url.pathname === '/logout') {
    return redirect(res, '/login', { 'Set-Cookie': sessionCookie('', 0) })
  }

  if (MODE === 'lokal') return lokal(req, res, url)
  send(res, 404, 'Not found', 'text/plain')
})

// ---------- mode lokal (PC): akun pertama, panel build, & penerus API ----------
const MIME_PANEL = { ...MIME, '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json',
  '.jpg': 'image/jpeg', '.gif': 'image/gif', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.mp4': 'video/mp4' }
const dariKomputerIni = req => ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress)

async function lokal(req, res, url) {
  if (url.pathname === '/_gw/buat-akun' && req.method === 'POST') {
    if (loadCreds()) return redirect(res, '/login')  // akun sudah ada → tidak bisa ditimpa dari sini
    if (!sameOrigin(req) || !dariKomputerIni(req)) return renderLogin(res, 'origin', 403)
    let form
    try { form = new URLSearchParams(await readBody(req)) } catch { return renderLogin(res, 'invalid', 400) }
    const user = (form.get('username') || '').trim(), pw = form.get('password') || ''
    if (!user || pw.length < 12 || pw !== form.get('ulang')) return renderLogin(res, 'pendek', 400)
    const salt = crypto.randomBytes(16)
    fs.writeFileSync(credFile, JSON.stringify({ user, salt: salt.toString('hex'), hash: crypto.scryptSync(pw, salt, 64).toString('hex') }), { mode: 0o600 })
    console.log(`[akun] akun pemilik dibuat: ${user}`)
    return redirect(res, '/', { 'Set-Cookie': sessionCookie(makeSession(user), SESSION_DAYS * 86400) })
  }
  if (!readSession(req)) {
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/kantor-api/')) return send(res, 401, '{"galat":"belum masuk"}', 'application/json')
    return redirect(res, '/login')
  }
  if (url.pathname.startsWith('/kantor-api/') || url.pathname === '/kantor-api') return teruskan(req, res, PORT_API, req.url)
  if (url.pathname.startsWith('/api/')) return teruskan(req, res, PORT_OFFICE, req.url.slice(4))
  if (!STATIK) return send(res, 503, 'Panel belum di-build (KANTOR_GW_STATIK kosong)', 'text/plain')
  let file = path.normalize(path.join(STATIK, decodeURIComponent(url.pathname)))
  if (!file.startsWith(STATIK)) return send(res, 404, 'Not found', 'text/plain')
  if (!path.extname(file) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) file = path.join(STATIK, 'index.html')  // rute SPA
  fs.readFile(file, (err, buf) => {
    if (err) return send(res, 404, 'Not found', 'text/plain')
    res.writeHead(200, { 'Content-Type': MIME_PANEL[path.extname(file)] || 'application/octet-stream', 'X-Content-Type-Options': 'nosniff',
      'Cache-Control': file.endsWith('index.html') ? 'no-store' : 'public, max-age=3600' })
    res.end(buf)
  })
}

function teruskan(req, res, port, jalur) {
  if (!['GET', 'HEAD', 'OPTIONS'].includes(req.method) && !sameOrigin(req)) return send(res, 403, 'Permintaan lintas situs ditolak', 'text/plain')
  const headers = { ...req.headers, host: `localhost:${port}` }
  if (headers.origin) headers.origin = `http://localhost:${port}`  // office-server hanya menerima origin localhost
  delete headers.cookie  // sesi panel tidak perlu diteruskan ke layanan dalam
  const keluar = http.request({ host: '127.0.0.1', port, path: jalur, method: req.method, headers }, r => {
    res.writeHead(r.statusCode || 502, r.headers)
    r.pipe(res)
  })
  keluar.on('error', () => { if (!res.headersSent) send(res, 502, 'Layanan belum siap — coba muat ulang sebentar lagi', 'text/plain') })
  req.pipe(keluar)
}

// Websocket kantor visual (/ws) → office-server, hanya untuk sesi yang sudah masuk.
server.on('upgrade', (req, socket, head) => {
  if (MODE !== 'lokal' || !req.url.startsWith('/ws') || !readSession(req)) return socket.destroy()
  const dalam = net.connect(PORT_OFFICE, '127.0.0.1', () => {
    const baris = [`${req.method} ${req.url} HTTP/1.1`]
    for (let i = 0; i < req.rawHeaders.length; i += 2) {
      const k = req.rawHeaders[i]
      if (/^(cookie|host|origin)$/i.test(k)) continue
      baris.push(`${k}: ${req.rawHeaders[i + 1]}`)
    }
    baris.push(`Host: localhost:${PORT_OFFICE}`, `Origin: http://localhost:${PORT_OFFICE}`)
    dalam.write(baris.join('\r\n') + '\r\n\r\n')
    if (head?.length) dalam.write(head)
    socket.pipe(dalam).pipe(socket)
  })
  dalam.on('error', () => socket.destroy())
  socket.on('error', () => dalam.destroy())
})

server.listen(PORT, '127.0.0.1', () => {
  console.log(`Kantor AI gateway (${MODE}) di http://127.0.0.1:${PORT} (kredensial: ${loadCreds() ? 'ada' : 'BELUM DIBUAT'})`)
})
