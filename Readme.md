# 🌊 FloatChat - AI Powered Conversational Interface for ARGO Ocean Data Discovery & Visualization  
**Problem Statement ID:** 25040  
**Title:** FloatChat - AI-Powered Conversational Interface for ARGO Ocean Data Discovery and Visualization  

---

## 📌 Overview
Oceanographic data is large, complex, and stored in scientific formats like **NetCDF**.  
**FloatChat** is a Proof-of-Concept system that allows users to query and visualize **ARGO float data** using **natural language**, without needing technical expertise.

This project supports:
✅ ARGO NetCDF ingestion → structured database  
✅ Natural language → SQL generation using a small LLM  
✅ RAG (Retrieval-Augmented Generation) with Vector Search (FAISS)  
✅ Interactive visualization dashboard using Streamlit (map + depth profiles)  
✅ Chatbot-style interface for user-friendly exploration  

---

## 🎯 Key Features
### ✅ 1. NetCDF → Structured Storage
- Ingest ARGO `.nc` files (multi-profile supported)
- Converts and stores into **SQLite** database:
  - `profiles` table  
  - `measurements` table  

> Note: SQLite is used for fast PoC. The design is extensible to PostgreSQL.

---

### ✅ 2. Vector Search (FAISS)
- Builds embeddings for profile metadata using **Sentence Transformers**
- Stores vectors in **FAISS** for semantic discovery

Example queries supported:
- “Floats near Arabian Sea”
- “Profiles around equator”
- “Data in March 2023”

---

### ✅ 3. Small LLM + SQL Query Generation
- Uses **Ollama (Qwen2.5 3B)** as lightweight local LLM
- Converts natural language question → SQL query
- Executes SQL on database and returns results

---

### ✅ 4. Dashboard + Visualizations
Built using **Streamlit**:
- Chat interface (ChatGPT-style)
- Map visualization (ARGO profile locations)
- Temperature/Salinity vs depth plots
- Profile comparison tool
- Nearest float search tool
- CSV export of query results

---

## 🧠 Architecture (Pipeline)
1. **NetCDF files** → ingestion using `xarray/netCDF4`
2. **Structured DB** → SQLite storage (`profiles`, `measurements`)
3. **Vector DB** → FAISS index of metadata summaries
4. **RAG Layer** → retrieves context from FAISS
5. **LLM (Ollama)** → converts user query into SQL
6. **Streamlit UI** → shows results + plots + map + chatbot

---

## 📁 Folder Structure
FloatChat/
│
├── app.py # Streamlit chatbot UI + dashboard
├── db.py # SQLite schema + DB helper
├── ingest.py # NetCDF → SQLite ingestion
├── rag.py # FAISS vector store + retrieval
├── llm_sql.py # Ollama LLM → SQL generation
├── geo_utils.py # Nearest float finder (haversine)
├── plots.py # Map + depth profile plots
│
├── requirements.txt
├── README.md
│
└── data/
├── argo.db # auto created SQLite DB
├── argo_raw/ # place NetCDF files here
│ └── D20250624_prof_0.nc
└── faiss_index/ # auto generated index files
├── index.bin
└── meta.csv


---

## 📦 Requirements
### ✅ Python Packages
Install using:
```bash
pip install -r requirements.txt
✅ Ollama (Local LLM)
Install Ollama and pull model:

ollama pull qwen2.5:3b
Check it:

ollama list
▶️ How to Run
✅ Step 1: Start Streamlit
Go inside the project folder and run:

python -m streamlit run app.py
The app opens at:

http://localhost:8501
✅ Usage Steps (Inside App)
1️⃣ Ingest Dataset
Click:
✅ 📥 Ingest NetCDF (data/argo_raw)

2️⃣ Build Vector Index
Click:
✅ 🧠 Build Vector Index (FAISS)

3️⃣ Use the Chatbot
Ask questions like:

“Show me profiles near equator”

“Show profiles in 2018”

“Show salinity for one profile_id”

“Show temperature measurements”

4️⃣ Quick Tools
📍 Nearest float finder (lat/lon input)

🔄 Compare two profiles depth plots

✅ Example Queries
Try these in chatbot:

Show me 5 profiles
Show profiles near equator between -5 and 5 latitude
Show profiles in 2018
Show temperature and salinity for profile_id <paste_id_here>
✅ How This Matches Problem Statement (25040)
✔ Ingest ARGO NetCDF → structured DB ✅
✔ Store metadata in FAISS vector DB ✅
✔ Use RAG + LLM to generate SQL ✅
✔ Conversational natural language discovery ✅
✔ Visualization dashboard with profiles + maps ✅
✔ Proof-of-Concept using Indian Ocean ARGO style dataset ✅

🚀 Future Scope / Extensions
✅ Replace SQLite with PostgreSQL + PostGIS
✅ Add advanced filtering (time + region polygons)
✅ Extend to BGC parameters (O2, CHLA, etc.)
✅ Add NetCDF export support
✅ Add satellite & buoy datasets integration

👨‍💻 Author
Ayush
FloatChat - Hackathon PoC Project