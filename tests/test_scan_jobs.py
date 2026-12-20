from dovi_web import jobs, store


def _conn(env):
    return store.connect(env["data"] / "dovi_web.db")


def test_scan_job_caches_result(env):
    cfg = {"data_dir": env["data"], "dovi_script": env["script"]}
    media = env["media"] / "film.mkv"
    media.write_text("mel")
    conn = _conn(env)
    store.enqueue_job(conn, "scan", media)
    assert jobs.tick(cfg) is True
    row = store.get_scan(conn, media)
    assert row["status"] == "DV Profile 7 MEL (Safe)"
    assert row["action"] == "CONVERT"
    st = media.stat()
    assert store.scan_is_fresh(conn, media, st.st_size, st.st_mtime_ns)
    jobs.tick(cfg)
    assert len(env["fake_log"].read_text().splitlines()) == 1
    conn.close()


def test_scan_job_log(env):
    cfg = {"data_dir": env["data"], "dovi_script": env["script"]}
    media = env["media"] / "film.mkv"
    media.write_text("simple")
    conn = _conn(env)
    job_id = store.enqueue_job(conn, "scan", media)
    jobs.tick(cfg)
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    assert job["state"] == "done" and job["exit_code"] == 0
    assert "Action: CONVERT*" in (env["data"] / "logs" / f"job-{job_id}.log").read_text()
    conn.close()


def test_scan_failure_marks_job_failed(env):
    cfg = {"data_dir": env["data"], "dovi_script": env["script"]}
    media = env["media"] / "absent.mkv"
    conn = _conn(env)
    job_id = store.enqueue_job(conn, "scan", media)
    jobs.tick(cfg)
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    assert job["state"] == "failed" and job["exit_code"] == 1
    assert "introuvable" in job["error"]
    conn.close()
