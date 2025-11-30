document.addEventListener('DOMContentLoaded', () => {
  const tasks = [];

  const el = id => document.getElementById(id);
  const title = el('title');
  const due_date = el('due_date');
  const estimated_hours = el('estimated_hours');
  const importance = el('importance');
  const dependencies = el('dependencies');
  const task_id = el('task_id');
  const bulk = el('bulk');
  const strategy = el('strategy');
  const list = el('list');

  function renderTasks(items) {
    list.innerHTML = '';
    items.forEach((r, idx) => {
      const t = r.task || r;
      const score = r.score ?? 0;
      const div = document.createElement('div');
      div.className = 'task ' + (score > 0.9 ? 'high' : score > 0.6 ? 'med' : 'low');
      div.innerHTML = `<div class="row head"><strong>${t.title}</strong> <span class="score">${score}</span></div>
        <div class="meta">Due: ${t.due_date || '-'} • Est: ${t.estimated_hours || '-'}h • Importance: ${t.importance || '-'}</div>
        <div class="explain">${(r.explanation || []).slice(0,3).map(x=>'<div>'+x+'</div>').join('')}</div>`;
      list.appendChild(div);
    });
  }

  el('add-task').addEventListener('click', (ev) => {
    ev.preventDefault();
    const dep = dependencies.value ? dependencies.value.split(',').map(s=>s.trim()).filter(Boolean) : [];
    tasks.push({
      id: task_id.value || undefined,
      title: title.value || 'Untitled',
      due_date: due_date.value || undefined,
      estimated_hours: estimated_hours.value ? Number(estimated_hours.value) : undefined,
      importance: importance.value ? Number(importance.value) : undefined,
      dependencies: dep,
    });
    title.value = '';
    due_date.value = '';
    estimated_hours.value = '';
    importance.value = '';
    dependencies.value = '';
    task_id.value = '';
    renderTasks(tasks.map(t=>({task:t, score:0, explanation:[]})));
  });

  el('analyze').addEventListener('click', async () => {
    let payload = null;
    if (bulk.value.trim()) {
      try {
        payload = JSON.parse(bulk.value);
      } catch (e) {
        alert('Invalid JSON in bulk input');
        return;
      }
    } else {
      payload = { tasks };
    }
    payload.strategy = strategy.value;

    list.innerHTML = '<div class="loading">Analyzing…</div>';
    try {
      const res = await fetch('/api/tasks/analyze/', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        list.innerHTML = '<div class="error">'+(data.error||'Error')+'</div>';
        return;
      }
      renderTasks(data.results);
    } catch (err) {
      list.innerHTML = '<div class="error">Network error</div>';
    }
  });

  el('suggest').addEventListener('click', async () => {
    let payload = null;
    if (bulk.value.trim()) {
      try { payload = JSON.parse(bulk.value); } catch (e) { alert('Invalid JSON in bulk input'); return; }
    } else {
      payload = { tasks };
    }
    try {
      await fetch('/api/tasks/analyze/', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
      const q = new URLSearchParams({ strategy: strategy.value }).toString();
      const res = await fetch('/api/tasks/suggest/?' + q);
      const data = await res.json();
      if (!res.ok) { list.innerHTML = '<div class="error">'+(data.error||'Error')+'</div>'; return; }
      list.innerHTML = '';
      data.suggestions.forEach(s => {
        const div = document.createElement('div');
        div.className = 'task ' + (s.score > 0.9 ? 'high' : s.score > 0.6 ? 'med' : 'low');
        div.innerHTML = `<div class="row head"><strong>${s.title}</strong> <span class="score">${s.score}</span></div>
          <div class="meta">Due: ${s.details.due_date || '-'} • Est: ${s.details.estimated_hours || '-'}h • Importance: ${s.details.importance || '-'}</div>
          <div class="explain">${(s.why||[]).map(x=>'<div>'+x+'</div>').join('')}</div>`;
        list.appendChild(div);
      });
    } catch (err) {
      list.innerHTML = '<div class="error">Network error</div>';
    }
  });
});
