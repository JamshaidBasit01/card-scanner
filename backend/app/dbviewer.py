"""Read-only database inspector used by the Database page."""
import re
import time
from datetime import date, datetime
from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from .database import engine

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|grant|revoke|vacuum|copy|call|exec|execute|merge)\b", re.I)


def _cell(v: Any) -> Any:
    if isinstance(v, (datetime, date)):
        return v.isoformat(sep=" ", timespec="seconds") if isinstance(v, datetime) else v.isoformat()
    if isinstance(v, (bytes, bytearray)):
        return f"<{len(v)} bytes>"
    v = jsonable_encoder(v)
    if isinstance(v, str) and len(v) > 400:
        return v[:400] + "…"
    return v


def overview(db: Session, row_limit: int = 50) -> dict:
    insp = inspect(engine)
    tables = []
    for name in sorted(insp.get_table_names()):
        cols = [c["name"] for c in insp.get_columns(name)]
        count = db.execute(text(f'SELECT COUNT(*) FROM "{name}"')).scalar() or 0
        rows = db.execute(text(f'SELECT * FROM "{name}" ORDER BY 1 DESC LIMIT :n'), {"n": row_limit}).all()
        tables.append({"name": name, "count": count, "columns": cols, "rows": [[_cell(v) for v in r] for r in rows]})
    url = make_url(str(engine.url))
    return {
        "engine": url.get_backend_name(),
        "database": url.render_as_string(hide_password=True),
        "tables": tables,
    }


def run_readonly(db: Session, sql: str, limit: int = 200) -> dict:
    s = sql.strip().rstrip(";").strip()
    if ";" in s or not re.match(r"^(select|with)\b", s, re.I) or FORBIDDEN.search(s):
        raise ValueError("Only a single read-only SELECT query is allowed.")
    conn = db.connection()
    backend = engine.url.get_backend_name()
    started = time.perf_counter()
    error: Exception | None = None
    cols: list = []
    rows: list = []
    try:
        if backend == "sqlite":
            conn.exec_driver_sql("PRAGMA query_only = ON")
        elif backend == "postgresql":
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        result = conn.exec_driver_sql(s)
        cols = list(result.keys())
        rows = result.fetchmany(limit + 1)
    except Exception as exc:  # bad SQL etc. - report it, but ALWAYS restore the connection below
        error = exc
    finally:
        if backend == "sqlite":  # must run while the connection is still checked out
            try:
                conn.exec_driver_sql("PRAGMA query_only = OFF")
            except Exception:
                pass
        db.rollback()
    if error is not None:
        raise ValueError(str(getattr(error, "orig", error))) from error
    return {
        "columns": cols,
        "rows": [[_cell(v) for v in r] for r in rows[:limit]],
        "truncated": len(rows) > limit,
        "ms": round((time.perf_counter() - started) * 1000, 1),
    }
