import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"

def load_cards(sample: bool = False) -> pd.DataFrame:
    """
    Загружает карточки SOC.
    
    sample=True  → берёт маленькую выборку (быстро для разработки)
    sample=False → берёт полный датасет
    """
    if sample:
        path = DATA_DIR / "iavd_1000_incidents_raw_target.parquet"
        if not path.exists():
            path = DATA_DIR / "iavd_incidents_raw_target.parquet"
    else:
        path = DATA_DIR / "iavd_incidents_raw_target.parquet"
        if not path.exists():
            path = DATA_DIR / "iavd_1000_incidents_raw_target.parquet"

    if not path.exists():
        raise FileNotFoundError(f"Не найден файл данных в папке {DATA_DIR}")

    df = pd.read_parquet(path)

    # --- Предобработка ---

    # Приводим даты
    date_cols = [c for c in df.columns if "Дата" in str(c) or c in ["Создан", "Изменён"]]
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Чистый вердикт
    if "Вердикт" in df.columns:
        df["verdict_clean"] = df["Вердикт"].fillna("Не указан")
    else:
        df["verdict_clean"] = "Не указан"

    # Время разбора в часах
    if "Дата закрытия (факт)" in df.columns and "Создан" in df.columns:
        df["time_to_close_hours"] = (
            (df["Дата закрытия (факт)"] - df["Создан"]).dt.total_seconds() / 3600
        )
        # Убираем мусорные значения
        df.loc[df["time_to_close_hours"] < 0, "time_to_close_hours"] = pd.NA
        df.loc[df["time_to_close_hours"] > 24 * 60, "time_to_close_hours"] = pd.NA  # > 60 дней

    # Час создания (для суточной нагрузки)
    if "Создан" in df.columns:
        df["hour_created"] = df["Создан"].dt.hour
        df["month_created"] = df["Создан"].dt.to_period("M").astype(str)

    return df