"""putuskan.py — keputusan Bos atas paket video dari PANEL WEB (sama dengan tombol ✅/❌ di Discord).

  putuskan.py <slug> setuju           → catat ✅, Yoga mengunggah ke YouTube (jadwal tayang 17.00 WIB)
  putuskan.py <slug> tolak "<alasan>" → catat ❌, Raka meneruskan revisi ke tim (produksi.py --revisi)

Pencatatan memakai file yang sama dengan bot Discord (keputusan.json, yoga/catatan/persetujuan.md, jurnal), jadi
tombol Discord untuk video yang sama otomatis menolak keputusan ganda.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import konfigurasi as konf  # noqa: E402

sys.path.insert(0, str(konf.KODE_CHAT))
import kantor_chat as kc  # noqa: E402

import discord_out as dc  # noqa: E402

HOME = konf.DATA
OUT = konf.OUTPUT
PIPE = Path(__file__).resolve().parent
PY = konf.PYTHON
LEWAT = __import__("os").environ.get("KANTOR_LEWAT", "panel web")  # mis. "persetujuan otomatis (QC Laras lolos)"
LOG = konf.TIM / "yoga/catatan/persetujuan.md"


def catat(slug: str, ok: bool, alasan: str) -> None:
    when = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    (OUT / slug / "keputusan.json").write_text(json.dumps(
        {"keputusan": "setuju" if ok else "tolak", "alasan": alasan, "waktu": when, "lewat": LEWAT},
        ensure_ascii=False, indent=1))
    if not LOG.exists():
        LOG.write_text("# Persetujuan Bos\n\nDicatat otomatis dari tombol ✅/❌ (Discord & panel web).\n\n"
                       "| Waktu | Produksi | Keputusan | Alasan |\n|---|---|---|---|\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {when} | {slug} | {'✅ setuju' if ok else '❌ tolak'} ({'otomatis' if LEWAT.startswith('persetujuan otomatis') else 'web'}) "
                f"| {alasan.replace('|', '/') or '-'} |\n")
    kc.jurnal("Raka", f"Bos {'MENYETUJUI ✅' if ok else 'MENOLAK ❌'} video {slug} lewat {LEWAT}" + (f" — alasan: {alasan}" if alasan else ""))
    oleh = "Disetujui otomatis (QC Laras lolos)" if LEWAT.startswith("persetujuan otomatis") else \
        f"{'Disetujui' if ok else 'Ditolak'} Bos lewat {LEWAT}"
    dc.tutup_kartu(slug, f"{'✅' if ok else '❌'} {oleh} — {when}" + (f"\n> {alasan[:900]}" if alasan else ""),
                   0x22C55E if ok else 0xEF4444)


def latar(args: list[str], logname: str) -> None:
    import sistem
    sistem.jalankan_latar(args, PIPE, OUT / slug_global / logname)


def unggah(slug: str) -> None:
    """Dijalankan di latar: unggah + laporkan ke Discord & jurnal (sama dengan bot)."""
    import publish
    try:
        res = publish.publish_slug(slug, log=lambda *_: None)
    except publish.KuotaHabis as e:
        (OUT / slug / "unggah-tertunda.json").write_text(json.dumps({"sejak": dt.datetime.now().isoformat(timespec="seconds"),
                                                                     "alasan": str(e)}, ensure_ascii=False), encoding="utf-8")
        dc.say("yoga", f"Bos, unggahan **{slug}** ditunda otomatis: {e}. Tidak perlu tindakan apa pun 🙏")
        kc.jurnal("Yoga", f"Unggahan {slug} DITUNDA (kuota YouTube): {e}")
        return
    except Exception as e:
        dc.error(f"Unggah YouTube {slug} gagal: {e}")
        dc.say("yoga", f"Bos, unggahan **{slug}** gagal ({str(e)[:150]}). Videonya aman di VPS.")
        kc.jurnal("Yoga", f"GAGAL mengunggah {slug} ke YouTube: {str(e)[:200]}")
        return
    if res.get("lokal"):  # channel lokal: tersimpan di folder, tidak diunggah
        dc.say("yoga", f"✅ Video **{slug}** disimpan ke folder (tanpa YouTube): {res['berkas']}\n"
                       f"Teks judul, caption & hashtag ada di berkas .txt di sebelahnya. Silakan diunggah sendiri, Bos 🙏")
        kc.jurnal("Yoga", f"Video {slug} disetujui & disimpan ke folder (channel tanpa YouTube): {res['berkas']}")
        return
    if res.get("publish_at"):
        t = dt.datetime.fromisoformat(res["publish_at"].replace("Z", "+00:00")).astimezone(konf.ZONA)
        note = f"terjadwal **tayang otomatis {t:%d %b %H.%M} {konf.ZONA_LABEL}** ✅"
    elif res.get("status") == "public":
        note = "**sudah tayang publik** sekarang ✅"
    elif res.get("terkunci"):
        note = "⚠️ YouTube mengunci video ini sebagai private — perlu audit API."
    else:
        note = f"status {res.get('status')}"
    dc.say("yoga", f"✅ Terunggah ke YouTube: {res['url']}\nStatus: {note}")
    kc.jurnal("Yoga", f"Mengunggah {slug} ke YouTube: {res['url']} ({res.get('status')}; jadwal {res.get('publish_at') or '-'})")


slug_global = ""

if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--unggah-latar":
        unggah(sys.argv[2])
        sys.exit(0)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    slug, aksi = sys.argv[1], sys.argv[2]
    alasan = " ".join(sys.argv[3:]).strip()
    slug_global = slug
    d = OUT / slug
    if not (d / "publikasi.json").is_file():
        sys.exit("paket publikasi belum ada")
    if (d / "keputusan.json").is_file():
        sys.exit("video ini sudah diputuskan")
    if aksi == "setuju":
        catat(slug, True, "")
        dc.say("yoga", f"Siap, Bos! **{slug}** disetujui ✅ lewat {LEWAT} — aku unggah ke YouTube sekarang ⏳")
        if __import__("os").environ.get("KANTOR_TUNGGU"):
            # dipanggil dari layanan produksi (systemd oneshot): proses latar ikut dimatikan saat layanan selesai,
            # jadi unggah di proses ini sampai tuntas (2026-10-27..29: Benar Terjadi/Bumi Ajaib tidak terunggah).
            unggah(slug)
        else:
            latar([PY, "-u", str(PIPE / "putuskan.py"), "--unggah-latar", slug], "unggah-web.log")
        print("disetujui — unggah dimulai")
    elif aksi == "tolak":
        if not alasan:
            sys.exit("alasan wajib diisi")
        catat(slug, False, alasan)
        dc.say("raka", f"Siap, Bos. Masukannya kucatat: _{alasan[:500]}_\nAku teruskan ke tim untuk revisi dulu ya 🙏")
        latar([PY, "-u", str(PIPE / "produksi.py"), "--revisi", slug, alasan], f"revisi-{dt.datetime.now():%Y%m%d-%H%M%S}.log")
        print("ditolak — revisi dimulai")
    else:
        sys.exit("aksi harus setuju atau tolak")
