from flask import Flask, jsonify
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Keep JSON keys in the order we wrote them (id first) instead of alphabetical.
app.json.sort_keys = False

# Connect SQLAlchemy to the app (uses SQLALCHEMY_DATABASE_URI from config.py).
db = SQLAlchemy(app)

# Enable database migrations (adds the `flask db` commands).
migrate = Migrate(app, db)

# Imported after `db` exists, because these modules import `db` from this file.
import models  # noqa: E402,F401
from routes.auth_routes import auth_bp  # noqa: E402
from routes.category_routes import categories_bp  # noqa: E402
from routes.error_handlers import errors_bp  # noqa: E402
from routes.health_routes import health_bp  # noqa: E402
from routes.order_routes import orders_bp  # noqa: E402
from routes.product_routes import products_bp  # noqa: E402
from routes.user_routes import users_bp  # noqa: E402

app.register_blueprint(errors_bp)
app.register_blueprint(health_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(products_bp)
app.register_blueprint(categories_bp)
app.register_blueprint(users_bp)
app.register_blueprint(orders_bp)


@app.route("/")
def index():
    return jsonify({"message": "RevoShop API is running"}), 200
