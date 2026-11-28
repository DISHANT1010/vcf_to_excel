"""Flask web app: upload a .vcf file, download the converted .xlsx file."""
import os
import re

from flask import Flask, jsonify, render_template, request, send_file

from converter import convert, parse_prefixes

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB upload limit


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/convert")
def convert_route():
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="Choose a .vcf file first."), 400
    if not f.filename.lower().endswith((".vcf", ".vcard")):
        return jsonify(error="Only .vcf files are supported."), 400

    cc = re.sub(r"\D", "", request.form.get("country_code", "")) or "91"
    dedupe = request.form.get("dedupe", "1") == "1"

    helpline = parse_prefixes(request.form.get("helpline_prefixes", "")) \
        if request.form.get("helpline_on", "1") == "1" else []
    landline = parse_prefixes(request.form.get("landline_prefixes", "")) \
        if request.form.get("landline_on", "1") == "1" else []

    max_len = 0
    if request.form.get("len_on", "1") == "1":
        max_len = int(re.sub(r"\D", "", request.form.get("max_len", "")) or 10)

    try:
        buf, n_contacts, n_numbers, stats = convert(f.read(), cc, dedupe, helpline, landline, max_len)
    except Exception as exc:
        return jsonify(error=str(exc)), 400
    if n_numbers == 0:
        return jsonify(error="No usable phone numbers found in this file."), 400

    name = os.path.splitext(os.path.basename(f.filename))[0] + ".xlsx"
    resp = send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=name,
    )
    resp.headers["X-Contacts-Read"] = str(n_contacts)
    resp.headers["X-Numbers-Written"] = str(n_numbers)
    resp.headers["X-Helpline-Removed"] = str(stats["helpline"])
    resp.headers["X-Landline-Removed"] = str(stats["landline"])
    resp.headers["X-Toolong-Removed"] = str(stats["toolong"])
    resp.headers["Access-Control-Expose-Headers"] = (
        "X-Contacts-Read, X-Numbers-Written, X-Helpline-Removed, "
        "X-Landline-Removed, X-Toolong-Removed")
    return resp


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="File is too large (max 25 MB)."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
