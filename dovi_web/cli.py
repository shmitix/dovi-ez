from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import jobs, library, store
from .web import create_app


def _config(args):
    return {"data_dir": Path(args.data_dir), "dovi_script": Path(args.dovi_script)}


def _conn(config):
    return store.connect(Path(config["data_dir"]) / "dovi_web.db")


def _max_job_id(conn) -> int:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) AS m FROM jobs").fetchone()
    return row["m"]


def _report_failures(config, since_job_id: int) -> int:
    conn = _conn(config)
    try:
        rows = conn.execute(
            "SELECT id, error FROM jobs WHERE state = 'failed' AND id > ?", (since_job_id,)
        ).fetchall()
    finally:
        conn.close()
    for r in rows:
        print(f"job {r['id']} échoué : {r['error']}")
    return 1 if rows else 0


def cmd_serve(args):
    app = create_app(args.data_dir, args.dovi_script)
    app.run(host=os.environ.get("DOVI_HOST", "0.0.0.0"),
            port=int(os.environ.get("DOVI_PORT", "8080")))
    return 0


def cmd_scan(args):
    config = _config(args)
    store.init_db(Path(config["data_dir"]) / "dovi_web.db")
    conn = _conn(config)
    before = _max_job_id(conn)
    try:
        settings = store.get_settings(conn)
        queued = 0
        for path in library.list_mkv_files(settings["library_dirs"], settings["recursive"]):
            st = path.stat()
            if not store.scan_is_fresh(conn, path, st.st_size, st.st_mtime_ns):
                store.enqueue_job(conn, "scan", path)
                queued += 1
    finally:
        conn.close()
    jobs.drain(config)
    print(f"scan: {queued} fichier(s) à scanner")
    return _report_failures(config, before)


def cmd_convert(args):
    config = _config(args)
    store.init_db(Path(config["data_dir"]) / "dovi_web.db")
    conn = _conn(config)
    before = _max_job_id(conn)
    try:
        settings = store.get_settings(conn)
        path = Path(args.path)
        if not path.is_file() or not library.is_allowed(path, settings["library_dirs"]):
            print(f"erreur: {args.path} introuvable ou hors des dossiers configurés",
                  file=sys.stderr)
            return 2
        st = path.stat()
        if not store.scan_is_fresh(conn, path, st.st_size, st.st_mtime_ns):
            store.enqueue_job(conn, "scan", path)
        store.enqueue_job(conn, "convert", path)
    finally:
        conn.close()
    jobs.drain(config)
    return _report_failures(config, before)


def cmd_convert_all(args):
    config = _config(args)
    store.init_db(Path(config["data_dir"]) / "dovi_web.db")
    conn = _conn(config)
    before = _max_job_id(conn)
    try:
        settings = store.get_settings(conn)
        files = library.list_mkv_files(settings["library_dirs"], settings["recursive"])
        for path in files:
            st = path.stat()
            if not store.scan_is_fresh(conn, path, st.st_size, st.st_mtime_ns):
                store.enqueue_job(conn, "scan", path)
    finally:
        conn.close()
    jobs.drain(config)
    conn = _conn(config)
    conversions = 0
    try:
        for path in files:
            if not path.is_file():
                continue
            st = path.stat()
            row = store.get_scan(conn, path)
            if row is None or (row["size"], row["mtime_ns"]) != (st.st_size, st.st_mtime_ns):
                continue
            if row["action"] == "CONVERT" or (
                args.include_simple and row["action"] == "CONVERT*"
            ):
                store.enqueue_job(conn, "convert", path)
                conversions += 1
    finally:
        conn.close()
    jobs.drain(config)
    print(f"convert-all: {conversions} conversion(s) lancée(s)")
    return _report_failures(config, before)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m dovi_web.cli")
    parser.add_argument("--data-dir", default=os.environ.get("DOVI_DATA_DIR", "/config"))
    parser.add_argument("--dovi-script", default=os.environ.get("DOVI_SCRIPT", "/app/dovi_convert.py"))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("serve")
    sub.add_parser("scan")
    p_conv = sub.add_parser("convert")
    p_conv.add_argument("path")
    p_all = sub.add_parser("convert-all")
    p_all.add_argument("--include-simple", action="store_true")
    args = parser.parse_args(argv)
    handlers = {"serve": cmd_serve, "scan": cmd_scan,
                "convert": cmd_convert, "convert-all": cmd_convert_all}
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
