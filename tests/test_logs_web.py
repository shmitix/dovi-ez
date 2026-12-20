from dovi_web import jobs, store


def test_logs_list_and_detail(client, env):
    cfg = {"data_dir": env["data"], "dovi_script": env["script"]}
    f = env["media"] / "a.mkv"
    f.write_text("mel")
    conn = store.connect(env["data"] / "dovi_web.db")
    job_id = store.enqueue_job(conn, "scan", f)
    conn.close()
    jobs.tick(cfg, blocking=True)
    listing = client.get("/logs").get_data(as_text=True)
    assert f"/logs/{job_id}" in listing and "done" in listing
    detail = client.get(f"/logs/{job_id}").get_data(as_text=True)
    assert "DV Profile 7 MEL (Safe)" in detail
    assert client.get("/logs/9999").status_code == 404
