# 09 — Video: Animasi dari Kode

> **Setelah bab ini kamu bisa:**
> - membuat video vertikal 1080×1920 pertamamu: latar bergerak, judul, subtitle, dan suara;
> - menonton hasilnya di komputer.
>
> **Kenapa penting:** Ini momen pertama kamu melihat video buatan komputermu sendiri.
>
> **Untuk AI yang memandu:** pembuatan video pertama mengunduh browser khusus (±100 MB). Beri tahu pemakai bahwa
> menunggu beberapa menit itu normal.

## Kenapa Remotion?

**Remotion** membuat video dengan cara yang tidak biasa: setiap gambar (*frame*) video adalah **halaman web** yang
"difoto" oleh browser tanpa layar, lalu semua fotonya disusun menjadi video MP4. Keuntungannya:

- tidak butuh kartu grafis (GPU) yang mahal;
- tampilannya **selalu sama** setiap hari, cocok untuk ciri khas channel;
- mengubah warna, huruf, atau tata letak cukup di kode, dan berlaku untuk semua video berikutnya.

## Langkah

### 1. Buat folder proyek video

::: jalur windows
```powershell
mkdir video\src
```
:::

::: jalur mac
```mac
mkdir -p video/src
```
:::

::: jalur vps
```bash
mkdir -p video/src
```
:::

### 2. Buat file pengaturan proyek

`package.json` berisi daftar bahan (paket) proyek video, `tsconfig.json` pengaturan bahasanya:

::: jalur windows
```powershell
notepad video\package.json
```
:::

::: jalur mac
```mac
nano video/package.json
```
:::

::: jalur vps
```bash
nano video/package.json
```
:::

<!-- sisip: video/package.json -->
```buat video/package.json
{
  "name": "kantor-mini-video",
  "private": true,
  "scripts": {
    "studio": "remotion studio src/index.ts",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "@remotion/cli": "4.0.529",
    "@remotion/google-fonts": "4.0.529",
    "react": "19.1.0",
    "react-dom": "19.1.0",
    "remotion": "4.0.529"
  },
  "devDependencies": {
    "@types/react": "19.1.8",
    "typescript": "5.8.3"
  }
}
```
<!-- /sisip -->

::: jalur windows
```powershell
notepad video\tsconfig.json
```
:::

::: jalur mac
```mac
nano video/tsconfig.json
```
:::

::: jalur vps
```bash
nano video/tsconfig.json
```
:::

<!-- sisip: video/tsconfig.json -->
```buat video/tsconfig.json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "jsx": "react-jsx",
    "strict": true,
    "skipLibCheck": true,
    "noEmit": true,
    "lib": ["DOM", "ES2020"]
  },
  "include": ["src"]
}
```
<!-- /sisip -->

### 3. Pasang bahan pembuat video

Proyek video memakai **Remotion**, yang dipasang lewat **npm** (alat pemasang paket milik Node.js).
Butuh 2–5 menit.

::: jalur windows
```powershell
cd video
npm install --no-audit --no-fund --loglevel=error
cd ..
```
:::

::: jalur mac
```mac
cd video && npm install --no-audit --no-fund --loglevel=error && cd ..
```
:::

::: jalur vps
```bash
cd video && npm install --no-audit --no-fund --loglevel=error && cd ..
```
:::

```hasil
added 210 packages in 1m
```

Peringatan berwarna kuning (`npm warn …`) boleh diabaikan. Yang penting tidak ada `npm error`.

### 4. Buat tampilan videonya

Bagian terpenting adalah `Short.tsx`, yang mengatur tampilan video. Kamu tidak perlu memahami kodenya
untuk melanjutkan: cukup salin.

::: jalur windows
```powershell
notepad video\src\Short.tsx
```
:::

::: jalur mac
```mac
nano video/src/Short.tsx
```
:::

::: jalur vps
```bash
nano video/src/Short.tsx
```
:::

<!-- sisip: video/src/Short.tsx -->
```buat video/src/Short.tsx
import React from 'react'
import { AbsoluteFill, Audio, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion'
import { loadFont } from '@remotion/google-fonts/Poppins'

const { fontFamily } = loadFont('normal', { weights: ['600', '800'], subsets: ['latin'] })

export type Kata = { kata: string; mulai: number; selesai: number } // waktu dalam milidetik
export type ShortProps = { judul: string; kata: Kata[]; warna: string[]; aksen: string; durasiMs: number }

/** Kelompokkan kata menjadi potongan subtitle pendek: ≤ 3 kata, dan selalu berhenti di jeda bicara (> 0,2 detik =
 *  akhir kalimat atau koma — Edge TTS tidak menyertakan tanda baca di data per kata, jadi jeda yang dipakai). */
function potong(kata: Kata[]): Kata[][] {
  const hasil: Kata[][] = []
  let kini: Kata[] = []
  kata.forEach((k, i) => {
    kini.push(k)
    const jeda = i + 1 < kata.length ? kata[i + 1].mulai - k.selesai : Infinity
    if (kini.length >= 3 || jeda > 200) { hasil.push(kini); kini = [] }
  })
  if (kini.length) hasil.push(kini)
  return hasil
}

/** Latar: gradasi warna channel + lingkaran lembut yang bergerak pelan. */
const Latar: React.FC<{ warna: string[]; aksen: string }> = ({ warna, aksen }) => {
  const f = useCurrentFrame()
  const lingkaran = [0, 1, 2].map(i => ({
    x: 540 + Math.sin(f / 90 + i * 2) * 320, y: 500 + i * 520 + Math.cos(f / 110 + i) * 120, r: 260 + i * 60,
  }))
  return (
    <AbsoluteFill style={{ background: `linear-gradient(160deg, ${warna[0]} 0%, ${warna[1] ?? warna[0]} 100%)` }}>
      {lingkaran.map((c, i) => (
        <div key={i} style={{
          position: 'absolute', left: c.x - c.r, top: c.y - c.r, width: c.r * 2, height: c.r * 2, borderRadius: '50%',
          background: aksen, opacity: 0.07, filter: 'blur(8px)',
        }} />
      ))}
    </AbsoluteFill>
  )
}

export const Short: React.FC<ShortProps> = ({ judul, kata, warna, aksen, durasiMs }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const ms = (frame / fps) * 1000
  const potongan = potong(kata)
  const aktif = potongan.find(p => ms >= p[0].mulai && ms <= p[p.length - 1].selesai + 250)
  const muncul = spring({ frame, fps, config: { damping: 18 } })

  return (
    <AbsoluteFill style={{ fontFamily, color: 'white' }}>
      <Latar warna={warna} aksen={aksen} />

      {/* Judul di atas (zona aman Shorts: hindari 250 px teratas & 400 px terbawah) */}
      <div style={{
        position: 'absolute', top: 260, left: 80, right: 80, padding: '28px 36px', borderRadius: 32,
        background: 'rgba(255,255,255,0.10)', border: '2px solid rgba(255,255,255,0.18)',
        fontSize: 54, fontWeight: 800, lineHeight: 1.2, textAlign: 'center',
        opacity: muncul, transform: `translateY(${(1 - muncul) * -40}px)`,
      }}>{judul}</div>

      {/* Subtitle per kata: kata yang sedang diucapkan diberi warna aksen */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', padding: '0 70px' }}>
        {aktif && (
          <div style={{ fontSize: 96, fontWeight: 800, lineHeight: 1.15, textAlign: 'center', textShadow: '0 6px 24px rgba(0,0,0,0.45)' }}>
            {aktif.map((k, i) => {
              const sedang = ms >= k.mulai && ms <= k.selesai + 120
              const s = sedang ? interpolate(ms - k.mulai, [0, 120], [1.12, 1], { extrapolateRight: 'clamp' }) : 1
              return (
                <span key={i} style={{ color: sedang ? aksen : 'white', display: 'inline-block', margin: '0 12px', transform: `scale(${s})` }}>
                  {k.kata}
                </span>
              )
            })}
          </div>
        )}
      </AbsoluteFill>

      {/* Bilah progres di bawah */}
      <div style={{ position: 'absolute', left: 80, right: 80, bottom: 430, height: 12, borderRadius: 6, background: 'rgba(255,255,255,0.18)' }}>
        <div style={{ width: `${Math.min(100, (ms / durasiMs) * 100)}%`, height: '100%', borderRadius: 6, background: aksen }} />
      </div>

      <Audio src={staticFile('narasi.mp3')} />
    </AbsoluteFill>
  )
}
```
<!-- /sisip -->

`Root.tsx` mendaftarkan tampilan itu sebagai video 1080×1920, dan `index.ts` adalah pintu masuknya:

::: jalur windows
```powershell
notepad video\src\Root.tsx
```
:::

::: jalur mac
```mac
nano video/src/Root.tsx
```
:::

::: jalur vps
```bash
nano video/src/Root.tsx
```
:::

<!-- sisip: video/src/Root.tsx -->
```buat video/src/Root.tsx
import React from 'react'
import { Composition } from 'remotion'
import { Short, type ShortProps } from './Short'

const FPS = 30

// Contoh isi untuk pratinjau di Remotion Studio (npm run studio). Saat produksi, isinya dari props.json.
const contoh: ShortProps = {
  judul: 'Contoh judul video',
  kata: [{ kata: 'Halo', mulai: 0, selesai: 400 }, { kata: 'dunia', mulai: 450, selesai: 900 }],
  warna: ['#0F172A', '#1E3A8A'],
  aksen: '#FBBF24',
  durasiMs: 2000,
}

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Short"
    component={Short}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={60}
    defaultProps={contoh}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props.durasiMs / 1000) * FPS) })}
  />
)
```
<!-- /sisip -->

::: jalur windows
```powershell
notepad video\src\index.ts
```
:::

::: jalur mac
```mac
nano video/src/index.ts
```
:::

::: jalur vps
```bash
nano video/src/index.ts
```
:::

<!-- sisip: video/src/index.ts -->
```buat video/src/index.ts
import { registerRoot } from 'remotion'
import { RemotionRoot } from './Root'

registerRoot(RemotionRoot)
```
<!-- /sisip -->

### 5. Buat program produksi

Uji video memakai fungsi pembuat video di `produksi.py`, program "manajer" kantor yang cara kerjanya dibahas
lengkap di bab 10. Buat sekarang:

::: jalur windows
```powershell
notepad produksi.py
```
:::

::: jalur mac
```mac
nano produksi.py
```
:::

::: jalur vps
```bash
nano produksi.py
```
:::

<!-- sisip: produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short dari awal sampai terunggah.

    python produksi.py            topik dari topik.txt (atau dipilih AI), lalu naskah → suara → video → unggah
    python produksi.py --tanpa-unggah

Hasil tiap hari di hasil/<tanggal>/: naskah.json, narasi.mp3, kata.json, video.mp4, youtube.json
"""
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

from suara import buat_suara

DIR = Path(__file__).resolve().parent
CONFIG = json.loads((DIR / "config.json").read_text(encoding="utf-8"))
CLAUDE = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
NPX = shutil.which("npx") or "npx"   # di Windows ini npx.cmd — harus jalur lengkap agar bisa dipanggil
# log tetap terbaca walau dicatat ke file oleh Task Scheduler (Windows memakai pengodean lama untuk file)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def log(teks: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {teks}", flush=True)


def ambil_topik() -> str | None:
    """Baris teratas topik.txt yang belum [selesai]. None = biarkan AI memilih."""
    f = DIR / "topik.txt"
    if not f.exists():
        return None
    for baris in f.read_text(encoding="utf-8").splitlines():
        if baris.strip() and not baris.startswith(("#", "[selesai")):
            return baris.strip()
    return None


def tandai_selesai(topik: str) -> None:
    f = DIR / "topik.txt"
    baris = f.read_text(encoding="utf-8").splitlines()
    baris = [f"[selesai {dt.date.today()}] {b}" if b.strip() == topik else b for b in baris]
    f.write_text("\n".join(baris) + "\n", encoding="utf-8")


def tulis_naskah(topik: str | None, folder: Path) -> dict:
    """Minta agen AI (Claude Code di folder penulis/) menulis naskah JSON."""
    sudah = [b for b in (DIR / "topik.txt").read_text(encoding="utf-8").splitlines() if b.startswith("[selesai")] \
        if (DIR / "topik.txt").exists() else []
    tugas = (f"Topik hari ini: {topik}." if topik else
             f"Pilih sendiri satu topik baru yang menarik sesuai niche. Jangan mengulang: {sudah[-20:]}.")
    prompt = (f"Tulis naskah YouTube Short untuk channel '{CONFIG['channel']}' (niche: {CONFIG['niche']}; "
              f"penonton: {CONFIG['penonton']}). {tugas} Ikuti skill naskah-shorts. Balas hanya JSON.")
    r = subprocess.run([CLAUDE, "-p", prompt, "--output-format", "json", "--model", CONFIG.get("model", "sonnet"),
                        "--allowedTools", "WebSearch,WebFetch,Skill"],
                       cwd=DIR / "penulis", capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=900)
    try:
        jawab = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"Claude tidak menjawab dengan benar: {(r.stderr or r.stdout)[-300:]}")
    teks = jawab.get("result") or ""
    if jawab.get("is_error") or "limit" in teks.lower()[:200]:
        raise RuntimeError(f"Claude gagal / kuota habis: {teks[:300]}")
    naskah = json.loads(teks[teks.find("{"): teks.rfind("}") + 1])  # ambil objek JSON dari jawaban
    if not (naskah.get("judul") and naskah.get("kalimat")):
        raise RuntimeError("naskah tidak lengkap (judul/kalimat kosong)")
    (folder / "naskah.json").write_text(json.dumps(naskah, ensure_ascii=False, indent=1), encoding="utf-8")
    return naskah


def render_video(folder: Path, naskah: dict, kata: list[dict]) -> Path:
    props = {"judul": naskah["judul"], "kata": kata, "warna": CONFIG["warna"], "aksen": CONFIG["aksen"],
             "durasiMs": kata[-1]["selesai"] + 800}
    (folder / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    video = folder / "video.mp4"
    subprocess.run([NPX, "remotion", "render", "src/index.ts", "Short", str(video), "--props", str(folder / "props.json"),
                    "--public-dir", str(folder), "--concurrency", "2", "--log", "error"],
                   cwd=DIR / "video", check=True, timeout=1800)
    return video


def main() -> int:
    folder = DIR / "hasil" / dt.date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    f_topik = folder / "topik.txt"  # topik hari ini disimpan → bila diulang, topiknya tetap sama
    topik = f_topik.read_text(encoding="utf-8").strip() if f_topik.exists() else ambil_topik()
    f_topik.write_text(topik or "", encoding="utf-8")
    topik = topik or None
    log(f"Topik: {topik or '(dipilih AI)'}")

    naskah = tulis_naskah(topik, folder) if not (folder / "naskah.json").exists() else \
        json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    log(f"Naskah: {naskah['judul']} ({sum(len(k.split()) for k in naskah['kalimat'])} kata)")

    kata = buat_suara(folder, CONFIG) if not (folder / "kata.json").exists() else \
        json.loads((folder / "kata.json").read_text(encoding="utf-8"))
    log(f"Suara: {len(kata)} kata, ±{kata[-1]['selesai'] / 1000:.0f} detik")

    if not (folder / "video.mp4").exists():
        render_video(folder, naskah, kata)
    log(f"Video: {folder / 'video.mp4'}")

    if topik:
        tandai_selesai(topik)
    if "--tanpa-unggah" in sys.argv:
        return 0
    if not (DIR / "yt-token.json").exists():
        log("Belum terhubung ke YouTube (jalankan auth_youtube.py) — video tidak diunggah.")
        return 0
    from unggah import unggah
    if not (folder / "youtube.json").exists():
        hasil = unggah(folder, naskah, CONFIG)
        log(f"Terunggah: {hasil['url']} (tayang {hasil['tayang']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 6. Buat video uji

Video dibuat dari hasil uji suara bab 08. Pembuatan pertama mengunduh **browser khusus pembuat video** (±100 MB), jadi
bisa butuh 5–15 menit. Biarkan sampai selesai.

::: jalur windows
```powershell
.venv\Scripts\python.exe uji.py video
```
:::

::: jalur mac
```mac
.venv/bin/python uji.py video
```
:::

::: jalur vps
```bash
.venv/bin/python uji.py video
```
:::

```hasil
Membuat video… (pertama kali: mengunduh browser khusus render ±100 MB, tunggu beberapa menit)
Video jadi: ...\kantor-mini\hasil\uji\video.mp4
```

### 7. 🙋 Tonton hasilnya

::: jalur windows
```powershell
Invoke-Item hasil\uji\video.mp4
```
:::

::: jalur mac
```mac
open hasil/uji/video.mp4
```
:::

::: jalur vps
Buka **terminal baru di laptop**, lalu unduh videonya (ganti `ubuntu@1.2.3.4` dengan milik kamu):

```powershell
scp -i "$HOME\.ssh\kantor_mini" ubuntu@1.2.3.4:kantor-mini/hasil/uji/video.mp4 "$HOME\Downloads\"
```

```mac
scp -i ~/.ssh/kantor_mini ubuntu@1.2.3.4:kantor-mini/hasil/uji/video.mp4 ~/Downloads/
```

Buka `video.mp4` dari folder **Downloads**.
:::

Kamu akan melihat video vertikal dengan judul di atas, subtitle besar di tengah yang menyala kata per kata mengikuti
suara, dan bilah progres di bawah.

::: jalur windows mac
### 8. Bonus: ubah tampilan sambil melihat langsung

Remotion punya **Studio**: halaman di browser untuk melihat video sambil mengubah kodenya. Coba:

```laptop
cd video
npx remotion studio src/index.ts
```

Browser terbuka dan menampilkan video. Ubah warna di `config.json` atau minta Claude mengubah tampilan di
`video/src/Short.tsx`, dan hasilnya langsung terlihat. Tekan **Ctrl + C** di terminal untuk menutup Studio, lalu
`cd ..` untuk kembali ke folder kantor.
:::

## Cek berhasil

Kamu berhasil bila muncul `Video jadi: …video.mp4`, dan videonya bisa diputar: ada suara, subtitle bergerak mengikuti
suara, dan bentuknya vertikal.

## Kalau gagal

- **Windows: `npx` tidak ditemukan / `FileNotFoundError`**: Node.js belum terpasang atau PowerShell belum dibuka ulang
  (bab 04).
- **`Cannot find module` atau `remotion: not found`**: bahan video belum dipasang. Ulangi langkah 3 bab ini (`npm install`
  di folder `video`).
- **VPS: `error while loading shared libraries: libnss3.so` / `libasound`**: pustaka browser belum terpasang. Ulangi bab
  04 langkah 8 jalur VPS.
- **Emoji di judul tampil sebagai kotak (VPS)**: font emoji belum terpasang. Jalankan
  `sudo apt-get install -y fonts-noto-color-emoji`, lalu buat ulang video.
- **Proses berhenti dengan `Killed` (VPS)**: memori habis. Pastikan swap aktif (bab 04 langkah 7).
- **Unduhan browser gagal / timeout**: koneksi tersendat. Jalankan ulang perintah uji video. Unduhan dilanjutkan.

**Berikutnya:** [10 — Satu perintah untuk semuanya](10-produksi.md)
