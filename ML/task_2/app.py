from pathlib import Path
import pandas as pd
from taipy.gui import Gui
from data import load
from metrics import summary, ratio
from charts import segment_chart, time_chart, calibration_chart

DF, info = load()
threshold = .18
period = 'Весь период'
period_options = ['Весь период'] + sorted(DF.date.dt.strftime('%d.%m.%Y').unique(), key=lambda s: pd.to_datetime(s, format='%d.%m.%Y'))
window = 0
plot_height = '29vh'

def pct(v): return '—' if pd.isna(v) else f'{v:.1%}'.replace('.', ',')
def num(v): return f'{v:,}'.replace(',', ' ')
def calculate(window, period, threshold):
    d = DF
    if window:
        d = d[d.date >= DF.date.max() - pd.Timedelta(days=window-1)]
    if period != 'Весь период':
        d = d[d.date == pd.to_datetime(period, format='%d.%m.%Y')]
    m = summary(d, threshold)
    r = {k:num(m[k]) for k in ('tp','fn','fp','tn')}
    for k in ('tp','fp','tn'):
        if m[k] >= 1000: r[k] = f'{m[k]/1000:.2f}k'.replace('.', ',')
    r.update({k:pct(m[k]) for k in ('miss','recall','load','accuracy','precision')})
    r['fp_rate'] = pct(ratio(m['fp'], m['fp']+m['tn']))
    r['tn_rate'] = pct(ratio(m['tn'], m['fp']+m['tn']))
    r['latency'] = '—' if pd.isna(m['latency']) else f"{m['latency']:.2f}".replace('.', ',')
    r['threshold_label'] = f'Порог τ = {threshold:.2f} · оценка ≥ τ → к аналитику'.replace('.', ',')
    r['segment_fig'] = segment_chart(d, threshold, 'rule')
    r['time_fig'] = time_chart(d, threshold, False)
    r['calibration_fig'] = calibration_chart(d)
    return r

globals().update(calculate(window, period, threshold))
def refresh(state):
    for k,v in calculate(state.window, state.period, state.threshold).items(): setattr(state,k,v)
def on_change(state,var_name,var_value):
    if var_name in ('period','threshold'): refresh(state)
def days30(state):
    state.window=30; state.period='Весь период'; refresh(state)
def days7(state):
    state.window=7; state.period='Весь период'; refresh(state)
def reset(state):
    state.window=0; state.period='Весь период'; state.threshold=.18; refresh(state)

page = '''
<|part|class_name=dashboard|
<|layout|columns=1 1|gap=8px|class_name=top-row|
<|layout|columns=2 1|gap=8px|class_name=filters|
<|part|class_name=controls|
<|part|class_name=period-actions|
<|part|class_name=period-slot|
<|30 дней|button|on_action=days30|class_name=period-button|>
|>
<|part|class_name=period-slot|
<|7 дней|button|on_action=days7|class_name=period-button|>
|>
|>
<|part|class_name=period-reset|
<|Сбросить|button|on_action=reset|class_name=period-button reset-button|>
|>
<|part|class_name=threshold-panel|
<|{threshold_label}|text|class_name=threshold-label|>
<|{threshold}|slider|min=0|max=1|step=0.01|class_name=threshold-slider|>
|>
|>
<|part|class_name=date-panel|
Фильтр периода
<|{period}|selector|lov={period_options}|dropdown|>
|>
|>
<|layout|columns=1 1|gap=8px|class_name=kpi-grid|
<|part|class_name=kpi|
<|Пропущено реальных инцидентов|text|class_name=tile-label|>
<|part|class_name=value-line|
<|{fn}|text|class_name=kpi-value|> 
<|part|class_name=rate-stack|
<|{miss}|text|class_name=miss-rate|>
<|от всех|text|class_name=rate-caption|>
|>
|>
|>
<|part|class_name=kpi|
<|Найдено инцидентов|text|class_name=tile-label|>
<|{recall}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi|
<|Ушло аналитикам|text|class_name=tile-label|>
<|{load}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi|
<|Совпало с аналитиком|text|class_name=tile-label|>
<|{accuracy}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi small-kpi|
<|Тревог по делу|text|class_name=tile-label|>
<|{precision}|text|class_name=small-value|>
|>
<|part|class_name=kpi small-kpi|
<|Ответ модели, медиана (с)|text|class_name=tile-label|>
<|{latency}|text|class_name=small-value|>
|>
|>
|>
<|layout|columns=1 1|gap=8px|class_name=middle-row|
<|part|class_name=section|
<|part|class_name=question|
<|1. Как часто модель согласна с аналитиком? Строки — вердикт аналитика, столбцы — решение модели.|text|>
|>
<|layout|columns=1 1|gap=8px|class_name=matrix|
<|part|class_name=matrix-cell|
<|True Positive|text|class_name=tile-label|>
<|part|class_name=value-line|
<|{tp}|text|class_name=matrix-value|> 
<|part|class_name=rate-stack|
<|{recall}|text|class_name=matrix-rate|>
<|от инцидентов|text|class_name=rate-caption|>
|>
|>
|>
<|part|class_name=matrix-cell|
<|False Negative|text|class_name=tile-label|>
<|part|class_name=value-line|
<|{fn}|text|class_name=matrix-value|> 
<|part|class_name=rate-stack|
<|{miss}|text|class_name=matrix-rate|>
<|от инцидентов|text|class_name=rate-caption|>
|>
|>
|>
<|part|class_name=matrix-cell|
<|False Positive|text|class_name=tile-label|>
<|part|class_name=value-line|
<|{fp}|text|class_name=matrix-value|> 
<|part|class_name=rate-stack|
<|{fp_rate}|text|class_name=matrix-rate|>
<|от ложных|text|class_name=rate-caption|>
|>
|>
|>
<|part|class_name=matrix-cell|
<|True Negative|text|class_name=tile-label|>
<|part|class_name=value-line|
<|{tn}|text|class_name=matrix-value|> 
<|part|class_name=rate-stack|
<|{tn_rate}|text|class_name=matrix-rate|>
<|от ложных|text|class_name=rate-caption|>
|>
|>
|>
|>
|>
<|part|class_name=section|
<|part|class_name=question|
<|2. Стабильна ли модель? Пропуски по дням недели|text|>
|>
<|part|class_name=plot-panel|
<|chart|figure={time_fig}|height={plot_height}|>
|>
|>
|>
<|layout|columns=1 1|gap=8px|class_name=bottom-row|
<|part|class_name=section|
<|part|class_name=question|
<|3. Какие правила дают больше пропусков?|text|>
|>
<|part|class_name=plot-panel|
<|chart|figure={segment_fig}|height={plot_height}|>
|>
|>
<|part|class_name=section|
<|part|class_name=question|
<|4. Можно ли верить вероятности модели?|text|>
|>
<|part|class_name=plot-panel|
<|chart|figure={calibration_fig}|height={plot_height}|>
|>
|>
|>
|>
'''
if __name__ == '__main__':
    from flask import Flask
    server = Flask(__name__)
    css = Path(__file__).resolve().with_name('app.css').read_text(encoding='utf-8')
    @server.after_request
    def inject_styles(response):
        if response.mimetype == 'text/html' and not response.direct_passthrough:
            html = response.get_data(as_text=True)
            if '</head>' in html:
                response.set_data(html.replace('</head>', '<style id="soc-qlik-css">' + css + '</style></head>', 1))
        return response
    Gui(page=page, flask=server).run(title='SOC — инференс модели', port=5013, dark_mode=False, use_reloader=False)
