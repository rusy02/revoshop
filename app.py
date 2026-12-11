from flask import Flask, jsonify

from routes.product_routes import products_bp

app = Flask(__name__)

# Keep JSON keys in the order we wrote them (id first) instead of alphabetical.
app.json.sort_keys = False

app.register_blueprint(products_bp)


@app.route("/")
def index():
    return jsonify({"message": "RevoShop API is running"}), 200
