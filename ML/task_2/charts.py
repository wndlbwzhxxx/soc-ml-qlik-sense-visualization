import plotly.graph_objects as go
from metrics import curve,segments,timeline,calibration
TEAL='#00647b'; RED='#86205e'; PURPLE='#86205e'

def finish(fig,percent=False):
    fig.update_layout(template='plotly_white',autosize=True,margin=dict(l=45,r=12,t=30,b=26),legend=dict(orientation='h',y=1.02,x=0.5,xanchor='center',font=dict(size=10)),font=dict(family='Arial',size=10,color='#555'),hovermode='closest')
    if percent: fig.update_yaxes(tickformat='.0%',range=[0,1])
    return fig

def threshold_chart(df,t):
    g=curve(df); f=go.Figure()
    for key,label,color in [('miss','Пропущено инцидентов',RED),('load','Карточек аналитикам',TEAL)]: f.add_scatter(x=g.threshold,y=g[key],name=label,line=dict(color=color,width=3),hovertemplate='%{x:.2f}: %{y:.1%}<extra></extra>')
    f.add_vline(x=t,line_dash='dash'); f.update_xaxes(title='Порог'); return finish(f,True)

def segment_chart(df,t,col):
    g=segments(df,t,col).head(6); f=go.Figure(go.Bar(y=g[col],x=g.missed,orientation='h',marker_color=RED,customdata=g[['incidents','rate']].to_numpy(),hovertemplate='%{y}<br>Пропущено: %{x} из %{customdata[0]:.0f}<br>Доля: %{customdata[1]:.1%}<extra></extra>'))
    f.update_yaxes(autorange='reversed',tickmode='array',tickvals=g[col].tolist(),ticktext=[str(v)[:29]+('…' if len(str(v))>29 else '') for v in g[col]],automargin=True); f.update_layout(title=dict(text='График правил корреляции SIEM',font=dict(size=13),x=.02)); return finish(f)

def time_chart(df,t,weekly):
    g=timeline(df,t,weekly); f=go.Figure()
    for key,label,color in [('found','Найдено',TEAL),('missed','Пропущено',RED)]: f.add_bar(x=g.period,y=g[key],name=label,marker_color=color,customdata=g.rate,hovertemplate='%{x}<br>%{y}<br>Доля пропусков: %{customdata:.1%}<extra></extra>')
    f.update_layout(barmode='stack',title=dict(text='Статистика по дням недели',font=dict(size=13),x=.02)); f.update_xaxes(categoryorder='array',categoryarray=['Пн','Вт','Ср','Чт','Пт','Сб','Вс']); f=finish(f); f.update_layout(showlegend=False); f.update_yaxes(range=[0,max(600, int((g.found+g.missed).max()*1.1))] if len(g) else [0,600],title='Найдено, пропущено'); return f

def calibration_chart(df):
    g=calibration(df); f=go.Figure()
    for key,label,color in [('actual','Фактическая доля',TEAL),('predicted','Средняя оценка модели',PURPLE)]: f.add_bar(x=g.bucket.astype(str),y=g[key],name=label,marker_color=color,customdata=g.cards,hovertemplate='%{x}: %{y:.1%}<br>Карточек: %{customdata}<extra></extra>')
    f.update_layout(barmode='group',title=dict(text='Сравнение плана и факта доли инцидентов',font=dict(size=13),x=.02)); f=finish(f,True); f.update_layout(legend=dict(orientation='v',x=1.01,y=1,xanchor='left',font=dict(size=10)),margin=dict(l=45,r=150,t=30,b=26)); return f
