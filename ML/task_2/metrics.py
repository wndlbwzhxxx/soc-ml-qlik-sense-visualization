import numpy as np
import pandas as pd

def ratio(a,b): return a/b if b else float('nan')

def classify(df,t):
    return df.assign(pred=df.score.ge(t), missed=df.y.eq(1)&df.score.lt(t), found=df.y.eq(1)&df.score.ge(t))

def summary(df,t):
    d=classify(df,t)
    tp=int(d.found.sum()); fn=int(d.missed.sum()); fp=int((d.y.eq(0)&d.pred).sum()); tn=int((d.y.eq(0)&~d.pred).sum())
    return dict(tp=tp,fn=fn,fp=fp,tn=tn,n=len(d),miss=ratio(fn,tp+fn),recall=ratio(tp,tp+fn),load=ratio(tp+fp,len(d)),accuracy=ratio(tp+tn,len(d)),precision=ratio(tp,tp+fp),latency=pd.to_numeric(d.latency_s,errors='coerce').median())

def curve(df):
    return pd.DataFrame([{'threshold':t, **{k:v for k,v in summary(df,t).items() if k in ('miss','load')}} for t in np.linspace(0,1,101)])

def segments(df,t,col):
    d=classify(df,t); g=d.groupby(col).agg(incidents=('y','sum'),missed=('missed','sum')).reset_index(); g=g[g.incidents>0].copy(); g['rate']=g.missed/g.incidents
    return g.sort_values(['missed','incidents'],ascending=False).head(10)

def timeline(df,t,weekly):
    d=classify(df,t); d['period']=d.date.dt.to_period('W-SUN').dt.start_time if weekly else d.date.dt.dayofweek
    g=d.groupby('period').agg(found=('found','sum'),missed=('missed','sum')).reset_index(); g['rate']=g.missed/(g.found+g.missed).replace(0,np.nan)
    if not weekly: g['period']=g.period.map(dict(enumerate(['Пн','Вт','Ср','Чт','Пт','Сб','Вс'])))
    return g

def calibration(df):
    d=df.assign(bucket=pd.cut(df.score,[0,.1,.2,.3,.5,.7,1],include_lowest=True,labels=['0–10%','10–20%','20–30%','30–50%','50–70%','70–100%']))
    return d.groupby('bucket',observed=True).agg(actual=('y','mean'),predicted=('score','mean'),cards=('y','size')).reset_index()
