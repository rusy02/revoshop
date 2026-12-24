from datetime import datetime
from decimal import Decimal

import pytest

REMOVE = object()  # marker: remove this field from the payload


def build_payload(category_id, **changes):
    """A valid product payload. Pass field=value to change a field, or field=REMOVE to drop it."""
    payload = {
        "category_id": category_id,
        "product_name": "Building REST APIs with Flask",
        "sku": "API-DEV-900",
        "description": "Build, test, and load-test a Flask API.",
        "difficulty_level": "intermediate",
        "estimated_duration_hours": 14,
        "price_idr": 329000,
    }
    for field, value in changes.items():
        if value is REMOVE:
            payload.pop(field, None)
        else:
            payload[field] = value
    return payload


# ---------- GET /products and GET /products/<id> ----------


def test_list_products_empty(client):
    response = client.get("/products")
    assert response.status_code == 200
    assert response.get_json() == []


def test_list_products_returns_all_products(client, make_product):
    first = make_product(product_name="Alpha")
    second = make_product(product_name="Beta")
    response = client.get("/products")
    assert response.status_code == 200
    assert [item["id"] for item in response.get_json()] == [first["id"], second["id"]]


def test_get_product(client, make_product):
    product = make_product(sku="TST-GET", price_idr=Decimal("123000.00"))
    response = client.get(f"/products/{product['id']}")
    body = response.get_json()
    assert response.status_code == 200
    assert body["id"] == product["id"]
    assert body["sku"] == "TST-GET"
    assert body["price_idr"] == 123000.0
    assert body["category_name"]


def test_get_product_not_found(client):
    response = client.get("/products/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Product not found"}


def test_get_product_with_invalid_id_returns_json_404(client):
    response = client.get("/products/abc")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Resource not found"}


# ---------- POST /products ----------


def test_create_product_success(client, make_category):
    category = make_category()
    response = client.post(
        "/products", json=build_payload(category["id"], sku="api-dev-900")
    )
    body = response.get_json()
    assert response.status_code == 201
    assert body["sku"] == "API-DEV-900"  # SKUs are stored in upper case
    assert body["price_idr"] == 329000.0
    assert body["is_active"] is True
    assert body["category_name"] == category["category_name"]
    # The new product can be fetched afterwards.
    assert client.get(f"/products/{body['id']}").status_code == 200


INVALID_CREATE_CASES = [
    pytest.param({"product_name": REMOVE}, "product_name", id="missing name"),
    pytest.param({"product_name": "   "}, "product_name", id="blank name"),
    pytest.param({"product_name": "x" * 151}, "product_name", id="name too long"),
    pytest.param({"sku": REMOVE}, "sku", id="missing sku"),
    pytest.param({"sku": "AB CD"}, "sku", id="sku with a space"),
    pytest.param(
        {"difficulty_level": "expert"}, "difficulty_level", id="unknown difficulty"
    ),
    pytest.param({"price_idr": -1}, "price_idr", id="negative price"),
    pytest.param({"price_idr": "10.123"}, "price_idr", id="price with 3 decimals"),
    pytest.param({"price_idr": "free"}, "price_idr", id="price is text"),
    pytest.param(
        {"estimated_duration_hours": 0}, "estimated_duration_hours", id="zero hours"
    ),
    pytest.param(
        {"estimated_duration_hours": 2.5},
        "estimated_duration_hours",
        id="fractional hours",
    ),
    pytest.param({"is_active": "yes"}, "is_active", id="is_active is text"),
    pytest.param({"price": 1}, "price", id="unknown field"),
]


@pytest.mark.parametrize("changes, bad_field", INVALID_CREATE_CASES)
def test_create_product_validation_errors(client, make_category, changes, bad_field):
    category = make_category()
    response = client.post("/products", json=build_payload(category["id"], **changes))
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_create_product_unknown_category(client):
    response = client.post("/products", json=build_payload(9999))
    assert response.status_code == 400
    assert "category_id" in response.get_json()["errors"]


def test_create_product_duplicate_sku(client, make_product):
    existing = make_product(sku="DUP-001")
    response = client.post(
        "/products", json=build_payload(existing["category_id"], sku="dup-001")
    )
    assert response.status_code == 409
    assert "SKU" in response.get_json()["error"]


@pytest.mark.parametrize(
    "request_kwargs",
    [
        pytest.param(
            {"data": "not json", "content_type": "text/plain"}, id="plain text"
        ),
        pytest.param({"json": [1, 2, 3]}, id="json list"),
    ],
)
def test_create_product_requires_json_object(client, request_kwargs):
    response = client.post("/products", **request_kwargs)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


# ---------- PUT /products/<id> ----------


def test_update_product_success(client, make_product):
    product = make_product(price_idr=Decimal("100000.00"))
    response = client.put(
        f"/products/{product['id']}",
        json={"price_idr": 249000.5, "product_name": "Renamed Product"},
    )
    body = response.get_json()
    assert response.status_code == 200
    assert body["price_idr"] == 249000.5
    assert body["product_name"] == "Renamed Product"
    assert body["sku"] == product["sku"]  # fields that were not sent stay the same
    assert datetime.fromisoformat(body["updated_at"]) > datetime.fromisoformat(
        body["created_at"]
    )
    # The change is stored.
    assert client.get(f"/products/{product['id']}").get_json()["price_idr"] == 249000.5


def test_update_product_not_found(client):
    response = client.put("/products/9999", json={"price_idr": 1000})
    assert response.status_code == 404
    assert response.get_json() == {"error": "Product not found"}


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        pytest.param({"price_idr": -5}, "price_idr", id="negative price"),
        pytest.param({}, "body", id="empty body"),
        pytest.param({"price": 1000}, "price", id="unknown field"),
    ],
)
def test_update_product_validation_errors(client, make_product, payload, bad_field):
    product = make_product()
    response = client.put(f"/products/{product['id']}", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_update_product_unknown_category(client, make_product):
    product = make_product()
    response = client.put(f"/products/{product['id']}", json={"category_id": 9999})
    assert response.status_code == 400
    assert "category_id" in response.get_json()["errors"]


def test_update_product_duplicate_sku(client, make_product):
    make_product(sku="TAKEN-001")
    other = make_product(sku="OTHER-001")
    response = client.put(f"/products/{other['id']}", json={"sku": "taken-001"})
    assert response.status_code == 409


def test_update_product_can_keep_its_own_sku(client, make_product):
    product = make_product(sku="KEEP-001")
    response = client.put(
        f"/products/{product['id']}", json={"sku": "keep-001", "price_idr": 175000}
    )
    assert response.status_code == 200
    assert response.get_json()["sku"] == "KEEP-001"


# ---------- DELETE /products/<id> ----------


def test_delete_product_success(client, make_product):
    product = make_product()
    response = client.delete(f"/products/{product['id']}")
    assert response.status_code == 200
    assert response.get_json()["message"] == "Product deleted"
    assert client.get(f"/products/{product['id']}").status_code == 404


def test_delete_product_not_found(client):
    response = client.delete("/products/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Product not found"}


@pytest.mark.parametrize("status", ["pending", "paid"])
def test_delete_product_blocked_by_active_order(
    client, make_product, make_order, status
):
    product = make_product()
    make_order([(product["id"], 1)], status=status)
    response = client.delete(f"/products/{product['id']}")
    assert response.status_code == 409
    assert "active order" in response.get_json()["error"]
    assert (
        client.get(f"/products/{product['id']}").status_code == 200
    )  # the product is still there


@pytest.mark.parametrize("status", ["cancelled", "refunded"])
def test_delete_product_blocked_by_order_history(
    client, make_product, make_order, status
):
    product = make_product()
    make_order([(product["id"], 1)], status=status)
    response = client.delete(f"/products/{product['id']}")
    assert response.status_code == 409
    assert "order history" in response.get_json()["error"]
