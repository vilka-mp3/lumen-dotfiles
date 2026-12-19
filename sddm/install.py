"""Install or remove the optional Lumen theme for SDDM Qt 6."""

import argparse
import hashlib
import os
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "theme"
FILES = ("Main.qml", "metadata.desktop", "theme.conf")
MARKER = ".lumen-install"
SELECTION = b"[Theme]\nCurrent=lumen\n"


def manifest(files):
    return "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()


def install(theme, selection, background):
    for path in (theme, selection):
        if path.exists() or path.is_symlink():
            raise SystemExit(f"Already exists: {path}")
    files = {name: (SOURCE / name).read_bytes() for name in FILES}
    if background:
        if not background.is_file() or background.stat().st_size > 20 * 1024**2:
            raise SystemExit("Expected a JPEG file of at most 20 MiB.")
        data = background.read_bytes()
        if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
            raise SystemExit("Expected a JPEG file.")
        files["cover.jpg"] = data
        files["theme.conf"] = files["theme.conf"].replace(
            b"background=\n", b"background=cover.jpg\n"
        )
    files[MARKER] = manifest(files)
    targets = {theme / name: data for name, data in files.items()}
    # Select the theme only after all assets are in place.
    targets[selection] = SELECTION
    selection.parent.mkdir(parents=True, exist_ok=True)
    theme.mkdir(parents=True)
    created = []
    try:
        for path, data in targets.items():
            with path.open("xb") as stream:
                created.append(path)
                stream.write(data)
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        theme.rmdir()
        raise
    print("Installed Lumen. No services restarted.")


def remove(theme, selection):
    if not theme.is_dir() or not selection.is_file() or selection.read_bytes() != SELECTION:
        raise SystemExit("Missing theme or missing/modified SDDM selection. Nothing removed.")
    paths = {p.name: p for p in theme.iterdir()}
    expected = {*FILES, MARKER}
    if paths.keys() not in (expected, expected | {"cover.jpg"}) or any(
        p.is_symlink() or not p.is_file() for p in paths.values()
    ):
        raise SystemExit("Unexpected theme contents. Nothing removed.")
    installed = {name: p.read_bytes() for name, p in paths.items() if name != MARKER}
    if paths[MARKER].read_bytes() != manifest(installed):
        raise SystemExit("Modified theme. Nothing removed.")
    selection.unlink()
    for path in paths.values():
        path.unlink()
    theme.rmdir()
    print("Removed Lumen. No services restarted.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/"), help="staging root for tests")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("install").add_argument(
        "--background", type=Path, help="JPEG to copy verbatim, readable by all local users"
    )
    actions.add_parser("remove")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if root == Path("/") and os.geteuid() != 0:
        parser.error("System installation and removal require root.")
    os.umask(0o022)
    theme = root / "usr/share/sddm/themes/lumen"
    selection = root / "etc/sddm.conf.d/95-lumen.conf"
    for path in (theme, selection):
        if path.resolve() != path or path.is_symlink():
            raise SystemExit(f"Refusing a symbolic link: {path}")
    if args.action == "install":
        install(theme, selection, args.background)
    else:
        remove(theme, selection)


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(str(error))
