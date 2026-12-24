from flask import Blueprint, jsonify
from sqlalchemy import or_, select
from werkzeug.security import check_password_hash

from app import db
from models import User
from utils.responses import bad_body_error, get_json_object, validation_error
from utils.validators import clean_str

auth_bp = Blueprint("auth", __name__)

INVALID_LOGIN_MESSAGE = "Invalid email/username or password"


def password_matches(password_hash, password):
    """True if the password matches the stored hash."""
    try:
        return check_password_hash(password_hash, password)
    except ValueError:
        # A hash that Werkzeug cannot read (for example the dummy hashes in seed.sql) never matches.
        return False


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = get_json_object()
    if data is None:
        return bad_body_error()

    # The client may log in with an email or with a username (both are stored in lower case).
    identifier = clean_str(data.get("email") or data.get("username")).lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""

    errors = {}
    if not identifier:
        errors["email"] = "Provide an email or a username"
    if not password:
        errors["password"] = "This field is required"
    if errors:
        return validation_error(errors)

    user = (
        db.session.execute(
            select(User).where(
                or_(User.email == identifier, User.username == identifier)
            )
        )
        .scalars()
        .first()
    )

    # The same message for "unknown user" and "wrong password" so nobody can probe which accounts exist.
    if user is None or not password_matches(user.password_hash, password):
        return jsonify({"error": INVALID_LOGIN_MESSAGE}), 401
    if not user.is_active:
        return jsonify({"error": "This account is inactive"}), 403

    return jsonify({"message": "Login successful", "user": user.to_dict()}), 200
