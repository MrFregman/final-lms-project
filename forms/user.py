"""Формы для регистрации и авторизации пользователей."""
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length


class RegisterForm(FlaskForm):
    """Форма создания нового аккаунта."""

    email = StringField(
        "Email",
        validators=[DataRequired(), Email(message="Некорректный email")],
    )
    name = StringField(
        "Имя пользователя",
        validators=[
            DataRequired(),
            Length(min=2, max=30, message="От 2 до 30 символов"),
        ],
    )
    password = PasswordField(
        "Пароль",
        validators=[
            DataRequired(),
            Length(min=6, message="Минимум 6 символов"),
        ],
    )
    password_again = PasswordField(
        "Повторите пароль",
        validators=[
            DataRequired(),
            EqualTo("password", message="Пароли не совпадают"),
        ],
    )
    avatar = FileField(
        "Аватар",
        validators=[
            FileAllowed(
                ["jpg", "jpeg", "png", "gif"],
                "Допустимы только изображения",
            )
        ],
    )
    submit = SubmitField("Зарегистрироваться")


class LoginForm(FlaskForm):
    """Форма входа в аккаунт."""

    email = StringField(
        "Email", validators=[DataRequired(), Email()]
    )
    password = PasswordField("Пароль", validators=[DataRequired()])
    remember_me = BooleanField("Запомнить меня")
    submit = SubmitField("Войти")
