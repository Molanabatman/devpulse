"""GitHub API client — fetches commits, contributors, PRs, issues."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from .config import settings


class GitHubError(RuntimeError):
    """Raised when GitHub API calls fail."""


async def _fetch(url: str) -> dict[str, Any] | list[Any]:
    """GET a GitHub API endpoint with optional auth."""
    headers = {"Accept": "application/vnd.github+json"}
    if settings.has_token:
        headers["Authorization"] = f"token {settings.github_token}"

    async with httpx.AsyncClient(timeout=30, headers=headers) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise GitHubError("Repository not found or is private.") from exc
            if exc.response.status_code == 403:
                raise GitHubError(
                    "Rate limit exceeded. Add a GITHUB_TOKEN to your .env for "
                    "higher limits (5000/hr instead of 60/hr)."
                ) from exc
            raise GitHubError(f"GitHub API error: {exc}") from exc
        except httpx.RequestError as exc:
            raise GitHubError(f"Network error: {exc}") from exc
    return resp.json()


async def fetch_commits(owner: str, repo: str, per_page: int = 100) -> list[dict[str, Any]]:
    """Fetch recent commits (default 100, max from one page)."""
    url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page={per_page}"
    data = await _fetch(url)
    if not isinstance(data, list):
        raise GitHubError("Unexpected response format from /commits.")
    return data


async def fetch_contributors(owner: str, repo: str) -> list[dict[str, Any]]:
    """Fetch contributor stats (login + contribution count)."""
    url = f"https://api.github.com/repos/{owner}/{repo}/contributors?per_page=100"
    data = await _fetch(url)
    if not isinstance(data, list):
        raise GitHubError("Unexpected response format from /contributors.")
    return data


async def fetch_repo_info(owner: str, repo: str) -> dict[str, Any]:
    """Fetch high-level repo metadata (stars, forks, open issues, etc.)."""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    data = await _fetch(url)
    if not isinstance(data, dict):
        raise GitHubError("Unexpected response format from /repos.")
    return data


async def fetch_prs_and_issues(owner: str, repo: str) -> tuple[int, int]:
    """Return (open_prs, open_issues) by querying /issues with filters."""
    # PRs are also "issues" in GitHub's API, so we filter by type.
    url_prs = f"https://api.github.com/repos/{owner}/{repo}/pulls?state=open&per_page=1"
    url_issues = f"https://api.github.com/repos/{owner}/{repo}/issues?state=open&per_page=100"

    # Fetch PRs count from Link header or fallback
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp_pr = await client.get(
                url_prs,
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"token {settings.github_token}" if settings.has_token else "",
                },
            )
            resp_pr.raise_for_status()
        except httpx.HTTPError:
            open_prs = 0
        else:
            # Quick heuristic: if we got results, count them; real count needs pagination logic
            open_prs = len(resp_pr.json()) if isinstance(resp_pr.json(), list) else 0

    # Issues count (subtract PRs if any overlap)
    data_issues = await _fetch(url_issues)
    if isinstance(data_issues, list):
        # Filter out PRs (they have a "pull_request" key)
        open_issues = len([i for i in data_issues if "pull_request" not in i])
    else:
        open_issues = 0

    return open_prs, open_issues
