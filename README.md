<p align="center">
  <img src="assets/banner.svg" alt="Jobs Board: a job tracker that fills itself every morning" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white&labelColor=1e2a5a" alt="Python 3.13">
  <img src="https://img.shields.io/badge/Database-Postgres-e0913a?logo=postgresql&logoColor=white&labelColor=1e2a5a" alt="Postgres">
  <img src="https://img.shields.io/badge/Backend-Supabase-3ecf8e?logo=supabase&logoColor=white&labelColor=1e2a5a" alt="Supabase">
  <img src="https://img.shields.io/badge/Hosting-Vercel-a78bfa?logo=vercel&logoColor=white&labelColor=1e2a5a" alt="Vercel">
  <img src="https://github.com/IqraBaluch/jobs-board/actions/workflows/search.yml/badge.svg" alt="Daily job search">
</p>

<p align="center">
  A job tracker that <b>finds the jobs itself</b>.<br>
  A daily Python pipeline collects data engineering roles, scores them, and saves them to Postgres. A private web page tracks every application.
</p>

<p align="center">
  <img src="assets/board.png" alt="The board with sample data: jobs with fit, experience, location and status" width="100%">
</p>
<p align="center"><sub>Sample data. The live board is private.</sub></p>

## The problem

Looking for a data engineering job from Pakistan means doing the same work every day:

- Openings are **spread across many sites**, and the same job shows up more than once.
- Most "remote" jobs turn out to be **closed to people in Pakistan**, which you learn only after reading the post.
- Many ask for **far more experience** than the title suggests.
- Applications live in notes and tabs, so it's easy to **lose track of who replied**.

## The solution

| | |
|---|---|
| 🔎 **Collects daily** | Reads two job feeds, eight company career pages and funding news. |
| 🧩 **Config-driven** | Roles, skills, companies and limits live in `search/config.json`. |
| ⚖️ **Judges each job** | Checks title, years asked, skills, and whether someone in Pakistan can apply. |
| 🧹 **No duplicates** | Every job gets a stable ID, and a deleted job never comes back. |
| 🛟 **Keeps going** | If one source fails, the others still run and the board says which one failed. |
| 🔐 **Private by design** | Row Level Security lets only the owner read or change data. |
| ⏱️ **Automated** | Scheduled three times a day on GitHub Actions, so a late or skipped run is covered. Every run is logged. |

<p align="center">
  <img src="assets/architecture.svg" alt="Architecture: feeds, collect, judge, Postgres and board, driven by config.json" width="100%">
</p>

## How a job is judged

| Check | Result |
|---|---|
| Title is not a data engineering role, or is senior, lead or manager | skipped |
| Not open to Pakistan, and no visa or relocation help | skipped |
| Mentions fewer than 2 matching skills | skipped |
| Open to Pakistan, up to 3 years asked, 3 or more skills | **Good fit** |
| Other jobs that pass the filters | **Possible** |

These are simple rules, so they can be wrong. The board says so on every job.

## Success criteria

| Goal | Target | Status |
|---|---|---|
| Repeated runs | 0 duplicate jobs, proven by tests | ✅ |
| Broken source | the other sources still save, proven by tests | ✅ |
| Privacy | visitors and other accounts see nothing | ✅ |
| Cost | $0 a month on free plans | ✅ |
| Hands-free | at least one search every day without pressing anything | ⏳ first week |

## How to use it

| To do this | Do this |
|---|---|
| Review new jobs | Open **To review**. Good fits are at the top, newest first. |
| Apply | **Open to apply**, then click the job title and **Copy message**. |
| Track it | Change the status: Applied, Replied, Interview, Offer or Closed. |
| Add a job yourself | **Add a job**, fill in the form, **Save**. |
| Search right now | **Search now** opens GitHub. Press **Run workflow**. |
| Find startups | The **Startups** tab lists recently funded companies to contact. |

## Set up your own

You need free accounts on GitHub, Supabase and Vercel, and about 30 minutes.

1. Fork this repo.
2. Create a Supabase project, add your login, and run [`supabase/schema.sql`](supabase/schema.sql).
3. Put **your own** project URL and publishable key in `web/config.js`, and deploy `web/` to Vercel.
4. Add your Supabase keys as GitHub Actions secrets, and run the search.

Every click is in the **[setup guide](docs/setup.md)**.

## Change what it looks for

No Python needed. Edit `search/config.json`:

```json
{
  "searches": ["data engineer", "analytics engineer", "databricks"],
  "greenhouse_boards": ["joblogic", "adyen"],
  "skills": ["python", "sql", "pyspark"],
  "max_years": 5
}
```

Then see what it would find, without saving anything:

```bash
python search/search.py --dry-run
```

## Tests

```bash
python -m unittest discover -s search
```

They cover the judging rules, reading each feed, running twice without duplicates, and carrying on when a source fails. GitHub Actions runs them before every search, so broken code never touches the database.

## Project structure

```
jobs-board/
├── search/
│   ├── search.py          # collect, judge, save (standard library only)
│   ├── config.json        # what to look for
│   └── test_search.py
├── supabase/schema.sql    # tables and privacy rules
├── web/                   # the board: one HTML page, no build step
├── docs/setup.md          # step-by-step setup
├── .github/workflows/     # the daily schedule
└── assets/                # README images
```

## Sources

[Himalayas](https://himalayas.app), [Arbeitnow](https://www.arbeitnow.com), public Greenhouse career pages, and TechCrunch headlines. Each job from a job site links back to where it was found.

## About me

Data engineer working with Microsoft Fabric, Databricks and Snowflake (SnowPro Core certified). Portfolio: [iqra-anwar-data.vercel.app](https://iqra-anwar-data.vercel.app). Profile: [github.com/IqraBaluch](https://github.com/IqraBaluch)
