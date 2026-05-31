"""Compute repository health metrics from GitHub API data."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from . import github_client


def _parse_commit_date(commit: dict[str, Any]) -> datetime | None:
    """Extract commit date from GitHub API response."""
    try:
        date_str = commit["commit"]["author"]["date"]
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except (KeyError, ValueError):
        return None


def _bus_factor(contributors: list[dict[str, Any]]) -> int:
    """Bus factor: minimum number of contributors responsible for 50% of commits."""
    if not contributors:
        return 0
    total = sum(c.get("contributions", 0) for c in contributors)
    if total == 0:
        return 0

    sorted_contribs = sorted(
        contributors, key=lambda c: c.get("contributions", 0), reverse=True
    )
    cumulative = 0
    for i, c in enumerate(sorted_contribs, start=1):
        cumulative += c.get("contributions", 0)
        if cumulative >= total * 0.5:
            return i
    return len(contributors)


async def analyze_repo(owner: str, repo: str) -> dict[str, Any]:
    """Fetch and compute health metrics for a GitHub repo."""
    # Fetch data in parallel
    repo_info, commits, contributors = await github_client.fetch_repo_info(owner, repo), \
                                       await github_client.fetch_commits(owner, repo, per_page=100), \
                                       await github_client.fetch_contributors(owner, repo)

    # Try fetching PR/issue counts (can fail gracefully)
    try:
        open_prs, open_issues = await github_client.fetch_prs_and_issues(owner, repo)
    except Exception:
        open_prs, open_issues = 0, 0

    # --- Parse commits ---
    now = datetime.now(timezone.utc)
    commit_dates = [d for c in commits if (d := _parse_commit_date(c)) is not None]

    # Commit frequency (last 30 days)
    thirty_days_ago = now - timedelta(days=30)
    recent_commits = [d for d in commit_dates if d >= thirty_days_ago]
    commits_last_30d = len(recent_commits)

    # Commit frequency (last 7 days)
    seven_days_ago = now - timedelta(days=7)
    commits_last_7d = len([d for d in commit_dates if d >= seven_days_ago])

    # Average commits per week (from available data)
    if commit_dates:
        oldest = min(commit_dates)
        days_span = (now - oldest).days or 1
        avg_commits_per_week = (len(commit_dates) / days_span) * 7
    else:
        avg_commits_per_week = 0.0

    # Top committers (by frequency in recent 100 commits)
    committer_logins = [
        c.get("author", {}).get("login") or c.get("commit", {}).get("author", {}).get("name", "Unknown")
        for c in commits
    ]
    top_committers = [
        {"login": login, "commit_count": count}
        for login, count in Counter(committer_logins).most_common(5)
    ]

    # --- Contributors & bus factor ---
    total_contributors = len(contributors)
    bus_factor_score = _bus_factor(contributors)

    # --- Repo metadata ---
    stars = repo_info.get("stargazers_count", 0)
    forks = repo_info.get("forks_count", 0)
    watchers = repo_info.get("watchers_count", 0)
    open_issues_total = repo_info.get("open_issues_count", 0)  # includes PRs
    language = repo_info.get("language", "Unknown")
    created_at = repo_info.get("created_at", "")
    updated_at = repo_info.get("updated_at", "")

    # --- Health score (0-100, simple heuristic) ---
    # More commits = healthier, more contributors = better, lower bus factor = riskier
    health_score = min(100, int(
        (commits_last_30d / 10) * 20 +              # up to 20 pts for activity
        min(total_contributors / 5, 1) * 30 +       # up to 30 pts for contributor count
        (1 - min(bus_factor_score / total_contributors if total_contributors else 1, 1)) * 20 +  # bus factor risk
        min(stars / 100, 1) * 15 +                  # up to 15 pts for popularity
        (1 if commits_last_7d > 0 else 0) * 15      # 15 pts if active in last week
    ))

    return {
        "owner": owner,
        "repo": repo,
        "url": f"https://github.com/{owner}/{repo}",
        "health_score": health_score,
        "activity": {
            "commits_last_7d": commits_last_7d,
            "commits_last_30d": commits_last_30d,
            "avg_commits_per_week": round(avg_commits_per_week, 1),
        },
        "contributors": {
            "total": total_contributors,
            "bus_factor": bus_factor_score,
            "top_committers": top_committers,
        },
        "metadata": {
            "stars": stars,
            "forks": forks,
            "watchers": watchers,
            "open_issues": open_issues,
            "open_prs": open_prs,
            "language": language,
            "created_at": created_at,
            "updated_at": updated_at,
        },
    }
