from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.exercise import ExerciseMuscleGroupOut


class PlanExerciseIn(BaseModel):
    exercise_id: int = Field(description="Идентификатор упражнения из справочника.")
    target_sets: int = Field(
        ge=1, le=20, description="Количество подходов по плану.", examples=[3]
    )
    target_reps: int = Field(
        ge=1, le=1000, description="Количество повторений в каждом подходе.", examples=[8]
    )


class PlanExerciseOut(BaseModel):
    id: int = Field(description="Идентификатор записи упражнения в плане.")
    exercise_id: int = Field(description="Идентификатор упражнения из справочника.")
    exercise_name: str = Field(description="Название упражнения.")
    muscle_groups: list[ExerciseMuscleGroupOut] = Field(
        description="Группы мышц; основные указаны первыми."
    )
    duration_min: int = Field(description="Длительность одного подхода в минутах.")
    position: int = Field(description="Номер упражнения в плане, начиная с 1.")
    target_sets: int = Field(description="Количество подходов по плану.", examples=[3])
    target_reps: int = Field(
        description="Количество повторений в каждом подходе.", examples=[8]
    )

    model_config = {"from_attributes": True}


class PlanCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, description="Название плана.")
    description: str | None = Field(default=None, description="Описание плана.")
    exercises: list[PlanExerciseIn] = Field(
        default=[], max_length=30, description="Упражнения в порядке выполнения."
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "Силовая тренировка",
                    "description": "Спина и плечи",
                    "exercises": [
                        {"exercise_id": 1, "target_sets": 3, "target_reps": 8}
                    ],
                }
            ]
        }
    }


class PlanOut(BaseModel):
    id: int = Field(description="Идентификатор плана.")
    name: str = Field(description="Название плана.")
    description: str | None = Field(description="Описание плана.")
    created_at: datetime = Field(description="Время создания в UTC.")
    exercises: list[PlanExerciseOut] = Field(
        description="Упражнения в порядке выполнения."
    )
    total_duration_min: int = Field(
        description="Сумма длительностей упражнений с учётом количества подходов, в минутах."
    )

    model_config = {"from_attributes": True}
