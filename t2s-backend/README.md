# t2s-backend

FastAPI + PostgreSQL backend for T2S (Team Member 2 scope).
Status: Master Step 8 — Notifications implemented. See
DEVELOPMENT_PROGRESS.md for implementation and verification status.

## Comprehensive local demo data

From `t2s-backend`, use a development `.env` whose `DATABASE_URL` points to the
intended local SQLite database. Apply migrations and run the reusable seeder:

```powershell
python -m alembic upgrade head
python -m app.scripts.seed_demo_data
```

The seeder also upgrades the database before inserting data. It is idempotent
and only runs with `APP_ENV=development` and a SQLite `DATABASE_URL`. It seeds
100 leaderboard-visible synthetic student profiles (with projects,
achievements, courses, and learning activities), alongside demo accounts,
skills, learning resources, opportunities, rooms, tasks, teams, hackathons,
notifications, reminders, career guidance, and mentorship requests. The
leaderboard remains opt-in for other students.

All accounts are verified development-only demo accounts. The existing
`student.demo@example.com`, `teacher.demo@example.com`, and
`alumni.demo@example.com` addresses remain available. Additional addresses
follow `student.02.demo@example.com` through `student.10.demo@example.com`,
`teacher.02.demo@example.com` through `teacher.03.demo@example.com`, and
`alumni.02.demo@example.com` through `alumni.05.demo@example.com`.

Use the matching role password for each account:

| Role | Password |
|---|---|
| Student | `T2SDemo-Student-2026!` |
| Teacher | `T2SDemo-Teacher-2026!` |
| Alumni | `T2SDemo-Alumni-2026!` |

These credentials and all `[DEMO]` opportunities/events are for local testing
only. Opportunity records explicitly state that they are not verified real
openings and do not accept real applications.

## Technical room membership

Apply the room membership schema update with:

```powershell
python -m alembic upgrade head
```

Public rooms can be joined immediately by authenticated users. Private rooms
are hidden from discovery by default; an owner may enable discovery, but
membership still requires owner/admin approval. No additional room seeder is
required. To load the existing development demo rooms, run
`python -m app.scripts.seed_demo_data`.
