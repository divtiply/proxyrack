from typing import Annotated, Any

import typer

from proxyrack_cli.cli._options import (
    ApiKeyOption,
    JsonOption,
    UsernameOption,
    make_account_client,
)
from proxyrack_cli.cli.output import console, print_json, print_table
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.models import SubUser

app = typer.Typer(help="Manage sub-users (Account API)", no_args_is_help=True)
access_app = typer.Typer(help="Manage shared access for a sub-user", no_args_is_help=True)
app.add_typer(access_app, name="access")


def _extract_users(raw: Any) -> list:
    if isinstance(raw, dict):
        data = raw.get("data")
        users = data.get("sub_users") if isinstance(data, dict) else raw.get("sub_users")
        return list(users or [])
    return list(raw or [])


@app.command("list")
def list_cmd(
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List sub-users."""
    with make_account_client(username, api_key) as client:
        raw = client.list_sub_users()
    if json_output:
        print_json(raw)
        return
    users = [SubUser.model_validate(item) for item in _extract_users(raw)]
    print_table(
        "Sub-users",
        [
            ("Username", lambda u: u.username),
            ("Email", lambda u: u.email),
            ("First name", lambda u: u.first_name),
            ("Last name", lambda u: u.last_name),
        ],
        users,
    )


@app.command("create")
def create_cmd(
    email: Annotated[str, typer.Option("--email")],
    first_name: Annotated[str, typer.Option("--first-name")],
    last_name: Annotated[str, typer.Option("--last-name")],
    password: Annotated[str, typer.Option("--password")],
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Create a sub-user."""
    with make_account_client(username, api_key) as client:
        raw = client.create_sub_user(
            email=email, first_name=first_name, last_name=last_name, password=password
        )
    if json_output:
        print_json(raw)
        return
    user = SubUser.model_validate(raw) if isinstance(raw, dict) else None
    if user and user.username:
        console.print(f"[green]Created sub-user {user.username}.[/green]")
    else:
        console.print("[green]Sub-user created.[/green]")


@app.command("update")
def update_cmd(
    target: Annotated[str, typer.Argument(help="Sub-user username")],
    email: Annotated[str | None, typer.Option("--email")] = None,
    first_name: Annotated[str | None, typer.Option("--first-name")] = None,
    last_name: Annotated[str | None, typer.Option("--last-name")] = None,
    password: Annotated[str | None, typer.Option("--password")] = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Update a sub-user."""
    if all(value is None for value in (email, first_name, last_name, password)):
        raise ProxyrackError(
            "nothing to update: pass at least one of --email/--first-name/--last-name/--password"
        )
    with make_account_client(username, api_key) as client:
        raw = client.update_sub_user(
            target,
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=password,
        )
    if json_output:
        print_json(raw)
        return
    console.print(f"[green]Updated sub-user {target}.[/green]")


@app.command("delete")
def delete_cmd(
    target: Annotated[str, typer.Argument(help="Sub-user username")],
    yes: Annotated[bool, typer.Option("--yes", help="Skip confirmation")] = False,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Delete a sub-user."""
    if not yes:
        typer.confirm(f"Delete sub-user {target!r}?", abort=True)
    with make_account_client(username, api_key) as client:
        raw = client.delete_sub_user(target)
    if json_output:
        print_json(raw)
        return
    console.print(f"[green]Deleted sub-user {target}.[/green]")


@access_app.command("add")
def access_add_cmd(
    target: Annotated[str, typer.Argument(help="Sub-user username")],
    service_id: Annotated[str, typer.Option("--service-id", help="Service public ID, e.g. s-…")],
    units: Annotated[int, typer.Option("--units", help="Amount of units to share")],
    speed: Annotated[
        int | None,
        typer.Option(
            "--speed",
            help="Speed to share (required for non-data services, ignored for data services)",
        ),
    ] = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Grant a sub-user shared access to a service."""
    with make_account_client(username, api_key) as client:
        raw = client.add_shared_access(target, service_id=service_id, units=units, speed=speed)
    if json_output:
        print_json(raw)
        return
    console.print(f"[green]Shared access added for {target}.[/green]")


@access_app.command("remove")
def access_remove_cmd(
    target: Annotated[str, typer.Argument(help="Sub-user username")],
    service_id: Annotated[str, typer.Option("--service-id")],
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Revoke a sub-user's shared access to a service."""
    with make_account_client(username, api_key) as client:
        raw = client.remove_shared_access(target, service_id=service_id)
    if json_output:
        print_json(raw)
        return
    console.print(f"[green]Shared access removed for {target}.[/green]")
