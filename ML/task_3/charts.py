"""Plotly figures for XAI (SHAP in log-odds, not probabilities)."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TEAL = '#006A81'
BURGUNDY = '#902260'
NAVY = '#344D63'
GREY = '#788897'
GRID = '#E5EBEF'


def base_style(fig, height=300, left=100, right=35, bottom=35):
    fig.update_layout(
        height=height, margin=dict(l=left, r=right, t=22, b=bottom),
        paper_bgcolor='white', plot_bgcolor='white',
        font=dict(family='Arial, sans-serif', size=12, color=NAVY),
        showlegend=False, hoverlabel=dict(bgcolor='#ffffff', font_size=12),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=True, zerolinecolor='#a5b4bd', tickfont=dict(size=11))
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11), automargin=True)
    return fig


def short(s: str, maxchars=28) -> str:
    return s if len(s) <= maxchars else s[:maxchars-1] + '…'


def top_figure(item):
    data = item['top'].iloc[::-1]
    fig = go.Figure(go.Bar(
        x=data.to_numpy(float), y=[short(x, 30) for x in data.index], orientation='h',
        marker_color=[BURGUNDY if v > 0 else TEAL for v in data],
        customdata=[[k, f'{v:+.4f}'] for k, v in data.items()],
        hovertemplate='%{customdata[0]}<br>SHAP: %{customdata[1]} log-odds<extra></extra>',
    ))
    base_style(fig, height=300, left=205, right=30)
    fig.update_layout(bargap=.28)
    fig.update_xaxes(title_text='Вклад в логарифм шансов', title_font_size=11)
    return fig


def waterfall_figure(item):
    """Exact: top-10 SHAP + sum of remaining 63 features."""
    top = item['top']
    vals = [float(item['base'])] + list(top.to_numpy(float)) + [float(item['other']), 0.0]
    labels = ['База'] + [short(f, 18) for f in top.index] + ['Остальные 63', 'Итог']
    fig = go.Figure(go.Waterfall(
        orientation='h', measure=['absolute'] + ['relative'] * (len(vals)-2) + ['total'],
        y=labels, x=vals,
        increasing=dict(marker=dict(color=BURGUNDY)),
        decreasing=dict(marker=dict(color=TEAL)),
        totals=dict(marker=dict(color=NAVY)),
        connector=dict(line=dict(color='#cdd7dc', width=1)),
        hovertemplate='%{y}<br>Вклад/значение: %{x:.4f} log-odds<extra></extra>',
    ))
    base_style(fig, height=300, left=155, right=25, bottom=40)
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=10))
    fig.update_xaxes(title_text='Логарифм шансов', title_font_size=11)
    threshold_logit = float(np.log(0.0193 / (1 - 0.0193)))
    fig.add_vline(x=threshold_logit, line_dash='dot', line_width=1, line_color='#9f8b50',
                  annotation_text='Порог τ = 1,93 %', annotation_position='top left', annotation_font_size=10)
    return fig


def global_figure(series, title='', max_x=1.6):
    s = series.head(5).sort_values(ascending=True)
    fig = go.Figure(go.Bar(x=s.to_numpy(float), y=[short(v, 28) for v in s.index], orientation='h',
                           marker_color=GREY, hovertemplate='%{y}: %{x:.4f}<extra></extra>'))
    base_style(fig, height=250, left=188, right=28, bottom=36)
    fig.update_xaxes(range=[0,max_x], title_text='Средний |SHAP|, логарифм шансов', title_font_size=10)
    return fig


def compare_figure(a, b):
    s1 = a['top'].head(7).sort_values(ascending=True)
    s2 = b['top'].head(7).sort_values(ascending=True)
    fig = make_subplots(rows=1, cols=2, subplot_titles=(f'FN · №{a["id"]}', f'FP · №{b["id"]}'), horizontal_spacing=0.16)
    for idx, s in enumerate((s1, s2), 1):
        fig.add_trace(go.Bar(x=s.to_numpy(float), y=[short(v, 20) for v in s.index],
                             orientation='h', marker_color=[BURGUNDY if x > 0 else TEAL for x in s],
                             hovertemplate='%{y}: %{x:+.4f}<extra></extra>'), row=1, col=idx)
    base_style(fig, height=300, left=160, right=20, bottom=45)
    fig.update_layout(annotations=[dict(x=x, y=1.09, text=t, showarrow=False, xref='paper', yref='paper',
                                        font=dict(size=13, color=NAVY)) for x,t in [(0.23, f'FN · №{a["id"]}'),(0.77,f'FP · №{b["id"]}')]])
    limit = max(abs(s1).max(), abs(s2).max()) * 1.18
    fig.update_xaxes(range=[-limit,limit], title_text='SHAP, log-odds', title_font_size=10)
    return fig
