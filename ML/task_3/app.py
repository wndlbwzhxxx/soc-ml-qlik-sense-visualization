"""Practice 3.7: Team 33 TreeSHAP explanations with Taipy GUI.

Run from ml/:  .\\.venv\\Scripts\\python.exe task_3/app.py
Open: http://127.0.0.1:5014
"""
from pathlib import Path

from taipy.gui import Gui

from data import TEAM, THRESHOLD, load, card_explanation, description
from charts import top_figure, waterfall_figure, compare_figure, global_figure

CARDS, _, FIELDS, TEAM_CARDS, TEAM_GLOBAL, ALL_GLOBAL = load()
entity_labels = [
    f"{int(row.EntityId)} · {row.outcome} · {float(row.proba)*100:.4f} %"
    for row in TEAM_CARDS.itertuples()
]
entity_map = dict(zip(entity_labels, TEAM_CARDS.EntityId.astype(int)))

selected = entity_labels[0]
view = 'Разбор карточки'
view_options = ['Разбор карточки', 'Поля и сверка', 'Сравнение FN/FP', 'Общая важность']
show_explain = True
show_fields = False
show_compare = False
show_global = False

first_fn = card_explanation(int(TEAM_CARDS[TEAM_CARDS.outcome == 'FN'].iloc[0].EntityId))
first_fp = card_explanation(int(TEAM_CARDS[TEAM_CARDS.outcome == 'FP'].iloc[0].EntityId))
comparison_fig = compare_figure(first_fn, first_fp)
team_global_fig = global_figure(TEAM_GLOBAL)
all_global_fig = global_figure(ALL_GLOBAL)

def formatted_proba(v: float) -> str:
    return f'{v*100:.4f}%'.replace('.', ',')


def values(entity_id: int) -> dict:
    data = card_explanation(entity_id)
    return {
        'k_proba': formatted_proba(data['proba']),
        'k_decision': data['decision'],
        'k_fact': data['fact'],
        'k_outcome': data['outcome'],
        'selected_id': f'EntityId: {data["id"]}',
        'created_text': f'Дата: {data["created"]}',
        'explanation': description(data),
        'top_fig': top_figure(data),
        'waterfall_fig': waterfall_figure(data),
        'feature_table': data['feature_table'],
        'source_table': data['source_table'],
        'quality_text': (
            f'База {data["base"]:+.6f} + сумма 73 вкладов = {data["raw"]:+.6f}; '
            f'σ(raw) = {data["recomputed"]:.9f}; оценка в CSV = {data["proba"]:.6f}; '
            f'разница = {data["diff"]:.2e} (допуск ≤ 1e-6).'
        ).replace('.', ','),
        'detail_caption': f'{data["outcome"]} · {data["id"]} · порог 1,93 %',
        'raw_logit': f'{data["raw"]:+.6f}'.replace('.', ','),
    }

globals().update(values(entity_map[selected]))
compare_note_fn = description(first_fn)
compare_note_fp = description(first_fp)


def on_change(state, var_name, var_value):
    if var_name == 'selected':
        key = entity_map.get(var_value)
        if key is not None:
            for k, v in values(key).items():
                setattr(state, k, v)
    elif var_name == 'view':
        state.show_explain = (var_value == 'Разбор карточки')
        state.show_fields = (var_value == 'Поля и сверка')
        state.show_compare = (var_value == 'Сравнение FN/FP')
        state.show_global = (var_value == 'Общая важность')


page = '''
<|part|class_name=soc3|
<|part|class_name=header|
<|part|
<|SOC / Почему так?|text|class_name=header-title|>
<|Объяснение решений LightGBM · практика 3.7 · команда №33|text|class_name=header-subtitle|>
|>
<|part|class_name=header-selector|
<|Карточка для разбора|text|class_name=small-label|>
<|{selected}|selector|lov={entity_labels}|dropdown|>
|>
|>
<|layout|columns=1 1 1 1|gap=8px|class_name=kpi-grid|
<|part|class_name=kpi-block|
<|Оценка модели|text|class_name=kpi-label|>
<|{k_proba}|text|class_name=kpi-big|>
<|Порог модели: 1,93 %|text|class_name=kpi-help|>
|>
<|part|class_name=kpi-block|
<|Решение модели|text|class_name=kpi-label|>
<|{k_decision}|text|class_name=kpi-big|>
<|При p ≥ 0,0193 — инцидент|text|class_name=kpi-help|>
|>
<|part|class_name=kpi-block|
<|Вердикт аналитика|text|class_name=kpi-label|>
<|{k_fact}|text|class_name=kpi-big|>
<|Фактическая разметка|text|class_name=kpi-help|>
|>
<|part|class_name=kpi-block outcome-kpi|
<|Исход сравнения|text|class_name=kpi-label|>
<|{k_outcome}|text|class_name=kpi-big burgundy|>
<|TP / FP / FN / TN|text|class_name=kpi-help|>
|>
|>
<|part|class_name=subnav|
<|{view}|toggle|lov={view_options}|>
<|{selected_id}|text|class_name=right-meta|>
|>
<|part|render={show_explain}|class_name=view-panel|
<|layout|columns=1 1|gap=8px|class_name=charts-row|
<|part|class_name=chart-panel|
<|Как сложилась оценка: водопад SHAP|text|class_name=panel-heading|>
<|chart|figure={waterfall_fig}|height=300px|>
|>
<|part|class_name=chart-panel|
<|Топ-10 вкладов · бордовый: повышает, бирюзовый: снижает|text|class_name=panel-heading|>
<|chart|figure={top_fig}|height=300px|>
|>
|>
<|part|class_name=insight-panel|
<|{detail_caption}|text|class_name=insight-title|>
<|{explanation}|text|class_name=insight-body|>
|>
<|part|class_name=check-panel|
<|Проверка аддитивности: 73 признака|text|class_name=panel-heading|>
<|{quality_text}|text|class_name=check-text|>
|>
|>
<|part|render={show_fields}|class_name=view-panel|
<|part|class_name=panel-card|
<|Топ-10 SHAP: значение и происхождение признака|text|class_name=panel-heading|>
<|{feature_table}|table|page_size=10|height=380px|>
|>
<|part|class_name=panel-card|
<|Исходные поля выбранной карточки|text|class_name=panel-heading|>
<|{source_table}|table|page_size=12|height=345px|>
|>
|>
<|part|render={show_compare}|class_name=view-panel|
<|part|class_name=panel-card|
<|Сравнение ошибочных решений: FN №525936 и FP №519865|text|class_name=panel-heading|>
<|chart|figure={comparison_fig}|height=300px|>
|>
<|layout|columns=1 1|gap=8px|
<|part|class_name=insight-panel|
<|FN — пропущенный инцидент|text|class_name=insight-title|>
<|{compare_note_fn}|text|class_name=insight-body|>
|>
<|part|class_name=insight-panel|
<|FP — ложная тревога|text|class_name=insight-title|>
<|{compare_note_fp}|text|class_name=insight-body|>
|>
|>
|>
<|part|render={show_global}|class_name=view-panel|
<|layout|columns=1 1|gap=8px|
<|part|class_name=chart-panel|
<|Топ-5 · наш набор: 8 карточек|text|class_name=panel-heading|>
<|chart|figure={team_global_fig}|height=250px|>
|>
<|part|class_name=chart-panel|
<|Топ-5 · вся практика: 320 карточек|text|class_name=panel-heading|>
<|chart|figure={all_global_fig}|height=250px|>
|>
|>
<|part|class_name=insight-panel|
<|Глобальная важность — это средний модуль SHAP по выбранной выборке. Ранг признака меняется с составом карточек; это не мера причинного влияния. Наша команда: 8 карточек. Практика: 320 карточек.|text|class_name=insight-body|>
|>
|>
<|part|class_name=footer|
<|Учебные данные · модель lgbm_gate1__v001 · фиксированный порог τ = 0,0193 · SHAP в логарифме шансов, а не процентах|text|>
|>
|>
'''

if __name__ == '__main__':
    from flask import Flask
    server = Flask(__name__)
    css = Path(__file__).with_name('app.css').read_text(encoding='utf-8')

    @server.after_request
    def inject_css(response):
        if response.mimetype == 'text/html' and not response.direct_passthrough:
            html = response.get_data(as_text=True)
            if '</head>' in html:
                response.set_data(html.replace('</head>',
                    '<style id="soc3-styles">' + css + '</style></head>', 1))
        return response

    Gui(page=page, flask=server).run(
        title='SOC — SHAP · набор 33', port=5014, dark_mode=False, use_reloader=False)
