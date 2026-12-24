from flask import Blueprint, jsonify
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app import db
from models import User
from utils.responses import bad_body_error, get_json_object, validation_error
from utils.validators import validate_user

users_bp = Blueprint("users", __name__)

TAKEN_MESSAGE = "Username or email is already registered"


@users_bp.route("/users", methods=["POST"])
@users_bp.route("/register", methods=["POST"])  # the Checkpoint 2 URL keeps working
def register_user():
    data = get_json_object()
    if data is None:
        return bad_body_error()

    clean, errors = validate_user(data)
    if errors:
        return validation_error(errors)

    # Friendly duplicate check that tells the client which field is taken
    # (the unique constraints in the database are the final guard).
    rows = db.session.execute(
        select(User.username, User.email).where(
            or_(User.username == clean["username"], User.email == clean["email"])
        )
    ).all()
    taken = {}
    for existing_username, existing_email in rows:
        if existing_username == clean["username"]:
            taken["username"] = "Already taken"
        if existing_email == clean["email"]:
            taken["email"] = "Already registered"
    if taken:
        return jsonify({"error": TAKEN_MESSAGE, "errors": taken}), 409

    password = clean.pop("password")
    clean.setdefault("full_name", clean["username"])
    user = User(**clean, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": TAKEN_MESSAGE}), 409

    return jsonify(user.to_dict()), 201


@users_bp.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict()), 200
