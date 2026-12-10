import pytest
from app.models import WorkoutSet

from tests.helpers import complete_all_sets, create_plan, create_workout, patch_set


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/api/workouts", None),
        ("POST", "/api/workouts", {"plan_id": 1}),
        ("GET", "/api/workouts/1", None),
        ("PATCH", "/api/workouts/1", {"status": "skipped"}),
        ("DELETE", "/api/workouts/1", None),
        ("POST", "/api/workouts/1/sets", {"exercise_id": 1}),
        ("PATCH", "/api/workouts/1/sets/1", {"status": "done"}),
        ("DELETE", "/api/workouts/1/sets/1", None),
    ],
)
def test_workout_endpoint_requires_token(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 401


def test_create_copies_plan_name_reps_and_numbers_sets_per_exercise(
    client, user_headers, seed
):
    bench = seed["exercises"]["Жим лёжа"]
    squat = seed["exercises"]["Приседания"]
    body = {
        "name": "Силовая",
        "description": "Два упражнения",
        "exercises": [
            {"exercise_id": bench, "target_sets": 3, "target_reps": 8},
            {"exercise_id": squat, "target_sets": 2, "target_reps": 12},
        ],
    }
    plan = client.post("/api/plans", headers=user_headers, json=body)
    assert plan.status_code == 201
    result = create_workout(client, user_headers, plan.json()["id"])
    assert result["name"] == body["name"]
    assert len(result["sets"]) == 5
    for exercise_id, reps, numbers in [(bench, 8, [1, 2, 3]), (squat, 12, [1, 2])]:
        sets = [s for s in result["sets"] if s["exercise_id"] == exercise_id]
        assert [s["set_number"] for s in sets] == numbers
        for item in sets:
            assert (item["reps"], item["status"], item["weight"]) == (
                reps,
                "planned",
                None,
            )


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        ("2026-10-10T15:30:12", "2026-10-10T15:30:12"),
        ("2026-10-10T00:30:12+01:00", "2026-10-09T23:30:12"),
    ],
)
def test_supplied_date_is_stored_in_utc(
    client, user_headers, workout_plan, date, expected
):
    result = create_workout(client, user_headers, workout_plan["id"], date)
    saved = client.get(f"/api/workouts/{result['id']}", headers=user_headers)
    assert saved.status_code == 200
    assert saved.json()["date"] == expected


def test_create_rejects_another_users_plan(client, workout_plan, other_headers):
    response = client.post(
        "/api/workouts", headers=other_headers, json={"plan_id": workout_plan["id"]}
    )
    assert response.status_code == 404


def test_create_rejects_missing_plan(client, user_headers):
    assert (
        client.post(
            "/api/workouts", headers=user_headers, json={"plan_id": 1}
        ).status_code
        == 404
    )


def test_weight_comes_from_latest_completed_set_by_workout_date(
    client, user_headers, workout_plan
):
    plan_id = workout_plan["id"]
    # Более старую тренировку записываем позже, чтобы порядок id отличался от порядка дат.
    latest = create_workout(client, user_headers, plan_id, "2026-10-12T09:00:00")
    patch_set(client, user_headers, latest, weight=70, status="done")
    patch_set(client, user_headers, latest, 1, weight=80, status="done")
    older = create_workout(client, user_headers, plan_id, "2026-10-10T09:00:00")
    patch_set(client, user_headers, older, weight=90, status="done")
    result = create_workout(client, user_headers, plan_id)
    assert [s["weight"] for s in result["sets"]] == [80, 80]


def test_list_returns_only_own_workouts_newest_first(
    client, workout_plan, user_headers, other_headers
):
    newer = create_workout(
        client, user_headers, workout_plan["id"], "2026-10-12T09:00:00"
    )
    older = create_workout(
        client, user_headers, workout_plan["id"], "2026-10-11T09:00:00"
    )
    other_plan = create_plan(
        client, other_headers, workout_plan["exercises"][0]["exercise_id"]
    )
    create_workout(client, other_headers, other_plan["id"])
    response = client.get("/api/workouts", headers=user_headers)
    assert response.status_code == 200
    assert [w["id"] for w in response.json()] == [newer["id"], older["id"]]


def test_list_filters_by_status(client, workout, user_headers):
    complete_all_sets(client, user_headers, workout)
    create_workout(client, user_headers, workout["plan_id"])
    response = client.get(
        "/api/workouts", headers=user_headers, params={"status": "done"}
    )
    assert response.status_code == 200
    assert [w["id"] for w in response.json()] == [workout["id"]]


def test_list_includes_both_time_bounds(client, workout_plan, user_headers):
    dates = [f"2026-10-12T09:00:0{i}" for i in range(4)]
    rows = [
        create_workout(client, user_headers, workout_plan["id"], date) for date in dates
    ]
    response = client.get(
        "/api/workouts",
        headers=user_headers,
        params={"date_from": dates[1], "date_to": dates[2]},
    )
    assert response.status_code == 200
    assert [w["id"] for w in response.json()] == [rows[2]["id"], rows[1]["id"]]


def test_list_rejects_unknown_status(client, user_headers):
    response = client.get(
        "/api/workouts", headers=user_headers, params={"status": "unknown"}
    )
    assert response.status_code == 422

def test_get_missing_workout_returns_404(client, user_headers):
    assert client.get("/api/workouts/1", headers=user_headers).status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_other_users_workout_is_not_accessible(client, workout, other_headers, method):
    body = {"status": "skipped"} if method == "PATCH" else None
    response = client.request(
        method, f"/api/workouts/{workout['id']}", headers=other_headers, json=body
    )
    assert response.status_code == 404


def test_delete_removes_workout_and_sets(client, workout, user_headers, db_session):
    path = f"/api/workouts/{workout['id']}"
    assert client.delete(path, headers=user_headers).status_code == 204
    assert client.get(path, headers=user_headers).status_code == 404
    assert db_session.query(WorkoutSet).filter_by(workout_id=workout["id"]).count() == 0


def test_manual_completion_skips_only_pending_sets(client, workout, user_headers):
    patch_set(client, user_headers, workout, weight=80, status="done")
    response = client.patch(
        f"/api/workouts/{workout['id']}", headers=user_headers, json={"status": "done"}
    )
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "done"
    assert [s["status"] for s in result["sets"]] == ["done", "skipped"]
    assert result["sets"][0]["weight"] == 80

