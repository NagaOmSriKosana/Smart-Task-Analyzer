from app import score_tasks, detect_cycles
from datetime import date, timedelta


def make_task(id, title='t', due_offset=1, est=2, imp=5, deps=None):
    d = (date.today() + timedelta(days=due_offset)).isoformat()
    return {'id': str(id), 'title': title, 'due_date': d, 'estimated_hours': est, 'importance': imp, 'dependencies': deps or []}


def test_basic_ranking():
    tasks = [make_task(1, due_offset=1, est=5, imp=5), make_task(2, due_offset=0, est=1, imp=6)]
    results, cycles = score_tasks(tasks, strategy='smart')
    assert results[0]['score'] >= results[1]['score']


def test_overdue_boost():
    tasks = [make_task(1, due_offset=-3, est=5, imp=5), make_task(2, due_offset=10, est=1, imp=5)]
    results, _ = score_tasks(tasks)
    assert results[0]['task']['id'] == '1'


def test_cycle_detection():
    a = {'id':'a','dependencies':['b']}
    b = {'id':'b','dependencies':['a']}
    cycles = detect_cycles([a,b])
    assert 'a' in cycles and 'b' in cycles
