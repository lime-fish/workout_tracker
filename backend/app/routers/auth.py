from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import create_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import User
from app.openapi_docs import AUTH_ERRORS, INVALID_REQUEST
from app.schemas.user import TokenOut, UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/api", tags=["Авторизация"])
profile_router = APIRouter(prefix="/api", tags=["Профиль"])


@router.post(
    "/auth/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать учётную запись",
    response_description="Запись создана.",
    responses={**INVALID_REQUEST, 400: {"description": "Почта или имя уже заняты."}},
)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Регистрирует пользователя и возвращает токен. Почта и имя должны быть уникальными.
    Авторизация не нужна.
    """
    if db.query(User).filter(func.lower(User.email) == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        email=user_data.email,
        username=user_data.username,
        password_hash=hash_password(user_data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user.id)
    return TokenOut(access_token=token)


@router.post(
    "/auth/login",
    response_model=TokenOut,
    summary="Войти по паролю",
    response_description="Запрос выполнен.",
    responses={**INVALID_REQUEST, 401: {"description": "Неверная почта или пароль."}},
)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Проверяет почту и пароль и возвращает токен доступа. Авторизация не нужна."""
    user = db.query(User).filter(User.email == credentials.email).first()
    if user is None:
        # Ранее почта могла сохраняться в смешанном регистре.
        matches = db.query(User).filter(func.lower(User.email) == credentials.email).limit(2).all()
        if len(matches) == 1:
            user = matches[0]
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(user.id)
    return TokenOut(access_token=token)


@profile_router.get(
    "/users/me",
    response_model=UserOut,
    summary="Получить свой профиль",
    response_description="Запрос выполнен.",
    responses={**AUTH_ERRORS},
)
def get_me(current_user: User = Depends(get_current_user)):
    """Возвращает данные пользователя, которому выдан токен. Требуется авторизация."""
    return current_user
