from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.schemas.achievement import NewAchievementOut
from app.utils import to_utc_naive

StatusLiteral = Literal["planned", "done", "skipped"]
UtcDateTime = Annotated[datetime, AfterValidator(to_utc_naive)]


class WorkoutCreate(BaseModel):
    plan_id: int = Field(description="Идентификатор своего плана тренировок.")
    date: UtcDateTime | None = Field(
        default=None,
        description="Время тренировки. Если не указано, используется текущее время UTC.",
        examples=["2026-12-10T15:30:00"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{"plan_id": 1, "date": "2026-12-10T18:30:00+03:00"}]
        }
    }


class WorkoutUpdate(BaseModel):
    status: StatusLiteral | None = Field(
        default=None,
        description="Статус: planned — запланировано, done — выполнено, skipped — пропущено. Для сохранения статуса пропустите поле; null недопустим.",
    )
    date: UtcDateTime | None = Field(
        default=None,
        description="Новое время тренировки. Для сохранения прежнего значения пропустите поле; null недопустим.",
        examples=["2026-12-10T15:30:00"],
    )


class SetCreate(BaseModel):
    exercise_id: int = Field(description="Идентификатор упражнения из справочника.")
    weight: float | None = Field(
        default=None,
        ge=0,
        le=1000,
        allow_inf_nan=False,
        description="Вес в подходе; null, если неизвестен.",
        examples=[32.5],
    )
    reps: int | None = Field(
        default=None,
        ge=0,
        le=1000,
        description="Количество повторений; null, если неизвестно.",
        examples=[8],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{"exercise_id": 1, "weight": 32.5, "reps": 8}]
        }
    }


class SetUpdate(BaseModel):
    weight: float | None = Field(
        default=None,
        ge=0,
        le=1000,
        allow_inf_nan=False,
        description="Вес в подходе; null, если неизвестен.",
        examples=[32.5],
    )
    reps: int | None = Field(
        default=None,
        ge=0,
        le=1000,
        description="Количество повторений; null, если неизвестно.",
        examples=[8],
    )
    status: StatusLiteral | None = Field(
        default=None,
        description="Статус: planned — запланировано, done — выполнено, skipped — пропущено. Для сохранения статуса пропустите поле; null недопустим.",
    )


class SetOut(BaseModel):
    id: int = Field(description="Идентификатор подхода.")
    exercise_id: int = Field(description="Идентификатор упражнения из справочника.")
    exercise_name: str = Field(description="Название упражнения.")
    set_number: int = Field(
        ge=0, description="Номер подхода для этого упражнения в тренировке."
    )
    weight: float | None = Field(
        ge=0, description="Вес в подходе; null, если неизвестен.", examples=[32.5]
    )
    reps: int | None = Field(
        ge=0, description="Количество повторений; null, если неизвестно.", examples=[8]
    )
    status: StatusLiteral = Field(
        description="Статус: planned — запланировано, done — выполнено, skipped — пропущено."
    )

    model_config = {"from_attributes": True}


class SetUpdateOut(SetOut):
    workout_status: StatusLiteral = Field(
        description="Статус тренировки после изменения подхода."
    )
    new_achievements: list[NewAchievementOut] = Field(
        default_factory=list, description="Достижения, полученные при этом изменении."
    )


class WorkoutOut(BaseModel):
    id: int = Field(description="Идентификатор тренировки.")
    plan_id: int | None = Field(
        description="Идентификатор плана; null, если план удалён."
    )
    name: str = Field(description="Название тренировки.")
    date: datetime = Field(
        description="Дата и время тренировки в UTC.", examples=["2026-12-10T15:30:00"]
    )
    status: StatusLiteral = Field(
        description="Статус: planned — запланировано, done — выполнено, skipped — пропущено."
    )
    sets: list[SetOut] = Field(description="Подходы тренировки.")
    new_achievements: list[NewAchievementOut] = Field(
        default_factory=list, description="Достижения, полученные при этом изменении."
    )

    model_config = {"from_attributes": True}


class WorkoutListItem(BaseModel):
    id: int = Field(description="Идентификатор тренировки.")
    plan_id: int | None = Field(
        description="Идентификатор плана; null, если план удалён."
    )
    name: str = Field(description="Название тренировки.")
    date: datetime = Field(
        description="Дата и время тренировки в UTC.", examples=["2026-12-10T15:30:00"]
    )
    status: StatusLiteral = Field(
        description="Статус: planned — запланировано, done — выполнено, skipped — пропущено."
    )
    sets_total: int = Field(ge=0, description="Общее количество подходов.")
    sets_done: int = Field(ge=0, description="Количество выполненных подходов.")

    model_config = {"from_attributes": True}
