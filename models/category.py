from app import db
from utils.serializers import iso


class Category(db.Model):
    __tablename__ = "categories"

    # Python attribute `id` maps to the database column `category_id`.
    id = db.Column("category_id", db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )

    # One category has many products.
    products = db.relationship("Product", back_populates="category")

    def to_dict(self, include_products=False):
        data = {
            "id": self.id,
            "category_name": self.category_name,
            "description": self.description,
            "created_at": iso(self.created_at),
        }
        if include_products:
            data["products"] = [
                product.to_dict()
                for product in sorted(self.products, key=lambda item: item.id)
            ]
        return data

    def __repr__(self):
        return f"<Category {self.id} {self.category_name}>"
