"""Client for the Account API at app.proxyrack.com (sub-users and shared access)."""

from typing import Any

import httpx2

from proxyrack.base import BaseClient, unexpected_reply, validated, validated_list
from proxyrack.errors import ProxyrackError
from proxyrack.models import SubUser

ACCOUNT_BASE = "https://app.proxyrack.com"


def _unwrap_sub_users(raw: Any) -> list:
    if isinstance(raw, dict):
        data = raw.get("data")
        users = data.get("sub_users") if isinstance(data, dict) else raw.get("sub_users")
        return list(users or [])
    return list(raw or [])


class AccountClient(BaseClient):
    def __init__(
        self,
        username: str,
        api_key: str,
        *,
        base_url: str = ACCOUNT_BASE,
        timeout: float = 30.0,
        verbose: bool = False,
    ):
        self._account_username = username
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        super().__init__(timeout=timeout, verbose=verbose)

    def _build_client(self) -> httpx2.Client:
        return httpx2.Client(
            headers={
                "X-AUTH-USERNAME": self._account_username,
                "X-AUTH-API-KEY": self._api_key,
            }
        )

    def _url(self, path: str) -> str:
        return f"{self._base_url}{path}"

    def list_sub_users(self) -> list[SubUser]:
        raw = self._request("GET", self._url("/api/u/sub-users"))
        try:
            return validated_list(_unwrap_sub_users(raw), SubUser)
        except ProxyrackError:
            # The promise is the raw response: carry the envelope, not the unwrapped list.
            raise unexpected_reply(raw) from None

    def create_sub_user(
        self, *, email: str, first_name: str, last_name: str, password: str
    ) -> SubUser | None:
        raw = self._request(
            "POST",
            self._url("/api/u/sub-users"),
            json={
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "password": password,
            },
        )
        if not isinstance(raw, dict):
            return None
        return validated(raw, SubUser)

    def update_sub_user(
        self,
        username: str,
        *,
        email: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        password: str | None = None,
    ) -> Any:
        payload = {
            key: value
            for key, value in (
                ("email", email),
                ("first_name", first_name),
                ("last_name", last_name),
                ("password", password),
            )
            if value is not None
        }
        return self._request("PATCH", self._url(f"/api/u/sub-users/{username}"), json=payload)

    def delete_sub_user(self, username: str) -> Any:
        return self._request("DELETE", self._url(f"/api/u/sub-users/{username}"))

    def add_shared_access(
        self, username: str, *, service_id: str, units: int, speed: int | None = None
    ) -> Any:
        payload: dict[str, Any] = {"service_id": service_id, "units": units}
        if speed is not None:
            payload["speed"] = speed
        return self._request(
            "POST", self._url(f"/api/u/sub-users/{username}/access/add"), json=payload
        )

    def remove_shared_access(self, username: str, *, service_id: str) -> Any:
        return self._request(
            "POST",
            self._url(f"/api/u/sub-users/{username}/access/delete"),
            json={"service_id": service_id},
        )
