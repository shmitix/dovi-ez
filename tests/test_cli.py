import os
import subprocess
import sys
from pathlib import Path

from dovi_web import store

REPO = Path(__file__).resolve().parent.parent


def _run(env, *args):
    cmd = [sys.executable, "-m", "dovi_web.cli",
           "--data-dir", str(env["data"]),
           "--dovi-script", str(env["script"]), *args]
    return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                          env=os.environ.copy())


def _seed(env):
    store.init_db(env["data"] / "dovi_web.db")
    conn = store.connect(env["data"] / "dovi_web.db")
    store.set_settings(conn, library_dirs=[str(env["media"])],
                       tmp_dir=str(env["cache"]), recursive=True)
    conn.close()


def test_scan_uses_cache(env):
    _seed(env)
    (env["media"] / "a.mkv").write_text("mel")
    (env["media"] / "b.mkv").write_text("simple")
    r1 = _run(env, "scan")
    assert r1.returncode == 0 and "scan: 2 fichier(s) à scanner" in r1.stdout
    r2 = _run(env, "scan")
    assert r2.returncode == 0 and "scan: 0 fichier(s) à scanner" in r2.stdout
    assert len(env["fake_log"].read_text().splitlines()) == 2


def test_convert_all_converts_only_convert_actions(env):
    _seed(env)
    (env["media"] / "mel.mkv").write_text("mel")
    (env["media"] / "simple.mkv").write_text("simple")
    (env["media"] / "p8.mkv").write_text("p8")
    r = _run(env, "convert-all")
    assert r.returncode == 0 and "convert-all: 1 conversion(s) lancée(s)" in r.stdout
    assert (env["media"] / "mel.mkv").read_text() == "converted\n"
    assert (env["media"] / "simple.mkv").read_text() == "simple"   # CONVERT* non converti


def test_convert_single_and_out_of_library(env, tmp_path):
    _seed(env)
    f = env["media"] / "mel.mkv"
    f.write_text("mel")
    r = _run(env, "convert", str(f))
    assert r.returncode == 0 and f.read_text() == "converted\n"
    other = tmp_path / "x.mkv"
    other.write_text("mel")
    r2 = _run(env, "convert", str(other))
    assert r2.returncode == 2
