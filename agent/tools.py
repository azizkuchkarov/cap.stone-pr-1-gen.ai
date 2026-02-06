import json
import os
import requests

from agent.db import run_readonly_query, get_schema_summary, get_table_stats
from agent.safety import is_safe_sql

def tool_get_schema_summary(db_path: str) -> dict:
    return get_schema_summary(db_path)

def tool_get_table_stats(db_path: str) -> dict:
    return get_table_stats(db_path)

def tool_run_sql_query(db_path: str, sql: str) -> dict:
    ok, reason = is_safe_sql(sql)
    if not ok:
        return {"ok": False, "error": f"Unsafe SQL blocked: {reason}"}

    try:
        df = run_readonly_query(db_path, sql)
        return {
            "ok": True,
            "columns": list(df.columns),
            "rows": df.head(50).to_dict(orient="records"),
            "row_count_returned": int(len(df)),
            "note": "Returned up to 50 rows preview (may be limited).",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}

def tool_create_github_issue(title: str, body: str) -> dict:
    token = os.getenv("GITHUB_TOKEN")
    repo = os.getenv("GITHUB_REPO")

    if not token or not repo:
        return {
            "ok": False,
            "error": "Missing GITHUB_TOKEN or GITHUB_REPO env vars. Add them locally or in Hugging Face Space Secrets."
        }

    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
    }
    payload = {"title": title[:200], "body": body}

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        if resp.status_code >= 300:
            return {"ok": False, "error": f"GitHub API error {resp.status_code}: {resp.text[:500]}"}
        data = resp.json()
        return {"ok": True, "issue_url": data.get("html_url"), "number": data.get("number")}
    except Exception as e:
        return {"ok": False, "error": str(e)}
