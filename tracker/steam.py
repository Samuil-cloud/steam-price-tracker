"""HTTP-клиент для открытых эндпоинтов Steam.

Никаких API-ключей — используем store.steampowered.com.
Все цены возвращаются в центах (int), валюта USD.
"""
import time
from typing import Optional

import requests


# Базовый URL магазина Steam (не путать с Steam Web API).
STEAM_STORE = "https://store.steampowered.com"

# Дефолтные параметры региона и языка. Переопределяются из settings при вызове.
DEFAULT_CC = "us"
DEFAULT_LANG = "ru"

# Лимит Steam: ~200 запросов за 5 минут. Держимся с запасом.
BATCH_SIZE = 20
PAUSE_BETWEEN_BATCHES = 1.5  # секунды
PAUSE_BETWEEN_META = 2.0     # секунды при импорте метаданных


def _request(url: str, params: dict, timeout: int = 15) -> Optional[dict]:
    """Один HTTP-запрос с обработкой ошибок. Возвращает JSON или None."""
    headers = {"User-Agent": "SteamTracker/1.0 (student project)"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=timeout)
        if resp.status_code == 429:
            # Steam ограничил частоту — прерываем цикл, не роняем всё.
            print(f"[steam] 429 Too Many Requests на {url}")
            return None
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"[steam] Ошибка запроса {url}: {e}")
        return None


def fetch_prices(appids: list[int], cc: str = DEFAULT_CC, lang: str = DEFAULT_LANG) -> dict[int, dict]:
    """Получить цены для списка appid одним запросом (filters=price_overview).

    Возвращает {appid: {name, final_price, initial_price, discount_percent, is_available}}.
    Steam разрешает передавать несколько appid только с этим фильтром.
    """
    if not appids:
        return {}

    # Разбиваем на батчи по BATCH_SIZE.
    result = {}
    for i in range(0, len(appids), BATCH_SIZE):
        batch = appids[i:i + BATCH_SIZE]
        appids_str = ",".join(str(a) for a in batch)
        data = _request(
            f"{STEAM_STORE}/api/appdetails",
            params={"appids": appids_str, "filters": "price_overview", "cc": cc, "l": lang},
        )
        if data is None:
            # 429 или сетевая ошибка — прерываем цикл, следующие батчи не пойдут.
            break

        for appid_str, entry in data.items():
            appid = int(appid_str)
            if not entry.get("success"):
                result[appid] = {"is_available": False}
                continue

            app_data = entry.get("data")
            # Грабля Steam: у бесплатных игр data приходит пустым списком [], а не словарём.
            if not isinstance(app_data, dict):
                result[appid] = {
                    "name": "",
                    "final_price": 0,
                    "initial_price": 0,
                    "discount_percent": 0,
                    "currency": "USD",
                    "is_available": True,
                }
                continue
            price = app_data.get("price_overview")
            if price:
                result[appid] = {
                    "name": app_data.get("name", ""),
                    "final_price": price["final"],
                    "initial_price": price.get("initial", price["final"]),
                    "discount_percent": price.get("discount_percent", 0),
                    "currency": price.get("currency", "USD"),
                    "is_available": True,
                }
            else:
                # Игра есть, но без price_overview — либо бесплатная, либо без цены.
                result[appid] = {
                    "name": app_data.get("name", ""),
                    "final_price": 0 if app_data.get("is_free") else None,
                    "initial_price": 0 if app_data.get("is_free") else None,
                    "discount_percent": 0,
                    "currency": "USD",
                    "is_available": app_data.get("is_free", False),
                }

        # Пауза между батчами, чтобы не упереться в лимит.
        if i + BATCH_SIZE < len(appids):
            time.sleep(PAUSE_BETWEEN_BATCHES)

    return result


def fetch_meta(appid: int, cc: str = DEFAULT_CC, lang: str = DEFAULT_LANG) -> Optional[dict]:
    """Получить метаданные одной игры (название, жанры, описание, обложка).

    Возвращает словарь или None при ошибке.
    """
    data = _request(
        f"{STEAM_STORE}/api/appdetails",
        params={"appids": str(appid), "cc": cc, "l": lang},
    )
    if data is None:
        return None

    entry = data.get(str(appid))
    if not entry or not entry.get("success"):
        return None

    app_data = entry["data"]
    genres_list = [g["description"] for g in app_data.get("genres", [])]
    categories_list = [c["description"] for c in app_data.get("categories", [])]
    price = app_data.get("price_overview")

    # Собираем поддерживаемые платформы в строку (например: "Windows, Mac, Linux")
    plat_dict = app_data.get("platforms", {})
    plat_names = []
    if plat_dict.get("windows"):
        plat_names.append("Windows")
    if plat_dict.get("mac"):
        plat_names.append("macOS")
    if plat_dict.get("linux"):
        plat_names.append("Linux")

    return {
        "name": app_data.get("name", ""),
        "header_image": app_data.get("header_image", ""),
        "short_description": app_data.get("short_description", ""),
        "genres": ", ".join(genres_list[:3]),
        "developers": ", ".join(app_data.get("developers", [])[:2]),
        "publishers": ", ".join(app_data.get("publishers", [])[:2]),
        "release_date": app_data.get("release_date", {}).get("date", ""),
        "platforms": ", ".join(plat_names),
        "final_price": price["final"] if price else (0 if app_data.get("is_free") else None),
        "initial_price": price.get("initial", price["final"]) if price else (0 if app_data.get("is_free") else None),
        "discount_percent": price.get("discount_percent", 0) if price else 0,
        "currency": price.get("currency", "USD") if price else "USD",
        "is_available": bool(price) or app_data.get("is_free", False),
        "categories": ", ".join(categories_list[:5]),
    }


def fetch_specials(cc: str = DEFAULT_CC, lang: str = DEFAULT_LANG) -> list[dict]:
    """Получить текущие скидки из подборки specials.

    Возвращает список словарей. Бандлы (с /sub/ в header_image) отфильтровываем.
    """
    data = _request(
        f"{STEAM_STORE}/api/featuredcategories",
        params={"cc": cc, "l": lang},
    )
    if data is None:
        return []

    items = data.get("specials", {}).get("items", [])
    result = []
    for item in items:
        header = item.get("header_image", "")
        # Бандлы имеют URL вида /sub/..., игры — /apps/...
        if "/sub/" in header:
            continue
        price = item.get("final_price")
        if price is None:
            continue
        result.append({
            "appid": item["id"],
            "name": item.get("name", ""),
            "header_image": header,
            "final_price": price,
            "initial_price": item.get("original_price", price),
            "discount_percent": item.get("discount_percent", 0),
            "currency": item.get("currency", "USD"),
            "is_available": True,
        })
    return result