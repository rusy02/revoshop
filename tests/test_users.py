import pytest

VALID_USER = {
    "username": "Budi_Santoso",
    "email": "Budi@Example.com",
    "password": "Str0ngPass!2026",
}

# ---------- POST /users (and the Checkpoint 2 URL /register) ----------


def test_register_user_success(client):
    response = client.post("/users", json=VALID_USER)
    body = response.get_json()
    assert response.status_code == 201
    assert body["username"] == "budi_santoso"  # stored in lower case
    assert body["email"] == "budi@example.com"
    assert body["full_name"] == "budi_santoso"  # defaults to the username
    assert body["role"] == "customer"
    assert body["is_active"] is True
    # The password and its hash are never returned.
    assert "password" not in body
    assert "password_hash" not in body


def test_register_user_with_optional_fields(client):
    payload = {
        **VALID_USER,
        "full_name": "Budi Santoso",
        "phone_number": "+62 812-1111-0001",
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 201
    assert response.get_json()["full_name"] == "Budi Santoso"


def test_register_url_from_checkpoint_2_still_works(client):
    response = client.post("/register", json=VALID_USER)
    assert response.status_code == 201
    assert response.get_json()["username"] == "budi_santoso"


INVALID_USER_CASES = [
    pytest.param({"username": None}, "username", id="username is null"),
    pytest.param({"username": "ab"}, "username", id="username too short"),
    pytest.param({"username": "bud i"}, "username", id="username with a space"),
    pytest.param({"email": "not-an-email"}, "email", id="email without @"),
    pytest.param(
        {"email": "budi@example"}, "email", id="email without a dot in the domain"
    ),
    pytest.param({"password": "short"}, "password", id="password too short"),
    pytest.param({"password": 12345678}, "password", id="password is a number"),
    pytest.param({"full_name": "x" * 101}, "full_name", id="full name too long"),
    pytest.param({"phone_number": "abc123"}, "phone_number", id="invalid phone number"),
    pytest.param({"role": "admin"}, "role", id="cannot choose a role"),
]


@pytest.mark.parametrize("changes, bad_field", INVALID_USER_CASES)
def test_register_user_validation_errors(client, changes, bad_field):
    response = client.post("/users", json={**VALID_USER, **changes})
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


def test_register_user_reports_every_missing_field(client):
    response = client.post("/users", json={})
    errors = response.get_json()["errors"]
    assert response.status_code == 400
    assert set(errors) == {"username", "email", "password"}


def test_register_user_duplicate_username(client, make_user):
    make_user(username="budi_santoso")
    response = client.post("/users", json=VALID_USER)
    body = response.get_json()
    assert response.status_code == 409
    assert body["error"] == "Username or email is already registered"
    assert body["errors"] == {"username": "Already taken"}


def test_register_user_duplicate_email_ignores_case(client, make_user):
    make_user(email="budi@example.com")
    response = client.post(
        "/users",
        json={**VALID_USER, "email": "BUDI@EXAMPLE.COM", "username": "another_name"},
    )
    body = response.get_json()
    assert response.status_code == 409
    assert body["errors"] == {"email": "Already registered"}


@pytest.mark.parametrize(
    "request_kwargs",
    [
        pytest.param(
            {"data": "not json", "content_type": "text/plain"}, id="plain text"
        ),
        pytest.param({"json": [1, 2, 3]}, id="json list"),
    ],
)
def test_register_user_requires_json_object(client, request_kwargs):
    response = client.post("/users", **request_kwargs)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


# ---------- GET /users/<id> ----------


def test_get_user(client, make_user):
    user = make_user(username="get_me")
    response = client.get(f"/users/{user['id']}")
    body = response.get_json()
    assert response.status_code == 200
    assert body["username"] == "get_me"
    assert "password_hash" not in body


def test_get_user_not_found(client):
    response = client.get("/users/9999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_get_user_with_invalid_id_returns_json_404(client):
    response = client.get("/users/abc")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Resource not found"}
