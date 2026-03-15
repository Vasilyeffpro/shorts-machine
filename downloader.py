"""Модуль для поиска и скачивания вертикальных видео с Pexels."""

import os
import random
from pathlib import Path

import requests

import config


def log_info(message: str) -> None:
    """Вывод информационного сообщения."""
    print(f"[INFO] {message}")


def log_success(message: str) -> None:
    """Вывод сообщения об успехе."""
    print(f"[SUCCESS] {message}")


def log_error(message: str) -> None:
    """Вывод сообщения об ошибке."""
    print(f"[ERROR] {message}")


def search_videos(query: str, orientation: str = None, per_page: int = None) -> list[dict] | None:
    """
    Поиск видео на Pexels.
    Работает ЧЕРЕЗ ПРОКСИ.

    Args:
        query: Поисковый запрос.
        orientation: Ориентация видео (portrait, landscape, square).
        per_page: Количество результатов.

    Returns:
        Список словарей с информацией о видео или None при ошибке.
    """
    orientation = orientation or config.PEXELS_ORIENTATION
    per_page = per_page or config.PEXELS_PER_PAGE

    url = "https://api.pexels.com/videos/search"
    headers = {
        "Authorization": config.PEXELS_API_KEY
    }
    params = {
        "query": query,
        "orientation": orientation,
        "per_page": per_page,
    }

    try:
        log_info(f"Поиск видео: {query} ({orientation})...")
        response = requests.get(
            url,
            headers=headers,
            params=params,
            proxies=config.PROXIES,
            timeout=60
        )
        response.raise_for_status()

        data = response.json()
        videos = data.get("videos", [])

        if not videos:
            log_error(f"Видео не найдены по запросу: {query}")
            return None

        log_success(f"Найдено {len(videos)} видео")
        return videos

    except requests.exceptions.ProxyError as e:
        log_error("Прокси Pexels недоступен, проверьте баланс или настройки")
        log_error(f"Детали: {e}")
        return None
    except requests.exceptions.RequestException as e:
        log_error(f"Ошибка запроса к Pexels: {e}")
        return None


def download_video(video_url: str, save_path: str) -> bool:
    """
    Скачивание видео по URL с Authorization заголовком и прокси.
    Работает ЧЕРЕЗ ПРОКСИ.

    Args:
        video_url: URL для скачивания.
        save_path: Путь для сохранения файла.

    Returns:
        True при успехе, False при ошибке.
    """
    try:
        log_info(f"Скачивание видео (через прокси)...")
        
        # Заголовки с API ключом для авторизации
        headers = {
            "Authorization": config.PEXELS_API_KEY
        }
        
        response = requests.get(
            video_url,
            headers=headers,
            stream=True,
            proxies=config.PROXIES,
            timeout=120
        )
        response.raise_for_status()

        # Создаем директорию если не существует
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)

        with open(save_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        log_success(f"Видео сохранено: {save_path}")
        return True

    except requests.exceptions.ProxyError as e:
        log_error("Прокси Pexels недоступен, проверьте баланс или настройки")
        log_error(f"Детали: {e}")
        return False
    except requests.exceptions.RequestException as e:
        log_error(f"Ошибка скачивания видео: {e}")
        return False


def get_best_video_file(video_data: dict) -> str | None:
    """
    Получение URL лучшего видеофайла (Full HD или HD).

    Args:
        video_data: Данные видео от Pexels.

    Returns:
        URL видеофайла или None.
    """
    video_files = video_data.get("video_files", [])

    # Приоритет: Full HD (1080p) -> HD (720p) -> SD (540p) -> остальные
    priority = ["1080", "960", "720", "540", "480"]

    for quality in priority:
        for file in video_files:
            if file.get("quality") == quality and file.get("file_type") == "video/mp4":
                return file.get("link")

    # Если ничего не найдено, берем первый mp4
    for file in video_files:
        if file.get("file_type") == "video/mp4":
            return file.get("link")

    return None


def download_random_video(output_folder: str = None, query: str = None) -> str | None:
    """
    Поиск и скачивание случайного видео.

    Args:
        output_folder: Папка для сохранения.
        query: Поисковый запрос.

    Returns:
        Путь к скачанному файлу или None при ошибке.
    """
    output_folder = output_folder or config.VIDEOS_FOLDER

    videos = search_videos(query=query)
    if not videos:
        return None

    # Выбираем случайное видео
    video_data = random.choice(videos)
    video_url = get_best_video_file(video_data)

    if not video_url:
        log_error("Не удалось получить URL видео")
        return None

    # Генерируем имя файла
    video_id = video_data.get("id", random.randint(1000, 9999))
    filename = f"pexels_{video_id}.mp4"
    save_path = os.path.join(output_folder, filename)

    if download_video(video_url, save_path):
        return save_path

    return None


if __name__ == "__main__":
    # Тест модуля
    result = download_random_video()
    if result:
        print(f"Тест успешен: {result}")
    else:
        print("Тест не удался")
