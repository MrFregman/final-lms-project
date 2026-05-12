"""ORM-модель знаменитости.

Хранит данные о популярных людях, которые сравниваются
в игровом процессе.
"""
import datetime

import sqlalchemy
from sqlalchemy import orm

from .db_session import SqlAlchemyBase


class Celebrity(SqlAlchemyBase):
    """Знаменитость для сравнения в игре.

    Имеет три параметра, которые сравниваются:
        - популярность (followers - количество подписчиков в соцсетях)
        - богатство (net_worth в миллионах долларов)
        - вес (weight в килограммах)
    """

    __tablename__ = "celebrities"

    id = sqlalchemy.Column(
        sqlalchemy.Integer, primary_key=True, autoincrement=True
    )
    name = sqlalchemy.Column(
        sqlalchemy.String, nullable=False, index=True
    )
    profession = sqlalchemy.Column(sqlalchemy.String, nullable=True)
    country = sqlalchemy.Column(sqlalchemy.String, nullable=True)
    description = sqlalchemy.Column(sqlalchemy.Text, nullable=True)
    image = sqlalchemy.Column(
        sqlalchemy.String, default="default_celeb.png"
    )

    # Игровые параметры - числовые характеристики
    followers = sqlalchemy.Column(
        sqlalchemy.BigInteger, default=0
    )  # подписчики в соцсетях
    net_worth = sqlalchemy.Column(
        sqlalchemy.Float, default=0.0
    )  # состояние в миллионах $
    weight = sqlalchemy.Column(
        sqlalchemy.Float, default=0.0
    )  # вес в килограммах

    # Метаданные
    is_approved = sqlalchemy.Column(
        sqlalchemy.Boolean, default=True
    )  # одобрена ли админом
    added_by = sqlalchemy.Column(
        sqlalchemy.Integer,
        sqlalchemy.ForeignKey("users.id"),
        nullable=True,
    )
    created_date = sqlalchemy.Column(
        sqlalchemy.DateTime, default=datetime.datetime.now
    )

    comments = orm.relationship("Comment", back_populates="celebrity")

    def get_value(self, mode: str) -> float:
        """Возвращает игровое значение по режиму игры.

        :param mode: 'popularity', 'wealth' или 'weight'
        """
        mapping = {
            "popularity": self.followers,
            "wealth": self.net_worth,
            "weight": self.weight,
        }
        return mapping.get(mode, 0)

    def format_value(self, mode: str) -> str:
        """Форматирует игровое значение для отображения."""
        value = self.get_value(mode)
        if mode == "popularity":
            return self._format_number(value) + " подписчиков"
        if mode == "wealth":
            return f"${self._format_number(value)} млн"
        if mode == "weight":
            return f"{value:.1f} кг"
        return str(value)

    @staticmethod
    def _format_number(n: float) -> str:
        """Форматирует число с разделителями тысяч."""
        if n >= 1_000_000_000:
            return f"{n / 1_000_000_000:.2f} млрд"
        if n >= 1_000_000:
            return f"{n / 1_000_000:.2f} млн"
        if n >= 1_000:
            return f"{n / 1_000:.1f} тыс"
        return f"{n:.0f}"

    def __repr__(self) -> str:
        return f"<Celebrity {self.id} {self.name}>"
