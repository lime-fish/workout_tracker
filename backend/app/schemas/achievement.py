from datetime import datetime

from pydantic import BaseModel, Field


class AchievementOut(BaseModel):
    id: int = Field(description="Идентификатор достижения.")
    code: str = Field(description="Код достижения.")
    title: str = Field(description="Название достижения.")
    description: str = Field(description="Описание достижения.")
    earned: bool = Field(description="Получено ли достижение.")
    earned_at: datetime = Field(description="Время получения достижения в UTC.")

    model_config = {"from_attributes": True}


class NewAchievementOut(BaseModel):
    code: str = Field(description="Код достижения.")
    title: str = Field(description="Название достижения.")
    description: str = Field(description="Описание достижения.")
