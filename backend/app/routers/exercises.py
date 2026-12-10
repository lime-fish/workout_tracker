from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Exercise, ExerciseMuscleGroup, Favorite, MuscleGroup, User
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST, ExerciseId
from app.schemas.exercise import ExerciseOut
from app.services import muscle_groups_of

router = APIRouter(prefix="/api/exercises", tags=["Упражнения"])


def exercise_to_out(exercise: Exercise, favorite_ids: set[int]) -> ExerciseOut:
    return ExerciseOut(
        id=exercise.id,
        name=exercise.name,
        duration_min=exercise.duration_min,
        description=exercise.description,
        muscle_groups=muscle_groups_of(exercise),
        is_favorite=exercise.id in favorite_ids,
    )


def favorite_ids_for(db: Session, user_id: int) -> set[int]:
    rows = db.query(Favorite.exercise_id).filter(Favorite.user_id == user_id).all()
    return {row[0] for row in rows}


@router.get(
    "",
    response_model=list[ExerciseOut],
    summary="Найти упражнения в справочнике",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: группа мышц или пользователь из токена."
        },
    },
)
def list_exercises(
    search: Annotated[
        str | None, Query(description="Часть названия упражнения, без учёта регистра.")
    ] = None,
    muscle_group_id: Annotated[
        int | None,
        Query(description="Идентификатор основной или дополнительной группы мышц."),
    ] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает упражнения по алфавиту с группами мышц и личной отметкой избранного. Фильтры
    можно сочетать. Требуется авторизация.
    """
    if (
        muscle_group_id is not None
        and not db.query(MuscleGroup).filter(MuscleGroup.id == muscle_group_id).first()
    ):
        raise HTTPException(status_code=404, detail="Muscle group not found")

    query = db.query(Exercise).options(
        selectinload(Exercise.muscle_group_links).selectinload(
            ExerciseMuscleGroup.muscle_group
        )
    )
    if search is not None:
        query = query.filter(Exercise.name.ilike(f"%{search}%"))
    if muscle_group_id is not None:
        query = query.filter(
            Exercise.muscle_group_links.any(
                ExerciseMuscleGroup.muscle_group_id == muscle_group_id
            )
        )
    exercises = query.order_by(Exercise.name).all()

    favorite_ids = favorite_ids_for(db, current_user.id)
    return [exercise_to_out(exercise, favorite_ids) for exercise in exercises]


@router.get(
    "/{exercise_id}",
    response_model=ExerciseOut,
    summary="Получить карточку упражнения",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: упражнение или пользователь из токена."
        },
    },
)
def get_exercise(
    exercise_id: ExerciseId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает описание упражнения, группы мышц и личную отметку избранного. Требуется
    авторизация.
    """
    exercise = (
        db.query(Exercise)
        .options(
            selectinload(Exercise.muscle_group_links).selectinload(
                ExerciseMuscleGroup.muscle_group
            )
        )
        .filter(Exercise.id == exercise_id)
        .first()
    )
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    favorite_ids = favorite_ids_for(db, current_user.id)
    return exercise_to_out(exercise, favorite_ids)
