import json

from proxyrack_cli.account import AccountClient


def make_client() -> AccountClient:
    return AccountClient("account-user", "key-123")


def test_auth_headers_sent(httpx2_mock):
    route = httpx2_mock.get("https://app.proxyrack.com/api/u/sub-users").respond(json=[])
    with make_client() as client:
        client.list_sub_users()
    request = route.calls.last.request
    assert request.headers["X-AUTH-USERNAME"] == "account-user"
    assert request.headers["X-AUTH-API-KEY"] == "key-123"


def test_create_sub_user_sends_documented_fields(httpx2_mock):
    route = httpx2_mock.post("https://app.proxyrack.com/api/u/sub-users").respond(
        json={"username": "newbie"}
    )
    with make_client() as client:
        client.create_sub_user(email="a@b.c", first_name="A", last_name="B", password="pw")
    body = json.loads(route.calls.last.request.read())
    assert body == {
        "email": "a@b.c",
        "first_name": "A",
        "last_name": "B",
        "password": "pw",
    }


def test_update_sub_user_omits_none_fields(httpx2_mock):
    route = httpx2_mock.patch("https://app.proxyrack.com/api/u/sub-users/bob").respond(
        json={"username": "bob"}
    )
    with make_client() as client:
        client.update_sub_user("bob", email="new@b.c")
    body = json.loads(route.calls.last.request.read())
    assert body == {"email": "new@b.c"}


def test_delete_sub_user_uses_delete_method(httpx2_mock):
    route = httpx2_mock.delete("https://app.proxyrack.com/api/u/sub-users/bob").respond(json={})
    with make_client() as client:
        client.delete_sub_user("bob")
    assert route.calls.last.request.method == "DELETE"


def test_add_shared_access_without_speed_omits_field(httpx2_mock):
    route = httpx2_mock.post("https://app.proxyrack.com/api/u/sub-users/bob/access/add").respond(
        json={"ok": True}
    )
    with make_client() as client:
        client.add_shared_access("bob", service_id="s-1", units=5)
    body = json.loads(route.calls.last.request.read())
    assert body == {"service_id": "s-1", "units": 5}


def test_add_shared_access_with_speed(httpx2_mock):
    route = httpx2_mock.post("https://app.proxyrack.com/api/u/sub-users/bob/access/add").respond(
        json={"ok": True}
    )
    with make_client() as client:
        client.add_shared_access("bob", service_id="s-1", units=5, speed=10)
    body = json.loads(route.calls.last.request.read())
    assert body == {"service_id": "s-1", "units": 5, "speed": 10}


def test_remove_shared_access(httpx2_mock):
    route = httpx2_mock.post("https://app.proxyrack.com/api/u/sub-users/bob/access/delete").respond(
        json={"ok": True}
    )
    with make_client() as client:
        client.remove_shared_access("bob", service_id="s-1")
    body = json.loads(route.calls.last.request.read())
    assert body == {"service_id": "s-1"}
