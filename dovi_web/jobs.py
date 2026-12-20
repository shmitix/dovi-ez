from __future__ import annotations

import threading
import time
from pathlib import Path

from . import store
from .runner import FileLock, run_convert, run_scan


class JobError(RuntimeError):
    pass


def _log_path(config, job_id) -> Path:
    logs = Path(config["data_dir"]) / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    return logs / f"job-{job_id}.log"


def execute_job(config, conn, job) -> None:
    log_path = _log_path(config, job["id"])
    with conn:
        conn.execute(
            "UPDATE jobs SET state = 'running', started_at = ?, log_path = ? WHERE id = ?",
            (store.utc_now(), str(log_path), job["id"]),
        )
    state, exit_code, error = "done", 0, None
    try:
        path = Path(job["path"])
        if not path.is_file():
            raise JobError(f"fichier introuvable : {path}")
        settings = store.get_settings(conn)
        if job["kind"] == "scan":
            result = run_scan(config["dovi_script"], path)
            st = path.stat()
            store.save_scan(conn, path, st.st_size, st.st_mtime_ns, result.status, result.action)
            log_path.write_text(
                f"fichier : {path}\nStatus: {result.status}\nAction: {result.action}\n",
                encoding="utf-8",
            )
        else:
            tmp_dir = Path(settings["tmp_dir"])
            if not tmp_dir.is_dir():
                raise JobError(f"dossier temporaire introuvable : {tmp_dir}")
            row = store.get_scan(conn, path)
            st = path.stat()
            if row is None or (row["size"], row["mtime_ns"]) != (st.st_size, st.st_mtime_ns):
                raise JobError("fichier non scanné ou modifié : relancer un scan")
            if not row["action"].startswith("CONVERT"):
                raise JobError(f"action '{row['action']}' : conversion refusée")
            exit_code = run_convert(
                config["dovi_script"], path, tmp_dir, log_path,
                include_simple=(row["action"] == "CONVERT*"),
            )
            if exit_code != 0:
                state = "failed"
            else:
                store.delete_scan(conn, path)
    except Exception as exc:  # toute erreur devient un job failed
        state, exit_code, error = "failed", exit_code or 1, str(exc)
        with open(log_path, "a", encoding="utf-8") as log:
            log.write(f"\n[erreur] {exc}\n")
    store.finish_job(conn, job["id"], state=state, exit_code=exit_code, error=error)


def tick(config, blocking: bool = False) -> bool:
    """Exécute au plus un job en attente. True si un job a été traité."""
    conn = store.connect(Path(config["data_dir"]) / "dovi_web.db")
    try:
        job = store.next_queued_job(conn)
        if job is None:
            return False
        lock = FileLock(Path(config["data_dir"]) / "dovi_web.lock")
        if not lock.acquire(blocking):
            return False
        try:
            execute_job(config, conn, job)
        finally:
            lock.release()
        return True
    finally:
        conn.close()


def drain(config) -> None:
    """Vide la file en attendant le verrou (usage CLI/cron)."""
    while tick(config, blocking=True):
        pass


class JobRunner(threading.Thread):
    """Thread unique du serveur : dépile la file toutes les 2 s."""

    def __init__(self, config):
        super().__init__(daemon=True)
        self.config = config

    def run(self):
        while True:
            time.sleep(2)
            try:
                tick(self.config, blocking=False)
            except Exception as exc:
                print(f"[worker] erreur : {exc}", flush=True)
