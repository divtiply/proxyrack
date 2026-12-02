import json
from typing import Any, Self, TypeVar

import httpx2
from pydantic import BaseModel, ValidationError

from proxyrack.errors import ApiError, ProxyrackError

_DETAIL_KEYS = ("message", "error", "detail", "msg")

ModelT = TypeVar("ModelT", bound=BaseModel)


def unexpected_reply(raw: object) -> ProxyrackError:
    return ProxyrackError("unexpected API reply; run with --json to see the raw response", raw=raw)


def validated(raw: object, model: type[ModelT]) -> ModelT:
    """Validate a reply against a model, or fail cleanly carrying the raw payload."""
    try:
        return model.model_validate(raw)
    except ValidationError:
        raise unexpected_reply(raw) from None


def validated_list(raw: object, model: type[ModelT]) -> list[ModelT]:
    if not isinstance(raw, list):
        raise unexpected_reply(raw)
    try:
        return [model.model_validate(item) for item in raw]
    except ValidationError:
        raise unexpected_reply(raw) from None


def validated_shape(raw: object, shape: type) -> Any:
    if not isinstance(raw, shape):
        raise unexpected_reply(raw)
    return raw


class BaseClient:
    """Shared HTTP plumbing for both API surfaces."""

    def __init__(self, timeout: float = 30.0, verbose: bool = False):
        self._timeout = timeout
        self._verbose = verbose
        self._client = self._build_client()

    def _build_client(self) -> httpx2.Client:
        raise NotImplementedError

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _log(self, method: str, url: str) -> None:
        if not self._verbose:
            return
        from rich.console import Console

        Console(stderr=True).print(f"[dim]-> {method} {url}[/dim]")

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        self._log(method, url)
        response = self._client.request(method, url, timeout=self._timeout, **kwargs)
        return self._handle_response(response)

    def _handle_response(self, response: httpx2.Response) -> Any:
        if response.status_code >= 400:
            raise _api_error(response)
        if "json" in response.headers.get("content-type", ""):
            return response.json()
        text = response.text.strip()
        try:
            return json.loads(text)
        except ValueError:
            return text


def _api_error(response: httpx2.Response) -> ApiError:
    detail: str | None = None
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        for key in _DETAIL_KEYS:
            value = body.get(key)
            if value:
                detail = str(value)
                break
    if detail is None:
        detail = (response.text or "").strip()[:200] or response.reason_phrase
    return ApiError(response.status_code, detail, retry_after=response.headers.get("Retry-After"))
