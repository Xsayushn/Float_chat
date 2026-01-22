import streamlit as st
import pandas as pd
import numpy as np

from db import init_db, get_conn
from ingest import ingest_all
from rag import build_vector_index, search_profiles
from llm_sql import ollama_generate_sql, sanitize_sql
from plots import map_profiles, depth_profile_plot
from geo_utils import nearest_profiles

st.set_page_config(page_title="FloatChat - ARGO Assistant", layout="wide")

st.title("🌊 FloatChat - AI Conversational ARGO Explorer")
st.caption("✅ Streamlit + SQLite + FAISS + Ollama (Qwen2.5) | ARGO NetCDF Discovery & Visualization")

init_db()

# ---------------- Sidebar ----------------
st.sidebar.header("⚙️ Controls")

max_prof = st.sidebar.number_input("Max Profiles / NetCDF file (PoC speed)", 10, 5000, 300, 10)

if st.sidebar.button("📥 Ingest NetCDF (data/argo_raw)"):
    with st.spinner("Ingesting NetCDF files into SQLite..."):
        profiles, measurements = ingest_all(max_profiles_per_file=max_prof)
    st.sidebar.success(f"✅ Ingested Profiles: {profiles} | Measurements: {measurements}")

if st.sidebar.button("🧠 Build Vector Index (FAISS)"):
    with st.spinner("Building FAISS vector index..."):
        ok, msg = build_vector_index()
    if ok:
        st.sidebar.success(msg)
    else:
        st.sidebar.warning(msg)

st.sidebar.markdown("---")
mode = st.sidebar.selectbox("Mode", ["💬 Chatbot", "📊 Browse DB"])

# ---------------- Browse DB ----------------
if mode == "📊 Browse DB":
    conn = get_conn()
    dfp = pd.read_sql_query("SELECT * FROM profiles ORDER BY date DESC LIMIT 200", conn)
    conn.close()

    st.subheader("📌 Recent Profiles (Top 200)")
    st.dataframe(dfp, use_container_width=True)

    fig = map_profiles(dfp)
    if fig:
        st.subheader("🗺️ Profile Locations")
        st.plotly_chart(fig, use_container_width=True)

    st.info("✅ If profiles are visible here, ingestion is working correctly.")

# ---------------- Chatbot Mode ----------------
else:
    st.subheader("💬 FloatChat (Ask ARGO Questions)")

    # Chat memory
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi Ayush 👋 Ask me anything about ARGO profiles (temperature, salinity, nearest floats, comparisons)."}
        ]

    # Render chat messages
    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])

    # Quick tools panel
    with st.expander("🧰 Quick Tools (Problem Statement Demos)"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### 📍 Nearest ARGO floats")
            lat_in = st.number_input("Latitude", value=15.0, step=0.1)
            lon_in = st.number_input("Longitude", value=72.0, step=0.1)
            top_k = st.slider("Top K Nearest", 1, 20, 5)

            if st.button("Find Nearest Floats"):
                conn = get_conn()
                dfp = pd.read_sql_query("SELECT * FROM profiles", conn)
                conn.close()

                result = nearest_profiles(dfp, lat_in, lon_in, top_k=top_k)
                st.success("✅ Nearest profiles found")
                st.dataframe(result, use_container_width=True)

        with col2:
            st.markdown("### 🔄 Compare two profiles")
            conn = get_conn()
            ids = pd.read_sql_query("SELECT profile_id FROM profiles LIMIT 300", conn)["profile_id"].tolist()
            conn.close()

            if len(ids) >= 2:
                p1 = st.selectbox("Profile 1", ids, index=0)
                p2 = st.selectbox("Profile 2", ids, index=1)

                if st.button("Compare"):
                    conn = get_conn()
                    df1 = pd.read_sql_query(
                        "SELECT pressure, temperature, salinity FROM measurements WHERE profile_id=? LIMIT 2000",
                        conn,
                        params=(p1,)
                    )

                    df2 = pd.read_sql_query(
                        "SELECT pressure, temperature, salinity FROM measurements WHERE profile_id=? LIMIT 2000",
                        conn,
                        params=(p2,)
                    )
                    conn.close()

                    st.write("✅ Temperature comparison")
                    cA, cB = st.columns(2)
                    with cA:
                        fig1 = depth_profile_plot(df1, variable="temperature")
                        if fig1:
                            st.plotly_chart(fig1, use_container_width=True)
                    with cB:
                        fig2 = depth_profile_plot(df2, variable="temperature")
                        if fig2:
                            st.plotly_chart(fig2, use_container_width=True)

    user_query = st.chat_input("Ask something like: 'Show salinity near equator in March 2023'")

    if user_query:
        # store user message
        st.session_state.messages.append({"role": "user", "content": user_query})
        st.chat_message("user").write(user_query)

        # Step 1: RAG retrieve context
        rag_hits = search_profiles(user_query, top_k=5)
        rag_context = "\n".join([f"- {x['text']}" for x in rag_hits]) if rag_hits else ""

        # Step 2: LLM generate SQL
        try:
            with st.spinner("🧠 Thinking with Ollama (SQL + intent)..."):
                raw_sql = ollama_generate_sql(user_query, rag_context=rag_context)
                sql = sanitize_sql(raw_sql)

            # Show internal working (important for judges)
            with st.expander("✅ Explainability (RAG + SQL used)"):
                st.markdown("### 🔎 RAG Context")
                st.write(rag_context if rag_context else "No context found (build FAISS index).")
                st.markdown("### 🧾 SQL Generated")
                st.code(sql, language="sql")

            # Step 3: Run SQL
            conn = get_conn()
            df = pd.read_sql_query(sql, conn)
            conn.close()

            # Fix duplicate columns
            df = df.loc[:, ~df.columns.duplicated()].copy()

            # Step 4: Respond in chat
            answer = f"✅ I found **{len(df)} rows** matching your query."
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.chat_message("assistant").write(answer)

            # Step 5: Show results + plots
            st.markdown("## 📄 Result Table")
            st.dataframe(df, use_container_width=True)

            # Export CSV
            st.download_button(
                "⬇️ Download Results (CSV)",
                df.to_csv(index=False).encode("utf-8"),
                file_name="floatchat_results.csv",
                mime="text/csv"
            )

            colA, colB = st.columns([1, 1])

            # Map auto display
            if set(["latitude", "longitude"]).issubset(df.columns):
                fig = map_profiles(df)
                if fig:
                    with colA:
                        st.subheader("🗺️ Map Visualization")
                        st.plotly_chart(fig, use_container_width=True)

            # Depth plot auto display
            if "pressure" in df.columns and "temperature" in df.columns:
                fig2 = depth_profile_plot(df, variable="temperature")
                if fig2:
                    with colB:
                        st.subheader("📉 Depth Profile (Temperature)")
                        st.plotly_chart(fig2, use_container_width=True)

            if "pressure" in df.columns and "salinity" in df.columns:
                st.subheader("📉 Depth Profile (Salinity)")
                fig3 = depth_profile_plot(df, variable="salinity")
                if fig3:
                    st.plotly_chart(fig3, use_container_width=True)

        except Exception as e:
            err_msg = f"❌ Error: {e}"
            st.session_state.messages.append({"role": "assistant", "content": err_msg})
            st.chat_message("assistant").write(err_msg)
            st.info("✅ Tip: Ingest NetCDF + Build FAISS first.")
