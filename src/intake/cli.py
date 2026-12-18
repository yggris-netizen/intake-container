import json
from pathlib import Path

import typer
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from intake import __version__
from intake.config import get_settings
from intake.db.session import get_engine
from intake.observability.logging import configure_logging

app = typer.Typer(help="MedTech Intake Container CLI")
db_app = typer.Typer(help="Database commands")
intake_app = typer.Typer(help="Intake pipeline commands")
app.add_typer(db_app, name="db")
app.add_typer(intake_app, name="intake")


@app.callback()
def _root() -> None:
    configure_logging(get_settings().log_level)


@app.command()
def version() -> None:
    """Print CLI version."""
    typer.echo(__version__)


@db_app.command("migrate")
def db_migrate() -> None:
    """Apply Alembic migrations."""
    command.upgrade(Config("alembic.ini"), "head")
    typer.echo("Migrations applied.")


@db_app.command("health")
def db_health() -> None:
    """Check database connectivity."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        typer.echo(f"DB health: FAIL ({exc.__class__.__name__})")
        raise typer.Exit(code=1)
    typer.echo("DB health: OK")


@intake_app.command("run")
def intake_run(
    scope: str = typer.Option(..., "--scope", help="JSON scope (RunScope)"),
    batch: str = typer.Option(..., "--batch", help="Batch label"),
    storage_dir: str = typer.Option("var/storage", "--storage-dir"),
    local_pdf: str | None = typer.Option(
        None, "--local-pdf",
        help="Path to a locally saved PDF; replaces source_urls",
    ),
) -> None:
    """Run the vertical slice on scope.source_urls."""
    from intake.domain.schemas import RunScope
    from intake.pipeline.orchestrator import run_research

    try:
        payload = json.loads(scope)
        sc = RunScope(**payload)
    except Exception as exc:
        typer.echo(f"Invalid --scope: {exc}", err=True)
        raise typer.Exit(code=2)

    if local_pdf:
        p = Path(local_pdf).resolve()
        if not p.is_file():
            typer.echo(f"--local-pdf not found: {p}", err=True)
            raise typer.Exit(code=2)
        sc = sc.model_copy(update={"source_urls": [p.as_uri()]})

    summary = run_research(sc, Path(storage_dir))
    typer.echo(json.dumps({"batch": batch, **summary}, ensure_ascii=False))