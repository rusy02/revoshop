"""Create a demo order that contains several products.

It demonstrates the many-to-many relationship between orders and products
through the order_items association table.

Run it from the repository root:  python -m scripts.seed_many_to_many
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import insert, select

from app import app, db
from models import Order, Product, User, order_items

ORDER_NUMBER = "RVS-20261211-0009"
BUYER_USERNAME = "alvian"
ITEMS = [
    ("DVO-CLD-001", 1),  # Docker for Backend Developers
    ("DVO-CLD-002", 1),  # CI/CD with GitHub Actions
    ("BE-FND-001", 1),  # Git and GitHub Essentials for Backend Developers
]


def main():
    with app.app_context():
        already = (
            db.session.execute(select(Order).where(Order.order_number == ORDER_NUMBER))
            .scalars()
            .first()
        )
        if already is not None:
            print(f"Order {ORDER_NUMBER} already exists. Nothing to do.")
            return

        buyer = (
            db.session.execute(select(User).where(User.username == BUYER_USERNAME))
            .scalars()
            .first()
        )
        if buyer is None:
            print(
                f"User '{BUYER_USERNAME}' not found. Did you apply the migrations (flask db upgrade)?"
            )
            return

        skus = [sku for sku, _ in ITEMS]
        products = {
            product.sku: product
            for product in db.session.execute(
                select(Product).where(Product.sku.in_(skus))
            ).scalars()
        }
        missing = [sku for sku in skus if sku not in products]
        if missing:
            print(
                "Products not found:",
                ", ".join(missing),
                "(did you load sql/seed.sql?)",
            )
            return

        total = sum((products[sku].price_idr * qty for sku, qty in ITEMS), Decimal("0"))
        ordered_at = datetime(2026, 12, 11, 10, 30, tzinfo=timezone(timedelta(hours=7)))

        order = Order(
            user_id=buyer.id,
            order_number=ORDER_NUMBER,
            order_status="paid",
            payment_method="qris",
            total_amount_idr=total,
            ordered_at=ordered_at,
            paid_at=ordered_at + timedelta(minutes=2),
        )
        db.session.add(order)
        db.session.flush()  # gives the order its id without committing yet

        # Link the order to several products through the association table.
        db.session.execute(
            insert(order_items),
            [
                {
                    "order_id": order.id,
                    "product_id": products[sku].id,
                    "quantity": qty,
                    "unit_price_idr": products[sku].price_idr,
                }
                for sku, qty in ITEMS
            ],
        )
        db.session.commit()

        # Read it back through the relationships.
        created = (
            db.session.execute(select(Order).where(Order.order_number == ORDER_NUMBER))
            .scalars()
            .one()
        )
        print(
            f"Created order {created.order_number} for {created.user.username} (total Rp{created.total_amount_idr:,.2f})"
        )
        print(f"It contains {len(created.products)} products:")
        for product in sorted(created.products, key=lambda item: item.id):
            print(f"  - {product.sku}  {product.product_name}")

        docker = products["DVO-CLD-001"]
        order_numbers = sorted(item.order_number for item in docker.orders)
        print(
            f"Product {docker.sku} now appears in {len(docker.orders)} orders: {order_numbers}"
        )


if __name__ == "__main__":
    main()
