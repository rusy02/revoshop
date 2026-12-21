# Description: Shared test setup. It points the app at revoshop_test, creates the tables from the models, empties the tables after every test, and provides factories (make_category, make_product, make_user, make_order) for preparing data.

import itertools
import os
from decimal import Decimal
from urllib.parse import urlsplit, urlunsplit

import pytest
from dotenv import load_dotenv
from sqlalchemy import insert, select, text
from werkzeug.security import generate_password_hash

# Load .env first so DATABASE_URL can be read, then point the app at the TEST database.
load_dotenv()


def build_test_database_url():
    """Use TEST_DATABASE_URL if it is set, otherwise DATABASE_URL with the database name replaced by revoshop_test."""
    explicit = os.getenv("TEST_DATABASE_URL")
    if explicit:
        return explicit
    base = os.getenv("DATABASE_URL")
    if not base:
        raise RuntimeError(
            "DATABASE_URL is not set. Create your .env file first (see .env.example)."
        )
    return urlunsplit(urlsplit(base)._replace(path="/revoshop_test"))


TEST_DATABASE_URL = build_test_database_url()
# Safety net: the tests drop and truncate tables, so they must never run on the development database.
if not urlsplit(TEST_DATABASE_URL).path.endswith("_test"):
    raise RuntimeError("Refusing to run: the test database name must end with '_test'.")

# This must happen BEFORE the app is imported, because the app reads DATABASE_URL when it starts.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from app import app as flask_app, db  # noqa: E402
from models import Category, Order, Product, User, order_items  # noqa: E402

_unique = itertools.count(1)


@pytest.fixture(scope="session", autouse=True)
def database():
    """Create all tables once from the models, and drop them when the test run ends."""
    flask_app.config.update(TESTING=True, DEBUG=False)
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    yield
    with flask_app.app_context():
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_tables(database):
    """Empty every table after each test so tests never affect each other."""
    yield
    with flask_app.app_context():
        db.session.remove()
        table_names = ", ".join(table.name for table in db.metadata.sorted_tables)
        db.session.execute(
            text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE")
        )
        db.session.commit()


@pytest.fixture()
def client():
    return flask_app.test_client()


@pytest.fixture()
def make_category():
    """Factory: stores a category in the database and returns it as a dictionary."""

    def _make(**overrides):
        number = next(_unique)
        data = {
            "category_name": f"Category {number}",
            "description": "Test category",
            **overrides,
        }
        with flask_app.app_context():
            category = Category(**data)
            db.session.add(category)
            db.session.commit()
            return category.to_dict()

    return _make


@pytest.fixture()
def make_product(make_category):
    """Factory: stores a product (creating a category if needed) and returns it as a dictionary."""

    def _make(**overrides):
        number = next(_unique)
        category_id = overrides.pop("category_id", None) or make_category()["id"]
        data = {
            "category_id": category_id,
            "product_name": f"Product {number}",
            "sku": f"TST-{number:04d}",
            "description": "Test product",
            "difficulty_level": "beginner",
            "estimated_duration_hours": 5,
            "price_idr": Decimal("150000.00"),
            **overrides,
        }
        with flask_app.app_context():
            product = Product(**data)
            db.session.add(product)
            db.session.commit()
            return product.to_dict()

    return _make


@pytest.fixture()
def make_user():
    """Factory: stores a user and returns it as a dictionary (use password=... to choose the password)."""

    def _make(**overrides):
        number = next(_unique)
        password = overrides.pop("password", "Password123!")
        data = {
            "username": f"user{number}",
            "full_name": f"User {number}",
            "email": f"user{number}@example.com",
            "password_hash": generate_password_hash(password),
            **overrides,
        }
        with flask_app.app_context():
            user = User(**data)
            db.session.add(user)
            db.session.commit()
            return user.to_dict()

    return _make


@pytest.fixture()
def make_order(make_user):
    """Factory: stores an order with items. `items` is a list of (product_id, quantity) tuples."""

    def _make(items, user_id=None, status="pending", payment_method="qris"):
        if user_id is None:
            user_id = make_user()["id"]
        with flask_app.app_context():
            product_ids = [product_id for product_id, _ in items]
            prices = {
                product.id: product.price_idr
                for product in db.session.execute(
                    select(Product).where(Product.id.in_(product_ids))
                ).scalars()
            }
            total = sum(
                (prices[product_id] * quantity for product_id, quantity in items),
                Decimal("0"),
            )
            order = Order(
                user_id=user_id,
                order_number=f"RVS-TEST-{next(_unique):04d}",
                order_status=status,
                payment_method=payment_method,
                total_amount_idr=total,
            )
            db.session.add(order)
            db.session.flush()
            db.session.execute(
                insert(order_items),
                [
                    {
                        "order_id": order.id,
                        "product_id": product_id,
                        "quantity": quantity,
                        "unit_price_idr": prices[product_id],
                    }
                    for product_id, quantity in items
                ],
            )
            db.session.commit()
            return order.to_dict(include_items=True)

    return _make
