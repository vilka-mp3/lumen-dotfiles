"""Read locally installed Wallpaper Engine projects. No Steam client required."""

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

POSTERS = Path.home() / ".cache/lumen/posters"
IMAGES = {
    ".png": "png_pipe",
    ".jpg": "jpeg_pipe",
    ".jpeg": "jpeg_pipe",
    ".gif": "gif",
    ".webp": "webp_pipe",
}
VIDEOS = {
    ".mp4": "mov",
    ".mov": "mov",
    ".m4v": "mov",
    ".webm": "matroska",
    ".mkv": "matroska",
    ".avi": "avi",
    ".wmv": "asf",
}
TAGS = {"video": "Видео", "image": "Изображение", "scene": "Превью сцены", "web": "Превью"}


@dataclass(frozen=True)
class Project:
    id: str
    title: str
    kind: str
    source: Path
    preview: Path
    poster: Path

    @property
    def tag(self) -> str:
        return TAGS[self.kind]


def _roots():
    override = os.environ.get("LUMEN_WORKSHOP")
    if override:
        yield Path(override).expanduser()
        return
    for steam in (
        ".local/share/Steam",
        ".steam/steam",
        ".steam/root",
        ".var/app/com.valvesoftware.Steam/.local/share/Steam",
    ):
        yield Path.home() / steam / "steamapps/workshop/content/431960"


def _file(folder, name, formats):
    if not isinstance(name, str) or not name or "\0" in name:
        return None
    rel = Path(name.replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() not in formats:
        return None
    path = (folder / rel).resolve()
    if path.is_relative_to(folder) and path.suffix.lower() in formats and path.is_file():
        return path
    return None


def _read(folder):
    manifest = _file(folder, "project.json", {".json"})
    if not manifest or manifest.stat().st_size > 4_000_000:
        return None
    data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        return None
    kind = str(data.get("type", "")).lower()
    if kind not in TAGS:
        return None
    preview = _file(folder, data.get("preview"), IMAGES)
    if not preview:
        for ext in IMAGES:
            preview = _file(folder, "preview" + ext, IMAGES)
            if preview:
                break
    # Scene packages, HTML and scripts are never passed to a player.
    source = preview
    if kind in ("image", "video"):
        source = _file(folder, data.get("file"), VIDEOS if kind == "video" else IMAGES)
    if not source:
        return None
    key = folder.name
    target = POSTERS / f"we-{key}.jpg"
    if target.is_symlink():
        return None
    title = data.get("title")
    title = title.strip()[:160] if isinstance(title, str) else ""
    title.encode("utf-8")
    if not preview:
        preview = source if kind == "image" else target
    item = Project(key, title or key, kind, source, preview, target)
    if preview == target:
        # A video without a thumbnail still needs a gallery cover.
        poster(item)
    return item


def catalogue() -> dict[str, Project]:
    result = {}
    seen = set()
    for path in _roots():
        try:
            root = path.resolve(strict=True)
            if root in seen:
                continue
            seen.add(root)
            folders = sorted(root.iterdir())
        except (OSError, RuntimeError):
            continue
        for folder in folders:
            key = folder.name
            if key in result or not key.isascii() or not key.isdigit() or len(key) > 20:
                continue
            try:
                if not folder.is_symlink() and folder.is_dir():
                    item = _read(folder)
                    if item:
                        result[key] = item
            except (OSError, ValueError, RuntimeError):
                continue  # Ignore malformed projects and incomplete Steam updates.
    return result


def subscriptions() -> set[str]:
    """Local availability only. Steam account and subscription state are not queried."""
    return set(catalogue())


def poster(project: Project) -> Path:
    """Cache a full-size still on demand, falling back to the supplied thumbnail."""
    target = project.poster
    sources = [project.source]
    if project.preview not in (project.source, target):
        sources.append(project.preview)
    if target.is_file() and not target.is_symlink():
        stamp = target.stat().st_mtime_ns
        if target.stat().st_size and all(p.stat().st_mtime_ns <= stamp for p in sources):
            return target
    POSTERS.mkdir(mode=0o700, parents=True, exist_ok=True)
    for source in sources:
        # Force the expected demuxer so a renamed playlist cannot open other files.
        demuxer = (IMAGES | VIDEOS)[source.suffix.lower()]
        with tempfile.TemporaryDirectory(dir=POSTERS) as scratch:
            frame = Path(scratch) / "frame.jpg"
            try:
                subprocess.run(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-protocol_whitelist",
                        "file",
                        "-f",
                        demuxer,
                        "-i",
                        str(source),
                        "-map",
                        "0:v:0",
                        "-frames:v",
                        "1",
                        "-q:v",
                        "2",
                        "-pix_fmt",
                        "yuvj444p",
                        "-update",
                        "1",
                        str(frame),
                    ],
                    check=True,
                    timeout=12,
                    stderr=subprocess.DEVNULL,
                )
                if frame.stat().st_size:
                    frame.replace(target)
                    return target
            except (OSError, subprocess.SubprocessError):
                continue
    raise RuntimeError(
        f"Не удалось создать постер Workshop {project.id}. Проверьте FFmpeg и файлы проекта."
    )
