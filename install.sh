#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ $EUID -eq 0 ]]; then
    echo 'Запусти ./install.sh от обычного пользователя без sudo.' >&2
    exit 1
fi
if [[ ${1:-} == --deps ]]; then
    shift
    command -v pacman >/dev/null || { echo 'Автоустановка пакетов доступна для систем с pacman.' >&2; exit 1; }
    packages=(python python-cairo python-gobject gtk3 gtk-layer-shell qt6-shadertools curl quickshell waybar ffmpeg libnotify xdg-user-dirs xdg-utils noto-fonts ttf-dejavu)
    if ! command -v noctalia >/dev/null; then
        pacman -Si noctalia >/dev/null 2>&1 || { echo 'Сначала установи Noctalia 5 с поддержкой noctalia msg.' >&2; exit 1; }
        packages+=(noctalia)
    fi
    sudo pacman -S --needed "${packages[@]}"
fi
exec /usr/bin/python3 -I install.py "$@"
