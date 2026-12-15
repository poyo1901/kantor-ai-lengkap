# 17 — Agen Editor Video: Animasi untuk Setiap Adegan

> **Setelah bab ini kamu bisa:**
> - menambah **editor video** yang merancang setiap adegan: latar, tokoh, benda, gerakan;
> - membuat video animasi per adegan, bukan lagi hanya teks di atas latar.
>
> **Kenapa penting:** Video yang bergerak sesuai cerita jauh lebih menarik untuk ditonton sampai akhir.
>
> **Untuk AI yang memandu:** pastikan bab 15 sudah selesai (naskah sudah punya `adegan`). Template video baru ditulis
> dalam TypeScript. Pemakai tidak perlu memahaminya, cukup menyalin.

## Cara kerjanya

```
 naskah.json (adegan dari penulis)
      │
      ▼
 agen Editor video ──▶ visual.json: tiap adegan = latar, tokoh, benda, gerak, teks layar
      │
      ▼
 program ──▶ cocokkan waktu adegan dengan suara (kata.json) ──▶ template "Cerita" ──▶ video.mp4
```

Tata letak layar dibuat aman untuk tombol-tombol YouTube Shorts: bilah progres dan teks layar di atas, tokoh dan
benda di tengah, subtitle di bawah tokoh. Teks selalu diberi latar gelap transparan supaya terbaca di warna apa pun.

Agen tidak menggambar sendiri. Ia memilih dari **kotak peralatan** yang dikenal template: tokoh dan benda berupa emoji
besar, 7 jenis gerak tokoh (masuk, lompat, goyang, kaget, berpikir, jalan, diam), 7 jenis gerak benda (muncul, denyut,
putar, jatuh, melayang, meleleh, meledak), 8 posisi, dan warna latar. Program memeriksa setiap pilihan. Kalau ada yang
tidak dikenal, jawaban dikembalikan ke agen.

Contoh satu adegan: ilmuwan 👨‍🔬 dengan gerak **kaget**, cokelat 🍫 di kanan dengan gerak **meleleh**, latar biru
gelap, dan teks "Cokelat **meleleh** tanpa api".

## Langkah

### 1. Buat folder agen editor video

::: jalur windows
```powershell
cd $HOME\kantor-mini
```
:::

::: jalur mac
```mac
cd ~/kantor-mini
```
:::

::: jalur vps
```bash
cd ~/kantor-mini
```
:::

::: jalur windows
```powershell
mkdir tim\video\.claude\skills\rancang-adegan
```
:::

::: jalur mac
```mac
mkdir -p tim/video/.claude/skills/rancang-adegan
```
:::

::: jalur vps
```bash
mkdir -p tim/video/.claude/skills/rancang-adegan
```
:::

### 2. Buku aturan

::: jalur windows
```powershell
notepad tim\video\CLAUDE.md
```
:::

::: jalur mac vps
```laptop
nano tim/video/CLAUDE.md
```
:::

<!-- sisip: tim/video/CLAUDE.md -->
```buat tim/video/CLAUDE.md
# Agen Editor Video

Kamu agen editor video di sebuah kantor kecil yang membuat YouTube Shorts setiap hari. Tugasmu merancang **tampilan
setiap adegan**: latar, tokoh, benda, gerakan, dan warna. Program yang menggambar dan merender videonya dari
rancanganmu.

## Tugas
Ikuti skill `rancang-adegan`.

## Aturan
- Setiap adegan harus **menceritakan kalimatnya**. Penonton yang menonton tanpa suara pun bisa menebak ceritanya.
- Pakai hanya pilihan yang tersedia di skill (emoji, gerak, posisi). Program tidak mengenal pilihan lain.
- Hindari emoji yang bisa menyinggung, kekerasan berdarah, atau simbol agama dan politik.
- Balas **hanya** dengan JSON sesuai format di skill, tanpa teks lain.
```
<!-- /sisip -->

### 3. Keahlian merancang adegan

::: jalur windows
```powershell
notepad tim\video\.claude\skills\rancang-adegan\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/video/.claude/skills/rancang-adegan/SKILL.md
```
:::

<!-- sisip: tim/video/.claude/skills/rancang-adegan/SKILL.md -->
````buat tim/video/.claude/skills/rancang-adegan/SKILL.md
---
name: rancang-adegan
description: Merancang tampilan animasi setiap adegan video Shorts (latar, tokoh emoji, benda, gerak, warna, teks layar) dalam format JSON untuk template video Cerita. Gunakan setiap kali diminta merancang atau memperbaiki visual video.
---

# Rancang Adegan

Kamu menerima naskah dengan daftar adegan (`visual`, `teks`, `emosi`). Ubah setiap adegan menjadi rancangan yang bisa
digambar template **Cerita**: layar tegak 1080×1920, satu **tokoh** besar di tengah, 0–3 **benda** di sekitarnya,
teks layar di atas, dan subtitle di bawah.

## Pilihan yang tersedia
- **`tokoh.emoji`** dan **`benda[].emoji`**: satu emoji apa saja yang paling mewakili. Contoh tokoh: 👨‍🔬 👩‍🍳 🧑‍✈️ 👴 🧒 🐕.
  Contoh benda: 🍫 📡 🔥 🧪 ⚓ 📜 💡 🏭 🌋. Satu emoji per isian, jangan digabung.
- **`tokoh.gerak`**: `diam` · `masuk` (masuk dari samping) · `lompat` · `goyang` · `kaget` (membesar cepat lalu bergetar)
  · `berpikir` (miring pelan bolak-balik) · `jalan` (bergerak menyeberang layar).
- **`benda[].gerak`**: `muncul` · `denyut` · `putar` · `jatuh` · `melayang` · `meleleh` (memanjang ke bawah lalu memudar)
  · `meledak` (membesar cepat dan bergetar, lalu tetap terlihat).
- **`benda[].posisi`**: `kiri` · `kanan` · `atas` · `bawah` · `kiri-atas` · `kanan-atas` · `kiri-bawah` · `kanan-bawah`.
  Dua benda tidak boleh di posisi yang sama.
- **`latar`**: dua warna gradasi, kode hex. Sesuaikan suasana: hangat untuk rumah/dapur, gelap kebiruan untuk
  laboratorium/malam, cerah untuk luar ruangan, kemerahan untuk bahaya.
  Teks di layar berwarna putih: pakai warna latar **sedang sampai gelap** (hindari kuning muda, putih, atau pastel
  terang), dan aksen yang kontras dengan latar.
- **`suasana`**: `tenang` · `tegang` · `gembira` · `misteri`. Memengaruhi gerak latar.
- **`teks`**: teks layar dari naskah (paling banyak 6 kata). Boleh dipersingkat, jangan ditambah fakta.
- **`sorot`**: 1 kata dari `teks` yang diberi warna aksen.

## Prinsip
1. **Tokoh yang sama memakai emoji yang sama** di semua adegan, supaya penonton mengenalinya.
2. **Benda menjelaskan cerita.** Cokelat meleleh di saku → 🍫 dengan gerak `meleleh`. Bukan hiasan acak.
3. **Gerak mengikuti emosi**: kaget → `kaget`, penasaran → `berpikir`, senang → `lompat`.
4. **Warna latar berganti** mengikuti alur: adegan awal dan akhir boleh mirip, adegan masalah lebih gelap/tegang.
5. Adegan terakhir sebaiknya memperlihatkan **hasil atau kejutan** dengan gerak yang paling hidup.

## Format balasan (JSON saja)
```json
{
  "aksen": "#FBBF24",
  "adegan": [
    {
      "latar": ["#0F172A", "#1E3A8A"],
      "suasana": "misteri",
      "tokoh": {"emoji": "👨‍🔬", "gerak": "masuk"},
      "benda": [{"emoji": "📡", "posisi": "kanan-atas", "gerak": "denyut"}],
      "teks": "Cokelat meleleh tanpa api",
      "sorot": "meleleh"
    }
  ]
}
```
Jumlah elemen `adegan` **harus sama persis** dengan jumlah adegan di naskah, dengan urutan yang sama.
````
<!-- /sisip -->

### 4. Template video baru: `Cerita.tsx`

File ini berada di folder `video/src/`, sejajar dengan template `Short.tsx` dari kantor mini.

::: jalur windows
```powershell
notepad video\src\Cerita.tsx
```
:::

::: jalur mac vps
```laptop
nano video/src/Cerita.tsx
```
:::

<!-- sisip: video/src/Cerita.tsx -->
```buat video/src/Cerita.tsx
import React from 'react'
import { AbsoluteFill, Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion'
import { loadFont } from '@remotion/google-fonts/Poppins'
import { loadFont as loadEmoji } from '@remotion/google-fonts/NotoColorEmoji'

const { fontFamily } = loadFont('normal', { weights: ['600', '800'], subsets: ['latin'] })
// font emoji dimuat sendiri (bukan dari komputer), supaya emoji tampil sama di Windows, Mac, dan VPS
const EMOJI = loadEmoji().fontFamily

export type Kata = { kata: string; mulai: number; selesai: number }
export type Benda = { emoji: string; posisi: string; gerak: string }
export type Adegan = {
  mulai: number; selesai: number; latar: string[]; suasana?: string
  tokoh: { emoji: string; gerak: string }; benda?: Benda[]; teks?: string; sorot?: string
}
export type CeritaProps = { kata: Kata[]; adegan: Adegan[]; aksen: string; durasiMs: number }

// Tata letak layar 1080×1920 (zona aman Shorts: 250 px atas & 420 px bawah tertutup tombol YouTube):
//   bilah progres 262 · teks layar 300–480 · benda & tokoh 500–1290 · subtitle 1310–1490
// letak benda = titik tengah (piksel)
const LETAK: Record<string, [number, number]> = {
  kiri: [190, 900], kanan: [890, 900], atas: [540, 620], bawah: [540, 1180],
  'kiri-atas': [210, 640], 'kanan-atas': [870, 640], 'kiri-bawah': [210, 1160], 'kanan-bawah': [870, 1160],
}

/** Kelompokkan kata menjadi potongan subtitle pendek (≤ 3 kata, berhenti di jeda bicara). Sama seperti Bagian 1. */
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

/** Gerak tokoh: f = frame sejak adegan dimulai. Menghasilkan transform CSS. */
function gerakTokoh(gerak: string, f: number, fps: number): string {
  const masuk = spring({ frame: f, fps, config: { damping: 14 } })
  switch (gerak) {
    case 'masuk': return `translateX(${(1 - masuk) * -700}px)`
    case 'lompat': return `translateY(${-Math.abs(Math.sin(f / 7)) * 90}px)`
    case 'goyang': return `rotate(${Math.sin(f / 6) * 8}deg)`
    case 'kaget': {
      const besar = interpolate(f, [0, 6, 12], [0.7, 1.25, 1.05], { extrapolateRight: 'clamp' })
      return `scale(${besar}) translateX(${f < 30 ? Math.sin(f * 2.5) * 10 : 0}px)`
    }
    case 'berpikir': return `rotate(${Math.sin(f / 18) * 6}deg) translateY(${Math.sin(f / 18) * 10}px)`
    case 'jalan': return `translateX(${interpolate(f, [0, 150], [-320, 320], { extrapolateRight: 'clamp' })}px) translateY(${-Math.abs(Math.sin(f / 5)) * 24}px)`
    default: return `scale(${0.9 + masuk * 0.1})`
  }
}

/** Gerak benda: transform + opacity. */
function gerakBenda(gerak: string, f: number, fps: number, urut: number): { transform: string; opacity: number } {
  const t = Math.max(0, f - 6 - urut * 6)            // benda muncul bergiliran setelah tokoh
  const muncul = spring({ frame: t, fps, config: { damping: 12 } })
  switch (gerak) {
    case 'denyut': return { transform: `scale(${muncul * (1 + Math.sin(t / 5) * 0.08)})`, opacity: 1 }
    case 'putar': return { transform: `scale(${muncul}) rotate(${t * 4}deg)`, opacity: 1 }
    case 'jatuh': return { transform: `translateY(${(1 - muncul) * -900}px)`, opacity: 1 }
    case 'melayang': return { transform: `scale(${muncul}) translateY(${Math.sin(t / 12) * 26}px)`, opacity: 1 }
    case 'meleleh': return {
      transform: `scale(${muncul}, ${muncul * interpolate(t, [20, 90], [1, 1.7], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })})`,
      opacity: interpolate(t, [70, 120], [1, 0.35], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
    }
    case 'meledak': return {   // membesar cepat, bergetar, lalu tetap terlihat (benda tidak boleh hilang dari adegan)
      transform: `scale(${interpolate(t, [0, 8, 16], [0.2, 1.6, 1.15], { extrapolateRight: 'clamp' })}) rotate(${t < 24 ? Math.sin(t * 2) * 12 : 0}deg)`,
      opacity: 1,
    }
    default: return { transform: `scale(${muncul})`, opacity: 1 }
  }
}

/** Satu adegan: latar gradasi, tokoh, benda, dan teks layar. */
const Layar: React.FC<{ a: Adegan; aksen: string }> = ({ a, aksen }) => {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  const pudar = interpolate(f, [0, 8], [0, 1], { extrapolateRight: 'clamp' })
  const cepat = a.suasana === 'tegang' ? 30 : a.suasana === 'gembira' ? 45 : 90
  const judul = spring({ frame: f - 4, fps, config: { damping: 16 } })
  const kata = (a.teks ?? '').split(' ')
  return (
    <AbsoluteFill style={{ opacity: pudar }}>
      <AbsoluteFill style={{ background: `linear-gradient(165deg, ${a.latar[0]} 0%, ${a.latar[1]} 100%)` }} />
      {[0, 1, 2].map(i => (
        <div key={i} style={{
          position: 'absolute', borderRadius: '50%', background: aksen, opacity: a.suasana === 'misteri' ? 0.05 : 0.08,
          width: 420 + i * 140, height: 420 + i * 140, filter: 'blur(10px)',
          left: 330 - i * 70 + Math.sin(f / cepat + i * 2) * 260, top: 520 + i * 360 + Math.cos(f / cepat + i) * 120,
        }} />
      ))}
      {a.teks && (
        <div style={{
          position: 'absolute', top: 300, left: 70, right: 70, textAlign: 'center', fontSize: 70, fontWeight: 800,
          lineHeight: 1.12, color: 'white', textShadow: '0 4px 18px rgba(0,0,0,.55)',
          opacity: judul, transform: `translateY(${(1 - judul) * -50}px)`,
        }}>
          <span style={{ background: 'rgba(0,0,0,.38)', borderRadius: 24, padding: '6px 22px', boxDecorationBreak: 'clone',
            WebkitBoxDecorationBreak: 'clone', lineHeight: 1.3 }}>
          {kata.map((k, i) => (
            <span key={i} style={{ color: k.replace(/\W/g, '').toLowerCase() === (a.sorot ?? '').toLowerCase() ? aksen : 'white' }}>{k} </span>
          ))}
          </span>
        </div>
      )}
      {(a.benda ?? []).map((b, i) => {
        const [x, y] = LETAK[b.posisi] ?? LETAK.kanan
        const g = gerakBenda(b.gerak, f, fps, i)
        return (
          <div key={i} style={{ position: 'absolute', left: x - 100, top: y - 100, width: 200, height: 200, fontSize: 150,
            lineHeight: '200px', textAlign: 'center', fontFamily: EMOJI, transformOrigin: '50% 30%', ...g }}>{b.emoji}</div>
        )
      })}
      <div style={{ position: 'absolute', left: 315, top: 675, width: 450, height: 450, fontSize: 340, lineHeight: '450px',
        textAlign: 'center', fontFamily: EMOJI, transform: gerakTokoh(a.tokoh.gerak, f, fps),
        filter: 'drop-shadow(0 24px 30px rgba(0,0,0,.35))' }}>{a.tokoh.emoji}</div>
    </AbsoluteFill>
  )
}

export const Cerita: React.FC<CeritaProps> = ({ kata, adegan, aksen, durasiMs }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const ms = (frame / fps) * 1000
  const aktif = potong(kata).find(p => ms >= p[0].mulai && ms <= p[p.length - 1].selesai + 250)
  const keFrame = (t: number) => Math.round((t / 1000) * fps)
  return (
    <AbsoluteFill style={{ fontFamily, color: 'white', background: '#000' }}>
      {adegan.map((a, i) => (
        <Sequence key={i} from={keFrame(a.mulai)} durationInFrames={Math.max(1, keFrame(a.selesai) - keFrame(a.mulai))}>
          <Layar a={a} aksen={aksen} />
        </Sequence>
      ))}
      {/* subtitle per kata di bawah tokoh (paling banyak 2 baris) */}
      {aktif && (
        <div style={{ position: 'absolute', left: 60, right: 60, top: 1310, textAlign: 'center', fontSize: 74, fontWeight: 800,
          lineHeight: 1.15, textShadow: '0 6px 24px rgba(0,0,0,.6)' }}>
          <span style={{ background: 'rgba(0,0,0,.42)', borderRadius: 24, padding: '4px 10px', boxDecorationBreak: 'clone',
            WebkitBoxDecorationBreak: 'clone', lineHeight: 1.3 }}>
          {aktif.map((k, i) => {
            const sedang = ms >= k.mulai && ms <= k.selesai + 120
            return <span key={i} style={{ color: sedang ? aksen : 'white', display: 'inline-block', margin: '0 10px' }}>{k.kata}</span>
          })}
          </span>
        </div>
      )}
      <div style={{ position: 'absolute', left: 80, right: 80, top: 256, height: 12, borderRadius: 6, background: 'rgba(255,255,255,.18)' }}>
        <div style={{ width: `${Math.min(100, (ms / durasiMs) * 100)}%`, height: '100%', borderRadius: 6, background: aksen }} />
      </div>
      <Audio src={staticFile('narasi.mp3')} />
    </AbsoluteFill>
  )
}
```
<!-- /sisip -->

### 5. Daftarkan template di `Root.tsx`

::: jalur windows
```powershell
notepad video\src\Root.tsx
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm video/src/Root.tsx && nano video/src/Root.tsx
```
:::

<!-- sisip: video/src/Root.tsx -->
```buat video/src/Root.tsx
import React from 'react'
import { Composition } from 'remotion'
import { Short, type ShortProps } from './Short'
import { Cerita, type CeritaProps } from './Cerita'

const FPS = 30

// Contoh isi untuk pratinjau di Remotion Studio (npm run studio). Saat produksi, isinya dari props.json.
const contoh: ShortProps = {
  judul: 'Contoh judul video',
  kata: [{ kata: 'Halo', mulai: 0, selesai: 400 }, { kata: 'dunia', mulai: 450, selesai: 900 }],
  warna: ['#0F172A', '#1E3A8A'],
  aksen: '#FBBF24',
  durasiMs: 2000,
}

// Bagian 2 (bab 17): video animasi per adegan, dirancang agen editor video
const contohCerita: CeritaProps = {
  kata: [{ kata: 'Cokelat', mulai: 0, selesai: 500 }, { kata: 'meleleh', mulai: 550, selesai: 1100 }],
  adegan: [{
    mulai: 0, selesai: 3000, latar: ['#0F172A', '#1E3A8A'], suasana: 'misteri',
    tokoh: { emoji: '👨‍🔬', gerak: 'kaget' }, benda: [{ emoji: '🍫', posisi: 'kanan', gerak: 'meleleh' }],
    teks: 'Cokelat meleleh tanpa api', sorot: 'meleleh',
  }],
  aksen: '#FBBF24',
  durasiMs: 3000,
}

export const RemotionRoot: React.FC = () => (
  <>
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
    <Composition
      id="Cerita"
      component={Cerita}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={90}
      defaultProps={contohCerita}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props.durasiMs / 1000) * FPS) })}
    />
  </>
)
```
<!-- /sisip -->

### 6. Program agen editor video: `editor_video.py`

::: jalur windows
```powershell
notepad editor_video.py
```
:::

::: jalur mac vps
```laptop
nano editor_video.py
```
:::

<!-- sisip: editor_video.py -->
```buat editor_video.py
"""editor_video.py — agen Editor video: rancang tampilan tiap adegan (visual.json), lalu render video animasinya.

    python editor_video.py      uji: rancang + render dari hasil/uji-riset/ (butuh naskah.json; suara dibuat bila belum ada)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from agen import DIR, ambil_json, tanya
from pengaturan import CONFIG, HASIL, model

NPX = shutil.which("npx") or "npx"
GERAK_TOKOH = {"diam", "masuk", "lompat", "goyang", "kaget", "berpikir", "jalan"}
GERAK_BENDA = {"muncul", "denyut", "putar", "jatuh", "melayang", "meleleh", "meledak"}
POSISI = {"kiri", "kanan", "atas", "bawah", "kiri-atas", "kanan-atas", "kiri-bawah", "kanan-bawah"}


def cek_visual(v: dict, jumlah: int) -> str:
    """'' = baik; selain itu = yang salah (dikirim balik ke agen editor video)."""
    ad = v.get("adegan", [])
    if len(ad) != jumlah:
        return f"jumlah adegan {len(ad)}, seharusnya {jumlah}"
    for i, a in enumerate(ad, 1):
        if not (a.get("tokoh", {}).get("emoji") and len(a.get("latar", [])) == 2):
            return f"adegan {i}: tokoh.emoji atau latar (2 warna) belum ada"
        if a["tokoh"].get("gerak") not in GERAK_TOKOH:
            return f"adegan {i}: gerak tokoh '{a['tokoh'].get('gerak')}' tidak tersedia"
        posisi = [b.get("posisi") for b in a.get("benda", [])]
        if any(p not in POSISI for p in posisi) or len(set(posisi)) != len(posisi):
            return f"adegan {i}: posisi benda tidak tersedia atau ada yang sama"
        if any(b.get("gerak") not in GERAK_BENDA for b in a.get("benda", [])):
            return f"adegan {i}: ada gerak benda yang tidak tersedia"
    return ""


def rancang_video(folder: Path, catatan: str = "") -> dict:
    """Minta agen editor video merancang setiap adegan → folder/visual.json."""
    naskah = json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    prompt = ("Rancang tampilan setiap adegan untuk naskah ini. Ikuti skill rancang-adegan. Balas hanya JSON.\n\n"
              f"Warna khas channel (boleh dipakai sebagai aksen): {CONFIG.get('aksen', '#FBBF24')}\n\n"
              + json.dumps({"judul": naskah["judul"], "kalimat": naskah["kalimat"], "adegan": naskah["adegan"]},
                           ensure_ascii=False, indent=1))
    if catatan:
        lama = (folder / "visual.json").read_text(encoding="utf-8") if (folder / "visual.json").exists() else ""
        prompt += f"\n\nREVISI. Rancangan sebelumnya:\n{lama}\n\nYang harus diperbaiki: {catatan}"
    salah = ""
    for _ in range(2):
        teks = tanya("video", prompt + (f"\n\nJawabanmu sebelumnya salah: {salah}. Perbaiki." if salah else ""),
                     model("video"), alat="Skill", batas_detik=900)
        try:
            visual = ambil_json(teks)
            salah = cek_visual(visual, len(naskah["adegan"]))
        except ValueError:
            salah = "jawaban bukan JSON yang valid"
        if not salah:
            (folder / "visual.json").write_text(json.dumps(visual, ensure_ascii=False, indent=1), encoding="utf-8")
            return visual
    raise RuntimeError(f"rancangan dari agen editor video tetap salah: {salah}")


def waktu_adegan(naskah: dict, kata: list[dict]) -> list[tuple[int, int]]:
    """(mulai, selesai) dalam milidetik untuk tiap adegan, dari waktu kata pertama kalimatnya."""
    awal_kalimat, n = [], 0
    for k in naskah["kalimat"]:
        awal_kalimat.append(n)
        n += len(k.split())
    skala = len(kata) / max(n, 1)   # jumlah kata yang dibacakan bisa sedikit berbeda (angka, tanda hubung)
    mulai = [kata[min(len(kata) - 1, round(awal_kalimat[a["kalimat"][0] - 1] * skala))]["mulai"] for a in naskah["adegan"]]
    mulai[0] = 0
    akhir = kata[-1]["selesai"] + 800
    return [(m, mulai[i + 1] if i + 1 < len(mulai) else akhir) for i, m in enumerate(mulai)]


def render_cerita(folder: Path) -> Path:
    """Render video animasi (komposisi Cerita) dari naskah + visual + suara."""
    naskah = json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    visual = json.loads((folder / "visual.json").read_text(encoding="utf-8"))
    kata = json.loads((folder / "kata.json").read_text(encoding="utf-8"))
    adegan = [dict(v, mulai=m, selesai=s) for v, (m, s) in zip(visual["adegan"], waktu_adegan(naskah, kata))]
    props = {"kata": kata, "adegan": adegan, "aksen": visual.get("aksen") or CONFIG.get("aksen", "#FBBF24"),
             "durasiMs": adegan[-1]["selesai"]}
    (folder / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    video = folder / "video.mp4"
    subprocess.run([NPX, "remotion", "render", "src/index.ts", "Cerita", str(video), "--props", str(folder / "props.json"),
                    "--public-dir", str(folder), "--concurrency", "2", "--log", "error"],
                   cwd=DIR / "video", check=True, timeout=2400)
    return video


def main() -> int:
    folder = HASIL / "uji-riset"
    if not (folder / "naskah.json").exists():
        print("Belum ada hasil/uji-riset/naskah.json — jalankan dulu: python penulis.py")
        return 1
    if not (folder / "kata.json").exists():
        from suara import buat_suara
        print("Membuat suara dulu…")
        buat_suara(folder, CONFIG)
    print("Agen editor video merancang adegan… (biasanya 1–3 menit)")
    for i, a in enumerate(rancang_video(folder)["adegan"], 1):
        benda = " ".join(b["emoji"] for b in a.get("benda", []))
        print(f"  {i}. {a['tokoh']['emoji']} {a['tokoh']['gerak']:<9} {benda:<8} {a.get('teks', '')}")
    print("Merender video… (beberapa menit)")
    print(f"Video jadi: {render_cerita(folder)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

Bagian penting di `waktu_adegan()`: program mencari kapan kalimat pertama setiap adegan mulai diucapkan (dari
`kata.json`), sehingga gambar berganti **tepat** saat narasi pindah adegan.

### 7. Uji agen editor video

Memakai naskah uji dari bab 15. Bila suaranya belum ada, program membuatnya dulu.

::: jalur windows
```powershell
.venv\Scripts\python.exe editor_video.py
```
:::

::: jalur mac
```mac
.venv/bin/python editor_video.py
```
:::

::: jalur vps
```bash
.venv/bin/python editor_video.py
```
:::

```hasil
Agen editor video merancang adegan… (biasanya 1–3 menit)
  1. 👨‍🔬 masuk     🧪       Lem super kuat?
  2. 👨‍🔬 berpikir  📎 🧴    Lemnya terlalu lemah
  3. 👨‍🔬 goyang    📜       Disimpan bertahun-tahun
  ...
Merender video… (beberapa menit)
Video jadi: .../kantor-mini/hasil/uji-riset/video.mp4
```

### 8. 🙋 Tonton videonya

Buka `hasil/uji-riset/video.mp4`. Perhatikan:

- Gambar berganti mengikuti narasi.
- Tokoh yang sama memakai emoji yang sama dari awal sampai akhir.
- Benda menjelaskan cerita, bukan hiasan acak.

Mau melihat template tanpa merender? Jalankan Remotion Studio (bab 09, bagian bonus), lalu pilih komposisi **Cerita**.

### 9. Ganti `produksi.py`

::: jalur windows
```powershell
notepad produksi.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm produksi.py && nano produksi.py
```
:::

<!-- sisip: bab17/produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short oleh tim agen. (Bagian 2, bab 17)

    python produksi.py                 riset → naskah → suara (+ pelafalan) → rancangan adegan → video animasi → unggah
    python produksi.py --tanpa-unggah

Setiap tahap menyimpan hasilnya ke file di hasil/<tanggal>/. Bila terhenti, menjalankan ulang melanjutkan dari tahap
terakhir yang sudah jadi.
"""
import datetime as dt
import json
import sys
from pathlib import Path

from editor_video import rancang_video, render_cerita
from pengaturan import CONFIG, HASIL, TOKEN, TOPIK
from penulis import tulis_naskah
from riset import buat_paket, rencana
from suara import buat_suara

def log(teks: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {teks}", flush=True)


def baca(f: Path, bawaan=None):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else bawaan


def ambil_topik() -> str | None:
    """Baris teratas topik.txt yang belum bertanda [selesai …] / [ditolak …]."""
    if not TOPIK.exists():
        return None
    for baris in TOPIK.read_text(encoding="utf-8").splitlines():
        if baris.strip() and not baris.startswith(("#", "[")):
            return baris.strip()
    return None


def tandai(topik: str, status: str = "selesai") -> None:
    if not TOPIK.exists():
        return
    baris = TOPIK.read_text(encoding="utf-8").splitlines()
    baris = [f"[{status} {dt.date.today()}] {b}" if b.strip() == topik else b for b in baris]
    TOPIK.write_text("\n".join(baris) + "\n", encoding="utf-8")


def siapkan_riset(folder: Path) -> tuple[str, str]:
    """Topik + paket riset yang SIAP. Topik yang sumbernya kurang ditandai [ditolak] dan diganti (maks 3 kali)."""
    f_topik, f_riset = folder / "topik.txt", folder / "riset.md"
    topik = f_topik.read_text(encoding="utf-8").strip() if f_topik.exists() else ambil_topik()
    for coba in range(1, 4):
        if topik and f_riset.exists():
            return topik, f_riset.read_text(encoding="utf-8")
        if not topik:
            log("Topik habis — agen Riset menyusun rencana topik baru")
            rencana()
            topik = ambil_topik()
            if not topik:
                raise RuntimeError("agen Riset tidak menghasilkan topik baru")
        f_topik.write_text(topik, encoding="utf-8")
        log(f"Riset: {topik} (percobaan {coba})")
        if buat_paket(topik, folder):
            return topik, f_riset.read_text(encoding="utf-8")
        log("Riset: sumber belum cukup — topik ditolak, ganti topik berikutnya")
        f_riset.replace(folder / f"riset-ditolak-{coba}.md")
        tandai(topik, "ditolak")
        topik = ambil_topik()
    raise RuntimeError("3 topik berturut-turut ditolak agen Riset — lihat riset-ditolak-*.md")


def main() -> int:
    folder = HASIL / dt.date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    topik, riset = siapkan_riset(folder)
    log(f"Topik: {topik} (paket riset siap)")
    naskah = tulis_naskah(topik, riset, folder) if not (folder / "naskah.json").exists() else baca(folder / "naskah.json")
    log(f"Naskah: {naskah['judul']} ({sum(len(k.split()) for k in naskah['kalimat'])} kata, "
        f"nilai cerita {sum(naskah.get('nilai', {}).values())}/25)")
    kata = buat_suara(folder, CONFIG) if not (folder / "kata.json").exists() else baca(folder / "kata.json")
    log(f"Suara: {len(kata)} kata, ±{kata[-1]['selesai'] / 1000:.0f} detik")
    if not (folder / "visual.json").exists():
        log(f"Visual: {len(rancang_video(folder)['adegan'])} adegan dirancang agen editor video")
    if not (folder / "video.mp4").exists():
        render_cerita(folder)
    log(f"Video: {folder / 'video.mp4'}")
    tandai(topik, "selesai")
    if "--tanpa-unggah" in sys.argv:
        return 0
    if not TOKEN.exists():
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

### 10. Uji satu produksi

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py --tanpa-unggah
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py --tanpa-unggah
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py --tanpa-unggah
```
:::

```hasil
[05:05:12] Topik: Penisilin — jamur di cawan petri Alexander Fleming (1928) (paket riset siap)
[05:07:30] Naskah: Jamur nakal yang menyelamatkan jutaan nyawa (108 kata, nilai cerita 21/25)
[05:08:20] Suara: 108 kata, ±46 detik
[05:10:05] Visual: 7 adegan dirancang agen editor video
[05:14:40] Video: .../kantor-mini/hasil/2026-11-10/video.mp4
```

## Cek berhasil

- `editor_video.py` menghasilkan `visual.json` dan video animasi berukuran 1080×1920.
- Video menampilkan tokoh, benda, dan teks layar yang berganti mengikuti narasi.
- `produksi.py --tanpa-unggah` membuat video animasi, bukan lagi template teks.

## Kalau gagal

- **Emoji tampil sebagai kotak kosong**: template mengunduh font emoji (Noto Color Emoji) dari Google Fonts saat
  render. Pastikan komputer terhubung ke internet, lalu hapus `video.mp4` dan render ulang. Agen QC (bab 18) juga
  menolak video seperti ini.
- **`rancangan dari agen editor video tetap salah: gerak tokoh '…' tidak tersedia`**: agen memilih gerak di luar daftar
  dua kali. Jalankan ulang. Bila sering terjadi, pastikan `rancang-adegan/SKILL.md` tersalin utuh.
- **`Could not find composition with ID Cerita`**: `Root.tsx` belum diganti (langkah 5), atau file `Cerita.tsx` tidak
  berada di `video/src/`.
- **Render sangat lama atau `Timeout`**: animasi lebih berat dari template kantor mini. Di VPS 2 GB, tambah swap (bab 04)
  atau ubah `--concurrency` di `editor_video.py` dari `2` menjadi `1`.
- **Gambar berganti tidak pas dengan narasi**: biasanya karena angka atau tanda hubung dibaca sebagai beberapa kata.
  Selisih kecil wajar. Bila terlalu jauh, minta penulis menulis angka dengan huruf (aturan `gaya-bahasa-lisan`).

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Gambar | Emoji besar + 7 gerak tokoh + 7 gerak benda | Kartun 2D yang digambar dari kode: tokoh dengan wajah, ekspresi, gerak bibir, dan kamera |
| Cara agen bekerja | Mengisi rancangan JSON | Menulis kode animasi per episode, memeriksa sendiri gambar diamnya, lalu render |
| Gaya | 1 gaya | 25+ keahlian: 20 gaya ilustrasi (flat, cat air, kapur, pixel, dll.) + mesin film kedua dengan musik buatan kode |

## Selanjutnya

Bab 18: agen **Quality control** yang memeriksa fakta, cerita, dan tampilan sebelum video sampai ke kamu.
