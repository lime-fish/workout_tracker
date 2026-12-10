from datetime import datetime

import pytest
from app.models import User, Workout, WorkoutSet

from tests.helpers import OTHER_USER, USER


@pytest.fixture
def record_workout(db_session, seed, user_headers):
    def record(date, sets, email=USER["email"]):
        owner = db_session.query(User).filter_by(email=email).one()
        workout = Workout(
            user_id=owner.id, name="Силовая", date=datetime.fromisoformat(date)
        )
        for number, (exercise, status, weight, reps) in enumerate(sets, start=1):
            workout.sets.append(
                WorkoutSet(
                    exercise_id=seed["exercises"][exercise],
                    set_number=number,
                    status=status,
                    weight=weight,
                    reps=reps,
                )
            )
        db_session.add(workout)
        db_session.commit()

    return record


@pytest.fixture
def progress(client, seed, user_headers):
    path = f"/api/analytics/exercises/{seed['exercises']['Жим лёжа']}/progress"

    def get(**params):
        response = client.get(path, headers=user_headers, params=params)
        assert response.status_code == 200
        return response.json()

    return get


@pytest.mark.parametrize(
    "path", ["/api/analytics/exercises", "/api/analytics/exercises/1/progress"]
)
def test_analytics_requires_token(client, path):
    assert client.get(path).status_code == 401


def test_tracked_exercises_are_sorted_and_include_only_own_completed_sets(
    client, user_headers, other_headers, record_workout, seed
):
    date = "2026-02-01T09:00:00"
    record_workout(
        date,
        [
            ("Тяга штанги", "done", 50, 8),
            ("Жим лёжа", "done", 80, 6),
            ("Жим лёжа", "done", 80, 8),
            ("Жим стоя", "planned", 20, 5),
            ("Приседания", "skipped", 60, 5),
        ],
    )
    record_workout(date, [("Приседания", "done", 60, 5)], OTHER_USER["email"])
    response = client.get("/api/analytics/exercises", headers=user_headers)
    assert response.status_code == 200
    assert [row["name"] for row in response.json()] == ["Жим лёжа", "Тяга штанги"]
    bench, row = response.json()
    groups = seed["muscle_groups"]
    assert bench["muscle_groups"] == [
        {"id": groups["Грудь"], "name": "Грудь", "is_primary": True},
        {"id": groups["Плечи"], "name": "Плечи", "is_primary": False},
    ]
    assert row["muscle_groups"] == [
        {"id": groups["Спина"], "name": "Спина", "is_primary": True}
    ]


@pytest.fixture
def two_points(record_workout):
    # Записываем позднюю тренировку первой: сортировка должна идти по дате, не по id.
    record_workout(
        "2026-02-02T17:00:00",
        [("Жим лёжа", "done", 90, 5), ("Жим лёжа", "done", 70, 4)],
    )
    record_workout(
        "2026-02-02T09:00:00",
        [("Жим лёжа", "done", 80, 8), ("Жим лёжа", "done", 80, 6)],
    )


def test_progress_aggregates_one_point_per_workout_in_time_order(progress, two_points):
    assert progress()["points"] == [
        {
            "date": "2026-02-02T09:00:00",
            "max_weight": 80,
            "total_volume": 1120,
            "total_reps": 14,
            "sets_count": 2,
        },
        {
            "date": "2026-02-02T17:00:00",
            "max_weight": 90,
            "total_volume": 730,
            "total_reps": 9,
            "sets_count": 2,
        },
    ]


def test_progress_compares_first_and_last_maximum(progress, two_points):
    result = progress()
    assert (
        result["first_max_weight"],
        result["last_max_weight"],
        result["change"],
    ) == (80, 90, 10)


def test_progress_counts_only_complete_done_sets_for_requested_exercise(
    progress, record_workout
):
    date = "2026-02-02T09:00:00"
    record_workout(
        date,
        [
            ("Жим лёжа", "done", 80, 8),
            ("Жим лёжа", "skipped", 110, 2),
            ("Жим лёжа", "planned", 100, 5),
            ("Жим лёжа", "done", None, 4),
            ("Жим лёжа", "done", 120, None),
            ("Тяга штанги", "done", 95, 3),
        ],
    )
    assert progress()["points"] == [
        {
            "date": date,
            "max_weight": 80,
            "total_volume": 640,
            "total_reps": 8,
            "sets_count": 1,
        }
    ]


def test_progress_for_unknown_exercise_returns_404(client, user_headers, seed):
    missing_id = max(seed["exercises"].values()) + 1
    assert (
        client.get(
            f"/api/analytics/exercises/{missing_id}/progress", headers=user_headers
        ).status_code
        == 404
    )
