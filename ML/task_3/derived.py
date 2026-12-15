"""Reconstruct analyst-level features using the instructor's course_ml/data.py rules."""
import json, math, re
from pathlib import Path
import pandas as pd
from collections import Counter
from functools import lru_cache

@lru_cache(maxsize=1)
def maps():
    return json.loads(Path(__file__).with_name('data').joinpath('freq_maps.json').read_text(encoding='utf-8'))

def missing(v):
    return v is None or (isinstance(v,float) and math.isnan(v)) or v is pd.NA

def items(v):
    if missing(v): return []
    if isinstance(v,(list,tuple)): return list(map(str,v))
    t=str(v).strip()
    if t.startswith('['):
        try:
            a=json.loads(t); return list(map(str,a)) if isinstance(a,list) else [str(a)]
        except ValueError: pass
    return [t] if t else []

def derived(field, ctx):
    if not ctx: return 'Нет исходных данных'
    def txt(k): return ' ; '.join(items(ctx.get(k)))
    def dt(k): return pd.to_datetime(ctx.get(k),utc=True,errors='coerce')
    if field.startswith('len_'): return len(items(ctx.get(field[4:])))
    if field.startswith('freq_'):
        k={'freq_Наименование':'Наименование','freq_Вендор':'Вендор из сием'}[field]
        return maps()[k].get(txt(k) or 'None',0.0)
    if field in ('event_duration_s','create_lag_s','event_age_days'):
        c,f,l=map(dt,('Создан','Время первого события','Время последнего события'))
        if pd.notna(f) and f < pd.Timestamp('2024-04-12',tz='UTC'): f=l=pd.NaT
        a,b={'event_duration_s':(l,f),'create_lag_s':(c,l),'event_age_days':(c,f)}[field]
        return (a-b).total_seconds()/(86400 if field=='event_age_days' else 1) if pd.notna(a) and pd.notna(b) else None
    if field=='n_rules': return len(items(ctx.get('Правило корреляции SIEM')))
    if field in ('is_business_hours','is_night'):
        c=dt('Создан'); return int(8<=c.hour<20 and c.dayofweek<5) if field=='is_business_hours' else int(c.hour<6)
    a=txt('Алерт'); c=txt('CMDLINE'); p=txt('ProcessPath'); h=txt('Hostname Цели')
    if field=='cmd_entropy': return -sum(n/len(c)*math.log2(n/len(c)) for n in Counter(c).values()) if c else 0
    vals={'alert_chars':len(a),'alert_words':len(a.split()),'cmd_chars':len(c),'cmd_words':len(c.split()),'cmd_flags':sum(t.startswith(('-','/')) for t in c.split()),'cmd_has_url':int(bool(re.search(r'https?://',c,re.I))),'cmd_has_b64':int(bool(re.search(r'base64|-enc\b|-encodedcommand',c,re.I))),'cmd_has_pipe':int(bool(re.search(r'\||&&|;',c))),'path_depth':p.count('\\'),'path_in_temp':int(bool(re.search(r'\\temp\\|\\tmp\\|\\appdata\\',p,re.I))),'host_depth':h.count('\\'),'host_is_server':int(bool(re.search(r'srv|^dc-|^dc\d',h,re.I))),'has_suser':int(not missing(ctx.get('suser'))),'has_duser':int(not missing(ctx.get('duser'))),'has_malicious':int(bool(items(ctx.get('Список вредоносных команд'))))}
    if field in vals: return vals[field]
    for k in ('src','dst'):
        ip=re.findall(r'\b\d{1,3}(?:\.\d{1,3}){3}\b',txt(k)); private=[bool(re.match(r'^(10\.|127\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)',i)) for i in ip]
        if field=='ip_count_'+k: return len(ip)
        if field==k+'_is_private': return sum(private)/len(ip) if ip else None
        if k=='dst' and field=='dst_external_count': return len(ip)-sum(private)
    return None
