"""Клиент внешнего API курсов валют (ЦБ РФ).

Используется для конвертации состояния знаменитостей из долларов
в рубли. ЦБ РФ предоставляет публичный API без авторизации.
"""
import datetime
import xml.etree.ElementTree as ET

import requests

CBR_API_URL = "https://www.cbr.ru/scripts/XML_daily.asp"

# Кэшируем курс на сутки, чтобы не дёргать API при каждом запросе
_cache = {"date": None, "usd_rate": None}


def get_usd_to_rub() -> float:
    """Возвращает текущий курс доллара к рублю по данным ЦБ РФ.

    При ошибке сети возвращает значение по умолчанию - 90.0.
    """
    today = datetime.date.today()
    if _cache["date"] == today and _cache["usd_rate"]:
        return _cache["usd_rate"]

    try:
        response = requests.get(CBR_API_URL, timeout=5)
        response.encoding = "windows-1251"
        root = ET.fromstring(response.text)
        for valute in root.findall("Valute"):
            char_code = valute.find("CharCode")
            if char_code is not None and char_code.text == "USD":
                value_node = valute.find("Value")
                if value_node is not None and value_node.text:
                    rate = float(value_node.text.replace(",", "."))
                    _cache["date"] = today
                    _cache["usd_rate"] = rate
                    return rate
    except (requests.RequestException, ET.ParseError, ValueError) as e:
        print(f"Ошибка получения курса: {e}")

    return 90.0  # значение по умолчанию


def convert_to_rub(usd_millions: float) -> str:
    """Конвертирует сумму в миллионах долларов в рубли.

    Возвращает отформатированную строку, например '8.1 млрд ₽'.
    """
    rate = get_usd_to_rub()
    rub_total = usd_millions * 1_000_000 * rate
    if rub_total >= 1_000_000_000:
        return f"{rub_total / 1_000_000_000:.2f} млрд ₽"
    if rub_total >= 1_000_000:
        return f"{rub_total / 1_000_000:.1f} млн ₽"
    return f"{rub_total:,.0f} ₽".replace(",", " ")
