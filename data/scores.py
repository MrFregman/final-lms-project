"""ORM-модель результата игры.

Хранит набранные пользователем очки, чтобы строить таблицу лидеров.
"""
import datetime

import sqlalchemy
from sqlalchemy import orm

from .db_session import SqlAlchemyBase


class Score(SqlAlchemyBase):
    """Запись о пройденной игре."""

    __tablename__ = "scores"

    id = sqlalchemy.Column(
        sqlalchemy.Integer, primary_key=True, autoincrement=True
    )
    user_id = sqlalchemy.Column(
        sqlalchemy.Integer,
        sqlalchemy.ForeignKey("users.id"),
        nullable=False,
    )
    mode = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    points = sqlalchemy.Column(sqlalchemy.Integer, default=0)
    played_at = sqlalchemy.Column(
        sqlalchemy.DateTime, default=datetime.datetime.now
    )

    user = orm.relationship("User", back_populates="scores")

    def __repr__(self) -> str:
        return (
            f"<Score user={self.user_id} mode={self.mode} pts={self.points}>"
        )
