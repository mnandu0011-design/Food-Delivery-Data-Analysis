"""Flask application. Local:  python backend/app.py     Render:  gunicorn backend.app:app"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flask import Flask, jsonify, request, send_from_directory  # noqa: E402

import config  # noqa: E402
from backend.routes import api  # noqa: E402
from database.database import db_ready  # noqa: E402

PAGES = {"dashboard", "delivery", "restaurants", "customers", "cuisines", "explorer", "about"}


def create_app() -> Flask:
    app = Flask(__name__, static_folder=str(config.FRONTEND_DIR), static_url_path="")
    app.register_blueprint(api)

    # Build the database automatically on first start (e.g. fresh Render deploy)
    if not db_ready():
        from run_pipeline import main as build
        build()

    @app.get("/")
    def home():
        return send_from_directory(config.FRONTEND_DIR, "index.html")

    @app.get("/<page>")
    def page(page):
        name = page.removesuffix(".html")
        if name == "index":
            return send_from_directory(config.FRONTEND_DIR, "index.html")
        if name in PAGES:
            return send_from_directory(config.FRONTEND_DIR, f"{name}.html")
        return not_found(None)

    @app.get("/charts/<path:filename>")
    def chart_file(filename):
        return send_from_directory(config.CHART_DIR, filename)

    @app.errorhandler(404)
    def not_found(_):
        # JSON for API / chart requests, a friendly themed page for browser navigation
        if request.path.startswith(("/api/", "/charts/")):
            return jsonify({"error": "Not found"}), 404
        return send_from_directory(config.FRONTEND_DIR, "404.html"), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG") == "1")
