import pytest

from tests.helpers import complete_all_sets, patch_set, set_path


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"weight": 85}, (85, 8, "planned")),
        ({"reps": 12}, (80, 12, "planned")),
        ({"status": "done"}, (80, 8, "done")),
    ],
)
def test_patch_changes_only_supplied_field(
    client, workout, user_headers, changes, expected
):
    patch_set(client, user_headers, workout, weight=80)
    result = patch_set(client, user_headers, workout, **changes)
    assert (result["weight"], result["reps"], result["status"]) == expected


@pytest.mark.parametrize(
    "changes", [{"weight": -1}, {"reps": -1}, {"status": "unknown"}]
)
def test_patch_rejects_invalid_set_fields(client, workout, user_headers, changes):
    response = client.patch(set_path(workout), headers=user_headers, json=changes)
    assert response.status_code == 422


@pytest.mark.parametrize("field", ["weight", "reps"])
def test_add_rejects_negative_measurements(client, workout, user_headers, field):
    body = {"exercise_id": workout["sets"][0]["exercise_id"], field: -1}
    response = client.post(
        f"/api/workouts/{workout['id']}/sets", headers=user_headers, json=body
    )
    assert response.status_code == 422


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_other_users_set_is_not_accessible(client, workout, other_headers, method):
    body = {"weight": 50} if method == "PATCH" else None
    response = client.request(
        method, set_path(workout), headers=other_headers, json=body
    )
    assert response.status_code == 404


def test_delete_removes_only_requested_set(client, workout, user_headers):
    assert client.delete(set_path(workout), headers=user_headers).status_code == 204
    saved = client.get(f"/api/workouts/{workout['id']}", headers=user_headers)
    assert saved.status_code == 200
    assert saved.json()["sets"] == workout["sets"][1:]


@pytest.mark.parametrize(
    ("first", "last", "expected"),
    [
        ("done", "done", "done"),
        ("skipped", "skipped", "skipped"),
        ("done", "skipped", "done"),
    ],
)
def test_last_pending_set_finishes_workout(
    client, workout, user_headers, first, last, expected
):
    patch_set(client, user_headers, workout, status=first)
    result = patch_set(client, user_headers, workout, 1, status=last)
    assert result["workout_status"] == expected
    if expected == "done":
        assert "first_workout" in [
            award["code"] for award in result["new_achievements"]
        ]
    else:
        assert result["new_achievements"] == []
    saved = client.get(f"/api/workouts/{workout['id']}", headers=user_headers)
    assert saved.status_code == 200
    assert saved.json()["status"] == expected


def test_pending_set_keeps_workout_planned(client, workout, user_headers):
    result = patch_set(client, user_headers, workout, status="done")
    assert result["workout_status"] == "planned"
    assert result["new_achievements"] == []


def test_editing_set_in_finished_workout_does_not_reopen_or_award_it(
    client, workout, user_headers
):
    complete_all_sets(client, user_headers, workout)
    result = patch_set(client, user_headers, workout, status="planned")
    assert result["status"] == "planned"
    assert result["workout_status"] == "done"
    assert result["new_achievements"] == []
