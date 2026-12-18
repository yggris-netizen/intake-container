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
app.add_typer(db_app, name="db")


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