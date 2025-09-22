from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from db import db
from models import Link
from utils import normalize_url, generate_code
from datetime import datetime

api_bp = Blueprint("api", __name__)

@api_bp.post("/shorten")
def shorten():
    data = request.get_json(silent=True) or {}
    long_url = data.get("long_url")
    custom_alias = data.get("custom_alias")
    expires_at = data.get("expires_at")  # ISO 8601 optional

    if not long_url:
        return jsonify({"error": "long_url is required"}), 400

    try:
        long_url = normalize_url(long_url)
    except ValueError:
        return jsonify({"error": "Invalid URL"}), 400

    code = (custom_alias or generate_code()).strip()

    link = Link(code=code, long_url=long_url)
    if expires_at:
        try:
            link.expires_at = datetime.fromisoformat(expires_at)
        except ValueError:
            return jsonify({"error": "expires_at must be ISO8601 (e.g., 2025-09-22T15:30:00)"}), 400

    try:
        db.session.add(link)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "code already exists; choose another custom_alias"}), 409

    host = request.host_url.rstrip("/")
    return jsonify({
        "code": link.code,
        "short_url": f"{host}/{link.code}",
        "long_url": link.long_url,
        "expires_at": link.expires_at.isoformat() if link.expires_at else None
    }), 201

@api_bp.get("/stats/<code>")
def stats(code):
    link = Link.query.get(code)
    if not link:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "code": link.code,
        "long_url": link.long_url,
        "created_at": link.created_at.isoformat(),
        "expires_at": link.expires_at.isoformat() if link.expires_at else None,
        "clicks": link.clicks.count()
    }), 200
