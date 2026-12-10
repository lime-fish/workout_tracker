from pydantic import BaseModel, Field


class MuscleGroupOut(BaseModel):
    id: int = Field(description="Идентификатор группы мышц.")
    name: str = Field(description="Название группы мышц.")

    model_config = {"from_attributes": True}


class ExerciseMuscleGroupOut(MuscleGroupOut):
    is_primary: bool = Field(description="Основная ли это группа для упражнения.")


class ExerciseOut(BaseModel):
    id: int = Field(description="Идентификатор упражнения.")
    name: str = Field(description="Название упражнения.")
    duration_min: int = Field(description="Длительность одного подхода в минутах.")
    description: str | None = Field(description="Описание упражнения.")
    muscle_groups: list[ExerciseMuscleGroupOut] = Field(
        description="Группы мышц; основные указаны первыми."
    )
    is_favorite: bool = Field(description="Есть ли упражнение в личном избранном.")
