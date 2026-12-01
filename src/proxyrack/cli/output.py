import json
from collections.abc import Callable
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()
err_console = Console(stderr=True)


def print_json(data: Any) -> None:
    console.print_json(json.dumps(data, default=str))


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
