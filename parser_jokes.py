"""Парсер анекдотов с сайта anekdotbar.ru и альтернативных источников."""

import random
from pathlib import Path

import requests
from bs4 import BeautifulSoup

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
    Получение страницы с анекдотами.
    Работает БЕЗ ПРОКСИ (прямое соединение).
    """
    url = f"https://anekdotbar.ru/page/{page}/"

    try:
        log_info(f"Загрузка страницы {page} (прямое соединение)...")
        response = requests.get(
            url,
            timeout=60,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
            }
        )
        response.raise_for_status()
        return response.text

    except requests.exceptions.RequestException as e:
        log_error(f"Ошибка загрузки страницы: {e}")
        return None


def parse_joke_from_div(div) -> str | None:
    """
    Извлечение полного текста анекдота из div элемента.
    Собирает весь текст, включая разбитый на несколько <p> и <br>.
    БЕЗ ограничений по длине - берем анекдоты любой длины.
    """
    # Пробуем найти основной контейнер анекдота
    content_div = div.find("div", class_="anekdot-content")
    if content_div:
        text = content_div.get_text(separator=" ", strip=True)
    else:
        text = div.get_text(separator=" ", strip=True)

    # Очищаем текст
    text = " ".join(text.split())

    # Минимальные фильтры (только мусор отсекаем)
    if len(text) < 30:  # Слишком короткий
        return None
    if text.startswith("+") or text.startswith("-"):  # Это рейтинг
        return None
    if text.startswith("http"):  # Это ссылка
        return None
    if "реклама" in text.lower():  # Это реклама
        return None

    return text


def parse_jokes_from_html(html: str) -> list[str]:
    """
    Парсинг анекдотов из HTML.
    Собирает ВЕСЬ текст анекдота целиком, без ограничений по длине.
    """
    soup = BeautifulSoup(html, "html.parser")
    jokes = []

    # Удаляем скрипты и стили
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    # Ищем контейнеры с анекдотами
    possible_classes = [
        "anekdot", "anekdot-item", "anekdot-content",
        "post", "post-item", "article",
        "joke", "joke-item", "anecdote", "content",
    ]

    joke_containers = []
    for cls in possible_classes:
        found = soup.find_all("div", class_=cls)
        if found:
            joke_containers.extend(found)
        found = soup.find_all("article", class_=cls)
        if found:
            joke_containers.extend(found)

    if not joke_containers:
        joke_containers = soup.find_all("article")
        if not joke_containers:
            joke_containers = soup.find_all("div")

    log_info(f"Найдено контейнеров: {len(joke_containers)}")

    for div in joke_containers:
        joke_text = parse_joke_from_div(div)
        if joke_text and joke_text not in jokes:
            jokes.append(joke_text)

    # Альтернативный метод: ищем параграфы
    if len(jokes) < 3:
        log_info("Попытка альтернативного парсинга...")
        paragraphs = soup.find_all("p")
        current_joke = []
        
        for p in paragraphs:
            text = p.get_text(strip=True)
            if len(text) > 30 and not text.startswith("+") and not text.startswith("-"):
                current_joke.append(text)
            elif len(current_joke) > 0:
                joke_text = " ".join(current_joke)
                if len(joke_text) > 50:
                    if joke_text not in jokes:
                        jokes.append(joke_text)
                current_joke = []
        
        if current_joke:
            joke_text = " ".join(current_joke)
            if len(joke_text) > 50 and joke_text not in jokes:
                jokes.append(joke_text)

    log_info(f"Всего найдено анекдотов: {len(jokes)}")
    return jokes


def get_jokes(count: int = 10) -> list[str]:
    """Получение списка анекдотов."""
    all_jokes = []
    page = 1
    max_pages = 5

    while len(all_jokes) < count and page <= max_pages:
        html = fetch_jokes_page(page)
        if not html:
            break

        jokes = parse_jokes_from_html(html)
        all_jokes.extend(jokes)

        log_info(f"Страница {page}: найдено {len(jokes)} анекдотов (всего: {len(all_jokes)})")
        page += 1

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
