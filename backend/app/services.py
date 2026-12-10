from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Achievement, Exercise, UserAchievement, Workout, WorkoutSet
from app.schemas.exercise import ExerciseMuscleGroupOut


def muscle_groups_of(exercise: Exercise) -> list[ExerciseMuscleGroupOut]:
    links = sorted(exercise.muscle_group_links, key=lambda link: not link.is_primary)
    return [
        ExerciseMuscleGroupOut(
            id=link.muscle_group.id,
            name=link.muscle_group.name,
            is_primary=link.is_primary,
        )
        for link in links
    ]


def last_set_weight(db: Session, user_id: int, exercise_id: int) -> float | None:
    # При одинаковом времени выбираем последнюю тренировку, затем последний подход.
    return (
        db.query(WorkoutSet.weight)
        .join(Workout, Workout.id == WorkoutSet.workout_id)
        .filter(
            Workout.user_id == user_id,
            WorkoutSet.exercise_id == exercise_id,
            WorkoutSet.status == "done",
            WorkoutSet.weight.is_not(None),
        )
        .order_by(Workout.date.desc(), Workout.id.desc(), WorkoutSet.id.desc())
        .limit(1)
        .scalar()
    )


def get_exercise_progress(
    db: Session,
    user_id: int,
    exercise_id: int,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
):
    """Точки графика прогресса по упражнению — по одной точке на тренировку."""
    query = (
        db.query(
            Workout.date,
            func.max(WorkoutSet.weight).label("max_weight"),
            func.sum(WorkoutSet.weight * WorkoutSet.reps).label("total_volume"),
            func.sum(WorkoutSet.reps).label("total_reps"),
            func.count(WorkoutSet.id).label("sets_count"),
        )
        .join(WorkoutSet, WorkoutSet.workout_id == Workout.id)
        .filter(
            Workout.user_id == user_id,
            WorkoutSet.exercise_id == exercise_id,
            WorkoutSet.status == "done",
            WorkoutSet.weight.is_not(None),
            WorkoutSet.reps.is_not(None),
        )
        .group_by(Workout.id, Workout.date)
        .order_by(Workout.date.asc(), Workout.id.asc())
    )
    if date_from is not None:
        query = query.filter(Workout.date >= date_from)
    if date_to is not None:
        query = query.filter(Workout.date <= date_to)
    return query.all()


def has_stability_streak(dates: list[datetime]) -> bool:
    """Есть ли 4 недели подряд (пн–вс) с не менее чем 3 завершёнными тренировками."""
    weekly_counts: dict[date, int] = {}
    for d in dates:
        monday = d.date() - timedelta(days=d.weekday())
        weekly_counts[monday] = weekly_counts.get(monday, 0) + 1
    good_mondays = {m for m, c in weekly_counts.items() if c >= 3}
    for w in good_mondays:
        if (
            w in good_mondays
            and w + timedelta(days=7) in good_mondays
            and w + timedelta(days=14) in good_mondays
            and w + timedelta(days=21) in good_mondays
        ):
            return True
    return False


def check_achievements(db: Session, user_id: int) -> list[Achievement]:
    """Вернуть только что полученные пользователем достижения."""
    earned_codes = {
        row[0]
        for row in db.query(Achievement.code)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .filter(UserAchievement.user_id == user_id)
        .all()
    }

    done_count = (
        db.query(Workout)
        .filter(Workout.user_id == user_id, Workout.status == "done")
        .count()
    )

    done_dates = [
        row[0]
        for row in db.query(Workout.date)
        .filter(Workout.user_id == user_id, Workout.status == "done")
        .all()
    ]

    rules = [
        ("first_workout", done_count >= 1),
        ("workouts_10", done_count >= 10),
        ("workouts_50", done_count >= 50),
        ("stability_month", has_stability_streak(done_dates)),
    ]

    new_achievements: list[Achievement] = []
    for code, ok in rules:
        if not ok or code in earned_codes:
            continue
        achievement = db.query(Achievement).filter(Achievement.code == code).first()
        if achievement is None:
            continue
        db.add(UserAchievement(user_id=user_id, achievement_id=achievement.id))
        earned_codes.add(code)
        new_achievements.append(achievement)

    db.commit()
    return new_achievements


def skip_planned_sets(workout: Workout) -> None:
    for workout_set in workout.sets:
        if workout_set.status == "planned":
            workout_set.status = "skipped"


def finish_workout_if_done(db: Session, workout: Workout) -> list[Achievement]:
    """Завершить тренировку, если все её подходы выполнены или пропущены.

    Вернуть список новых достижений (пустой, если тренировка не завершилась).
    """
    if workout.status != "planned":
        return []
    if not workout.sets:
        return []
    if any(s.status == "planned" for s in workout.sets):
        return []

    workout.status = (
        "done" if any(s.status == "done" for s in workout.sets) else "skipped"
    )
    db.commit()

    if workout.status == "done":
        return check_achievements(db, workout.user_id)
    return []
