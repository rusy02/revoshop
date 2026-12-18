# Makes every error (404, 405, unexpected database errors) return JSON instead of Flask's HTML pages.

from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from app import db

errors_bp = Blueprint("errors", __name__)

# Friendlier messages for the most common HTTP errors.
MESSAGES = {
    404: "Resource not found",
    405: "Method not allowed for this URL",
}


@errors_bp.app_errorhandler(HTTPException)
def handle_http_error(error):
    """Return JSON instead of Flask's default HTML error pages."""
    return jsonify({"error": MESSAGES.get(error.code, error.description)}), error.code


@errors_bp.app_errorhandler(SQLAlchemyError)
def handle_database_error(error):
    """Safety net for unexpected database errors: roll back and hide the details."""
    db.session.rollback()
    current_app.logger.exception("Unexpected database error")
    return jsonify({"error": "A database error occurred. Please try again."}), 500
