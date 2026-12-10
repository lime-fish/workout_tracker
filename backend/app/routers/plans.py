from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Exercise, Plan, PlanExercise, User
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST, PlanId
from app.schemas.plan import PlanCreate, PlanExerciseIn, PlanExerciseOut, PlanOut
from app.services import muscle_groups_of

router = APIRouter(prefix="/api/plans", tags=["Планы тренировок"])


def get_user_plan(db: Session, plan_id: int, user_id: int) -> Plan:
    plan = db.query(Plan).filter(Plan.id == plan_id, Plan.user_id == user_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


def plan_to_out(plan: Plan) -> PlanOut:
    exercises_out = [
        PlanExerciseOut(
            id=pe.id,
            exercise_id=pe.exercise_id,
            exercise_name=pe.exercise.name,
            muscle_groups=muscle_groups_of(pe.exercise),
            duration_min=pe.exercise.duration_min,
            position=pe.position,
            target_sets=pe.target_sets,
            target_reps=pe.target_reps,
        )
        for pe in plan.exercises
    ]
    total_duration_min = sum((ex.duration_min * ex.target_sets) for ex in exercises_out)
    return PlanOut(
        id=plan.id,
        name=plan.name,
        description=plan.description,
        created_at=plan.created_at,
        exercises=exercises_out,
        total_duration_min=total_duration_min,
    )


def validate_exercises(db: Session, exercises: list[PlanExerciseIn]) -> None:
    if not exercises:
        return
    exercise_ids = [ex.exercise_id for ex in exercises]
    found = db.query(Exercise.id).filter(Exercise.id.in_(exercise_ids)).all()
    found_ids = {row[0] for row in found}
    missing = [eid for eid in exercise_ids if eid not in found_ids]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Exercises not found in directory: {missing}",
        )


@router.get(
    "",
    response_model=list[PlanOut],
    summary="Получить свои планы",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS},
)
def list_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает только свои планы, начиная с последнего созданного. Требуется авторизация."""
    plans = (
        db.query(Plan)
        .filter(Plan.user_id == current_user.id)
        .order_by(Plan.created_at.desc())
        .all()
    )
    return [plan_to_out(plan) for plan in plans]


@router.post(
    "",
    response_model=PlanOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать план тренировки",
    response_description="Запись создана.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        400: {"description": "Упражнение из плана отсутствует в справочнике."},
    },
)
def create_plan(
    plan_data: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Создаёт личный план. Порядок элементов списка задаёт порядок упражнений. Требуется
    авторизация.
    """
    validate_exercises(db, plan_data.exercises)

    plan = Plan(
        user_id=current_user.id,
        name=plan_data.name,
        description=plan_data.description,
    )
    db.add(plan)
    db.flush()

    for position, ex_in in enumerate(plan_data.exercises, start=1):
        plan_exercise = PlanExercise(
            plan_id=plan.id,
            exercise_id=ex_in.exercise_id,
            position=position,
            target_sets=ex_in.target_sets,
            target_reps=ex_in.target_reps,
        )
        db.add(plan_exercise)

    db.commit()
    db.refresh(plan)
    return plan_to_out(plan)


@router.get(
    "/{plan_id}",
    response_model=PlanOut,
    summary="Получить план тренировки",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {"description": "Не найден ресурс: свой план или пользователь из токена."},
    },
)
def get_plan(
    plan_id: PlanId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает свой план с упражнениями и расчётной продолжительностью. Требуется авторизация."""
    plan = get_user_plan(db, plan_id, current_user.id)
    return plan_to_out(plan)


@router.put(
    "/{plan_id}",
    response_model=PlanOut,
    summary="Заменить план тренировки",
    response_description="Запрос выполнен.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        400: {"description": "Упражнение из плана отсутствует в справочнике."},
        404: {"description": "Не найден ресурс: свой план или пользователь из токена."},
    },
)
def update_plan(
    plan_id: PlanId,
    plan_data: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Полностью заменяет свой план. Если список упражнений не передан, он станет пустым. Требуется
    авторизация.
    """
    plan = get_user_plan(db, plan_id, current_user.id)
    validate_exercises(db, plan_data.exercises)

    plan.name = plan_data.name
    plan.description = plan_data.description

    plan.exercises = []
    db.flush()

    for position, ex_in in enumerate(plan_data.exercises, start=1):
        plan_exercise = PlanExercise(
            plan_id=plan.id,
            exercise_id=ex_in.exercise_id,
            position=position,
            target_sets=ex_in.target_sets,
            target_reps=ex_in.target_reps,
        )
        db.add(plan_exercise)

    db.commit()
    db.refresh(plan)
    return plan_to_out(plan)


@router.delete(
    "/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить план тренировки",
    response_description="Запись удалена, тело ответа отсутствует.",
    responses={
        **AUTH_ERRORS,
        **INVALID_REQUEST,
        404: {"description": "Не найден ресурс: свой план или пользователь из токена."},
    },
)
def delete_plan(
    plan_id: PlanId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Удаляет свой план. Ранее созданные по нему тренировки сохраняются. Требуется авторизация."""
    plan = get_user_plan(db, plan_id, current_user.id)
    db.delete(plan)
    db.commit()
