from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health/db", methods=["GET"])
def database_health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception:
        current_app.logger.exception("Database health check failed")
        return jsonify({"status": "error", "database": "not connected"}), 500
