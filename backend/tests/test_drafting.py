import time, json, httpx, pytest
from fastapi.testclient import TestClient
from app import drafting as d, inference, main
from app.retrieval import rank


@pytest.fixture
def scenario(monkeypatch):
    main.requests.clear()
    monkeypatch.setattr(d, "engine", d.Engine())
    monkeypatch.setattr(d, "ready", lambda: True)
    monkeypatch.setattr(
        d,
        "run",
        lambda p, c: dict(
            raw=json.dumps(dict(question=p["options"][0])),
            usage=dict(prompt_tokens=10, completion_tokens=3),
        ),
    )
    with TestClient(main.app) as client:
        demo = client.post("/api/demo").json()
        client.headers["Authorization"] = "Bearer " + demo["token"]
        path = "/api/projects/" + demo["project"]
        sources = [
            x["chunk_id"]
            for x in client.get(path + "/summary").json()["findings"][0]["evidence"]
        ]
        yield client, path, dict(sources=sources, assisted=True)


def test_cache_auth_and_revocation(scenario, monkeypatch):
    client, path, payload = scenario
    url = path + "/rfis"
    draft = client.post(url, json=payload).json()
    assert draft["generation"]["mode"] == "live"
    assert client.post(url, json=payload).json()["generation"]["mode"] == "cached"
    assert client.post(url, json=dict(assisted=True)).status_code == 422
    assert client.get("/api/inference/metrics").status_code == 404
    monkeypatch.setenv("SITECLAUSE_METRICS_TOKEN", "test")
    data = client.get(
        "/api/inference/metrics", headers={"Authorization": "Bearer test"}
    ).json()
    assert data["counts"]["attempts"] == 1 and "column" not in str(data)
    assert client.patch(
        url + "/" + draft["id"], json=dict(status="Review", version=1)
    ).is_success
    assert client.delete(
        path + "/documents/" + draft["evidence"][0]["document_id"]
    ).is_success
    assert (
        client.patch(
            url + "/" + draft["id"], json=dict(status="Approved", version=2)
        ).status_code
        == 409
    )
    other = client.post("/api/demo").json()
    assert (
        client.post(
            "/api/projects/" + other["project"] + "/rfis",
            json=payload,
            headers={"Authorization": "Bearer " + other["token"]},
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "raw",
    ["", "{", "{}", '{"question":"Use 9000 psi."}', '{"question":"Approve","page":42}'],
)
def test_invalid(scenario, monkeypatch, raw):
    client, path, payload = scenario
    monkeypatch.setattr(
        d,
        "run",
        lambda p, c: dict(raw=raw, usage=dict(prompt_tokens=1, completion_tokens=1)),
    )
    draft = client.post(path + "/rfis", json=payload).json()
    assert draft["generation"]["mode"] == "fallback" and "finding" not in draft


@pytest.mark.parametrize(
    "field",
    [
        "quote",
        "revision",
        "document_id",
        "page_or_section",
        "unit",
        "low",
        "classification",
    ],
)
def test_changed(scenario, field):
    client, path, payload = scenario
    draft = client.post(path + "/rfis", json=payload).json()
    finding = draft["finding"]
    ref = finding["citations"][0]
    if field in ["unit", "low"]:
        ref["requirement"][field] = 888 if field == "low" else "mm"
    elif field == "classification":
        finding[field] = "Approved"
    else:
        ref[field] = "fake"
    with main.connect() as c, pytest.raises(ValueError):
        d.verify(main.pair(c, {"id": path.split("/")[-1]}, payload["sources"]), finding)


@pytest.mark.parametrize("status", [429, 500, 401, 403])
def test_retry(status, monkeypatch):
    monkeypatch.setattr(inference.time, "sleep", lambda x: None)
    calls = []

    def respond(req):
        calls.append(1)
        return httpx.Response(status)

    with httpx.Client(transport=httpx.MockTransport(respond)) as c:
        assert inference.send(c, "https://example.invalid", {}).status_code == status
    assert len(calls) == (3 if status in [429, 500] else 1)


def test_limits(scenario, monkeypatch):
    client, path, payload = scenario

    def timeout(*a):
        raise TimeoutError

    monkeypatch.setattr(d, "run", timeout)
    for i in range(4):
        t = client.post(path + "/rfis", json=payload).json()["generation"]
        assert t["reason"] == ("timeout" if i < 3 else "busy or limited")
    assert d.engine.until > time.monotonic()
    monkeypatch.setattr(main, "cloud", True)
    assert (
        client.post(
            path + "/upload", files={"file": ("private.txt", "fiction")}
        ).status_code
        == 403
    )


def test_revision_dedup():
    rows = [
        dict(
            id=i,
            document_id="doc",
            revision=r,
            text="beam width",
            page_or_section="2",
            section="x",
            file_name="a",
        )
        for i, r in enumerate("AAB")
    ]
    assert [r["revision"] for r in rank(rows, "beam")[0]] == ["A", "B"]
