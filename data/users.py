"""ORM-модель пользователя приложения.

Содержит данные для авторизации, профиль игрока, а также
методы проверки пароля.
"""
import datetime

import sqlalchemy
from flask_login import UserMixin
from sqlalchemy import orm
from werkzeug.security import check_password_hash, generate_password_hash

from .db_session import SqlAlchemyBase


class User(SqlAlchemyBase, UserMixin):
    """Пользователь сайта.

    Поддерживает интерфейс flask_login (UserMixin) - что позволяет
    использовать встроенные механизмы авторизации.
    """

    __tablename__ = "users"

    id = sqlalchemy.Column(
        sqlalchemy.Integer, primary_key=True, autoincrement=True
    )
    name = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    email = sqlalchemy.Column(
        sqlalchemy.String, index=True, unique=True, nullable=False
    )
    hashed_password = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    avatar = sqlalchemy.Column(
        sqlalchemy.String, default="default_avatar.png", nullable=True
    )
    is_admin = sqlalchemy.Column(sqlalchemy.Boolean, default=False)
    created_date = sqlalchemy.Column(
        sqlalchemy.DateTime, default=datetime.datetime.now
    )

    # Связь с результатами игр
    scores = orm.relationship("Score", back_populates="user")
    # Связь с комментариями
    comments = orm.relationship("Comment", back_populates="user")

    def set_password(self, password: str) -> None:
        """Шифрует и сохраняет пароль пользователя."""
        self.hashed_password = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Проверяет введённый пароль по хэшу."""
        return check_password_hash(self.hashed_password, password)

    def __repr__(self) -> str:
        return f"<User {self.id} {self.name}>"
