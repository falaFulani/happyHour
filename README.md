## HappyHour

Flask + SQLAlchemy project for managing villages, members, rounds, and contributions.

### Setup
- Python 3.13+ recommended.
- Create and activate a virtualenv, then install deps:
  ```bash
  python -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  ```
- Set Flask app env vars when running CLI:
  ```bash
  export FLASK_APP=app
  export FLASK_ENV=development
  ```

### Database & Migrations
- Configure DB in `config.py` and (optionally) `migrations/alembic.ini`.
- Initialize / run migrations:
  ```bash
  flask db init      # first time only
  flask db migrate -m "initial"
  flask db upgrade
  ```
- After model changes, run `flask db migrate` + `flask db upgrade`.

### Running the app
```bash
flask run
# or
python app.py
```

### API Endpoints (current)
- `GET /api/health` — health check.
- `GET /api/members` — list members with village and active flag.
- `GET /api/members/<id>` — get a member with village and rounds (via contributions).
- `GET /api/members/<id>/contributions` — get a member's contributions with round info.
- `GET /api/villages` — list villages.
- `GET /api/contributions` — list contributions with person/round info.
- `POST /api/contributions` — create a contribution.
- `POST /api/contributions/bulk` — create multiple contributions.
- `PUT /api/contributions/<id>` — update a contribution.
- `GET /api/rounds` — placeholder (returns 501 until implemented).
- `GET /api/reports/summary` — placeholder (returns 501 until implemented).
- `GET /api/reports/village/<name>` — placeholder (returns 501 until implemented).
- `GET /api/reports/export/excel` — placeholder (returns 501 until implemented).
- `GET /api/dashboard/overview` — placeholder (returns 501 until implemented).

### API Endpoints Summary (planned/future)

**Authentication**
- `POST /api/auth/register` — Register new user
- `POST /api/auth/login` — Login and get token

**Members**
- `GET /api/members` — List all members (with pagination/filters)
- `GET /api/members/<id>` — Get specific member
- `POST /api/members` — Create new member
- `PUT /api/members/<id>` — Update member
- `DELETE /api/members/<id>` — Deactivate member
- `GET /api/members/<id>/contributions` — Get member's contributions

**Contributions**
- `POST /api/contributions` — Record single contribution
- `POST /api/contributions/bulk` — Record multiple contributions
- `PUT /api/contributions/<id>` — Update contribution

**Rounds**
- `GET /api/rounds` — List all periods
- `GET /api/rounds/<id>` — Get specific period

**Reports & Analytics**
- `GET /api/reports/summary` — Overall summary
- `GET /api/reports/village/<name>` — Village-specific report
- `GET /api/reports/export/excel` — Export to Excel
- `GET /api/dashboard/overview` — Dashboard data

**Utilities**
- `GET /api/search` — Search across data
- `POST /api/import/excel` — Import from Excel

### Importing members/contributions
- Place your Excel file in project root as `members.xlsx` (or pass a path).
- Columns expected:
  - `name` (member name)
  - `village` (village name)
  - Contribution columns per round named like `1st`, `2nd`, `3rd`, etc. (values are amounts)
- Run:
  ```bash
  python utils/importer.py          # defaults to members.xlsx
  # or specify a path
  python utils/importer.py /path/to/file.xlsx
  ```
- Behavior:
  - Creates villages by name if missing.
  - Creates members (active=True) tied to villages.
  - For each round column with a numeric value > 0:
    - Creates/gets a `Round` (name=column, year=current year, dates=today) per village.
    - Inserts a `Contribution` for that member/round with today’s date.

### Notes
- If your IDE reports missing imports for Flask/SQLAlchemy/Pandas, ensure it is using the project venv.
- To change round dating logic (e.g., specific dates per round), adjust `utils/importer.py`.

