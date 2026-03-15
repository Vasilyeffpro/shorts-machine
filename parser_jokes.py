"""Парсер анекдотов с сайта anekdot.ru (через RSS) и альтернативных источников."""

import random
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

import config


# Встроенные анекдоты для fallback (если сайт недоступен)
FALLBACK_JOKES = [
    "Колобок повесился.",
    "Приходит заяц в бар: «Налейте мне пива!» Бармен: «А деньги у тебя есть?» Заяц: «А я без денег!»",
    "— Алло, это полиция? У меня украли велосипед! — Где именно? — На углу! — А когда? — Только что! — Хорошо, мы вышлем патруль. — А что мне делать пока? — Стоять на углу и ждать!",
    "Сидят два программиста, один другому: «А у тебя есть дети?» — «Нет, я гетеросексуал.»",
    "— Доктор, у меня болит голова. — Это от того, что вы много думаете. — Тогда давайте лечите похмелье!",
    "Жена мужу: «Ты почему не целуешь меня, когда приходишь с работы?» — «Я же не курьер!»",
    "— Ты любишь меня? — Люблю! — А почему не говоришь? — Я же не радио!",
    "Приходит мужик к врачу. Врач: «У меня для вас две новости: хорошая и плохая.» — «Начните с хорошей.» — «Вам не нужно будет платить за прием.»",
    "— Папа, а что такое «хорошо» и что такое «плохо»? — Ну, сынок, вот если я тебе дам конфету — это хорошо. А если ты съешь её до обеда — это плохо.",
    "Спорят два программиста: «Linux лучше!» — «Нет, Windows лучше!» — «А почему?» — «Ну, там кнопка Пуск есть!»",
    "— Мам, я хочу мороженое! — Купи себе. — А где взять деньги? — Заработай! — А как? — Не ной! — Мам, я хочу мороженое!",
    "Объявление: «Продам гараж. В хорошем состоянии, как новый. Просто так стоит, машину жалко.»",
    "— Почему вы не отвечаете на мой вопрос? — Потому что я не знаю ответа. — А почему вы не сказали это сразу? — Потому что не хотел показаться глупым.",
    "Встречаются два друга: «Как жизнь?» — «Как в шахмате: шаг вперед, два назад.» — «А почему не сдался?» — «Потому что я не шахматист, я шашки играю.»",
    "— Вы верите в любовь с первого взгляда, или мне пройти еще раз? — Верю, но лучше пройдите еще раз, я не разглядел.",
]


def log_info(message: str) -> None:
    """Вывод информационного сообщения."""
    print(f"[INFO] {message}")


def log_success(message: str) -> None:
    """Вывод сообщения об успехе."""
    print(f"[SUCCESS] {message}")


def log_error(message: str) -> None:
    """Вывод сообщения об ошибке."""
    print(f"[ERROR] {message}")


def load_history() -> set[str]:
    """
    Загрузка истории использованных анекдотов из history.txt.
    """
    history_path = Path(config.HISTORY_FILE)
    if not history_path.exists():
        return set()

    with open(history_path, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())


def save_to_history(joke: str) -> None:
    """
    Сохранение анекдота в историю.
    """
    history_path = Path(config.HISTORY_FILE)
    history_path.parent.mkdir(parents=True, exist_ok=True)

    with open(history_path, "a", encoding="utf-8") as f:
        f.write(joke + "\n")


def fetch_jokes_page(page: int = 1) -> str | None:
    """
    Получение RSS ленты с анекдотами с anekdot.ru.
    Работает БЕЗ ПРОКСИ (прямое соединение).
    """
    # RSS лента со свежими анекдотами
    url = "https://www.anekdot.ru/rss/export_j.xml"

    try:
        log_info(f"Загрузка RSS ленты с anekdot.ru (прямое соединение)...")
        response = requests.get(
            url,
            timeout=60,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "application/rss+xml,application/xml,*/*;q=0.8",
                "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
            }
        )
        response.raise_for_status()
        return response.text

    except requests.exceptions.RequestException as e:
        log_error(f"Ошибка загрузки RSS: {e}")
        return None


def parse_jokes_from_rss(rss_xml: str) -> list[str]:
    """
    Парсинг анекдотов из RSS ленты anekdot.ru.
    """
    jokes = []
    
    try:
        root = ET.fromstring(rss_xml)
        
        # Находим все элементы item
        for item in root.findall('.//item'):
            description = item.find('description')
            if description is not None and description.text:
                text = description.text.strip()
                # Очищаем от HTML тегов
                text = text.replace('<![CDATA[', '').replace(']]>', '')
                text = " ".join(text.split())
                
                # Фильтры
                if len(text) < 20:
                    continue
                if text not in jokes:
                    jokes.append(text)
                    
    except ET.ParseError as e:
        log_error(f"Ошибка парсинга RSS XML: {e}")
        # Пробуем альтернативный метод - regex для CDATA
        import re
        cdata_matches = re.findall(r'<!\[CDATA\[(.*?)\]\]>', rss_xml)
        for match in cdata_matches:
            text = " ".join(match.split())
            if len(text) >= 20 and text not in jokes:
                jokes.append(text)
    
    log_info(f"Всего найдено анекдотов в RSS: {len(jokes)}")
    return jokes


def parse_jokes_from_html(html: str) -> list[str]:
    """
    Парсинг анекдотов из RSS (вызывает parse_jokes_from_rss).
    """
    return parse_jokes_from_rss(html)


def get_jokes(count: int = 10) -> list[str]:
    """Получение списка анекдотов из RSS."""
    all_jokes = []
    
    html = fetch_jokes_page()
    if not html:
        return []

    jokes = parse_jokes_from_html(html)
    all_jokes.extend(jokes)

    log_info(f"Найдено {len(all_jokes)} анекдотов в RSS")
    return all_jokes


def get_fresh_jokes(count: int = 3) -> list[str]:
    """
    Получение свежих анекдотов, которых нет в истории.
    Проверяет history.txt для исключения повторов.
    """
    history = load_history()
    log_info(f"В истории {len(history)} анекдотов")

    all_jokes = get_jokes(count * 3)  # Берем с запасом

    # Фильтруем уже использованные
    fresh_jokes = [joke for joke in all_jokes if joke not in history]

    log_success(f"Найдено {len(fresh_jokes)} новых анекдотов")

    return fresh_jokes[:count] if len(fresh_jokes) >= count else fresh_jokes


def get_jokes_for_videos(count: int = 3) -> list[str]:
    """
    Получение анекдотов для создания видео.
    Если не хватает новых - используем fallback.
    """
    jokes = get_fresh_jokes(count)

    if len(jokes) < count:
        log_info(f"Недостаточно новых анекдотов ({len(jokes)} из {count}), используем fallback...")
        for joke in FALLBACK_JOKES:
            if joke not in jokes and len(jokes) < count:
                jokes.append(joke)

    return jokes[:count]


def mark_jokes_as_used(jokes: list[str]) -> None:
    """
    Отметка анекдотов как использованных (запись в history.txt).
    """
    for joke in jokes:
        save_to_history(joke)
    log_info(f"Отмечено {len(jokes)} анекдотов в истории")


if __name__ == "__main__":
    # Тест модуля
    jokes = get_fresh_jokes(3)
    for i, joke in enumerate(jokes, 1):
        print(f"\n{i}. {joke}")
