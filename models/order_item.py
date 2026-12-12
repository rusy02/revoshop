from app import db

# Association table between orders and products (many-to-many).
# It mirrors the order_items table from Checkpoint 1, including its extra columns.
order_items = db.Table(
    "order_items",
    db.Column("order_item_id", db.Integer, primary_key=True),
    db.Column(
        "order_id",
        db.Integer,
        db.ForeignKey(
            "orders.order_id", name="fk_order_items_order", ondelete="CASCADE"
        ),
        nullable=False,
    ),
    db.Column(
        "product_id",
        db.Integer,
        db.ForeignKey("products.product_id", name="fk_order_items_product"),
        nullable=False,
    ),
    db.Column("quantity", db.Integer, nullable=False, server_default=db.text("1")),
    db.Column("unit_price_idr", db.Numeric(12, 2), nullable=False),
    db.UniqueConstraint("order_id", "product_id", name="uq_order_items_order_product"),
    db.CheckConstraint("quantity > 0", name="chk_order_items_quantity"),
    db.CheckConstraint("unit_price_idr >= 0", name="chk_order_items_unit_price_idr"),
    db.Index("idx_order_items_product_id", "product_id"),
)
