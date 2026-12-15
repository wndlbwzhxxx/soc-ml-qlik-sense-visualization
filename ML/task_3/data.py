"""Dataset helpers for practice 3.7. No model retraining is required.

SHAP values are supplied by the instructor in log-odds and remain unrounded
until after the additivity and sigmoid checks.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import math
import re

import numpy as np
import pandas as pd
from derived import derived

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TEAM = 33
THRESHOLD = 0.0193
METADATA = {"EntityId", "y_true", "proba", "outcome", "base"}

DERIVED_EXPLICIT = {
    "event_duration_s": ("Время первого события", "Время последнего события"),
    "create_lag_s": ("Создан", "Время последнего события"),
    "event_age_days": ("Создан", "Время первого события"),
    "n_rules": ("Правило корреляции SIEM",),
    "is_business_hours": ("Создан",),
    "is_night": ("Создан",),
    "alert_chars": ("Алерт",),
    "alert_words": ("Алерт",),
    "cmd_chars": ("CMDLINE",),
    "cmd_words": ("CMDLINE",),
    "cmd_entropy": ("CMDLINE",),
    "cmd_flags": ("CMDLINE",),
    "cmd_has_url": ("CMDLINE",),
    "cmd_has_b64": ("CMDLINE",),
    "cmd_has_pipe": ("CMDLINE",),
    "path_depth": ("ProcessPath",),
    "path_in_temp": ("ProcessPath",),
    "ip_count_src": ("src",),
    "ip_count_dst": ("dst",),
    "src_is_private": ("src",),
    "dst_is_private": ("dst",),
    "dst_external_count": ("dst",),
    "host_depth": ("Hostname Цели",),
    "host_is_server": ("Hostname Цели",),
    "has_suser": ("suser",),
    "has_duser": ("duser",),
    "has_malicious": ("Список вредоносных команд",),
    "freq_Наименование": ("Наименование",),
    "freq_Вендор": ("Вендор из сием",),
}


def origins(field: str) -> tuple[str, ...]:
    if field.startswith("len_"):
        return (field[4:],)
    return DERIVED_EXPLICIT.get(field, (field,))


def kind(field: str) -> str:
    return "Расчётный" if field.startswith("len_") or field in DERIVED_EXPLICIT else "Поле карточки"


def sigmoid(z: float) -> float:
    # Stable sigmoid for very large negative/positive logits.
    return math.exp(z) / (1 + math.exp(z)) if z < 0 else 1 / (1 + math.exp(-z))


def display_value(value, maxlen=160) -> str:
    if value is None or value is pd.NA:
        return "Нет данных"
    try:
        if bool(pd.isna(value)):
            return "Нет данных"
    except (ValueError, TypeError):
        pass
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    txt = str(value).strip()
    return (txt[:maxlen - 1] + "…") if len(txt) > maxlen else (txt or "Нет данных")


@lru_cache(maxsize=1)
def load():
    cards = pd.read_csv(DATA_DIR / "cards_practice.csv", sep=";", encoding="utf-8-sig")
    shap = pd.read_csv(DATA_DIR / "shap_cards.csv", sep=";", encoding="utf-8-sig")
    fields = [x for x in shap.columns if x not in METADATA]
    cards["EntityId"] = cards["EntityId"].astype(int)
    shap["EntityId"] = shap["EntityId"].astype(int)
    team = cards.loc[cards["team"] == TEAM].sort_values("rank_in_team").copy()
    if len(team) != 8 or team.outcome.value_counts().to_dict() != {"FN": 2, "FP": 2, "TN": 2, "TP": 2}:
        raise ValueError("Набор №33: ожидалось ровно по две FN/FP/TN/TP карточки")
    if len(fields) != 73 or shap["EntityId"].duplicated().any():
        raise ValueError("Неверная структура SHAP: ожидаются 73 поля и уникальные EntityId")
    if not set(team.EntityId).issubset(set(shap.EntityId)):
        raise ValueError("Не все карточки команды №33 есть в SHAP")
    if not np.all(np.isfinite(shap[fields].to_numpy(dtype=float))):
        raise ValueError("Некорректные значения SHAP")
    full_global = shap[fields].abs().mean().sort_values(ascending=False)
    team_global = shap.loc[shap.EntityId.isin(team.EntityId), fields].abs().mean().sort_values(ascending=False)
    return cards, shap.set_index("EntityId", drop=False), fields, team, team_global, full_global


@lru_cache(maxsize=1)
def raw_cards():
    """Optional extra data. Only pyarrow is needed; no LightGBM loading."""
    path = DATA_DIR / "cards_raw.parquet"
    if not path.exists():
        return None
    try:
        df = pd.read_parquet(path, engine="pyarrow")
        if "EntityId" in df.columns:
            df["EntityId"] = pd.to_numeric(df["EntityId"], errors="coerce")
            return df.set_index("EntityId", drop=False)
    except (ImportError, OSError, ValueError) as err:
        print(f"[task_3] Исходные поля недоступны: {err}")
    return None


def card_context(entity_id: int) -> dict:
    raw = raw_cards()
    if raw is None or entity_id not in raw.index:
        return {}
    row = raw.loc[entity_id]
    if isinstance(row, pd.DataFrame):
        row = row.iloc[0]
    return row.to_dict()


def card_explanation(entity_id: int) -> dict:
    cards, shap, fields, team, _, _ = load()
    if entity_id not in set(team.EntityId):
        raise ValueError("В интерфейсе допустимы только 8 карточек команды №33")
    row = shap.loc[entity_id]
    card = team.loc[team.EntityId == entity_id].iloc[0]
    contrib = row[fields].astype(float)
    base = float(row["base"])
    raw = base + float(contrib.sum())
    p_recomputed = sigmoid(raw)
    p_csv = float(card["proba"])
    # CSV probability is rounded to six decimal places by the course pack.
    if abs(p_recomputed - p_csv) > 1e-6:
        raise ValueError(f"Ошибка аддитивности/вероятности карточки {entity_id}")
    pred = "Инцидент" if p_csv >= THRESHOLD else "Отсеять"
    result = str(card.outcome)
    expected = "FN" if int(card.y_true) else "TN"
    if p_csv >= THRESHOLD:
        expected = "TP" if int(card.y_true) else "FP"
    if result != expected:
        raise ValueError(f"Исход {entity_id} не согласуется с порогом 0.0193")
    top = contrib.loc[contrib.abs().sort_values(ascending=False).index[:10]]
    raw_ctx = card_context(entity_id)
    table_rows = []
    for field, score in top.items():
        src = origins(field)
        if kind(field) == "Расчётный":
            v = derived(field, raw_ctx)
            val = "Нет данных до импутации" if v is None else (f"{v:.6g}" if isinstance(v, float) else str(v))
        elif field in raw_ctx:
            val = display_value(raw_ctx[field])
        else:
            val = "На основании: " + ", ".join(display_value(raw_ctx.get(key), 70) for key in src)
            if not raw_ctx:
                val = "Исходные поля: " + ", ".join(src)
        table_rows.append({
            "Признак": field,
            "SHAP": f"{score:+.3f}",
            "Тип": kind(field),
            "Значение / происхождение": val,
            "Источник": ", ".join(src),
        })
    source_display = []
    key_fields = ["Наименование", "Алерт", "Пиктограмма IRP", "Критичность", "Вендор из сием",
                  "Hostname атакующего", "Hostname Цели", "src", "dst", "Команда", "CMDLINE", "Создан"]
    # Show the whole raw SOAR card (94 columns in the course pack), not only the 12 main fields.
    raw_names = list(dict.fromkeys(key_fields + list(raw_ctx)))
    for field in raw_names:
        source_display.append({"Поле": field, "Значение": display_value(raw_ctx.get(field), 240)})
    return {
        "id": int(entity_id), "outcome": result, "decision": pred,
        "fact": "Инцидент" if int(card.y_true) == 1 else "Легитимно / FP",
        "base": base, "raw": raw, "proba": p_csv, "recomputed": p_recomputed,
        "diff": abs(p_csv - p_recomputed), "contrib": contrib, "top": top,
        "other": float(contrib.sum() - top.sum()),
        "feature_table": pd.DataFrame(table_rows), "source_table": pd.DataFrame(source_display),
        "created": str(card.created), "raw_ctx": raw_ctx,
    }


def description(item: dict) -> str:
    scores = item["top"]
    pos = scores[scores > 0].head(2)
    neg = scores[scores < 0].head(2)
    plus = ", ".join(f"{field} ({v:+.2f})" for field, v in pos.items()) or "значимых положительных вкладов нет"
    minus = ", ".join(f"{field} ({v:+.2f})" for field, v in neg.items()) or "значимых отрицательных вкладов нет"
    if item["outcome"] == "FN":
        return (f"Пропуск: несмотря на подтверждённый инцидент, модель оценила карточку ниже порога. "
                f"Вверх оценку тянули {plus}; вниз — {minus}. "
                "Это объяснение расчёта модели, а не доказательство причины инцидента.")
    if item["outcome"] == "FP":
        return (f"Ложная тревога: аналитик отверг инцидент, хотя модель превысила порог. "
                f"Вверх оценку тянули {plus}; вниз — {minus}. "
                "Необходимо проверить качество и заполненность этих полей.")
    return f"Модель и аналитик согласны ({item['outcome']}). Наибольшие положительные вклады: {plus}; отрицательные: {minus}."
