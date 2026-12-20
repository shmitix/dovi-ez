from __future__ import annotations

from pathlib import Path


def list_mkv_files(dirs, recursive: bool = True) -> list[Path]:
    found = set()
    for raw in dirs:
        base = Path(raw)
        if not base.is_dir():
            continue
        walker = base.rglob("*.mkv") if recursive else base.glob("*.mkv")
        for p in walker:
            if p.is_file() and not p.name.startswith("._"):
                found.add(p)
    return sorted(found)


def is_allowed(path, dirs) -> bool:
    target = Path(path).resolve()
    for raw in dirs:
        try:
            target.relative_to(Path(raw).resolve())
            return True
        except ValueError:
            continue
    return False
