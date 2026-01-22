import numpy as np
import pandas as pd

def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # km
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c

def nearest_profiles(df_profiles: pd.DataFrame, lat: float, lon: float, top_k=5):
    df = df_profiles.copy()
    df = df.dropna(subset=["latitude", "longitude"])
    df["distance_km"] = haversine(lat, lon, df["latitude"].values, df["longitude"].values)
    df = df.sort_values("distance_km").head(top_k)
    return df[["profile_id", "float_id", "date", "latitude", "longitude", "distance_km"]]
