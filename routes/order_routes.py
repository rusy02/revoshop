from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from flask import Blueprint, jsonify, request
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from app import db
from models import Order, Product, User, order_items
from utils.responses import bad_body_error, get_json_object, validation_error
from utils.validators import parse_int, validate_order, validate_order_update

orders_bp = Blueprint("orders", __name__)

WIB = timezone(timedelta(hours=7))  # order numbers use the Jakarta date
# From which status an order may move to which statuses. "cancelled" and "refunded" are final.
ALLOWED_STATUS_CHANGES = {"pending": ("paid", "cancelled"), "paid": ("refunded",)}


@orders_bp.route("/orders", methods=["GET"])
def list_orders():
    """The orders of one user (the client sends ?user_id=...), newest first."""
    raw_user_id = request.args.get("user_id")
    if raw_user_id is None:
        return validation_error({"user_id": "Query parameter user_id is required"})
    user_id = parse_int(raw_user_id)
    if user_id is None or user_id < 1:
        return validation_error({"user_id": "Must be a positive whole number"})
    if db.session.get(User, user_id) is None:
        return jsonify({"error": "User not found"}), 404

    orders = (
        db.session.execute(
            select(Order)
            .where(Order.user_id == user_id)
            .order_by(Order.ordered_at.desc(), Order.id.desc())
        )
        .scalars()
        .all()
    )
    return jsonify([order.to_dict() for order in orders]), 200


@orders_bp.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order.to_dict(include_items=True)), 200


@orders_bp.route("/orders", methods=["POST"])
def create_order():
    data = get_json_object()
    if data is None:
        return bad_body_error()

    clean, errors = validate_order(data)
    if errors:
        return validation_error(errors)

    user = db.session.get(User, clean["user_id"])
    if user is None:
        return validation_error({"user_id": "User does not exist"})
    if not user.is_active:
        return validation_error({"user_id": "User account is inactive"})

    # Load every requested product with one query.
    product_ids = [product_id for product_id, _ in clean["items"]]
    products = {
        product.id: product
        for product in db.session.execute(
            select(Product).where(Product.id.in_(product_ids))
        ).scalars()
    }
    unknown = [product_id for product_id in product_ids if product_id not in products]
    not_for_sale = [
        product_id
        for product_id in product_ids
        if product_id in products and not products[product_id].is_active
    ]
    if unknown:
        return validation_error({"items": f"Unknown product ids: {unknown}"})
    if not_for_sale:
        return validation_error(
            {"items": f"Products that are not for sale: {not_for_sale}"}
        )

    # The total is calculated on the server from the current prices (never taken from the client).
    total = sum(
        (
            products[product_id].price_idr * quantity
            for product_id, quantity in clean["items"]
        ),
        Decimal("0"),
    )

    order = Order(
        user_id=user.id,
        order_number="TMP-"
        + uuid4().hex[:24],  # replaced below, once the order has an id
        order_status="pending",
        payment_method=clean["payment_method"],
        total_amount_idr=total,
    )
    try:
        db.session.add(order)
        db.session.flush()  # gives the order its id without committing yet
        order.order_number = f"RVS-{datetime.now(WIB):%Y%m%d}-{order.id:04d}"
        # unit_price_idr keeps the price at purchase time, so later price changes never alter this order.
        db.session.execute(
            insert(order_items),
            [
                {
                    "order_id": order.id,
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price_idr": products[product_id].price_idr,
                }
                for product_id, quantity in clean["items"]
            ],
        )
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return (
            jsonify({"error": "The order could not be saved. Please try again."}),
            409,
        )

    return jsonify(order.to_dict(include_items=True)), 201


@orders_bp.route("/orders/<int:order_id>", methods=["PUT"])
def update_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Order not found"}), 404

    data = get_json_object()
    if data is None:
        return bad_body_error()

    clean, errors = validate_order_update(data)
    if errors:
        return validation_error(errors)

    new_status = clean.get("order_status")
    status_changes = new_status is not None and new_status != order.order_status
    if status_changes and new_status not in ALLOWED_STATUS_CHANGES.get(
        order.order_status, ()
    ):
        return (
            jsonify(
                {
                    "error": f"Cannot change an order from '{order.order_status}' to '{new_status}'"
                }
            ),
            409,
        )

    new_method = clean.get("payment_method")
    if (
        new_method is not None
        and new_method != order.payment_method
        and order.order_status != "pending"
    ):
        return (
            jsonify(
                {
                    "error": "The payment method can only be changed while the order is pending"
                }
            ),
            409,
        )

    if new_method is not None:
        order.payment_method = new_method
    if status_changes:
        order.order_status = new_status
        if new_status == "paid":
            order.paid_at = db.func.now()

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "The order could not be updated"}), 409

    return jsonify(order.to_dict(include_items=True)), 200


@orders_bp.route("/orders/<int:order_id>", methods=["DELETE"])
def delete_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Order not found"}), 404

    # The order's items are removed together with it (the foreign key is ON DELETE CASCADE).
    db.session.delete(order)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "The order could not be deleted"}), 409

    return jsonify({"message": "Order deleted", "id": order_id}), 200
