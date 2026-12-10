from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Exercise, ExerciseMuscleGroup, Workout, WorkoutSet
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST, ExerciseId
from app.schemas.analytics import ProgressOut, ProgressPoint, TrackedExercise
from app.services import get_exercise_progress, muscle_groups_of
from app.utils import DATE_RANGE_DESCRIPTION, to_utc_naive

router = APIRouter(prefix="/api/analytics", tags=["Аналитика"])


@router.get(
    "/exercises",
    response_model=list[TrackedExercise],
    summary="Получить упражнения для аналитики",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS},
)
def tracked_exercises(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает по алфавиту упражнения, в которых есть хотя бы один свой выполненный подход.
    Требуется авторизация.
    """
    ids = [
        row[0]
        for row in (
            db.query(WorkoutSet.exercise_id)
            .join(Workout, Workout.id == WorkoutSet.workout_id)
            .filter(
                Workout.user_id == current_user.id,
                WorkoutSet.status == "done",
            )
            .distinct()
            .all()
        )
    ]
    if not ids:
        return []

    exercises = (
        db.query(Exercise)
        .filter(Exercise.id.in_(ids))
        .options(
            selectinload(Exercise.muscle_group_links).selectinload(
                ExerciseMuscleGroup.muscle_group
            )
        )
        .order_by(Exercise.name)
        .all()
    )

    return [
        TrackedExercise(
            id=exercise.id,
            name=exercise.name,
            muscle_groups=muscle_groups_of(exercise),
        )
        for exercise in exercises
    ]


@router.get(
    "/exercises/{exercise_id}/progress",
    response_model=ProgressOut,
    summary="Получить прогресс по упражнению",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: упражнение или пользователь из токена."
        },
    },
)
def exercise_progress(
    exercise_id: ExerciseId,
    date_from: Annotated[
        datetime | None, Query(description=DATE_RANGE_DESCRIPTION)
    ] = None,
    date_to: Annotated[
        datetime | None, Query(description=DATE_RANGE_DESCRIPTION)
    ] = None,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает по одной точке на тренировку в хронологическом порядке. Учитывает только свои
    выполненные подходы с указанными весом и повторениями. Требуется авторизация.
    """
    if date_from is not None:
        date_from = to_utc_naive(date_from)
    if date_to is not None:
        date_to = to_utc_naive(date_to)
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    rows = get_exercise_progress(db, current_user.id, exercise_id, date_from, date_to)
    points = [
        ProgressPoint(
            date=row.date,
            max_weight=row.max_weight,
            total_volume=row.total_volume,
            total_reps=row.total_reps,
            sets_count=row.sets_count,
        )
        for row in rows
    ]

    if points:
        first_max_weight = points[0].max_weight
        last_max_weight = points[-1].max_weight
        change = last_max_weight - first_max_weight
    else:
        first_max_weight = None
        last_max_weight = None
        change = None

    return ProgressOut(
        exercise_id=exercise.id,
        exercise_name=exercise.name,
        points=points,
        first_max_weight=first_max_weight,
        last_max_weight=last_max_weight,
        change=change,
    )
