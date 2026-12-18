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
review_app = typer.Typer(help="Review queue commands")
export_app = typer.Typer(help="Export commands")
llm_app = typer.Typer(help="LLM commands")
app.add_typer(db_app, name="db")
app.add_typer(intake_app, name="intake")
app.add_typer(review_app, name="review")
app.add_typer(export_app, name="export")
app.add_typer(llm_app, name="llm")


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
        None, "--local-pdf", help="Path to a locally saved PDF; replaces source_urls"
    ),
    resume_run_key: str | None = typer.Option(
        None, "--resume", help="Resume a paused/completed run by run_key"
    ),
    token_budget: int | None = typer.Option(None, "--token-budget"),
    translation: str | None = typer.Option(None, "--translation", help="on|off"),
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

    te: bool | None = None
    if translation is not None:
        if translation not in ("on", "off"):
            typer.echo("--translation must be on|off", err=True)
            raise typer.Exit(code=2)
        te = translation == "on"

    summary = run_research(
        sc, Path(storage_dir), batch_label=batch,
        resume_run_key=resume_run_key, token_budget=token_budget,
        translation_enabled=te,
    )
    typer.echo(json.dumps({"batch": batch, **summary}, ensure_ascii=False))


@intake_app.command("status")
def intake_status(
    run_key: str = typer.Option(..., "--run-key", help="run_key"),
) -> None:
    """Show run status and job counters."""
    from intake.pipeline import runs

    engine = get_engine()
    run = runs.get_run(engine, run_key)
    if run is None:
        typer.echo(f"run not found: {run_key}", err=True)
        raise typer.Exit(code=1)
    jobs = runs.list_jobs(engine, run_key)
    out = {
        "run": run,
        "jobs": {
            "total": len(jobs),
            "completed": sum(1 for j in jobs if j["status"] == "completed"),
            "paused": sum(1 for j in jobs if j["status"] == "paused"),
            "failed": sum(1 for j in jobs if j["status"] == "failed"),
            "active": sum(1 for j in jobs if j["status"] in ("pending", "in_progress")),
        },
    }
    typer.echo(json.dumps(out, ensure_ascii=False, default=str))


@review_app.command("list")
def review_list(
    status: str = typer.Option("open", "--status", help="open|resolved|rejected"),
) -> None:
    """List review items."""
    from intake.review.queue import list_open

    rows = list_open(get_engine(), status=status)
    typer.echo(json.dumps(rows, ensure_ascii=False, default=str))


@review_app.command("resolve")
def review_resolve(
    review_key: str = typer.Argument(..., help="review_key"),
    decision: str = typer.Option(..., "--decision", help="accept|reject|edit"),
    notes: str = typer.Option("", "--notes"),
) -> None:
    """Resolve a review item."""
    from intake.review.queue import resolve_review

    try:
        ok = resolve_review(get_engine(), review_key, decision, notes)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2)
    if not ok:
        typer.echo(f"review item not found or not open: {review_key}", err=True)
        raise typer.Exit(code=1)
    typer.echo("resolved")


@export_app.command("csv")
def export_csv_cmd(
    run_key: str | None = typer.Option(None, "--run-key"),
    out: str = typer.Option("./out", "--out"),
) -> None:
    """Export CSV package from intake views and validate it."""
    from intake.export.csv_export import export_csv as do_export

    try:
        counts = do_export(Path(out), run_key=run_key)
    except Exception as exc:
        typer.echo(f"export failed: {exc}", err=True)
        raise typer.Exit(code=1)
    typer.echo(json.dumps(counts, ensure_ascii=False))


@llm_app.command("stats")
def llm_stats(
    run_key: str = typer.Option(..., "--run-key", help="run_key"),
) -> None:
    """Aggregate llm_call rows for a run."""
    from sqlalchemy import text

    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT provider, model, count(*) AS calls, "
                "coalesce(sum(tokens_in),0) AS tokens_in, "
                "coalesce(sum(tokens_out),0) AS tokens_out, "
                "coalesce(avg(latency_ms),0) AS avg_latency_ms "
                "FROM intake.llm_call WHERE run_key = :rk "
                "GROUP BY provider, model ORDER BY provider, model"
            ),
            {"rk": run_key},
        ).mappings().all()
    typer.echo(json.dumps([dict(r) for r in rows], ensure_ascii=False, default=str))

@intake_app.command("search")
def intake_search(
    query: str = typer.Option(..., "--query", help="FTS query"),
    limit: int = typer.Option(10, "--limit"),
) -> None:
    """Full-text search over document_chunk."""
    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT chunk_key, document_key, page_from, page_to, "
                "ts_rank(search_tsv, plainto_tsquery('simple', :q)) AS rank "
                "FROM intake.document_chunk "
                "WHERE search_tsv @@ plainto_tsquery('simple', :q) "
                "ORDER BY rank DESC LIMIT :l"
            ),
            {"q": query, "l": limit},
        ).mappings().all()
    typer.echo(json.dumps([dict(r) for r in rows], ensure_ascii=False, default=str))