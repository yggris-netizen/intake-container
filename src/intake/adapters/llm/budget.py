from sqlalchemy import text
from sqlalchemy.engine import Engine


class BudgetExceeded(Exception):
    pass


class TokenBudget:
    def __init__(self, engine: Engine, run_key: str):
        self.engine = engine
        self.run_key = run_key

    def remaining(self) -> int | None:
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT token_budget, tokens_used FROM intake.run WHERE run_key = :rk"),
                {"rk": self.run_key},
            ).one_or_none()
        if row is None or row[0] is None:
            return None
        return int(row[0]) - int(row[1])

    def charge(self, tokens: int) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text("UPDATE intake.run SET tokens_used = tokens_used + :t, "
                     "updated_at = now() WHERE run_key = :rk"),
                {"t": int(tokens), "rk": self.run_key},
            )
            row = conn.execute(
                text("SELECT token_budget, tokens_used FROM intake.run WHERE run_key = :rk"),
                {"rk": self.run_key},
            ).one()
        budget, used = row
        if budget is not None and int(used) > int(budget):
            raise BudgetExceeded(f"token budget exceeded: {used} > {budget}")