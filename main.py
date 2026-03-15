"""Главный скрипт проекта ShortsMachine."""

import os
import random
import sys
from datetime import datetime
from pathlib import Path

import config
from downloader import download_random_video
from video_maker import create_video
from parser_jokes import get_jokes_for_videos, mark_jokes_as_used


# Импорт colorama для цветного вывода
try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    class Fore:
        MAGENTA = ""
        CYAN = ""
        GREEN = ""
        RED = ""
        YELLOW = ""
        RESET_ALL = ""

    class Style:
        RESET_ALL = ""


def log_info(message: str) -> None:
    """Вывод информационного сообщения."""
    print(f"[INFO] {message}")


def log_success(message: str) -> None:
    """Вывод сообщения об успехе."""
    print(f"[SUCCESS] {message}")


def log_error(message: str) -> None:
    """Вывод сообщения об ошибке."""
    print(f"[ERROR] {message}")


def log_warning(message: str) -> None:
    """Вывод предупреждения."""
    print(f"[WARNING] {message}")


def create_short(
    joke: str,
    output_filename: str,
    video_query: str = None,
) -> str | None:
    """
    Создание одного Shorts видео с анекдотом.
    """
    # Создаем папки
    for folder in [config.DATA_FOLDER, config.READY_FOLDER, config.VIDEOS_FOLDER]:
        Path(folder).mkdir(parents=True, exist_ok=True)

    output_path = os.path.join(config.READY_FOLDER, output_filename)

    print(f"\n{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")
    log_info(f"Создание видео: {output_filename}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")
    print(f"📝 Анекдот: {joke[:80]}{'...' if len(joke) > 80 else ''}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}\n")

    # Шаг 1: Скачивание видео
    log_info("Шаг 1/2: Поиск и скачивание видео...")
    video_path = download_random_video(
        output_folder=config.VIDEOS_FOLDER,
        query=video_query,
    )

    if not video_path:
        log_error("Не удалось скачать видео")
        return None

    log_success(f"Видео скачано: {video_path}")

    # Шаг 2: Создание видео
    log_info("Шаг 2/2: Сборка видео...")
    result = create_video(
        video_path=video_path,
        text=joke,
        output_path=output_path,
        duration=None,  # Автоматический расчет
    )

    if not result:
        log_error("Не удалось создать видео")
        return None

    log_success(f"Видео готово: {result}")
    return result


def main() -> int:
    """
    Точка входа приложения.
    Автоматически генерирует 3 разных видео с разными анекдотами и фонами.
    """
    print(f"\n{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}ShortsMachine - Фабрика YouTube Shorts{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}\n")

    log_info(f"Время запуска: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log_info(f"Прокси: {config.PROXY}")
    log_info(f"Базовая длительность видео: {config.VIDEO_DURATION} сек (авто-расширение)")

    # Получаем 3 анекдота (проверка history.txt встроена)
    jokes = get_jokes_for_videos(count=3)

    if not jokes:
        log_error("Не удалось получить анекдоты")
        return 1

    log_success(f"Получено {len(jokes)} анекдотов")

    # Выбираем случайные темы для видео
    queries = random.sample(config.PEXELS_QUERIES, min(3, len(config.PEXELS_QUERIES)))
    log_info(f"Темы видео: {', '.join(queries)}")

    # Создаем 3 видео
    created_count = 0
    created_videos = []
    
    for i, joke in enumerate(jokes, 1):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"shorts_{timestamp}_{i}.mp4"
        video_query = queries[(i - 1) % len(queries)]

        log_info(f"Видео {i}/{len(jokes)} (тема: {video_query})")

        result = create_short(
            joke=joke,
            output_filename=output_filename,
            video_query=video_query,
        )

        if result:
            created_count += 1
            created_videos.append({
                "file": result,
                "joke": joke[:50] + "..." if len(joke) > 50 else joke,
            })

    # Отмечаем анекдоты как использованные
    if created_count > 0:
        used_jokes = [joke for joke in jokes[:created_count]]
        mark_jokes_as_used(used_jokes)

    # Итоговый отчет
    print(f"\n{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    if created_count > 0:
        log_success(f"🎉 Создано {created_count} видео!")
        log_success(f"Папка с видео: {config.READY_FOLDER}")
        print(f"\n{Fore.CYAN}Список видео:{Style.RESET_ALL}")
        for i, video in enumerate(created_videos, 1):
            print(f"  {i}. {video['file']} - {video['joke']}")
    else:
        log_error("Не удалось создать ни одного видео")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}\n")

    return 0 if created_count > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
