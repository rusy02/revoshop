# Description: Three smoke tests proving the test setup works (home route, database connection, JSON 404).


def test_home_returns_status_message(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json() == {"message": "RevoShop API is running"}


def test_database_health_check(client):
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "connected"}


def test_unknown_url_returns_json_404(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Resource not found"}
