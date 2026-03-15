"""Модуль для сборки видео через MoviePy."""

import os
import textwrap
from pathlib import Path

import numpy as np

try:
    # MoviePy 2.x
    from moviepy import (
        VideoFileClip,
        TextClip,
        CompositeVideoClip,
        ColorClip,
        ImageClip,
    )
except ImportError:
    # MoviePy 1.x
    from moviepy.editor import (
        VideoFileClip,
        TextClip,
        CompositeVideoClip,
        ColorClip,
        ImageClip,
    )

import config


# =============================================================================
# НАСТРОЙКИ ВЕРСТКИ (POLISH SETTINGS)
# =============================================================================

# Путь к шрифту с поддержкой кириллицы (Arial Bold)
FONT_PATH = r"C:\Windows\Fonts\arialbd.ttf"

# Размер шрифта (минимальный порог - 50px)
TEXT_FONT_SIZE = 55

# Максимальная ширина плашки (85% от ширины видео)
MAX_BOX_WIDTH_RATIO = 0.85

# Отступы внутри плашки (щедрые, для комфорта чтения)
PADDING_X = 50  # По горизонтали
PADDING_Y = 45  # По вертикали

# Скругление углов плашки (радиус в пикселях)
CORNER_RADIUS = 35

# Максимальная ширина строки в символах (для переноса)
TEXT_WRAP_WIDTH = 24


def log_info(message: str) -> None:
    """Вывод информационного сообщения."""
    print(f"[INFO] {message}")


def log_success(message: str) -> None:
    """Вывод сообщения об успехе."""
    print(f"[SUCCESS] {message}")


def log_error(message: str) -> None:
    """Вывод сообщения об ошибке."""
    print(f"[ERROR] {message}")


def wrap_text(text: str, width: int = TEXT_WRAP_WIDTH) -> str:
    """
    Принудительный перенос текста на новые строки.
    """
    wrapped = "\n".join(textwrap.wrap(text, width=width))
    return wrapped


def get_font_path() -> str | None:
    """Получение пути к шрифту."""
    if os.path.exists(FONT_PATH):
        return FONT_PATH
    backup = r"C:\Windows\Fonts\arial.ttf"
    if os.path.exists(backup):
        return backup
    return None


def create_rounded_mask(width: int, height: int, radius: int = CORNER_RADIUS) -> np.ndarray:
    """
    Создание маски со скругленными углами (градиент для сглаживания).
    
    Returns:
        Массив маски (0-255), где 255 = видно, 0 = не видно.
    """
    # Создаем сетку координат
    y, x = np.ogrid[:height, :width]
    
    # Центры угловых кругов
    corners = [
        (radius, radius),  # верхний левый
        (width - radius - 1, radius),  # верхний правый
        (radius, height - radius - 1),  # нижний левый
        (width - radius - 1, height - radius - 1),  # нижний правый
    ]
    
    # Начинаем с полностью видимой маски
    mask = np.ones((height, width), dtype=np.uint8) * 255
    
    # Обрезаем углы (рисуем круги)
    for cx, cy in corners:
        # Расстояние от каждой точки до центра угла
        dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        # За пределами радиуса - скрываем
        mask = np.where((dist > radius) & 
                       (x < cx if cx < width // 2 else x > cx) &
                       (y < cy if cy < height // 2 else y > cy),
                       0, mask)
    
    return mask


def create_rounded_white_box(width: int, height: int, duration: float) -> ImageClip:
    """
    Создание белой плашки со скругленными углами.
    Современный виджет-стиль.
    """
    # Создаем маску
    mask_array = create_rounded_mask(width, height, CORNER_RADIUS)
    
    # Создаем белое изображение
    img = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Создаем клип
    clip = ImageClip(img, duration=duration).with_fps(config.FPS)
    
    # Применяем маску (нормализуем 0-255 -> 0-1 для альфа-канала)
    mask_clip = ImageClip(mask_array, is_mask=True, duration=duration)
    clip = clip.with_mask(mask_clip)
    
    return clip


def create_text_with_background(text: str, duration: float, video_width: int = 1080) -> CompositeVideoClip:
    """
    Создание текста с белой плашкой-островом.
    
    Плашка:
    - Максимум 85% ширины видео
    - Адаптивная высота
    - Скругленные углы (35px)
    - Щедрые отступы
    
    Текст:
    - Черный, жирный
    - Шрифт 55px (минимум 50)
    - Строго по центру
    """
    font = get_font_path()
    
    # Максимальная ширина плашки (85% от видео)
    max_box_width = int(video_width * MAX_BOX_WIDTH_RATIO)
    
    # Шаг 1: Разбиваем текст на строки
    wrapped_text = wrap_text(text, width=TEXT_WRAP_WIDTH)
    
    # Шаг 2: Создаем временный текст для измерения размера
    text_clip_temp = TextClip(
        text=wrapped_text,
        font=font,
        font_size=TEXT_FONT_SIZE,
        color="black",
    )
    
    text_width = text_clip_temp.w
    text_height = text_clip_temp.h
    text_clip_temp.close()
    
    # Шаг 3: Вычисляем размер плашки
    # Плашка не шире max_box_width
    bg_width = min(text_width + PADDING_X * 2, max_box_width)
    bg_height = text_height + PADDING_Y * 2
    
    # Шаг 4: Создаем белую плашку со скругленными углами
    bg_clip = create_rounded_white_box(bg_width, bg_height, duration)
    
    # Шаг 5: Создаем текст
    text_clip = TextClip(
        text=wrapped_text,
        font=font,
        font_size=TEXT_FONT_SIZE,
        color="black",
        duration=duration,
    ).with_position("center")
    
    # Шаг 6: Композит
    combined = CompositeVideoClip([bg_clip, text_clip])
    
    return combined


def resize_video_to_fit(
    video_clip: VideoFileClip,
    target_width: int,
    target_height: int,
) -> VideoFileClip:
    """
    Изменение размера видео для заполнения целевого формата с crop.
    Формат: 1080x1920 (вертикальный 9:16).
    """
    video_ratio = video_clip.w / video_clip.h
    target_ratio = target_width / target_height

    if video_ratio > target_ratio:
        new_height = target_height
        new_width = int(new_height * video_ratio)
        resized = video_clip.resized(height=new_height)
    else:
        new_width = target_width
        new_height = int(new_width / video_ratio)
        resized = video_clip.resized(width=new_width)

    final = resized.cropped(
        width=target_width,
        height=target_height,
        x_center=resized.w / 2,
        y_center=resized.h / 2,
    )

    return final


def loop_video_clip(video_clip: VideoFileClip, duration: float) -> VideoFileClip:
    """
    Зацикливание видео до нужной длительности.
    MoviePy 2.x совместимость.
    """
    from moviepy import concatenate_videoclips
    
    if video_clip.duration >= duration:
        return video_clip
    
    # Сколько раз нужно повторить
    loops_needed = int(duration / video_clip.duration) + 1
    
    # Создаем список клипов для конкатенации
    clips = [video_clip] * loops_needed
    
    # Конкатенируем
    looped = concatenate_videoclips(clips)
    
    # Обрезаем до нужной длительности
    return looped.subclipped(0, duration)


def calculate_duration_for_text(text: str, base_duration: float = 5.0) -> float:
    """
    Расчет длительности видео на основе длины текста.
    Средняя скорость чтения: ~15 символов в секунду.
    """
    chars_per_second = 15
    min_duration = base_duration
    max_duration = 15.0  # Максимум 15 секунд
    
    # Расчет по количеству символов
    calculated_duration = len(text) / chars_per_second
    
    # Добавляем время на паузы между предложениями
    sentences = text.count('.') + text.count('!') + text.count('?')
    calculated_duration += sentences * 0.5
    
    # Возвращаем в допустимых пределах
    return max(min_duration, min(calculated_duration, max_duration))


def create_video(
    video_path: str,
    text: str,
    output_path: str,
    duration: float = None,
) -> str | None:
    """
    Создание финального видео с текстом на белой плашке.
    Без звука. Длительность адаптируется под длину текста.
    """
    if duration is None:
        # Автоматический расчет длительности
        duration = calculate_duration_for_text(text, base_duration=config.VIDEO_DURATION)
        duration = round(duration, 1)

    try:
        log_info(f"Загрузка видео: {video_path}")
        video = VideoFileClip(video_path)

        log_info(f"Исходная длительность видео: {video.duration:.2f} сек")
        log_info(f"Расчетная длительность (по тексту): {duration} сек")

        # Изменяем размер видео под формат Shorts (9:16)
        video = resize_video_to_fit(video, config.VIDEO_WIDTH, config.VIDEO_HEIGHT)

        # Обрезаем или зацикливаем видео под нужную длительность
        if video.duration < duration:
            video = loop_video_clip(video, duration)
        else:
            video = video.subclipped(0, duration)

        video = video.without_audio()

        # Создаем текст с белой плашкой
        log_info(f"Добавление текста ({len(text)} симв.)...")
        text_element = create_text_with_background(
            text, 
            duration, 
            video_width=config.VIDEO_WIDTH
        )

        # Позиционируем строго в центре
        text_element = text_element.with_position(("center", "center"))

        # Композит видео + текст
        final = CompositeVideoClip([video, text_element])

        # Создаем директорию если не существует
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        log_info(f"Рендеринг видео: {output_path} (GPU: h264_nvenc)")
        final.write_videofile(
            output_path,
            fps=config.FPS,
            codec="h264_nvenc",
            audio_codec="aac",
            temp_audiofile="temp-audio.m4a",
            remove_temp=True,
            preset="fast",
            logger=None,
        )

        # Закрываем клипы
        video.close()
        final.close()

        log_success(f"Видео сохранено: {output_path}")
        return output_path

    except Exception as e:
        log_error(f"Ошибка создания видео: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    print("Модуль video_maker готов к работе")
    print(f"Настройки: FONT_SIZE={TEXT_FONT_SIZE}, PADDING=({PADDING_X},{PADDING_Y}), CORNER_RADIUS={CORNER_RADIUS}")
