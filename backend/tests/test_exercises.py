import pytest


@pytest.mark.parametrize(
    "path", ["/api/muscle-groups", "/api/exercises", "/api/exercises/1"]
)
def test_directory_requires_token(client, path):
    assert client.get(path).status_code == 401


def test_exercises_list_primary_muscle_groups_first(client, seed, user_headers):
    response = client.get("/api/exercises", headers=user_headers)
    assert response.status_code == 200
    expected = {
        "Жим лёжа": [("Грудь", True), ("Плечи", False)],
        "Жим стоя": [("Плечи", True)],
        "Приседания": [("Ноги", True)],
        "Тяга штанги": [("Спина", True)],
    }
    groups = {item["name"]: item["muscle_groups"] for item in response.json()}
    for exercise, muscles in expected.items():
        assert groups[exercise] == [
            {"id": seed["muscle_groups"][name], "name": name, "is_primary": primary}
            for name, primary in muscles
        ]


@pytest.mark.parametrize(
    ("search", "expected"),
    [
        ("ЖИМ", ["Жим лёжа", "Жим стоя"]),
        ("танг", ["Тяга штанги"]),
        ("несуществующее", []),
    ],
)
def test_search_matches_substring_without_case(
    client, seed, user_headers, search, expected
):
    response = client.get(
        "/api/exercises", params={"search": search}, headers=user_headers
    )
    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == expected


def test_group_filter_matches_primary_and_secondary_muscles(client, seed, user_headers):
    params = {"muscle_group_id": seed["muscle_groups"]["Плечи"]}
    response = client.get("/api/exercises", params=params, headers=user_headers)
    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["Жим лёжа", "Жим стоя"]


def test_get_exercise_returns_requested_exercise(client, seed, user_headers):
    exercise_id = seed["exercises"]["Тяга штанги"]
    response = client.get(f"/api/exercises/{exercise_id}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["id"] == exercise_id
    assert response.json()["name"] == "Тяга штанги"


def test_get_unknown_exercise_returns_404(client, seed, user_headers):
    missing_id = max(seed["exercises"].values()) + 1
    response = client.get(f"/api/exercises/{missing_id}", headers=user_headers)
    assert response.status_code == 404
