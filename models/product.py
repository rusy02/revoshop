from app import db
from models.order_item import order_items
from utils.serializers import iso, money


class Product(db.Model):
    __tablename__ = "products"

    # Python attribute `id` maps to the database column `product_id`.
    id = db.Column("product_id", db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.category_id", name="fk_products_category"),
        nullable=False,
    )
    product_name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)
    difficulty_level = db.Column(db.String(20), nullable=False)
    estimated_duration_hours = db.Column(db.SmallInteger, nullable=False)
    price_idr = db.Column(db.Numeric(12, 2), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, server_default=db.text("true"))
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )

    # Each product belongs to one category.
    category = db.relationship("Category", back_populates="products")
    # Many-to-many: a product can be in many orders (through order_items).
    orders = db.relationship("Order", secondary=order_items, back_populates="products")

    __table_args__ = (
        db.CheckConstraint(
            "difficulty_level IN ('beginner', 'intermediate', 'advanced')",
            name="chk_products_difficulty_level",
        ),
        db.CheckConstraint(
            "estimated_duration_hours > 0", name="chk_products_estimated_duration_hours"
        ),
        db.CheckConstraint("price_idr >= 0", name="chk_products_price_idr"),
        db.Index("idx_products_category_id", "category_id"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.category_name if self.category else None,
            "product_name": self.product_name,
            "sku": self.sku,
            "description": self.description,
            "difficulty_level": self.difficulty_level,
            "estimated_duration_hours": self.estimated_duration_hours,
            "price_idr": money(self.price_idr),
            "is_active": self.is_active,
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }

    def __repr__(self):
        return f"<Product {self.id} {self.sku}>"
