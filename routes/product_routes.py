from flask import Blueprint, jsonify
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app import db
from models import Category, Order, Product, order_items
from utils.responses import bad_body_error, get_json_object, validation_error
from utils.validators import validate_product

products_bp = Blueprint("products", __name__)

# An order is "active" while it is waiting for payment or has been paid.
ACTIVE_ORDER_STATUSES = ("pending", "paid")


def sku_in_use(sku, exclude_id=None):
    """True if another product already uses this SKU."""
    query = select(Product.id).where(Product.sku == sku)
    if exclude_id is not None:
        query = query.where(Product.id != exclude_id)
    return db.session.execute(query).first() is not None


@products_bp.route("/products", methods=["GET"])
def list_products():
    # joinedload fetches each product's category in the same query (avoids one extra query per product).
    products = (
        db.session.execute(
            select(Product).options(joinedload(Product.category)).order_by(Product.id)
        )
        .scalars()
        .all()
    )
    return jsonify([product.to_dict() for product in products]), 200


@products_bp.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product.to_dict()), 200


@products_bp.route("/products", methods=["POST"])
def create_product():
    data = get_json_object()
    if data is None:
        return bad_body_error()

    clean, errors = validate_product(data)
    if errors:
        return validation_error(errors)

    # Checks that need the database.
    if db.session.get(Category, clean["category_id"]) is None:
        return validation_error({"category_id": "Category does not exist"})
    if sku_in_use(clean["sku"]):
        return jsonify({"error": "SKU is already used by another product"}), 409

    product = Product(**clean)
    db.session.add(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "SKU is already used by another product"}), 409

    return jsonify(product.to_dict()), 201


@products_bp.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found"}), 404

    data = get_json_object()
    if data is None:
        return bad_body_error()

    # partial=True: only the fields that are sent are validated and updated.
    clean, errors = validate_product(data, partial=True)
    if errors:
        return validation_error(errors)

    if (
        "category_id" in clean
        and db.session.get(Category, clean["category_id"]) is None
    ):
        return validation_error({"category_id": "Category does not exist"})
    if "sku" in clean and sku_in_use(clean["sku"], exclude_id=product.id):
        return jsonify({"error": "SKU is already used by another product"}), 409

    for field, value in clean.items():
        setattr(product, field, value)
    product.updated_at = db.func.now()

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "SKU is already used by another product"}), 409

    return jsonify(product.to_dict()), 200


@products_bp.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found"}), 404

    # How many orders contain this product, grouped by order status (one query).
    rows = db.session.execute(
        select(Order.order_status, func.count(Order.id))
        .join(order_items, order_items.c.order_id == Order.id)
        .where(order_items.c.product_id == product.id)
        .group_by(Order.order_status)
    ).all()
    orders_by_status = dict(rows)

    active_orders = sum(
        orders_by_status.get(status, 0) for status in ACTIVE_ORDER_STATUSES
    )
    if active_orders:
        return (
            jsonify(
                {
                    "error": f"Cannot delete: the product is in {active_orders} active order(s) (pending or paid)"
                }
            ),
            409,
        )
    if orders_by_status:
        return (
            jsonify(
                {
                    "error": "Cannot delete: the product has order history. Set is_active to false with PUT instead"
                }
            ),
            409,
        )

    db.session.delete(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Cannot delete: the product is still referenced by other records"
                }
            ),
            409,
        )

    return jsonify({"message": "Product deleted", "id": product_id}), 200
