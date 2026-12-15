from pathlib import Path
import pandas as pd
from taipy.gui import Gui
from data import load
from metrics import summary,masks,registry
from charts import make
DF,SNAPSHOT=load()
start=pd.Timestamp('2025-08-05').to_pydatetime(); end=pd.Timestamp('2025-09-03').to_pydatetime()
severity=category=analyst='Все'; focus='all'; detail='Все'; tab='Очередь'; queue_visible=True; load_visible=False
severity_options=['Все']+sorted(DF.severity.unique()); category_options=['Все']+sorted(DF.category.unique()); analyst_options=['Все']+sorted(DF.analyst.unique())
labels={'active':'Активные инциденты','critical':'Критические','high':'Высокий приоритет','old':'Старше 3 суток','sla':'Нарушения SLA','rate':'Доля нарушений SLA','noise':'Вероятный шум','unlabelled':'Без вердикта'}
def calculate(start,end,severity,category,analyst,focus,detail):
    d=DF
    if start: d=d[d.day>=pd.Timestamp(start).normalize()]
    if end: d=d[d.day<=pd.Timestamp(end).normalize()]
    for k,v in [('severity',severity),('category',category),('analyst',analyst)]:
        if v!='Все': d=d[d[k]==v]
    m=summary(d); result={f'k_{k}':f'{v:.1%}'.replace('.',',') if k=='rate' else str(v) for k,v in m.items()}
    if focus!='all': d=d[masks(d)[focus]]
    if detail!='Все':
        kind,value=detail.split(': ',1)
        if kind=='Цель': d=d[d.targets.map(lambda a:value in a)]
        elif kind=='Возраст': d=d[d.age_group.astype(str)==value]
        elif kind=='Правило': d=d[d.rule==value]
        elif kind=='Категория': d=d[d.category==value]
    result.update(make(d,SNAPSHOT)); result['rows']=registry(d); result['selection']='Отбор: '+labels.get(focus,'Все карточки')+(' / '+detail if detail!='Все' else '')
    return result

def refresh(state):
    for k,v in calculate(state.start,state.end,state.severity,state.category,state.analyst,state.focus,state.detail).items(): setattr(state,k,v)

def on_change(state,var_name,var_value):
    if var_name=='tab': state.queue_visible=var_value=='Очередь'; state.load_visible=not state.queue_visible
    elif var_name in ('start','end','severity','category','analyst','detail'): refresh(state)

def select_kpi(state,id,payload):
    key=id.replace('kpi_',''); key='sla' if key=='rate' else key
    state.focus='all' if state.focus==key else key; refresh(state)

def reset(state):
    state.start=pd.Timestamp('2025-08-05').to_pydatetime(); state.end=pd.Timestamp('2025-09-03').to_pydatetime(); state.severity=state.category=state.analyst=state.detail='Все'; state.focus='all'; refresh(state)

def clear_selection(state): state.focus='all'; state.detail='Все'; refresh(state)

def detail_options_for(d):
    o=d[d.open]; return ['Все']+['Возраст: '+x for x in ['<1 ч','1–4 ч','4–24 ч','1–3 сут','3+ сут']]+['Цель: '+x for x in sorted(set(t for a in o.targets for t in a))]+['Правило: '+x for x in sorted(o.rule.unique())]+['Категория: '+x for x in sorted(o.category.unique())]
detail_options=detail_options_for(DF)
globals().update(calculate(start,end,severity,category,analyst,focus,detail))
print('Контрольные KPI:',summary(DF[(DF.day>=pd.Timestamp(start))&(DF.day<=pd.Timestamp(end))]))
def cell_style(state, value, index, row, column):
    if column == 'SLA' and value == 'Просрочен': return 'red-cell'
    if column == 'Критичность' and value == 'Критическая': return 'red-cell'
    return ''

page='''
<|part|class_name=soc1|
<|part|class_name=heading|
<|Оперативный мониторинг SOC|text|class_name=heading-title|>
<|{selection}|text|class_name=selection|>
|>
<|layout|columns=1 1 1.2 1.5 1.5 1|gap=6px|class_name=filters|
<|part|class_name=filter|
<|Начало периода|text|>
<|{start}|date|format=dd.MM.yyyy|>
|>
<|part|class_name=filter|
<|Конец периода|text|>
<|{end}|date|format=dd.MM.yyyy|>
|>
<|part|class_name=filter|
<|Критичность|text|>
<|{severity}|selector|lov={severity_options}|dropdown|>
|>
<|part|class_name=filter|
<|Тип инцидента|text|>
<|{category}|selector|lov={category_options}|dropdown|>
|>
<|part|class_name=filter|
<|Ответственный|text|>
<|{analyst}|selector|lov={analyst_options}|dropdown|>
|>
<|Сбросить|button|on_action=reset|>
|>
<|layout|columns=1 1 1 1 1 1 1 1|gap=6px|class_name=kpis|
'''
for key,label in labels.items():
    page+=f'<|part|class_name=kpi {"alert" if key in ("critical","sla","rate") else "normal"}|\n<|{label}|text|class_name=kpi-label|>\n<|button|label={{k_{key}}}|id=kpi_{key}|on_action=select_kpi|class_name=kpi-number|>\n|>\n'
page+='''
|>
<|layout|columns=1 1.5 0.6|gap=6px|class_name=nav|
<|part|class_name=nav-cell|
<|{tab}|toggle|lov=Очередь;Активность и нагрузка|>
|>
<|part|class_name=nav-cell|
<|{detail}|selector|lov={detail_options}|dropdown|label=Детальный отбор|>
|>
<|part|class_name=nav-cell|
<|Снять отбор|button|on_action=clear_selection|>
|>
|>
<|part|render={queue_visible}|class_name=queue|
<|part|class_name=panel|
<|chart|figure={trend}|height=210px|>
|>
<|layout|columns=1 1 1|gap=6px|class_name=three|
<|part|class_name=panel|
<|chart|figure={targets}|height=300px|>
|>
<|part|class_name=panel|
<|chart|figure={age}|height=300px|>
|>
<|part|class_name=panel|
<|chart|figure={category_fig}|height=300px|>
|>
|>
<|part|class_name=panel registry|
<|Реестр приоритетных инцидентов|text|class_name=registry-title|>
<|{rows}|table|page_size=10|height=240px|style={cell_style}|>
|>
|>
<|part|render={load_visible}|class_name=load|
<|layout|columns=1 1|gap=6px|class_name=three|
<|part|class_name=panel|
<|chart|figure={activity}|height=340px|>
|>
<|part|class_name=panel|
<|chart|figure={noise_fig}|height=340px|>
|>
|>
<|part|class_name=panel|
<|chart|figure={hourly}|height=280px|>
|>
|>
|>
'''
if __name__=='__main__':
    from flask import Flask
    server=Flask(__name__); css=Path(__file__).with_name('app.css').read_text(encoding='utf-8')
    @server.after_request
    def inject_styles(response):
        if response.mimetype=='text/html' and not response.direct_passthrough:
            html=response.get_data(as_text=True)
            if '</head>' in html: response.set_data(html.replace('</head>','<style id="soc1-css">'+css+'</style></head>',1))
        return response
    Gui(page=page,flask=server).run(title='SOC — оперативный мониторинг',port=5011,dark_mode=False,use_reloader=False)
