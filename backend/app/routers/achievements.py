from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Achievement, UserAchievement
from app.openapi_docs import AUTH_ERRORS
from app.schemas.achievement import AchievementOut

router = APIRouter(prefix="/api/achievements", tags=["Достижения"])


@router.get(
    "",
    response_model=list[AchievementOut],
    summary="Получить свои достижения",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS},
)
def list_achievements(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает только полученные награды с датой получения. Требуется авторизация."""
    achievements = db.query(Achievement).order_by(Achievement.id).all()

    earned: dict[int, datetime] = {
        ua.achievement_id: ua.earned_at
        for ua in db.query(UserAchievement)
        .filter(UserAchievement.user_id == current_user.id)
        .all()
    }

    result: list[AchievementOut] = []
    for a in achievements:
        if a.id in earned:
            result.append(
                AchievementOut(
                    id=a.id,
                    code=a.code,
                    title=a.title,
                    description=a.description,
                    earned=True,
                    earned_at=earned[a.id],
                )
            )

    return result
