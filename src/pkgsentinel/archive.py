"""Read a package archive into memory. Nothing is extracted to disk or executed."""
import io
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

MAX_FILES, MAX_FILE, MAX_TOTAL = 20_000, 2_000_000, 80_000_000
TEXT_SUFFIXES = (".py", ".js", ".cjs", ".mjs", ".json", ".pth", ".sh", ".toml", ".cfg")


class UnsafeArchive(ValueError):
    pass


def _name(raw: str) -> str:
    path = PurePosixPath(raw.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts:
        raise UnsafeArchive(f"path traversal in archive: {raw!r}")
    return str(path)


def read_archive(blob: bytes) -> dict[str, str]:
    """{relative path: text} for source files. The top folder (package/, name-1.0/) is removed."""
    members: list[tuple[str, int, object]] = []
    if blob[:2] == b"PK":
        archive = zipfile.ZipFile(io.BytesIO(blob))
        members = [(i.filename, i.file_size, lambda i=i: archive.open(i))
                   for i in archive.infolist() if not i.is_dir()]
    else:
        tar = tarfile.open(fileobj=io.BytesIO(blob), mode="r:*")
        for m in tar:  # links and devices are ignored: only regular files are read
            if m.isfile():
                members.append((m.name, m.size, lambda m=m: tar.extractfile(m)))
            if len(members) > MAX_FILES:
                break
    if len(members) > MAX_FILES:
        raise UnsafeArchive("too many files")
    files, total = {}, 0
    for raw, size, opener in members:
        name = _name(raw)
        if not name.endswith(TEXT_SUFFIXES) or size > MAX_FILE:
            continue
        total += size
        if total > MAX_TOTAL:
            raise UnsafeArchive("archive expands beyond the size limit")
        with opener() as f:
            files[name] = f.read(MAX_FILE).decode("utf-8", errors="replace")
    return strip_top(files)


def strip_top(files: dict[str, str]) -> dict[str, str]:
    tops = {n.split("/")[0] for n in files if "/" in n}
    if len(tops) == 1 and all("/" in n for n in files):
        return {n.split("/", 1)[1]: t for n, t in files.items()}
    return files


def read_path(path: Path) -> dict[str, str]:
    if path.is_dir():
        return {str(p.relative_to(path).as_posix()): p.read_text("utf-8", errors="replace")
                for p in path.rglob("*")
                if p.is_file() and p.name.endswith(TEXT_SUFFIXES) and p.stat().st_size <= MAX_FILE}
    return read_archive(path.read_bytes())
