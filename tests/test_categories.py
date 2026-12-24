import pytest

# ---------- GET /categories ----------


def test_list_categories_empty(client):
    response = client.get("/categories")
    assert response.status_code == 200
    assert response.get_json() == []


def test_list_categories_returns_all_categories_in_order(client, make_category):
    make_category(category_name="Alpha")
    make_category(category_name="Beta")
    response = client.get("/categories")
    body = response.get_json()
    assert response.status_code == 200
    assert [item["category_name"] for item in body] == ["Alpha", "Beta"]
    assert set(body[0]) == {"id", "category_name", "description", "created_at"}


def test_list_categories_rejects_unsupported_method(client):
    response = client.patch("/categories")
    assert response.status_code == 405
    assert response.get_json() == {"error": "Method not allowed for this URL"}


# ---------- GET /categories/<id> ----------


def test_get_category_with_its_products(client, make_category, make_product):
    category = make_category(category_name="API Development")
    first = make_product(category_id=category["id"], product_name="One")
    second = make_product(category_id=category["id"], product_name="Two")
    make_product()  # a product in another category must not appear
    response = client.get(f"/categories/{category['id']}")
    body = response.get_json()
    assert response.status_code == 200
    assert body["category_name"] == "API Development"
    assert [product["id"] for product in body["products"]] == [
        first["id"],
        second["id"],
    ]


def test_get_category_without_products(client, make_category):
    category = make_category()
    response = client.get(f"/categories/{category['id']}")
    assert response.status_code == 200
    assert response.get_json()["products"] == []


@pytest.mark.parametrize("category_id", [9999, 0])
def test_get_category_not_found(client, category_id):
    response = client.get(f"/categories/{category_id}")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Category not found"}


def test_get_category_with_invalid_id_returns_json_404(client):
    response = client.get("/categories/abc")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Resource not found"}
