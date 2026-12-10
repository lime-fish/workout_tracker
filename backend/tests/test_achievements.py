from datetime import datetime, timedelta

import pytest
from app.models import User, UserAchievement, Workout
from app.services import check_achievements

from tests.helpers import USER, complete_all_sets, create_workout, patch_set


def earned_list(client, headers):
    response = client.get("/api/achievements", headers=headers)
    assert response.status_code == 200
    return response.json()


def finish_first_workout(client, headers, workout):
    patch_set(client, headers, workout, status="done")
    return patch_set(client, headers, workout, 1, status="done")


def test_achievements_require_token(client):
    assert client.get("/api/achievements").status_code == 401



def test_first_completed_workout_awards_first_workout(client, user_headers, workout):
    result = finish_first_workout(client, user_headers, workout)
    assert [a["code"] for a in result["new_achievements"]] == ["first_workout"]


@pytest.mark.parametrize("threshold", [10, 50])
def test_workout_count_award_is_earned_at_exact_threshold(
    client, user_headers, workout, db_session, threshold
):
    user = db_session.query(User).filter_by(email=USER["email"]).one()
    start = datetime(2025, 1, 1, 18)
    for day in range(threshold - 1):
        db_session.add(
            Workout(
                user_id=user.id,
                name="Тренировка",
                date=start + timedelta(days=day),
                status="done",
            )
        )
    db_session.commit()
    code = f"workouts_{threshold}"
    # Прямые вставки сами не запускают проверку наград.
    before = check_achievements(db_session, user.id)
    assert code not in [a.code for a in before]
    complete_all_sets(client, user_headers, workout)
    assert code in [a["code"] for a in earned_list(client, user_headers)]


def test_second_completion_does_not_duplicate_first_workout_award(
    client, user_headers, workout, seed, db_session
):
    first = finish_first_workout(client, user_headers, workout)
    assert [a["code"] for a in first["new_achievements"]] == ["first_workout"]
    second = create_workout(client, user_headers, workout["plan_id"])
    patch_set(client, user_headers, second, status="done")
    result = patch_set(client, user_headers, second, 1, status="done")
    assert result["new_achievements"] == []
    award_id = seed["achievements"]["first_workout"]
    assert (
        db_session.query(UserAchievement).filter_by(achievement_id=award_id).count()
        == 1
    )


def test_users_do_not_share_earned_achievements(
    client, user_headers, other_headers, workout
):
    complete_all_sets(client, user_headers, workout)
    assert [a["code"] for a in earned_list(client, user_headers)] == ["first_workout"]
    assert earned_list(client, other_headers) == []
