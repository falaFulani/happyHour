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
- `GET /api/villages` — list villages (paginated, query params: `page`, `per_page`, `q` for search).
- `GET /api/villages/<id>` — get a single village with detailed information.
- `POST /api/villages` — create a new village.
- `PUT /api/villages/<id>` — update a village's information.
- `DELETE /api/villages/<id>` — delete a village (only if it has no members or rounds).
- `GET /api/villages/<id>/members` — get all members from a specific village (query params: `page`, `per_page`, `active_only`).
- `GET /api/villages/<id>/stats` — get detailed statistics for a village.
- `GET /api/villages/<id>/contributions` — get all contributions from members of a specific village (paginated).
- `GET /api/villages/<id>/contributions/summary` — get contribution summary for a village grouped by year or round (query param: `group_by`).
- `GET /api/villages/<id>/rounds` — get all rounds associated with a village (paginated).
- `GET /api/villages/search` — search villages by name (query params: `q`, `page`, `per_page`).
- `GET /api/villages/top-contributing` — get villages ranked by total contributions (query param: `limit`).
- `GET /api/villages/report` — get comprehensive report of all villages (query params: `village_id`, `active_only`).
- `GET /api/villages/<id>/comparison` — compare a village's performance against overall averages.
- `GET /api/rounds` — list all rounds with pagination and filters (query params: `page`, `per_page`, `village_id`, `year`, `sort_by`, `order`).
- `GET /api/rounds/<id>` — get a single round with detailed information and statistics.
- `POST /api/rounds` — create a new round.
- `PUT /api/rounds/<id>` — update a round.
- `DELETE /api/rounds/<id>` — delete a round (only if it has no contributions).
- `GET /api/rounds/<id>/contributions` — get all contributions for a specific round (query params: `page`, `per_page`, `sort_by`, `order`).
- `GET /api/rounds/<id>/stats` — get detailed statistics for a round.
- `GET /api/rounds/<id>/participants` — get all participants (members) who contributed to this round (paginated).
- `GET /api/rounds/by-year/<year>` — get all rounds for a specific year (query params: `page`, `per_page`, `village_id`).
- `GET /api/rounds/search` — search rounds by name (query params: `q`, `year`, `village_id`, `page`, `per_page`).
- `GET /api/rounds/top-performing` — get top performing rounds by total contributions (query params: `limit`, `year`, `village_id`).
- `GET /api/rounds/report` — get comprehensive report of all rounds (query params: `year`, `village_id`).
- `GET /api/rounds/<id>/comparison` — compare a round's performance against average.
- `GET /api/rounds/years` — get all years that have rounds.
- `GET /api/contributions` — list contributions with advanced filtering (query params: `page`, `per_page`, `person_id`, `round_id`, `village_id`, `year`, `min_amount`, `max_amount`, `start_date`, `end_date`, `sort_by`, `order`).
- `GET /api/contributions/<id>` — get a single contribution with full details.
- `POST /api/contributions` — create a new contribution.
- `PUT /api/contributions/<id>` — update a contribution.
- `DELETE /api/contributions/<id>` — delete a contribution.
- `POST /api/contributions/bulk` — create multiple contributions at once.
- `GET /api/contributions/stats` — get overall contribution statistics.
- `GET /api/contributions/summary` — get contribution summary with various groupings (query param: `group_by=year|month|round|village|person`).
- `GET /api/contributions/recent` — get recent contributions (query params: `limit`, `days`).
- `GET /api/contributions/largest` — get largest contributions (query params: `limit`, `village_id`, `year`).
- `GET /api/contributions/by-date-range` — get contributions within a specific date range with stats (query params: `start_date`, `end_date`).
- `GET /api/contributions/export` — export contributions data for reporting (query params: `village_id`, `year`, `round_id`).
- `GET /api/contributions/trends` — get contribution trends over time (query params: `period=daily|weekly|monthly|yearly`, `year`).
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

**Villages**
- All village endpoints are now implemented.

**Rounds**
- All round endpoints are now implemented.

**Contributions**
- All contribution endpoints are now implemented.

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

### Frontend

A complete HTML/CSS/JavaScript frontend is included in the `frontend/` directory.

**Features:**
- **Members Management**: View, search, filter, add, activate/deactivate members
- **Villages Management**: View, search, add, edit villages
- **Rounds Management**: View, search, filter, add rounds with statistics
- **Contributions Management**: View, filter, add (single or bulk), edit, delete contributions
- **Reports & Analytics**: Comprehensive dashboards with statistics and top performers

**To use the frontend:**
1. Start the Flask backend: `flask run` or `python app.py`
2. Open `frontend/index.html` in your web browser
3. Or use a local server:
   ```bash
   cd frontend
   python -m http.server 8000
   # Then open http://localhost:8000
   ```

The frontend connects to `http://localhost:5000/api` by default. To change this, edit `API_BASE_URL` in `frontend/app.js`.

### Notes
- If your IDE reports missing imports for Flask/SQLAlchemy/Pandas, ensure it is using the project venv.
- To change round dating logic (e.g., specific dates per round), adjust `utils/importer.py`.
- The frontend requires CORS to be enabled (already configured in `app.py` with Flask-CORS).

