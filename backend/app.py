import os
from flask import Flask, send_from_directory, abort, redirect, request, jsonify
from flask_cors import CORS
from config import Config
from db import init_db, db
from routes import api_bp
from models import Link, Click
from datetime import datetime
import ipaddress

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")            # we will copy React build here
WEB_STATIC_DIR = os.path.join(WEB_DIR, "static")   # CRA assets live here

def create_app():
    # Serve assets at /static → from backend/web/static
    app = Flask(__name__, static_folder=WEB_STATIC_DIR, static_url_path="/static")
    app.config.from_object(Config)

    init_db(app)
    CORS(app)  # harmless even if serving same-origin only

    # Register API blueprint
    app.register_blueprint(api_bp, url_prefix="/api")

    # Health
    @app.get("/health")
    def health():
        return {"status": "ok"}

    # Short-link redirect: http://host/<code>
    @app.get("/<code>")
    def go(code):
        link = Link.query.get(code)
        if (not link) or (link.expires_at and link.expires_at <= datetime.utcnow()):
            abort(404)
        # record click
        ua = request.headers.get("User-Agent", "")
        ip = request.headers.get("X-Forwarded-For", request.remote_addr or "")
        ip = ip.split(",")[0].strip()
        try:
            ipaddress.ip_address(ip)
        except Exception:
            ip = "0.0.0.0"
        db.session.add(Click(code=link.code, user_agent=ua, ip=ip))
        db.session.commit()
        return redirect(link.long_url, code=302)

    # SPA catch-all: serve React index.html for any non-API, non-static paths
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_react(path):
        # Let Flask’s static handler serve /static/* (it’s already wired above)
        # Everything else → return the built index.html
        index_file = os.path.join(WEB_DIR, "index.html")
        if os.path.exists(index_file):
            return send_from_directory(WEB_DIR, "index.html")
        # If the UI hasn't been built/copied yet:
        return jsonify({"message": "UI not built yet. Build React and copy to backend/web/."}), 501

    return app

if __name__ == "__main__":
    app = create_app()
    # keep 5050 to avoid AirPlay conflict
    app.run(host="0.0.0.0", port=5050)
