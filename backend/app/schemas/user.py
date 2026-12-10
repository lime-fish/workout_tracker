from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints


def check_password_bytes(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Пароль не должен превышать 72 байта в UTF-8.")
    return password


LoginEmail = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, AfterValidator(check_password_bytes)]


class UserCreate(BaseModel):
    email: LoginEmail = Field(
        description="Адрес электронной почты для входа.", examples=["anna@example.com"]
    )
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)] = Field(
        description="Уникальное имя пользователя.", examples=["anna_fit"]
    )
    password: Password = Field(min_length=8, max_length=72, description="Пароль: 8–72 символа, не более 72 байт в UTF-8.")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "anna@example.com",
                    "username": "anna_fit",
                    "password": "Sport-Example-73",
                }
            ]
        }
    }


class UserLogin(BaseModel):
    email: LoginEmail = Field(
        description="Адрес электронной почты для входа.", examples=["anna@example.com"]
    )
    password: Password = Field(description="Пароль учётной записи, не более 72 байт в UTF-8.")


class UserOut(BaseModel):
    id: int = Field(description="Идентификатор пользователя.")
    email: EmailStr = Field(
        description="Адрес электронной почты для входа.", examples=["anna@example.com"]
    )
    username: str = Field(
        description="Уникальное имя пользователя.", examples=["anna_fit"]
    )
    created_at: datetime = Field(description="Время создания в UTC.")

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str = Field(description="Токен доступа для заголовка Authorization.")
    token_type: str = Field(default="bearer", description="Тип токена доступа.")
