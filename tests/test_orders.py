from decimal import Decimal

import pytest

REMOVE = object()  # marker: remove this field from the payload


def build_payload(user_id, product_id, **changes):
    """A valid order payload. Pass field=value to change a field, or field=REMOVE to drop it."""
    payload = {
        "user_id": user_id,
        "payment_method": "qris",
        "items": [{"product_id": product_id, "quantity": 2}],
    }
    for field, value in changes.items():
        if value is REMOVE:
            payload.pop(field, None)
        else:
            payload[field] = value
    return payload


# ---------- GET /orders and GET /orders/<id> ----------


def test_list_orders_of_a_user_newest_first(
    client, make_user, make_product, make_order
):
    user = make_user()
    other_user = make_user()
    product = make_product()
    first = make_order([(product["id"], 1)], user_id=user["id"])
    second = make_order([(product["id"], 2)], user_id=user["id"])
    make_order([(product["id"], 1)], user_id=other_user["id"])  # must not appear
    response = client.get(f"/orders?user_id={user['id']}")
    body = response.get_json()
    assert response.status_code == 200
    assert [order["id"] for order in body] == [second["id"], first["id"]]
    assert all(order["user_id"] == user["id"] for order in body)


def test_list_orders_for_a_user_without_orders(client, make_user):
    user = make_user()
    response = client.get(f"/orders?user_id={user['id']}")
    assert response.status_code == 200
    assert response.get_json() == []


@pytest.mark.parametrize(
    "query, expected_message",
    [
        pytest.param("", "Query parameter user_id is required", id="missing user_id"),
        pytest.param(
            "?user_id=abc", "Must be a positive whole number", id="user_id is text"
        ),
        pytest.param(
            "?user_id=0", "Must be a positive whole number", id="user_id is zero"
        ),
    ],
)
def test_list_orders_requires_a_valid_user_id(client, query, expected_message):
    response = client.get(f"/orders{query}")
    body = response.get_json()
    assert response.status_code == 400
    assert body["errors"]["user_id"] == expected_message


def test_list_orders_unknown_user(client):
    response = client.get("/orders?user_id=9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_get_order_with_items_and_product_details(client, make_product, make_order):
    first = make_product(price_idr=Decimal("100000.00"))
    second = make_product(price_idr=Decimal("250000.00"))
    order = make_order([(first["id"], 2), (second["id"], 1)])
    response = client.get(f"/orders/{order['id']}")
    body = response.get_json()
    assert response.status_code == 200
    assert body["id"] == order["id"]
    assert body["total_amount_idr"] == 450000.0
    assert [item["product"]["id"] for item in body["items"]] == [
        first["id"],
        second["id"],
    ]
    assert body["items"][0]["product"]["sku"] == first["sku"]
    assert body["items"][0]["quantity"] == 2
    assert body["items"][0]["unit_price_idr"] == 100000.0
    assert body["items"][0]["line_total_idr"] == 200000.0


def test_get_order_not_found(client):
    response = client.get("/orders/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Order not found"}


def test_get_order_with_invalid_id_returns_json_404(client):
    response = client.get("/orders/abc")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Resource not found"}


# ---------- POST /orders ----------


def test_create_order_success(client, make_user, make_product):
    user = make_user()
    first = make_product(price_idr=Decimal("100000.00"))
    second = make_product(price_idr=Decimal("250000.00"))
    payload = {
        "user_id": user["id"],
        "payment_method": "QRIS",
        "items": [
            {"product_id": first["id"], "quantity": 2},
            {"product_id": second["id"], "quantity": 1},
        ],
    }
    response = client.post("/orders", json=payload)
    body = response.get_json()
    assert response.status_code == 201
    assert body["user_id"] == user["id"]
    assert body["order_status"] == "pending"
    assert body["payment_method"] == "qris"
    assert (
        body["total_amount_idr"] == 450000.0
    )  # 2 x 100000 + 1 x 250000, calculated by the server
    assert body["paid_at"] is None
    assert body["order_number"].startswith("RVS-")
    assert body["order_number"].endswith(f"-{body['id']:04d}")
    assert [item["quantity"] for item in body["items"]] == [2, 1]
    assert body["items"][0]["line_total_idr"] == 200000.0
    # The new order can be fetched afterwards.
    assert client.get(f"/orders/{body['id']}").status_code == 200


def test_create_order_keeps_the_price_from_purchase_time(
    client, make_user, make_product
):
    user = make_user()
    product = make_product(price_idr=Decimal("100000.00"))
    order = client.post(
        "/orders", json=build_payload(user["id"], product["id"])
    ).get_json()
    # The product gets more expensive after the purchase.
    assert (
        client.put(f"/products/{product['id']}", json={"price_idr": 999000}).status_code
        == 200
    )
    body = client.get(f"/orders/{order['id']}").get_json()
    assert body["items"][0]["unit_price_idr"] == 100000.0
    assert body["total_amount_idr"] == 200000.0


def test_create_order_merges_the_same_product_listed_twice(
    client, make_user, make_product
):
    user = make_user()
    product = make_product(price_idr=Decimal("100000.00"))
    items = [
        {"product_id": product["id"], "quantity": 1},
        {"product_id": product["id"], "quantity": 2},
    ]
    response = client.post(
        "/orders", json=build_payload(user["id"], product["id"], items=items)
    )
    body = response.get_json()
    assert response.status_code == 201
    assert len(body["items"]) == 1
    assert body["items"][0]["quantity"] == 3
    assert body["total_amount_idr"] == 300000.0


INVALID_ORDER_CASES = [
    pytest.param({"user_id": REMOVE}, "user_id", id="missing user_id"),
    pytest.param({"user_id": "abc"}, "user_id", id="user_id is text"),
    pytest.param(
        {"payment_method": REMOVE}, "payment_method", id="missing payment method"
    ),
    pytest.param(
        {"payment_method": "cash"}, "payment_method", id="unknown payment method"
    ),
    pytest.param({"items": REMOVE}, "items", id="missing items"),
    pytest.param({"items": []}, "items", id="empty items"),
    pytest.param({"items": "one"}, "items", id="items is not a list"),
    pytest.param({"items": [5]}, "items[0]", id="item is not an object"),
    pytest.param(
        {"items": [{"product_id": 1, "quantity": 0}]},
        "items[0].quantity",
        id="quantity zero",
    ),
    pytest.param(
        {"items": [{"product_id": 1, "quantity": 101}]},
        "items[0].quantity",
        id="quantity too large",
    ),
    pytest.param(
        {"items": [{"product_id": 1, "quantity": "many"}]},
        "items[0].quantity",
        id="quantity is text",
    ),
    pytest.param(
        {"items": [{"product_id": 0, "quantity": 1}]},
        "items[0].product_id",
        id="product_id zero",
    ),
    pytest.param(
        {"items": [{"product_id": 1, "quantity": 1, "price": 1}]},
        "items[0].price",
        id="unknown item field",
    ),
    pytest.param({"status": "paid"}, "status", id="unknown field"),
    pytest.param(
        {"items": [{"product_id": n, "quantity": 1} for n in range(1, 52)]},
        "items",
        id="too many items",
    ),
]


@pytest.mark.parametrize("changes, bad_field", INVALID_ORDER_CASES)
def test_create_order_validation_errors(
    client, make_user, make_product, changes, bad_field
):
    user = make_user()
    product = make_product()
    payload = build_payload(user["id"], product["id"])
    for field, value in changes.items():
        if value is REMOVE:
            payload.pop(field, None)
        else:
            payload[field] = value
    response = client.post("/orders", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_create_order_unknown_user(client, make_product):
    product = make_product()
    response = client.post("/orders", json=build_payload(9999, product["id"]))
    assert response.status_code == 400
    assert response.get_json()["errors"] == {"user_id": "User does not exist"}


def test_create_order_inactive_user(client, make_user, make_product):
    user = make_user(is_active=False)
    product = make_product()
    response = client.post("/orders", json=build_payload(user["id"], product["id"]))
    assert response.status_code == 400
    assert response.get_json()["errors"] == {"user_id": "User account is inactive"}


def test_create_order_unknown_product(client, make_user):
    user = make_user()
    response = client.post("/orders", json=build_payload(user["id"], 9999))
    assert response.status_code == 400
    assert "Unknown product ids" in response.get_json()["errors"]["items"]


def test_create_order_product_not_for_sale(client, make_user, make_product):
    user = make_user()
    product = make_product(is_active=False)
    response = client.post("/orders", json=build_payload(user["id"], product["id"]))
    assert response.status_code == 400
    assert "not for sale" in response.get_json()["errors"]["items"]


@pytest.mark.parametrize(
    "request_kwargs",
    [
        pytest.param(
            {"data": "not json", "content_type": "text/plain"}, id="plain text"
        ),
        pytest.param({"json": [1, 2, 3]}, id="json list"),
    ],
)
def test_create_order_requires_json_object(client, request_kwargs):
    response = client.post("/orders", **request_kwargs)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


# ---------- PUT /orders/<id> ----------


def test_update_order_to_paid_sets_paid_at(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)])
    response = client.put(f"/orders/{order['id']}", json={"order_status": "paid"})
    body = response.get_json()
    assert response.status_code == 200
    assert body["order_status"] == "paid"
    assert body["paid_at"] is not None
    assert body["items"]  # the response includes the order items


def test_update_order_pending_to_cancelled(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)])
    response = client.put(f"/orders/{order['id']}", json={"order_status": "cancelled"})
    body = response.get_json()
    assert response.status_code == 200
    assert body["order_status"] == "cancelled"
    assert body["paid_at"] is None


def test_update_order_paid_to_refunded(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)], status="paid")
    response = client.put(f"/orders/{order['id']}", json={"order_status": "refunded"})
    assert response.status_code == 200
    assert response.get_json()["order_status"] == "refunded"


@pytest.mark.parametrize(
    "current, attempted",
    [
        pytest.param("cancelled", "paid", id="cancelled to paid"),
        pytest.param("refunded", "paid", id="refunded to paid"),
        pytest.param("paid", "cancelled", id="paid to cancelled"),
        pytest.param("pending", "refunded", id="pending to refunded"),
    ],
)
def test_update_order_rejects_invalid_status_changes(
    client, make_product, make_order, current, attempted
):
    product = make_product()
    order = make_order([(product["id"], 1)], status=current)
    response = client.put(f"/orders/{order['id']}", json={"order_status": attempted})
    assert response.status_code == 409
    assert response.get_json() == {
        "error": f"Cannot change an order from '{current}' to '{attempted}'"
    }


def test_update_order_payment_method_while_pending(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)], payment_method="qris")
    response = client.put(f"/orders/{order['id']}", json={"payment_method": "E_Wallet"})
    assert response.status_code == 200
    assert response.get_json()["payment_method"] == "e_wallet"


def test_update_order_payment_method_after_payment_is_blocked(
    client, make_product, make_order
):
    product = make_product()
    order = make_order([(product["id"], 1)], status="paid", payment_method="qris")
    response = client.put(f"/orders/{order['id']}", json={"payment_method": "e_wallet"})
    assert response.status_code == 409
    assert "only be changed while the order is pending" in response.get_json()["error"]


def test_update_order_with_the_same_status_changes_nothing(
    client, make_product, make_order
):
    product = make_product()
    order = make_order([(product["id"], 1)])
    response = client.put(f"/orders/{order['id']}", json={"order_status": "pending"})
    assert response.status_code == 200
    assert response.get_json()["order_status"] == "pending"


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        pytest.param({"order_status": "shipped"}, "order_status", id="unknown status"),
        pytest.param(
            {"payment_method": "cash"}, "payment_method", id="unknown payment method"
        ),
        pytest.param({}, "body", id="empty body"),
        pytest.param(
            {"total_amount_idr": 1}, "total_amount_idr", id="cannot change the total"
        ),
    ],
)
def test_update_order_validation_errors(
    client, make_product, make_order, payload, bad_field
):
    product = make_product()
    order = make_order([(product["id"], 1)])
    response = client.put(f"/orders/{order['id']}", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_update_order_not_found(client):
    response = client.put("/orders/9999", json={"order_status": "paid"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "Order not found"}


def test_update_order_requires_json_object(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)])
    response = client.put(
        f"/orders/{order['id']}", data="not json", content_type="text/plain"
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


# ---------- DELETE /orders/<id> ----------


def test_delete_order_removes_the_order_and_its_items(client, make_product, make_order):
    product = make_product()
    order = make_order([(product["id"], 1)], status="paid")
    # While the paid order exists, the product cannot be deleted.
    assert client.delete(f"/products/{product['id']}").status_code == 409

    response = client.delete(f"/orders/{order['id']}")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Order deleted", "id": order["id"]}
    assert client.get(f"/orders/{order['id']}").status_code == 404
    # The product is still there, and now it can be deleted because its order items are gone.
    assert client.get(f"/products/{product['id']}").status_code == 200
    assert client.delete(f"/products/{product['id']}").status_code == 200


def test_delete_order_not_found(client):
    response = client.delete("/orders/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Order not found"}
