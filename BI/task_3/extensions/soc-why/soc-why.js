define(['css!./soc-why.css'], function () {
  'use strict';
  const navy = '#344d63', wine = '#902260', teal = '#006a81', grey = '#788897';
  const tabs = ['Разбор карточки', 'Поля и сверка', 'Сравнение FN/FP', 'Общая важность'];
  const active = new WeakMap();
  const short = (text, max) => text.length > max ? text.slice(0, max - 1) + '…' : text;

  function element(tag, className, parent, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    if (parent) parent.append(node);
    return node;
  }
  function span(parent, className, text) {
    return element('span', className, parent, text);
  }
  function panel(parent, title, className = '') {
    const node = element('section', 'panel ' + className, parent);
    element('h2', '', node, title);
    return node;
  }
  function notice(parent, title, text) {
    const node = element('section', 'notice', parent);
    if (title) element('strong', '', node, title);
    element('div', '', node, text);
  }
  function button(parent, text) {
    const node = element('button', '', parent, text);
    node.type = 'button';
    return node;
  }
  function barItems(values, max, color) {
    return values.map(([label, value]) => ({label, short:short(label, max), value, start:0, end:value,
      color:color || (value > 0 ? wine : teal)}));
  }
  function waterfall(card) {
    const items = [{label:'База', value:card.base, start:0, end:card.base, color:navy}];
    let total = card.base;
    for (const [label, value] of [...card.top, ['Остальные 63', card.other]]) {
      items.push({label, short:short(label, 18), value, start:total, end:total + value, color:value > 0 ? wine : teal});
      total += value;
    }
    return [...items, {label:'Итог', value:card.logit, start:0, end:card.logit, color:navy}];
  }
  function scale(items, fixed, ticks) {
    if (fixed) return [fixed[0], fixed[1], ticks];
    const min = Math.min(0, ...items.flatMap(item => [item.start, item.end]));
    const max = Math.max(0, ...items.flatMap(item => [item.start, item.end]));
    const target = Math.max((max - min) / 3, 0.1);
    const power = 10 ** Math.floor(Math.log10(target));
    const step = ([1, 2, 5, 10].find(n => n * power >= target)) * power;
    const from = min ? min - (max - min) * .07 : 0;
    const to = max ? max + (max - min) * .07 : 0;
    const values = [];
    for (let x = Math.ceil(from / step) * step; x <= to + 1e-8; x += step) values.push(Number(x.toPrecision(10)));
    return [from, to || (from ? 0 : 1), values];
  }
  function chart(parent, items, options, observer) {
    const outer = element('div', 'plot' + (options.compact ? ' compact' : ''), parent);
    const canvas = element('canvas', '', outer);
    const tip = element('div', 'plot-tip', outer);
    tip.hidden = true;
    canvas.setAttribute('role','img');
    canvas.setAttribute('aria-label', options.axis + '. ' + items.map(item => item.label + ': ' + item.value.toFixed(4)).join('; '));
    let geometry;
    const draw = () => {
      const {width, height} = canvas.getBoundingClientRect();
      if (width < 50 || height < 50 || !canvas.isConnected) return;
      const px = window.devicePixelRatio || 1;
      canvas.width = Math.round(width * px);
      canvas.height = Math.round(height * px);
      const ctx = canvas.getContext('2d');
      ctx.scale(px, px);
      const compare = options.compare;
      const x0 = Math.min(width * (options.water ? .30 : .35), options.water ? 155 : 205);
      const x1 = width - 25, y0 = 22, y1 = height - 50;
      const step = (y1 - y0) / items.length, rowHeight = step * (options.water ? .8 : .74);
      const [min, max, axisTicks] = scale(items, options.range, options.ticks);
      const x = value => x0 + (value - min) / (max - min) * (x1 - x0);
      const line = (x1, y1, x2, y2, color) => {
        ctx.strokeStyle = color; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      };
      ctx.font = '11px Arial'; ctx.fillStyle = navy; ctx.textAlign = 'center';
      for (const tick of axisTicks) {
        const tickX = x(tick);
        line(tickX, y0, tickX, y1, tick === 0 ? '#a5b4bd' : '#e5ebef');
        ctx.fillText(String(tick).replace('-', '−'), tickX, y1 + 13);
      }
      if (!axisTicks.includes(0)) line(x(0), y0, x(0), y1, '#a5b4bd');
      if (options.marker !== undefined) {
        ctx.setLineDash([3,3]); line(x(options.marker), y0, x(options.marker), y1, '#9f8b50');
        ctx.setLineDash([]);
        ctx.fillText('Порог τ = 1,93 %', Math.min(x1 - 43, Math.max(x0 + 43, x(options.marker))), y0 - 6);
      }
      const boxes = items.map((item, index) => {
        const y = y0 + step * (index + .5);
        const start = x(Math.min(item.start, item.end)), end = x(Math.max(item.start, item.end));
        if (options.water && index > 0 && index < items.length - 1) line(x(item.start), y - step, x(item.start), y, '#cdd7dc');
        ctx.fillStyle = item.color; ctx.fillRect(start, y - rowHeight / 2, end - start, rowHeight);
        ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillStyle = navy;
        const label = item.short || item.label;
        let fitted = label;
        while (fitted.length > 4 && ctx.measureText(fitted).width > x0 - 14) fitted = fitted.slice(0, -2) + '…';
        ctx.fillText(fitted, x0 - (compare ? 6 : 5), y);
        return {start, end, y};
      });
      ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'center'; ctx.fillStyle = navy;
      ctx.fillText(options.axis, (x0 + x1) / 2, height - 17);
      geometry = {x0, x1, y0, y1, step, boxes};
    };
    observer.observe(outer);
    outer.socDraw = draw;
    canvas.addEventListener('pointermove', event => {
      if (!geometry) return;
      const bounds = canvas.getBoundingClientRect();
      const x = event.clientX - bounds.left, y = event.clientY - bounds.top;
      const i = Math.floor((y - geometry.y0) / geometry.step);
      const box = geometry.boxes[i];
      tip.hidden = !box || x < box.start - 4 || x > box.end + 4 || Math.abs(y - box.y) > geometry.step * .42;
      if (!tip.hidden) {
        tip.textContent = items[i].label + ': ' + items[i].value.toFixed(4);
        tip.style.left = Math.max(0, Math.min(x + 10, bounds.width - tip.offsetWidth - 4)) + 'px';
        tip.style.top = Math.max(0, y - 25) + 'px';
      }
    });
    canvas.addEventListener('pointerleave', () => {tip.hidden = true;});
  }
  function table(parent, head, rows, pageSize, type) {
    const scroll = element('div', 'table-scroll ' + type, parent);
    const table = element('table','',scroll);
    const names = element('tr','',element('thead','',table));
    head.forEach(label => {element('th','',names,label).scope = 'col';});
    const body = element('tbody','',table);
    const controls = element('div','pagination',parent);
    let size = pageSize, page = 0;
    const label = element('label','',controls,'Rows per page: ');
    const select = element('select','',label);
    for (const candidate of [pageSize, 25, 50]) element('option','',select,String(candidate)).value = candidate;
    const range = element('output','',controls);
    const first = button(controls,'|‹'), prev = button(controls,'‹'), next = button(controls,'›'), last = button(controls,'›|');
    [first,prev,next,last].forEach((node,i) => node.setAttribute('aria-label',['Первая страница','Предыдущая страница','Следующая страница','Последняя страница'][i]));
    const lastPage = () => Math.max(0, Math.ceil(rows.length / size) - 1);
    function render() {
      body.replaceChildren();
      const start = page * size, end = Math.min(start + size, rows.length);
      for (const row of rows.slice(start,end)) {
        const tr = element('tr','',body);
        row.forEach(value => element('td','',tr,value));
      }
      first.disabled = prev.disabled = page === 0;
      next.disabled = last.disabled = page === lastPage();
      range.textContent = (start + 1) + '–' + end + ' of ' + rows.length;
      scroll.scrollTop = 0;
    }
    first.onclick = () => {page = 0;render();};
    prev.onclick = () => {page--;render();};
    next.onclick = () => {page++;render();};
    last.onclick = () => {page = lastPage();render();};
    select.onchange = () => {size = Number(select.value);page = 0;render();};
    render();
  }

  function render(root, state, records) {
    const summary = records.find(record => record.key === 'summary');
    const cards = records.filter(record => record.id).sort((a,b) => a.index - b.index);
    if (!summary || cards.length !== 8) throw Error('Ожидались данные восьми карточек и сводка SHAP.');
    const card = cards.find(record => record.id === state.id) || cards[0];
    state.id = card.id;
    state.observer.disconnect();
    root.replaceChildren();
    const page = element('div','page',root);
    const header = element('header','header',page);
    const title = element('div','',header);
    element('h1','',title,'SOC / Почему так?');
    span(title,'subtitle','Объяснение решений LightGBM · практика 3.7 · команда №33');
    const selector = element('div','selector',header);
    span(selector,'select-label','Карточка для разбора');
    const cardLabel = item => item.id + ' · ' + item.outcome + ' · ' + (item.probability * 100).toFixed(4) + ' %';
    const toggle = button(selector,cardLabel(card));
    toggle.className = 'select-button';
    toggle.setAttribute('aria-label','Карточка для разбора: ' + cardLabel(card));
    toggle.setAttribute('aria-expanded','false');
    const list = element('div','options',selector);
    list.hidden = true;
    function dropdown(open, restore) {
      list.hidden = !open;
      toggle.setAttribute('aria-expanded',String(open));
      if (open) list.querySelector('[aria-current=true]').focus();
      else if (restore) toggle.focus();
    }
    toggle.onclick = () => dropdown(list.hidden, true);
    cards.forEach(item => {
      const option = button(list,cardLabel(item));
      option.setAttribute('aria-current',String(item.id === card.id));
      option.onclick = () => {
        state.id = item.id;
        render(root,state,records);
        root.querySelector('.select-button').focus();
      };
    });
    selector.addEventListener('focusout', event => {
      if (!selector.contains(event.relatedTarget)) dropdown(false,false);
    });
    selector.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !list.hidden) {event.preventDefault();dropdown(false,true);return;}
      if (!['ArrowDown','ArrowUp'].includes(event.key)) return;
      event.preventDefault();
      if (list.hidden) {dropdown(true,false);return;}
      const options = [...list.children], current = options.indexOf(document.activeElement);
      options[Math.min(options.length-1,Math.max(0,current + (event.key === 'ArrowDown' ? 1 : -1)))].focus();
    });
    const kpis = element('div','kpis',page);
    const probability = (card.probability * 100).toFixed(4).replace('.',',') + '%';
    const metrics = [['Оценка модели',probability,'Порог модели: 1,93 %'],['Решение модели',card.decision,'При p ≥ 0,0193 — инцидент'],
      ['Вердикт аналитика',card.fact,'Фактическая разметка'],['Исход сравнения',card.outcome,'TP / FP / FN / TN']];
    for (const [label,value,help] of metrics) {
      const metric = element('div','kpi',kpis);
      span(metric,'kpi-label',label);
      element('em','',metric,value);
      element('small','',metric,help);
    }
    const nav = element('nav','tabs',page);
    nav.setAttribute('role','tablist');
    const body = element('div','content');
    body.setAttribute('role','tabpanel');
    tabs.forEach((text,i) => {
      const tab = button(nav,text);
      tab.setAttribute('role','tab');
      tab.setAttribute('aria-selected',String(i === state.tab));
      if (i === tabs.length - 1) tab.dataset.last = '';
      tab.onclick = () => {
        state.tab = i;
        render(root,state,records);
        root.querySelector('[aria-selected=true]').focus();
      };
    });
    span(nav,'entity','EntityId: ' + card.id);
    page.append(body);
    const observer = state.observer;
    if (state.tab === 0) {
      const cols = element('div','columns',body);
      const threshold = Math.log(summary.threshold / (1 - summary.threshold));
      chart(panel(cols,'Как сложилась оценка: водопад SHAP'),waterfall(card),{water:true,marker:threshold,axis:'Логарифм шансов'},observer);
      chart(panel(cols,'Топ-10 вкладов · бордовый: повышает, бирюзовый: снижает'),barItems(card.top,30),{axis:'Вклад в логарифм шансов'},observer);
      notice(body,card.outcome + ' · ' + card.id + ' · порог 1,93 %',card.description);
      element('code','',panel(body,'Проверка аддитивности: ' + summary.features + ' признака','check'),card.check);
    } else if (state.tab === 1) {
      table(panel(body,'Топ-10 SHAP: значение и происхождение признака'),
        ['Признак','SHAP','Тип','Значение / происхождение','Источник'],card.featureTable,10,'feature');
      table(panel(body,'Исходные поля выбранной карточки'),['Поле','Значение'],card.sourceTable,12,'raw');
    } else if (state.tab === 2) {
      const fn = cards.find(item => item.id === summary.fn), fp = cards.find(item => item.id === summary.fp);
      const wrapper = panel(body,'Сравнение ошибочных решений: FN №' + fn.id + ' и FP №' + fp.id);
      const plots = element('div','columns plot comparison',wrapper);
      const series = [fn,fp].map(item => item.top.slice(0,7).sort((a,b) => b[1] - a[1]));
      const limit = 1.18 * Math.max(...series.flat().map(item => Math.abs(item[1])));
      series.forEach(rows => chart(plots,barItems(rows,20),{compare:true,range:[-limit,limit],ticks:[-2,0,2],axis:'SHAP, log-odds'},observer));
      const notes = element('div','columns',body);
      notice(notes,'FN — пропущенный инцидент',fn.description);
      notice(notes,'FP — ложная тревога',fp.description);
    } else {
      const cols = element('div','columns',body);
      const options = {compact:true,range:[0,1.6],ticks:[0,.5,1,1.5],axis:'Средний |SHAP|, логарифм шансов'};
      chart(panel(cols,'Топ-5 · наш набор: ' + summary.teamCount + ' карточек'),barItems(summary.team,28,grey),options,observer);
      chart(panel(cols,'Топ-5 · вся практика: ' + summary.allCount + ' карточек'),barItems(summary.all,28,grey),options,observer);
      notice(body,'','Глобальная важность — это средний модуль SHAP по выбранной выборке. Ранг признака меняется с составом карточек; это не мера причинного влияния. Наша команда: 8 карточек. Практика: 320 карточек.');
    }
    element('footer','',page,'Учебные данные · модель lgbm_gate1__v001 · фиксированный порог τ = 0,0193 · SHAP в логарифме шансов, а не процентах');
  }
  return {
    initialProperties: {qHyperCubeDef: {
      qDimensions:[{qDef:{qFieldDefs:['SOC.Key']}}],
      qMeasures:[{qDef:{qDef:'Only({1} [SOC.Payload])'}}],
      qInitialDataFetch:[{qTop:0,qLeft:0,qHeight:9,qWidth:2}]
    }},
    support: {snapshot:false,export:false,exportData:false},
    paint: function ($element, layout) {
      const host = $element[0];
      let state = active.get(host);
      if (!state) {
        host.replaceChildren();
        const root = element('div','soc-why',host);
        const observer = new ResizeObserver(entries => entries.forEach(({target}) => target.socDraw?.()));
        state = {root,observer,tab:0,id:null};
        active.set(host,state);
      }
      const matrix = layout.qHyperCube?.qDataPages?.[0]?.qMatrix;
      try {
        if (!matrix?.length) throw Error('Загрузите данные SOC в приложение.');
        if (state.matrix === matrix) return Promise.resolve();
        const scroll = state.root.scrollTop;
        render(state.root,state,matrix.map(row => JSON.parse(row[1].qText)));
        state.matrix = matrix;
        state.root.scrollTop = scroll;
      } catch (error) {
        state.observer.disconnect();
        state.root.textContent = 'Данные дашборда недоступны. ' + error.message;
      }
      return Promise.resolve();
    }
  };
});
