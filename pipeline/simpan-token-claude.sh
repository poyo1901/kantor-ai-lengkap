#!/usr/bin/env bash
# simpan-token-claude.sh — simpan token dari `claude setup-token` dengan aman lalu nyalakan ulang layanan kantor.
# Token diketik/tempel TERSEMBUNYI (tidak tampil di layar, tidak masuk riwayat shell), disimpan di
# ~/.kantor-claude/oauth-token (izin 600). Semua karyawan otomatis memakainya (konfigurasi.py → CLAUDE_CODE_OAUTH_TOKEN).
#
#   ssh -t <server-anda> "claude setup-token; bash ~/kantor-pipeline/simpan-token-claude.sh"
set -euo pipefail
D="$HOME/.kantor-claude"
mkdir -p "$D" && chmod 700 "$D"
echo
read -rsp "Tempel token Claude yang baru muncul di atas (tidak akan tampil), lalu tekan Enter: " T; echo
T="$(printf '%s' "$T" | tr -d '[:space:]')"
if [[ ${#T} -lt 20 ]]; then echo "Token kosong/terlalu pendek — tidak ada yang diubah."; exit 1; fi
umask 077
printf '%s' "$T" > "$D/oauth-token"
chmod 600 "$D/oauth-token"
echo "✓ Token tersimpan di $D/oauth-token"

echo "Menguji token (satu pertanyaan singkat ke Claude)…"
if CLAUDE_CODE_OAUTH_TOKEN="$T" "$HOME/.local/bin/claude" -p "Balas tepat satu kata: SIAP" 2>/dev/null | grep -qi "siap"; then
  echo "✓ Token bekerja"
else
  echo "! Token tersimpan, tetapi uji gagal — kabari asisten (jangan kirim tokennya)."
fi
unset T

if sudo -n systemctl restart kantor-chat discord-bot kantor-api 2>/dev/null; then
  echo "✓ Chat karyawan, bot Discord & panel dinyalakan ulang dengan token baru"
else
  echo "! Gagal menyalakan ulang layanan — tekan 'Mulai ulang' di Saklar Utama panel."
fi
echo "Selesai. Kabari asisten agar produksi hari ini dilanjutkan."
