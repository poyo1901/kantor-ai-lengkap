"""kantor_cli.py — perintah operasional kantor untuk Raka (manajer). Hanya perintah di bawah ini yang tersedia;
Raka TIDAK punya akses terminal bebas (aman dari instruksi berbahaya yang mungkin terselip di halaman web).

  kantor status                    status produksi hari ini, kunci, timer berikutnya
  kantor log [n]                   n baris terakhir log produksi hari ini (default 25)
  kantor lanjutkan                 lanjutkan produksi hari ini yang terhenti, dari tahap terakhir
  kantor produksi                  mulai produksi kartun hari ini (bila belum ada)
  kantor revisi <slug> <alasan>    revisi video atas permintaan Bos
  kantor jadwal                    susun jadwal 7 hari berikutnya
  kantor unggah <slug>             unggah ke YouTube — HANYA bila Bos sudah menyetujui (keputusan ✅ tercatat)
  kantor daftar                    daftar produksi terbaru beserta statusnya
  kantor sinkron                   sinkronkan status & statistik video dari YouTube sekarang

  Channel (Profil Channel — dibaca seluruh tim, kalender, dan produksi):
  kantor kanal                     daftar channel + status, jadwal, urutan
  kantor kanal lihat <channel>     profil lengkap satu channel (nama/@handle/sebagian nama)
  kantor kanal atur <channel> <bidang>=<nilai> [...]
                                   ubah profil, mis. jadwal.jam_tayang=06:00 jadwal.hari="sen,rab,jum"
                                   status=aktif|draf|jeda · jenis=baru|turunan · induk=<channel> · bahasa=id|en
                                   target.negara= target.zona= target.penonton= · konten.niche= konten.brief= …
                                   suara.mesin=gemini|elevenlabs|edge suara.voice= · jadwal.urutan=1..99
                                   jadwal.persetujuan=terpisah|ikut_induk   ('kantor kanal bidang' = daftar lengkap)
  kantor kanal riset-jam <channel> minta Tari meriset jam tayang terbaik untuk target channel itu

  Versi bahasa lain (channel turunan, mis. versi Inggris channel utama):
  kantor turunan <slug-induk> <channel>
                                   buat versi turunan dari video induk (naskah adaptasi → suara → render → QC →
                                   paket + tombol ✅). Otomatis tiap hari setelah video induk selesai; perintah ini
                                   untuk mengulang/mencoba manual, mis. kantor turunan 2026-10-19-velcro-biji-berduri happy

  Channel lain (slot jam produksi, mis. channel kedua jam 11.00 — otomatis tiap jam lewat timer kantor-slot):
  kantor slot <channel> [YYYY-MM-DD]
                                   jalankan / LANJUTKAN produksi channel itu (+ versi bahasa lainnya) dari tahap terakhir
  kantor rencana <channel> [mulai] [sampai]
                                   susun jadwal topik channel itu, mis. kantor rencana konon 2026-10-21 2026-10-29

  Kendali produksi (sama dengan panel Produksi → Hari ini):
  kantor hentikan <channel>        hentikan produksi channel itu sekarang (bisa dilanjutkan dari tahap terakhir)
  kantor ulang <channel> <slug> <naskah|suara|animasi|qc>
                                   buat ulang dari tahap itu (hanya sebelum video diputuskan/diunggah)

  Instagram Reels (posting otomatis di jam tayang channel; diatur di Profil Channel → Instagram):
  kantor instagram                 status akun & antrean posting
  kantor instagram kirim <slug>    kirim (ulang) video yang SUDAH ✅ Bos ke Instagram (±5 menit)
  kantor instagram lewati <slug>   jangan posting video ini ke Instagram
  kantor facebook [kirim|lewati] <slug>   sama, untuk Halaman Facebook (Short → Reels, video panjang → video Halaman)

  Tim:
  kantor tugas <staf> <instruksi>  beri tugas ke karyawan (dimas/sekar/bayu/nadia/laras/yoga/tari); hasilnya
                                   otomatis kembali ke Raka untuk ditindaklanjuti & dilaporkan ke Bos
  kantor rapat <topik> [--peserta dimas,tari,...]
                                   rapat tim; tiap peserta memberi masukan, Raka menyimpulkan & menindaklanjuti
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import konfigurasi as konf  # noqa: E402
import sistem  # noqa: E402

HOME = konf.DATA
PIPE = Path(__file__).resolve().parent
PY = konf.PYTHON
OUT = konf.OUTPUT
LOCK = OUT / ".produksi.lock"
SLUG_RE = re.compile(r"^[a-z0-9-]{1,80}$")


def today_log() -> Path:
    return OUT / f"harian-{dt.date.today().isoformat()}.log"


def running(pattern: str) -> list[str]:
    return [f"{pid} {a}" for pid, a in sistem.cari_proses(pattern)]


def locked() -> bool:
    return sistem.kunci_dipegang(LOCK) is not None


def spawn(args: list[str], logname: str) -> None:
    sistem.jalankan_latar(args, PIPE, OUT / logname)


def tail(f: Path, n: int) -> str:
    if not f.is_file():
        return "(belum ada log)"
    return "\n".join(f.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])


def status() -> None:
    sys.path.insert(0, str(PIPE))
    import harian
    slug = harian.slug_hari_ini()
    print(f"Tanggal: {dt.date.today().isoformat()} · produksi hari ini: {slug or 'belum dimulai / belum ada topik'}")
    if slug:
        print("Selesai (paket publikasi ada):", "YA" if harian.selesai(slug) else "BELUM")
        print("Langkah berikut bila dilanjutkan:", " ".join(harian.langkah_berikut(slug)))
        k = OUT / slug / "keputusan.json"
        print("Keputusan Bos:", json.loads(k.read_text()).get("keputusan") if k.is_file() else "belum")
        y = OUT / slug / "youtube.json"
        print("YouTube:", json.loads(y.read_text()).get("url") if y.is_file() else "belum diunggah")
    print("Proses produksi berjalan:", "YA" if locked() else "tidak")
    h = running("harian.py")
    print("Pengatur harian aktif (menunggu/ulang otomatis):", "YA" if h else "tidak")
    timer = sorted((t for t in sistem.daftar_timer(["kantor-harian.timer", "kantor-slot.timer", "kantor-rencana.timer",
                                                     "kantor-sync-youtube.timer"]) if t["berikut"]), key=lambda t: t["berikut"])
    print("Timer berikutnya:\n" + "\n".join(f"  {dt.datetime.fromtimestamp(t['berikut'] / 1000):%a %d %b %H.%M} · {t['unit']}" for t in timer[:3]))
    print("\nLog terakhir:\n" + tail(today_log(), 8))


def lanjutkan() -> None:
    if running("harian.py"):
        print("Pengatur harian SUDAH aktif dan akan melanjutkan otomatis (lihat 'kantor log'). Tidak perlu dijalankan lagi.")
        return
    if locked():
        print("Produksi sedang berjalan — tunggu sampai selesai.")
        return
    spawn([PY, "-u", str(PIPE / "harian.py")], "harian-cli.log")
    print("OK — produksi hari ini dilanjutkan dari tahap terakhir (pantau dengan 'kantor status').")


def produksi() -> None:
    lanjutkan()


def revisi(slug: str, alasan: str) -> None:
    if not SLUG_RE.match(slug) or not (OUT / slug).is_dir():
        sys.exit(f"Produksi '{slug}' tidak ditemukan (lihat 'kantor daftar').")
    if locked():
        sys.exit("Produksi lain sedang berjalan — coba lagi nanti.")
    spawn([PY, "-u", str(PIPE / "produksi.py"), "--revisi", slug, alasan[:800]], f"revisi-{slug}.log")
    print(f"OK — revisi '{slug}' dimulai: {alasan[:120]}")


def jadwal() -> None:
    if locked():
        sys.exit("Produksi sedang berjalan — jadwal disusun setelahnya.")
    spawn([PY, "-u", str(PIPE / "rencana.py")], "rencana-cli.log")
    print("OK — tim mulai menyusun jadwal 7 hari berikutnya; hasilnya dikirim ke Bos di Discord.")


def unggah(slug: str) -> None:
    if not SLUG_RE.match(slug):
        sys.exit("Nama produksi tidak valid.")
    k = OUT / slug / "keputusan.json"
    if not k.is_file() or json.loads(k.read_text()).get("keputusan") != "setuju":
        sys.exit("DITOLAK: belum ada persetujuan ✅ dari Bos untuk video ini. Minta Bos menekan ✅ di #yoga｜publisher.")
    if (OUT / slug / "youtube.json").is_file():
        sys.exit("Video ini sudah diunggah: " + json.loads((OUT / slug / "youtube.json").read_text()).get("url", ""))
    r = subprocess.run([PY, str(PIPE / "publish.py"), slug], cwd=PIPE, capture_output=True, text=True, timeout=1500)
    print(r.stdout[-800:] or r.stderr[-800:])


def instagram_cli(rest: list[str]) -> None:
    import instagram
    if not rest:
        st = instagram.status()
        if not st["didukung"]:
            print(st["alasan"])
        print("Akun: " + (", ".join(f"@{a.get('username')} (token {a.get('sisa_hari')} hari{', PERLU DIHUBUNGKAN ULANG' if a['perlu_ulang'] else ''})"
                                     for a in st["akun"]) or "belum ada akun terhubung"))
        for f in sorted(OUT.glob("20*-*/instagram.json"))[-10:]:
            s = json.loads(f.read_text(encoding="utf-8"))
            print(f"- {f.parent.name}: {s.get('status')} · jadwal {s.get('jadwal', '-')[:16]} · {s.get('permalink') or s.get('galat') or ''}")
        return
    if len(rest) < 2 or rest[0] not in ("kirim", "lewati") or not SLUG_RE.match(rest[1]):
        sys.exit("Pakai: kantor instagram [kirim|lewati] <slug>")
    try:
        if rest[0] == "kirim":
            instagram.kirim_ulang(rest[1])
            print(f"OK — {rest[1]} masuk antrean Instagram, diposting dalam ±5 menit.")
        else:
            instagram.lewati(rest[1])
            print(f"OK — {rest[1]} tidak akan diposting ke Instagram.")
    except ValueError as e:
        sys.exit(f"DITOLAK: {e}")


def facebook_cli(rest: list[str]) -> None:
    import facebook
    if not rest:
        st = facebook.status()
        if not st["didukung"]:
            print(st["alasan"])
        print("Halaman: " + (", ".join(f"{a.get('nama')}{' (PERLU DIHUBUNGKAN ULANG)' if a['perlu_ulang'] else ''}"
                                       for a in st["akun"]) or "belum ada Halaman terhubung"))
        for f in sorted(OUT.glob("20*-*/facebook.json"))[-10:]:
            s = json.loads(f.read_text(encoding="utf-8"))
            print(f"- {f.parent.name}: {s.get('status')} · jadwal {s.get('jadwal', '-')[:16]} · {s.get('permalink') or s.get('galat') or ''}")
        return
    if len(rest) < 2 or rest[0] not in ("kirim", "lewati") or not SLUG_RE.match(rest[1]):
        sys.exit("Pakai: kantor facebook [kirim|lewati] <slug>")
    try:
        if rest[0] == "kirim":
            facebook.kirim_ulang(rest[1])
            print(f"OK — {rest[1]} masuk antrean Facebook, diposting dalam ±5 menit.")
        else:
            facebook.lewati(rest[1])
            print(f"OK — {rest[1]} tidak akan diposting ke Facebook.")
    except ValueError as e:
        sys.exit(f"DITOLAK: {e}")


def daftar() -> None:
    dirs = sorted([d for d in OUT.glob("20*-*") if (d / "run.json").is_file()], key=lambda d: d.stat().st_mtime)[-8:]
    for d in dirs:
        meta = json.loads((d / "run.json").read_text())
        st = ("terunggah" if (d / "youtube.json").is_file() else
              "disetujui" if (d / "keputusan.json").is_file() and json.loads((d / "keputusan.json").read_text()).get("keputusan") == "setuju" else
              "ditolak" if (d / "keputusan.json").is_file() else
              "menunggu ✅ Bos" if (d / "publikasi.json").is_file() else "dalam produksi/terhenti")
        print(f"- {d.name} · {meta.get('label')} · {meta.get('topik', '')[:50]} · {st}")


def _kedalaman() -> int:
    return int(os.environ.get("KANTOR_KEDALAMAN", "0"))


def _tim(args: list[str], logname: str) -> None:
    """Jalankan tugas/rapat di latar (hasil dilaporkan otomatis). Dibatasi agar tidak berantai tanpa henti."""
    if _kedalaman() >= 2:
        sys.exit("DITOLAK: tugas ini sudah hasil tindak lanjut berantai. Laporkan ke Bos dulu, jangan buat tugas baru.")
    if len(running("tim.py")) >= 3:
        sys.exit("Sudah ada 3 tugas/rapat berjalan — tunggu salah satunya selesai (pantau di #aktivitas).")
    env = dict(os.environ, KANTOR_KEDALAMAN=str(_kedalaman()))
    sistem.jalankan_latar([PY, "-u", str(PIPE / "tim.py"), *args], PIPE, OUT / logname, env=env)


def _kanal_mod():
    sys.path.insert(0, str(PIPE))
    import kanal
    return kanal


def _cari_kanal(k, teks: str) -> str:
    kid = k.cari(teks)
    if not kid:
        sys.exit(f"Channel '{teks}' tidak ditemukan / ambigu. Pilihan: " + ", ".join(f"{p['nama']} ({p['handle']})" for p in k.daftar()))
    return kid


def kanal_cmd(rest: list[str]) -> None:
    k = _kanal_mod()
    sub = rest[0] if rest else "daftar"
    if sub == "daftar":
        for p in k.daftar():
            j = p["jadwal"]
            hari = "tiap hari" if len(j["hari"]) == 7 else ",".join(j["hari"]) or "-"
            print(f"- {p['nama']} ({p['handle']}) · {p['status'].upper()} · urutan {j['urutan']} · produksi {hari} · "
                  f"tayang {j['jam_tayang']} WIB · {p['jenis']}{' dari ' + k.baca(p['induk'])['nama'] if p['induk'] else ''} · "
                  f"bahasa {p['bahasa']} · target {p['target']['negara']}")
    elif sub == "bidang":
        print("Bidang yang bisa diatur:")
        for b in k.BIDANG:
            print(f"  {b}")
    elif sub == "lihat" and len(rest) >= 2:
        p = k.baca(_cari_kanal(k, " ".join(rest[1:])))
        print(json.dumps(p, ensure_ascii=False, indent=1))
    elif sub == "atur" and len(rest) >= 3:
        kid = _cari_kanal(k, rest[1])
        ubah = {}
        for a in rest[2:]:
            if "=" not in a:
                sys.exit(f"Format salah '{a}' — pakai bidang=nilai")
            b, _, v = a.partition("=")
            ubah[b.strip()] = v.strip()
        try:
            p, cat = k.ubah(kid, ubah, oleh="Raka")
        except ValueError as e:
            sys.exit(f"Gagal: {e}")
        print(f"OK — {p['nama']}: " + ("; ".join(cat) if cat else "tidak ada yang berubah"))
    elif sub == "riset-jam" and len(rest) >= 2:
        kid = _cari_kanal(k, " ".join(rest[1:]))
        p = k.baca(kid)
        _tim(["tugas", "tari", f"Riset jam tayang YouTube Shorts terbaik untuk channel {p['nama']} (target {p['target']['negara']}, "
              f"zona {p['target']['zona']}, penonton {p['target']['penonton']}, bahasa {p['bahasa']}).",
              "--kanal", kid, "--jenis", "riset-jam", "--dari", os.environ.get("KANTOR_DARI", "Raka")], "tim.log")
        print(f"OK — Tari mulai meriset jam tayang {p['nama']}. Hasilnya masuk ke profil channel & dilaporkan ke Bos.")
    else:
        sys.exit("Pemakaian: kantor kanal [daftar|lihat <channel>|atur <channel> bidang=nilai …|riset-jam <channel>|bidang]")


def main(argv: list[str]) -> None:
    if not argv or argv[0] in ("-h", "--help", "bantuan"):
        print(__doc__)
        return
    cmd, rest = argv[0], argv[1:]
    if cmd == "status":
        status()
    elif cmd == "log":
        print(tail(today_log(), int(rest[0]) if rest and rest[0].isdigit() else 25))
    elif cmd == "lanjutkan":
        lanjutkan()
    elif cmd == "produksi":
        produksi()
    elif cmd == "revisi" and len(rest) >= 2:
        revisi(rest[0], " ".join(rest[1:]))
    elif cmd == "jadwal":
        jadwal()
    elif cmd == "unggah" and rest:
        unggah(rest[0])
    elif cmd == "daftar":
        daftar()
    elif cmd == "sinkron":
        r = subprocess.run([PY, str(PIPE / "sync_youtube.py")], cwd=PIPE, capture_output=True, text=True, timeout=180)
        print((r.stdout or r.stderr)[-1500:])
    elif cmd == "instagram":
        instagram_cli(rest)
    elif cmd == "facebook":
        facebook_cli(rest)
    elif cmd == "kanal":
        kanal_cmd(rest)
    elif cmd == "slot" and rest:
        tgl = rest[1] if len(rest) > 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rest[1]) else None
        if locked():
            print("Produksi lain sedang berjalan — slot akan menunggu sampai selesai lalu otomatis mulai.")
        spawn([PY, "-u", str(PIPE / "slot.py"), "--kanal", rest[0], *(["--tanggal", tgl] if tgl else [])], "slot-cli.log")
        print(f"OK — produksi {rest[0]} {tgl or 'hari ini'} dijalankan/dilanjutkan dari tahap terakhir. Pantau di #aktivitas.")
    elif cmd == "rencana" and rest:
        tgl = [a for a in rest[1:] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", a)]
        spawn([PY, "-u", str(PIPE / "rencana.py"), *tgl[:1], "--kanal", rest[0], *(["--sampai", tgl[1]] if len(tgl) > 1 else [])], "rencana-cli.log")
        print(f"OK — tim menyusun jadwal {rest[0]}; rangkumannya dikirim ke Bos di Discord.")
    elif cmd in ("hentikan", "ulang") and rest:
        k = _kanal_mod()
        sys.path.insert(0, str(PIPE))
        import kendali
        prof = k.baca(_cari_kanal(k, rest[0]))
        try:
            if cmd == "hentikan":
                print(kendali.hentikan(prof, k._utama()))
            elif len(rest) >= 3:
                print(kendali.ulang(prof, k._utama(), rest[1], rest[2]))
            else:
                sys.exit("Pemakaian: kantor ulang <channel> <slug> <naskah|suara|animasi|qc>")
        except ValueError as e:
            sys.exit(f"Gagal: {e}")
    elif cmd == "turunan" and len(rest) >= 2:
        if not SLUG_RE.match(rest[0]) or not (OUT / rest[0] / "video.mp4").is_file():
            sys.exit(f"Video induk '{rest[0]}' tidak ditemukan / belum dirender (lihat 'kantor daftar').")
        if locked():
            sys.exit("Produksi lain sedang berjalan — coba lagi setelah selesai (pantau 'kantor status').")
        spawn([PY, "-u", str(PIPE / "turunan.py"), rest[0], " ".join(rest[1:])], f"turunan-{rest[0]}.log")
        print(f"OK — produksi versi turunan dari {rest[0]} untuk '{' '.join(rest[1:])}' dimulai. Pantau di #aktivitas; "
              "paket + tombol ✅ dikirim ke Bos saat selesai.")
    elif cmd == "tugas" and len(rest) >= 2:
        staf = rest[0].lower().lstrip("@")
        if staf not in ("dimas", "sekar", "bayu", "nadia", "laras", "yoga", "tari"):
            sys.exit("Staf tidak dikenal: dimas, sekar, bayu, nadia, laras, yoga, tari")
        _tim(["tugas", staf, " ".join(rest[1:])[:2000], "--dari", os.environ.get("KANTOR_DARI", "Raka")], "tim.log")
        print(f"OK — tugas dikirim ke {staf.title()}. Hasilnya otomatis kembali ke Raka lalu dilaporkan ke Bos.")
    elif cmd == "rapat" and rest:
        peserta = "dimas,sekar,yoga,tari"
        if "--peserta" in rest:
            i = rest.index("--peserta")
            peserta = rest[i + 1] if i + 1 < len(rest) else peserta
            rest = rest[:i] + rest[i + 2:]
        _tim(["rapat", " ".join(rest)[:300], "--peserta", peserta, "--dari", os.environ.get("KANTOR_DARI", "Raka")], "tim.log")
        print(f"OK — rapat dimulai dengan {peserta}. Jalannya rapat tampil di #aktivitas; kesimpulan dilaporkan ke Bos.")
    else:
        sys.exit("Perintah tidak dikenal. Jalankan 'kantor bantuan'.")


if __name__ == "__main__":
    main(sys.argv[1:])
