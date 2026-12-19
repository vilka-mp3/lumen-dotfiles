"""Small reversible installer for one Linux user. No privileged actions here."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

src = Path(__file__).resolve().parent / "files"
home = Path.home()
app = home / ".local/share/lumen"
launcher = home / ".local/bin/lumen"
units = home / ".config/systemd/user"
config = home / ".config/hypr/hyprland.lua"
state = home / ".local/state/lumen-portable"
manifest = state / "installed.json"
cache = home / ".cache/lumen"
palettes = home / ".config/noctalia/palettes"
desktop = home / ".local/share/applications/lumen.desktop"
menu = home / ".local/share/kio/servicemenus/lumen-preview.desktop"
module = '\n-- Lumen dotfiles >>>\ndofile(os.getenv("HOME").."/.local/share/lumen/integration.lua")\n-- Lumen dotfiles <<<\n'
unit_files = sorted([*src.glob("*.service"), *src.glob("*.path")])
shader_tool = shutil.which("qsb") or "/usr/lib/qt6/bin/qsb"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def command(*args, required=True):
    result = sp.run(args, timeout=40, stdout=sp.PIPE, text=True, check=required)
    return result.stdout.strip()


def atomic(p, data, mode=0o644):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(data if isinstance(data, bytes) else data.encode())
        os.fchmod(f.fileno(), mode)
    Path(f.name).replace(p)


def check_deps():
    missing = [
        n
        for n in ("hyprctl", "noctalia", "systemctl", "ffmpeg", "xdg-open", shader_tool)
        if not shutil.which(n)
    ]
    if not (shutil.which("qs") or shutil.which("quickshell")):
        missing.append("quickshell")
    try:
        import cairo  # noqa: F401 — verify native bindings load
        import gi

        for n, v in [
            ("Gtk", "3.0"),
            ("GtkLayerShell", "0.1"),
            ("PangoCairo", "1.0"),
            ("GdkPixbuf", "2.0"),
        ]:
            gi.require_version(n, v)
    except (ImportError, ValueError) as err:
        missing.append(str(err))
    check(
        not missing, "Отсутствуют зависимости — " + ", ".join(missing) + ". См. ./install.sh --deps"
    )
    check(
        config.is_file() and not config.is_symlink(),
        "Нужен обычный файл ~/.config/hypr/hyprland.lua (Hyprland с Lua).",
    )
    print("✓ Python, GTK, Quickshell, Qt Shader Tools, Noctalia и Hyprland Lua")
    for prog in ["waybar", "mpvpaper"]:
        print("✓ " + prog if shutil.which(prog) else "○ " + prog + " пропущен")


def hashes(paths):
    return {str(p.relative_to(home)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def reload_hypr():
    command("hyprctl", "reload")
    errors = command("hyprctl", "configerrors")
    check(not errors, errors)


def remove(offline):
    check(manifest.is_file(), "Переносимая версия Lumen не установлена.")
    record = json.loads(manifest.read_text())
    old = config.read_bytes()
    check(
        module.encode() in old or b"lumen/integration.lua" not in old,
        "Изменён блок Lumen в hyprland.lua. Сначала убери его вручную.",
    )
    if not offline:
        command("systemctl", "--user", "stop", *record["units"], required=False)
        original = state / "original.json"
        if original.exists():
            data = json.loads(original.read_text())
            current = command("noctalia", "msg", "wallpaper-get", required=False)
            if data.get("wallpaper") and Path(data["wallpaper"]).is_file():
                command("noctalia", "msg", "wallpaper-set", data["wallpaper"], required=False)
            elif current.startswith(str(app) + "/"):
                safe = home / ".local/share/lumen-restored.png"
                if not safe.exists() and not safe.is_symlink() and Path(current).is_file():
                    shutil.copyfile(current, safe)
                    command("noctalia", "msg", "wallpaper-set", safe, required=False)
            if data.get("scheme"):
                command(
                    "noctalia",
                    "msg",
                    "color-scheme-set",
                    *data["scheme"].split(maxsplit=1),
                    required=False,
                )
    if module.encode() in old:
        atomic(config, old.replace(module.encode(), b"", 1), config.stat().st_mode & 0o777)
    for name, digest in record["files"].items():
        target = home / name
        check(not Path(name).is_absolute() and ".." not in Path(name).parts, "Ошибка манифеста")
        if not target.is_file() or target.is_symlink():
            continue
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            backup = state / "edits" / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)
        target.unlink()
    if not offline:
        for name in ["Lumen-A", "Lumen-B"]:
            p = palettes / (name + ".json")
            if (
                p.is_file()
                and not p.is_symlink()
                and json.loads(p.read_text()).get("base") == "Lumen"
            ):
                p.rename(state / p.name)
        command("systemctl", "--user", "daemon-reload", required=False)
        command("hyprctl", "reload", required=False)
    for p in [app / "prints", app]:
        try:
            p.rmdir()
        except OSError:
            pass
    backup = state.parent / ("lumen-backup-" + str(time.time_ns()))
    state.rename(backup)
    print("Откат выполнен. Резервная копия —", backup)


def install(args):
    check_deps()
    files = [*[(units / f.name, f.read_bytes(), 0o644) for f in unit_files]]
    files.append(
        (
            launcher,
            '#!/bin/sh\nexec /usr/bin/python3 -B "$HOME/.local/share/lumen/lumen.py" "$@"\n',
            0o755,
        )
    )
    exe = str(launcher).replace("%", "%%").replace('"', '\\"')
    icon = str(app / "lumen.svg")
    files.append(
        (
            desktop,
            f"""[Desktop Entry]
Type=Application
Name=Lumen
GenericName=Обои и эффекты
Icon={icon}
Terminal=false
Categories=Settings;DesktopSettings;
Exec="{exe}" studio
""",
            0o644,
        )
    )
    files.append(
        (
            menu,
            f"""[Desktop Entry]
Type=Service
MimeType=image/png;image/jpeg;image/webp;
Actions=lumenPreview;
X-KDE-RequiredNumberOfUrls=1
X-KDE-Protocols=file
[Desktop Action lumenPreview]
Name=Примерить в Lumen
Icon={icon}
Exec="{exe}" preview %f
""",
            0o755,
        )
    )
    conflicts = [
        p
        for p in [
            app,
            state,
            *(x[0] for x in files),
            palettes / "Lumen-A.json",
            palettes / "Lumen-B.json",
        ]
        if p.exists() or p.is_symlink()
    ]
    check(
        not conflicts, "Уже заняты пути, ничего не перезаписано — " + ", ".join(map(str, conflicts))
    )
    original = config.read_bytes()
    check(b"lumen/integration.lua" not in original, "Lumen уже подключён в hyprland.lua.")
    if not args.offline:
        check(os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"), "Запусти установку из Hyprland.")
        errors = command("hyprctl", "configerrors")
        check(not errors, errors)
        command("systemctl", "--user", "show", "--property=Version")
        command("noctalia", "msg", "wallpaper-get")
        command("noctalia", "msg", "color-scheme-get")
    with tempfile.TemporaryDirectory(prefix="lumen-stage-") as tmp:
        temp = Path(tmp)
        for f in src.iterdir():
            if f.is_file() and f not in unit_files:
                if f.suffix == ".py":
                    compile(f.read_bytes(), str(f), "exec")
                shutil.copyfile(f, temp / f.name)
        command(shader_tool, "--qt6", "-o", temp / "eclipse.frag.qsb", temp / "eclipse.frag")
        command(sys.executable, "-I", temp / "starter.py")
        files.extend(
            (app / f.relative_to(temp), f.read_bytes(), 0o644)
            for f in temp.rglob("*")
            if f.is_file()
        )
    if args.check:
        print("✓ Проверка завершена. Рабочий стол и настройки сохранены.")
        return
    state.mkdir(mode=0o700, parents=True)
    shutil.copy2(config, state / "hyprland.lua")
    bar = not args.no_bar and shutil.which("waybar")
    if bar:
        atomic(state / "bar", "enabled\n")
    installed = []
    try:
        for path, data, mode in files:
            atomic(path, data, mode)
            installed.append(path)
        atomic(
            manifest,
            json.dumps(dict(files=hashes(installed), units=[p.name for p in unit_files]), indent=2),
            0o600,
        )
        atomic(config, original + module.encode(), config.stat().st_mode & 0o777)
        if not args.offline:
            command("systemctl", "--user", "daemon-reload")
            reload_hypr()
            command(launcher, "login")
    except BaseException:
        if manifest.is_file():
            remove(args.offline)
        else:
            for p in installed:
                p.unlink(missing_ok=True)
            for p in [app / "prints", app]:
                try:
                    p.rmdir()
                except OSError:
                    pass
            state.rename(state.parent / ("lumen-backup-" + str(time.time_ns())))
        raise
    print(
        "✓ Lumen установлен. Win + Shift + I открывает студию. Для отката — ./install.sh --uninstall"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Lumen · Hyprland Lua / Noctalia 5. Подготовка пакетов — ./install.sh --deps"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Проверить систему и собрать шейдер во временном каталоге",
    )
    mode.add_argument("--uninstall", action="store_true", help="Вернуть исходное оформление")
    parser.add_argument("--no-bar", action="store_true", help="Не запускать отдельный Waybar")
    parser.add_argument(
        "--offline", action="store_true", help="Только файлы, без обращения к сеансу"
    )
    args = parser.parse_args()
    try:
        check(os.geteuid() != 0, "Установка выполняется без sudo.")
        if args.uninstall:
            remove(args.offline)
        else:
            install(args)
    except (OSError, ValueError, RuntimeError, sp.SubprocessError) as e:
        sys.exit(f"Lumen — {e}")
