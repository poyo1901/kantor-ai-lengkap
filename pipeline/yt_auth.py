"""yt_auth.py — CADANGAN lewat terminal: hubungkan channel YouTube (OAuth, aplikasi Desktop).
Cara utama sekarang: panel web → Konektor → Hubungkan channel.

Dijalankan Bos di terminal VPS lewat terowongan SSH (port 8765) agar browser laptop bisa menyelesaikan login:
  1) di laptop:  ssh -L 8765:127.0.0.1:8765 <server>
  2) di VPS:     ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/yt_auth.py
  3) buka link yang muncul di browser laptop → pilih akun/channel → Allow.
Token disimpan di ~/.kantor-youtube/kanal/<channel_id>/token.json (hanya untuk VPS ini).
"""
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import AuthorizedSession

from publish import DIR, SCOPES, simpan_kanal


def main() -> None:
    secret = DIR / "client_secret.json"
    if not secret.is_file():
        raise SystemExit(f"File {secret} belum ada — minta Claude memindahkan client_secret dari folder rahasia.")
    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    creds = flow.run_local_server(
        host="127.0.0.1", port=8765, open_browser=False, access_type="offline", prompt="consent",
        authorization_prompt_message="\nBuka link ini di browser laptop (terowongan SSH port 8765 harus aktif):\n\n{url}\n",
        success_message="Berhasil! Kantor AI sudah terhubung ke channel YouTube. Tab ini boleh ditutup.")
    ch = AuthorizedSession(creds).get("https://www.googleapis.com/youtube/v3/channels",
                                      params={"part": "snippet,statistics", "mine": "true"}).json()
    items = ch.get("items") or []
    if items:
        s = items[0]
        simpan_kanal(creds.to_json(), s)
        print(f"\n✅ Terhubung ke channel: {s['snippet']['title']} (id {s['id']}) · "
              f"{s['statistics'].get('subscriberCount', '?')} subscriber")
    else:
        print("\n⚠️ Akun ini belum punya channel YouTube. Buat channel dulu lalu jalankan ulang.")


if __name__ == "__main__":
    main()
