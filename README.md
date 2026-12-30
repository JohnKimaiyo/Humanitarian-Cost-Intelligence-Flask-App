# HCIP — Humanitarian Cost Intelligence Platform

Pure Flask workflow:
1. Upload Excel/CSV
2. Clean & validate
3. Statistical analysis + query UI + graphs
4. Machine learning models + query UI + graphs

## Run
    python -m venv venv
    venv\Scripts\activate        (Windows)
    source venv/bin/activate      (macOS/Linux)
    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000