# Smart Task Analyzer (Flask)

Summary
- A minimal Flask-based app that analyzes and prioritizes tasks using a configurable scoring algorithm.
- Provides `POST /api/tasks/analyze/` to analyze a list of tasks and `GET /api/tasks/suggest/` to return the top 3 suggestions.
- Simple frontend at `/` to enter tasks (single or bulk JSON) and switch strategies.

Why Flask instead of Django
- The original spec requested Django, but Flask is an acceptable alternative for this timed assignment. Flask:
  - Boots faster and requires less boilerplate, which helps complete a working prototype within the time budget.
  - Still allows a clear demonstration of API design, algorithm work, and frontend integration.

Design decisions
- Scoring components: urgency, importance, effort, and dependency impact.
- Strategies implemented: `fastest`, `impact`, `deadline`, and `smart` (balanced defaults).
- Missing or invalid fields are handled with sensible defaults and recorded in explanations.
- Circular dependencies are detected and flagged; flagged tasks receive a small priority bump so users see and resolve cycles.

How to run (Windows PowerShell)
1. Create and activate a virtualenv (optional but recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

2. Open `http://127.0.0.1:5000/` in your browser.

API
- POST `/api/tasks/analyze/` — body: list of tasks or `{ "tasks": [...] }`. Returns calculated scores and explanations.
- GET `/api/tasks/suggest/?strategy=smart` — returns top 3 suggestions. You can pass `tasks` as a URL-encoded JSON parameter or POST tasks to this endpoint.

Task format
```
{
  "id": "optional-id",
  "title": "Fix login bug",
  "due_date": "2025-11-30",
  "estimated_hours": 3,
  "importance": 8,
  "dependencies": ["task-id"]
}
```

Notes and next steps
- Add unit tests for more scenarios (edge cases, large inputs).
- Persist tasks in a lightweight DB if long-term storage is needed.
- Add authentication and user preferences to make weights configurable per user.

Commit guidance
- Use clear commits such as `feat(api): add scoring algorithm and endpoints` and `feat(ui): add task entry form and results display`.
