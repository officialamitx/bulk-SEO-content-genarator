"""
app.py — Bulk Content Generator (web edition)
Run:      python app.py            (http://localhost:5000)
Deploy:   gunicorn app:app         (see README.md)
"""
from __future__ import annotations

import io
import os

from flask import Flask, jsonify, render_template, request, send_file

from core.content_generator import generate_content
from core.file_manager import import_keywords_from_bytes
from core.pdf_exporter import build_combined_pdf_bytes, build_zip_bytes, sanitize_zip_name

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB uploads


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/generate")
def generate():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", ""))
    paragraph = str(data.get("paragraph", ""))
    keywords_text = str(data.get("keywords", ""))

    if not title.strip():
        return jsonify(error="Please enter Title 1."), 400
    if not paragraph.strip():
        return jsonify(error="Please enter the paragraph text."), 400

    result = generate_content(title, paragraph, keywords_text)
    if result.total_sections == 0:
        return jsonify(error="Please enter at least one keyword (one per line)."), 400

    sections = [{"heading": s.heading, "paragraph": s.paragraph} for s in result.sections]
    return jsonify(total_keywords=result.total_keywords,
                   total_sections=result.total_sections,
                   sections=sections)


@app.post("/download/zip")
def download_zip():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", ""))
    paragraph = str(data.get("paragraph", ""))
    keywords_text = str(data.get("keywords", ""))
    zip_name = str(data.get("zip_name", ""))
    result = generate_content(title, paragraph, keywords_text)
    try:
        pdf_bytes, count, label = build_zip_bytes(result, zip_name)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return send_file(io.BytesIO(pdf_bytes), mimetype="application/zip", as_attachment=True,
                     download_name=f"{label}.zip")


@app.post("/download/pdf")
def download_pdf():
    data = request.get_json(silent=True) or {}
    result = generate_content(str(data.get("title", "")), str(data.get("paragraph", "")),
                              str(data.get("keywords", "")))
    try:
        pdf_bytes = build_combined_pdf_bytes(result)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True,
                     download_name="Generated_Content.pdf")


@app.post("/import-keywords")
def import_keywords():
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Please choose a TXT or CSV file."), 400
    try:
        keywords = import_keywords_from_bytes(file.read(), file.filename)
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(keywords=keywords, count=len(keywords))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
