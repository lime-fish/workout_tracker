from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.exercise import ExerciseMuscleGroupOut


class ProgressPoint(BaseModel):
    date: datetime = Field(
        description="Дата и время тренировки в UTC.", examples=["2026-12-10T15:30:00"]
    )
    max_weight: float = Field(description="Максимальный вес за тренировку.")
    total_volume: float = Field(
        description="Сумма произведений веса на число повторений."
    )
    total_reps: int = Field(description="Сумма повторений в учтённых подходах.")
    sets_count: int = Field(description="Число учтённых подходов.")

    model_config = {"from_attributes": True}


class ProgressOut(BaseModel):
    exercise_id: int = Field(description="Идентификатор упражнения из справочника.")
    exercise_name: str = Field(description="Название упражнения.")
    points: list[ProgressPoint] = Field(
        description="По одной точке на тренировку, от ранних к поздним."
    )
    first_max_weight: float | None = Field(
        default=None,
        description="Максимальный вес в первой точке; null, если точек нет.",
    )
    last_max_weight: float | None = Field(
        default=None,
        description="Максимальный вес в последней точке; null, если точек нет.",
    )
    change: float | None = Field(
        default=None,
        description="Последний максимальный вес минус первый; null, если точек нет.",
    )


class TrackedExercise(BaseModel):
    id: int = Field(description="Идентификатор упражнения.")
    name: str = Field(description="Название упражнения.")
    muscle_groups: list[ExerciseMuscleGroupOut] = Field(
        description="Группы мышц; основные указаны первыми."
    )

    model_config = {"from_attributes": True}
