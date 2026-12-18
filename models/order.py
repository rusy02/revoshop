from sqlalchemy import select

from app import db
from models.order_item import order_items
from utils.serializers import iso, money


class Order(db.Model):
    __tablename__ = "orders"

    # Python attribute `id` maps to the database column `order_id`.
    id = db.Column("order_id", db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", name="fk_orders_user"),
        nullable=False,
    )
    order_number = db.Column(db.String(30), nullable=False, unique=True)
    order_status = db.Column(db.String(20), nullable=False, server_default="pending")
    payment_method = db.Column(db.String(30), nullable=False)
    total_amount_idr = db.Column(db.Numeric(14, 2), nullable=False)
    ordered_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )
    paid_at = db.Column(db.DateTime(timezone=True))

    # Each order belongs to one user.
    user = db.relationship("User", back_populates="orders")
    # Many-to-many: an order can contain many products (through order_items).
    products = db.relationship(
        "Product", secondary=order_items, back_populates="orders"
    )

    __table_args__ = (
        db.CheckConstraint(
            "order_status IN ('pending', 'paid', 'cancelled', 'refunded')",
            name="chk_orders_order_status",
        ),
        db.CheckConstraint(
            "payment_method IN ('bank_transfer', 'qris', 'e_wallet', 'credit_card')",
            name="chk_orders_payment_method",
        ),
        db.CheckConstraint("total_amount_idr >= 0", name="chk_orders_total_amount_idr"),
        db.Index("idx_orders_user_id", "user_id"),
    )

    def items_detail(self):
        """Order items with product details (read from the order_items association table)."""
        from models.product import Product  # imported here to avoid a circular import

        rows = db.session.execute(
            select(order_items.c.quantity, order_items.c.unit_price_idr, Product)
            .select_from(order_items)
            .join(Product, Product.id == order_items.c.product_id)
            .where(order_items.c.order_id == self.id)
            .order_by(order_items.c.order_item_id)
        ).all()
        return [
            {
                "product": product.to_dict(),
                "quantity": quantity,
                "unit_price_idr": money(unit_price),
                "line_total_idr": money(quantity * unit_price),
            }
            for quantity, unit_price, product in rows
        ]

    def to_dict(self, include_items=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "order_number": self.order_number,
            "order_status": self.order_status,
            "payment_method": self.payment_method,
            "total_amount_idr": money(self.total_amount_idr),
            "ordered_at": iso(self.ordered_at),
            "paid_at": iso(self.paid_at),
        }
        if include_items:
            data["items"] = self.items_detail()
        return data

    def __repr__(self):
        return f"<Order {self.id} {self.order_number}>"
