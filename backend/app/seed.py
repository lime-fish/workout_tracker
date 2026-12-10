from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import (
    Achievement,
    Exercise,
    ExerciseMuscleGroup,
    MuscleGroup,
)

MUSCLE_GROUPS = [
    "Грудь",
    "Спина",
    "Плечи",
    "Бицепс",
    "Трицепс",
    "Предплечья",
    "Квадрицепс",
    "Бицепс бедра",
    "Ягодицы",
    "Икры",
    "Пресс",
]


EXERCISES = [
    (
        "Жим лёжа",
        10,
        "Жим штанги лёжа на горизонтальной скамье.",
        ["Грудь"],
        ["Трицепс", "Плечи"],
    ),
    (
        "Становая тяга",
        10,
        "Подъём штанги с пола при наклоне корпуса.",
        ["Спина", "Ягодицы"],
        ["Спина", "Предплечья", "Квадрицепс"],
    ),
    (
        "Приседания со штангой",
        10,
        "Приседания со штангой на плечах до параллели бёдер с полом.",
        ["Квадрицепс"],
        ["Ягодицы", "Спина"],
    ),
    (
        "Подтягивания",
        8,
        "Подтягивания на турнике до подбородка над перекладиной.",
        ["Спина"],
        ["Бицепс", "Спина", "Предплечья"],
    ),
    (
        "Тяга штанги в наклоне",
        10,
        "Тяга штанги к поясу в наклоне корпуса.",
        ["Спина", "Спина"],
        ["Спина", "Бицепс", "Спина"],
    ),
    (
        "Жим стоя",
        10,
        "Жим штанги над головой стоя.",
        ["Плечи"],
        ["Трицепс", "Спина", "Плечи"],
    ),
    (
        "Подъём на бицепс",
        8,
        "Подъём штанги на бицепс стоя.",
        ["Бицепс"],
        ["Предплечья"],
    ),
    (
        "Французский жим",
        8,
        "Разгибание рук со штангой из-за головы лёжа.",
        ["Трицепс"],
        ["Плечи"],
    ),
    (
        "Скручивания",
        5,
        "Скручивания корпуса лёжа на полу.",
        ["Пресс"],
        [],
    ),
    (
        "Подъём ног в висе",
        8,
        "Подъём прямых ног в висе на турнике.",
        ["Пресс"],
        ["Предплечья"],
    ),
    (
        "Тяга верхнего блока",
        8,
        "Тяга верхнего блока к груди сидя.",
        ["Спина"],
        ["Бицепс", "Спина"],
    ),
    (
        "Разведение гантелей в стороны",
        8,
        "Разведение гантелей в стороны стоя.",
        ["Плечи"],
        ["Спина"],
    ),
    (
        "Разведение гантелей в наклоне",
        8,
        "Разведение гантелей в наклоне вперёд.",
        ["Плечи"],
        ["Спина", "Плечи"],
    ),
    (
        "Шраги со штангой",
        6,
        "Подъём плеч со штангой в опущенных руках.",
        ["Спина"],
        ["Предплечья"],
    ),
    (
        "Тяга Т-грифа",
        10,
        "Тяга Т-грифа к поясу в наклоне.",
        ["Спина", "Спина"],
        ["Спина", "Бицепс"],
    ),
    (
        "Гиперэкстензия",
        8,
        "Разгибание корпуса на тренажёре для гиперэкстензии.",
        ["Спина"],
        ["Ягодицы", "Бицепс бедра"],
    ),
    (
        "Подъём штанги на бицепс с EZ-грифом",
        8,
        "Подъём EZ-грифа на бицепс.",
        ["Бицепс"],
        ["Предплечья"],
    ),
    (
        "Молотковые сгибания",
        8,
        "Сгибания рук с гантелями хватом «молоток».",
        ["Бицепс", "Предплечья"],
        [],
    ),
    (
        "Сгибания запястий со штангой",
        6,
        "Сгибания запястий со штангой сидя.",
        ["Предплечья"],
        [],
    ),
    (
        "Разгибания на трицепс на блоке",
        8,
        "Разгибания рук на верхнем блоке вниз.",
        ["Трицепс"],
        [],
    ),
    (
        "Жим гантелей сидя",
        10,
        "Жим гантелей над головой сидя.",
        ["Плечи"],
        ["Трицепс", "Плечи"],
    ),
    (
        "Отжимания на брусьях",
        8,
        "Отжимания на брусьях с наклоном корпуса вперёд.",
        ["Трицепс"],
        ["Грудь", "Плечи"],
    ),
    (
        "Разведение гантелей лёжа",
        8,
        "Разведение гантелей лёжа на скамье.",
        ["Грудь"],
        ["Плечи"],
    ),
    (
        "Выпады с гантелями",
        10,
        "Выпады вперёд с гантелями.",
        ["Квадрицепс", "Ягодицы"],
        ["Бицепс бедра", "Спина"],
    ),
    (
        "Сгибания ног в тренажёре",
        8,
        "Сгибания ног лёжа в тренажёре.",
        ["Бицепс бедра"],
        ["Икры"],
    ),
    (
        "Ягодичный мост со штангой",
        8,
        "Подъём таза со штангой лёжа.",
        ["Ягодицы"],
        ["Бицепс бедра", "Пресс"],
    ),
    (
        "Подъёмы на носки стоя",
        6,
        "Подъёмы на носки стоя с отягощением.",
        ["Икры"],
        [],
    ),
    (
        "Подъёмы на носки сидя",
        6,
        "Подъёмы на носки сидя в тренажёре.",
        ["Икры"],
        [],
    ),
    (
        "Русский твист",
        6,
        "Повороты корпуса с отягощением сидя.",
        ["Пресс"],
        ["Пресс"],
    ),
    (
        "Боковая планка",
        5,
        "Удержание боковой планки на предплечье.",
        ["Пресс"],
        ["Пресс"],
    ),
    ]


ACHIEVEMENTS = [
    (
        "first_workout",
        "Первый шаг",
        "Завершена первая тренировка",
    ),
    (
        "workouts_10",
        "Десятка",
        "Завершено 10 тренировок",
    ),
    (
        "workouts_50",
        "Полтинник",
        "Завершено 50 тренировок",
    ),
    (
        "stability_month",
        "Стабильность",
        "3 тренировки в неделю на протяжении месяца (4 недели подряд)",
    ),
]


def seed_db() -> None:

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    added_groups = 0
    added_exercises = 0
    added_links = 0
    added_achievements = 0
    try:
        groups: dict[str, MuscleGroup] = {
            g.name: g for g in db.scalars(select(MuscleGroup))
        }
        for name in MUSCLE_GROUPS:
            if name in groups:
                continue
            group = MuscleGroup(name=name)
            db.add(group)
            groups[name] = group
            added_groups += 1
        db.flush()

        existing_exercises = {e.name: e for e in db.scalars(select(Exercise))}
        for name, duration_min, description, primary, secondary in EXERCISES:
            exercise = existing_exercises.get(name)
            if exercise is None:
                exercise = Exercise(
                    name=name,
                    duration_min=duration_min,
                    description=description,
                )
                db.add(exercise)
                existing_exercises[name] = exercise
                added_exercises += 1
                db.flush()
            else:
                exercise.duration_min = duration_min
                exercise.description = description

            group_links: dict[str, bool] = {}
            for group_name in primary:
                group_links[group_name] = True
            for group_name in secondary:
                if group_name not in group_links:
                    group_links[group_name] = False

            existing_links = {
                link.muscle_group_id for link in exercise.muscle_group_links
            }
            for group_name, is_primary in group_links.items():
                group = groups[group_name]
                if group.id in existing_links:
                    continue
                db.add(
                    ExerciseMuscleGroup(
                        exercise_id=exercise.id,
                        muscle_group_id=group.id,
                        is_primary=is_primary,
                    )
                )
                existing_links.add(group.id)
                added_links += 1

        existing_achievements = {a.code: a for a in db.scalars(select(Achievement))}
        for code, title, description in ACHIEVEMENTS:
            if code in existing_achievements:
                continue
            db.add(Achievement(code=code, title=title, description=description))
            added_achievements += 1

        db.commit()
    finally:
        db.close()

