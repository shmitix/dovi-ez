from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, url_for

from . import jobs, store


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
        return render_template("files.html", rows=[], configured=False)

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        return render_template("settings.html", error=None, library_dirs_text="",
                               tmp_dir="/cache", recursive=True)

    @app.get("/logs")
    def logs():
        return render_template("logs.html", jobs=[])

    @app.get("/api/jobs/<int:job_id>")
    def job_state(job_id):
        abort(404)

    return app
