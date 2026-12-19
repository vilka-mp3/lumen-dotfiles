"""Local gallery and its three optional, checksum-pinned public works."""

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    pictures = Path(
        subprocess.check_output(["xdg-user-dir", "PICTURES"], text=True, timeout=2).strip()
    )
    if not pictures.is_absolute():
        raise ValueError()
except (OSError, ValueError, subprocess.SubprocessError):
    pictures = Path.home() / "Pictures"
folder = Path(os.environ.get("LUMEN_WALLPAPERS", pictures / "Wallpapers")).expanduser().resolve()
prints = Path(__file__).resolve().parent / "prints"
works = {
    "eclipse": (
        "Полное затмение",
        "NASA · Carla Thomas",
        "217e1bdc33ca19771f2ca148a789aff9403856bf2085a2dfe497dcf57d798668",
        "https://upload.wikimedia.org/wikipedia/commons/7/7a/2017_Total_Solar_Eclipse_%28AFRC2017-0233-006%29.jpg",
    ),
    "pine": (
        "Сосновый лес",
        "Хасэгава Тохаку",
        "bb3941ea9cb88ad732956170ba9b440811bc4d94ea3c89f0c592333a19219cc5",
        "https://upload.wikimedia.org/wikipedia/commons/e/ea/Hasegawa_Tohaku%2C_Pine_Trees_-_low_resolution.jpg",
    ),
    "fuji": (
        "Красная Фудзи",
        "Кацусика Хокусай",
        "6266cbb436f958b3197f6a048c3a738a7353eb4d6f37702970ee9feb689f47cd",
        "https://upload.wikimedia.org/wikipedia/commons/5/57/Red_Fuji_southern_wind_clear_morning.jpg",
    ),
}


def path(key):
    return folder / ("Lumen - " + works[key][0] + ".jpg")


def entry(file):
    for key in works:
        if file == path(key):
            return key
    return "local-" + hashlib.sha256(bytes(file)).hexdigest()[:20]


def files():
    paths = list(prints.glob("*.png")) + (list(folder.iterdir()) if folder.is_dir() else [])
    return {
        entry(f): f
        for f in sorted(paths)
        if not f.name.startswith(".")
        and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        and f.is_file()
        and not f.is_symlink()
    }


def public_bytes(file):
    # The filename alone can never opt a user's own photo into the system greeter.
    key = entry(file)
    if key not in works or file.is_symlink() or file.stat().st_size > 15_000_000:
        return
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() == works[key][2]:
        return data


def validate(value):
    from palette import P

    src = Path(value).expanduser().resolve(strict=True)
    if not src.is_file() or src.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise ValueError("Открой JPG, PNG или WebP")
    info, w, h = P.Pixbuf.get_file_info(str(src))
    if not info or info.get_name() not in ("png", "jpeg", "webp") or not min(w, h):
        raise ValueError("Не удалось прочитать изображение")
    return src


def keep(value):
    """Only invoked after explicit Apply. Neither replace nor alter the original."""
    src = validate(value)
    folder.mkdir(exist_ok=True, parents=True)
    if src.parent == folder and not src.name.startswith("."):
        return entry(src)
    with tempfile.NamedTemporaryFile(dir=folder) as temp:
        with src.open("rb") as image:
            shutil.copyfileobj(image, temp)
        temp.flush()
        with open(temp.name, "rb") as image:
            digest = hashlib.file_digest(image, "sha256").digest()
        # A local copy cannot claim the identity of a curated work.
        stem = src.stem.lstrip(". ")[:70] or "Обои"
        if any(stem == path(k).stem for k in works):
            stem += " · личные"
        for i in range(1, 10000):
            candidate = folder / (stem + ("" if i == 1 else f" ({i})") + src.suffix.lower())
            try:
                os.link(temp.name, candidate)
            except FileExistsError:
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                if candidate.stat().st_size != temp.tell():
                    continue
                with candidate.open("rb") as old:
                    if hashlib.file_digest(old, "sha256").digest() != digest:
                        continue
            return entry(candidate)
    raise OSError("Не удалось создать копию")


def fetch():
    import subprocess as sp

    folder.mkdir(exist_ok=True, parents=True)
    for key, (title, author, digest, url) in works.items():
        dest = path(key)
        if dest.exists() or dest.is_symlink():
            continue
        raw = sp.check_output(
            [
                "curl",
                "--proto",
                "=https",
                "--max-time",
                "38",
                "--max-filesize",
                "15000000",
                "-fsSL",
                url,
            ],
            timeout=42,
        )
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Checksum: " + key)
        with dest.open("xb") as f:
            f.write(raw)
        print(dest)


if __name__ == "__main__":
    fetch()
