/**
 * AlurKerja — halaman utama panel: SATU sistem saraf kantor. Semua agen & bagian sistem = simpul; pekerjaan keempat
 * channel mengalir lewat kabel yang sama (warna per channel). Kabel = alur nyata kode (slot.py → teater2 → turunan →
 * putuskan/publish → sync → kurva_mingguan).
 *
 * Matriks kasus info (tiap tooltip/kartu harus menjawab: SIAPA · SEDANG APA · KAPAN · UNTUK CHANNEL APA · LALU KE MANA):
 *  belum mulai  → giliran berikutnya: jam perkiraan mulai, untuk channel apa, menunggu siapa
 *  bekerja      → sedang apa, mulai jam, sudah berapa menit dari ±perkiraan, perkiraan selesai, diteruskan ke siapa
 *  menunggu     → kenapa (kuota Claude / ✓ Bos), lanjut otomatis jam berapa, perlu tindakan Bos atau tidak
 *  gagal        → alasan, percobaan ke-berapa, kapan dicoba lagi, tombol Ulangi
 *  selesai      → hasil, selesai jam, bertugas lagi jam berapa (atau "tugas hari ini selesai" + jadwal besok)
 *  bersyarat    → kabel/simpul yang hanya dipakai pada kondisi tertentu (riset, thumbnail, turunan EN, coba ulang unggah)
 *  Kabel        → membawa apa, kapan mengalir, berkas, syarat, status: mengalir sekarang / terakhir lewat jam / belum lewat
 * Prototipe: `demo` menjalankan simulasi berjam-jam (05.00 →) dipadatkan; nanti diganti data asli (event + run.json).
 */
import React from 'react'
import PanelAtas from './PanelAtas'
import PanelAgen, { type TabAgen } from './PanelAgen'
import { useGeser, CSS_GESER } from './geser'
import * as suaraAlur from '../suaraAlur'
import MusikYoutube, { ambilPlaylist } from './MusikYoutube'

type Status = 'diam' | 'kerja' | 'selesai' | 'tunggu' | 'gagal' | 'dilewati'
type IdKanal = 'asal' | 'happy' | 'konon' | 'old'
type IdSimpul = 'jadwal' | 'raka' | 'dimas' | 'sekar' | 'uji' | 'bayu' | 'nadia' | 'yoga' | 'qc' | 'setuju' | 'unggah' | 'tari' | IdKanal

interface Kanal { id: IdKanal; nama: string; warna: string; tayang: string; format: string; besok: string; bahasa: string; judul: string; url: string }
const KANAL: Kanal[] = [
  { id: 'asal', nama: 'Channel utama', warna: '#f59e0b', tayang: '09.00', format: 'Short', besok: 'Short', bahasa: 'ID', judul: '', url: '#' },
  { id: 'happy', nama: 'Channel utama · EN', warna: '#38bdf8', tayang: '20.00', format: 'Short', besok: 'Short', bahasa: 'EN', judul: '', url: '#' },
  { id: 'konon', nama: 'Channel kedua', warna: '#a78bfa', tayang: '12.00', format: 'Short', besok: 'Short', bahasa: 'ID', judul: '', url: '#' },
  { id: 'old', nama: 'Channel kedua · EN', warna: '#34d399', tayang: '21.00', format: 'Short', besok: 'Short', bahasa: 'EN', judul: '', url: '#' },
]
const kanalOf = (id?: IdKanal | null) => KANAL.find(k => k.id === id)
/** Slot channel yang benar-benar ada di data asli (null = mode simulasi: semua slot tampil). */
let SLOT_ADA: Set<string> | null = null
function terapkanKanal(d: { kanal: { slot: IdKanal; nama: string; tayang: string | null; bahasa: string }[] }) {
  SLOT_ADA = new Set(d.kanal.map(k => k.slot))
  for (const k of d.kanal) {
    const kk = KANAL.find(x => x.id === k.slot)
    if (kk) { kk.nama = k.nama; if (k.tayang) kk.tayang = k.tayang; if (k.bahasa) kk.bahasa = String(k.bahasa).toUpperCase() }
  }
}
const slotAda = (id: string) => !SLOT_ADA || !['asal', 'happy', 'konon', 'old'].includes(id) || SLOT_ADA.has(id)

interface Simpul { id: IdSimpul; x: number; y: number; nama: string; jabatan: string; peran: string; inisial?: string; warna?: string; jenis: 'agen' | 'hub' | 'kanal' | 'sistem'; mesin?: string; rutin: string }
const S: Simpul[] = [
  { id: 'jadwal', x: 90, y: 62, nama: 'Penjadwal', jabatan: 'Pemicu otomatis', peran: 'Memulai produksi 05.00, mengecek slot tiap 5 menit, sinkron tiap 2 jam', jenis: 'sistem', mesin: 'systemd timer · slot.py', rutin: 'Tiap hari 05.00 · cek tiap 5 mnt · sinkron tiap 2 jam' },
  { id: 'raka', x: 90, y: 200, nama: 'Raka', jabatan: 'Manajer', peran: 'Membagi tugas harian & menyusun rencana topik 7 hari', inisial: 'R', warna: '#e5a50a', jenis: 'agen', mesin: 'Claude Opus 5.5 · skill yt-plan', rutin: 'Umumkan tugas 05.00 · rencana mingguan Kamis 20.00' },
  { id: 'dimas', x: 90, y: 370, nama: 'Dimas', jabatan: 'Periset', peran: 'Mencari topik & mengecek fakta dari ≥ 2 sumber', inisial: 'D', warna: '#4caf50', jenis: 'agen', mesin: 'Claude Opus 5.5 · web · skill yt-viral', rutin: 'Hanya bila rencana kosong untuk channel utama' },
  { id: 'sekar', x: 250, y: 280, nama: 'Sekar', jabatan: 'Penulis naskah', peran: 'Menulis naskah Short + video panjang, adaptasi ke bahasa Inggris', inisial: 'S', warna: '#ab47bc', jenis: 'agen', mesin: 'Claude Opus 5.5 · skill naskah-mudah-dipahami', rutin: 'Tiap channel, awal produksi' },
  { id: 'uji', x: 390, y: 190, nama: 'Laras', jabatan: 'Penguji naskah', peran: 'Membaca naskah sebagai penonton awam (maks 3 kali)', inisial: 'L', warna: '#3498db', jenis: 'agen', mesin: 'Claude Opus 5.5', rutin: 'Setelah Sekar menulis naskah channel ID' },
  { id: 'bayu', x: 530, y: 280, nama: 'Bayu', jabatan: 'Pengisi suara', peran: 'Suara narator + tiap tokoh, waktu per kata', inisial: 'B', warna: '#ff6f00', jenis: 'agen', mesin: 'Gemini TTS (akun 1 → akun 2 → Edge) · Whisper', rutin: 'Setelah naskah lolos' },
  { id: 'nadia', x: 670, y: 190, nama: 'Nadia', jabatan: 'Animator', peran: 'Menggambar & merender film, menggambar thumbnail', inisial: 'N', warna: '#2ecc71', jenis: 'agen', mesin: 'Claude Opus 5.5 · Animation Studio', rutin: 'Setelah suara jadi · thumbnail di hari video panjang' },
  { id: 'yoga', x: 810, y: 280, nama: 'Yoga', jabatan: 'Kemasan & SEO', peran: 'Judul, deskripsi, tags, bab & teks thumbnail', inisial: 'Y', warna: '#607d8b', jenis: 'agen', mesin: 'Claude Opus 5.5 · yt-package · cek_judul', rutin: 'Setelah film jadi' },
  { id: 'qc', x: 810, y: 440, nama: 'Laras', jabatan: 'Quality control', peran: 'Memeriksa cuplikan video sebelum tayang', inisial: 'L', warna: '#3498db', jenis: 'agen', mesin: 'Claude Opus 5.5 · cuplikan ffmpeg', rutin: 'Setelah film & kemasan siap' },
  { id: 'setuju', x: 960, y: 470, nama: 'Persetujuan', jabatan: 'Gerbang tayang', peran: 'Otomatis bila QC lolos, atau menunggu Bos di Discord', jenis: 'sistem', mesin: 'Discord · putuskan.py', rutin: 'Setelah QC tiap video' },
  { id: 'unggah', x: 960, y: 300, nama: 'Unggah', jabatan: 'Pengunggah', peran: 'Mengunggah & menjadwalkan tayang di YouTube', jenis: 'hub', mesin: 'YouTube Data API v3 · publish.py', rutin: 'Setelah disetujui · tertunda dicoba tiap 2 jam' },
  { id: 'asal', x: 1120, y: 120, get nama() { return KANAL[0].nama }, get jabatan() { return `Channel ${KANAL[0].bahasa} · utama` }, peran: 'Channel', jenis: 'kanal', get rutin() { return `Tayang ${KANAL[0].tayang}` } },
  { id: 'happy', x: 1120, y: 250, get nama() { return KANAL[1].nama }, get jabatan() { return `Channel ${KANAL[1].bahasa} · turunan ${KANAL[0].nama}` }, peran: 'Channel', jenis: 'kanal', get rutin() { return `Tayang ${KANAL[1].tayang}` } },
  { id: 'konon', x: 1120, y: 390, get nama() { return KANAL[2].nama }, get jabatan() { return `Channel ${KANAL[2].bahasa}` }, peran: 'Channel', jenis: 'kanal', get rutin() { return `Tayang ${KANAL[2].tayang}` } },
  { id: 'old', x: 1120, y: 520, get nama() { return KANAL[3].nama }, get jabatan() { return `Channel ${KANAL[3].bahasa} · turunan ${KANAL[2].nama}` }, peran: 'Channel', jenis: 'kanal', get rutin() { return `Tayang ${KANAL[3].tayang}` } },
  { id: 'tari', x: 560, y: 585, nama: 'Tari', jabatan: 'Analis data', peran: 'Membaca views & retensi, mengirim usulan upgrade', inisial: 'T', warna: '#e91e63', jenis: 'agen', mesin: 'YouTube Analytics API · Claude Opus 5.5', rutin: 'Kamis 19.00 (mingguan)' },
]
const POS = Object.fromEntries(S.map(s => [s.id, s])) as Record<IdSimpul, Simpul>

/* ───────────────────────── kabel = alur nyata ───────────────────────── */
interface Kabel { a: IdSimpul; b: IdSimpul; apa: string; kapan: string; berkas?: string; syarat?: string }
const K = (a: IdSimpul, b: IdSimpul, apa: string, kapan: string, berkas?: string, syarat?: string): Kabel => ({ a, b, apa, kapan, berkas, syarat })
const KABEL: Kabel[] = [
  { a: 'jadwal', b: 'raka', apa: 'Sinyal mulai produksi harian', kapan: 'Tiap hari 05.00', get berkas() { return 'urutan: ' + KANAL.map(k => k.nama).join(' → ') } },
  K('raka', 'sekar', 'Topik hari ini', 'Awal produksi tiap channel', 'rencana 7 hari (rencana.py)'),
  K('raka', 'dimas', 'Permintaan riset topik', 'Awal produksi channel utama', undefined, 'Hanya bila rencana untuk channel utama kosong'),
  K('dimas', 'sekar', 'Paket riset: fakta + sumber', 'Setelah fakta dicek', 'catatan riset (≥ 2 sumber independen)'),
  K('sekar', 'uji', 'Naskah Short + video panjang', 'Setelah naskah ditulis atau direvisi', 'naskah/<tanggal>-<kode>-v2.json'),
  K('uji', 'sekar', 'Catatan revisi', 'Bila uji baca menemukan masalah berat', undefined, 'Maksimal 3 kali uji; setelah itu naskah terbaik dipakai'),
  K('uji', 'bayu', 'Naskah lolos uji baca', 'Begitu Laras meluluskan'),
  K('bayu', 'nadia', 'Suara per tokoh + waktu tiap kata', 'Setelah semua suara jadi', 'voice.json · audio .wav'),
  K('nadia', 'yoga', 'Film jadi', 'Setelah render selesai', 'panjang.mp4 / short.mp4'),
  K('yoga', 'nadia', 'Judul & teks thumbnail', 'Setelah kemasan ditulis', undefined, 'Hanya di hari video panjang'),
  K('nadia', 'qc', 'Film + thumbnail', 'Setelah thumbnail (atau film, untuk Short)'),
  K('yoga', 'qc', 'Judul, deskripsi, tags, bab', 'Setelah lolos pemeriksa judul (≤ 60 karakter)'),
  K('qc', 'setuju', 'Paket siap tayang + hasil QC', 'Setelah QC; pratinjau dikirim ke Discord'),
  K('setuju', 'unggah', 'Izin unggah', 'Langsung (mode otomatis) atau setelah Bos menyetujui'),
  K('unggah', 'asal', 'Video terjadwal', 'Tayang 09.00'), K('unggah', 'happy', 'Video terjadwal', 'Tayang 23.00'),
  K('unggah', 'konon', 'Video terjadwal', 'Tayang 12.00'), K('unggah', 'old', 'Video terjadwal', 'Tayang 23.00'),
  K('jadwal', 'unggah', 'Coba ulang unggahan tertunda', 'Tiap 2 jam saat sinkron', undefined, 'Hanya bila kuota unggah YouTube (≈ 6/hari) habis'),
  K('asal', 'tari', 'Views, retensi, CTR', 'Sinkron tiap 2 jam'), K('happy', 'tari', 'Views, retensi, CTR', 'Sinkron tiap 2 jam'),
  K('konon', 'tari', 'Views, retensi, CTR', 'Sinkron tiap 2 jam'), K('old', 'tari', 'Views, retensi, CTR', 'Sinkron tiap 2 jam'),
  K('tari', 'raka', 'Laporan mingguan + usulan upgrade', 'Kamis 19.00', undefined, 'Usulan berlaku setelah Bos setuju'),
]
const kunci = (a: IdSimpul, b: IdSimpul) => a + '>' + b
const KABEL_DARI = Object.fromEntries(KABEL.map(k => [kunci(k.a, k.b), k])) as Record<string, Kabel>

function ujung(s: Simpul, arah: 'masuk' | 'keluar'): Simpul {
  if (s.jenis !== 'kanal') return s
  return arah === 'masuk' ? { ...s, x: s.x - 70 } : { ...s, x: s.x - 40, y: s.y + 30 }
}
function jalur(a0: Simpul, b0: Simpul): string {
  const a = ujung(a0, 'keluar'), b = ujung(b0, 'masuk')
  if (b.x < a.x - 40) {
    const lowY = Math.max(a.y, b.y) + 90
    return `M${a.x},${a.y} C${a.x - 40},${lowY} ${b.x + 120},${b.y + 10} ${b.x + (b.jenis === 'agen' ? 30 : 0)},${b.y}`
  }
  const dx = Math.max(50, (b.x - a.x) * 0.5)
  return `M${a.x},${a.y} C${a.x + dx},${a.y} ${b.x - dx},${b.y} ${b.x},${b.y}`
}
const JALUR_KHUSUS: Partial<Record<string, string>> = {
  'setuju>sekar': `M${POS.setuju.x - 20},${POS.setuju.y - 26} C${POS.setuju.x - 60},-60 ${POS.sekar.x + 50},-60 ${POS.sekar.x + 12},${POS.sekar.y - 32}`,
  'jadwal>unggah': `M${POS.jadwal.x + 34},${POS.jadwal.y} C${POS.jadwal.x + 400},${POS.jadwal.y - 40} ${POS.unggah.x - 60},${POS.unggah.y - 220} ${POS.unggah.x},${POS.unggah.y - 30}`,
  'uji>sekar': `M${POS.uji.x - 10},${POS.uji.y - 30} C${POS.uji.x - 40},${POS.uji.y - 120} ${POS.sekar.x + 20},${POS.sekar.y - 160} ${POS.sekar.x},${POS.sekar.y - 32}`,
  'yoga>nadia': `M${POS.yoga.x - 8},${POS.yoga.y - 32} C${POS.yoga.x - 20},${POS.yoga.y - 90} ${POS.nadia.x + 60},${POS.nadia.y + 20} ${POS.nadia.x + 30},${POS.nadia.y + 8}`,
}
const dKabel = (k: Kabel) => JALUR_KHUSUS[kunci(k.a, k.b)] ?? jalur(POS[k.a], POS[k.b])

/* ───────────────────────── jadwal sistem ───────────────────────── */
const JADWAL: { jam: string; apa: string; siapa: string; hari?: string }[] = [
  { jam: '05.00', get apa() { return 'Produksi harian: ' + KANAL.map(k => k.nama).join(' → ') }, siapa: 'Penjadwal' },
  { jam: 'tiap 5 mnt', apa: 'Cek slot produksi & lanjutkan yang terhenti', siapa: 'Penjadwal' },
  { get jam() { return KANAL[0].tayang }, get apa() { return `Tayang ${KANAL[0].nama}` }, siapa: 'YouTube' },
  { get jam() { return KANAL[2].tayang }, get apa() { return `Tayang ${KANAL[2].nama}` }, siapa: 'YouTube' },
  { jam: 'tiap 2 jam', apa: 'Sinkron views & unggahan tertunda', siapa: 'Sistem' },
  { jam: '± 15.00', apa: 'Kuota harian Gemini & YouTube direset', siapa: 'Google' },
  { jam: '19.00', apa: 'Analisis mingguan & usulan upgrade', siapa: 'Tari', hari: 'Kamis' },
  { jam: '20.00', apa: 'Rencana topik 7 hari ke depan', siapa: 'Raka', hari: 'Kamis' },
  { get jam() { return KANAL[1].tayang }, get apa() { return `Tayang ${KANAL[1].nama} & ${KANAL[3].nama}` }, siapa: 'YouTube' },
]

/* ───────────────────────── gerak: hormati "kurangi gerak" + tombol jeda (WCAG 2.2.2) ───────────────────────── */
function useKurangiGerak(): boolean {
  const [kurangi, setKurangi] = React.useState(false)
  React.useEffect(() => {
    const m = window.matchMedia?.('(prefers-reduced-motion: reduce)')
    if (!m) return
    const sync = () => setKurangi(m.matches)
    sync()
    m.addEventListener?.('change', sync)
    return () => m.removeEventListener?.('change', sync)
  }, [])
  return kurangi
}

/* ───────────────────────── waktu ───────────────────────── */
const MULAI_HARI = 1 * 60   // 01.00 — produksi pertama (channel utama)
const SEHAT_KOSONG = { claudeTeks: '-', claudePersen: null, claudeHabis: false, suara: '-', cadangan: false, youtubeTeks: '-', youtubePersen: 0, render: '-', layanan: '-' }
const fmt = (m: number) => { const t = ((Math.round(m) % 1440) + 1440) % 1440; return `${String(Math.floor(t / 60)).padStart(2, '0')}.${String(t % 60).padStart(2, '0')}` }
const jamKe = (s: string) => { const [h, m] = s.split('.').map(Number); return h * 60 + m }
const menit = (m?: number) => (m == null ? '' : m < 1 ? '< 1 mnt' : m >= 90 ? `${Math.floor(m / 60)} j ${Math.round(m % 60)} mnt` : `${Math.round(m)} mnt`)
function kamisBerikut(): string {
  const d = new Date(), selisih = (4 - d.getDay() + 7) % 7 || 7
  d.setDate(d.getDate() + selisih)
  return new Intl.DateTimeFormat('id-ID', { weekday: 'long', day: 'numeric', month: 'short' }).format(d)
}

/* ───────────────────────── simulasi (prototipe) ───────────────────────── */
interface Langkah {
  simpul: IdSimpul; kanal: IdKanal; dari?: IdSimpul; detik: number; perkiraan: number; aksi: string; hasil: string
  status?: Status; revisi?: boolean; alasan?: string; lanjut?: string; cadangan?: boolean; render?: boolean; bos?: boolean
}
const URUT = ['dimas', 'sekar', 'uji', 'bayu', 'nadia', 'yoga', 'thumb', 'qc', 'setuju', 'unggah'] as const
const AKSI: Partial<Record<IdSimpul, [string, string, number]>> = {   // [sedang apa, hasil, perkiraan menit]
  dimas: ['Membuka sumber & mengecek fakta', 'Paket riset siap · 2 sumber independen', 4],
  sekar: ['Menulis naskah Short + video panjang', 'Short 9 kalimat · panjang 22 baris', 3],
  uji: ['Membaca naskah sebagai penonton awam', 'Lolos — alur nyambung, kata umum', 1],
  bayu: ['Membuat suara: narator + 3 tokoh', 'Narator Achird · tokoh Gacrux, Orus, Kore', 3],
  nadia: ['Menggambar film & merender', 'Film jadi · gaya sesuai channel', 32],
  yoga: ['Menulis judul, deskripsi & teks thumbnail', 'Judul lolos pemeriksa (≤ 60 karakter)', 1],
  qc: ['Memeriksa cuplikan video', 'QC lolos — gambar sesuai kalimat', 1],
  setuju: ['Memeriksa mode persetujuan', 'Disetujui otomatis (QC lolos)', 1],
  unggah: ['Mengunggah ke YouTube', 'Terjadwal sesuai jam tayang', 1],
}
function naskahDemo(otomatis: boolean): Langkah[] {
  const L: Langkah[] = [
    { simpul: 'jadwal', kanal: 'asal', detik: 1.5, perkiraan: 0.2, aksi: 'Memicu produksi di jam tiap channel (01.00 · 06.00 · 11.00 · 16.00)', hasil: 'Produksi dipicu' },
    { simpul: 'raka', kanal: 'asal', dari: 'jadwal', detik: 2, perkiraan: 1, aksi: 'Mengumumkan tugas hari ini', hasil: 'Short semua · panjang: Sabtu channel luar, Minggu channel Indonesia' },
  ]
  for (const k of KANAL) {
    const en = k.bahasa === 'EN'
    let prev: IdSimpul = 'raka'
    for (const s0 of URUT) {
      if (s0 === 'dimas' && k.id !== 'asal') continue
      if (s0 === 'thumb') {
        if (k.format === 'Panjang') {
          L.push({ simpul: 'nadia', kanal: k.id, dari: 'yoga', detik: 2.5, perkiraan: 4, aksi: 'Menggambar thumbnail (teks dari Yoga)', hasil: 'Thumbnail jadi' })
          prev = 'nadia'
        }
        continue
      }
      const s: IdSimpul = s0
      if (en && s === 'sekar') {
        L.push({ simpul: s, kanal: k.id, dari: prev, detik: 2.5, perkiraan: 3, aksi: 'Menulis naskah sendiri (topik sendiri, bahasa Inggris)', hasil: 'Naskah EN · topik berbeda dari channel Indonesia' })
        prev = s
        continue
      }
      if (s === 'setuju') {
        if (otomatis) L.push({ simpul: s, kanal: k.id, dari: prev, detik: 1.5, perkiraan: 0.2, aksi: 'Mode otomatis: QC lolos → langsung disetujui', hasil: 'Disetujui otomatis (QC lolos)' })
        else {
          L.push({ simpul: s, kanal: k.id, dari: prev, detik: 4, perkiraan: 25, status: 'tunggu', bos: true, aksi: 'Menunggu keputusan Bos di Discord', hasil: '',
            alasan: 'Mode "periksa dulu": video & pratinjau sudah dikirim ke Discord' })
          L.push({ simpul: s, kanal: k.id, dari: prev, detik: 1, perkiraan: 0.2, aksi: 'Bos menyetujui', hasil: 'Disetujui Bos' })
        }
        prev = s
        continue
      }
      const [aksi, hasil, perk] = AKSI[s]!
      if (k.id === 'konon' && s === 'bayu') {   // kasus: revisi naskah
        L.push({ simpul: 'sekar', kanal: k.id, dari: 'uji', detik: 3, perkiraan: 2, aksi: 'Memperbaiki naskah sesuai catatan Laras', hasil: 'Naskah revisi 1', revisi: true,
          alasan: 'Kalimat ke-3 berupa keterangan, bukan kejadian' })
        L.push({ simpul: 'uji', kanal: k.id, dari: 'sekar', detik: 2, perkiraan: 1, aksi: AKSI.uji![0], hasil: 'Lolos setelah 1 revisi' })
      }
      if (k.id === 'happy' && s === 'bayu') {   // kasus: kunci Gemini 1 habis → akun 2
        L.push({ simpul: 'bayu', kanal: k.id, dari: prev, detik: 2.5, perkiraan: 3, aksi: 'Gemini akun 1 kena batas → pindah ke akun 2', hasil: 'Suara jadi (Gemini akun 2)',
          alasan: 'Kuota harian akun 1 habis; akun 2 dipakai otomatis, cadangan berikutnya Edge', cadangan: true })
        prev = s
        continue
      }
      if (k.id === 'konon' && s === 'nadia') {  // kasus: menunggu kuota Claude
        L.push({ simpul: 'nadia', kanal: k.id, dari: prev, detik: 4, perkiraan: 40, status: 'tunggu', aksi: 'Menunggu kuota Claude pulih', hasil: '',
          alasan: 'Batas 5 jam Claude tercapai — otomatis melanjutkan dari langkah yang sama, bukan dari awal' })
      }
      if (k.id === 'old' && s === 'nadia') {    // kasus: render gagal → Nadia memperbaiki (maks 2 kali)
        L.push({ simpul: 'nadia', kanal: k.id, dari: prev, detik: 3, perkiraan: 2, status: 'gagal', aksi: 'Render gagal', hasil: '',
          alasan: 'Galat di film.js adegan 7', lanjut: 'langsung — Nadia memperbaiki (percobaan 1 dari 2)' })
      }
      if (s === 'nadia') {
        const turunanShort = en && k.format === 'Short'
        L.push({ simpul: s, kanal: k.id, dari: prev, detik: 3, perkiraan: turunanShort ? 10 : 13, aksi: 'Menggambar film (menulis film.js)', hasil })
        L.push({ simpul: s, kanal: k.id, dari: prev, detik: 4, perkiraan: turunanShort ? 12 : 19, aksi: 'Merender film', hasil, render: true })
      } else L.push({ simpul: s, kanal: k.id, dari: prev, detik: 2, perkiraan: perk, aksi, hasil })
      prev = s
    }
    L.push({ simpul: k.id, kanal: k.id, dari: 'unggah', detik: 1.5, perkiraan: 0.2, aksi: 'Menerima video', hasil: `${k.format} terjadwal ${k.tayang}` })
  }
  L.push({ simpul: 'tari', kanal: 'konon', dari: 'konon', detik: 3, perkiraan: 5, aksi: 'Contoh analisis mingguan: membaca kurva retensi', hasil: 'Laporan mingguan siap' })
  L.push({ simpul: 'raka', kanal: 'konon', dari: 'tari', detik: 2, perkiraan: 3, aksi: 'Menyusun rencana minggu depan', hasil: '3 usulan upgrade dikirim ke Bos' })
  return L
}

type StatusKabel = 'aktif' | 'tunggu' | 'gagal' | 'sudah' | 'rencana'
const PRIO_KABEL: Record<StatusKabel, number> = { aktif: 5, gagal: 4, tunggu: 3, sudah: 2, rencana: 1 }
interface Jejak { jam: string; kanal: IdKanal; teks: string }
interface Info {
  status: Status; kanal?: IdKanal; aksi?: string; hasil?: string; alasan?: string; lanjut?: string; bos?: boolean
  mulai?: string; selesaiPerk?: string; menit?: number; perkiraan?: number; render?: number; cadangan?: boolean
  riwayat: Jejak[]; berikut?: { jam: string; kanal: IdKanal; aksi: string; menunggu?: IdSimpul }
}
interface Lajur { k: Kanal; mulai: number; akhir: number; status: 'antre' | 'jalan' | 'selesai' | 'sebagian'; siapa?: IdSimpul; lanjut?: number }
interface Sehat { claudeTeks: string; claudePersen: number | null; claudeHabis: boolean; suara: string; cadangan: boolean; youtubeTeks: string; youtubePersen: number; render: string; layanan: string }
interface Keadaan {
  simpul: Partial<Record<IdSimpul, Info>>; kabelAktif: string | null; lewat: Record<string, Jejak>; kanalAktif: IdKanal | null
  kabel: Record<string, { st: StatusKabel; kanal: IdKanal; jam: string }>
  progres: number; sekarang: number; log: { t: string; teks: string; warna: string }[]; istirahat: boolean; sehat: Sehat; lajur: Lajur[]
}

/** Satu titik pekerjaan pada linimasa hari ini (menit sejak 00.00). Sumber: simulasi ATAU data asli VPS. */
interface Titik {
  simpul: IdSimpul; kanal: IdKanal; dari?: IdSimpul; mulai: number; akhir: number; status: Status | 'rencana'
  aksi: string; hasil?: string; alasan?: string; lanjut?: string; bos?: boolean; cadangan?: boolean; render?: number
}

/** Bangun keadaan diagram dari linimasa — dipakai bersama oleh simulasi dan data asli. */
function bangun(titik: Titik[], sekarang: number, istirahat: boolean, sehat: Sehat): Keadaan {
  const st: Keadaan = { simpul: {}, kabelAktif: null, lewat: {}, kabel: {}, kanalAktif: null, progres: 0, sekarang, log: [], istirahat, sehat, lajur: [] }
  const isi = (id: IdSimpul): Info => (st.simpul[id] ??= { status: 'diam', riwayat: [] })
  for (const t of titik) {
    if (t.status === 'rencana') continue
    const inf = isi(t.simpul), k = kanalOf(t.kanal)!
    if (t.status === 'selesai') {
      if (t.hasil) inf.riwayat.unshift({ jam: fmt(t.akhir), kanal: t.kanal, teks: t.hasil })
      if (inf.status !== 'kerja' && inf.status !== 'tunggu' && inf.status !== 'gagal')
        Object.assign(inf, { status: 'selesai', kanal: t.kanal, hasil: t.hasil || inf.hasil, aksi: t.aksi, alasan: undefined, lanjut: undefined, render: undefined,
          cadangan: undefined, bos: undefined, mulai: fmt(t.mulai), perkiraan: t.akhir - t.mulai, menit: t.akhir - t.mulai })
    } else {
      const dur = Math.max(0.5, t.akhir - t.mulai)
      Object.assign(inf, { status: t.status, kanal: t.kanal, aksi: t.aksi, alasan: t.alasan, bos: t.bos, cadangan: t.cadangan, lanjut: t.lanjut,
        mulai: fmt(t.mulai), perkiraan: dur, menit: Math.max(0, Math.round((sekarang - t.mulai) * 10) / 10), selesaiPerk: fmt(t.akhir), render: t.render })
      if (!st.kanalAktif) {
        st.kanalAktif = t.kanal
        st.kabelAktif = t.dari && KABEL_DARI[kunci(t.dari, t.simpul)] ? kunci(t.dari, t.simpul) : null
        st.progres = t.status === 'kerja' ? Math.min(1, Math.max(0, (sekarang - t.mulai) / dur)) : 1
      }
    }
    if (t.dari) st.lewat[kunci(t.dari, t.simpul)] = { jam: fmt(t.mulai), kanal: t.kanal, teks: '' }
    const kata = t.status === 'gagal' ? `gagal — ${t.alasan ?? t.aksi}` : t.status === 'tunggu' ? `menunggu (${t.alasan ?? t.aksi})` : t.status === 'selesai' ? (t.hasil || t.aksi) : t.aksi
    st.log.unshift({ t: fmt(t.mulai), teks: `${POS[t.simpul].nama} · ${k.nama}: ${kata}`, warna: t.status === 'gagal' ? '#ef4444' : t.status === 'tunggu' ? '#eab308' : k.warna })
  }
  for (const t of titik) {   // status tiap kabel: sudah / aktif / menunggu / gagal / berikutnya
    if (!t.dari) continue
    const key = kunci(t.dari, t.simpul)
    if (!KABEL_DARI[key]) continue
    const stk: StatusKabel = t.status === 'selesai' ? 'sudah' : t.status === 'kerja' ? 'aktif' : t.status === 'tunggu' ? 'tunggu' : t.status === 'gagal' ? 'gagal' : 'rencana'
    const lama = st.kabel[key]
    if (!lama || PRIO_KABEL[stk] > PRIO_KABEL[lama.st] || (stk === lama.st && stk === 'sudah'))
      st.kabel[key] = { st: stk, kanal: t.kanal, jam: fmt(t.mulai) }
  }
  for (const t of titik) {   // giliran berikutnya tiap simpul (menjawab "kapan mulai?")
    if (t.status !== 'rencana') continue
    const inf = isi(t.simpul)
    if (!inf.berikut) inf.berikut = { jam: fmt(t.mulai), kanal: t.kanal, aksi: t.aksi, menunggu: t.dari }
  }
  st.lajur = KANAL.map(k => {
    const milik = titik.filter(t => t.kanal === k.id && t.simpul !== 'tari' && !(t.simpul === 'raka' && k.id !== 'asal') && !(t.simpul === 'jadwal' && k.id !== 'asal'))
    const jalan = milik.find(t => t.status === 'kerja' || t.status === 'tunggu' || t.status === 'gagal')
    const mulai = milik.length ? Math.min(...milik.map(t => t.mulai)) : MULAI_HARI, akhir = milik.length ? Math.max(...milik.map(t => t.akhir)) : MULAI_HARI
    const ada = milik.some(t => t.status === 'selesai'), rencana = milik.find(t => t.status === 'rencana')
    const status: Lajur['status'] = jalan ? 'jalan' : milik.length && milik.every(t => t.status === 'selesai') ? 'selesai' : ada ? 'sebagian' : 'antre'
    return { k, mulai, akhir, status, siapa: jalan?.simpul, lanjut: rencana?.mulai }
  })
  st.log = st.log.slice(0, 40)
  return st
}

/* ── simulasi → linimasa ── */
function useDemo(aktif: boolean, otomatis: boolean): Keadaan & { setIstirahat: (v: boolean) => void } {
  const langkah = React.useMemo(() => naskahDemo(otomatis), [otomatis])
  const mulai = React.useMemo(() => { let t = MULAI_HARI; return langkah.map(l => { const m = t; t += l.perkiraan; return m }) }, [langkah])
  const [i, setI] = React.useState(0)
  const [p, setP] = React.useState(0)
  const [istirahat, setIstirahat] = React.useState(false)
  React.useEffect(() => {
    if (!aktif || istirahat) return
    const tick = setInterval(() => setP(x => x + 0.05), 50)
    return () => clearInterval(tick)
  }, [aktif, istirahat])
  React.useEffect(() => { setI(0); setP(0) }, [langkah])
  React.useEffect(() => {
    if (i >= langkah.length) { setI(0); return }
    if (p >= langkah[i].detik) { setP(0); setI(x => (x + 1) % langkah.length) }
  }, [p, i, langkah])
  const ks = React.useMemo(() => {
    const n = Math.min(i, langkah.length - 1), cur = langkah[n], frac = Math.min(1, p / cur.detik)
    const titik: Titik[] = langkah.map((l, j) => ({
      simpul: l.simpul, kanal: l.kanal, dari: l.dari, mulai: mulai[j], akhir: mulai[j] + l.perkiraan, aksi: l.aksi, hasil: l.hasil,
      status: j < n ? 'selesai' : j > n ? 'rencana' : (l.status ?? 'kerja'), alasan: l.alasan, bos: l.bos, cadangan: l.cadangan,
      lanjut: l.lanjut ?? (l.status === 'tunggu' && !l.bos ? fmt(mulai[j] + l.perkiraan) : undefined), render: j === n && l.render ? Math.round(frac * 100) : undefined,
    }))
    const sudah = langkah.slice(0, n), yt = KANAL.filter(k => sudah.some(l => l.simpul === k.id)).length
    const habis = cur.status === 'tunggu' && !cur.bos, persen = Math.min(96, Math.round((n / langkah.length) * 140))
    const cadangan = langkah.slice(0, n + 1).some(l => l.cadangan)
    const sehat: Sehat = { claudeHabis: habis, claudePersen: habis ? 100 : persen, claudeTeks: habis ? `batas 5 jam tercapai · lanjut ${fmt(mulai[n] + cur.perkiraan)}` : `${persen}% dari jendela 5 jam`,
      suara: cadangan ? 'Gemini akun 2 (akun 1 habis)' : 'Gemini akun 1', cadangan, youtubePersen: (yt / 6) * 100, youtubeTeks: `${yt}/6 unggahan · reset ±15.00`,
      render: cur.render ? '1 berjalan' : 'kosong', layanan: '7/7 aktif' }
    return bangun(titik, mulai[n] + frac * cur.perkiraan, istirahat, sehat)
  }, [i, p, langkah, mulai, istirahat])
  return { ...ks, setIstirahat }
}

/* ── data asli VPS (/kantor-api/alur) → linimasa ── */
interface ApiLangkah { simpul: IdSimpul; tahap: string; aksi: string; mulai: string | null; selesai: string | null }
interface ApiKanal {
  slot: IdKanal; id: string; nama: string; jenis: 'induk' | 'turunan'; bahasa: string; format: 'panjang' | 'short' | null; tayang: string | null; mulai_jadwal: string | null
  slug: string; topik: string | null; judul: string | null; status: string; langkah: ApiLangkah[]
  sekarang: { siapa: string; tahap: string; keterangan: string; sejak: string; tunggu_claude?: boolean; lanjut?: string | null; terhenti?: boolean } | null
  gagal: { waktu: string; coba: number; galat: string } | null; persetujuan: { keputusan: string | null; keputusan_waktu: string | null; lewat: string | null }
  youtube: { id: string; url: string; publish_at: string } | null
}
export interface ApiAlur {
  sekarang: string; tanggal: string; persetujuan: 'manual' | 'otomatis'; jadwal_aktif: boolean; kanal: ApiKanal[]; rata_menit: Record<string, number>
  sehat: { claude: { panggilan_5jam: number | null; habis: boolean; reset: string | null }; gemini_cadangan: boolean; youtube: { upload: number; unit: number; batas: number } | null
    layanan: { aktif: number; total: number }; peringatan: [string, string][] }
  agen?: { hasil: Record<string, { hasil: string | null; angka: string | null; catatan: string | null }>; tujuh: Record<string, { rata: number | null; ulang: number; gagal: number }> }
}
const TAHAP_SIMPUL: Partial<Record<IdSimpul, string>> = { dimas: 'riset', sekar: 'naskah', uji: 'qc', bayu: 'suara', nadia: 'animasi', yoga: 'paket', qc: 'qc' }
const AKSI_RENCANA: Partial<Record<IdSimpul, string>> = {
  dimas: 'Riset & cek fakta', sekar: 'Menulis naskah Short + video panjang', uji: 'Uji baca naskah', bayu: 'Membuat suara per tokoh', nadia: 'Menggambar & merender film',
  yoga: 'Judul, deskripsi & teks thumbnail', qc: 'QC video', setuju: 'Persetujuan tayang', unggah: 'Unggah & jadwalkan tayang',
}

export function dariApi(api: ApiAlur): Keadaan {
  const hari0 = new Date(`${api.tanggal}T00:00:00`).getTime()
  const mnt = (iso?: string | null) => (iso ? (new Date(iso).getTime() - hari0) / 60000 : NaN)
  const sekarang = mnt(api.sekarang), rata = api.rata_menit
  const titik: Titik[] = []
  // pemicu harian
  const jalanHariIni = api.kanal.some(k => k.langkah.length || k.sekarang)
  titik.push({ simpul: 'jadwal', kanal: 'asal', mulai: MULAI_HARI, akhir: MULAI_HARI + 0.2, status: sekarang >= MULAI_HARI || jalanHariIni ? 'selesai' : 'rencana', aksi: 'Memicu produksi di jam tiap channel', hasil: 'Produksi dipicu' })
  titik.push({ simpul: 'raka', kanal: 'asal', dari: 'jadwal', mulai: MULAI_HARI + 0.2, akhir: MULAI_HARI + 1, status: sekarang >= MULAI_HARI || jalanHariIni ? 'selesai' : 'rencana', aksi: 'Mengumumkan tugas hari ini', hasil: 'Tugas hari ini dibagikan' })
  let kursor = Math.max(sekarang, MULAI_HARI)
  for (const k of api.kanal) {
    const kk = kanalOf(k.slot); if (!kk) continue
    const en = k.jenis === 'turunan', panjang = k.format === 'panjang'
    const pola: IdSimpul[] = [...(k.langkah.some(l => l.simpul === 'dimas') ? ['dimas' as IdSimpul] : []), 'sekar', 'uji', 'bayu', 'nadia', 'yoga', ...(panjang ? ['nadia' as IdSimpul] : []), 'qc']
    // sejak 2026-11-22 tiap channel (termasuk EN) diproduksi sendiri di jam produksinya, menulis naskah sendiri
    const jamMulai = k.mulai_jadwal && /^\d{1,2}:\d{2}$/.test(k.mulai_jadwal) ? Number(k.mulai_jadwal.split(':')[0]) * 60 + Number(k.mulai_jadwal.split(':')[1]) : NaN
    let prev: IdSimpul = 'raka', pos = -1, akhirAsli = -Infinity
    k.langkah.forEach((l, idx) => {
      const terakhir = idx === k.langkah.length - 1
      const m0 = mnt(l.mulai), m1 = l.selesai ? mnt(l.selesai) : m0 + (rata[l.tahap] ?? 5)
      let status: Titik['status'] = 'selesai', alasan: string | undefined, lanjut: string | undefined, aksi = l.aksi
      if (!l.selesai && terakhir && k.sekarang) {
        aksi = k.sekarang.keterangan || l.aksi
        if (k.sekarang.terhenti || k.gagal) { status = 'gagal'; alasan = k.gagal?.galat || 'Proses berhenti sebelum tahap ini selesai'; lanjut = k.gagal ? `dicoba lagi otomatis (percobaan ke-${k.gagal.coba + 1})` : 'dilanjutkan dari tahap ini oleh Penjadwal' }
        else if (k.sekarang.tunggu_claude) { status = 'tunggu'; alasan = 'Batas 5 jam Claude tercapai — otomatis lanjut dari langkah yang sama'; lanjut = k.sekarang.lanjut ? fmt(mnt(k.sekarang.lanjut)) : undefined }
        else status = 'kerja'
      }
      const dari: IdSimpul | undefined = l.simpul === 'nadia' && prev === 'yoga' ? 'yoga' : l.simpul === 'sekar' && prev === 'uji' ? 'uji' : prev
      titik.push({ simpul: l.simpul, kanal: kk.id, dari, mulai: m0, akhir: status === 'tunggu' && lanjut ? Math.max(m1, mnt(k.sekarang!.lanjut)) : m1, status, aksi, alasan, lanjut,
        hasil: status === 'selesai' ? `${l.aksi} selesai` : undefined })
      const cari = pola.indexOf(l.simpul, pos + 1)
      pos = cari >= 0 ? cari : pola.indexOf(l.simpul)
      prev = l.simpul
      akhirAsli = Math.max(akhirAsli, status === 'selesai' ? m1 : status === 'kerja' ? Math.max(m1, sekarang) : m1)
    })
    // sisa tahap: rencana dengan perkiraan dari rata-rata durasi nyata
    let t = isFinite(akhirAsli) ? Math.max(akhirAsli, sekarang) : isFinite(jamMulai) ? Math.max(jamMulai, sekarang) : Math.max(kursor, sekarang, MULAI_HARI)
    for (const s of pola.slice(pos + 1)) {
      const dur = s === 'nadia' && prev === 'yoga' ? 4 : (rata[TAHAP_SIMPUL[s] ?? ''] ?? 5)
      titik.push({ simpul: s, kanal: kk.id, dari: s === 'nadia' && prev === 'yoga' ? 'yoga' : prev, mulai: t, akhir: t + dur, status: 'rencana',
        aksi: s === 'nadia' && prev === 'yoga' ? 'Menggambar thumbnail' : AKSI_RENCANA[s] ?? '' })
      t += dur; prev = s
    }
    // persetujuan → unggah → channel
    const kep = k.persetujuan.keputusan, tKep = mnt(k.persetujuan.keputusan_waktu?.replace(' ', 'T'))
    const setuju: Titik['status'] = kep === 'setuju' ? 'selesai' : kep ? 'gagal' : k.status === 'menunggu_bos' ? 'tunggu' : 'rencana'
    const t1 = setuju === 'selesai' && isFinite(tKep) ? tKep : t
    titik.push({ simpul: 'setuju', kanal: kk.id, dari: 'qc', mulai: t1, akhir: t1 + 0.5, status: setuju, bos: setuju === 'tunggu',
      aksi: setuju === 'tunggu' ? 'Menunggu keputusan Bos di Discord' : 'Persetujuan tayang', alasan: kep && kep !== 'setuju' ? 'Ditolak Bos — kembali untuk revisi' : setuju === 'tunggu' ? 'Paket & pratinjau sudah dikirim ke Discord' : undefined,
      hasil: kep === 'setuju' ? (k.persetujuan.lewat ? 'Disetujui otomatis (QC lolos)' : 'Disetujui Bos') : undefined })
    const sudahYt = !!k.youtube, sedangUnggah = kep === 'setuju' && !sudahYt
    titik.push({ simpul: 'unggah', kanal: kk.id, dari: 'setuju', mulai: t1 + 0.5, akhir: t1 + 1.5, status: sudahYt ? 'selesai' : sedangUnggah ? 'kerja' : 'rencana',
      aksi: sedangUnggah ? 'Mengunggah ke YouTube (atau menunggu kuota)' : 'Unggah & jadwalkan tayang', hasil: sudahYt ? `Terjadwal tayang ${k.tayang ?? ''}` : undefined })
    titik.push({ simpul: kk.id, kanal: kk.id, dari: 'unggah', mulai: t1 + 1.5, akhir: t1 + 1.7, status: sudahYt ? 'selesai' : 'rencana', aksi: 'Menerima video', hasil: sudahYt ? `${panjang ? 'Panjang' : 'Short'} terjadwal ${k.tayang ?? ''}` : undefined })
    kursor = Math.max(kursor, t1 + 1.7)
  }
  titik.sort((a, b) => a.mulai - b.mulai)
  const s = api.sehat, yt = s.youtube
  const sehat: Sehat = {
    claudeHabis: s.claude.habis, claudePersen: null,
    claudeTeks: s.claude.habis ? `batas 5 jam tercapai · lanjut ${s.claude.reset ? fmt(mnt(s.claude.reset)) : '-'}` : `${s.claude.panggilan_5jam ?? 0} panggilan dalam 5 jam`,
    suara: s.gemini_cadangan ? 'Gemini akun 2 dipakai hari ini' : 'Gemini akun 1', cadangan: s.gemini_cadangan,
    youtubePersen: yt ? Math.min(100, (yt.unit / yt.batas) * 100) : 0, youtubeTeks: yt ? `${yt.unit.toLocaleString('id-ID')}/${yt.batas.toLocaleString('id-ID')} unit · reset ±15.00` : '-',
    render: api.kanal.some(k => k.sekarang?.tahap === 'animasi' && !k.sekarang.tunggu_claude && !k.sekarang.terhenti) ? '1 berjalan' : 'kosong',
    layanan: `${s.layanan.aktif}/${s.layanan.total} aktif`,
  }
  return bangun(titik, sekarang, false, sehat)
}

function useAsli(aktif: boolean): [ApiAlur | null, string | null, () => void] {
  const [data, setData] = React.useState<ApiAlur | null>(null)
  const [galat, setGalat] = React.useState<string | null>(null)
  const muat = React.useCallback(() => {
    const tgl = new URLSearchParams(location.search).get('tanggal')  // uji: lihat hari lain
    fetch(`/kantor-api/alur${tgl ? `?tanggal=${encodeURIComponent(tgl)}` : ''}`).then(async r => { const d = await r.json(); if (!r.ok) throw new Error(d.error ?? `Gagal (${r.status})`); terapkanKanal(d); setData(d); setGalat(null) })
      .catch(e => setGalat((e as Error).message))
  }, [])
  React.useEffect(() => {
    if (!aktif) return
    muat()
    const t = setInterval(muat, 5000)   // realtime: diagram ikut bergerak saat agen bekerja
    return () => clearInterval(t)
  }, [aktif, muat])
  return [data, galat, muat]
}

/* ───────────────────────── teks bantu ───────────────────────── */
const LABEL: Record<Status, string> = { diam: 'Belum mulai', kerja: 'Sedang bekerja', selesai: 'Selesai', tunggu: 'Menunggu', gagal: 'Gagal', dilewati: 'Dilewati' }
const warnaStatus = (st: Status, kanal?: IdKanal) => st === 'gagal' ? '#ef4444' : st === 'tunggu' ? '#eab308' : st === 'selesai' ? '#22c55e' : st === 'kerja' ? (kanalOf(kanal)?.warna ?? '#60a5fa') : '#71717a'
/** Label status yang menjawab pertanyaan berikutnya, bukan sekadar status. */
function labelStatus(s: Simpul, info?: Info): string {
  const st = info?.status ?? 'diam'
  if (st === 'diam') return info?.berikut ? `Mulai ±${info.berikut.jam}` : s.id === 'tari' ? 'Terjadwal Kamis 19.00' : 'Belum mulai'
  if (st === 'tunggu') return info?.bos ? 'Menunggu Bos' : `Menunggu · lanjut ${info?.lanjut}`
  if (st === 'gagal') return 'Gagal · diperbaiki'
  if (st === 'selesai') return info?.berikut ? `Lagi ±${info.berikut.jam}` : 'Selesai hari ini'
  if (st === 'kerja') return info?.selesaiPerk ? `Selesai ±${info.selesaiPerk}` : 'Bekerja'
  return LABEL[st]
}
const tujuanBerikut = (id: IdSimpul) => KABEL.filter(k => k.a === id && !k.syarat).map(k => POS[k.b].nama).filter((v, i, a) => a.indexOf(v) === i)

/* ───────────────────────── tampilan simpul ───────────────────────── */
const Kurung = () => (<><span className="ak-c ak-c-tl" /><span className="ak-c ak-c-tr" /><span className="ak-c ak-c-bl" /><span className="ak-c ak-c-br" /></>)

interface PropsSimpul { s: Simpul; info?: Info; progres: number; pilih: boolean; redup: boolean; sorot: boolean; onPilih: () => void; onHover: (on: boolean) => void }

function SimpulAgen({ s, info, progres, pilih, redup, sorot, onPilih, onHover }: PropsSimpul) {
  const R = 30, kel = 2 * Math.PI * (R + 6), st = info?.status ?? 'diam', k = kanalOf(info?.kanal)
  const w = warnaStatus(st, info?.kanal)
  return (
    <g className={`ak-simpul ak-${st}${pilih ? ' ak-pilih' : ''}${redup ? ' ak-redup' : ''}${sorot ? ' ak-sorot' : ''}`} transform={`translate(${s.x},${s.y})`}
      onClick={e => { e.stopPropagation(); onPilih() }} onMouseEnter={() => onHover(true)} onMouseLeave={() => onHover(false)}
      onFocus={() => onHover(true)} onBlur={() => onHover(false)} onKeyDown={e => e.key === 'Enter' && onPilih()} tabIndex={0} role="button"
      aria-label={`${s.nama}, ${s.jabatan} — ${labelStatus(s, info)}`}>
      {(st === 'kerja' || st === 'tunggu' || st === 'gagal') && <circle r={R + 18} className="ak-denyut" fill={w} />}
      <circle r={R + 6} className="ak-cincin-latar" />
      {st === 'kerja' && <circle r={R + 6} className="ak-cincin" stroke={w} strokeDasharray={`${kel * progres} ${kel}`} transform="rotate(-90)" />}
      {(st === 'tunggu' || st === 'gagal') && <circle r={R + 6} className="ak-cincin" stroke={w} strokeDasharray="4 5" />}
      <circle r={R} className="ak-badan" style={st === 'gagal' || st === 'tunggu' ? { stroke: w } : undefined} />
      <text y="7" textAnchor="middle" className="ak-inisial" fill={s.warna}>{s.inisial}</text>
      {st === 'selesai' && <g transform={`translate(${R - 6},${-R + 6})`}><circle r="8" fill="#22c55e" /><path d="M-3.5 0l2.5 2.5 4.5-5" stroke="#fff" strokeWidth="1.8" fill="none" /></g>}
      {st === 'tunggu' && <g transform={`translate(${R - 6},${-R + 6})`}><circle r="8" fill="#eab308" /><path d="M0-4v4l3 2" stroke="#fff" strokeWidth="1.6" fill="none" strokeLinecap="round" /></g>}
      {st === 'gagal' && <g transform={`translate(${R - 6},${-R + 6})`}><circle r="8" fill="#ef4444" /><path d="M0-4v5M0 3.5v.5" stroke="#fff" strokeWidth="2" strokeLinecap="round" /></g>}
      {st === 'kerja' && k && <circle cx={R - 4} cy={R - 4} r="6" fill={k.warna} stroke="var(--ak-paper)" strokeWidth="2" className="ak-hadir" />}
      <text y={R + 22} textAnchor="middle" className="ak-nama">{s.nama}</text>
      <text y={R + 36} textAnchor="middle" className="ak-jabatan">{s.jabatan}</text>
      <text y={R + 50} textAnchor="middle" className="ak-status-teks" fill={st === 'diam' ? undefined : w}>{labelStatus(s, info)}</text>
    </g>
  )
}

function SimpulSistem({ s, info, pilih, redup, sorot, onPilih, onHover, catatan }: PropsSimpul & { catatan: string }) {
  const st = info?.status ?? 'diam', w = warnaStatus(st, info?.kanal)
  return (
    <g className={`ak-simpul ak-${st}${pilih ? ' ak-pilih' : ''}${redup ? ' ak-redup' : ''}${sorot ? ' ak-sorot' : ''}`} transform={`translate(${s.x},${s.y})`}
      onClick={e => { e.stopPropagation(); onPilih() }} onMouseEnter={() => onHover(true)} onMouseLeave={() => onHover(false)}
      onFocus={() => onHover(true)} onBlur={() => onHover(false)} onKeyDown={e => e.key === 'Enter' && onPilih()} tabIndex={0} role="button"
      aria-label={`${s.nama}, ${s.jabatan} — ${labelStatus(s, info)}`}>
      {(st === 'kerja' || st === 'tunggu') && <rect x="-50" y="-30" width="100" height="60" rx="14" className="ak-denyut" fill={w} />}
      <rect x="-44" y="-24" width="88" height="48" rx="11" className="ak-badan" style={st === 'tunggu' ? { stroke: w } : undefined} />
      {s.id === 'unggah' && <path d="M-12 6l12-12 12 12M0-6v16" stroke="var(--ak-ink)" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />}
      {s.id === 'jadwal' && <g stroke="var(--ak-ink)" strokeWidth="2" fill="none" strokeLinecap="round"><circle r="12" /><path d="M0-7v7l5 4" /></g>}
      {s.id === 'setuju' && <path d="M-11 0l7 7 15-15" stroke="var(--ak-ink)" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />}
      {st === 'selesai' && <g transform="translate(38,-18)"><circle r="8" fill="#22c55e" /><path d="M-3.5 0l2.5 2.5 4.5-5" stroke="#fff" strokeWidth="1.8" fill="none" /></g>}
      <text y="42" textAnchor="middle" className="ak-nama">{s.nama}</text>
      <text y="56" textAnchor="middle" className="ak-jabatan">{catatan}</text>
    </g>
  )
}

function SimpulKanal({ s, info, pilih, redup, sorot, onPilih, onHover }: PropsSimpul) {
  const k = kanalOf(s.id as IdKanal)!, st = info?.status ?? 'diam'
  return (
    <g className={`ak-simpul ak-${st}${pilih ? ' ak-pilih' : ''}${redup ? ' ak-redup' : ''}${sorot ? ' ak-sorot' : ''}`} transform={`translate(${s.x - 70},${s.y - 30})`}
      onClick={e => { e.stopPropagation(); onPilih() }} onMouseEnter={() => onHover(true)} onMouseLeave={() => onHover(false)}
      onFocus={() => onHover(true)} onBlur={() => onHover(false)} onKeyDown={e => e.key === 'Enter' && onPilih()} tabIndex={0} role="button"
      aria-label={`${k.nama}, ${k.format} tayang ${k.tayang}`}>
      <rect width="150" height="60" rx="10" className="ak-badan" />
      <rect x="0" y="10" width="3" height="40" rx="1.5" fill={k.warna} />
      <text x="14" y="23" className="ak-nama" textAnchor="start">{k.nama}</text>
      <text x="14" y="42" className="ak-jabatan" textAnchor="start">{k.format} · {k.bahasa}</text>
      <text x="138" y="42" className="ak-jam" textAnchor="end">{k.tayang}</text>
      {st === 'selesai' && <g transform="translate(132,18)"><circle r="7" fill="#22c55e" /><path d="M-3 0l2 2 4-4.5" stroke="#fff" strokeWidth="1.6" fill="none" /></g>}
    </g>
  )
}

/* ───────────────────────── overlay: gelembung, tooltip, kartu ───────────────────────── */
const VB = { w: 1240, h: 660 }
/** Posisi overlay dalam % panggung; x dijepit agar tidak keluar tepi, dan dibalik ke bawah untuk simpul di tepi atas. */
function posisi(x: number, y: number, tinggi = 52): { style: React.CSSProperties; bawah: boolean } {
  const bawah = y < 170
  const cx = Math.min(VB.w - 170, Math.max(170, x))
  const cy = bawah ? y + tinggi : y - tinggi
  return { style: { left: `${(cx / VB.w) * 100}%`, top: `${(cy / VB.h) * 100}%` }, bawah }
}

function Gelembung({ s, info }: { s: Simpul; info: Info }) {
  const k = kanalOf(info.kanal), w = warnaStatus(info.status, info.kanal)
  const teks = info.status === 'tunggu' ? (info.bos ? 'Menunggu keputusan Bos di Discord' : `Menunggu kuota Claude · lanjut ${info.lanjut}`)
    : info.status === 'gagal' ? `${info.aksi} · ${info.lanjut}` : info.render != null ? `Merender film · ${info.render}%` : info.aksi
  const prog = info.perkiraan ? Math.min(1, (info.menit ?? 0) / info.perkiraan) : 0
  const { style, bawah } = posisi(s.x, s.y, s.jenis === 'agen' ? 46 : 34)
  return (
    <div className={`ak-gelembung${bawah ? ' ak-bawah' : ''}`} style={{ ...style, ['--w' as string]: w }} aria-hidden="true">
      <span className="ak-g-atas"><i />{k?.nama}<em>{info.mulai}</em></span>
      <span className="ak-g-teks">{teks}</span>
      {info.status === 'kerja' && !!info.perkiraan && <span className="ak-g-bar"><i style={{ width: `${prog * 100}%` }} /></span>}
    </div>
  )
}

function Pil({ st, teks, warna }: { st: Status; teks: string; warna: string }) {
  return <span className={`ak-pil ak-pil-${st}`} style={{ ['--w' as string]: warna }}><i />{teks}</span>
}

/** Baris "kapan" — inti matriks kasus. */
function barisKapan(s: Simpul, info?: Info): [string, React.ReactNode][] {
  const st = info?.status ?? 'diam', r: [string, React.ReactNode][] = []
  const kn = (id?: IdKanal) => kanalOf(id)?.nama ?? ''
  if (st === 'kerja') {
    r.push(['Sedang', info!.render != null ? `${info!.aksi} · ${info!.render}%` : info!.aksi])
    r.push(['Channel', kn(info!.kanal)])
    r.push(['Waktu', <>mulai {info!.mulai} · {menit(info!.menit)} dari ±{menit(info!.perkiraan)}<br />perkiraan selesai <b>±{info!.selesaiPerk}</b></>])
    const lanjut = tujuanBerikut(s.id)
    if (lanjut.length) r.push(['Lalu ke', lanjut.join(', ')])
  } else if (st === 'tunggu') {
    r.push(['Kenapa', info!.alasan ?? info!.aksi])
    r.push(['Channel', kn(info!.kanal)])
    r.push(info!.bos ? ['Tindakan', <b>Perlu keputusan Bos di Discord</b>] : ['Lanjut', <><b>otomatis {info!.lanjut}</b> · tidak perlu tindakan</>])
    r.push(['Menunggu sejak', info!.mulai])
  } else if (st === 'gagal') {
    r.push(['Masalah', info!.alasan ?? info!.aksi])
    r.push(['Channel', kn(info!.kanal)])
    r.push(['Penanganan', info!.lanjut ?? 'dicoba lagi otomatis 30–120 mnt'])
    r.push(['Bila tetap gagal', 'Ditandai gagal, Penjadwal mencoba lagi dari langkah ini'])
  } else if (st === 'selesai') {
    r.push(['Terakhir', <>{info!.hasil}<br /><small>{kn(info!.kanal)} · mulai {info!.mulai}</small></>])
    r.push(info?.berikut ? ['Berikutnya', <><b>±{info.berikut.jam}</b> · {kn(info.berikut.kanal)}<br /><small>{info.berikut.aksi}</small></>] : ['Berikutnya', `Tugas hari ini selesai · ${s.rutin}`])
  } else {
    if (info?.berikut) {
      r.push(['Mulai', <><b>±{info.berikut.jam}</b> · {kn(info.berikut.kanal)}</>])
      r.push(['Tugas', info.berikut.aksi])
      if (info.berikut.menunggu) r.push(['Menunggu', `${POS[info.berikut.menunggu].nama} selesai`])
    } else if (s.id === 'tari') r.push(['Jadwal', `${kamisBerikut()} · 19.00`])
    else r.push(['Hari ini', 'Tidak ada tugas'])
    r.push(['Rutin', s.rutin])
  }
  return r
}

function TipSimpul({ s, info, tahan, lepas }: { s: Simpul; info?: Info; tahan: () => void; lepas: () => void }) {
  const st = info?.status ?? 'diam'
  const { style, bawah } = posisi(s.x, s.y, s.jenis === 'kanal' ? 38 : 48)
  if (s.jenis === 'kanal') {
    const k = kanalOf(s.id as IdKanal)!
    return (
      <div className={`ak-tip${bawah ? ' ak-bawah' : ''}`} role="tooltip" style={style} onMouseEnter={tahan} onMouseLeave={lepas}>
        <div className="ak-tip-kepala"><span className="ak-ava ak-ava-kotak" style={{ background: k.warna }} /><div><b>{k.nama}</b><small>{s.jabatan}</small></div>
          <Pil st={st} teks={st === 'selesai' ? 'Terjadwal' : 'Diproduksi'} warna={warnaStatus(st === 'selesai' ? 'selesai' : 'kerja', k.id)} /></div>
        <dl className="ak-tip-isi"><dt>Hari ini</dt><dd>{k.format} · tayang <b>{k.tayang}</b></dd><dt>Judul</dt><dd>{k.judul}</dd><dt>Besok</dt><dd>{k.besok}</dd></dl>
        <p className="ak-tip-kaki">Klik untuk detail</p>
      </div>
    )
  }
  return (
    <div className={`ak-tip${bawah ? ' ak-bawah' : ''}`} role="tooltip" style={style} onMouseEnter={tahan} onMouseLeave={lepas}>
      <div className="ak-tip-kepala">
        {s.inisial ? <span className="ak-ava" style={{ color: s.warna }}>{s.inisial}</span> : <span className="ak-ava ak-ava-kotak" />}
        <div><b>{s.nama}</b><small>{s.jabatan}</small></div>
        <Pil st={st} teks={LABEL[st]} warna={warnaStatus(st, info?.kanal)} />
      </div>
      <dl className="ak-tip-isi">{barisKapan(s, info).map(([a, b]) => <React.Fragment key={a}><dt>{a}</dt><dd>{b}</dd></React.Fragment>)}</dl>
      <p className="ak-tip-kaki"><span>{s.mesin}</span>Klik untuk detail</p>
    </div>
  )
}

function KartuKabel({ k, x, y, ks, onTutup }: { k: Kabel; x: number; y: number; ks: Keadaan; onTutup: () => void }) {
  const key = kunci(k.a, k.b), kb = ks.kabel[key], aktif = kb?.st === 'aktif', j = ks.lewat[key]
  const st: Status = aktif ? 'kerja' : kb?.st === 'tunggu' ? 'tunggu' : kb?.st === 'gagal' ? 'gagal' : j ? 'selesai' : 'diam'
  const teks = aktif ? 'Mengalir sekarang' : kb?.st === 'tunggu' ? 'Tertahan (menunggu)' : kb?.st === 'gagal' ? 'Terhenti (gagal)'
    : j ? `Sudah lewat ${j.jam}` : kb?.st === 'rencana' ? `Berikutnya ±${kb.jam}` : k.syarat ? 'Bersyarat' : 'Tidak dipakai hari ini'
  const { style, bawah } = posisi(x, y, 16)
  return (
    <div className={`ak-tip ak-tip-klik${bawah ? ' ak-bawah' : ''}`} role="dialog" aria-label={`Kabel ${POS[k.a].nama} ke ${POS[k.b].nama}`} style={style} onClick={e => e.stopPropagation()}>
      <button className="ak-tutup" onClick={onTutup} aria-label="Tutup">×</button>
      <div className="ak-tip-kepala ak-tip-kabel">
        <div><b>{POS[k.a].nama} <span aria-hidden="true">→</span><span className="ak-sr"> ke </span> {POS[k.b].nama}</b><small>{POS[k.a].jabatan} ke {POS[k.b].jabatan}</small></div>
        <Pil st={st} teks={teks} warna={aktif ? warnaStatus('kerja', ks.kanalAktif ?? undefined) : warnaStatus(st)} />
      </div>
      <dl className="ak-tip-isi">
        <dt>Membawa</dt><dd>{k.apa}</dd>
        <dt>Kapan</dt><dd>{k.kapan}</dd>
        {k.berkas && <><dt>Berkas</dt><dd className="ak-mono">{k.berkas}</dd></>}
        {k.syarat && <><dt>Syarat</dt><dd>{k.syarat}</dd></>}
        {j && !aktif && <><dt>Terakhir</dt><dd>{j.jam} · {kanalOf(j.kanal)?.nama}</dd></>}
        {aktif && <><dt>Sekarang</dt><dd>{kanalOf(ks.kanalAktif)?.nama}</dd></>}
      </dl>
    </div>
  )
}

/** Kartu detail simpul — SATU templat untuk semua agen, sistem & channel (keputusan Bos 2026-11-21: "konsisten setiap agent"):
 *  Kepala · Tugas · Sekarang · Hari ini (4 baris) · Hasil terakhir (hasil/angka/catatan) · Berikutnya · 7 hari · Tombol · Kaki. */
const TAHAP_KANAL: [IdSimpul, string][] = [['sekar', 'Naskah'], ['uji', 'Uji baca'], ['bayu', 'Suara'], ['nadia', 'Film'], ['yoga', 'Kemasan'], ['qc', 'QC']]
const jamIso = (iso?: string | null) => (iso ? iso.slice(11, 16).replace(':', '.') : '')
const selisih = (a?: string | null, b?: string | null) => (a && b ? Math.max(0, Math.round((new Date(b).getTime() - new Date(a).getTime()) / 60000)) : null)
type BarisHari = { nama: string; warna: string; tanda: 'ok' | 'jalan' | 'tunggu' | 'gagal' | 'belum' | 'tidak'; teks: string }

function hariIni(s: Simpul, api: ApiAlur | null, info?: Info): BarisHari[] {
  if (!api) return KANAL.map(k => ({ nama: k.nama, warna: k.warna, tanda: 'belum', teks: '–' }))
  if (s.jenis === 'kanal') {
    const k = api.kanal.find(x => x.slot === s.id)
    const baris: BarisHari[] = TAHAP_KANAL.map(([simpul, nama]) => {
      const l = k?.langkah.filter(x => x.simpul === simpul && !/thumbnail/i.test(x.aksi)) ?? []
      if (!l.length) return { nama, warna: '#71717a', tanda: (k?.jenis === 'turunan' && simpul === 'uji') ? 'tidak' : 'belum', teks: (k?.jenis === 'turunan' && simpul === 'uji') ? 'tidak dipakai (versi EN)' : 'belum' }
      const a = l[0], z = l[l.length - 1]
      return z.selesai ? { nama, warna: '#3ddc84', tanda: 'ok', teks: `${jamIso(a.mulai)}–${jamIso(z.selesai)} · ${selisih(a.mulai, z.selesai)} mnt` }
        : { nama, warna: '#f2c14e', tanda: 'jalan', teks: `sedang · mulai ${jamIso(z.mulai)}` }
    })
    return baris
  }
  return KANAL.map(kk => {
    const k = api.kanal.find(x => x.slot === kk.id)
    const dasar = { nama: kk.nama, warna: kk.warna }
    if (!k) return { ...dasar, tanda: 'tidak', teks: 'tidak dijadwalkan' }
    if (s.id === 'jadwal') {
      const m = k.langkah[0]?.mulai
      return m ? { ...dasar, tanda: 'ok', teks: `dipicu ${jamIso(m)}` } : { ...dasar, tanda: 'belum', teks: k.mulai_jadwal ? `jadwal ${k.mulai_jadwal}` : 'belum dipicu' }
    }
    if (s.id === 'setuju') {
      const p = k.persetujuan
      return p.keputusan ? { ...dasar, tanda: p.keputusan === 'setuju' ? 'ok' : 'gagal', teks: `${p.keputusan === 'setuju' ? 'disetujui' : 'ditolak'} ${(p.keputusan_waktu ?? '').slice(11, 16).replace(':', '.')}${p.lewat ? ' · otomatis' : ''}` }
        : k.status === 'menunggu_bos' ? { ...dasar, tanda: 'tunggu', teks: 'menunggu keputusan Bos' } : { ...dasar, tanda: 'belum', teks: 'belum sampai sini' }
    }
    if (s.id === 'unggah') {
      return k.youtube ? { ...dasar, tanda: 'ok', teks: `terjadwal tayang ${k.tayang?.replace(':', '.') ?? ''}` }
        : k.persetujuan.keputusan === 'setuju' ? { ...dasar, tanda: 'jalan', teks: 'sedang diunggah / menunggu kuota' } : { ...dasar, tanda: 'belum', teks: 'belum' }
    }
    if (s.id === 'tari' || s.id === 'raka') return { ...dasar, tanda: 'tidak', teks: s.id === 'raka' ? 'tugas dibagikan 05.00' : 'tidak bertugas harian' }
    const l = k.langkah.filter(x => x.simpul === s.id)
    if (!l.length) {
      const lewat = ['selesai', 'siap', 'unggah'].includes(k.status) || !!k.youtube
      const tidakPakai = (s.id === 'uji' || s.id === 'dimas') && k.jenis === 'turunan'
      return { ...dasar, tanda: tidakPakai || lewat ? 'tidak' : 'belum', teks: tidakPakai ? 'tidak dipakai (versi EN)' : lewat ? 'tidak bertugas' : info?.berikut?.kanal === kk.id ? `±${info.berikut.jam}` : 'belum' }
    }
    const a = l[0], z = l[l.length - 1]
    if (!z.selesai) {
      const tunggu = k.sekarang?.tunggu_claude, gagal = k.sekarang?.terhenti || k.gagal
      return { ...dasar, tanda: gagal ? 'gagal' : tunggu ? 'tunggu' : 'jalan', teks: gagal ? `berhenti · mulai ${jamIso(z.mulai)}` : tunggu ? `tertahan · lanjut ${jamIso(k.sekarang?.lanjut)}` : `sedang · mulai ${jamIso(z.mulai)}` }
    }
    return { ...dasar, tanda: 'ok', teks: `${jamIso(a.mulai)}–${jamIso(z.selesai)} · ${selisih(a.mulai, z.selesai)} mnt${l.length > 1 ? ` · ${l.length}×` : ''}` }
  })
}

const IKON_HARI: Record<BarisHari['tanda'], string> = { ok: '✓', jalan: '●', tunggu: '‖', gagal: '!', belum: '±', tidak: '–' }

function KartuDetail({ s, info, ks, api, onTutup, otomatis, setOtomatis, pesan, muat, onBuka }: { s: Simpul; info?: Info; ks: Keadaan; api: ApiAlur | null; onTutup: () => void; otomatis: boolean; setOtomatis: (v: boolean) => void; pesan?: string | null; muat: () => void; onBuka: (t: TabAgen) => void }) {
  const st = info?.status ?? 'diam'
  const kiri = s.x > 820
  const tutupRef = React.useRef<HTMLButtonElement>(null)
  const [aksiPesan, setAksiPesan] = React.useState<string | null>(null)
  const geser = useGeser(s.id)
  React.useEffect(() => { tutupRef.current?.focus(); setAksiPesan(null) }, [s.id])
  const kn = (id?: IdKanal) => kanalOf(id)?.nama ?? ''
  const apiK = s.jenis === 'kanal' ? api?.kanal.find(x => x.slot === s.id) : undefined
  const ke = (hal: string) => () => { location.hash = `#/${hal}` }

  // ── Sekarang
  let sekarang: React.ReactNode = <span className="ak-kd-kosong">Tidak sedang bekerja</span>, progres: number | null = null, warnaSk = '#71717a'
  if (s.jenis === 'kanal') {
    const k = apiK
    const lbl = !k ? 'Belum ada data' : k.youtube ? `Terjadwal di YouTube · tayang ${k.tayang?.replace(':', '.') ?? ''}` : k.status === 'menunggu_bos' ? 'Menunggu keputusan Bos'
      : k.status === 'jalan' ? `Diproduksi · ${k.sekarang?.keterangan ?? ''}` : k.status === 'terhenti' ? 'Produksi berhenti' : 'Menunggu giliran produksi'
    sekarang = lbl; warnaSk = k?.youtube ? '#3ddc84' : k?.status === 'terhenti' ? '#ff6b6b' : k?.status === 'antre' || !k ? '#71717a' : '#f2c14e'
  } else if (st === 'kerja') {
    sekarang = <>{info!.render != null ? `${info!.aksi} · ${info!.render}%` : info!.aksi} · <b>{kn(info!.kanal)}</b></>
    progres = info!.perkiraan ? Math.min(1, (info!.menit ?? 0) / info!.perkiraan) : null
    warnaSk = '#f2c14e'
  } else if (st === 'tunggu') {
    sekarang = <>{info!.alasan ?? info!.aksi} · <b>{kn(info!.kanal)}</b><br /><small>{info!.bos ? 'Perlu keputusan Bos' : `Lanjut otomatis ${info!.lanjut ?? ''} · tidak perlu tindakan`}</small></>
    warnaSk = '#f2c14e'
  } else if (st === 'gagal') {
    sekarang = <>{info!.alasan ?? info!.aksi} · <b>{kn(info!.kanal)}</b><br /><small>{info!.lanjut ?? 'dicoba lagi otomatis'}</small></>
    warnaSk = '#ff6b6b'
  } else if (s.id === 'jadwal') { sekarang = api?.jadwal_aktif === false ? 'Sistem dijeda · tidak memicu produksi' : 'Aktif · memicu sesuai jadwal'; warnaSk = api?.jadwal_aktif === false ? '#71717a' : '#3ddc84' }

  // ── Hasil terakhir
  const h = s.jenis === 'kanal'
    ? { hasil: apiK?.judul ? `“${apiK.judul}”` : apiK?.topik ? `Topik: ${apiK.topik}` : null, angka: apiK ? `${apiK.format === 'panjang' ? 'video panjang' : 'Short'} · tayang ${apiK.tayang?.replace(':', '.') ?? '-'}` : null, catatan: apiK?.youtube ? apiK.youtube.url : null }
    : api?.agen?.hasil[s.id]
  const t7 = api?.agen?.tujuh[s.id]

  // ── Berikutnya
  const berikut = s.jenis === 'kanal' ? `Besok: ${kanalOf(s.id as IdKanal)?.besok ?? '-'}`
    : s.id === 'jadwal' ? (api?.agen?.hasil.jadwal?.angka ?? null) : info?.berikut ? `±${info.berikut.jam} · ${kn(info.berikut.kanal)} · ${info.berikut.aksi}` : s.id === 'tari' ? `${kamisBerikut()} 19.00 · laporan mingguan` : null

  // ── Tombol (sama untuk semua; agen: Lihat hasil · Log · Chat; sistem/channel: satu tombol pengaturannya)
  const ulangi = async () => {
    const k = api?.kanal.find(x => x.slot === info?.kanal)
    if (!k) return
    setAksiPesan('Melanjutkan…')
    try {
      const r = await fetch('/kantor-api/kendali/mulai', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Kantor': '1' }, body: JSON.stringify({ kanal: k.id }) })
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(d.error ?? `Gagal (${r.status})`)
      setAksiPesan(d.pesan ?? 'Dilanjutkan dari tahap terakhir'); muat()
    } catch (e) { setAksiPesan((e as Error).message) }
  }
  const dasar: [string, () => void, boolean?][] = [['Lihat hasil', () => onBuka('hasil')], ['Log', () => onBuka('log')]]
  const tombol: [string, () => void, boolean?][] = s.jenis === 'agen'
    ? [...dasar, ['Chat', () => onBuka('chat')]]
    : s.id === 'jadwal' ? [...dasar, ['Saklar & setup', ke('setup')]]
      : s.id === 'setuju' ? [...dasar, ['Persetujuan', ke('persetujuan')]]
        : s.id === 'unggah' ? [...dasar, ['Kuota', ke('kuota')]]
          : [['Buka di YouTube', () => { if (apiK?.youtube?.url) window.open(apiK.youtube.url, '_blank', 'noopener') }], ['Lihat hasil', ke('produksi')]]
  if (st === 'gagal' && s.jenis === 'agen') tombol.unshift(['Ulangi sekarang', ulangi, true])

  const hari = hariIni(s, api, info)
  const { style } = posisi(s.x + (kiri ? -50 : 50), s.y + 52, 0)
  const pil = s.jenis === 'kanal' ? (apiK?.youtube ? ['selesai', 'Terjadwal'] : apiK?.status === 'jalan' ? ['kerja', 'Diproduksi'] : ['diam', 'Belum tayang']) as [Status, string] : [st, LABEL[st]] as [Status, string]
  return (
    <div className={`ak-kartu-detail ak-kd${kiri ? ' ak-kiri' : ''}${geser.kelas}`} style={{ ...style, left: `${((s.x + (kiri ? -50 : 50)) / VB.w) * 100}%`, top: `${(Math.min(Math.max(s.y, 250), 410) / VB.h) * 100}%`, ...geser.gaya }}
      role="dialog" aria-label={`Detail ${s.nama}`} onClick={e => e.stopPropagation()} {...geser.pegangan}>
      <button ref={tutupRef} className="ak-tutup" onClick={onTutup} aria-label="Tutup">×</button>
      <div className="ak-tip-kepala">
        {s.inisial ? <span className="ak-ava" style={{ color: s.warna }}>{s.inisial}</span> : <span className="ak-ava ak-ava-kotak" style={s.jenis === 'kanal' ? { background: kanalOf(s.id as IdKanal)?.warna } : undefined} />}
        <div><b>{s.nama}</b><small>{s.jabatan}</small></div>
        <Pil st={pil[0]} teks={pil[1]} warna={warnaStatus(pil[0], info?.kanal ?? (s.jenis === 'kanal' ? s.id as IdKanal : undefined))} />
      </div>
      <p className="ak-peran"><span className="ak-kd-label">Tugas</span>{s.jenis === 'kanal' ? `Channel ${kanalOf(s.id as IdKanal)?.bahasa ?? ''} · tayang ${kanalOf(s.id as IdKanal)?.tayang ?? ''}` : s.peran}</p>

      <section className="ak-kd-bag">
        <span className="ak-kd-label">Sekarang</span>
        <div className="ak-kd-sekarang" style={{ ['--w' as string]: warnaSk }}><i />{<span>{sekarang}</span>}</div>
        <div className="ak-kd-bar" aria-hidden="true"><u style={{ width: `${progres != null ? Math.round(progres * 100) : 0}%`, background: warnaSk }} /></div>
        {progres != null && <small className="ak-kd-kecil">{Math.round(progres * 100)}% · perkiraan selesai ±{info?.selesaiPerk}</small>}
      </section>

      <section className="ak-kd-bag">
        <span className="ak-kd-label">Hari ini</span>
        <ul className="ak-kd-hari">
          {hari.map(b => (
            <li key={b.nama} className={`ak-kd-${b.tanda}`}><i style={{ background: b.warna }} /><b>{b.nama}</b><span><em>{IKON_HARI[b.tanda]}</em>{b.teks}</span></li>
          ))}
        </ul>
      </section>

      <section className="ak-kd-bag">
        <span className="ak-kd-label">Hasil terakhir</span>
        <dl className="ak-kd-hasil">
          <dt>Hasil</dt><dd>{h?.hasil ?? '–'}</dd>
          <dt>Angka</dt><dd>{h?.angka ?? '–'}</dd>
          <dt>Catatan</dt><dd className={h?.catatan ? 'ak-kd-catat' : ''}>{h?.catatan ?? 'tidak ada catatan'}</dd>
        </dl>
      </section>

      <dl className="ak-kd-hasil ak-kd-bag">
        <dt>Berikutnya</dt><dd>{berikut ?? (s.jenis === 'agen' && hari.some(b => b.tanda === 'ok') ? 'tugas hari ini selesai · lanjut besok' : '–')}</dd>
        <dt>7 hari</dt><dd>{t7 ? `rata-rata ${t7.rata != null ? menit(t7.rata) : '-'} · diulang ${t7.ulang}× · gagal ${t7.gagal}×` : '–'}</dd>
      </dl>

      {s.id === 'setuju' && (
        <label className="ak-sakelar">
          <input type="checkbox" role="switch" checked={otomatis} onChange={e => setOtomatis(e.target.checked)} />
          <span aria-hidden="true" />
          <div><b>{otomatis ? 'Unggah otomatis bila QC lolos' : 'Periksa dulu — tunggu persetujuan Bos'}</b>
            <small>{otomatis ? 'Video lolos QC langsung dijadwalkan. Bos tetap bisa menolak di Discord sebelum tayang.' : 'Setiap video menunggu Bos menyetujui atau menolak di Discord sebelum diunggah.'}</small>
            {pesan && <small className="ak-pesan" role="status">{pesan}</small>}</div>
        </label>
      )}

      <div className="ak-aksi">{tombol.map(([l, f, utama]) => <button key={l} className={utama ? 'ak-utama' : undefined} onClick={f}>{l}</button>)}</div>
      {aksiPesan && <small className="ak-pesan" role="status">{aksiPesan}</small>}
      <p className="ak-kd-kaki">{s.mesin ? <>Mesin: {s.mesin} · </> : null}Rutin: {s.rutin}</p>
    </div>
  )
}

/* ───────────────────────── ringkasan & modal detail ───────────────────────── */
function BarisJalan({ id, info, onPilih }: { id: IdSimpul; info: Info; onPilih: (id: IdSimpul) => void }) {
  return (
    <button className="ak-jalan" onClick={e => { e.stopPropagation(); onPilih(id) }} style={{ ['--w' as string]: warnaStatus(info.status, info.kanal) }}>
      <b>{POS[id].nama} <small>{POS[id].jabatan} · {kanalOf(info.kanal)?.nama}</small></b>
      <span>{info.status === 'tunggu' ? (info.bos ? 'Menunggu keputusan Bos' : `Menunggu kuota · lanjut ${info.lanjut}`) : info.status === 'gagal' ? `${info.alasan} · ${info.lanjut}` : `${info.aksi} · selesai ±${info.selesaiPerk}`}</span>
    </button>
  )
}

/** Modal native <dialog>: fokus terkunci di dalam, Esc & klik latar menutup, fokus kembali ke tombol pemicu. */
function ModalDetail({ jenis, judul, onTutup, children }: { jenis: string | null; judul: string; onTutup: () => void; children: React.ReactNode }) {
  const ref = React.useRef<HTMLDialogElement>(null)
  React.useEffect(() => {
    const d = ref.current
    if (!d) return
    if (jenis && !d.open) d.showModal()
    if (!jenis && d.open) d.close()
  }, [jenis])
  return (
    <dialog ref={ref} className="ak-modal" aria-labelledby="ak-modal-judul" onClose={onTutup} onClick={e => { e.stopPropagation(); if (e.target === e.currentTarget) onTutup() }}>
      <div className="ak-modal-isi">
        <div className="ak-modal-kepala"><h2 id="ak-modal-judul">{judul}</h2><button className="ak-tutup" onClick={onTutup} aria-label="Tutup">×</button></div>
        {children}
      </div>
    </dialog>
  )
}

/* ───────────────────────── jalur siaran (kapan tiap channel diproduksi & tayang) ───────────────────────── */
const AWAL = 4.5 * 60, AKHIR = 24 * 60
const xPct = (m: number) => `${((Math.min(AKHIR, Math.max(AWAL, m)) - AWAL) / (AKHIR - AWAL)) * 100}%`
function JalurSiaran({ ks, saring, setSaring, setSorot }: { ks: Keadaan; saring: IdKanal | null; setSaring: (f: (x: IdKanal | null) => IdKanal | null) => void; setSorot: (k: IdKanal | null) => void }) {
  const jamTanda = [6, 9, 12, 15, 18, 21, 24]
  return (
    <div className="ak-siaran" onClick={e => e.stopPropagation()}>
      <div className="ak-siaran-sumbu" aria-hidden="true"><span />
        <div>{jamTanda.map(h => <em key={h} style={{ left: xPct(h * 60) }}>{String(h % 24).padStart(2, '0')}.00</em>)}
          {[7, 9, 11, 13, 15, 17, 19, 21, 23].map(h => <u key={h} style={{ left: xPct(h * 60) }} title="Sinkron" />)}</div>
      </div>
      {ks.lajur.map(l => {
        const t = jamKe(l.k.tayang), on = saring === l.k.id
        const ket = l.status === 'selesai' ? `Terjadwal · tayang ${l.k.tayang}` : l.status === 'jalan' ? `Diproduksi · ${POS[l.siapa!].nama}`
          : l.status === 'sebagian' ? `Sebagian selesai · lanjut ±${fmt(l.lanjut ?? l.akhir)}` : `Antre · mulai ±${fmt(l.mulai)}`
        return (
          <div key={l.k.id} className={`ak-lajur ak-lajur-${l.status}${on ? ' ak-lajur-on' : ''}${saring && !on ? ' ak-redup' : ''}`} style={{ ['--w' as string]: l.k.warna }}>
            <button className="ak-lajur-nama" aria-pressed={on} onClick={() => setSaring(x => x === l.k.id ? null : l.k.id)}
              onMouseEnter={() => setSorot(l.k.id)} onMouseLeave={() => setSorot(null)} onFocus={() => setSorot(l.k.id)} onBlur={() => setSorot(null)}>
              <i />{l.k.nama}<small>{l.k.format} · {l.k.bahasa}</small>
            </button>
            <div className="ak-lajur-rel">
              <span className="ak-blok" style={{ left: xPct(l.mulai), width: `calc(${xPct(l.akhir)} - ${xPct(l.mulai)})` }} title={`Produksi ${fmt(l.mulai)}–${fmt(l.akhir)}`} />
              <span className="ak-tayang" style={{ left: xPct(t) }} title={`Tayang ${l.k.tayang}`} />
            </div>
            <span className="ak-lajur-ket">{ket}</span>
          </div>
        )
      })}
      <div className="ak-kini-rel" aria-hidden="true"><span style={{ left: xPct(ks.sekarang) }}><b>{fmt(ks.sekarang)}</b></span></div>
    </div>
  )
}

/* ───────────────────────── halaman ───────────────────────── */
export default function AlurKerja({ demo = true }: { demo?: boolean }) {
  const [gelap, setGelap] = React.useState(() => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-color-scheme: dark)').matches)
  const [pilih, setPilih] = React.useState<IdSimpul | null>(null)
  const [hoverSimpul, setHoverSimpul] = React.useState<IdSimpul | null>(null)
  const [hoverKabel, setHoverKabel] = React.useState<string | null>(null)   // hover kabel = hanya menyala (tanpa tooltip)
  const [kabelPilih, setKabelPilih] = React.useState<{ k: Kabel; x: number; y: number } | null>(null)   // klik kabel = kartu info
  React.useEffect(() => { if (pilih) setKabelPilih(null) }, [pilih])
  const [sorot, setSorot] = React.useState<IdKanal | null>(null)
  const [panelAgen, setPanelAgen] = React.useState<{ id: IdSimpul; tab: TabAgen; z: number }[]>([])
  const zRef = React.useRef(1)
  // tiap agen × (Hasil / Log / Chat) = kartu sendiri; membuka yang sudah terbuka hanya membawanya ke depan
  const bukaPanel = (id: IdSimpul, tab: TabAgen) => setPanelAgen(ps => { const z = ++zRef.current; return ps.some(p => p.id === id && p.tab === tab) ? ps.map(p => (p.id === id && p.tab === tab ? { ...p, z } : p)) : [...ps, { id, tab, z }] })
  const depankan = (id: IdSimpul, tab: TabAgen) => setPanelAgen(ps => { const z = ++zRef.current; return ps.map(p => (p.id === id && p.tab === tab ? { ...p, z } : p)) })
  const tutupPanelAgen = (id: IdSimpul, tab: TabAgen) => setPanelAgen(ps => ps.filter(p => !(p.id === id && p.tab === tab)))
  const [saring, setSaring] = React.useState<IdKanal | null>(null)
  const [otomatisDemo, setOtomatisDemo] = React.useState(true)
  const [jeda, setJeda] = React.useState(false)
  const [suara, setSuara] = React.useState(() => suaraAlur.suaraNyala())
  const [adaYt, setAdaYt] = React.useState(() => !!ambilPlaylist())
  const [sedangKerja, setSedangKerja] = React.useState(false)
  React.useEffect(() => { suaraAlur.pasangBuka(); return () => suaraAlur.hentikanLoading() }, [])
  const kurangi = useKurangiGerak()
  const diam = jeda || kurangi
  const ksDemo = useDemo(demo && !jeda, otomatisDemo)
  const [api, galatApi, muatUlang] = useAsli(!demo)
  const ksAsli = React.useMemo(() => (api ? dariApi(api) : null), [api])
  const ks = demo ? ksDemo : { ...(ksAsli ?? bangun([], MULAI_HARI, false, SEHAT_KOSONG)), setIstirahat: () => {} }
  const otomatis = demo ? otomatisDemo : api?.persetujuan === 'otomatis'
  const [simpanMode, setSimpanMode] = React.useState<string | null>(null)
  const [modal, setModal] = React.useState<'jalan' | 'jadwal' | 'log' | null>(null)
  const setOtomatis = (v: boolean) => {
    if (demo) return setOtomatisDemo(v)
    setSimpanMode('Menyimpan…')
    fetch('/kantor-api/pengaturan/umum', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Kantor': '1' }, body: JSON.stringify({ persetujuan: v ? 'otomatis' : 'manual' }) })
      .then(async r => { if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error ?? `Gagal (${r.status})`); setSimpanMode('Tersimpan — berlaku untuk video berikutnya'); muatUlang() })
      .catch(e => setSimpanMode(`Gagal menyimpan: ${(e as Error).message}`))
  }
  // suara: denyut loading selama ada agen bekerja; bunyi selesai/gagal saat status agen berubah (bukan saat pertama dimuat)
  const statusLalu = React.useRef<Record<string, Status> | null>(null)
  const tundaBerhenti = React.useRef<number | undefined>(undefined)
  const kunciStatus = Object.entries(ks.simpul).map(([id, v]) => `${id}:${v?.status}:${v?.kanal ?? ''}`).sort().join('|')
  React.useEffect(() => {
    const kini: Record<string, Status> = {}
    Object.entries(ks.simpul).forEach(([id, v]) => { if (v && POS[id as IdSimpul]?.jenis === 'agen') kini[id] = v.status })
    const lalu = statusLalu.current
    if (lalu && suara) {
      const selesai = Object.keys(kini).some(id => lalu[id] === 'kerja' && kini[id] === 'selesai')
      const gagal = Object.keys(kini).some(id => lalu[id] !== 'gagal' && kini[id] === 'gagal')
      if (gagal) suaraAlur.bunyiGagal()
      else if (selesai) suaraAlur.bunyiSelesai()
    }
    statusLalu.current = kini
    // musik jalan selama ada yang bekerja; jeda singkat antartahap (< 6 dtk) tidak memutus lagu
    window.clearTimeout(tundaBerhenti.current)
    if (Object.values(kini).includes('kerja')) setSedangKerja(true)
    else tundaBerhenti.current = window.setTimeout(() => setSedangKerja(false), 6000)
  }, [kunciStatus, suara])  // eslint-disable-line react-hooks/exhaustive-deps
  // musik: playlist YouTube Bos bila ada, selain itu lagu bawaan
  React.useEffect(() => {
    if (suara && sedangKerja && !adaYt) suaraAlur.mulaiLoading()
    else suaraAlur.hentikanLoading()
  }, [suara, sedangKerja, adaYt])
  const gantiYt = React.useCallback((ada: boolean) => setAdaYt(ada), [])
  const gantiSuara = () => setSuara(v => { suaraAlur.aturSuara(!v); return !v })
  const fokus = saring ?? sorot
  // tooltip bisa disentuh kursor (WCAG 1.4.13): tutup dengan jeda singkat, batal bila kursor masuk ke tooltip
  const tutupTip = React.useRef<number | undefined>(undefined)
  const tahanTip = () => window.clearTimeout(tutupTip.current)
  const lepasTip = () => { window.clearTimeout(tutupTip.current); tutupTip.current = window.setTimeout(() => { setHoverSimpul(null); setHoverKabel(null) }, 220) }
  // satu pengumuman "sopan" saat tahap berganti + satu "penting" saat gagal (bukan tiap detik progres)
  const tahap = Object.entries(ks.simpul).find(([, v]) => v && ['kerja', 'tunggu', 'gagal'].includes(v.status)) as [IdSimpul, Info] | undefined
  const kalimat = tahap ? `${POS[tahap[0]].nama}, ${kanalOf(tahap[1].kanal)?.nama ?? ''}: ${tahap[1].status === 'gagal' ? 'gagal, ' + tahap[1].alasan : tahap[1].status === 'tunggu' ? 'menunggu, ' + (tahap[1].alasan ?? '') : tahap[1].aksi}` : ''
  const [umum, setUmum] = React.useState('')
  React.useEffect(() => { const t = window.setTimeout(() => setUmum(kalimat), 600); return () => window.clearTimeout(t) }, [kalimat])

  React.useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') { setPilih(null); setHoverSimpul(null); setHoverKabel(null); setKabelPilih(null) } }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [])

  // kabel yang disorot: kabel di bawah kursor, atau semua kabel yang menyambung ke simpul di bawah kursor
  const kabelSorot = new Set<string>()
  const kabelFokus = kabelPilih ? kunci(kabelPilih.k.a, kabelPilih.k.b) : hoverKabel
  if (pilih) KABEL.forEach(k => { if (k.a === pilih || k.b === pilih) kabelSorot.add(kunci(k.a, k.b)) })
  else if (kabelFokus) kabelSorot.add(kabelFokus)
  else if (hoverSimpul) KABEL.forEach(k => { if (k.a === hoverSimpul || k.b === hoverSimpul) kabelSorot.add(kunci(k.a, k.b)) })
  const simpulSorot = new Set<IdSimpul>()
  if (kabelFokus) { const kb = KABEL_DARI[kabelFokus]; if (kb) { simpulSorot.add(kb.a); simpulSorot.add(kb.b) } }

  const redup = (id: IdSimpul) => {
    if (ks.istirahat) return true
    if (!fokus) return false
    const s = POS[id]
    if (s.jenis === 'kanal') return id !== fokus
    return ks.simpul[id]?.kanal !== fokus && s.jenis === 'agen'
  }
  const aktif = Object.entries(ks.simpul).filter(([, v]) => v && ['kerja', 'tunggu', 'gagal'].includes(v.status)) as [IdSimpul, Info][]
  const utama = aktif[0]
  const jamTetap = JADWAL.filter(j => !j.hari && /^\d\d\.\d\d$/.test(j.jam))
  const jadwalBerikut = [...jamTetap.filter(j => jamKe(j.jam) >= ks.sekarang), ...jamTetap].slice(0, 2)
  const hari = new Intl.DateTimeFormat('id-ID', { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date())
  const klikKabel = (e: React.MouseEvent<SVGPathElement>, k: Kabel) => {
    e.stopPropagation()
    const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect()
    setPilih(null)
    setKabelPilih({ k, x: ((e.clientX - r.left) / r.width) * VB.w, y: ((e.clientY - r.top) / r.height) * VB.h })
  }
  const hp = (id: IdSimpul) => (on: boolean) => { if (pilih) return; if (on) { tahanTip(); setHoverSimpul(id) } else lepasTip() }
  React.useEffect(() => { if (pilih) { setHoverSimpul(null); setHoverKabel(null) } }, [pilih])

  return (
    <div className={`ak-root${diam ? ' ak-diam-gerak' : ''}`} data-theme={gelap ? 'dark' : 'light'} onClick={() => { setPilih(null); setKabelPilih(null) }}>
      <p className="ak-sr" aria-live="polite">{umum.includes('gagal') ? '' : umum}</p>
      <p className="ak-sr" role="alert">{umum.includes('gagal') ? umum : ''}</p>
      {suara && <MusikYoutube putar={suara && sedangKerja} onGanti={gantiYt} />}
      {!demo && panelAgen.map((p, i) => <PanelAgen key={p.id + p.tab} id={p.id} urutan={i} z={70 + p.z} nama={POS[p.id].nama} jabatan={POS[p.id].jabatan} inisial={POS[p.id].inisial}
        warna={POS[p.id].warna} bisaChat={POS[p.id].jenis === 'agen'} tab={p.tab} onDepan={() => depankan(p.id, p.tab)} onTutup={() => tutupPanelAgen(p.id, p.tab)} />)}
      <style>{CSS}</style>

      {!demo && <PanelAtas api={api} lajur={ks.lajur.map(l => ({ id: l.k.id, mulai: l.mulai, akhir: l.akhir }))} galat={galatApi} muatUlang={muatUlang} gelap={gelap} setGelap={setGelap} suara={suara} gantiSuara={gantiSuara} />}
      {demo && <header className="ak-atas">
        <div className="ak-judul">
          <p className="ak-kini" style={{ ['--w' as string]: utama ? warnaStatus(utama[1].status, utama[1].kanal) : undefined }}>
            <i aria-hidden="true" /><b>{fmt(ks.sekarang)}</b>
            {ks.istirahat ? 'Kantor istirahat · produksi berikutnya besok 05.00'
              : utama ? <>{POS[utama[0]].nama} <span>({POS[utama[0]].jabatan})</span> — {utama[1].status === 'tunggu' ? (utama[1].bos ? 'menunggu keputusan Bos' : `menunggu kuota, lanjut ${utama[1].lanjut}`) : utama[1].aksi?.toLowerCase()} · {kanalOf(utama[1].kanal)?.nama}</>
              : 'Tidak ada yang berjalan'}
          </p>
          <span className="ak-alis ak-alis-kecil">{hari} · {demo ? 'simulasi' : galatApi ? 'data belum bisa dimuat — tekan Muat ulang' : api ? `data langsung, diperbarui ${api.sekarang.slice(11, 16).replace(':', '.')}` : 'memuat data…'}</span>

        </div>
        <div className="ak-sehat" aria-label="Kesehatan sistem" onClick={e => e.stopPropagation()}>
          <span className={`ak-meter${ks.sehat.claudeHabis ? ' ak-meter-tunggu' : ''}`}>
            <b>Claude</b>{ks.sehat.claudePersen != null && <i><u style={{ width: `${ks.sehat.claudePersen}%` }} /></i>}<small>{ks.sehat.claudeTeks}</small></span>
          <span className={`ak-meter${ks.sehat.cadangan ? ' ak-meter-cadangan' : ''}`}><b>Suara</b><small>{ks.sehat.suara}</small></span>
          <span className="ak-meter"><b>YouTube</b><i><u style={{ width: `${ks.sehat.youtubePersen}%` }} /></i><small>{ks.sehat.youtubeTeks}</small></span>
          <span className="ak-meter"><b>Render</b><small>{ks.sehat.render}</small></span>
          <span className="ak-meter"><b>Layanan</b><small>{ks.sehat.layanan}</small></span>
        </div>
        <div className="ak-kendali" onClick={e => e.stopPropagation()} role="group" aria-label="Kendali tampilan">
          <button onClick={() => setJeda(j => !j)}>{jeda ? 'Lanjutkan animasi' : 'Jeda animasi'}</button>
          <button onClick={gantiSuara} aria-pressed={suara}>{suara ? 'Suara nyala' : 'Suara mati'}</button>
          {demo ? <button onClick={() => ks.setIstirahat(!ks.istirahat)}>{ks.istirahat ? 'Bangunkan' : 'Simulasi istirahat'}</button> : <button onClick={muatUlang}>Muat ulang</button>}
          <button onClick={() => setGelap(g => !g)} aria-label={gelap ? 'Tema terang' : 'Tema gelap'}>{gelap ? 'Terang' : 'Gelap'}</button>
        </div>
      </header>}


      <div className="ak-isi">
        <div className={`ak-bingkai ak-panggung${ks.istirahat ? ' ak-tidur' : ''}${kabelFokus || hoverSimpul || pilih ? ' ak-ada-sorot' : ''}${pilih ? ' ak-modal-buka' : ''}`}>
          {pilih && <div className="ak-tirai" aria-hidden="true" onClick={e => { e.stopPropagation(); setPilih(null) }} />}
          <Kurung />
          {ks.istirahat && <div className="ak-istirahat"><b>Kantor sedang istirahat</b><span>Produksi berikutnya besok 05.00 · {KANAL[0].nama} lebih dulu</span></div>}
          <svg className="ak-diagram" viewBox={`0 0 ${VB.w} ${VB.h}`} role="img" aria-label="Diagram alur kerja kantor">
            <defs>
              <radialGradient id="ak-glow" cx="620" cy="320" r="520" gradientUnits="userSpaceOnUse">
                <stop offset="0" stopColor="var(--ak-raise)" stopOpacity="1" /><stop offset="1" stopColor="var(--ak-raise)" stopOpacity="0" />
              </radialGradient>
              <filter id="ak-nyala" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3.5" /></filter>
            </defs>
            <rect width={VB.w} height={VB.h} fill="url(#ak-glow)" />
            {KABEL.filter(k => slotAda(k.a) && slotAda(k.b)).map(k => {
              const key = kunci(k.a, k.b), d = dKabel(k)
              const kb = ks.kabel[key], stk = kb?.st
              const on = stk === 'aktif', revisi = key === 'uji>sekar'
              const hidup = kabelSorot.has(key)
              const lewat = stk === 'sudah'
              const warna = stk === 'gagal' ? '#ef4444' : stk === 'tunggu' ? '#eab308' : revisi && on ? '#ef4444' : kb && stk !== 'rencana' ? kanalOf(kb.kanal)?.warna : undefined
              const warnaHidup = warna ?? 'var(--ak-ink)'
              const pudar = !!fokus && (ks.lewat[key]?.kanal !== fokus) && !on
              return (
                <g key={key} className={`${pudar && !pilih ? 'ak-redup ' : ''}${hidup ? 'ak-kabel-hidup' : ''}${pilih ? (hidup ? ' ak-kabel-pilih' : ' ak-buram') : ''}`} style={hidup && pilih ? { ['--kp' as string]: POS[pilih].warna ?? '#fbbf24' } : undefined}>
                  {hidup && <path d={d} className="ak-kabel-cahaya" stroke={pilih ? POS[pilih].warna ?? warnaHidup : warnaHidup} filter="url(#ak-nyala)" />}
                  {hidup && pilih && <path d={d} className="ak-kabel-alir" stroke={POS[pilih].warna ?? warnaHidup} />}
                  {(on || stk === 'tunggu' || stk === 'gagal') && <path d={d} className="ak-kabel-cahaya ak-kabel-denyut" stroke={warna} filter="url(#ak-nyala)" />}
                  <path d={d} className={`ak-kabel${k.syarat && !stk ? ' ak-kabel-syarat' : ''}${stk ? ' ak-k-' + stk : ''}${revisi && on ? ' ak-kabel-revisi' : ''}`}
                    style={hidup ? { stroke: warnaHidup } : warna ? { stroke: warna } : undefined} />
                  <path d={d} className="ak-kabel-raba" onMouseEnter={() => setHoverKabel(key)} onMouseLeave={() => setHoverKabel(null)} onClick={e => klikKabel(e, k)}
                    tabIndex={0} role="button" aria-label={`Kabel ${POS[k.a].nama} ke ${POS[k.b].nama}: ${k.apa}`}
                    onKeyDown={e => { if (e.key === 'Enter') { const pt = (e.currentTarget as SVGPathElement).getPointAtLength((e.currentTarget as SVGPathElement).getTotalLength() / 2); setPilih(null); setKabelPilih({ k, x: pt.x, y: pt.y }) } }} />
                  {stk === 'tunggu' && !diam && <circle r="4.5" fill="#eab308" className="ak-paket"><animateMotion dur="3.2s" repeatCount="indefinite" path={d} /></circle>}
                  {on && !diam && [0, 0.33, 0.66].map(t => (
                    <circle key={t} r="4" fill={warna} className="ak-paket"><animateMotion dur="1.2s" begin={`${t * 1.2}s`} repeatCount="indefinite" path={d} /></circle>
                  ))}
                  {revisi && on && <text x={(POS.uji.x + POS.sekar.x) / 2 + 10} y={POS.sekar.y - 128} textAnchor="middle" className="ak-label-revisi">REVISI</text>}
                </g>
              )
            })}
            {S.filter(s => s.jenis === 'hub' || s.jenis === 'sistem').map(s => (
              <SimpulSistem key={s.id} s={s} info={ks.simpul[s.id]} progres={0} pilih={pilih === s.id} redup={redup(s.id)} sorot={simpulSorot.has(s.id)}
                onPilih={() => setPilih(s.id)} onHover={hp(s.id)}
                catatan={s.id === 'setuju' ? (!demo && !api ? 'Mode: memuat…' : otomatis ? 'Mode: otomatis' : 'Mode: periksa dulu') : labelStatus(s, ks.simpul[s.id]) === 'Belum mulai' ? s.jabatan : labelStatus(s, ks.simpul[s.id])} />
            ))}
            {S.filter(s => s.jenis === 'agen').map(s => (
              <SimpulAgen key={s.id} s={s} info={ks.simpul[s.id]} progres={ks.progres} pilih={pilih === s.id} redup={redup(s.id)} sorot={simpulSorot.has(s.id)}
                onPilih={() => setPilih(s.id)} onHover={hp(s.id)} />
            ))}
            {S.filter(s => s.jenis === 'kanal' && slotAda(s.id)).map(s => (
              <SimpulKanal key={s.id} s={s} info={ks.simpul[s.id]} progres={0} pilih={pilih === s.id} redup={redup(s.id)} sorot={simpulSorot.has(s.id)}
                onPilih={() => setPilih(s.id)} onHover={on => { hp(s.id)(on); setSorot(on ? s.id as IdKanal : null) }} />
            ))}
          </svg>
          <ul className="ak-legenda" aria-label="Keterangan garis">
            <li><i className="ak-l-sudah" />Sudah dilewati (warna channel)</li><li><i className="ak-l-paket" />Sedang mengalir</li>
            <li><i className="ak-l-tunggu" />Tertahan / menunggu</li><li><i className="ak-l-gagal" />Gagal</li>
            <li><i className="ak-l-rencana" />Berikutnya (belum)</li><li><i className="ak-l-garis" />Tidak dipakai hari ini</li><li><i className="ak-l-syarat" />Bersyarat</li>
          </ul>

          {!ks.istirahat && aktif.filter(([id]) => id !== pilih && id !== hoverSimpul).map(([id, info]) => <Gelembung key={id} s={POS[id]} info={info} />)}
          {hoverSimpul && hoverSimpul !== pilih && <TipSimpul s={POS[hoverSimpul]} info={ks.simpul[hoverSimpul]} tahan={tahanTip} lepas={lepasTip} />}
          {kabelPilih && <KartuKabel k={kabelPilih.k} x={kabelPilih.x} y={kabelPilih.y} ks={ks} onTutup={() => setKabelPilih(null)} />}
          {pilih && <KartuDetail s={POS[pilih]} info={ks.simpul[pilih]} ks={ks} api={demo ? null : api} muat={muatUlang} onBuka={t => bukaPanel(pilih, t)} onTutup={() => setPilih(null)} otomatis={otomatis} setOtomatis={setOtomatis} pesan={simpanMode} />}
        </div>

        {demo && <section className="ak-bingkai ak-panel-atas" aria-label="Jalur siaran hari ini">
          <Kurung />
          <div className="ak-panel-judul"><span className="ak-tag">Jalur siaran</span><small>Kapan tiap channel diproduksi & tayang · klik nama channel untuk menyaring diagram</small></div>
          <JalurSiaran ks={ks} saring={saring} setSaring={setSaring} setSorot={setSorot} />
        </section>}
        {demo && <aside className="ak-samping">
          <div className="ak-bingkai ak-kartu">
            <Kurung />
            <div className="ak-kartu-kepala"><span className="ak-tag">Sedang berjalan</span><b className="ak-angka">{aktif.length}</b></div>
            {aktif.length ? <BarisJalan id={aktif[0][0]} info={aktif[0][1]} onPilih={setPilih} /> : <p className="ak-ringkas-teks">Tidak ada yang berjalan.</p>}
            {aktif.length > 1 && <p className="ak-ringkas-teks">+{aktif.length - 1} pekerjaan lain</p>}
            <button className="ak-detail" onClick={e => { e.stopPropagation(); setModal('jalan') }}>Lihat detail</button>
          </div>
          <div className="ak-bingkai ak-kartu">
            <Kurung />
            <div className="ak-kartu-kepala"><span className="ak-tag">Jadwal berikutnya</span></div>
            <ol className="ak-jadwal ak-jadwal-ringkas">
              {jadwalBerikut.map(j => <li key={j.jam + j.apa}><time>{j.hari ? `${j.hari} ${j.jam}` : j.jam}</time><span>{j.apa}</span></li>)}
            </ol>
            <button className="ak-detail" onClick={e => { e.stopPropagation(); setModal('jadwal') }}>Lihat detail</button>
          </div>
          <div className="ak-bingkai ak-kartu">
            <Kurung />
            <div className="ak-kartu-kepala"><span className="ak-tag">Aktivitas terakhir</span></div>
            <ul className="ak-log ak-log-ringkas">
              {ks.log.slice(0, 2).map((l, i) => <li key={l.t + l.teks + i}><i style={{ background: l.warna }} /><time>{l.t}</time><span>{l.teks}</span></li>)}
            </ul>
            {!ks.log.length && <p className="ak-ringkas-teks">Belum ada aktivitas hari ini.</p>}
            <button className="ak-detail" onClick={e => { e.stopPropagation(); setModal('log') }}>Lihat detail</button>
          </div>
        </aside>}
        <ModalDetail jenis={modal} onTutup={() => setModal(null)} judul={modal === 'jalan' ? 'Sedang berjalan' : modal === 'jadwal' ? 'Jadwal sistem' : 'Aktivitas hari ini'}>
          {modal === 'jalan' && (aktif.length ? aktif.map(([id, info]) => <BarisJalan key={id} id={id} info={info} onPilih={x => { setModal(null); setPilih(x) }} />) : <p className="ak-ringkas-teks">Tidak ada yang berjalan.</p>)}
          {modal === 'jadwal' && <ol className="ak-jadwal">{JADWAL.map(j => <li key={j.jam + j.apa}><time>{j.hari ? `${j.hari} ${j.jam}` : j.jam}</time><span>{j.apa}</span><small>{j.siapa}</small></li>)}</ol>}
          {modal === 'log' && <ul className="ak-log">{ks.log.map((l, i) => <li key={l.t + l.teks + i}><i style={{ background: l.warna }} /><time>{l.t}</time><span>{l.teks}</span></li>)}</ul>}
        </ModalDetail>
      </div>
    </div>
  )
}

const CSS = `
${CSS_GESER}
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,650&family=Manrope:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
.ak-root{--ak-page:#efefef;--ak-hatch:rgba(0,0,0,.055);--ak-paper:#fbfbfb;--ak-card:#f4f4f4;--ak-raise:#fff;--ak-ink:#151515;--ak-soft:#3d3d3d;--ak-muted:#6f6f6f;--ak-faint:#9a9a9a;--ak-line:#e2e2e2;--ak-line-strong:#cfcfcf;--ak-bracket:#c4c4c4;--ak-tip:rgba(255,255,255,.96);--ak-tip-line:rgba(0,0,0,.09);--ak-shadow:0 18px 44px -18px rgba(0,0,0,.35);
--ak-display:"Bricolage Grotesque","Manrope",ui-sans-serif,system-ui,sans-serif;--ak-sans:"Manrope",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--ak-mono:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace;
min-height:100vh;box-sizing:border-box;background-color:var(--ak-page);background-image:repeating-linear-gradient(135deg,var(--ak-hatch) 0 1px,transparent 1px 10px);color:var(--ak-ink);font-family:var(--ak-sans);padding:16px clamp(12px,2vw,28px);transition:background-color .4s,color .4s}
.ak-root[data-theme=dark]{--ak-page:#0b0b0b;--ak-hatch:rgba(255,255,255,.04);--ak-paper:#111113;--ak-card:#18181b;--ak-raise:#1b1b1f;--ak-ink:#ededed;--ak-soft:#c9c9c9;--ak-muted:#9a9aa1;--ak-faint:#64646b;--ak-line:#26262b;--ak-line-strong:#3a3a40;--ak-bracket:#4a4a50;--ak-tip:rgba(22,22,25,.95);--ak-tip-line:rgba(255,255,255,.09);--ak-shadow:0 22px 50px -18px rgba(0,0,0,.8)}
.ak-root *{box-sizing:border-box}
.ak-root button{font-family:var(--ak-sans)}
.ak-muted{color:var(--ak-faint)}.ak-kecil{font-size:12px}.ak-mono{font-family:var(--ak-mono);font-size:11px}
.ak-tag{display:inline-block;padding:3px 9px;font-size:11px;color:var(--ak-soft);background:var(--ak-card);border:1px solid var(--ak-line)}

/* header */
.ak-atas{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 20px;margin-bottom:14px}
.ak-alis{font:500 11px var(--ak-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ak-faint)}
.ak-atas h1{margin:4px 0 6px;font:650 clamp(24px,2.6vw,34px)/1 var(--ak-display);letter-spacing:-.035em}
.ak-kini{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0;font-size:13.5px;color:var(--ak-soft)}
.ak-kini i{width:8px;height:8px;border-radius:50%;background:var(--w,var(--ak-faint));box-shadow:0 0 0 4px color-mix(in srgb,var(--w,transparent) 22%,transparent)}
.ak-kini b{font:500 13px var(--ak-mono);color:var(--ak-ink)}.ak-kini span{color:var(--ak-faint)}
.ak-kendali{display:inline-flex;border:1px solid var(--ak-line);background:var(--ak-paper)}
.ak-kendali button{border:0;border-left:1px solid var(--ak-line);background:none;color:var(--ak-soft);padding:8px 12px;font-size:12px;cursor:pointer}
.ak-kendali button:first-child{border-left:0}
.ak-kendali button:hover{color:var(--ak-ink);background:var(--ak-card)}

/* panel atas: jalur siaran + kesehatan */
.ak-panel-atas{padding:14px 16px 0}
.ak-panel-judul{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:8px}.ak-panel-judul small{font-size:11.5px;color:var(--ak-faint)}
.ak-siaran{position:relative;--kiri:170px;--kanan:190px}
.ak-siaran-sumbu{display:grid;grid-template-columns:var(--kiri) 1fr var(--kanan);height:20px}
.ak-siaran-sumbu div{position:relative}
.ak-siaran-sumbu em{position:absolute;top:2px;transform:translateX(-50%);font:10px var(--ak-mono);font-style:normal;color:var(--ak-faint)}
.ak-siaran-sumbu u{position:absolute;bottom:0;width:1px;height:4px;background:var(--ak-line-strong)}
.ak-lajur{display:grid;grid-template-columns:var(--kiri) 1fr var(--kanan);align-items:center;height:30px;border-top:1px dashed var(--ak-line);transition:opacity .3s}
.ak-lajur-nama{display:flex;align-items:center;gap:8px;height:100%;padding:0 8px 0 0;border:0;background:none;color:var(--ak-ink);font-size:12.5px;font-weight:600;cursor:pointer;text-align:left;white-space:nowrap;overflow:hidden}
@media (max-width:1180px){.ak-lajur-nama small{display:none}.ak-siaran{--kiri:130px}}
.ak-lajur-nama i{flex-shrink:0;width:8px;height:8px;border-radius:2px;background:var(--w)}
.ak-lajur-nama small{font:10px var(--ak-mono);color:var(--ak-faint);font-weight:400}
.ak-lajur-nama:hover,.ak-lajur-on .ak-lajur-nama{text-decoration:underline;text-decoration-color:var(--w);text-underline-offset:4px;text-decoration-thickness:2px}
.ak-lajur-rel{position:relative;height:100%;background-image:linear-gradient(to right,var(--ak-line) 1px,transparent 1px);background-size:calc(100% / 6.5) 100%}
.ak-blok{position:absolute;top:9px;height:12px;border-radius:3px;background:var(--w);opacity:.9;min-width:4px}
.ak-lajur-antre .ak-blok{background:repeating-linear-gradient(135deg,color-mix(in srgb,var(--w) 55%,transparent) 0 3px,transparent 3px 6px);border:1px solid color-mix(in srgb,var(--w) 60%,transparent)}
.ak-lajur-selesai .ak-blok{opacity:.45}
.ak-tayang{position:absolute;top:50%;width:11px;height:11px;transform:translate(-50%,-50%) rotate(45deg);background:var(--ak-paper);border:2px solid var(--w)}
.ak-lajur-selesai .ak-tayang{background:var(--w)}
.ak-lajur-ket{padding-left:14px;font-size:11.5px;color:var(--ak-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ak-lajur-jalan .ak-lajur-ket{color:var(--ak-ink)}
.ak-kini-rel{position:absolute;left:var(--kiri);right:var(--kanan);top:0;bottom:0;pointer-events:none}
.ak-kini-rel span{position:absolute;top:20px;bottom:-14px;width:0;border-left:1.5px solid var(--ak-ink);transition:left .2s linear}
.ak-kini-rel b{position:absolute;bottom:-4px;left:0;transform:translateX(-50%);padding:1px 5px;background:var(--ak-ink);color:var(--ak-paper);font:500 10px var(--ak-mono)}
.ak-sehat{display:flex;flex-wrap:wrap;gap:6px;flex:1 1 380px;justify-content:center;align-self:center}
.ak-meter{display:inline-flex;align-items:center;gap:7px;padding:6px 10px;background:var(--ak-paper);border:1px solid var(--ak-line);font-size:11.5px}
.ak-meter b{font-weight:600}.ak-meter small{color:var(--ak-muted);font:10.5px var(--ak-mono)}
.ak-meter i{position:relative;display:inline-block;width:44px;height:4px;border-radius:2px;background:var(--ak-line);overflow:hidden}
.ak-meter u{position:absolute;left:0;top:0;height:100%;background:var(--ak-ink);transition:width .3s}
.ak-meter-tunggu{border-color:#eab308}.ak-meter-tunggu b,.ak-meter-tunggu small{color:#eab308}.ak-meter-tunggu u{background:#eab308}
.ak-meter-cadangan small{color:#38bdf8}
.ak-panel-atas{padding-bottom:14px!important}

/* tata letak */
.ak-isi{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;align-items:start}
/* urutan layar (permintaan Bos): ringkasan & jalur siaran di atas, diagram di bawahnya */
.ak-samping{order:1}.ak-panel-atas{order:2}.ak-panggung{order:3}
.ak-alis-kecil{display:block;margin-top:4px;font-size:10px}
.ak-samping .ak-kartu{display:flex;flex-direction:column;gap:8px;padding:12px 16px 14px}
.ak-kartu-kepala{display:flex;align-items:center;justify-content:space-between}
.ak-angka{font:600 18px var(--ak-display)}
.ak-samping .ak-jalan{margin-top:0}
.ak-ringkas-teks{margin:0;font-size:12px;color:var(--ak-muted)}
.ak-jadwal-ringkas,.ak-log-ringkas{margin-top:0}
.ak-log-ringkas li span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ak-detail{margin-top:auto;align-self:flex-start;padding:6px 12px;border:1px solid var(--ak-line-strong);border-radius:8px;background:var(--ak-raise);color:var(--ak-ink);font-size:12px;font-weight:600;cursor:pointer}
.ak-detail:hover{border-color:var(--ak-ink)}
.ak-detail:focus-visible{outline:2px solid var(--ak-ink);outline-offset:2px}
.ak-modal{position:fixed;inset:0;margin:auto;height:fit-content;width:min(560px,calc(100vw - 32px));max-height:min(80vh,720px);padding:0;border:1px solid var(--ak-tip-line);border-radius:14px;background:var(--ak-paper);color:var(--ak-ink);box-shadow:var(--ak-shadow);font-family:var(--ak-sans)}
.ak-modal::backdrop{background:rgba(0,0,0,.55);-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px)}
.ak-modal-isi{display:flex;flex-direction:column;gap:10px;padding:18px 20px 22px}
.ak-modal-kepala{position:relative;display:flex;align-items:center;justify-content:space-between}
.ak-modal-kepala h2{margin:0;font:650 18px var(--ak-display)}
.ak-modal-kepala .ak-tutup{position:static}
.ak-bingkai{position:relative;background:var(--ak-paper);border:1px solid var(--ak-line)}
.ak-c{position:absolute;width:12px;height:12px;border:0 solid var(--ak-bracket);pointer-events:none;transition:transform .35s cubic-bezier(.2,.8,.2,1),border-color .3s;z-index:2}
.ak-c-tl{top:-6px;left:-6px;border-top-width:1.5px;border-left-width:1.5px}.ak-c-tr{top:-6px;right:-6px;border-top-width:1.5px;border-right-width:1.5px}
.ak-c-bl{bottom:-6px;left:-6px;border-bottom-width:1.5px;border-left-width:1.5px}.ak-c-br{bottom:-6px;right:-6px;border-bottom-width:1.5px;border-right-width:1.5px}
.ak-bingkai:hover>.ak-c{border-color:var(--ak-ink)}.ak-bingkai:hover>.ak-c-tl{transform:translate(-3px,-3px)}.ak-bingkai:hover>.ak-c-tr{transform:translate(3px,-3px)}.ak-bingkai:hover>.ak-c-bl{transform:translate(-3px,3px)}.ak-bingkai:hover>.ak-c-br{transform:translate(3px,3px)}
.ak-diagram{display:block;width:100%;height:auto;max-height:calc(100vh - 150px);transition:opacity .4s,filter .4s}
.ak-tidur .ak-diagram{opacity:.35;filter:grayscale(.8)}
.ak-istirahat{position:absolute;left:50%;top:44%;transform:translate(-50%,-50%);z-index:3;display:flex;flex-direction:column;align-items:center;gap:4px;padding:14px 22px;background:var(--ak-paper);border:1px solid var(--ak-line-strong);text-align:center}
.ak-istirahat b{font-size:15px}.ak-istirahat span{font-size:12px;color:var(--ak-muted)}
.ak-legenda{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0;padding:10px 16px;list-style:none;border-top:1px solid var(--ak-line);font-size:11px;color:var(--ak-muted)}
.ak-legenda li{display:flex;align-items:center;gap:7px}
.ak-legenda i{display:inline-block;width:22px;height:0;border-top:1.6px solid var(--ak-line-strong)}
.ak-legenda .ak-l-syarat{border-top-style:dotted;border-top-width:2px}.ak-legenda .ak-l-revisi{border-top:2px dashed #ef4444}
.ak-legenda .ak-l-paket{width:8px;height:8px;border:0;border-radius:50%;background:#f59e0b;box-shadow:10px 0 0 #a78bfa}

/* kabel */
.ak-kabel{fill:none;stroke:var(--ak-line-strong);stroke-width:1.4;transition:stroke .25s,stroke-width .25s,opacity .25s}
.ak-kabel-raba{fill:none;stroke:transparent;stroke-width:16;cursor:pointer;outline:none}
.ak-kabel-raba:focus-visible{stroke:var(--ak-ink);stroke-opacity:.25}
.ak-tip-klik{z-index:8;width:340px}
.ak-tip-klik .ak-tip-kabel{padding-right:26px}
.ak-kabel-lewat{stroke-width:1.8;opacity:.5}
.ak-k-sudah{stroke-width:2.2;opacity:.85}
.ak-k-aktif{stroke-width:2.8;opacity:1;stroke-dasharray:5 6}
.ak-k-tunggu{stroke-width:2.4;opacity:1;stroke-dasharray:3 6}
.ak-k-gagal{stroke-width:2.4;opacity:1;stroke-dasharray:7 5}
.ak-k-rencana{stroke-width:1.6;opacity:.9;stroke-dasharray:2 7;stroke:var(--ak-soft)}
.ak-kabel-denyut{opacity:.35}
.ak-legenda .ak-l-sudah{border-top:2.5px solid #f59e0b}.ak-legenda .ak-l-tunggu{border-top:2.5px dashed #eab308}
.ak-legenda .ak-l-gagal{border-top:2.5px dashed #ef4444}.ak-legenda .ak-l-rencana{border-top:2px dotted var(--ak-soft)}
.ak-kabel-on{stroke-width:2.4;opacity:1;stroke-dasharray:4 5}
.ak-kabel-syarat{stroke-dasharray:2 5}
.ak-kabel-revisi{stroke-dasharray:5 5}
.ak-kabel-hidup .ak-kabel{stroke-width:2.6;opacity:1}
.ak-kabel-cahaya{fill:none;stroke-width:7;opacity:.55;pointer-events:none}
.ak-ada-sorot .ak-kabel{opacity:.28}
.ak-ada-sorot .ak-kabel-hidup .ak-kabel,.ak-ada-sorot .ak-kabel-on{opacity:1}
.ak-label-revisi{font:700 10px var(--ak-mono);fill:#ef4444;letter-spacing:.12em}
.ak-paket{filter:drop-shadow(0 0 4px currentColor)}

/* simpul */
.ak-simpul{cursor:pointer;outline:none;transition:opacity .3s}
.ak-redup{opacity:.22}
.ak-simpul .ak-badan{fill:var(--ak-raise);stroke:var(--ak-line-strong);stroke-width:1.4;transition:stroke .25s,stroke-width .25s}
.ak-simpul:hover .ak-badan,.ak-pilih .ak-badan,.ak-sorot .ak-badan{stroke:var(--ak-ink);stroke-width:2}
.ak-simpul:focus-visible .ak-badan{stroke:var(--ak-ink);stroke-width:3}
.ak-cincin-latar{fill:none;stroke:var(--ak-line);stroke-width:3}
.ak-cincin{fill:none;stroke-width:3;stroke-linecap:round}
.ak-denyut{opacity:.16;transform-box:fill-box;transform-origin:center}
.ak-hadir{transform-box:fill-box;transform-origin:center}
.ak-diam .ak-badan{opacity:.8}
.ak-inisial{font:600 20px var(--ak-display)}
.ak-nama{font:650 13px var(--ak-display);fill:var(--ak-ink);letter-spacing:-.01em}
.ak-jabatan{font:500 10.5px var(--ak-sans);fill:var(--ak-muted)}
.ak-status-teks{font:500 9.5px var(--ak-mono);fill:var(--ak-faint)}
.ak-jam{font:500 13px var(--ak-mono);fill:var(--ak-ink)}

/* gelembung otomatis */
.ak-gelembung{position:absolute;transform:translate(-50%,-100%);z-index:4;pointer-events:none;display:flex;flex-direction:column;gap:3px;min-width:170px;max-width:230px;padding:8px 11px 9px;
  background:var(--ak-tip);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);border:1px solid var(--ak-tip-line);border-radius:10px;box-shadow:var(--ak-shadow);font-size:12px;line-height:1.35}
.ak-gelembung.ak-bawah{transform:translate(-50%,0)}
.ak-g-atas{display:flex;align-items:center;gap:6px;font:600 10px var(--ak-mono);letter-spacing:.05em;text-transform:uppercase;color:var(--ak-muted)}
.ak-g-atas i{width:6px;height:6px;border-radius:50%;background:var(--w)}
.ak-g-atas em{margin-left:auto;font-style:normal;font-weight:400}
.ak-g-teks{color:var(--ak-ink)}
.ak-g-bar{position:relative;height:3px;margin-top:3px;border-radius:2px;background:var(--ak-line);overflow:hidden}
.ak-g-bar i{position:absolute;inset:0 auto 0 0;background:var(--w);transition:width .2s linear}

/* tooltip & kartu */
.ak-tip{position:absolute;transform:translate(-50%,-100%);z-index:6;width:300px;padding:12px 14px 10px;background:var(--ak-tip);-webkit-backdrop-filter:blur(14px) saturate(1.2);backdrop-filter:blur(14px) saturate(1.2);
  border:1px solid var(--ak-tip-line);border-radius:12px;box-shadow:var(--ak-shadow);font-size:12.5px;line-height:1.45;color:var(--ak-ink)}
.ak-tip.ak-bawah{transform:translate(-50%,0)}
.ak-tip-kepala{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:10px}
.ak-tip-kepala b{display:block;font:650 15px/1.15 var(--ak-display);letter-spacing:-.01em}
.ak-tip-kepala small{display:block;font-size:11.5px;color:var(--ak-muted)}
.ak-tip-kabel{grid-template-columns:1fr auto}
.ak-ava{display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:var(--ak-raise);border:1px solid var(--ak-line-strong);font:650 14px var(--ak-display)}
.ak-ava-kotak{border-radius:8px;background:var(--ak-card)}
.ak-pil{display:inline-flex;align-items:center;gap:6px;padding:3px 9px;border-radius:999px;font:500 10.5px var(--ak-mono);white-space:nowrap;color:var(--ak-ink);
  background:color-mix(in srgb,var(--w) 16%,transparent);border:1px solid color-mix(in srgb,var(--w) 40%,transparent)}
.ak-pil i{width:6px;height:6px;border-radius:50%;background:var(--w)}
.ak-tip-isi{display:grid;grid-template-columns:86px 1fr;gap:6px 12px;margin:12px 0 0;padding-top:10px;border-top:1px solid var(--ak-tip-line)}
.ak-tip-isi dt{color:var(--ak-muted);font-size:11.5px}.ak-tip-isi dd{margin:0}.ak-tip-isi small{color:var(--ak-muted)}
.ak-tip-kaki{display:flex;justify-content:space-between;gap:10px;margin:10px 0 0;padding-top:8px;border-top:1px solid var(--ak-tip-line);font-size:10.5px;color:var(--ak-faint)}
.ak-tip-kaki span{flex:1;min-width:0;font-family:var(--ak-mono);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ak-kartu-detail{position:absolute;z-index:7;width:330px;transform:translateY(-50%);padding:16px 18px 18px;background:var(--ak-tip);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);
  border:1px solid var(--ak-tip-line);border-radius:14px;box-shadow:var(--ak-shadow);font-size:12.5px;line-height:1.45}
.ak-kartu-detail.ak-kiri{transform:translate(-100%,-50%)}
.ak-kartu-detail .ak-pil{margin-top:10px}
.ak-peran{margin:10px 0 0;font-size:12.5px;color:var(--ak-soft)}
.ak-tutup{position:absolute;right:10px;top:8px;width:28px;height:28px;border:0;border-radius:8px;background:none;color:var(--ak-muted);font-size:18px;cursor:pointer}
.ak-tutup:hover{background:var(--ak-card);color:var(--ak-ink)}
.ak-tirai{position:absolute;inset:0;z-index:1;background:rgba(8,8,10,.16);cursor:default;animation:ak-tirai .25s ease-out}
.ak-modal-buka .ak-diagram{position:relative;z-index:2}
.ak-modal-buka .ak-buram,.ak-modal-buka .ak-simpul:not(.ak-pilih),.ak-modal-buka .ak-legenda{filter:blur(2px);opacity:.45;transition:filter .3s,opacity .3s}
.ak-modal-buka .ak-simpul.ak-pilih{filter:drop-shadow(0 0 14px var(--ak-ink))}
@keyframes ak-tirai{from{opacity:0}to{opacity:1}}
.ak-modal-buka .ak-diagram{pointer-events:none}
.ak-modal-buka .ak-gelembung,.ak-modal-buka .ak-tip{display:none}
.ak-kabel-pilih .ak-kabel{stroke:var(--kp)!important;stroke-width:2.8;opacity:1!important}
.ak-kabel-pilih .ak-kabel-cahaya{opacity:.8;stroke-width:9}
.ak-kabel-alir{fill:none;stroke-width:2.8;stroke-dasharray:6 14;stroke-linecap:round;animation:ak-alir 1s linear infinite;pointer-events:none}
@keyframes ak-alir{to{stroke-dashoffset:-20}}
@media (prefers-reduced-motion: reduce){.ak-kabel-alir,.ak-tirai{animation:none}}
.ak-kd{width:360px;max-height:min(86vh,640px);overflow:auto;scrollbar-width:thin}
.ak-kd .ak-pil{margin-top:0;margin-left:auto}
.ak-kd .ak-tip-kepala{padding-right:26px}
.ak-kd-label{display:block;margin-bottom:5px;font:500 10px var(--ak-mono);text-transform:uppercase;letter-spacing:.07em;color:var(--ak-faint)}
.ak-kd-bag{margin-top:12px;padding-top:10px;border-top:1px solid var(--ak-tip-line)}
.ak-kd-sekarang{display:flex;gap:8px;align-items:flex-start;font-size:12.5px;line-height:1.45}
.ak-kd-sekarang>i{flex:none;width:8px;height:8px;margin-top:5px;border-radius:50%;background:var(--w)}
.ak-kd-sekarang small{color:var(--ak-muted)}.ak-kd-kosong{color:var(--ak-muted)}
.ak-kd-bar{height:4px;margin-top:8px;border-radius:2px;background:var(--ak-line);overflow:hidden}.ak-kd-bar u{display:block;height:100%;transition:width .6s}
.ak-kd-kecil{display:block;margin-top:4px;font:10.5px var(--ak-mono);color:var(--ak-muted)}
.ak-kd-hari{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:4px}
.ak-kd-hari li{display:grid;grid-template-columns:3px 112px 1fr;gap:8px;align-items:center;font-size:12px}
.ak-kd-hari li>i{width:3px;height:14px;border-radius:1px}.ak-kd-hari b{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ak-kd-hari span{font:11px var(--ak-mono);color:var(--ak-muted)}.ak-kd-hari em{display:inline-block;width:14px;font-style:normal;font-weight:700}
.ak-kd-ok em{color:#3ddc84}.ak-kd-jalan em,.ak-kd-tunggu em{color:#f2c14e}.ak-kd-gagal em{color:#ff6b6b}.ak-kd-belum em,.ak-kd-tidak em{color:var(--ak-faint)}
.ak-kd-jalan span,.ak-kd-tunggu span{color:var(--ak-ink)}.ak-kd-tidak span{opacity:.7}
.ak-kd-hasil{display:grid;grid-template-columns:76px 1fr;gap:4px 10px;margin:0;font-size:12.5px}
.ak-kd-hasil dt{color:var(--ak-muted)}.ak-kd-hasil dd{margin:0;overflow-wrap:anywhere}
.ak-kd-catat{color:#d9a521}
.ak-kd-kaki{margin:12px 0 0;font:10.5px var(--ak-mono);color:var(--ak-faint);line-height:1.5}
.ak-riwayat{margin-top:12px;padding-top:10px;border-top:1px solid var(--ak-tip-line)}
.ak-riwayat>span{font:500 10px var(--ak-mono);text-transform:uppercase;letter-spacing:.06em;color:var(--ak-faint)}
.ak-riwayat ol{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-direction:column;gap:6px}
.ak-riwayat li{display:grid;grid-template-columns:42px 1fr;gap:8px;padding-left:8px;border-left:2px solid var(--w)}
.ak-riwayat time{font:10.5px var(--ak-mono);color:var(--ak-muted)}.ak-riwayat small{display:block;color:var(--ak-faint);font-size:10.5px}
.ak-daftar{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-direction:column;gap:7px;font-size:12.5px}
.ak-daftar li{display:grid;grid-template-columns:8px 1fr auto;gap:8px;align-items:center}
.ak-daftar i{width:8px;height:8px;border-radius:50%}.ak-daftar span{font:11px var(--ak-mono);color:var(--ak-muted)}
.ak-aksi{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.ak-aksi button{flex:1 1 auto;padding:8px 10px;border:1px solid var(--ak-line-strong);border-radius:8px;background:var(--ak-raise);color:var(--ak-ink);font-size:12px;font-weight:600;cursor:pointer}
.ak-aksi button:hover{border-color:var(--ak-ink)}
.ak-aksi .ak-utama{background:var(--ak-ink);color:var(--ak-paper);border-color:var(--ak-ink)}

/* samping */
.ak-samping{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;align-items:stretch}
.ak-kartu{padding:16px 18px}
.ak-jalan{display:flex;flex-direction:column;gap:3px;width:100%;margin-top:10px;padding:9px 11px;text-align:left;border:1px solid var(--ak-line);border-left:3px solid var(--w);background:var(--ak-raise);color:var(--ak-ink);font-size:12px;cursor:pointer}
.ak-jalan:hover{border-color:var(--ak-ink);border-left-color:var(--w)}
.ak-jalan b{font-size:12.5px}.ak-jalan b small{font-weight:400;color:var(--ak-faint)}.ak-jalan span{color:var(--ak-muted)}
.ak-log{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-direction:column;gap:9px;font-size:12px}
.ak-log li{display:grid;grid-template-columns:8px 40px 1fr;gap:8px;align-items:baseline}
.ak-log i{width:8px;height:8px;border-radius:50%;align-self:center}
.ak-log time{font-family:var(--ak-mono);color:var(--ak-faint);font-size:11px}
.ak-jadwal{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-direction:column;gap:7px;font-size:12px}
.ak-jadwal li{display:grid;grid-template-columns:78px 1fr;gap:2px 8px}
.ak-jadwal time{font-family:var(--ak-mono);font-size:11px;color:var(--ak-ink)}
.ak-jadwal small{grid-column:2;color:var(--ak-faint);font-size:10.5px}
.ak-sakelar{display:grid;grid-template-columns:40px 1fr;gap:10px;align-items:start;margin-top:14px;padding:10px;border:1px solid var(--ak-tip-line);border-radius:10px;cursor:pointer}
.ak-sakelar input{position:absolute;opacity:0;width:1px;height:1px}
.ak-sakelar>span{position:relative;width:40px;height:22px;border-radius:11px;background:var(--ak-line-strong);transition:background-color .2s}
.ak-sakelar>span::after{content:"";position:absolute;left:3px;top:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:translate .2s}
.ak-sakelar input:checked+span{background:#16a34a}
.ak-sakelar input:checked+span::after{translate:18px 0}
.ak-sakelar input:focus-visible+span{outline:2px solid var(--ak-ink);outline-offset:2px}
.ak-pesan{color:var(--ak-ink)!important;font-weight:600}
.ak-sakelar b{display:block;font-size:12.5px}.ak-sakelar small{display:block;margin-top:2px;font-size:11.5px;color:var(--ak-muted)}
.ak-sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.ak-kendali button:focus-visible,.ak-lajur-nama:focus-visible,.ak-aksi button:focus-visible,.ak-jalan:focus-visible,.ak-tutup:focus-visible{outline:2px solid var(--ak-ink);outline-offset:2px}

@media (max-width:720px){
  .ak-siaran{--kiri:118px;--kanan:0px}
  .ak-lajur-ket,.ak-lajur-nama small,.ak-siaran-sumbu em:nth-of-type(even){display:none}
  .ak-gelembung{display:none}
  .ak-kartu-detail,.ak-kartu-detail.ak-kiri{position:fixed;left:0!important;right:0;top:auto!important;bottom:0;width:auto;transform:none;border-radius:16px 16px 0 0;max-height:72vh;overflow:auto}
  .ak-gelembung{min-width:120px;font-size:10.5px}
  .ak-tip{display:none}
  .ak-sehat{justify-content:flex-start}
}
@keyframes ak-alir{to{stroke-dashoffset:-22}}
@keyframes ak-cahaya{0%,100%{opacity:.18}50%{opacity:.5}}
@keyframes ak-denyut{0%,100%{transform:scale(1);opacity:.2}50%{transform:scale(1.18);opacity:.07}}
@keyframes ak-muncul{from{opacity:0;translate:0 4px}to{opacity:1;translate:0 0}}
@keyframes ak-getar{0%,100%{transform:translateX(0)}25%{transform:translateX(-3px)}75%{transform:translateX(3px)}}
@media (prefers-reduced-motion:no-preference){
  .ak-root:not(.ak-diam-gerak) .ak-kabel-on,.ak-root:not(.ak-diam-gerak) .ak-k-aktif{animation:ak-alir 1s linear infinite}
  .ak-root:not(.ak-diam-gerak) .ak-k-tunggu{animation:ak-alir 3s linear infinite}
  .ak-root:not(.ak-diam-gerak) .ak-kabel-denyut{animation:ak-cahaya 1.6s ease-in-out infinite}
  .ak-root:not(.ak-diam-gerak) .ak-denyut{animation:ak-denyut 1.8s ease-in-out infinite}
  .ak-root:not(.ak-diam-gerak) .ak-hadir{animation:ak-denyut 1.4s ease-in-out infinite}
  .ak-root:not(.ak-diam-gerak) .ak-gagal{animation:ak-getar .5s ease-in-out 2}
  .ak-tip,.ak-kartu-detail,.ak-gelembung,.ak-log li{animation:ak-muncul .22s cubic-bezier(.2,.8,.2,1)}
}
`
