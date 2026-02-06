import re

DANGEROUS_SQL = re.compile(
    r"\b(DELETE|UPDATE|INSERT|DROP|TRUNCATE|ALTER|CREATE|REPLACE|VACUUM|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)

def is_safe_sql(sql: str) -> tuple[bool, str]:
    s = (sql or "").strip().strip(";")
    if not s:
        return False, "Empty SQL."
    if not re.match(r"^(SELECT|WITH)\b", s, flags=re.IGNORECASE):
        return False, "Only SELECT queries are allowed."
    if DANGEROUS_SQL.search(s):
        return False, "Dangerous operation detected (DDL/DML is not allowed)."
    return True, "OK"
