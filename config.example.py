"""Конфигурация проекта ShortsMachine (шаблон)."""

# === НАСТРОЙКИ ===

# API ключ Pexels (получить: https://www.pexels.com/api/)
PEXELS_API_KEY = "ВАШ_API_KEY"

# Прокси (опционально)
# Формат: http://user:pass@host:port
PROXY = ""
PROXIES = {
    "http": PROXY,
    "https": PROXY,
}

# === ПАРАМЕТРЫ ВИДЕО ===
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30
VIDEO_DURATION = 5  # Базовая длительность (авто-расширение по тексту)

# === ПАПКИ ===
DATA_FOLDER = "data"
READY_FOLDER = "data/ready"
VIDEOS_FOLDER = "videos"
HISTORY_FILE = "history.txt"

# === ПОИСК ВИДЕО НА PEXELS ===
# Только вертикальные темы
PEXELS_QUERIES = ["nature", "flowers", "road", "fruits"]
PEXELS_ORIENTATION = "portrait"
PEXELS_PER_PAGE = 15

# === НАСТРОЙКИ ТЕКСТА ===
TEXT_FONT_SIZE = 80
TEXT_COLOR = "black"
TEXT_PADDING_X = 40
TEXT_PADDING_Y = 20
TEXT_MARGIN_BOTTOM = 100
