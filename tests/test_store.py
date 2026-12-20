from dovi_web import store


def test_init_db_and_settings_roundtrip(tmp_path):
    db = tmp_path / "dovi_web.db"
    store.init_db(db)
    conn = store.connect(db)
    assert store.get_settings(conn) == {
        "library_dirs": [], "tmp_dir": "/cache", "recursive": True,
    }
    store.set_settings(conn, library_dirs=["/media", "/media2"], tmp_dir="/tmp/x", recursive=False)
    assert store.get_settings(conn) == {
        "library_dirs": ["/media", "/media2"], "tmp_dir": "/tmp/x", "recursive": False,
    }
    conn.close()


def test_scan_cache_fresh_and_save(tmp_path):
    db = tmp_path / "dovi_web.db"
    store.init_db(db)
    conn = store.connect(db)
    p = "/media/a.mkv"
    assert store.scan_is_fresh(conn, p, 100, 111) is False
    store.save_scan(conn, p, 100, 111, "DV Profile 7 MEL (Safe)", "CONVERT")
    assert store.scan_is_fresh(conn, p, 100, 111) is True
    assert store.scan_is_fresh(conn, p, 101, 111) is False      # taille changée
    assert store.scan_is_fresh(conn, p, 100, 112) is False      # mtime changé
    assert store.get_scan(conn, p)["action"] == "CONVERT"
    store.delete_scan(conn, p)
    assert store.get_scan(conn, p) is None
    conn.close()


def test_job_roundtrip(tmp_path):
    db = tmp_path / "dovi_web.db"
    store.init_db(db)
    conn = store.connect(db)
    job_id = store.enqueue_job(conn, "scan", "/media/a.mkv")
    job = store.next_queued_job(conn)
    assert job["id"] == job_id and job["kind"] == "scan" and job["state"] == "queued"
    store.finish_job(conn, job_id, state="done", exit_code=0)
    assert store.next_queued_job(conn) is None
    store.enqueue_job(conn, "convert", "/media/a.mkv")
    conn.execute("UPDATE jobs SET state='running' WHERE id=2")
    conn.commit()
    store.mark_interrupted(conn)
    assert conn.execute("SELECT state FROM jobs WHERE id=2").fetchone()["state"] == "failed"
    conn.close()
