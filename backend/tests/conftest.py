import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from tests.helpers import (
    OTHER_USER,
    USER,
    create_plan,
    create_workout,
    register_headers,
)

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:12345678@localhost:5432/workout_tracker_test",
)
url = make_url(TEST_DATABASE_URL)
if not url.database or not url.database.endswith("_test"):
    raise pytest.UsageError(
        "Имя базы в TEST_DATABASE_URL должно заканчиваться на _test."
    )

# Даже настройки самого приложения в процессе pytest указывают на тестовую базу.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-for-user-tests")

from app import main, models
from app.database import Base, get_db

engine = create_engine(url)
TestSession = sessionmaker(bind=engine)


@event.listens_for(engine, "connect")
def check_database(connection, _record):
    # Параметры подключения не должны подменить базу из пути URL.
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        if cursor.fetchone()[0] != url.database:
            raise pytest.UsageError(
                "PostgreSQL подключился не к указанной тестовой базе."
            )
    connection.rollback()


@pytest.fixture(scope="session", autouse=True)
def prepare_tables(request):
    if any(not item.get_closest_marker("unit") for item in request.session.items):
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(request, prepare_tables):
    yield
    if request.node.get_closest_marker("unit"):
        return
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.exec_driver_sql(f"TRUNCATE {names} RESTART IDENTITY CASCADE")


@pytest.fixture
def db_session():
    with TestSession() as session:
        yield session


@pytest.fixture
def client(monkeypatch):
    def get_test_db():
        with TestSession() as session:
            yield session

    # При старте FastAPI создаёт таблицы напрямую, минуя get_db.
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setitem(main.app.dependency_overrides, get_db, get_test_db)
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture
def seed(db_session):
    groups = {
        name: models.MuscleGroup(name=name)
        for name in ("Грудь", "Спина", "Плечи", "Ноги")
    }
    db_session.add_all(groups.values())
    exercises = {}
    for name, minutes, primary in [
        ("Жим лёжа", 10, "Грудь"),
        ("Тяга штанги", 8, "Спина"),
        ("Приседания", 12, "Ноги"),
        ("Жим стоя", 7, "Плечи"),
    ]:
        exercise = models.Exercise(name=name, duration_min=minutes)
        exercise.muscle_group_links.append(
            models.ExerciseMuscleGroup(muscle_group=groups[primary], is_primary=True)
        )
        db_session.add(exercise)
        exercises[name] = exercise
    exercises["Жим лёжа"].muscle_group_links.append(
        models.ExerciseMuscleGroup(muscle_group=groups["Плечи"], is_primary=False)
    )

    awards = {}
    for code, title in [
        ("first_workout", "Первая тренировка"),
        ("workouts_10", "Десять тренировок"),
        ("workouts_50", "Пятьдесят тренировок"),
        ("stability_month", "Месяц стабильности"),
    ]:
        awards[code] = models.Achievement(code=code, title=title, description=title)
    db_session.add_all(awards.values())
    db_session.commit()
    return {
        "muscle_groups": {name: group.id for name, group in groups.items()},
        "exercises": {name: exercise.id for name, exercise in exercises.items()},
        "achievements": {code: award.id for code, award in awards.items()},
    }


@pytest.fixture
def user_headers(client):
    return register_headers(client, USER)


@pytest.fixture
def other_headers(client):
    return register_headers(client, OTHER_USER)


@pytest.fixture
def workout_plan(client, user_headers, seed):
    return create_plan(client, user_headers, seed["exercises"]["Жим лёжа"])


@pytest.fixture
def workout(client, user_headers, workout_plan):
    return create_workout(client, user_headers, workout_plan["id"])
