from flask import Blueprint, jsonify

products_bp = Blueprint("products", __name__)

# Hardcoded warm-up data (no database yet). Replaced by real queries later.
PRODUCTS = [
    {
        "id": 1,
        "name": "Git and GitHub Essentials for Backend Developers",
        "category": "Backend Fundamentals",
        "price": 149000,
    },
    {
        "id": 2,
        "name": "PostgreSQL for Beginners",
        "category": "Databases and SQL",
        "price": 249000,
    },
    {
        "id": 3,
        "name": "FastAPI: Building Production-Ready REST APIs",
        "category": "API Development",
        "price": 349000,
    },
    {
        "id": 4,
        "name": "Docker for Backend Developers",
        "category": "DevOps and Cloud",
        "price": 279000,
    },
    {
        "id": 5,
        "name": "Building LLM Backends with RAG and pgvector",
        "category": "AI and LLM Engineering",
        "price": 599000,
    },
]


@products_bp.route("/products", methods=["GET"])
def list_products():
    return jsonify(PRODUCTS), 200


@products_bp.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    product = next((item for item in PRODUCTS if item["id"] == product_id), None)
    if product is None:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product), 200
