import sqlite3
import os

DB_PATH = "data/argo.db"

def get_conn():
    os.makedirs("data", exist_ok=True)
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS profiles (
        profile_id TEXT PRIMARY KEY,
        float_id TEXT,
        cycle_number INTEGER,
        date TEXT,
        latitude REAL,
        longitude REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        profile_id TEXT,
        pressure REAL,
        temperature REAL,
        salinity REAL,
        FOREIGN KEY(profile_id) REFERENCES profiles(profile_id)
    )
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_profiles_float ON profiles(float_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_profiles_date ON profiles(date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_profiles_latlon ON profiles(latitude, longitude)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_meas_profile ON measurements(profile_id)")

    conn.commit()
    conn.close()
