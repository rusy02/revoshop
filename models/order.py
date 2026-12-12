from app import db
from models.order_item import order_items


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

    def __repr__(self):
        return f"<Order {self.id} {self.order_number}>"
