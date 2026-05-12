"""Скрипт скачивания фото знаменитостей с Wikipedia.

Использует публичный REST API Википедии. Данные открытые,
лицензия Creative Commons. Безопаснее, чем парсить Google
Images, потому что там фото защищены авторским правом.

Запуск из терминала:
    python fetch_photos.py            # скачать недостающие
    python fetch_photos.py --force    # перекачать всё

Также используется админ-панелью на сайте через AJAX:
    POST /admin/fetch_photos
"""
import os
import time
import urllib.parse

import requests

from data import db_session
from data.celebrities import Celebrity

# Импортируем константы из main.py
# (но избегаем циклического импорта: main импортирует fetch_photos
#  только в функции, не на верхнем уровне)
from main import DB_FILE, UPLOAD_FOLDER

WIKI_API = "https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}"
USER_AGENT = "HigherLowerGame/1.0 (educational project)"

# Сопоставление: имя в БД -> (язык Вики, название статьи)
WIKI_NAMES = {
    "Cristiano Ronaldo": ("en", "Cristiano_Ronaldo"),
    "Lionel Messi": ("en", "Lionel_Messi"),
    "Selena Gomez": ("en", "Selena_Gomez"),
    "Kylie Jenner": ("en", "Kylie_Jenner"),
    "Dwayne Johnson": ("en", "Dwayne_Johnson"),
    "Ariana Grande": ("en", "Ariana_Grande"),
    "Kim Kardashian": ("en", "Kim_Kardashian"),
    "Beyoncé": ("en", "Beyoncé"),
    "Kendall Jenner": ("en", "Kendall_Jenner"),
    "Justin Bieber": ("en", "Justin_Bieber"),
    "Taylor Swift": ("en", "Taylor_Swift"),
    "Neymar Jr.": ("en", "Neymar"),
    "Nicki Minaj": ("en", "Nicki_Minaj"),
    "Miley Cyrus": ("en", "Miley_Cyrus"),
    "Katy Perry": ("en", "Katy_Perry"),
    "Rihanna": ("en", "Rihanna"),
    "LeBron James": ("en", "LeBron_James"),
    "Virat Kohli": ("en", "Virat_Kohli"),
    "Drake": ("en", "Drake_(musician)"),
    "Billie Eilish": ("en", "Billie_Eilish"),
    "Elon Musk": ("en", "Elon_Musk"),
    "Jeff Bezos": ("en", "Jeff_Bezos"),
    "Mark Zuckerberg": ("en", "Mark_Zuckerberg"),
    "Bill Gates": ("en", "Bill_Gates"),
    "Warren Buffett": ("en", "Warren_Buffett"),
    "Khaby Lame": ("en", "Khaby_Lame"),
    "MrBeast": ("en", "MrBeast"),
    "Shakira": ("en", "Shakira"),
    "Vin Diesel": ("en", "Vin_Diesel"),
    "Will Smith": ("en", "Will_Smith"),
    "Eminem": ("en", "Eminem"),
    "Lady Gaga": ("en", "Lady_Gaga"),
    "Adele": ("en", "Adele"),
    "Kanye West": ("en", "Kanye_West"),
    "Bad Bunny": ("en", "Bad_Bunny"),
    "Donald Trump": ("en", "Donald_Trump"),
    "Conor McGregor": ("en", "Conor_McGregor"),
    "Floyd Mayweather": ("en", "Floyd_Mayweather_Jr."),
    "Mike Tyson": ("en", "Mike_Tyson"),
    "Khloé Kardashian": ("en", "Khloé_Kardashian"),
    "Kourtney Kardashian": ("en", "Kourtney_Kardashian"),
    "Сергей Бурунов": ("ru", "Бурунов,_Сергей_Александрович"),
}


def fetch_image_url(name: str, lang: str, title: str) -> str | None:
    """Запрашивает URL фото знаменитости через Wikipedia REST API."""
    encoded = urllib.parse.quote(title, safe="")
    url = WIKI_API.format(lang=lang, title=encoded)
    try:
        response = requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=10
        )
        if response.status_code != 200:
            return None
        data = response.json()
        image_info = data.get("originalimage") or data.get("thumbnail")
        if image_info and image_info.get("source"):
            return image_info["source"]
    except (requests.RequestException, ValueError):
        pass
    return None


def download_image(url: str, target_path: str) -> bool:
    """Скачивает картинку по URL и сохраняет в файл."""
    try:
        response = requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=15, stream=True
        )
        if response.status_code != 200:
            return False
        with open(target_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except requests.RequestException:
        return False


def slug(name: str) -> str:
    """Простой слаг из имени для имени файла."""
    return (
        name.lower()
        .replace(" ", "_")
        .replace(",", "")
        .replace(".", "")
        .replace("/", "")
        .replace("é", "e")
        .replace("ё", "е")
    )


def fetch_all(force: bool = False) -> None:
    """Скачивает фото для всех знаменитостей. CLI-вариант с print()."""
    report = fetch_all_report(force=force)
    print(f"\nГотово:")
    print(f"  Всего в БД: {report['total']}")
    print(f"  Скачано:    {report['downloaded']}")
    print(f"  Уже было:   {report['already_had']}")
    print(f"  Без вики:   {report['no_wiki_name']}")
    print(f"  Ошибок:     {report['failed']}")


def fetch_all_report(force: bool = False) -> dict:
    """Скачивает фото и возвращает JSON-отчёт.

    Используется и CLI и админ-панелью (через AJAX).
    """
    db_session.global_init(DB_FILE)
    sess = db_session.create_session()
    target_dir = os.path.join(UPLOAD_FOLDER, "celebrities")
    os.makedirs(target_dir, exist_ok=True)

    report = {
        "total": 0,
        "downloaded": 0,
        "already_had": 0,
        "no_wiki_name": 0,
        "failed": 0,
        "log": [],
    }

    try:
        celebs = sess.query(Celebrity).all()
        report["total"] = len(celebs)

        for celeb in celebs:
            wiki_info = WIKI_NAMES.get(celeb.name)
            if not wiki_info:
                report["no_wiki_name"] += 1
                report["log"].append({
                    "name": celeb.name, "status": "skip", "msg": "нет в карте"
                })
                continue

            current = celeb.image or ""
            if (
                not force
                and current
                and current != "default_celeb.png"
                and current.startswith("celebrities/")
            ):
                full_path = os.path.join(UPLOAD_FOLDER, current)
                if os.path.exists(full_path):
                    report["already_had"] += 1
                    report["log"].append({
                        "name": celeb.name, "status": "ok", "msg": "уже есть"
                    })
                    continue

            lang, title = wiki_info
            url = fetch_image_url(celeb.name, lang, title)
            if not url:
                report["failed"] += 1
                report["log"].append({
                    "name": celeb.name, "status": "fail", "msg": "нет URL"
                })
                continue

            ext = url.rsplit(".", 1)[-1].lower().split("?")[0]
            if ext not in {"jpg", "jpeg", "png", "gif", "webp"}:
                ext = "jpg"
            file_name = f"{slug(celeb.name)}.{ext}"
            target_path = os.path.join(target_dir, file_name)

            if download_image(url, target_path):
                celeb.image = f"celebrities/{file_name}"
                report["downloaded"] += 1
                report["log"].append({
                    "name": celeb.name,
                    "status": "downloaded",
                    "msg": file_name,
                })
            else:
                report["failed"] += 1
                report["log"].append({
                    "name": celeb.name, "status": "fail",
                    "msg": "ошибка скачивания",
                })

            time.sleep(0.3)

        sess.commit()
        return report
    finally:
        sess.close()


if __name__ == "__main__":
    import sys

    force_redownload = "--force" in sys.argv
    fetch_all(force=force_redownload)
