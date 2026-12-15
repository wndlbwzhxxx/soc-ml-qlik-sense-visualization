import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
BLUE='#7893A8'; DARK='#344D63'; LIGHT='#C9D7E1'; RED='#C9363E'; COLORS={'Критическая':RED,'Высокая':DARK,'Средняя':BLUE,'Низкая':LIGHT}

def style(f,title,mode='stack'):
    f.update_layout(title=dict(text=title,x=.015,y=.98,font=dict(size=13)),font=dict(family='Arial',size=10,color='#444'),paper_bgcolor='white',plot_bgcolor='white',margin=dict(l=12,r=12,t=56,b=38),barmode=mode,legend=dict(orientation='h',x=0,y=1.02,yanchor='bottom',font=dict(size=9)),autosize=True)
    f.update_xaxes(gridcolor='#e5e9ec',automargin=True); f.update_yaxes(gridcolor='#e5e9ec',automargin=True); return f

def stack(d,x,title,order=None):
    g=d.groupby([x,'severity'],observed=True).size().unstack(fill_value=0); g=g.reindex(order,fill_value=0) if order is not None else g
    f=go.Figure()
    for k in g.columns: f.add_bar(x=g.index.astype(str),y=g[k],name=k,marker_color=COLORS.get(k,BLUE))
    return style(f,title)

def horizontal(s,title,color=BLUE):
    s=s.head(10).sort_values(); f=go.Figure(go.Bar(x=s.values,y=s.index,orientation='h',marker_color=color,customdata=s.index,hovertemplate='%{y}: %{x}<extra></extra>')); style(f,title); f.update_yaxes(type='category',tickmode='array',tickvals=list(s.index),tickfont=dict(size=8)); return f

def make(d,snapshot):
    o=d[d.open]; days=pd.date_range(d.day.min(),d.day.max()) if len(d) else []
    trend=stack(d,'day','Динамика регистрации инцидентов',days); trend.update_xaxes(type='date',tickformat='%d.%m')
    age=stack(o,'age_group','Возраст открытых инцидентов',['<1 ч','1–4 ч','4–24 ч','1–3 сут','3+ сут'])
    targets=horizontal(o.explode('targets').dropna(subset=['targets']).groupby('targets').id.nunique().sort_values(ascending=False),'Топ-10 целей открытых инцидентов')
    cats=o.groupby('category').sla.agg(['size','sum']).nlargest(10,'size').sort_values('size'); cat=go.Figure(); cat.add_bar(y=cats.index,x=cats['size']-cats['sum'],orientation='h',name='Без просрочки',marker_color=BLUE); cat.add_bar(y=cats.index,x=cats['sum'],orientation='h',name='Просрочен',marker_color=RED); style(cat,'Проблемные категории'); cat.update_yaxes(type='category',tickmode='array',tickvals=list(cats.index),tickfont=dict(size=8))
    recent=d[d.created>snapshot-pd.Timedelta(hours=24)]; prev=d[d.created<=snapshot-pd.Timedelta(hours=24)]; a=recent.category.value_counts(); b=prev.category.value_counts()/max(1,prev.day.nunique()); delta=a.sub(b,fill_value=0); ix=delta[delta>0].nlargest(10).sort_values().index; activity=go.Figure(); activity.add_bar(y=ix,x=b.reindex(ix,fill_value=0),orientation='h',name='Среднее ранее',marker_color=LIGHT); activity.add_bar(y=ix,x=a.reindex(ix,fill_value=0),orientation='h',name='Последние 24 ч',marker_color=DARK); style(activity,'Изменение активности за сутки','group')
    noise=horizontal(o[o.noise].rule.value_counts(),'Потенциально шумные правила SIEM',DARK)
    counts=d.hour.value_counts().reindex(range(24),fill_value=0)/max(1,d.day.nunique()); known=d[d.sla_known]; rates=known.groupby('hour').sla.mean().reindex(range(24)); avg=known.sla.mean(); hourly=go.Figure(go.Bar(x=list(range(24)),y=counts,marker_color=[RED if r>avg*1.2 else BLUE for r in rates],customdata=rates,hovertemplate='%{x}:00 — %{y:.1f}<br>Просрочки: %{customdata:.1%}<extra></extra>')); style(hourly,'Средняя почасовая нагрузка (МСК)'); hourly.update_xaxes(dtick=1)
    return dict(trend=trend,age=age,targets=targets,category_fig=cat,activity=activity,noise_fig=noise,hourly=hourly)
