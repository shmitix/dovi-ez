from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

from . import jobs, library, store


def validate_settings(dirs: list[str], tmp_dir: str) -> str | None:
    if not dirs:
        return "Il faut au moins un dossier à lire."
    for d in dirs:
        if not Path(d).is_dir():
            return f"Dossier introuvable : {d}"
    tmp = Path(tmp_dir)
    if not tmp.is_absolute():
        return "Le dossier temporaire doit être un chemin absolu."
    if not tmp.is_dir():
        return f"Dossier temporaire introuvable : {tmp_dir}"
    probe = tmp / ".dovi_web_write_test"
    try:
        probe.touch()
        probe.unlink()
    except OSError:
        return f"Dossier temporaire non inscriptible : {tmp_dir}"
    return None


def create_app(data_dir, dovi_script, start_worker=True) -> Flask:
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "dovi_web.db"
    store.init_db(db_path)
    conn = store.connect(db_path)
    store.mark_interrupted(conn)
    conn.close()

    app = Flask(__name__)
    app.config.update(DATA_DIR=data_dir, DOVI_SCRIPT=Path(dovi_script))

    if start_worker:
        jobs.JobRunner({"data_dir": data_dir, "dovi_script": Path(dovi_script)}).start()

    @contextmanager
    def db():
        conn = store.connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    @app.get("/")
    def index():
        return redirect(url_for("files"))

    @app.get("/files")
    def files():
        with db() as conn:
            settings = store.get_settings(conn)
            rows = []
            for p in library.list_mkv_files(settings["library_dirs"], settings["recursive"]):
                st = p.stat()
                scan = store.get_scan(conn, p)
                fresh = scan is not None and (
                    (scan["size"], scan["mtime_ns"]) == (st.st_size, st.st_mtime_ns)
                )
                rows.append({
                    "path": str(p),
                    "size_gb": f"{st.st_size / 1e9:.2f}",
                    "scan": scan,
                    "fresh": fresh,
                    "can_convert": fresh and scan["action"].startswith("CONVERT"),
                })
            return render_template("files.html", rows=rows,
                                   configured=bool(settings["library_dirs"]))

    @app.post("/api/jobs")
    def create_job():
        data = request.get_json(silent=True) or {}
        kind, raw_path = data.get("kind"), data.get("path")
        if kind not in ("scan", "convert"):
            return jsonify(error="type de job invalide"), 400
        with db() as conn:
            settings = store.get_settings(conn)
            path = Path(str(raw_path or ""))
            if not raw_path or not path.is_file():
                return jsonify(error="fichier introuvable"), 400
            if not library.is_allowed(path, settings["library_dirs"]):
                return jsonify(error="chemin hors des dossiers configurés"), 400
            if kind == "convert":
                scan = store.get_scan(conn, path)
                st = path.stat()
                if scan is None or (scan["size"], scan["mtime_ns"]) != (st.st_size, st.st_mtime_ns):
                    return jsonify(error="scanner le fichier avant de convertir"), 400
                if not scan["action"].startswith("CONVERT"):
                    return jsonify(error=f"action '{scan['action']}' : conversion refusée"), 400
            job_id = store.enqueue_job(conn, kind, path)
        return jsonify(id=job_id), 202

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        error = None
        with db() as conn:
            if request.method == "POST":
                dirs = [line.strip() for line in request.form.get("library_dirs", "").splitlines()
                        if line.strip()]
                tmp_dir = request.form.get("tmp_dir", "").strip()
                recursive = request.form.get("recursive") == "1"
                error = validate_settings(dirs, tmp_dir)
                if error is None:
                    store.set_settings(conn, library_dirs=dirs, tmp_dir=tmp_dir,
                                       recursive=recursive)
                    return redirect(url_for("settings"))
            current = store.get_settings(conn)
        return render_template(
            "settings.html",
            error=error,
            library_dirs_text="\n".join(current["library_dirs"]),
            tmp_dir=current["tmp_dir"],
            recursive=current["recursive"],
        ), 400 if error else 200

    @app.get("/logs")
    def logs():
        with db() as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT 200").fetchall()
        return render_template("logs.html", jobs=rows)

    @app.get("/logs/<int:job_id>")
    def log_detail(job_id):
        with db() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            abort(404)
        content = ""
        if row["log_path"] and Path(row["log_path"]).is_file():
            content = Path(row["log_path"]).read_text(encoding="utf-8", errors="replace")
        active = row["state"] in ("queued", "running")
        return render_template("log.html", job=row, content=content, active=active)

    @app.get("/api/jobs/<int:job_id>")
    def job_state(job_id):
        with db() as conn:
            row = conn.execute("SELECT id, state FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            abort(404)
        return jsonify(id=row["id"], state=row["state"])

    return app
