from pathlib import Path
import json
import pandas as pd

SOURCE = Path(__file__).resolve().parents[1] / 'data' / 'MODEL_PREDICTIONS_target.parquet'

def first_rule(value):
    if not isinstance(value, str) or not value.strip(): return 'Не указано'
    try:
        parsed = json.loads(value)
        return str(parsed[0]) if isinstance(parsed, list) and parsed else (str(parsed) if not isinstance(parsed, list) else 'Не указано')
    except (ValueError, TypeError): return value

def load(path=SOURCE):
    cols = ['incident_id','timestamp','y','y_pred','y_pred_proba','latency_s','Критичность','Пиктограмма IRP','Вендор из сием','Правило корреляции SIEM']
    raw = pd.read_parquet(path, columns=cols)
    df = raw.loc[raw.y.isin([0,1])].copy()
    df['score'] = pd.to_numeric(df.y_pred_proba, errors='coerce')
    df['date'] = pd.to_datetime(df.timestamp, utc=True, errors='coerce').dt.tz_convert('Europe/Moscow').dt.tz_localize(None).dt.normalize()
    df = df.loc[df.score.between(0,1) & df.date.notna()].copy()
    df['severity'] = df['Критичность'].fillna('Не указано').astype(str)
    df['category'] = df['Пиктограмма IRP'].fillna('Не указано').astype(str)
    df['vendor'] = df['Вендор из сием'].fillna('Не указано').astype(str)
    df['rule'] = df['Правило корреляции SIEM'].map(first_rule)
    return df, {'total':len(raw),'unlabeled':int(raw.y.isna().sum()),'excluded':int((raw.y.notna() & ~raw.y.isin([0,1])).sum()),'invalid':int(raw.y.isin([0,1]).sum()-len(df))}
