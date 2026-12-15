"""sync_youtube.py — sinkronkan status ASLI video dari YouTube ke catatan tim (tiap 30 menit lewat timer).

Untuk setiap produksi yang sudah diunggah (~/kantor-output/<slug>/youtube.json): baca status, jadwal, dan statistik
dari YouTube Data API, perbarui youtube.json, tulis tabel status di catatan Yoga (`yoga/catatan/status-youtube.md`),
dan catat perubahan (mis. private → public) ke jurnal tim agar Yoga/Raka/Tari menjawab sesuai kenyataan.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import konfigurasi as konf  # noqa: E402

sys.path.insert(0, str(konf.KODE_CHAT))
import kantor_chat as kc  # noqa: E402

import publish  # noqa: E402

OUT = konf.OUTPUT
STATUS_MD = konf.TIM / "yoga/catatan/status-youtube.md"
LABEL = {"public": "PUBLIK", "private": "private", "unlisted": "unlisted"}


def wib(ts: str | None) -> str:
    if not ts:
        return "-"
    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(konf.ZONA)
    return t.strftime("%d %b %H.%M WIB")


def main() -> int:
    files = sorted(OUT.glob("*/youtube.json"), key=lambda f: f.stat().st_mtime)

    def _lokal(f) -> bool:  # channel lokal: video tersimpan di folder, tidak ada di YouTube
        try:
            return bool(json.loads(f.read_text()).get("lokal"))
        except Exception:
            return True
    files = [f for f in files if not _lokal(f)]
    if not files:
        print("Belum ada video yang diunggah ke YouTube.")
        return 0
    data = {json.loads(f.read_text())["id"]: f for f in files}
    per_kanal: dict[str | None, list[str]] = {}  # video dibaca dengan token channel pemiliknya
    for vid, f in data.items():
        per_kanal.setdefault(json.loads(f.read_text()).get("kanal"), []).append(vid)
    items = []
    for kanal, vids in per_kanal.items():
        try:
            s = publish.session(kanal)
        except Exception as e:
            print(f"Lewati channel {kanal}: {e}")
            continue
        for i in range(0, len(vids), 50):
            items += s.get("https://www.googleapis.com/youtube/v3/videos",
                           params={"part": "status,statistics,snippet", "id": ",".join(vids[i:i + 50])}).json().get("items", [])
            try:  # videos.list = 1 unit (masuk hitungan kuota harian bersama unggahan)
                import pemakaian
                pemakaian.catat("youtube", aksi="list", kanal=kanal, unit=1)
            except Exception:
                pass
    resp = {"items": items}
    rows = []
    for it in resp.get("items", []):
        f = data[it["id"]]
        old = json.loads(f.read_text())
        st, stats = it["status"], it.get("statistics", {})
        # publishAt dikosongkan YouTube setelah tayang → simpan jadwal lama & waktu terbit asli (dipakai pembersih video lama)
        new = dict(old, status=st.get("privacyStatus"), publish_at=st.get("publishAt") or old.get("publish_at"),
                   published_at=it["snippet"].get("publishedAt") or old.get("published_at"),
                   views=int(stats.get("viewCount", 0)), likes=int(stats.get("likeCount", 0)),
                   comments=int(stats.get("commentCount", 0)), judul=it["snippet"]["title"],
                   diperbarui=dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
        if old.get("status") != new["status"]:
            kc.jurnal("Yoga", f"Status YouTube '{new['judul']}' berubah: {old.get('status')} → {new['status']} ({new['url']})")
        f.write_text(json.dumps(new, ensure_ascii=False, indent=1))
        rows.append(f"| {f.parent.name} | {new['judul']} | **{LABEL.get(new['status'], new['status'])}** | "
                    f"{wib(new['publish_at'])} | {new['views']} | {new['likes']} | {new['comments']} | {new['url']} |")
    missing = [f.parent.name for vid, f in data.items() if vid not in {i["id"] for i in resp.get("items", [])}]
    STATUS_MD.write_text(
        "# Status Video di YouTube (otomatis, data asli dari YouTube)\n\n"
        f"Diperbarui: {dt.datetime.now():%Y-%m-%d %H:%M} WIB · sinkron tiap 30 menit. **Selalu pakai tabel ini** bila "
        "ditanya status video (lebih baru dari catatan lain).\n\n"
        "| Produksi | Judul | Status | Jadwal tayang | Views | Like | Komentar | Link |\n|---|---|---|---|---|---|---|---|\n"
        + "\n".join(rows) + ("\n\nTidak ditemukan di YouTube (dihapus?): " + ", ".join(missing) if missing else "") + "\n",
        encoding="utf-8")
    print("\n".join(rows))
    lanjutkan_tertunda()
    thumbnail_ulang()
    try:  # hemat disk: video yang sudah tayang > 7 hari dihapus dari VPS (panel memutar dari YouTube)
        import bersih
        bersih.bersihkan()
    except Exception as e:
        print(f"pembersihan gagal: {e}")
    try:  # Instagram: perpanjang token (≥ 7 hari) + suka/komentar posting 14 hari terakhir
        import instagram
        instagram.sinkron()
    except Exception as e:
        print(f"sinkron Instagram gagal: {e}")
    try:  # Facebook: periksa token Halaman + suka/komentar posting 14 hari terakhir
        import facebook
        facebook.sinkron()
    except Exception as e:
        print(f"sinkron Facebook gagal: {e}")
    return 0


def thumbnail_ulang() -> None:
    """Thumbnail khusus yang ditolak YouTube (mis. 403: channel belum terverifikasi) dicoba lagi — sekali per hari per
    video, hanya video ≤ 7 hari & belum dihapus berkasnya. Begitu Bos memverifikasi channel, thumbnail terpasang sendiri.
    (thumbnails.set = 50 unit kuota)"""
    hari = dt.date.today().isoformat()
    batas = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    for f in sorted(OUT.glob("*/youtube.json")):
        try:
            y = json.loads(f.read_text())
        except Exception:
            continue
        img = f.parent / "thumbnail.jpg"
        if not str(y.get("thumbnail", "")).startswith("gagal") or y.get("thumbnail_coba") == hari or not img.is_file() \
                or str(y.get("published_at") or f.parent.name)[:10] < batas:
            continue
        if publish.sisa_kuota() < 50 + publish.CADANGAN:
            return
        hasil = publish.pasang_thumbnail(y["id"], img, y.get("kanal"))
        y = json.loads(f.read_text())
        y.update(thumbnail=hasil, thumbnail_coba=hari)
        f.write_text(json.dumps(y, ensure_ascii=False, indent=1))
        try:
            import pemakaian
            pemakaian.catat("youtube", aksi="thumbnail", kanal=y.get("kanal"), unit=50)
        except Exception:
            pass
        if hasil == "ok":
            kc.jurnal("Yoga", f"Thumbnail '{y.get('judul')}' akhirnya terpasang ({y.get('url')})")


def lanjutkan_tertunda() -> None:
    """Unggahan yang ditunda karena kuota → unggah lagi begitu sisa kuota cukup (biasanya setelah reset ±14.00 WIB)."""
    import sistem
    for f in sorted(OUT.glob("*/unggah-tertunda.json")):
        if (f.parent / "youtube.json").is_file():
            f.unlink(missing_ok=True)
            continue
        try:  # teater: Short babak 2 sengaja diunggah mulai tanggal tertentu
            setelah = json.loads(f.read_text(encoding="utf-8")).get("setelah")
        except Exception:
            setelah = None
        if setelah and dt.date.today().isoformat() < setelah:
            continue
        if publish.sisa_kuota() < publish.UNIT_UNGGAH + publish.CADANGAN:
            print(f"unggahan tertunda {f.parent.name}: kuota belum cukup ({publish.sisa_kuota()} unit)")
            return
        f.unlink(missing_ok=True)  # putuskan.py menulis ulang penanda bila masih gagal
        print(f"melanjutkan unggahan tertunda: {f.parent.name}")
        sistem.jalankan_latar(sistem.python("putuskan.py") + ["--unggah-latar", f.parent.name], konf.KODE, OUT / f.parent.name / "unggah-web.log")
        return  # satu per putaran sinkron; sisa kuota dihitung ulang di putaran berikutnya


if __name__ == "__main__":
    sys.exit(main())
