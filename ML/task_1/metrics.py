import pandas as pd

def masks(d):
    o=d.open; s=d.severity.str.casefold()
    return {'active':o,'critical':o&s.str.startswith('крит'),'high':o&(s.str.startswith('крит')|s.str.startswith('выс')),'old':o&(d.age>=72),'sla':o&d.sla,'noise':o&d.noise,'unlabelled':o&d.unlabelled}

def summary(d):
    m={k:int(v.sum()) for k,v in masks(d).items()}; m['rate']=m['sla']/m['active'] if m['active'] else 0; return m

def registry(d):
    o=d[d.open].copy(); o['rank']=o.severity.str.casefold().map({'критическая':0,'высокая':1,'средняя':2,'низкая':3}).fillna(4)
    o=o.sort_values(['rank','sla','age'],ascending=[True,False,False]); return pd.DataFrame({'Номер':o.id.astype(str),'Критичность':o.severity,'Категория':o.category,'Ответственный':o.analyst,'Возраст, сут':(o.age/24).round(2),'SLA':o.sla.map({True:'Просрочен',False:'—'})}).reset_index(drop=True)
