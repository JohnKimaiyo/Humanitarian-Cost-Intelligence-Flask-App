import os
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.utils import secure_filename

from config import Config
from services.cleaning import clean, read_file
from services.analysis import options, run
from services.intent import parse
from services.export import to_excel, to_pdf

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config["DATA_RAW"], exist_ok=True)


def load():
    path = app.config["DATA_FILE"]
    if not os.path.exists(path):
        raise ValueError("Upload a data file first.")
    return pd.read_pickle(path)


@app.errorhandler(Exception)
def on_error(e):
    app.logger.exception(e)
    return jsonify(error=str(e)), getattr(e, "code", 400)


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/upload")
def upload():
    f = request.files["file"]
    name = secure_filename(f.filename) or "upload.csv"
    path = os.path.join(app.config["DATA_RAW"], name)
    f.save(path)
    df, notes = clean(read_file(path))
    df.to_pickle(app.config["DATA_FILE"])
    return jsonify(notes=notes, rows=len(df), options=options(df))


@app.get("/api/options")
def get_options():
    return jsonify(options=options(load()))


@app.post("/api/chat")
def chat():
    df = load()
    spec = parse(request.json.get("message", ""), df)
    return jsonify(run(df, spec) | {"chart_type": spec.get("chart")})


@app.post("/api/query")
def query():
    return jsonify(run(load(), request.json))


@app.post("/api/export/<fmt>")
def export(fmt):
    make = {"xlsx": to_excel, "pdf": to_pdf}[fmt]
    return send_file(make(request.json), as_attachment=True,
                     download_name=f"analysis.{fmt}")


@app.get("/api/download")
def download():
    load().to_csv(app.config["DATA_FILE"] + ".csv", index=False)
    return send_file(app.config["DATA_FILE"] + ".csv", as_attachment=True,
                     download_name="cleaned_data.csv")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)