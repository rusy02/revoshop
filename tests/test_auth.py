import pytest

PASSWORD = "Str0ngPass!2026"
INVALID_LOGIN = {"error": "Invalid email/username or password"}


# ---------- POST /auth/login ----------


def test_login_with_email(client, make_user):
    user = make_user(email="nadia@example.com", password=PASSWORD)
    response = client.post(
        "/auth/login", json={"email": "nadia@example.com", "password": PASSWORD}
    )
    body = response.get_json()
    assert response.status_code == 200
    assert body["message"] == "Login successful"
    assert body["user"]["id"] == user["id"]
    assert "password_hash" not in body["user"]


def test_login_with_email_ignores_case(client, make_user):
    make_user(email="nadia@example.com", password=PASSWORD)
    response = client.post(
        "/auth/login", json={"email": "NADIA@Example.com", "password": PASSWORD}
    )
    assert response.status_code == 200


def test_login_with_username(client, make_user):
    make_user(username="nadia_putri", password=PASSWORD)
    response = client.post(
        "/auth/login", json={"username": "nadia_putri", "password": PASSWORD}
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["username"] == "nadia_putri"


def test_login_with_a_user_created_through_the_api(client):
    payload = {
        "username": "api_user",
        "email": "api_user@example.com",
        "password": PASSWORD,
    }
    assert client.post("/users", json=payload).status_code == 201
    response = client.post(
        "/auth/login", json={"email": "api_user@example.com", "password": PASSWORD}
    )
    assert response.status_code == 200


def test_login_wrong_password(client, make_user):
    make_user(email="nadia@example.com", password=PASSWORD)
    response = client.post(
        "/auth/login", json={"email": "nadia@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_LOGIN


def test_login_unknown_user_gets_the_same_message(client):
    response = client.post(
        "/auth/login", json={"email": "ghost@example.com", "password": PASSWORD}
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_LOGIN


def test_login_with_unreadable_password_hash_is_rejected(client, make_user):
    # The users in sql/seed.sql have dummy hashes that can never match.
    make_user(
        email="seed@example.com", password_hash="$2b$12$thisIsADummyHashFromTheSeedFile"
    )
    response = client.post(
        "/auth/login", json={"email": "seed@example.com", "password": PASSWORD}
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_LOGIN


def test_login_inactive_account(client, make_user):
    make_user(email="gone@example.com", password=PASSWORD, is_active=False)
    response = client.post(
        "/auth/login", json={"email": "gone@example.com", "password": PASSWORD}
    )
    assert response.status_code == 403
    assert response.get_json() == {"error": "This account is inactive"}


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        pytest.param({}, "email", id="empty body"),
        pytest.param({"email": "nadia@example.com"}, "password", id="missing password"),
        pytest.param({"password": PASSWORD}, "email", id="missing email and username"),
        pytest.param(
            {"email": 5, "password": PASSWORD}, "email", id="email is a number"
        ),
    ],
)
def test_login_validation_errors(client, payload, bad_field):
    response = client.post("/auth/login", json=payload)
    body = response.get_json()
    assert response.status_code == 400
    assert body["error"] == "Validation failed"
    assert bad_field in body["errors"]


@pytest.mark.parametrize(
    "request_kwargs",
    [
        pytest.param(
            {"data": "not json", "content_type": "text/plain"}, id="plain text"
        ),
        pytest.param({"json": [1, 2, 3]}, id="json list"),
    ],
)
def test_login_requires_json_object(client, request_kwargs):
    response = client.post("/auth/login", **request_kwargs)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object"}


def test_login_rejects_get_requests(client):
    response = client.get("/auth/login")
    assert response.status_code == 405
