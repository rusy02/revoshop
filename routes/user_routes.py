from flask import Blueprint, jsonify, request
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app import db
from models import User

users_bp = Blueprint("users", __name__)


def clean(value):
    """Return a stripped string, or an empty string if the value is not a string."""
    return value.strip() if isinstance(value, str) else ""


def user_to_dict(user):
    """Public representation of a user. The password hash is never returned."""
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@users_bp.route("/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    username = clean(data.get("username")).lower()
    email = clean(data.get("email")).lower()
    full_name = clean(data.get("full_name")) or username
    password = data.get("password") if isinstance(data.get("password"), str) else ""

    # Required fields.
    missing = [
        name
        for name, value in (
            ("username", username),
            ("email", email),
            ("password", password),
        )
        if not value
    ]
    if missing:
        return jsonify({"error": "Missing required fields: " + ", ".join(missing)}), 400

    # Basic validation (lengths match the database columns).
    if "@" not in email or len(email) > 255:
        return jsonify({"error": "Invalid email"}), 400
    if len(username) > 50 or len(full_name) > 100:
        return (
            jsonify(
                {
                    "error": "username must be at most 50 characters and full_name at most 100"
                }
            ),
            400,
        )
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    # Friendly duplicate check (the unique constraints in the database are the final guard).
    existing = (
        db.session.execute(
            select(User).where(or_(User.username == username, User.email == email))
        )
        .scalars()
        .first()
    )
    if existing is not None:
        return jsonify({"error": "Username or email is already registered"}), 409

    user = User(
        username=username,
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Username or email is already registered"}), 409

    return jsonify(user_to_dict(user)), 201


@users_bp.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user_to_dict(user)), 200
