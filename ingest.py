import os
import xarray as xr
import pandas as pd
import numpy as np
from db import get_conn, init_db
import numpy as np

RAW_DIR = "data/argo_raw"

def _decode_platform(x):
    """Decode platform number safely + remove b'' style."""
    try:
        if isinstance(x, (bytes, bytearray)):
            return x.decode("utf-8", errors="ignore").strip()

        if hasattr(x, "tobytes"):
            s = x.tobytes().decode("utf-8", errors="ignore").strip()
            return s.replace("b'", "").replace("'", "").strip()
    except:
        pass

    s = str(x).strip()
    return s.replace("b'", "").replace("'", "").strip()


def _to_date(juld_val):
    """
    Handles both:
    - numeric ARGO JULD (days since 1950-01-01)
    - datetime-like strings (already real timestamps)
    """
    try:
        # If numeric -> ARGO standard
        if isinstance(juld_val, (int, float, np.number)) and not np.isnan(juld_val):
            return pd.to_datetime(juld_val, unit="D", origin="1950-01-01", errors="coerce")

        # If numpy scalar numeric
        if hasattr(juld_val, "dtype") and np.issubdtype(juld_val.dtype, np.number):
            if not np.isnan(juld_val):
                return pd.to_datetime(float(juld_val), unit="D", origin="1950-01-01", errors="coerce")

        # Otherwise parse as datetime string/timestamp
        return pd.to_datetime(juld_val, errors="coerce")

    except:
        return pd.NaT

def ingest_one_file(path: str, max_profiles=None):
    ds = xr.open_dataset(path)

    # Required vars
    platform = ds.get("PLATFORM_NUMBER", None)
    lat = ds.get("LATITUDE", None)
    lon = ds.get("LONGITUDE", None)
    juld = ds.get("JULD", None)

    # Optional vars
    cycle = ds.get("CYCLE_NUMBER", None)
    pres = ds.get("PRES", None)
    temp = ds.get("TEMP", None)
    psal = ds.get("PSAL", None)

    if platform is None or lat is None or lon is None or juld is None:
        ds.close()
        return 0, 0

    n_prof = int(ds.dims.get("N_PROF", 0))
    if n_prof == 0:
        ds.close()
        return 0, 0

    if max_profiles is not None:
        n_prof = min(n_prof, int(max_profiles))

    conn = get_conn()
    cur = conn.cursor()

    inserted_profiles = 0
    inserted_meas = 0

    for i in range(n_prof):
        float_id = _decode_platform(platform.values[i])

        cycle_number = -1
        if cycle is not None:
            try:
                cycle_number = int(cycle.values[i])
            except:
                cycle_number = -1

        try:
            latitude = float(lat.values[i])
            longitude = float(lon.values[i])
        except:
            continue

        date = _to_date(juld.values[i])
        if pd.isna(date):
            continue

        profile_id = f"{float_id}_{cycle_number}_{date.strftime('%Y%m%d')}_{i}"

        # Insert profile
        cur.execute("""
        INSERT OR IGNORE INTO profiles(profile_id, float_id, cycle_number, date, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            profile_id,
            float_id,
            cycle_number,
            date.strftime("%Y-%m-%d"),
            latitude,
            longitude
        ))
        inserted_profiles += 1

        # Insert measurements
        if pres is None or temp is None:
            continue

        try:
            pres_levels = pres.values[i, :]
            temp_levels = temp.values[i, :]
            psal_levels = psal.values[i, :] if psal is not None else None
        except:
            continue

        rows = []
        L = len(pres_levels)
        for k in range(L):
            p = pres_levels[k]
            t = temp_levels[k]
            s = psal_levels[k] if psal_levels is not None else None

            if np.isnan(p) or np.isnan(t):
                continue

            rows.append((
                profile_id,
                float(p),
                float(t),
                None if (s is None or np.isnan(s)) else float(s)
            ))

        if rows:
            cur.executemany("""
            INSERT INTO measurements(profile_id, pressure, temperature, salinity)
            VALUES (?, ?, ?, ?)
            """, rows)
            inserted_meas += len(rows)

    conn.commit()
    conn.close()
    ds.close()

    return inserted_profiles, inserted_meas


def ingest_all(max_profiles_per_file=None):
    init_db()
    os.makedirs(RAW_DIR, exist_ok=True)

    total_profiles = 0
    total_meas = 0

    files = [f for f in os.listdir(RAW_DIR) if f.endswith(".nc")]
    for f in files:
        path = os.path.join(RAW_DIR, f)
        p, m = ingest_one_file(path, max_profiles=max_profiles_per_file)
        total_profiles += p
        total_meas += m

    return total_profiles, total_meas
