from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Exercise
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
