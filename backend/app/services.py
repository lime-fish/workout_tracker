from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Exercise
from app.schemas.exercise import ExerciseMuscleGroupOut


def muscle_groups_of(exercise: Exercise) -> list[ExerciseMuscleGroupOut]:
    links = sorted(exercise.muscle_group_links, key=lambda link: not link.is_primary)
    return [
        ExerciseMuscleGroupOut(
            id=link.muscle_group.id,
            name=link.muscle_group.name,
            is_primary=link.is_primary,
        )
        for link in links
    ]
