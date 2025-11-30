from datetime import datetime, date
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import math
import json

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)
last_tasks = []

def parse_date(d):
    if not d:
        return None
    try:
        return datetime.fromisoformat(d).date()
    except Exception:
        try:
            return datetime.strptime(d, "%Y-%m-%d").date()
        except Exception:
            return None


def detect_cycles(tasks):
    id_map = {t['id']: t for t in tasks}
    graph = {t['id']: list(t.get('dependencies') or []) for t in tasks}

    visited = {}
    cycles = set()

    def dfs(u, stack):
        if u not in graph:
            return
        visited[u] = 1
        stack.add(u)
        for v in graph[u]:
            if v not in visited:
                dfs(v, stack)
            elif v in stack:
                cycles.update(stack)
        stack.remove(u)
        visited[u] = 2

    for node in graph:
        if node not in visited:
            dfs(node, set())

    return cycles


def score_tasks(tasks, strategy='smart'):
    today = date.today()

    for i, t in enumerate(tasks):
        if 'id' not in t:
            t['id'] = str(i)

    id_map = {t['id']: t for t in tasks}

    blocked_count = {t['id']: 0 for t in tasks}
    for t in tasks:
        for dep in t.get('dependencies') or []:
            if dep in blocked_count:
                blocked_count[dep] += 1

    max_blocked = max(blocked_count.values()) if blocked_count else 1

    comp = {}
    for t in tasks:
        reasons = []
        due = parse_date(t.get('due_date'))
        est = t.get('estimated_hours')
        importance = t.get('importance')

        if due is None:
            urgency = 0.5
            reasons.append('No valid due date — neutral urgency')
        else:
            delta = (due - today).days
            if delta < 0:
                overdue = -delta
                urgency = 1.0 + min(overdue / 30.0, 1.0)
                reasons.append(f'Past due by {overdue} days — urgency increased')
            else:
                urgency = max(0.0, 1.0 - (delta / 30.0))
                reasons.append(f'Due in {delta} days — urgency {urgency:.2f}')

        try:
            importance_score = float(importance) / 10.0 if importance is not None else 0.5
        except Exception:
            importance_score = 0.5
            reasons.append('Invalid importance — treated as medium')

        try:
            est_f = float(est) if est is not None else 2.0
            effort_score = 1.0 / (1.0 + math.log1p(max(est_f, 0.0) + 1.0))
            effort_score = max(0.0, min(1.0, effort_score))
            reasons.append(f'Estimated {est_f}h — effort score {effort_score:.2f}')
        except Exception:
            effort_score = 0.5
            reasons.append('Invalid estimated hours — neutral effort')

        dep_score = blocked_count.get(t['id'], 0) / max_blocked if max_blocked > 0 else 0.0
        if dep_score > 0:
            reasons.append(f'Blocks {blocked_count.get(t["id"],0)} tasks — dependency score {dep_score:.2f}')

        comp[t['id']] = {
            'urgency': float(urgency),
            'importance': float(importance_score),
            'effort': float(effort_score),
            'dependency': float(dep_score),
            'reasons': reasons,
        }

    strategies = {
        'fastest': {'urgency': 0.2, 'importance': 0.2, 'effort': 0.5, 'dependency': 0.1},
        'impact': {'urgency': 0.2, 'importance': 0.6, 'effort': 0.1, 'dependency': 0.1},
        'deadline': {'urgency': 0.7, 'importance': 0.15, 'effort': 0.05, 'dependency': 0.1},
        'smart': {'urgency': 0.3, 'importance': 0.35, 'effort': 0.2, 'dependency': 0.15},
    }

    weights = strategies.get(strategy, strategies['smart'])

    cycles = detect_cycles(tasks)

    results = []
    for t in tasks:
        c = comp[t['id']]
        score = (weights['urgency'] * c['urgency']
                 + weights['importance'] * c['importance']
                 + weights['effort'] * c['effort']
                 + weights['dependency'] * c['dependency'])

        explanation_parts = list(c['reasons'])
        if t['id'] in cycles:
            explanation_parts.append('Part of a circular dependency — flagged')
            score += 0.1

        score = max(0.0, min(1.5, score))

        results.append({
            'task': t,
            'score': round(score, 4),
            'explanation': explanation_parts,
        })

    results.sort(key=lambda x: x['score'], reverse=True)
    return results, cycles


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/tasks/analyze/', methods=['POST'])
def analyze():
    global last_tasks
    payload = request.get_json(force=True, silent=True)
    if not payload:
        return jsonify({'error': 'Invalid or empty JSON payload'}), 400

    tasks = payload.get('tasks') if isinstance(payload, dict) and 'tasks' in payload else payload
    if not isinstance(tasks, list):
        return jsonify({'error': 'Expected a list of tasks (or {"tasks": [...]})'}), 400

    normalized = []
    for i, t in enumerate(tasks):
        if not isinstance(t, dict):
            continue
        nt = {
            'id': t.get('id') if t.get('id') is not None else str(i),
            'title': t.get('title') or f'Untitled {i}',
            'due_date': t.get('due_date'),
            'estimated_hours': t.get('estimated_hours'),
            'importance': t.get('importance'),
            'dependencies': t.get('dependencies') or [],
        }
        normalized.append(nt)

    results, cycles = score_tasks(normalized, strategy=payload.get('strategy') if isinstance(payload, dict) else 'smart')
    last_tasks = normalized

    out = {
        'results': results,
        'cycles': list(cycles),
    }
    return jsonify(out)


@app.route('/api/tasks/suggest/', methods=['GET', 'POST'])
def suggest():
    global last_tasks
    strategy = request.args.get('strategy', 'smart')
    tasks_param = request.args.get('tasks')

    if request.method == 'POST':
        payload = request.get_json(force=True, silent=True) or {}
        tasks = payload.get('tasks') if 'tasks' in payload else payload if isinstance(payload, list) else None
        if isinstance(tasks, list):
            normalized = tasks
        else:
            normalized = last_tasks
    elif tasks_param:
        try:
            normalized = json.loads(tasks_param)
        except Exception:
            return jsonify({'error': 'Invalid JSON in tasks query parameter'}), 400
    else:
        normalized = last_tasks

    if not normalized:
        return jsonify({'error': 'No tasks provided and no last analysis available'}), 400

    results, cycles = score_tasks(normalized, strategy=strategy)

    top3 = results[:3]
    suggestions = []
    for r in top3:
        explanations = r['explanation']
        suggestions.append({
            'id': r['task']['id'],
            'title': r['task']['title'],
            'score': r['score'],
            'why': explanations,
            'details': r['task'],
        })

    return jsonify({'suggestions': suggestions, 'strategy': strategy, 'cycles': list(cycles)})


if __name__ == '__main__':
    app.run(debug=True)
