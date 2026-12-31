import json, os, tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sandbox = tempfile.TemporaryDirectory()
os.environ["BOARD_DB"] = str(Path(sandbox.name) / "test.db")
from main import app

client = TestClient(app)


def register(name):
    r = client.post(
        "/api/auth/register", json={"name": name, "password": "test-only-password"}
    )
    assert r.is_success
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def accounts():
    return register("user1"), register("user2")


cases = [
    json.loads(s)
    for s in Path("tests/cases.jsonl").read_text(encoding="utf8").splitlines()
]


@pytest.mark.parametrize("case", cases, ids=[x["name"] for x in cases])
def test_boundary(accounts, case):
    a, b = accounts
    body = case["body"]
    r = client.post("/api/tasks", headers=a, json=body)
    assert r.status_code == 201
    task = r.json()
    url = "/api/tasks/" + str(task["id"])
    assert task["title"] == body["title"].strip()
    if case["action"] == "isolate":
        assert task not in client.get("/api/tasks", headers=b).json()
        assert client.delete(url, headers=b).status_code == 404
        assert client.put(url, headers=b, json=body).status_code == 404
    if case["action"] == "move":
        updated = {**body, "stage": "Done" if body["stage"] != "Done" else "Backlog"}
        assert (
            client.put(url, headers=a, json=updated).json()["stage"] == updated["stage"]
        )
    if case["action"] == "rename":
        assert (
            client.put(url, headers=a, json={**body, "title": "Revised"}).json()[
                "title"
            ]
            == "Revised"
        )
    if case["action"] == "validate":
        assert (
            client.put(url, headers=a, json={**body, "owner": "user2"}).status_code
            == 422
        )
        assert (
            client.put(url, headers=a, json={**body, "title": " "}).status_code == 422
        )
    assert client.delete(url, headers=a).status_code == 200
    assert client.delete(url, headers=a).status_code == 404


def test_auth():
    auth = register("qa_account")
    creds = {"name": "qa_account", "password": "test-only-password"}
    assert client.post("/api/auth/register", json=creds).status_code == 409
    assert client.post("/api/auth/login", json=creds).is_success
    assert (
        client.post(
            "/api/auth/login", json={**creds, "password": "not-the-right-one"}
        ).status_code
        == 401
    )
    assert client.get("/api/tasks", headers=auth).is_success
    assert client.post("/api/logout", headers=auth).is_success
    assert client.get("/api/tasks", headers=auth).status_code == 401
    assert client.get("/api/tasks").status_code == 401
