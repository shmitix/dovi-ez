def test_pages_answer(client):
    assert client.get("/").status_code == 302
    assert client.get("/files").status_code == 200
    assert client.get("/settings").status_code == 200
    assert client.get("/logs").status_code == 200
    assert client.get("/api/jobs/999").status_code == 404
