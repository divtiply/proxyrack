import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

console = Console()
err_console = Console(stderr=True)


def _jsonable(data: Any) -> Any:
    if isinstance(data, BaseModel):
        return data.model_dump(by_alias=True, mode="json")
    if isinstance(data, list):
        return [_jsonable(item) for item in data]
    return data


def print_json(data: Any) -> None:
    console.print_json(json.dumps(_jsonable(data), default=str))


def print_raw(value: Any) -> None:
    console.print(str(value), soft_wrap=True, markup=False)


def mask_secret(value: str) -> str:
    if len(value) <= 4:
        return "…"
    return value[:4] + "…"


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def format_params(params: dict) -> str | None:
    if not params:
        return None
    return " ".join(f"{key}={value}" for key, value in params.items())


def format_timestamp(value: int | str | None) -> str | None:
    """Render an expiry moment (unix seconds or ISO string) as local time.

    A naive ISO string is treated as UTC. A string the API returns in an
    unparseable format is passed through as-is.
    """
    if value is None:
        return None
    if isinstance(value, str):
        try:
            moment = datetime.fromisoformat(value)
        except ValueError:
            return value
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
    else:
        moment = datetime.fromtimestamp(value, tz=UTC)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def print_table(
    title: str,
    columns: list[tuple[str, Callable[[Any], Any]]],
    rows: list[Any],
    section_of: Callable[[Any], str | None] | None = None,
) -> None:
    table = Table(title=title)
    for header, _ in columns:
        table.add_column(header)
    previous_section = None
    for index, row in enumerate(rows):
        if section_of is not None:
            section = section_of(row)
            if section != previous_section:
                if index > 0:
                    table.add_section()
                previous_section = section
        table.add_row(*(_cell(getter(row)) for _, getter in columns))
    console.print(table)
