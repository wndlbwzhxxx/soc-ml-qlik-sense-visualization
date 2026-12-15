from pathlib import Path
import json
import re
import pandas as pd

FIELDS=['EntityId','Создан','Дата закрытия (факт)','Дата взятия в работу','Критичность','Тип инцидента','Ответственный','Вердикт','Фаза реагирования','SLA просрочен (взятие в работу)','Наименование','Правило корреляции SIEM','Hostname Цели','dst','Значение Инцидента (группировка)']

def values(x):
    if x is None or str(x).lower() in ('nan','none','<na>','null',''): return []
    try: x=json.loads(x) if isinstance(x,str) else x
    except (ValueError,TypeError): pass
    if isinstance(x,dict): return [' '.join(str(x.get(k,'')) for k in ('lastName','firstName','middleName')).strip()]
    if isinstance(x,list): return [v for a in x for v in values(a)]
    return [str(x).strip()]

def first(x): return next(iter(values(x)), 'Не указано')
def dates(s): return pd.to_datetime(s,errors='coerce',utc=True,format='mixed').dt.tz_convert('Europe/Moscow').dt.tz_localize(None)

def prepare(raw):
    d=pd.DataFrame(index=raw.index)
    def col(k): return raw[k] if k in raw else pd.Series(None,index=raw.index,dtype=object)
    d['id']=col('EntityId'); d['created']=dates(col('Создан')); d=d.dropna(subset=['id','created']); d=d[~d.id.duplicated(keep='last')].copy()
    d['day']=d.created.dt.normalize(); d['hour']=d.created.dt.hour
    d['severity']=col('Критичность').map(first).str.capitalize(); d['category']=col('Тип инцидента').map(first); d['analyst']=col('Ответственный').map(first)
    d['verdict']=col('Вердикт').map(first); d['open']=dates(col('Дата закрытия (факт)')).isna(); d['unlabelled']=d.verdict.eq('Не указано')
    sla=col('SLA просрочен (взятие в работу)').astype(str).str.strip().str.lower(); d['sla']=sla.isin(['true','1','да','-1']); d['sla_known']=sla.isin(['true','false','1','0','да','нет','-1'])
    d['rule']=col('Правило корреляции SIEM').map(first); d['rule']=d.rule.where(d.rule.ne('Не указано'),col('Наименование').map(first))
    snapshot=d.created.max(); d['age']=(snapshot-d.created).dt.total_seconds()/3600; d['age_group']=pd.cut(d.age,[-1,1,4,24,72,float('inf')],labels=['<1 ч','1–4 ч','4–24 ч','1–3 сут','3+ сут'],right=False)
    d['response_min']=(dates(col('Дата взятия в работу'))-d.created).dt.total_seconds()/60
    known=d[~d.unlabelled]; rates=known.assign(fp=known.verdict.str.casefold().eq('false positive')).groupby('rule').fp.agg(['size','mean']); noisy=rates.index[(rates['size']>=300)&(rates['mean']>=.95)]; d['noise']=d.rule.isin(noisy)&d.rule.ne('Не указано')
    # Only open cards need target extraction for this dashboard.
    host=col('Hostname Цели'); dst=col('dst')
    def target_row(i):
        return list(dict.fromkeys(t.strip(' \\"').lower() for v in (values(host.at[i]) or values(dst.at[i])) for t in re.split(r'[;,\\\n]+',v) if t.strip(' \\"') and t.lower() not in ('не указано','unknown','-')))
    d['targets']=[target_row(i) if o else [] for i,o in zip(d.index,d.open)]
    return d.reset_index(drop=True),snapshot

def load():
    import pyarrow.parquet as pq
    root=Path(__file__).resolve().parents[1]; paths=[root/'data'/'iavd_incidents_raw_target.parquet',root/'iavd_incidents_raw_target.parquet',Path(__file__).with_name('iavd_incidents_raw_target.parquet')]
    path=next((p for p in paths if p.exists()),None)
    if path is None: raise FileNotFoundError('Положите iavd_incidents_raw_target.parquet в ml/data')
    schema=pq.ParquetFile(path).schema_arrow.names
    for k in ['EntityId','Создан','Дата закрытия (факт)','Критичность','Тип инцидента']:
        if k not in schema: raise ValueError(f'Нет обязательного поля: {k}')
    print('Поля:', ', '.join(k for k in FIELDS if k in schema))
    return prepare(pd.read_parquet(path,columns=[k for k in FIELDS if k in schema]))
