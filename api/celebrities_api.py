"""REST API для работы со знаменитостями.

Реализует GET-запросы (список всех, одна по id, случайная пара)
и POST-запрос (добавление новой).
"""
import random

from flask import Blueprint, abort, jsonify, request

from data import db_session
from data.celebrities import Celebrity

api_blueprint = Blueprint("api", __name__, url_prefix="/api/v1")


def celebrity_to_dict(celeb: Celebrity) -> dict:
    """Преобразует объект знаменитости в JSON-совместимый словарь."""
    return {
        "id": celeb.id,
        "name": celeb.name,
        "profession": celeb.profession,
        "country": celeb.country,
        "description": celeb.description,
        "image": celeb.image,
        "followers": celeb.followers,
        "net_worth": celeb.net_worth,
        "weight": celeb.weight,
    }


@api_blueprint.route("/celebrities", methods=["GET"])
def get_celebrities():
    """Возвращает список всех одобренных знаменитостей."""
    session = db_session.create_session()
    try:
        celebs = (
            session.query(Celebrity)
            .filter(Celebrity.is_approved.is_(True))
            .all()
        )
        return jsonify(
            {"celebrities": [celebrity_to_dict(c) for c in celebs]}
        )
    finally:
        session.close()


@api_blueprint.route("/celebrities/<int:celeb_id>", methods=["GET"])
def get_celebrity(celeb_id: int):
    """Возвращает данные одной знаменитости по её id."""
    session = db_session.create_session()
    try:
        celeb = session.query(Celebrity).get(celeb_id)
        if not celeb:
            abort(404, description="Celebrity not found")
        return jsonify({"celebrity": celebrity_to_dict(celeb)})
    finally:
        session.close()


@api_blueprint.route("/celebrities/random_pair", methods=["GET"])
def random_pair():
    """Возвращает случайную пару знаменитостей для игры.

    Параметр запроса exclude_id - исключить из выборки знаменитость
    с этим id (используется, чтобы перетасовать вторую карточку).
    """
    exclude_id = request.args.get("exclude_id", type=int)
    session = db_session.create_session()
    try:
        query = session.query(Celebrity).filter(
            Celebrity.is_approved.is_(True)
        )
        celebs = query.all()
        if len(celebs) < 2:
            abort(400, description="Not enough celebrities in database")

        first, second = random.sample(celebs, 2)
        if exclude_id is not None:
            # Если нужно исключить - пробуем подобрать вторую
            available = [c for c in celebs if c.id != exclude_id]
            if available:
                first_obj = session.query(Celebrity).get(exclude_id)
                if first_obj:
                    first = first_obj
                    second = random.choice(available)
        return jsonify(
            {
                "first": celebrity_to_dict(first),
                "second": celebrity_to_dict(second),
            }
        )
    finally:
        session.close()


@api_blueprint.route("/celebrities", methods=["POST"])
def create_celebrity():
    """Создаёт новую знаменитость (требует поля name, followers и т.п.).

    Используется внешними клиентами через REST. На фронтенде есть
    отдельная форма с FileField для загрузки фото.
    """
    if not request.json:
        return jsonify({"error": "Empty request body"}), 400

    required = ["name", "followers", "net_worth", "weight"]
    for field in required:
        if field not in request.json:
            return jsonify({"error": f"Missing field: {field}"}), 400

    session = db_session.create_session()
    try:
        celeb = Celebrity(
            name=request.json["name"],
            profession=request.json.get("profession"),
            country=request.json.get("country"),
            description=request.json.get("description"),
            followers=request.json["followers"],
            net_worth=request.json["net_worth"],
            weight=request.json["weight"],
            is_approved=False,  # требует ручного одобрения админом
        )
        session.add(celeb)
        session.commit()
        return jsonify({"success": True, "id": celeb.id}), 201
    finally:
        session.close()


@api_blueprint.errorhandler(404)
def not_found(error):
    """Обработчик 404 для API."""
    return jsonify({"error": "Not found"}), 404


@api_blueprint.errorhandler(400)
def bad_request(error):
    """Обработчик 400 для API."""
    return jsonify({"error": "Bad request"}), 400
