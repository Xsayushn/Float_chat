import requests
import re

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"

SCHEMA_TEXT = """
SQLite DB schema:

TABLE profiles(
  profile_id TEXT PRIMARY KEY,
  float_id TEXT,
  cycle_number INTEGER,
  date TEXT (YYYY-MM-DD),
  latitude REAL,
  longitude REAL
)

TABLE measurements(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id TEXT,
  pressure REAL,
  temperature REAL,
  salinity REAL
)

IMPORTANT RULES:
- Output ONLY SQLite SQL. No markdown, no explanation.
- NEVER use SELECT *.
- Always LIMIT 200 unless user explicitly asks full export.
- If joining profiles + measurements:
  Use aliases p and m.
  Rename duplicate columns using AS.
  Example columns:
    p.profile_id AS profile_id,
    p.float_id AS float_id,
    p.date AS date,
    p.latitude AS latitude,
    p.longitude AS longitude,
    m.id AS meas_id,
    m.pressure AS pressure,
    m.temperature AS temperature,
    m.salinity AS salinity
"""

def ollama_generate_sql(user_query: str, rag_context: str = "") -> str:
    prompt = f"""
You are an expert ARGO ocean data SQL generator.

{SCHEMA_TEXT}

Relevant context from vector search:
{rag_context}

User query:
{user_query}

Return SQL now:
""".strip()

    payload = {"model": MODEL, "prompt": prompt, "stream": False}
    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    sql = r.json().get("response", "").strip()

    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql

def sanitize_sql(sql: str) -> str:
    """Prevent SELECT * and ensure LIMIT exists."""
    s = sql.strip().rstrip(";")

    # block dangerous queries
    bad = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "PRAGMA"]
    for b in bad:
        if re.search(rf"\b{b}\b", s, flags=re.IGNORECASE):
            raise ValueError(f"Blocked unsafe SQL keyword: {b}")

    # replace SELECT * if present (basic fix)
    if re.search(r"SELECT\s+\*", s, flags=re.IGNORECASE):
        # default safe select from profiles
        s = """
        SELECT profile_id, float_id, cycle_number, date, latitude, longitude
        FROM profiles
        LIMIT 200
        """.strip()

    # ensure limit
    if not re.search(r"\bLIMIT\b", s, flags=re.IGNORECASE):
        s = s + " LIMIT 200"

    return s + ";"
