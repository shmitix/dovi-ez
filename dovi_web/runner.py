"""Subprocess wrapper around the untouched dovi_convert.py script."""
from __future__ import annotations

import fcntl
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

STATUS_RE = re.compile(r"^Status:\s*(.+?)\s*$", re.MULTILINE)
ACTION_RE = re.compile(r"^Action:\s*(.+?)\s*$", re.MULTILINE)


class ScanParseError(RuntimeError):
    pass


@dataclass(frozen=True)
class ScanResult:
    status: str
    action: str


def parse_scan_output(text: str) -> ScanResult:
    status = STATUS_RE.search(text)
    action = ACTION_RE.search(text)
    if not status or not action:
        raise ScanParseError("Status/Action introuvable dans la sortie :\n" + text[-500:])
    return ScanResult(status.group(1), action.group(1))


def _env() -> dict:
    env = os.environ.copy()
    env["NO_COLOR"] = "1"  # supprime les séquences ANSI : sortie parsable
    return env


def scan_command(dovi_script, path) -> list[str]:
    return [sys.executable, str(dovi_script), "scan", str(path)]


def convert_command(dovi_script, path, tmp_dir, include_simple: bool = False) -> list[str]:
    cmd = [sys.executable, str(dovi_script), "convert", str(path), "-y", "--temp", str(tmp_dir)]
    if include_simple:
        cmd.append("--include-simple")
    return cmd


def run_scan(dovi_script, path) -> ScanResult:
    proc = subprocess.run(
        scan_command(dovi_script, path),
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
        env=_env(), timeout=3600,
    )
    if proc.returncode != 0:
        raise ScanParseError(f"scan exit {proc.returncode}:\n{(proc.stdout + proc.stderr)[-500:]}")
    return parse_scan_output(proc.stdout + proc.stderr)


def run_convert(dovi_script, path, tmp_dir, log_path, include_simple: bool = False) -> int:
    cmd = convert_command(dovi_script, path, tmp_dir, include_simple)
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n\n")
        log.flush()
        proc = subprocess.Popen(
            cmd, stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=_env(),
        )
        rc = proc.wait()
        log.write(f"\n[exit {rc}]\n")
    return rc


class FileLock:
    """Inter-process mutex (flock) : un seul scan/conversion à la fois."""

    def __init__(self, path):
        self.path = Path(path)
        self._fd = None

    def acquire(self, blocking: bool = True) -> bool:
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o644)
        flags = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        try:
            fcntl.flock(fd, flags)
        except BlockingIOError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def release(self) -> None:
        if self._fd is not None:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)
            self._fd = None

    def __enter__(self):
        self.acquire(True)
        return self

    def __exit__(self, *exc):
        self.release()
