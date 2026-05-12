"""Главный модуль приложения 'Кто популярнее?'.

Веб-игра в стиле Higher Lower: пользователю показывают две знаменитости,
он должен угадать, у кого больше показатель (популярность, состояние или вес).

Запуск:
    python main.py
"""
import os
import random
import secrets
import uuid

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session as flask_session,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from werkzeug.utils import secure_filename

from api.celebrities_api import api_blueprint
from api.currency_api import convert_to_rub, get_usd_to_rub
from data import db_session
from data.celebrities import Celebrity
from data.comments import Comment
from data.scores import Score
from data.users import User
from forms.celebrity import CelebrityForm, CommentForm
from forms.user import LoginForm, RegisterForm

# ---------------------------------------------------------------------------
# Константы приложения
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "db", "higher_lower.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 МБ

GAME_MODES = {
    "popularity": {
        "name": "Кто популярнее?",
        "icon": "📸",
        "description": "Угадай, у кого больше подписчиков",
    },
    "wealth": {
        "name": "Кто богаче?",
        "icon": "💰",
        "description": "Угадай, у кого больше состояние",
    },
    "weight": {
        "name": "Кто тяжелее?",
        "icon": "⚖️",
        "description": "Угадай, кто весит больше",
    },
}

# ---------------------------------------------------------------------------
# Создание приложения
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", secrets.token_hex(32)
)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Войдите, чтобы получить доступ к этой странице"
login_manager.login_message_category = "warning"

app.register_blueprint(api_blueprint)


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------


def allowed_file(filename: str) -> bool:
    """Проверка расширения загружаемого файла."""
    if "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(file_storage, subdir: str = "") -> str:
    """Сохраняет загружаемый файл, возвращает его имя.

    Имя генерируется с UUID, чтобы избежать конфликтов.
    """
    if not file_storage or not file_storage.filename:
        return ""
    if not allowed_file(file_storage.filename):
        return ""

    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[1].lower()
    new_name = f"{uuid.uuid4().hex}.{ext}"

    target_dir = os.path.join(UPLOAD_FOLDER, subdir) if subdir else UPLOAD_FOLDER
    os.makedirs(target_dir, exist_ok=True)
    file_storage.save(os.path.join(target_dir, new_name))
    return f"{subdir}/{new_name}" if subdir else new_name


@login_manager.user_loader
def load_user(user_id):
    """Загружает пользователя по id для flask_login."""
    db_sess = db_session.create_session()
    try:
        return db_sess.query(User).get(int(user_id))
    finally:
        db_sess.close()


def pick_pair(exclude_id: int | None = None) -> tuple[Celebrity, Celebrity]:
    """Возвращает случайную пару знаменитостей для игры."""
    db_sess = db_session.create_session()
    try:
        celebs = (
            db_sess.query(Celebrity)
            .filter(Celebrity.is_approved.is_(True))
            .all()
        )
        if len(celebs) < 2:
            return None, None

        if exclude_id is not None:
            first = next(
                (c for c in celebs if c.id == exclude_id), None
            )
            if first:
                others = [c for c in celebs if c.id != exclude_id]
                second = random.choice(others)
                # Делаем copy объектов, чтобы не возникало DetachedInstanceError
                db_sess.expunge_all()
                return first, second

        first, second = random.sample(celebs, 2)
        db_sess.expunge_all()
        return first, second
    finally:
        db_sess.close()


# ---------------------------------------------------------------------------
# Маршруты - публичные
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    """Главная страница со списком игровых режимов."""
    db_sess = db_session.create_session()
    try:
        total = db_sess.query(Celebrity).filter(
            Celebrity.is_approved.is_(True)
        ).count()
    finally:
        db_sess.close()

    return render_template(
        "index.html",
        title="Higher Lower — кто популярнее?",
        modes=GAME_MODES,
        celebrities_count=total,
    )


@app.route("/about")
def about():
    """Страница о проекте."""
    return render_template("about.html", title="О проекте")


@app.route("/celebrities")
def celebrity_list():
    """Список всех знаменитостей с возможностью поиска."""
    query = request.args.get("q", "").strip()
    db_sess = db_session.create_session()
    try:
        q = db_sess.query(Celebrity).filter(
            Celebrity.is_approved.is_(True)
        )
        if query:
            q = q.filter(Celebrity.name.ilike(f"%{query}%"))
        celebs = q.order_by(Celebrity.followers.desc()).all()
        return render_template(
            "celebrity_list.html",
            title="Все знаменитости",
            celebrities=celebs,
            search_query=query,
        )
    finally:
        db_sess.close()


@app.route("/celebrities/<int:celeb_id>", methods=["GET", "POST"])
def celebrity_detail(celeb_id: int):
    """Карточка знаменитости с комментариями."""
    db_sess = db_session.create_session()
    try:
        celeb = db_sess.query(Celebrity).get(celeb_id)
        if not celeb:
            abort(404)

        form = CommentForm()
        if form.validate_on_submit() and current_user.is_authenticated:
            new_comment = Comment(
                text=form.text.data,
                user_id=current_user.id,
                celebrity_id=celeb.id,
            )
            db_sess.add(new_comment)
            db_sess.commit()
            flash("Комментарий добавлен!", "success")
            return redirect(
                url_for("celebrity_detail", celeb_id=celeb.id)
            )

        comments = (
            db_sess.query(Comment)
            .filter(Comment.celebrity_id == celeb.id)
            .order_by(Comment.created_date.desc())
            .all()
        )
        wealth_in_rub = convert_to_rub(celeb.net_worth)
        return render_template(
            "celebrity_detail.html",
            title=celeb.name,
            celeb=celeb,
            comments=comments,
            form=form,
            wealth_in_rub=wealth_in_rub,
        )
    finally:
        db_sess.close()


# ---------------------------------------------------------------------------
# Маршруты - авторизация
# ---------------------------------------------------------------------------


@app.route("/register", methods=["GET", "POST"])
def register():
    """Регистрация нового пользователя."""
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    form = RegisterForm()
    if form.validate_on_submit():
        db_sess = db_session.create_session()
        try:
            existing = (
                db_sess.query(User)
                .filter(User.email == form.email.data)
                .first()
            )
            if existing:
                return render_template(
                    "register.html",
                    title="Регистрация",
                    form=form,
                    message="Такой пользователь уже есть",
                )

            avatar_name = "default_avatar.png"
            if form.avatar.data:
                saved = save_upload(form.avatar.data, "avatars")
                if saved:
                    avatar_name = saved

            user = User(
                name=form.name.data,
                email=form.email.data,
                avatar=avatar_name,
            )
            user.set_password(form.password.data)
            db_sess.add(user)
            db_sess.commit()
            flash("Регистрация прошла успешно! Войдите в аккаунт.", "success")
            return redirect(url_for("login"))
        finally:
            db_sess.close()

    return render_template(
        "register.html", title="Регистрация", form=form
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    """Вход в существующий аккаунт."""
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    form = LoginForm()
    if form.validate_on_submit():
        db_sess = db_session.create_session()
        try:
            user = (
                db_sess.query(User)
                .filter(User.email == form.email.data)
                .first()
            )
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember_me.data)
                return redirect(url_for("index"))
            return render_template(
                "login.html",
                title="Вход",
                form=form,
                message="Неверный email или пароль",
            )
        finally:
            db_sess.close()
    return render_template("login.html", title="Вход", form=form)


@app.route("/logout")
@login_required
def logout():
    """Выход из аккаунта."""
    logout_user()
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Маршруты - игра
# ---------------------------------------------------------------------------


@app.route("/play/<mode>")
def play(mode: str):
    """Начало новой игры в выбранном режиме."""
    if mode not in GAME_MODES:
        abort(404)

    first, second = pick_pair()
    if not first or not second:
        flash(
            "В базе пока недостаточно знаменитостей для игры. "
            "Добавьте новые!",
            "warning",
        )
        return redirect(url_for("index"))

    # Сохраняем игровое состояние в сессии Flask
    flask_session["game"] = {
        "mode": mode,
        "score": 0,
        "current_id": first.id,
        "next_id": second.id,
    }
    return render_template(
        "play.html",
        title=GAME_MODES[mode]["name"],
        mode=mode,
        mode_info=GAME_MODES[mode],
        first=first,
        second=second,
        score=0,
    )


@app.route("/play/<mode>/guess", methods=["POST"])
def guess(mode: str):
    """Обработка догадки игрока (AJAX-ответ JSON).

    Игрок присылает picked_id - id той карточки, которую он выбрал
    как 'у этой больше'. Сервер сам решает, правильно это или нет,
    сравнивая показатели у обеих знаменитостей.
    """
    if mode not in GAME_MODES:
        abort(404)

    game = flask_session.get("game")
    if not game or game.get("mode") != mode:
        return jsonify({"error": "Игра не начата"}), 400

    picked_id = request.json.get("picked_id") if request.json else None
    if picked_id not in (game["current_id"], game["next_id"]):
        return jsonify({"error": "Некорректный выбор"}), 400

    db_sess = db_session.create_session()
    try:
        first = db_sess.query(Celebrity).get(game["current_id"])
        second = db_sess.query(Celebrity).get(game["next_id"])

        if not first or not second:
            return jsonify({"error": "Знаменитость не найдена"}), 404

        first_val = first.get_value(mode)
        second_val = second.get_value(mode)

        # Кто реально больше
        if first_val == second_val:
            # Ничья = считаем любой ответ правильным
            correct = True
        elif first_val > second_val:
            correct = picked_id == first.id
        else:
            correct = picked_id == second.id

        result = {
            "correct": correct,
            "picked_id": picked_id,
            "first_id": first.id,
            "second_id": second.id,
            "first_value": first_val,
            "second_value": second_val,
            "first_formatted": first.format_value(mode),
            "second_formatted": second.format_value(mode),
        }

        if correct:
            game["score"] += 1
            # Следующая карточка: вторая становится первой
            next_first = second
            _, next_second = pick_pair(exclude_id=next_first.id)
            if next_second:
                game["current_id"] = next_first.id
                game["next_id"] = next_second.id
                flask_session["game"] = game
                result["next"] = {
                    "id": next_second.id,
                    "name": next_second.name,
                    "image": next_second.image,
                    "profession": next_second.profession,
                    "country": next_second.country,
                }
                result["score"] = game["score"]
            else:
                result["game_over"] = True
                result["score"] = game["score"]
        else:
            # Сохраняем счёт в БД, если пользователь авторизован
            if current_user.is_authenticated:
                score_entry = Score(
                    user_id=current_user.id,
                    mode=mode,
                    points=game["score"],
                )
                db_sess.add(score_entry)
                db_sess.commit()
            result["game_over"] = True
            result["score"] = game["score"]
            flask_session.pop("game", None)

        return jsonify(result)
    finally:
        db_sess.close()


@app.route("/leaderboard")
@app.route("/leaderboard/<mode>")
def leaderboard(mode: str = "popularity"):
    """Таблица лидеров для конкретного режима."""
    if mode not in GAME_MODES:
        abort(404)

    db_sess = db_session.create_session()
    try:
        top_scores = (
            db_sess.query(Score)
            .filter(Score.mode == mode)
            .order_by(Score.points.desc(), Score.played_at.asc())
            .limit(20)
            .all()
        )
        return render_template(
            "leaderboard.html",
            title="Таблица лидеров",
            scores=top_scores,
            mode=mode,
            mode_info=GAME_MODES[mode],
            modes=GAME_MODES,
        )
    finally:
        db_sess.close()


# ---------------------------------------------------------------------------
# Маршруты - управление знаменитостями
# ---------------------------------------------------------------------------


@app.route("/celebrities/add", methods=["GET", "POST"])
@login_required
def add_celebrity():
    """Добавление новой знаменитости (любым авторизованным пользователем)."""
    form = CelebrityForm()
    if form.validate_on_submit():
        db_sess = db_session.create_session()
        try:
            image_name = "default_celeb.png"
            if form.image.data:
                saved = save_upload(form.image.data, "celebrities")
                if saved:
                    image_name = saved

            celeb = Celebrity(
                name=form.name.data,
                profession=form.profession.data,
                country=form.country.data,
                description=form.description.data,
                followers=int(form.followers.data),
                net_worth=form.net_worth.data,
                weight=form.weight.data,
                image=image_name,
                added_by=current_user.id,
                # Админы добавляют сразу одобренной
                is_approved=current_user.is_admin,
            )
            db_sess.add(celeb)
            db_sess.commit()
            if current_user.is_admin:
                flash("Знаменитость добавлена!", "success")
            else:
                flash(
                    "Знаменитость отправлена на модерацию.",
                    "info",
                )
            return redirect(url_for("celebrity_list"))
        finally:
            db_sess.close()
    return render_template(
        "celebrity_form.html",
        title="Добавить знаменитость",
        form=form,
    )


@app.route(
    "/celebrities/<int:celeb_id>/edit", methods=["GET", "POST"]
)
@login_required
def edit_celebrity(celeb_id: int):
    """Редактирование карточки (только админ или автор)."""
    db_sess = db_session.create_session()
    try:
        celeb = db_sess.query(Celebrity).get(celeb_id)
        if not celeb:
            abort(404)
        if not current_user.is_admin and celeb.added_by != current_user.id:
            abort(403)

        form = CelebrityForm(obj=celeb)
        if form.validate_on_submit():
            celeb.name = form.name.data
            celeb.profession = form.profession.data
            celeb.country = form.country.data
            celeb.description = form.description.data
            celeb.followers = int(form.followers.data)
            celeb.net_worth = form.net_worth.data
            celeb.weight = form.weight.data
            if form.image.data:
                saved = save_upload(form.image.data, "celebrities")
                if saved:
                    celeb.image = saved
            db_sess.commit()
            flash("Изменения сохранены!", "success")
            return redirect(
                url_for("celebrity_detail", celeb_id=celeb.id)
            )

        return render_template(
            "celebrity_form.html",
            title="Редактировать",
            form=form,
            editing=True,
        )
    finally:
        db_sess.close()


@app.route("/celebrities/<int:celeb_id>/delete", methods=["POST"])
@login_required
def delete_celebrity(celeb_id: int):
    """Удаление карточки (только админ)."""
    if not current_user.is_admin:
        abort(403)
    db_sess = db_session.create_session()
    try:
        celeb = db_sess.query(Celebrity).get(celeb_id)
        if not celeb:
            abort(404)
        # Удаляем связанные комментарии
        db_sess.query(Comment).filter(
            Comment.celebrity_id == celeb.id
        ).delete()
        db_sess.delete(celeb)
        db_sess.commit()
        flash("Знаменитость удалена.", "info")
    finally:
        db_sess.close()
    return redirect(url_for("celebrity_list"))


# ---------------------------------------------------------------------------
# Маршруты - профиль и API информации
# ---------------------------------------------------------------------------


@app.route("/profile")
@login_required
def profile():
    """Личный кабинет с историей игр."""
    db_sess = db_session.create_session()
    try:
        scores = (
            db_sess.query(Score)
            .filter(Score.user_id == current_user.id)
            .order_by(Score.played_at.desc())
            .limit(20)
            .all()
        )

        stats = {}
        for mode_key, mode_info in GAME_MODES.items():
            best = (
                db_sess.query(Score)
                .filter(
                    Score.user_id == current_user.id,
                    Score.mode == mode_key,
                )
                .order_by(Score.points.desc())
                .first()
            )
            stats[mode_key] = {
                "name": mode_info["name"],
                "icon": mode_info["icon"],
                "best": best.points if best else 0,
            }
        return render_template(
            "profile.html",
            title="Мой профиль",
            scores=scores,
            stats=stats,
            modes=GAME_MODES,
        )
    finally:
        db_sess.close()


@app.route("/currency")
def currency_info():
    """Простая страница с текущим курсом доллара (внешний API)."""
    rate = get_usd_to_rub()
    return render_template(
        "currency.html",
        title="Курс доллара",
        rate=rate,
    )


# ---------------------------------------------------------------------------
# Маршруты - админ-панель
# ---------------------------------------------------------------------------


@app.route("/admin")
@login_required
def admin_panel():
    """Главная страница админки."""
    if not current_user.is_admin:
        abort(403)
    db_sess = db_session.create_session()
    try:
        total = db_sess.query(Celebrity).count()
        approved = (
            db_sess.query(Celebrity)
            .filter(Celebrity.is_approved.is_(True))
            .count()
        )
        pending = total - approved
        users_count = db_sess.query(User).count()
        scores_count = db_sess.query(Score).count()

        # Считаем у скольких знаменитостей есть фото (не дефолтное)
        with_photos = (
            db_sess.query(Celebrity)
            .filter(
                Celebrity.image.isnot(None),
                Celebrity.image != "default_celeb.png",
                Celebrity.image.like("celebrities/%"),
            )
            .count()
        )

        pending_celebs = (
            db_sess.query(Celebrity)
            .filter(Celebrity.is_approved.is_(False))
            .all()
        )
        return render_template(
            "admin.html",
            title="Админ-панель",
            stats={
                "total": total,
                "approved": approved,
                "pending": pending,
                "users": users_count,
                "scores": scores_count,
                "with_photos": with_photos,
            },
            pending_celebs=pending_celebs,
        )
    finally:
        db_sess.close()


@app.route("/admin/fetch_photos", methods=["POST"])
@login_required
def admin_fetch_photos():
    """Запускает подтягивание фото с Wikipedia.

    Возвращает JSON с отчётом - сколько успешно скачано.
    Запускается из админ-панели через AJAX.
    """
    if not current_user.is_admin:
        return jsonify({"error": "Доступ запрещён"}), 403

    force = bool(request.json and request.json.get("force"))

    try:
        from fetch_photos import fetch_all_report

        result = fetch_all_report(force=force)
        return jsonify(result)
    except Exception as e:  # pylint: disable=broad-except
        return jsonify({"error": str(e)}), 500


@app.route("/admin/approve/<int:celeb_id>", methods=["POST"])
@login_required
def admin_approve(celeb_id: int):
    """Одобряет знаменитость, добавленную пользователем."""
    if not current_user.is_admin:
        abort(403)
    db_sess = db_session.create_session()
    try:
        celeb = db_sess.query(Celebrity).get(celeb_id)
        if not celeb:
            abort(404)
        celeb.is_approved = True
        db_sess.commit()
        flash(f"«{celeb.name}» одобрена и появилась в игре.", "success")
    finally:
        db_sess.close()
    return redirect(url_for("admin_panel"))


# ---------------------------------------------------------------------------
# Обработчики ошибок
# ---------------------------------------------------------------------------


@app.errorhandler(404)
def not_found_error(error):
    return render_template("error.html", title="404", code=404,
                           message="Страница не найдена"), 404


@app.errorhandler(403)
def forbidden_error(error):
    return render_template("error.html", title="403", code=403,
                           message="Доступ запрещён"), 403


@app.errorhandler(500)
def internal_error(error):
    return render_template("error.html", title="500", code=500,
                           message="Внутренняя ошибка сервера"), 500


# ---------------------------------------------------------------------------
# Запуск
# ---------------------------------------------------------------------------


def init_app() -> None:
    """Инициализирует БД, создаёт папки для загрузок."""
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_FOLDER, "avatars"), exist_ok=True)
    os.makedirs(
        os.path.join(UPLOAD_FOLDER, "celebrities"), exist_ok=True
    )
    db_session.global_init(DB_FILE)


if __name__ == "__main__":
    init_app()
    # Заполнить БД начальными данными, если она пуста
    from seed_data import seed_if_empty

    seed_if_empty()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
