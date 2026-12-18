from app import db
from utils.serializers import iso


class User(db.Model):
    __tablename__ = "users"

    # Python attribute `id` maps to the database column `user_id` (Checkpoint 1 naming).
    id = db.Column("user_id", db.Integer, primary_key=True)
    # Added in Checkpoint 2 through a migration. Unique via uq_users_username below.
    username = db.Column(db.String(50), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone_number = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, nullable=False, server_default=db.text("true"))
    # Added in Checkpoint 2 through a migration. Existing rows get the default.
    role = db.Column(db.String(20), nullable=False, server_default="customer")
    # Default current timestamp (same as DEFAULT NOW() in schema.sql).
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )

    # One user has many orders.
    orders = db.relationship("Order", back_populates="user")

    __table_args__ = (
        db.UniqueConstraint("username", name="uq_users_username"),
        db.CheckConstraint("role IN ('customer', 'admin')", name="chk_users_role"),
    )

    def to_dict(self):
        """Public representation of a user. The password hash is never included."""
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": iso(self.created_at),
        }

    def __repr__(self):
        return f"<User {self.id} {self.username}>"
