"""Заполнение базы данных стартовыми знаменитостями.

Данные собраны из открытых источников (приблизительные значения).
Формат:
    (имя, профессия, страна, подписчики в Instagram, состояние в млн $,
     вес в кг, описание)

Также этот модуль автоматически подхватывает фото из локальной папки
static/celebrities_photos/ — никакого онлайн-скачивания.
"""
import os
import shutil

from data import db_session
from data.celebrities import Celebrity
from data.users import User

# Стартовый набор популярных людей. Подписчики и состояние — приблизительные
# значения на 2024-2025 годы.
CELEBRITIES_DATA = [
    ("Cristiano Ronaldo", "Футболист", "Португалия",
     650_000_000, 600, 83.0,
     "Один из величайших футболистов всех времён, 5-кратный обладатель Золотого мяча."),
    ("Lionel Messi", "Футболист", "Аргентина",
     505_000_000, 600, 72.0,
     "Чемпион мира 2022, обладатель 8 Золотых мячей."),
    ("Selena Gomez", "Певица, актриса", "США",
     420_000_000, 800, 59.0,
     "Звезда сериала 'Wizards of Waverly Place', основатель Rare Beauty."),
    ("Kylie Jenner", "Модель, бизнесвумен", "США",
     400_000_000, 700, 60.0,
     "Создатель косметического бренда Kylie Cosmetics."),
    ("Dwayne Johnson", "Актёр", "США",
     395_000_000, 800, 118.0,
     "Бывший рестлер, звезда боевиков Hollywood, известен как 'The Rock'."),
    ("Ariana Grande", "Певица", "США",
     375_000_000, 240, 47.0,
     "Поп-звезда, обладательница нескольких премий Грэмми."),
    ("Kim Kardashian", "Знаменитость, бизнесвумен", "США",
     360_000_000, 1700, 53.0,
     "Звезда реалити-шоу, основательница SKIMS."),
    ("Beyoncé", "Певица", "США",
     320_000_000, 540, 60.0,
     "Звезда мирового масштаба, лидер группы Destiny's Child."),
    ("Kendall Jenner", "Модель", "США",
     290_000_000, 60, 60.0,
     "Одна из самых высокооплачиваемых моделей мира."),
    ("Justin Bieber", "Певец", "Канада",
     290_000_000, 300, 65.0,
     "Поп-звезда, его трек 'Baby' стал культовым."),
    ("Taylor Swift", "Певица", "США",
     280_000_000, 1100, 54.0,
     "Самая высокооплачиваемая певица 2023 года, тур Eras."),
    ("Neymar Jr.", "Футболист", "Бразилия",
     220_000_000, 200, 68.0,
     "Один из самых дорогих футбольных трансферов в истории."),
    ("Nicki Minaj", "Рэпер", "Тринидад и Тобаго",
     230_000_000, 130, 62.0,
     "Звезда хип-хопа, открывала жанр для женщин."),
    ("Miley Cyrus", "Певица", "США",
     220_000_000, 160, 54.0,
     "От звезды Disney до серьёзной поп-исполнительницы."),
    ("Katy Perry", "Певица", "США",
     205_000_000, 340, 60.0,
     "Хиты 'Roar', 'Firework' принесли мировую славу."),
    ("Rihanna", "Певица, бизнесвумен", "Барбадос",
     150_000_000, 1700, 61.0,
     "Создатель Fenty Beauty, миллиардер."),
    ("LeBron James", "Баскетболист", "США",
     160_000_000, 1200, 113.0,
     "Один из величайших баскетболистов NBA."),
    ("Virat Kohli", "Крикетист", "Индия",
     270_000_000, 130, 75.0,
     "Капитан сборной Индии по крикету."),
    ("Drake", "Рэпер", "Канада",
     145_000_000, 250, 91.0,
     "Один из самых популярных рэперов современности."),
    ("Billie Eilish", "Певица", "США",
     115_000_000, 50, 60.0,
     "Самый молодой обладатель премии 'Песня года' Грэмми."),
    ("Elon Musk", "Предприниматель", "США",
     0, 240_000, 80.0,
     "Основатель SpaceX, CEO Tesla, владелец X (Twitter)."),
    ("Jeff Bezos", "Предприниматель", "США",
     6_700_000, 200_000, 86.0,
     "Основатель Amazon, владелец Blue Origin."),
    ("Mark Zuckerberg", "Предприниматель", "США",
     14_000_000, 180_000, 70.0,
     "Создатель Facebook, CEO Meta Platforms."),
    ("Bill Gates", "Предприниматель", "США",
     4_400_000, 130_000, 80.0,
     "Сооснователь Microsoft, филантроп."),
    ("Warren Buffett", "Инвестор", "США",
     0, 140_000, 79.0,
     "Легендарный инвестор, председатель Berkshire Hathaway."),
    ("Khaby Lame", "Блогер", "Италия",
     80_000_000, 20, 75.0,
     "Самый популярный TikTok-блогер мира."),
    ("MrBeast", "Блогер", "США",
     63_000_000, 700, 95.0,
     "Самый популярный YouTube-канал в мире."),
    ("Shakira", "Певица", "Колумбия",
     93_000_000, 400, 53.0,
     "Колумбийская поп-звезда с хитом 'Waka Waka'."),
    ("Vin Diesel", "Актёр", "США",
     105_000_000, 225, 102.0,
     "Звезда франшизы 'Форсаж'."),
    ("Will Smith", "Актёр", "США",
     67_000_000, 350, 82.0,
     "Звезда 'Принц из Беверли-Хиллз', 'Люди в чёрном'."),
    ("Eminem", "Рэпер", "США",
     32_000_000, 250, 67.0,
     "Один из самых продаваемых рэперов в истории."),
    ("Lady Gaga", "Певица", "США",
     58_000_000, 320, 53.0,
     "Поп-икона, обладательница 'Оскара'."),
    ("Adele", "Певица", "Великобритания",
     55_000_000, 220, 67.0,
     "Британская певица, обладательница 16 Грэмми."),
    ("Kanye West", "Рэпер, дизайнер", "США",
     19_000_000, 400, 100.0,
     "Создатель бренда Yeezy, обладатель множества Грэмми."),
    ("Bad Bunny", "Рэпер", "Пуэрто-Рико",
     45_000_000, 88, 80.0,
     "Самый прослушиваемый артист на Spotify несколько лет подряд."),
    ("Donald Trump", "Политик", "США",
     30_000_000, 2700, 110.0,
     "45-й и 47-й президент США, миллиардер."),
    ("Conor McGregor", "Боец ММА", "Ирландия",
     46_000_000, 200, 70.0,
     "Бывший двойной чемпион UFC."),
    ("Floyd Mayweather", "Боксёр", "США",
     27_000_000, 400, 68.0,
     "Непобеждённый профессиональный боксёр (50-0)."),
    ("Mike Tyson", "Боксёр", "США",
     22_000_000, 10, 100.0,
     "Легендарный боксёр-тяжеловес, чемпион мира."),
    ("Khloé Kardashian", "Знаменитость", "США",
     310_000_000, 60, 60.0,
     "Звезда реалити-шоу 'Семейство Кардашьян'."),
    ("Kourtney Kardashian", "Знаменитость", "США",
     220_000_000, 65, 50.0,
     "Старшая из сестёр Кардашьян."),
    # Российские знаменитости
    ("Сергей Бурунов", "Актёр", "Россия",
     2_200_000, 8, 78.0,
     "Российский актёр и пародист. 'Полицейский с Рублёвки', 'Последний "
     "богатырь', официальный голос ДиКаприо в русском дубляже."),
]

# Транслитерация русских букв в латиницу для имён файлов
_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
    "ё": "е", "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
}

PHOTOS_DIR_NAME = "celebrities_photos"
SUPPORTED_EXTS = ("png", "jpg", "jpeg", "webp")


def slug(name: str) -> str:
    """Превращает имя знаменитости в имя файла.

    Примеры:
        'Cristiano Ronaldo' -> 'cristiano_ronaldo'
        'Сергей Бурунов'    -> 'sergey_burunov'
        'Beyoncé'           -> 'beyonce'
    """
    result = []
    for ch in name.lower():
        if ch in _TRANSLIT:
            result.append(_TRANSLIT[ch])
        elif ch == " ":
            result.append("_")
        elif ch in ".,/'\"":
            continue  # пропускаем знаки препинания
        elif ch == "é":
            result.append("e")
        elif ch == "è":
            result.append("e")
        elif ch == "ñ":
            result.append("n")
        else:
            result.append(ch)
    return "".join(result)


def find_photo_for(name: str, photos_dir: str) -> str | None:
    """Ищет файл фото для знаменитости в локальной папке.

    Возвращает относительный путь от static/uploads/ или None.
    """
    base = slug(name)
    for ext in SUPPORTED_EXTS:
        candidate = os.path.join(photos_dir, f"{base}.{ext}")
        if os.path.exists(candidate):
            return f"{base}.{ext}"  # возвращаем только имя файла
    return None


def seed_if_empty() -> None:
    """Если таблица celebrities пуста — заполняем её и создаём админа.

    При добавлении ищет файл фото в static/celebrities_photos/
    по имени-слагу. Если файл найден - он копируется в uploads/
    и прописывается в карточку.
    """
    sess = db_session.create_session()
    try:
        if sess.query(Celebrity).count() > 0:
            # БД уже не пуста, но проверим - может, появились новые фото
            _refresh_photos(sess)
            return

        print("Заполняю базу данных начальными данными...")
        from main import BASE_DIR, UPLOAD_FOLDER  # позднее импортирование

        photos_src = os.path.join(BASE_DIR, "static", PHOTOS_DIR_NAME)
        celeb_uploads = os.path.join(UPLOAD_FOLDER, "celebrities")
        os.makedirs(celeb_uploads, exist_ok=True)

        found_count = 0
        for row in CELEBRITIES_DATA:
            name, prof, country, followers, wealth, weight, desc = row

            # Ищем готовое фото в локальной папке
            image_name = "default_celeb.png"
            photo_file = find_photo_for(name, photos_src)
            if photo_file:
                # Копируем в static/uploads/celebrities/, чтобы вёрстка работала
                src_path = os.path.join(photos_src, photo_file)
                dst_path = os.path.join(celeb_uploads, photo_file)
                shutil.copy2(src_path, dst_path)
                image_name = f"celebrities/{photo_file}"
                found_count += 1

            celeb = Celebrity(
                name=name,
                profession=prof,
                country=country,
                description=desc,
                followers=followers,
                net_worth=wealth,
                weight=weight,
                image=image_name,
                is_approved=True,
            )
            sess.add(celeb)

        # Создаём дефолтного администратора
        if not sess.query(User).filter(User.email == "admin@higher.lower").first():
            admin = User(
                name="Admin",
                email="admin@higher.lower",
                is_admin=True,
            )
            admin.set_password("admin12345")
            sess.add(admin)

        sess.commit()
        print(f"Добавлено {len(CELEBRITIES_DATA)} знаменитостей "
              f"(с фото: {found_count}).")
        print("Создан администратор: admin@higher.lower / admin12345")
    finally:
        sess.close()


def _refresh_photos(sess) -> None:
    """Обновляет картинки знаменитостей из локальной папки.

    Запускается при каждом старте сервера. Если ты положил новый файл
    в static/celebrities_photos/, он автоматически появится у нужной
    знаменитости. Существующие фото не перезаписываются.
    """
    from main import BASE_DIR, UPLOAD_FOLDER

    photos_src = os.path.join(BASE_DIR, "static", PHOTOS_DIR_NAME)
    if not os.path.isdir(photos_src):
        return

    celeb_uploads = os.path.join(UPLOAD_FOLDER, "celebrities")
    os.makedirs(celeb_uploads, exist_ok=True)

    updated = 0
    for celeb in sess.query(Celebrity).all():
        # Если у знаменитости уже есть кастомное фото - не трогаем
        if celeb.image and celeb.image != "default_celeb.png":
            full_existing = os.path.join(UPLOAD_FOLDER, celeb.image)
            if os.path.exists(full_existing):
                continue

        photo_file = find_photo_for(celeb.name, photos_src)
        if photo_file:
            src_path = os.path.join(photos_src, photo_file)
            dst_path = os.path.join(celeb_uploads, photo_file)
            shutil.copy2(src_path, dst_path)
            celeb.image = f"celebrities/{photo_file}"
            updated += 1

    if updated:
        sess.commit()
        print(f"Обновлено фото у {updated} знаменитостей.")


if __name__ == "__main__":
    from main import DB_FILE

    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    db_session.global_init(DB_FILE)
    seed_if_empty()
