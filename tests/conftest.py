from pathlib import Path

import pytest

from dovi_web import store
from dovi_web.web import create_app

FAKE = Path(__file__).parent / "fake_dovi.py"


@pytest.fixture
def env(tmp_path, monkeypatch):
    media = tmp_path / "media"
    cache = tmp_path / "cache"
    data = tmp_path / "data"
    for d in (media, cache, data):
        d.mkdir()
    fake_log = tmp_path / "fake.log"
    monkeypatch.setenv("FAKE_LOG", str(fake_log))
    store.init_db(data / "dovi_web.db")
    conn = store.connect(data / "dovi_web.db")
    store.set_settings(conn, library_dirs=[str(media)],
                       tmp_dir=str(cache), recursive=True)
    conn.close()
    return {"media": media, "cache": cache, "data": data,
            "fake_log": fake_log, "script": FAKE}


@pytest.fixture
def client(env):
    app = create_app(env["data"], env["script"], start_worker=False)
    app.config.update(TESTING=True)
    conn = store.connect(env["data"] / "dovi_web.db")
    store.set_settings(conn, library_dirs=[str(env["media"])],
                       tmp_dir=str(env["cache"]), recursive=True)
    conn.close()
    with app.test_client() as c:
        yield c
