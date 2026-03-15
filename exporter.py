"""Модуль для экспорта данных криптовалют в Excel."""

from datetime import datetime
from pathlib import Path

import pandas as pd


def save_to_excel(data: list[dict], output_dir: str = "data") -> str:
    """
    Сохраняет данные о криптовалютах в Excel-файл.

    Args:
        data: Список словарей с данными о криптовалютах.
        output_dir: Директория для сохранения файла.

    Returns:
        Путь к сохраненному файлу.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"crypto_report_{date_str}.xlsx"
    filepath = output_path / filename

    df = pd.DataFrame(data)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Crypto Report")

        worksheet = writer.sheets["Crypto Report"]

        for idx, col in enumerate(df.columns):
            column_len = max(
                df[col].astype(str).map(len).max(),
                len(col)
            ) + 2
            worksheet.column_dimensions[chr(65 + idx)].width = column_len

    return str(filepath)
