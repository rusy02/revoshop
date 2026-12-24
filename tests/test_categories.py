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


# ---------- POST /categories ----------


def test_create_category_success(client):
    response = client.post(
        "/categories",
        json={
            "category_name": "  Testing and QA  ",
            "description": "  pytest and Locust  ",
        },
    )
    body = response.get_json()
    assert response.status_code == 201
    assert body["category_name"] == "Testing and QA"  # surrounding spaces are removed
    assert body["description"] == "pytest and Locust"
    assert body["id"]
    assert body["created_at"]
    # The new category can be fetched afterwards.
    assert client.get(f"/categories/{body['id']}").status_code == 200


def test_create_category_without_description(client):
    response = client.post("/categories", json={"category_name": "No Description"})
    assert response.status_code == 201
    assert response.get_json()["description"] is None


INVALID_CATEGORY_CASES = [
    pytest.param({}, "category_name", id="missing name"),
    pytest.param({"category_name": "   "}, "category_name", id="blank name"),
    pytest.param({"category_name": 123}, "category_name", id="name is a number"),
    pytest.param({"category_name": "x" * 101}, "category_name", id="name too long"),
    pytest.param(
        {"category_name": "Valid", "description": ["list"]},
        "description",
        id="description is a list",
    ),
    pytest.param(
        {"category_name": "Valid", "color": "red"}, "color", id="unknown field"
    ),
]


@pytest.mark.parametrize("payload, bad_field", INVALID_CATEGORY_CASES)
def test_create_category_validation_errors(client, payload, bad_field):
    response = client.post("/categories", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_create_category_duplicate_name_ignores_case(client, make_category):
    make_category(category_name="DevOps and Cloud")
    response = client.post("/categories", json={"category_name": "devops and cloud"})
    assert response.status_code == 409
    assert response.get_json() == {"error": "A category with this name already exists"}


@pytest.mark.parametrize(
    "request_kwargs",
    [
        pytest.param(
            {"data": "not json", "content_type": "text/plain"}, id="plain text"
        ),
        pytest.param({"json": [1, 2, 3]}, id="json list"),
    ],
)
def test_create_category_requires_json_object(client, request_kwargs):
    response = client.post("/categories", **request_kwargs)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


# ---------- PUT /categories/<id> ----------


def test_update_category_success(client, make_category):
    category = make_category(category_name="Old Name")
    response = client.put(
        f"/categories/{category['id']}",
        json={"category_name": "New Name", "description": "New description"},
    )
    body = response.get_json()
    assert response.status_code == 200
    assert body["category_name"] == "New Name"
    assert body["description"] == "New description"
    # The change is stored.
    assert (
        client.get(f"/categories/{category['id']}").get_json()["category_name"]
        == "New Name"
    )


def test_update_category_partial_keeps_other_fields(client, make_category):
    category = make_category(category_name="Keep Me", description="Old description")
    response = client.put(
        f"/categories/{category['id']}", json={"description": "Only this changes"}
    )
    body = response.get_json()
    assert response.status_code == 200
    assert body["category_name"] == "Keep Me"
    assert body["description"] == "Only this changes"


def test_update_category_not_found(client):
    response = client.put("/categories/9999", json={"description": "x"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "Category not found"}


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        pytest.param({"category_name": "   "}, "category_name", id="blank name"),
        pytest.param({}, "body", id="empty body"),
        pytest.param({"color": "red"}, "color", id="unknown field"),
        pytest.param({"description": 5}, "description", id="description is a number"),
    ],
)
def test_update_category_validation_errors(client, make_category, payload, bad_field):
    category = make_category()
    response = client.put(f"/categories/{category['id']}", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_update_category_duplicate_name(client, make_category):
    make_category(category_name="Taken Name")
    other = make_category(category_name="Other Name")
    response = client.put(
        f"/categories/{other['id']}", json={"category_name": "taken name"}
    )
    assert response.status_code == 409
    assert response.get_json() == {"error": "A category with this name already exists"}


def test_update_category_can_change_the_case_of_its_own_name(client, make_category):
    category = make_category(category_name="Case Test")
    response = client.put(
        f"/categories/{category['id']}", json={"category_name": "case test"}
    )
    assert response.status_code == 200
    assert response.get_json()["category_name"] == "case test"


# ---------- DELETE /categories/<id> ----------


def test_delete_category_success(client, make_category):
    category = make_category()
    response = client.delete(f"/categories/{category['id']}")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Category deleted", "id": category["id"]}
    assert client.get(f"/categories/{category['id']}").status_code == 404


def test_delete_category_not_found(client):
    response = client.delete("/categories/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Category not found"}


def test_delete_category_blocked_when_it_has_products(client, make_product):
    product = make_product()
    response = client.delete(f"/categories/{product['category_id']}")
    assert response.status_code == 409
    assert "still has 1 product" in response.get_json()["error"]
    # Both the category and its product are still there.
    assert client.get(f"/categories/{product['category_id']}").status_code == 200
    assert client.get(f"/products/{product['id']}").status_code == 200
