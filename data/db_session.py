"""Модуль для управления сессиями базы данных.

Использует SQLAlchemy ORM. Хранит фабрику сессий и базовый класс
для всех моделей в приложении.
"""
import sqlalchemy as sa
import sqlalchemy.orm as orm
from sqlalchemy.orm import Session

SqlAlchemyBase = orm.declarative_base()

__factory = None


def global_init(db_file: str) -> None:
    """Инициализирует подключение к базе данных SQLite.

    :param db_file: путь к файлу базы данных
    """
    global __factory

    if __factory:
        return

    if not db_file or not db_file.strip():
        raise Exception("Необходимо указать файл базы данных.")

    conn_str = f"sqlite:///{db_file.strip()}?check_same_thread=False"
    print(f"Подключение к базе данных по адресу: {conn_str}")

    engine = sa.create_engine(conn_str, echo=False)
    __factory = orm.sessionmaker(bind=engine)

    # Импортируем все модели, чтобы они были зарегистрированы в metadata
    from . import __all_models  # noqa: F401

    SqlAlchemyBase.metadata.create_all(engine)


def create_session() -> Session:
    """Создаёт новую сессию для работы с базой данных."""
    global __factory
    return __factory()
