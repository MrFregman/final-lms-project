"""Формы для работы с карточками знаменитостей."""
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import FloatField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class CelebrityForm(FlaskForm):
    """Форма добавления/редактирования знаменитости."""

    name = StringField(
        "Имя знаменитости",
        validators=[
            DataRequired(),
            Length(min=2, max=100),
        ],
    )
    profession = StringField(
        "Профессия",
        validators=[Optional(), Length(max=100)],
    )
    country = StringField(
        "Страна",
        validators=[Optional(), Length(max=80)],
    )
    description = TextAreaField(
        "Описание",
        validators=[Optional(), Length(max=1000)],
    )
    followers = FloatField(
        "Количество подписчиков в Instagram",
        validators=[
            DataRequired(),
            NumberRange(min=0, message="Должно быть не меньше 0"),
        ],
    )
    net_worth = FloatField(
        "Состояние, млн $",
        validators=[
            DataRequired(),
            NumberRange(min=0),
        ],
    )
    weight = FloatField(
        "Вес, кг",
        validators=[
            DataRequired(),
            NumberRange(min=0, max=500),
        ],
    )
    image = FileField(
        "Фото",
        validators=[
            FileAllowed(
                ["jpg", "jpeg", "png", "gif", "webp"],
                "Допустимы только изображения",
            )
        ],
    )
    submit = SubmitField("Сохранить")


class CommentForm(FlaskForm):
    """Форма добавления комментария к карточке."""

    text = TextAreaField(
        "Комментарий",
        validators=[
            DataRequired(),
            Length(min=1, max=500, message="От 1 до 500 символов"),
        ],
    )
    submit = SubmitField("Отправить")
