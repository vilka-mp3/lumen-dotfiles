"""Install into a throw-away HOME. Never call the session's actual control tools."""

import json
import os
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
stubs = """#!/usr/bin/env python3
from pathlib import Path
import os,sys
h=Path.home()
prog=Path(sys.argv[0]).name
cmd=sys.argv[1:]
if prog=="noctalia":
    assert cmd[0]=='msg'
    state={'wallpaper-get':'paper','wallpaper-set':'paper','color-scheme-get':'scheme','color-scheme-set':'scheme','theme-mode-get':'mode'}[cmd[1]]
    if cmd[1].endswith('get'):print((h/state).read_text())
    else:(h/state).write_text(' '.join(cmd[2:]))
elif prog=="hyprctl" and cmd[0]=='configerrors' and (h/'break').exists() and (h/'.local/bin/lumen').exists():
    print('simulated Hyprland configuration error')
elif prog=="systemctl":
    with (h/'services').open('a') as f:f.write(' '.join(cmd)+'\\n')
elif prog in ('qs','quickshell','notify-send','hyprctl','waybar'):pass
else:raise RuntimeError('Unexpected test command')
"""
with tempfile.TemporaryDirectory(prefix="lumen smoke ") as tmp:
    home = Path(tmp)
    env = dict(
        os.environ,
        HOME=tmp,
        PATH=tmp + "/bin:" + os.environ["PATH"],
        XDG_RUNTIME_DIR=tmp,
        XDG_CONFIG_HOME=tmp + "/.config",
        XDG_DATA_HOME=tmp + "/.local/share",
        XDG_STATE_HOME=tmp + "/.local/state",
        XDG_CACHE_HOME=tmp + "/.cache",
        HYPRLAND_INSTANCE_SIGNATURE="test",
        LUMEN_WORKSHOP=tmp + "/Workshop",
        LUMEN_WALLPAPERS=tmp + "/Pictures/Wallpapers",
        PYTHONDONTWRITEBYTECODE="1",
        DBUS_SESSION_BUS_ADDRESS="unix:path=" + tmp + "/unused",
        WAYLAND_DISPLAY="unused",
        DISPLAY="",
    )
    cfg = home / ".config/hypr/hyprland.lua"
    cfg.parent.mkdir(parents=True)
    original = b"-- preserved\n"
    cfg.write_bytes(original)
    cfg.chmod(0o640)
    (home / "bin").mkdir()
    for entry in ["hyprctl", "noctalia", "systemctl", "qs", "quickshell", "notify-send", "waybar"]:
        exe = home / "bin" / entry
        exe.write_text(stubs)
        exe.chmod(0o755)
    testwall = home / "My wallpaper.png"
    shutil.copyfile(root / "assets/desktop.png", testwall)
    for name, value in [
        ("paper", str(testwall)),
        ("scheme", "wallpaper faithful"),
        ("mode", "dark"),
    ]:
        (home / name).write_text(value)

    def run(*cmd, fail=False):
        result = sp.run(cmd, env=env, cwd=home, timeout=40, capture_output=True, text=True)
        assert bool(result.returncode) == fail, (cmd, result.stdout, result.stderr)
        return result.stdout.strip()

    app = home / ".local/share/lumen"
    tool = home / ".local/bin/lumen"
    installer = root / "install.sh"
    run(installer, "--check")
    assert not app.exists() and cfg.read_bytes() == original
    print("✓ Dry run leaves HOME unchanged")
    run(installer)
    assert app.is_dir() and tool.is_file()
    assert (app / "eclipse.frag.qsb").stat().st_size > 100
    assert (app / "prints/Garnet.png").stat().st_size > 3000
    assert "lumen-widgets.service" in (home / "services").read_text()
    assert (home / "scheme").read_text() == "custom Lumen-A"
    assert (home / "paper").read_text() == str(testwall)
    assert cfg.read_bytes().count(b"lumen/integration.lua") == 1
    run(installer, fail=True)
    print("✓ Install, shader build, wallpaper preservation and collision guard")
    run(tool, "studio")
    data = json.loads((home / ".cache/lumen/studio.json").read_text())
    assert len(data["items"]) == 3 and data["current"] == data["items"][0]["id"]
    chosen = data["items"][1]["id"]
    opts = dict(stars=[chosen, data["items"][2]["id"]], tone="vivid", motion="reduced")
    run(tool, "settings", json.dumps(opts), chosen)
    after = (home / "paper").read_text()
    assert Path(after).parent == app / "prints"
    run(tool, "next")
    assert (home / "paper").read_text() != after
    run(tool, "prev")
    assert (home / "paper").read_text() == after
    assert (home / ".cache/lumen/waybar.css").is_file()
    print("✓ Studio, apply, palette, favourites, next and previous")
    photo = home / "изображение 1.jpg"
    photo.write_bytes(testwall.read_bytes())
    run(tool, "preview", photo)
    assert not (home / "Pictures/Wallpapers").exists()
    run(tool, "settings", json.dumps({"incoming": str(photo)}), "incoming")
    assert (home / "Pictures/Wallpapers" / photo.name).read_bytes() == photo.read_bytes()
    cfg.write_bytes(cfg.read_bytes() + b"-- later edit\n")
    run(installer, "--uninstall")
    assert cfg.read_bytes() == original + b"-- later edit\n" and cfg.stat().st_mode & 0o777 == 0o640
    assert not app.exists() and not tool.exists()
    assert (home / "scheme").read_text() == "wallpaper faithful" and (
        home / "paper"
    ).read_text() == str(testwall)
    print("✓ Import, removal, previous scheme and later edits")
    (home / "break").touch()
    run(installer, fail=True)
    assert (
        not app.exists() and not tool.exists() and cfg.read_bytes() == original + b"-- later edit\n"
    )
    print("✓ Automatic rollback on Hyprland error")
    sddm = root / "sddm/install.py"
    fake = home / "fake-root"
    fake.mkdir()
    run("python3", "-I", sddm, "--root", fake, "install")
    assert (fake / "usr/share/sddm/themes/lumen/Main.qml").exists()
    run("python3", "-I", sddm, "--root", fake, "remove")
    assert not (fake / "usr/share/sddm/themes/lumen").exists()
    print("✓ SDDM in an isolated root")
