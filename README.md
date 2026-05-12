# Higher · Lower — кто популярнее, богаче, тяжелее?

Финальный проект по теме WEB (Яндекс.Лицей).

Веб-игра в духе Higher Lower Game. Пользователю показывают двух знаменитостей,
он должен угадать, у кого больше выбранный показатель: количество подписчиков
в Instagram, состояние или вес. Каждый верный ответ — плюс одно очко.
Ошибка — конец игры, счёт записывается в таблицу лидеров.

---

## Что внутри

### Используемые технологии

| Категория | Технологии |
|-----------|------------|
| Бэкенд | Python 3.11, Flask 3, SQLAlchemy ORM, Flask-Login, Flask-WTF |
| База данных | SQLite (по умолчанию), легко переключается на PostgreSQL |
| Фронтенд | Bootstrap 5, кастомный CSS, ванильный JS, Jinja2 |
| Внешний API | API ЦБ РФ (курс USD/RUB) |
| Деплой | Gunicorn + Render/Heroku (готов Procfile) |

### Какие требования из ТЗ закрыты

- ✅ `requirements.txt` для управления зависимостями
- ✅ Bootstrap (бесшовно интегрирован в кастомный дизайн)
- ✅ ORM-модели (4 таблицы: User, Celebrity, Score, Comment)
- ✅ Регистрация и авторизация (`flask-login` + хэширование паролей)
- ✅ Загрузка и использование файлов (аватары + фото знаменитостей)
- ✅ REST API (`/api/v1/...`) и использование стороннего (ЦБ РФ)
- ✅ Хранение данных в БД (SQLite)
- ✅ Готов к хостингу (Gunicorn, Procfile, переменные окружения)

---

## Архитектура

```
higher_lower/
├── main.py                   # Точка входа, Flask-приложение и роуты
├── seed_data.py              # Заполнение БД 40+ знаменитостями
├── requirements.txt
├── Procfile                  # Для деплоя
│
├── data/                     # ORM-модели
│   ├── db_session.py         # Инициализация SQLAlchemy
│   ├── __all_models.py
│   ├── users.py              # Пользователи (с UserMixin)
│   ├── celebrities.py        # Знаменитости
│   ├── scores.py             # Результаты игр
│   └── comments.py           # Комментарии к карточкам
│
├── forms/                    # WTForms-формы
│   ├── user.py               # Регистрация, вход
│   └── celebrity.py          # Добавление, комментарии
│
├── api/                      # API-слой
│   ├── celebrities_api.py    # REST Blueprint
│   └── currency_api.py       # Клиент ЦБ РФ
│
├── templates/                # Jinja2-шаблоны
│   ├── base.html             # Общий каркас с навигацией
│   ├── index.html            # Главная
│   ├── play.html             # Экран игры
│   ├── login.html, register.html
│   ├── celebrity_list.html, celebrity_detail.html, celebrity_form.html
│   ├── leaderboard.html
│   ├── profile.html
│   ├── about.html, currency.html, error.html
│
└── static/
    ├── css/style.css         # Все стили
    ├── js/game.js            # Игровая логика на клиенте
    ├── img/                  # SVG-заглушки
    └── uploads/              # Пользовательские файлы
```

---

## Запуск локально

```bash
# 1. Клонируем репозиторий
git clone <repo-url>
cd higher_lower

# 2. Создаём виртуальное окружение
python -m venv .venv
source .venv/bin/activate    # macOS / Linux
# .venv\Scripts\activate     # Windows

# 3. Устанавливаем зависимости
pip install -r requirements.txt

# 4. Запускаем
python main.py

# Откроется http://127.0.0.1:5000
```

При первом запуске БД заполняется 40+ популярными людьми
(Роналду, Месси, Тейлор Свифт, Илон Маск, Сергей Бурунов и т.д.) и создаётся
администратор: `admin@higher.lower` / `admin12345`.

### Скачать фото знаменитостей из Wikipedia

После первого запуска можно автоматически подтянуть реальные фото:

```bash
python fetch_photos.py
```

Скрипт обращается к открытому API Википедии и сохраняет картинки в
`static/uploads/celebrities/`. Фото берутся из Wikimedia Commons под
лицензией Creative Commons — это безопаснее, чем парсить Google.

---

## Управление в игре

- **Клик по правой карточке** = «у неё БОЛЬШЕ»
- **Кнопка снизу «МЕНЬШЕ»** = «у неё МЕНЬШЕ»
- **Клавиатура:** ↑/W = больше, ↓/S = меньше

---

## REST API

| Метод | Эндпоинт | Описание |
|-------|----------|----------|
| GET | `/api/v1/celebrities` | Список всех знаменитостей (JSON) |
| GET | `/api/v1/celebrities/<id>` | Карточка по id |
| GET | `/api/v1/celebrities/random_pair` | Случайная пара для игры |
| POST | `/api/v1/celebrities` | Добавить (требует JSON-тело) |

Пример:
```bash
curl http://localhost:5000/api/v1/celebrities/random_pair
```

---

## Деплой

В репозитории уже есть `Procfile` для Render / Heroku. Достаточно подключить
репозиторий, выбрать команду запуска `gunicorn main:app` и установить
переменную окружения `SECRET_KEY`.

---

## Развитие

Что ещё можно добавить:
- Парсинг подписчиков из Instagram API в реальном времени
- Мультиплеер (играть с другом по комнате)
- Категории режимов (актёры, спортсмены, бизнесмены отдельно)
- Достижения и ачивки
- Темная тема
