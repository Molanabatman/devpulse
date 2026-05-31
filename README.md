# 📊 DevPulse

**GitHub repository health analytics.** Paste any public repo (owner/name) and get an instant health score, commit frequency, contributor activity, bus factor risk, and top committers.

Built to demonstrate **backend API design + data handling + clean architecture** — a complement to AI-focused projects.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## What it does

- **Health score (0–100)** based on commit frequency, contributor diversity, bus factor, stars, and recent activity.
- **Activity metrics:** commits in the last 7 and 30 days, average commits per week.
- **Bus factor:** the minimum number of contributors responsible for 50% of commits — a measure of project risk.
- **Top committers:** who's driving the most recent work (based on the last 100 commits).
- **Metadata:** stars, forks, watchers, open issues/PRs, primary language.

## Why I built it

Most "GitHub analytics" tools are bloated dashboards that take minutes to load. I wanted something **instant, focused, and API-first** — paste a repo, get the numbers, done. It also demonstrates clean backend architecture: separation of concerns (config, client, analytics, routes), async I/O, defensive error handling, and a provider-client pattern that's easy to extend (could add GitLab, Bitbucket, etc.).

## How it works

```
User input ──▶ FastAPI route ──▶ GitHub API client ──▶ Analytics engine ──▶ JSON response ──▶ UI
                                  (fetch commits,        (compute health,
                                   contributors,          bus factor,
                                   repo metadata)         activity trends)
```

The GitHub client is isolated — the analytics layer never touches HTTP. The health score is a weighted heuristic (activity 40%, contributors 30%, bus factor 20%, popularity 15%, recency 15%) — tunable for different use cases.

## Tech stack

| Layer | Choice |
|-------|--------|
| Backend | Python, FastAPI, httpx (async) |
| Data | GitHub REST API v3 |
| Frontend | Vanilla HTML/CSS/JS (zero build step) |

## Quick start

**Prerequisites:** Python 3.11+

```bash
# 1. Clone & enter
git clone https://github.com/Molanabatman/devpulse.git
cd devpulse

# 2. Create a virtual environment & install
python -m venv .venv
source .venv/Scripts/activate    # Windows (Git Bash)
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt

# 3. (Optional) Add a GitHub token for higher rate limits
cp .env.example .env
# Edit .env and add your token (scope: public_repo)
# Without it: 60 requests/hour. With it: 5000/hour.

# 4. Run
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** and analyze any public repo.

## Project structure

```
app/
  config.py          # env-driven settings
  github_client.py   # GitHub REST API client (async)
  analytics.py       # health score computation + metrics
  main.py            # FastAPI routes + static serving
static/
  index.html         # UI
  style.css          # dark, responsive design
  app.js             # fetch + render
```

## Roadmap

- [ ] Historical trends (track a repo over time)
- [ ] Batch mode (compare multiple repos)
- [ ] Support for private repos (OAuth flow)
- [ ] PDF/CSV export

## License

MIT — free to use, learn from, and build on.
