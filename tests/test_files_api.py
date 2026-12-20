def test_convert_refused_without_scan(client, env):
    f = env["media"] / "a.mkv"
    f.write_text("mel")
    r = client.post("/api/jobs", json={"kind": "convert", "path": str(f)})
    assert r.status_code == 400
    assert "scanner" in r.get_json()["error"]


def test_scan_job_accepted_and_files_page(client, env):
    f = env["media"] / "a.mkv"
    f.write_text("mel")
    html = client.get("/files").get_data(as_text=True)
    assert "jamais scanné" in html
    r = client.post("/api/jobs", json={"kind": "scan", "path": str(f)})
    assert r.status_code == 202
    job_id = r.get_json()["id"]
    assert client.get(f"/api/jobs/{job_id}").get_json()["state"] == "queued"


def test_path_outside_library_rejected(client, tmp_path):
    outside = tmp_path / "elsewhere.mkv"
    outside.write_text("mel")
    r = client.post("/api/jobs", json={"kind": "scan", "path": str(outside)})
    assert r.status_code == 400
    assert client.post("/api/jobs", json={"kind": "boom", "path": "x"}).status_code == 400
