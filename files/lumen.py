"""Lumen desktop controller for Hyprland Lua and Noctalia."""

import fcntl
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

import add_style
import gallery
import workshop
from palette import analyze, noctalia

HOME = Path.home()
HERE = Path(__file__).resolve().parent
CONF = HOME / ".config/lumen"
CACHE = HOME / ".cache/lumen"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", CACHE))
GAME = RUNTIME / "pc-mode/game"
POSTERS = workshop.POSTERS
BIN = HOME / ".local/bin/lumen"
QS = shutil.which("qs") or "quickshell"
CURATED = ["eclipse", "pine", "fuji"]
STATE = HOME / ".local/state/lumen-portable"
choices = {
    "tone": ["film", "ink", "vivid"],
    "motion": ["cinema", "quick", "reduced"],
    "clock": ["auto", "left", "right", "off"],
    "vinyl": ["on", "off"],
    "login": ["on", "off"],
    "live": ["on", "off"],
    "eco": ["on", "off"],
}
for d in [CONF, CACHE]:
    d.mkdir(mode=0o700, parents=True, exist_ok=True)


def option(name):
    try:
        v = (CONF / name).read_text().strip()
    except OSError:
        v = ""
    return v if v in choices[name] else choices[name][0]


def store(f, data):
    if isinstance(data, str):
        data = data.encode()
    if f.is_file() and f.read_bytes() == data:
        return False
    with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as t:
        t.write(data)
    Path(t.name).replace(f)
    return True


def read(f):
    try:
        return json.loads(f.read_text())
    except (ValueError, OSError):
        return {}


def run(*a, check=True):
    return sp.run(
        [str(x) for x in a], text=True, stdout=sp.PIPE, timeout=12, check=check
    ).stdout.strip()


def active():
    return Path(run("noctalia", "msg", "wallpaper-get") or "/").expanduser().absolute()


def key_for(path):
    return path.stem.removeprefix("we-") if path.parent == POSTERS else gallery.entry(path)


def stars():
    v = read(CONF / "stars.json")
    return [k for k in v if isinstance(k, str)] if isinstance(v, list) else []


def userunit(*args):
    run("systemctl", "--user", "--no-block", *args, check=False)


def shell_palette(path, tone):
    folder = HOME / ".config/noctalia/palettes"
    folder.mkdir(exist_ok=True, parents=True)
    data = noctalia(path, tone)
    # Alternate between two stable names. This triggers Noctalia's normal IPC
    # reload only for real changes, never for writes from its own templates.
    selected = run("noctalia", "msg", "color-scheme-get")
    if selected in ("custom Lumen-A", "custom Lumen-B"):
        current = selected.split()[-1]
        if read(folder / (current + ".json")) == data:
            return
        target = "Lumen-B" if current == "Lumen-A" else "Lumen-A"
    else:
        target = "Lumen-A"
    store(folder / (target + ".json"), json.dumps(data, indent=2))
    run("noctalia", "msg", "color-scheme-set", "custom", target)


def refresh_bar(result):
    colors = tuple(result[k] for k in ("bg", "fg", "panel", "accent", "alt", "red"))
    css = '* {font-family:"Adwaita Sans",sans-serif;font-size:12px;min-height:0;}\n'
    store(CACHE / "waybar.css", css + add_style.style(colors))


def sync(force=False, manual=False):
    with (CACHE / "sync.lock").open("w") as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        path = active()
        if not path.is_file():
            return
        settings = {k: option(k) for k in choices}
        light = run("noctalia", "msg", "theme-mode-get", check=False).lower() == "light"
        meta = dict(file=str(path), mtime=path.stat().st_mtime_ns, light=light, **settings)
        old = read(CACHE / "colors.json")
        if not force and all(old.get(k) == v for k, v in meta.items()):
            return
        if not (STATE / "original.json").exists():
            before = dict(wallpaper=str(path), scheme=run("noctalia", "msg", "color-scheme-get"))
            store(STATE / "original.json", json.dumps(before))
        if (
            manual
            or old.get("mtime") != meta["mtime"]
            or old.get("file") != str(path)
            or old.get("tone") != settings["tone"]
        ):
            shell_palette(path, settings["tone"])
        result = analyze(path, settings["tone"], light)
        result.update(meta)
        store(CACHE / "colors.json", json.dumps(result, ensure_ascii=False))
        refresh_bar(result)
        if not GAME.exists():
            run(
                "hyprctl",
                "eval",
                'dofile(os.getenv("HOME").."/.local/share/lumen/frame.lua")()',
                check=False,
            )
        if (
            old.get("file") != str(path)
            or old.get("live") != settings["live"]
            or old.get("eco") != settings["eco"]
            or force
        ):
            userunit("restart", "lumen-video.service")


def video():
    if option("live") != "on" or GAME.exists() or not shutil.which("mpvpaper"):
        return
    path = active()
    if path.parent != POSTERS:
        return
    project = workshop.catalogue().get(key_for(path))
    if not project or project.kind != "video":
        return
    opts = (
        "no-config no-audio really-quiet loop-file=inf hwdec=auto-safe panscan=1 "
        "no-ytdl no-load-scripts no-sub-auto no-audio-file-auto "
        "demuxer-lavf-format=" + workshop.VIDEOS[project.source.suffix.lower()]
    )
    os.execlp(
        "mpvpaper",
        "mpvpaper",
        "-p",
        "-a",
        "max" if option("eco") == "on" else "full",
        "-o",
        opts,
        "*",
        str(project.source),
    )


def catalogue():
    data = workshop.catalogue()
    files = gallery.files()
    projects = []
    hues = read(CACHE / "hues.json")
    for id in dict.fromkeys(CURATED + list(data) + list(files)):
        if id in data:
            item = data[id]
            image = item.poster if item.poster.is_file() else item.preview
            label = item.title
            kind = item.tag
            group = "steam"
        elif id in files:
            image = files[id]
            group = "art" if id in gallery.works else "local"
            label, kind = gallery.works[id][:2] if group == "art" else (image.stem, "Мои обои")
        else:
            continue
        try:
            stamp = "3/" + str(image.stat().st_mtime_ns)
        except OSError:
            continue
        if hues.get(id, {}).get("stamp") != stamp:
            one = analyze(image)
            hues[id] = dict(
                stamp=stamp,
                accent=one["accent"],
                alt=one["alt"],
                vivid=analyze(image, "vivid")["accent"],
                corner=one["clockCorner"],
                levels=one["cornerLight"],
            )
        projects.append(
            dict(
                id=id,
                hue=hues[id]["accent"],
                alt=hues[id]["alt"],
                vivid=hues[id]["vivid"],
                label=label,
                cover=image.as_uri(),
                kind=kind,
                group=group,
                corner=hues[id]["corner"],
                levels=hues[id]["levels"],
                sceneClock=False,
            )
        )
    store(CACHE / "hues.json", json.dumps(hues))
    return projects


def studio_state(incoming=None):
    path = active()
    state = read(CACHE / "colors.json")
    state.update({k: option(k) for k in choices})
    state.update(
        current=key_for(path), picture=path.as_uri(), items=catalogue(), stars=stars(), bin=str(BIN)
    )
    state["videoAvailable"] = bool(shutil.which("mpvpaper"))
    if path.is_file() and not any(i["id"] == state["current"] for i in state["items"]):
        pal = analyze(path)
        state["items"].insert(
            0,
            dict(
                id=state["current"],
                label=path.stem,
                cover=path.as_uri(),
                kind="Текущие обои",
                group="local",
                hue=pal["accent"],
                alt=pal["alt"],
                corner=pal["clockCorner"],
                levels=pal["cornerLight"],
                vivid=analyze(path, "vivid")["accent"],
            ),
        )
    if incoming:
        src = gallery.validate(incoming)
        preselected = next((x for x in state["items"] if x["cover"] == src.as_uri()), None)
        if preselected:
            state["preview"] = preselected["id"]
        else:
            pal = analyze(src)
            state["items"].insert(
                0,
                dict(
                    id="incoming",
                    label=src.stem,
                    cover=src.as_uri(),
                    kind="Личный файл · примерка",
                    group="local",
                    hue=pal["accent"],
                    alt=pal["alt"],
                    corner=pal["clockCorner"],
                    levels=pal["cornerLight"],
                    vivid=analyze(src, "vivid")["accent"],
                ),
            )
            state.update(preview="incoming", incoming=str(src))
    return state


def studio(incoming=None):
    f = (CACHE / "studio.lock").open("w")
    try:
        fcntl.flock(f, fcntl.LOCK_NB | fcntl.LOCK_EX)
    except BlockingIOError:
        return
    state = studio_state(incoming)
    store(CACHE / "studio.json", json.dumps(state, ensure_ascii=False))
    sp.run([QS, "-n", "-p", HERE / "StudioHost.qml"], check=True)


def choose(key):
    project = workshop.catalogue().get(key)
    if project:
        path = workshop.poster(project)
    else:
        path = gallery.files().get(key)
        if not path and key_for(active()) == key:
            return sync(force=True)
        if not path or not path.is_file():
            raise RuntimeError("Эти обои уже не установлены.")
    before = active()
    if before != path:
        if not GAME.exists() and option("motion") != "reduced" and before.is_file():
            transition(before, path)
        run("noctalia", "msg", "wallpaper-set", path)
    sync(force=True)


def transition(old, new):
    ticket = RUNTIME / f"lumen-ready-{os.getpid()}"
    ticket.unlink(missing_ok=True)
    proc = sp.Popen(
        [QS, "-n", "-p", HERE / "Transition.qml"],
        env=dict(
            os.environ,
            LUMEN_OLD=old.as_uri(),
            LUMEN_NEW=new.as_uri(),
            LUMEN_READY=str(ticket),
            LUMEN_MOTION=option("motion"),
            LUMEN_ACCENT=read(CACHE / "colors.json").get("accent", "#f98492"),
        ),
    )
    for _ in range(40):
        if proc.poll() is not None or ticket.exists():
            break
        time.sleep(0.01)
    ticket.unlink(missing_ok=True)


def login():
    # Allow session services to register before taking a snapshot.
    for _ in range(50):
        try:
            path = active()
            break
        except (OSError, sp.SubprocessError):
            time.sleep(0.2)
    else:
        raise RuntimeError("Запусти Noctalia и повтори lumen login.")
    if not path.is_file():
        if not (STATE / "original.json").exists():
            store(
                STATE / "original.json",
                json.dumps(dict(wallpaper="", scheme=run("noctalia", "msg", "color-scheme-get"))),
            )
        path = gallery.prints / "Garnet.png"
        run("noctalia", "msg", "wallpaper-set", path)
    if option("motion") != "reduced" and option("login") == "on" and not GAME.exists():
        sp.Popen(
            [QS, "-n", "-p", HERE / "Welcome.qml"],
            env=dict(
                os.environ,
                LUMEN_COVER=path.as_uri(),
                LUMEN_MOTION=option("motion"),
                LUMEN_ACCENT=analyze(path, option("tone"))["dialLight"],
            ),
        )
    sync(True, True)
    userunit("start", "lumen-widgets.service", "lumen-sync.path")
    if (STATE / "bar").is_file():
        userunit("start", "lumen-bar.service")


def command(args):
    what = args[0] if args else "studio"
    if what == "studio":
        studio()
    elif what == "preview":
        studio(args[1])
    elif what == "login":
        login()
    elif what == "sync":
        sync("--force" in args, "--manual" in args)
    elif what == "art":
        gallery.fetch()
    elif what == "folder":
        gallery.folder.mkdir(parents=True, exist_ok=True)
        run("xdg-open", gallery.folder)
    elif what == "bar":
        if shutil.which("waybar"):
            os.execlp("waybar", "waybar", "-c", HERE / "waybar.jsonc", "-s", CACHE / "waybar.css")
    elif what == "video":
        video()
    elif what == "prime":
        for _ in range(12):
            layers = json.loads(run("hyprctl", "-j", "layers"))
            if any(
                w["namespace"] == "noctalia-wallpaper"
                for m in layers.values()
                for level in m["levels"].values()
                for w in level
            ):
                break
            time.sleep(0.09)
    elif what in ("next", "prev", "set"):
        with (CACHE / "switch.lock").open("w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return
            if what == "set":
                target = args[1]
            else:
                current = key_for(active())
                installed = list(gallery.files()) + list(workshop.catalogue())
                fav = [k for k in stars() if k in installed]
                seq = fav if len(fav) >= 2 else installed
                if not seq:
                    return
                target = (
                    seq[(seq.index(current) + (1 if what == "next" else -1)) % len(seq)]
                    if current in seq
                    else seq[0]
                )
            choose(target)
    elif what == "settings":
        options = json.loads(args[1])
        fav = options.pop("stars", None)
        incoming = options.pop("incoming", None)
        for k, v in options.items():
            if k not in choices or v not in choices[k]:
                raise ValueError(k)
        if len(args) > 2 and args[2] == "incoming":
            args[2] = gallery.keep(incoming)
            if isinstance(fav, list):
                fav = [args[2] if k == "incoming" else k for k in fav]
        if isinstance(fav, list):
            valid = set(workshop.catalogue()) | set(gallery.files())
            store(
                CONF / "stars.json", json.dumps(list(dict.fromkeys(k for k in fav if k in valid)))
            )
        changed = {k for k, v in options.items() if v != option(k)}
        for k in changed:
            store(CONF / k, options[k] + "\n")

        switching = len(args) > 2 and bool(args[2])
        if "motion" in changed:
            run(
                "hyprctl",
                "eval",
                'dofile(os.getenv("HOME").."/.local/share/lumen/motion.lua")()',
                check=False,
            )
        if switching:
            command(["set", args[2]])
        else:
            sync(True, True)
    else:
        raise ValueError(what)


if __name__ == "__main__":
    try:
        command(sys.argv[1:])
    except Exception as e:
        print(e, file=sys.stderr)
        if sys.argv[1:2] != ["sync"] and shutil.which("notify-send"):
            sp.run(
                ["notify-send", "Lumen", "Не удалось применить настройки. Проверь журнал сеанса."]
            )
        raise
