#!/usr/bin/env bash
set -euo pipefail

# Official SuraScript Linux Installer & Desktop Integration
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "[SuraScript Linux Setup] Proje dizini: ${ROOT_DIR}"

if command -v apt-get >/dev/null 2>&1; then
  echo "[INFO] Debian/Ubuntu sistem paketleri gerekirse: sudo apt-get install -y python3-tk libgl1-mesa-glx libsdl2-2.0-0 libportaudio2"
elif command -v dnf >/dev/null 2>&1; then
  echo "[INFO] Fedora sistem paketleri gerekirse: sudo dnf install -y python3-tkinter mesa-libGL SDL2"
elif command -v pacman >/dev/null 2>&1; then
  echo "[INFO] Arch sistem paketleri gerekirse: sudo pacman -S --needed tk mesa sdl2"
fi

python3 -m pip install --upgrade pip
python3 -m pip install -r "${ROOT_DIR}/requirements.txt"
python3 "${ROOT_DIR}/surascript/main.py" linux-desktop
python3 "${ROOT_DIR}/surascript/main.py" linux-check

echo "[OK] SuraScript Linux kurulumu ve masaüstü kısayolu tamamlandı!"
