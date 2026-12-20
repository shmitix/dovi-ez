from dovi_web import store


def _settings(env):
    conn = store.connect(env["data"] / "dovi_web.db")
    try:
        return store.get_settings(conn)
    finally:
        conn.close()


def test_settings_saved(client, env, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    r = client.post("/settings", data={
        "library_dirs": f"{env['media']}\n{other}\n",
        "tmp_dir": str(env["cache"]),
        "recursive": "1",
    })
    assert r.status_code == 302
    s = _settings(env)
    assert s["library_dirs"] == [str(env["media"]), str(other)]
    assert s["recursive"] is True


def test_missing_dir_rejected(client, env):
    r = client.post("/settings", data={
        "library_dirs": str(env["media"]) + "\n/nope/absent",
        "tmp_dir": str(env["cache"]),
    })
    assert r.status_code == 400
    assert b"introuvable" in r.data
    assert _settings(env)["library_dirs"] == [str(env["media"])]


def test_unwritable_tmp_rejected(client, env, tmp_path, monkeypatch):
    if tmp_path.stat().st_uid == 0:
        # root ignore les permissions : on simule l'échec du probe
        probe = env["cache"] / ".dovi_web_write_test"
        real_touch = type(probe).touch
        monkeypatch.setattr(type(probe), "touch",
                            lambda self, *a, **k: (_ for _ in ()).throw(OSError("ro")))
    else:
        env["cache"].chmod(0o555)
    try:
        r = client.post("/settings", data={
            "library_dirs": str(env["media"]),
            "tmp_dir": str(env["cache"]),
        })
    finally:
        if tmp_path.stat().st_uid != 0:
            env["cache"].chmod(0o755)
    assert r.status_code == 400
