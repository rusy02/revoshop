from flask import Blueprint, jsonify
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app import db
from models import Product

products_bp = Blueprint("products", __name__)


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
