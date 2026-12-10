from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import MuscleGroup
from app.openapi_docs import AUTH_ERRORS
from app.schemas.exercise import MuscleGroupOut

router = APIRouter(prefix="/api/muscle-groups", tags=["Группы мышц"])


@router.get(
    "",
    response_model=list[MuscleGroupOut],
    summary="Получить список групп мышц",
    response_description="Группы мышц по алфавиту.",
    responses=AUTH_ERRORS,
)
def list_muscle_groups(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает идентификаторы и названия всех групп мышц. Требуется авторизация."""
    groups = db.query(MuscleGroup).order_by(MuscleGroup.name).all()
    return groups
