import fitz
from fastapi.testclient import TestClient
from app.main import app
from app import workflow
from app.retrieval import search
import pytest


@pytest.fixture
def client():
    with TestClient(app) as c:
        session = c.post("/api/demo").json()
        c.headers["Authorization"] = "Bearer " + session["token"]
        c.base = "/api/projects/" + session["project"]
        yield c


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_demo_summary_is_project_scoped(client):
    assert client.get(client.base + "/summary").json()["passages"] == 3
    assert client.get("/api/projects/other/summary").status_code == 404
    with TestClient(app) as other:
        assert other.get(client.base + "/summary").status_code == 401
        token = other.post("/api/demo").json()["token"]
        assert (
            other.get(
                client.base + "/summary", headers={"Authorization": "Bearer " + token}
            ).status_code
            == 404
        )


def test_rfi_approval_is_explicit(client):
    p = client.base
    f = client.get(p + "/summary").json()["findings"][0]
    r = client.post(
        p + "/rfis", json={"sources": [x["chunk_id"] for x in f["evidence"]]}
    ).json()
    url = p + "/rfis/" + r["id"]
    assert (
        client.patch(url, json={"version": 1, "status": "Approved"}).status_code == 409
    )
    assert client.patch(url, json={"version": 1, "status": "Review"}).is_success
    assert (
        client.patch(url, json={"version": 1, "status": "Approved"}).status_code == 409
    )
    assert (
        client.patch(url, json={"version": 2, "status": "Approved"}).json()["status"]
        == "Approved"
    )
    pdf = fitz.open(stream=client.get(url + "/export.pdf").content, filetype="pdf")
    assert "Approved" in pdf[0].get_text()
    assert client.get(p + "/summary").json()["rfis"][0]["status"] == "Approved"


def test_unseen(client):
    p = (
        "/api/projects/"
        + client.post("/api/projects", json={"name": "Park"}).json()["id"]
    )
    for name, value in [("drawing", 6000), ("spec", 7000)]:
        files = {"file": (name + ".txt", f"South slab concrete {value} psi")}
        assert client.post(p + "/upload", files=files).json()["status"] == "indexed"
        assert client.post(p + "/upload", files=files).json()["status"] == "duplicate"
    assert client.get(p + "/summary").json()["findings"][0]["conflict"]
    result = client.post(p + "/ask", json={"question": "South slab"}).json()
    assert len(result["evidence"]) == 2
    assert client.delete(
        p + "/documents/" + result["evidence"][0]["document_id"]
    ).is_success
    assert (
        len(client.post(p + "/ask", json={"question": "South slab"}).json()["evidence"])
        == 1
    )
    assert (
        client.post(p + "/upload", files={"file": ("oops.exe", "bad")}).status_code
        == 415
    )


def test_auth():
    c = TestClient(app)
    b = dict(email="test@example.org", password="abcdefghijk", role="Administrator")
    t = c.post("/api/auth/register", json=b).json()["token"]
    c.headers["Authorization"] = "Bearer " + t
    assert c.get("/api/projects").json() == []
    c.post("/api/auth/logout")
    assert c.get("/api/projects").status_code == 401
    assert c.post("/api/auth/login", json=b).is_success


def test_bad_quote(client, monkeypatch):
    monkeypatch.setattr(
        workflow,
        "generate",
        lambda *a: ({"source": 1, "quote": "imaginary specifications"}, {}),
    )
    result = client.post(
        client.base + "/ask", json={"question": "concrete", "live": True}
    ).json()
    assert "imaginary" not in result["answer"] and "invalid" in result["provider"]


@pytest.mark.parametrize("mode", ["vector", "hybrid", "hybrid_rerank"])
def test_vector(client, mode, monkeypatch):
    from app.db import connect
    from app import retrieval

    pid = client.base.split("/")[-1]
    with connect() as c:
        c.execute("UPDATE chunks SET embedding='[1,0]' WHERE project_id=?", (pid,))
    monkeypatch.setattr(retrieval, "embed", lambda x: ([[1, 0]], {}))
    assert search(pid, "strength", mode=mode)[1]["mode"] == mode
