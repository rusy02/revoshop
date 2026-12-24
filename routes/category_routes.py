from flask import Blueprint, jsonify
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app import db
from models import Category, Product
from utils.responses import bad_body_error, get_json_object, validation_error
from utils.validators import validate_category

categories_bp = Blueprint("categories", __name__)

DUPLICATE_NAME_MESSAGE = "A category with this name already exists"


def name_in_use(name, exclude_id=None):
    """True if another category already uses this name (compared without case)."""
    query = select(Category.id).where(
        func.lower(Category.category_name) == name.lower()
    )
    if exclude_id is not None:
        query = query.where(Category.id != exclude_id)
    return db.session.execute(query).first() is not None


@categories_bp.route("/categories", methods=["GET"])
def list_categories():
    categories = (
        db.session.execute(select(Category).order_by(Category.id)).scalars().all()
    )
    return jsonify([category.to_dict() for category in categories]), 200


@categories_bp.route("/categories/<int:category_id>", methods=["GET"])
def get_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        return jsonify({"error": "Category not found"}), 404
    return jsonify(category.to_dict(include_products=True)), 200


@categories_bp.route("/categories", methods=["POST"])
def create_category():
    data = get_json_object()
    if data is None:
        return bad_body_error()

    clean, errors = validate_category(data)
    if errors:
        return validation_error(errors)

    if name_in_use(clean["category_name"]):
        return jsonify({"error": DUPLICATE_NAME_MESSAGE}), 409

    category = Category(**clean)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": DUPLICATE_NAME_MESSAGE}), 409

    return jsonify(category.to_dict()), 201


@categories_bp.route("/categories/<int:category_id>", methods=["PUT"])
def update_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    data = get_json_object()
    if data is None:
        return bad_body_error()

    # partial=True: only the fields that are sent are validated and updated.
    clean, errors = validate_category(data, partial=True)
    if errors:
        return validation_error(errors)

    if "category_name" in clean and name_in_use(
        clean["category_name"], exclude_id=category.id
    ):
        return jsonify({"error": DUPLICATE_NAME_MESSAGE}), 409

    for field, value in clean.items():
        setattr(category, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": DUPLICATE_NAME_MESSAGE}), 409

    return jsonify(category.to_dict()), 200


@categories_bp.route("/categories/<int:category_id>", methods=["DELETE"])
def delete_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    product_count = db.session.scalar(
        select(func.count(Product.id)).where(Product.category_id == category.id)
    )
    if product_count:
        return (
            jsonify(
                {
                    "error": f"Cannot delete: the category still has {product_count} product(s)"
                }
            ),
            409,
        )

    db.session.delete(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Cannot delete: the category is still referenced by other records"
                }
            ),
            409,
        )

    return jsonify({"message": "Category deleted", "id": category_id}), 200
