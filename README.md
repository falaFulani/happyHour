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
- `GET /api/members` — list members with village and active flag (paginated).
- `GET /api/members/<id>` — get a member with village and rounds (via contributions).
- `POST /api/members` — create a new member.
- `GET /api/members/<id>/contributions` — get a member's contributions with round info (paginated).
- `GET /api/members/<id>/total` — get total contributions for a specific member.
- `GET /api/members/<id>/contribution/summary` — get contributions summary grouped by round or year (query param: `group_by=round` or `group_by=year`).
- `GET /api/members/totals` — list members with total contributions (paginated).
- `GET /api/members/by-village/<village_id>` — get all members from a specific village (query params: `page`, `per_page`, `active_only`).
- `GET /api/members/inactive` — get all inactive members (paginated, query params: `page`, `per_page`).
- `GET /api/members/top-contributors` — get top contributing members (query params: `limit`, `village_id`).
- `GET /api/members/<id>/stats` — get detailed statistics for a member (total, count, average, min/max contributions, rounds participated, last contribution date).
- `GET /api/members/search` — search members by name, village, or active status (query params: `q`, `village_id`, `active_only`, `page`, `per_page`).
- `POST /api/members/<id>/activate` — reactivate an inactive member.
- `PUT /api/members/<id>` — update a member's information (name, village_id, active status).
- `DELETE /api/members/<id>` — soft delete (deactivate) a member.
- `GET /api/members/no-contributions` — get members who have never made contributions (paginated, query params: `page`, `per_page`).
- `POST /api/members/<id>/transfer` — transfer a member to a different village (body: `village_id`).
- `GET /api/members/report` — get comprehensive report of all members with contribution stats (query params: `village_id`, `active_only`).
- `POST /api/members/bulk-activate` — activate multiple members at once (body: `member_ids` array).
- `POST /api/members/bulk-deactivate` — deactivate multiple members at once (body: `member_ids` array).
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
- All member endpoints are now implemented.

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

