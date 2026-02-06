import sqlite3
from pathlib import Path
import pandas as pd

from agent.seed import seed_if_needed
from agent.safety import is_safe_sql

DEFAULT_ROW_LIMIT = 200

def ensure_db(db_path: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    seed_if_needed(db_path)

def run_readonly_query(db_path: str, sql: str, params: tuple = ()) -> pd.DataFrame:
    ok, reason = is_safe_sql(sql)
    if not ok:
        raise ValueError(f"Unsafe SQL blocked: {reason}")

    lowered = sql.lower()
    if "limit" not in lowered:
        sql = sql.rstrip().rstrip(";") + f" LIMIT {DEFAULT_ROW_LIMIT};"

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        df = pd.read_sql_query(sql, conn, params=params)
    return df

def get_schema_summary(db_path: str) -> dict:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;").fetchall()
        out = {}
        for (t,) in tables:
            cols = cur.execute(f"PRAGMA table_info({t});").fetchall()
            out[t] = [{"name": c[1], "type": c[2]} for c in cols]
        return out

def get_table_stats(db_path: str) -> dict:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;").fetchall()]
        rows = []
        total = 0
        for t in tables:
            cnt = cur.execute(f"SELECT COUNT(*) FROM {t};").fetchone()[0]
            total += cnt
            rows.append({"table": t, "rows": cnt})
        return {"total_rows": total, "tables": rows}

def get_sample_queries() -> list[str]:
    return [
        "SELECT status, COUNT(*) AS cnt FROM orders GROUP BY status ORDER BY cnt DESC;",
        "SELECT product, ROUND(SUM(total_amount), 2) AS revenue FROM orders GROUP BY product ORDER BY revenue DESC LIMIT 10;",
        "SELECT customer_city, COUNT(*) AS orders FROM orders GROUP BY customer_city ORDER BY orders DESC LIMIT 10;",
        "SELECT order_date, ROUND(SUM(total_amount), 2) AS revenue FROM orders GROUP BY order_date ORDER BY order_date ASC LIMIT 30;",
        "SELECT payment_method, ROUND(AVG(total_amount), 2) AS avg_order FROM orders GROUP BY payment_method ORDER BY avg_order DESC;",
    ]
