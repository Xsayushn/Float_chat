import os
import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from db import get_conn

INDEX_DIR = "data/faiss_index"
INDEX_FILE = os.path.join(INDEX_DIR, "index.bin")
META_FILE = os.path.join(INDEX_DIR, "meta.csv")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def build_vector_index():
    os.makedirs(INDEX_DIR, exist_ok=True)

    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM profiles", conn)
    conn.close()

    if len(df) == 0:
        return False, "No profiles in DB. Ingest first."

    df["text"] = df.apply(lambda r: (
        f"Profile {r['profile_id']} | float {r['float_id']} | "
        f"date {r['date']} | lat {r['latitude']:.2f} lon {r['longitude']:.2f} | "
        f"cycle {r['cycle_number']}"
    ), axis=1)

    embedder = SentenceTransformer(MODEL_NAME)
    vectors = embedder.encode(df["text"].tolist(), show_progress_bar=True)
    vectors = np.array(vectors).astype("float32")

    dim = vectors.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)

    faiss.write_index(index, INDEX_FILE)
    df[["profile_id", "float_id", "date", "latitude", "longitude", "text"]].to_csv(META_FILE, index=False)

    return True, f"Built FAISS index with {len(df)} profiles ✅"

def search_profiles(query: str, top_k=5):
    if not os.path.exists(INDEX_FILE) or not os.path.exists(META_FILE):
        return []

    embedder = SentenceTransformer(MODEL_NAME)
    qvec = embedder.encode([query]).astype("float32")

    index = faiss.read_index(INDEX_FILE)
    D, I = index.search(qvec, top_k)

    meta = pd.read_csv(META_FILE)
    results = []
    for idx in I[0]:
        if 0 <= idx < len(meta):
            results.append(meta.iloc[idx].to_dict())

    return results
