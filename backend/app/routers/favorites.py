from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Exercise, ExerciseMuscleGroup, Favorite, User
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST, ExerciseId
from app.routers.exercises import exercise_to_out, favorite_ids_for
from app.schemas.exercise import ExerciseOut

router = APIRouter(prefix="/api/favorites", tags=["Избранное"])


@router.get(
    "",
    response_model=list[ExerciseOut],
    summary="Получить избранные упражнения",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS},
)
def list_favorites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает только свои избранные упражнения по алфавиту. Требуется авторизация."""
    exercises = (
        db.query(Exercise)
        .join(Favorite, Favorite.exercise_id == Exercise.id)
        .filter(Favorite.user_id == current_user.id)
        .options(
            selectinload(Exercise.muscle_group_links).selectinload(
                ExerciseMuscleGroup.muscle_group
            )
        )
        .order_by(Exercise.name)
        .all()
    )
    favorite_ids = favorite_ids_for(db, current_user.id)
    return [exercise_to_out(exercise, favorite_ids) for exercise in exercises]


@router.post(
    "/{exercise_id}",
    status_code=status.HTTP_201_CREATED,
    summary="Добавить упражнение в избранное",
    response_description="Запись создана.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: упражнение или пользователь из токена."
        },
    },
)
def add_favorite(
    exercise_id: ExerciseId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Добавляет упражнение в личное избранное. Повторный запрос не создаёт копию. Требуется
    авторизация.
    """
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    existing = (
        db.query(Favorite)
        .filter(
            Favorite.user_id == current_user.id,
            Favorite.exercise_id == exercise_id,
        )
        .first()
    )
    if not existing:
        db.add(Favorite(user_id=current_user.id, exercise_id=exercise_id))
        db.commit()


@router.delete(
    "/{exercise_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить упражнение из избранного",
    response_description="Запись удалена, тело ответа отсутствует.",
    responses={**AUTH_ERRORS, **INVALID_REQUEST},
)
def remove_favorite(
    exercise_id: ExerciseId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Убирает упражнение из личного избранного. Если записи нет, запрос также успешен. Требуется
    авторизация.
    """
    favorite = (
        db.query(Favorite)
        .filter(
            Favorite.user_id == current_user.id,
            Favorite.exercise_id == exercise_id,
        )
        .first()
    )
    if favorite:
        db.delete(favorite)
        db.commit()
