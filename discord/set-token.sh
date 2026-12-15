#!/usr/bin/env bash
# Simpan token bot Discord di VPS (tidak tampil di layar, izin file 600).
set -euo pipefail
DIR="$HOME/.kantor-discord"
mkdir -p "$DIR" && chmod 700 "$DIR"
read -r -s -p "Tempel token bot Discord lalu tekan Enter: " TOKEN
echo
if [ ${#TOKEN} -lt 50 ]; then
  echo "Token terlalu pendek (${#TOKEN} karakter) — pastikan yang ditempel adalah token, bukan teks lain."
  exit 1
fi
umask 077
printf '%s' "$TOKEN" > "$DIR/token"
echo "Token tersimpan (${#TOKEN} karakter) di $DIR/token"
sudo systemctl restart discord-bot 2>/dev/null && echo "Bot dinyalakan ulang." || true
