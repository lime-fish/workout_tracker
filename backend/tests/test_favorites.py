import pytest


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/favorites"),
        ("POST", "/api/favorites/1"),
        ("DELETE", "/api/favorites/1"),
    ],
)
def test_favorites_require_token(client, method, path):
    assert client.request(method, path).status_code == 401


@pytest.fixture
def favorite_id(client, seed, user_headers):
    exercise_id = seed["exercises"]["Жим лёжа"]
    response = client.post(f"/api/favorites/{exercise_id}", headers=user_headers)
    assert response.status_code == 201
    return exercise_id


def favorite_flags(client, headers):
    response = client.get("/api/exercises", headers=headers)
    assert response.status_code == 200
    return {item["id"]: item["is_favorite"] for item in response.json()}


def test_added_exercise_appears_in_favorites(client, user_headers, favorite_id):
    response = client.get("/api/favorites", headers=user_headers)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [favorite_id]


def test_adding_favorite_twice_keeps_one_entry(client, user_headers, favorite_id):
    response = client.post(f"/api/favorites/{favorite_id}", headers=user_headers)
    assert response.status_code == 201
    favorites = client.get("/api/favorites", headers=user_headers)
    assert favorites.status_code == 200
    assert [item["id"] for item in favorites.json()] == [favorite_id]


def test_adding_unknown_exercise_returns_404(client, seed, user_headers):
    missing_id = max(seed["exercises"].values()) + 1
    response = client.post(f"/api/favorites/{missing_id}", headers=user_headers)
    assert response.status_code == 404


def test_deleting_favorite_twice_returns_204(client, user_headers, favorite_id):
    path = f"/api/favorites/{favorite_id}"
    assert client.delete(path, headers=user_headers).status_code == 204
    assert client.delete(path, headers=user_headers).status_code == 204


def test_other_user_has_empty_favorites(client, other_headers, favorite_id):
    response = client.get("/api/favorites", headers=other_headers)
    assert response.status_code == 200
    assert response.json() == []

