from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Exercise, Plan, Workout, WorkoutSet
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST, SetId, WorkoutId
from app.schemas.achievement import NewAchievementOut
from app.schemas.workout import (
    SetCreate,
    SetOut,
    SetUpdate,
    SetUpdateOut,
    StatusLiteral,
    WorkoutCreate,
    WorkoutListItem,
    WorkoutOut,
    WorkoutUpdate,
)
from app.services import (
    check_achievements,
    finish_workout_if_done,
    last_set_weight,
    skip_planned_sets,
)
from app.utils import DATE_RANGE_DESCRIPTION, to_utc_naive, utc_now

router = APIRouter(prefix="/api/workouts", tags=["Тренировки"])


def get_own_workout(db: Session, workout_id: int, user_id: int) -> Workout:
    workout = (
        db.query(Workout)
        .filter(Workout.id == workout_id, Workout.user_id == user_id)
        .first()
    )
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")
    return workout


def set_to_out(s: WorkoutSet) -> SetOut:
    return SetOut(
        id=s.id,
        exercise_id=s.exercise_id,
        exercise_name=s.exercise.name,
        set_number=s.set_number,
        weight=s.weight,
        reps=s.reps,
        status=s.status,
    )


def workout_to_out(
    workout: Workout, new_achievements: list[NewAchievementOut] | None = None
) -> WorkoutOut:
    return WorkoutOut(
        id=workout.id,
        plan_id=workout.plan_id,
        name=workout.name,
        date=workout.date,
        status=workout.status,
        sets=[set_to_out(s) for s in workout.sets],
        new_achievements=new_achievements or [],
    )


def workout_to_list_item(workout: Workout) -> WorkoutListItem:
    sets = workout.sets
    return WorkoutListItem(
        id=workout.id,
        plan_id=workout.plan_id,
        name=workout.name,
        date=workout.date,
        status=workout.status,
        sets_total=len(sets),
        sets_done=sum(1 for s in sets if s.status == "done"),
    )


@router.post(
    "",
    response_model=WorkoutOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать тренировку по плану",
    response_description="Запись создана.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {"description": "Не найден ресурс: свой план или пользователь из токена."},
    },
)
def create_workout(
    data: WorkoutCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Создаёт тренировку из своего плана. Повторения берутся из плана, вес — из последнего
    выполненного подхода; неизвестный вес остаётся null. Требуется авторизация.
    """
    plan = (
        db.query(Plan)
        .filter(Plan.id == data.plan_id, Plan.user_id == current_user.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    workout_date = data.date or utc_now()
    workout = Workout(
        user_id=current_user.id,
        plan_id=plan.id,
        name=plan.name,
        date=workout_date,
        status="planned",
    )
    db.add(workout)
    db.flush()

    set_counts: dict[int, int] = {}
    for pe in plan.exercises:
        weight = last_set_weight(db, current_user.id, pe.exercise_id)
        previous_count = set_counts.get(pe.exercise_id, 0)
        set_counts[pe.exercise_id] = previous_count + pe.target_sets
        for set_number in range(previous_count + 1, set_counts[pe.exercise_id] + 1):
            db.add(
                WorkoutSet(
                    workout_id=workout.id,
                    exercise_id=pe.exercise_id,
                    set_number=set_number,
                    weight=weight,
                    reps=pe.target_reps,
                    status="planned",
                )
            )

    db.commit()
    db.refresh(workout)
    return workout_to_out(workout)


@router.get(
    "",
    response_model=list[WorkoutListItem],
    summary="Получить свои тренировки",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS, **INVALID_REQUEST},
)
def list_workouts(
    date_from: Annotated[
        datetime | None, Query(description=DATE_RANGE_DESCRIPTION)
    ] = None,
    date_to: Annotated[
        datetime | None, Query(description=DATE_RANGE_DESCRIPTION)
    ] = None,
    status: Annotated[
        StatusLiteral | None, Query(description="Статус тренировки для отбора.")
    ] = None,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает свои тренировки от новых к старым, с количеством подходов и фильтрами по времени
    и статусу. Требуется авторизация.
    """
    q = db.query(Workout).filter(Workout.user_id == current_user.id)
    if date_from is not None:
        q = q.filter(Workout.date >= to_utc_naive(date_from))
    if date_to is not None:
        q = q.filter(Workout.date <= to_utc_naive(date_to))
    if status is not None:
        q = q.filter(Workout.status == status)
    workouts = q.order_by(Workout.date.desc()).all()
    return [workout_to_list_item(w) for w in workouts]


@router.get(
    "/{workout_id}",
    response_model=WorkoutOut,
    summary="Получить тренировку с подходами",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: своя тренировка или пользователь из токена."
        },
    },
)
def get_workout(
    workout_id: WorkoutId,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает свою тренировку и все её подходы. Требуется авторизация."""
    workout = get_own_workout(db, workout_id, current_user.id)
    return workout_to_out(workout)


@router.patch(
    "/{workout_id}",
    response_model=WorkoutOut,
    summary="Изменить дату или статус",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        400: {"description": "Нет выполненных подходов для перехода в done."},
        404: {
            "description": "Не найден ресурс: своя тренировка или пользователь из токена."
        },
    },
)
def update_workout(
    workout_id: WorkoutId,
    data: WorkoutUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Изменяет только переданные поля своей тренировки. При переходе в done или skipped все
    подходы planned становятся skipped. Для перехода в done нужен хотя бы один выполненный
    подход. Требуется авторизация.
    """
    workout = get_own_workout(db, workout_id, current_user.id)
    # Повторная установка статуса не должна менять подходы или выдавать награды.
    old_status = workout.status
    entering_done = data.status == "done" and old_status != "done"
    if entering_done and not any(s.status == "done" for s in workout.sets):
        raise HTTPException(
            status_code=400,
            detail="Нельзя завершить тренировку без выполненных подходов. "
            "Отметьте подходы выполненными или установите статус skipped",
        )
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
        setattr(workout, field, value)
    if data.status in ("done", "skipped") and data.status != old_status:
        skip_planned_sets(workout)
    db.commit()

    new_achievements: list[NewAchievementOut] = []
    if entering_done:
        earned = check_achievements(db, current_user.id)
        new_achievements = [
            NewAchievementOut(code=a.code, title=a.title, description=a.description)
            for a in earned
        ]
    db.refresh(workout)
    return workout_to_out(workout, new_achievements)


@router.delete(
    "/{workout_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить тренировку с подходами",
    response_description="Запись удалена, тело ответа отсутствует.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: своя тренировка или пользователь из токена."
        },
    },
)
def delete_workout(
    workout_id: WorkoutId,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Удаляет свою тренировку вместе со всеми подходами. Требуется авторизация."""
    workout = get_own_workout(db, workout_id, current_user.id)
    db.delete(workout)
    db.commit()


@router.post(
    "/{workout_id}/sets",
    response_model=SetOut,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить подход к тренировке",
    response_description="Запись создана.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        400: {"description": "Тренировка завершена или упражнение отсутствует в справочнике."},
        404: {
            "description": "Не найден ресурс: своя тренировка или пользователь из токена."
        },
    },
)
def add_set(
    workout_id: WorkoutId,
    data: SetCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Добавляет подход только в свою запланированную тренировку. Номер назначается
    отдельно для каждого упражнения. Требуется авторизация.
    """
    workout = get_own_workout(db, workout_id, current_user.id)
    if workout.status in ("done", "skipped"):
        raise HTTPException(status_code=400, detail="Нельзя добавлять подходы в завершённую тренировку")
    exercise = db.query(Exercise).filter(Exercise.id == data.exercise_id).first()
    if not exercise:
        raise HTTPException(status_code=400, detail="Exercise not found")

    max_set = (
        db.query(WorkoutSet)
        .filter(
            WorkoutSet.workout_id == workout.id,
            WorkoutSet.exercise_id == data.exercise_id,
        )
        .order_by(WorkoutSet.set_number.desc())
        .first()
    )
    set_number = (max_set.set_number + 1) if max_set else 1

    ws = WorkoutSet(
        workout_id=workout.id,
        exercise_id=data.exercise_id,
        set_number=set_number,
        weight=data.weight,
        reps=data.reps,
        status="planned",
    )
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return set_to_out(ws)


@router.patch(
    "/{workout_id}/sets/{set_id}",
    response_model=SetUpdateOut,
    summary="Изменить подход тренировки",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: своя тренировка или подход или пользователь из токена."
        },
    },
)
def update_set(
    workout_id: WorkoutId,
    set_id: SetId,
    data: SetUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Обновляет только переданные поля своего подхода. Если в тренировке planned не осталось
    подходов planned, она получает done при наличии выполненного подхода, иначе skipped.
    Требуется авторизация.
    """
    workout = get_own_workout(db, workout_id, current_user.id)
    ws = (
        db.query(WorkoutSet)
        .filter(WorkoutSet.id == set_id, WorkoutSet.workout_id == workout.id)
        .first()
    )
    if not ws:
        raise HTTPException(status_code=404, detail="Set not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "status" and value is None:
            raise HTTPException(status_code=422, detail="status cannot be null")
        setattr(ws, field, value)
    db.commit()
    db.refresh(ws)

    new_achievements = finish_workout_if_done(db, workout)
    db.refresh(workout)

    return SetUpdateOut(
        **set_to_out(ws).model_dump(),
        workout_status=workout.status,
        new_achievements=[
            NewAchievementOut(code=a.code, title=a.title, description=a.description)
            for a in new_achievements
        ],
    )


@router.delete(
    "/{workout_id}/sets/{set_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить подход тренировки",
    response_description="Запись удалена, тело ответа отсутствует.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {
            "description": "Не найден ресурс: своя тренировка или подход или пользователь из токена."
        },
    },
)
def delete_set(
    workout_id: WorkoutId,
    set_id: SetId,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Удаляет подход из своей тренировки и пересчитывает статус запланированной тренировки.
    Пустая тренировка остаётся запланированной. Требуется авторизация.
    """
    workout = get_own_workout(db, workout_id, current_user.id)
    ws = (
        db.query(WorkoutSet)
        .filter(WorkoutSet.id == set_id, WorkoutSet.workout_id == workout.id)
        .first()
    )
    if not ws:
        raise HTTPException(status_code=404, detail="Set not found")
    db.delete(ws)
    db.flush()
    finish_workout_if_done(db, workout)
    db.commit()
