from datetime import datetime, timedelta

import pytest
from app.models import User, Workout, WorkoutSet
from app.services import check_achievements, has_stability_streak, skip_planned_sets


def training_dates(weekly_counts, monday=datetime(2026, 2, 2, 18)):
    return [
        monday + timedelta(weeks=week, days=day)
        for week, count in enumerate(weekly_counts)
        for day in range(count)
    ]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        pytest.param([3, 3, 3, 3], True, id="four-weeks"),
        pytest.param([3, 3, 3], False, id="three-weeks"),
        pytest.param([3, 3, 0, 3, 3], False, id="missing-week"),
        pytest.param([3, 3, 2, 3], False, id="too-few-in-one-week"),
        pytest.param([4, 3, 5, 3], True, id="extra-workouts"),
        pytest.param([], False, id="no-workouts"),
    ],
)
def test_stability_requires_four_consecutive_qualifying_weeks(counts, expected):
    assert has_stability_streak(training_dates(counts)) is expected


@pytest.mark.unit
def test_sunday_and_monday_belong_to_different_weeks():
    dates = training_dates([2, 3, 3, 3])
    # В первой неделе не хватает третьей тренировки: воскресенье подходит, понедельник уже нет.
    sunday = datetime(2026, 2, 8, 23, 59)
    monday = datetime(2026, 2, 9, 0, 1)
    assert has_stability_streak(dates + [sunday])
    assert not has_stability_streak(dates + [monday])


def test_check_achievements_awards_stability_month(db_session, seed):
    user = User(email="runner@example.com", username="runner", password_hash="unused")
    db_session.add(user)
    db_session.flush()
    for date in training_dates([3, 3, 3, 3]):
        db_session.add(Workout(user_id=user.id, date=date, name="Бег", status="done"))
    db_session.commit()
    earned = check_achievements(db_session, user.id)
    assert "stability_month" in [a.code for a in earned]


@pytest.mark.unit
def test_skip_planned_sets_changes_only_planned_sets():
    workout = Workout(
        sets=[
            WorkoutSet(status=status)
            for status in ["planned", "done", "skipped", "planned"]
        ]
    )
    skip_planned_sets(workout)
    assert [item.status for item in workout.sets] == [
        "skipped",
        "done",
        "skipped",
        "skipped",
    ]
