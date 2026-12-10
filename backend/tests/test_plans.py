import pytest
from app.models import Plan, PlanExercise

from tests.helpers import create_plan, create_workout


def plan_body(*exercise_ids):
    return {
        "name": "Тренировка ног и груди",
        "description": "Основной план",
        "exercises": [
            {"exercise_id": exercise_id, "target_sets": 2, "target_reps": 8}
            for exercise_id in exercise_ids
        ],
    }


@pytest.fixture
def own_plan(client, seed, user_headers):
    return create_plan(client, user_headers, seed["exercises"]["Жим лёжа"])


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/plans"),
        ("POST", "/api/plans"),
        ("GET", "/api/plans/1"),
        ("PUT", "/api/plans/1"),
        ("DELETE", "/api/plans/1"),
    ],
)
def test_plan_endpoint_requires_token(client, method, path):
    body = plan_body() if method in ("POST", "PUT") else None
    response = client.request(method, path, json=body)
    assert response.status_code == 401


def test_creation_numbers_exercises_in_request_order(client, seed, user_headers):
    ids = seed["exercises"]
    order = [ids["Приседания"], ids["Тяга штанги"], ids["Жим лёжа"]]
    response = client.post("/api/plans", json=plan_body(*order), headers=user_headers)
    assert response.status_code == 201
    exercises = response.json()["exercises"]
    assert [item["exercise_id"] for item in exercises] == order
    assert [item["position"] for item in exercises] == [1, 2, 3]


def test_duplicate_exercise_is_saved_at_two_positions(client, seed, user_headers):
    exercise_id = seed["exercises"]["Приседания"]
    response = client.post(
        "/api/plans", json=plan_body(exercise_id, exercise_id), headers=user_headers
    )
    assert response.status_code == 201
    saved = client.get(f"/api/plans/{response.json()['id']}", headers=user_headers)
    assert saved.status_code == 200
    first, second = saved.json()["exercises"]
    assert first["exercise_id"] == second["exercise_id"] == exercise_id
    assert first["id"] != second["id"]
    assert [first["position"], second["position"]] == [1, 2]


def test_creation_rejects_unknown_exercise(client, seed, user_headers, db_session):
    ids = seed["exercises"]
    body = plan_body(ids["Жим лёжа"], max(ids.values()) + 1)
    response = client.post("/api/plans", json=body, headers=user_headers)
    assert response.status_code == 400
    assert db_session.query(Plan).count() == 0
    assert db_session.query(PlanExercise).count() == 0


@pytest.mark.parametrize("field", ["target_sets", "target_reps"])
def test_creation_rejects_zero_sets_or_reps(client, seed, user_headers, field):
    body = plan_body(seed["exercises"]["Жим лёжа"])
    body["exercises"][0][field] = 0
    response = client.post("/api/plans", json=body, headers=user_headers)
    assert response.status_code == 422


@pytest.mark.parametrize("name", ["", "а" * 101], ids=["empty", "too-long"])
def test_invalid_name_leaves_no_partial_plan(
    client, seed, user_headers, db_session, name
):
    body = plan_body(seed["exercises"]["Жим лёжа"])
    body["name"] = name
    response = client.post("/api/plans", json=body, headers=user_headers)
    assert response.status_code == 422
    assert db_session.query(Plan).count() == 0
    assert db_session.query(PlanExercise).count() == 0


def test_get_own_plan(client, own_plan, user_headers):
    response = client.get(f"/api/plans/{own_plan['id']}", headers=user_headers)
    assert response.status_code == 200
    assert response.json() == own_plan


def test_get_other_users_plan_returns_404(client, own_plan, other_headers):
    response = client.get(f"/api/plans/{own_plan['id']}", headers=other_headers)
    assert response.status_code == 404


def test_get_missing_plan_returns_404(client, user_headers):
    response = client.get("/api/plans/1", headers=user_headers)
    assert response.status_code == 404


def test_put_updates_name_and_description(client, own_plan, user_headers):
    body = plan_body(own_plan["exercises"][0]["exercise_id"])
    body.update(name="Новый план", description="Новое описание")
    path = f"/api/plans/{own_plan['id']}"
    assert client.put(path, headers=user_headers, json=body).status_code == 200
    saved = client.get(path, headers=user_headers)
    assert saved.status_code == 200
    assert saved.json()["name"] == body["name"]
    assert saved.json()["description"] == body["description"]


def test_put_other_users_plan_returns_404(
    client, own_plan, other_headers, user_headers
):
    path = f"/api/plans/{own_plan['id']}"
    response = client.put(path, headers=other_headers, json=plan_body())
    assert response.status_code == 404
    assert client.get(path, headers=user_headers).json() == own_plan


@pytest.mark.parametrize(
    "expected_status", [400, 422], ids=["unknown-exercise", "zero-reps"]
)
def test_invalid_put_preserves_existing_plan(
    client, own_plan, seed, user_headers, expected_status
):
    ids = seed["exercises"]
    body = plan_body(ids["Приседания"], ids["Жим стоя"])
    if expected_status == 400:
        body["exercises"][1]["exercise_id"] = max(ids.values()) + 1
    else:
        body["exercises"][1]["target_reps"] = 0
    path = f"/api/plans/{own_plan['id']}"
    assert (
        client.put(path, headers=user_headers, json=body).status_code == expected_status
    )
    assert client.get(path, headers=user_headers).json() == own_plan


def test_delete_removes_plan_and_exercise_rows(
    client, own_plan, user_headers, db_session
):
    path = f"/api/plans/{own_plan['id']}"
    assert client.delete(path, headers=user_headers).status_code == 204
    assert client.get(path, headers=user_headers).status_code == 404
    assert db_session.query(PlanExercise).count() == 0


def test_delete_other_users_plan_returns_404_and_keeps_plan(
    client, own_plan, user_headers, other_headers
):
    path = f"/api/plans/{own_plan['id']}"
    assert client.delete(path, headers=other_headers).status_code == 404
    saved = client.get(path, headers=user_headers)
    assert saved.status_code == 200
    assert saved.json() == own_plan


def test_deleting_plan_keeps_workout_with_null_plan_id(client, own_plan, user_headers):
    workout = create_workout(client, user_headers, own_plan["id"])
    assert workout["plan_id"] == own_plan["id"]
    response = client.delete(f"/api/plans/{own_plan['id']}", headers=user_headers)
    assert response.status_code == 204
    workouts = client.get("/api/workouts", headers=user_headers)
    assert workouts.status_code == 200
    (saved,) = workouts.json()
    assert saved["id"] == workout["id"]
    assert saved["plan_id"] is None
