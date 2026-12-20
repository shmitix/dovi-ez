import os

from dovi_web import jobs, store


def _setup(env, name, content):
    f = env["media"] / name
    f.write_text(content)
    cfg = {"data_dir": env["data"], "dovi_script": env["script"]}
    conn = store.connect(env["data"] / "dovi_web.db")
    store.enqueue_job(conn, "scan", f)
    jobs.tick(cfg, blocking=True)
    return f, cfg, conn


def test_convert_mel_uses_yes_and_temp(env):
    f, cfg, conn = _setup(env, "mel.mkv", "mel")
    store.enqueue_job(conn, "convert", f)
    jobs.tick(cfg, blocking=True)
    argv = env["fake_log"].read_text().splitlines()[-1]
    assert argv.startswith("convert ") and " -y " in argv
    assert f"--temp {env['cache']}" in argv
    assert "--include-simple" not in argv
    assert store.get_scan(conn, f) is None          # cache invalidé après succès
    assert f.read_text() == "converted\n"
    conn.close()


def test_convert_simple_fel_adds_include_simple(env):
    f, cfg, conn = _setup(env, "simple.mkv", "simple")
    store.enqueue_job(conn, "convert", f)
    jobs.tick(cfg, blocking=True)
    assert "--include-simple" in env["fake_log"].read_text().splitlines()[-1]
    conn.close()


def test_convert_refuses_ignore_action(env):
    f, cfg, conn = _setup(env, "p8.mkv", "p8")
    job_id = store.enqueue_job(conn, "convert", f)
    jobs.tick(cfg, blocking=True)
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    assert job["state"] == "failed"
    assert "conversion refusée" in job["error"]
    conn.close()


def test_convert_failure_records_exit_code_and_log(env, monkeypatch):
    f, cfg, conn = _setup(env, "ko.mkv", "mel")
    monkeypatch.setenv("FAKE_CONVERT_RC", "1")
    job_id = store.enqueue_job(conn, "convert", f)
    jobs.tick(cfg, blocking=True)
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    assert job["state"] == "failed" and job["exit_code"] == 1
    log = (env["data"] / "logs" / f"job-{job_id}.log").read_text()
    assert "fake conversion failed" in log and "[exit 1]" in log
    conn.close()


def test_convert_refused_when_file_modified_since_scan(env):
    f, cfg, conn = _setup(env, "mod.mkv", "mel")
    f.write_text("changed after scan")
    job_id = store.enqueue_job(conn, "convert", f)
    jobs.tick(cfg, blocking=True)
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    assert job["state"] == "failed" and "modifié" in job["error"]
    conn.close()
