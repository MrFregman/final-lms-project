"""ORM-модель комментария к знаменитости."""
import datetime

import sqlalchemy
from sqlalchemy import orm

from .db_session import SqlAlchemyBase


class Comment(SqlAlchemyBase):
    """Комментарий пользователя к карточке знаменитости."""

    __tablename__ = "comments"

    id = sqlalchemy.Column(
        sqlalchemy.Integer, primary_key=True, autoincrement=True
    )
    text = sqlalchemy.Column(sqlalchemy.Text, nullable=False)
    user_id = sqlalchemy.Column(
        sqlalchemy.Integer,
        sqlalchemy.ForeignKey("users.id"),
        nullable=False,
    )
    celebrity_id = sqlalchemy.Column(
        sqlalchemy.Integer,
        sqlalchemy.ForeignKey("celebrities.id"),
        nullable=False,
    )
    created_date = sqlalchemy.Column(
        sqlalchemy.DateTime, default=datetime.datetime.now
    )

    user = orm.relationship("User", back_populates="comments")
    celebrity = orm.relationship("Celebrity", back_populates="comments")

    def __repr__(self) -> str:
        return f"<Comment {self.id} by user {self.user_id}>"
