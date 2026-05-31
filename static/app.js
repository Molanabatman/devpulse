"use strict";

const $ = (id) => document.getElementById(id);

const form = $("analyzeForm");
const ownerInput = $("ownerInput");
const repoInput = $("repoInput");
const submitBtn = $("submitBtn");
const errorBox = $("errorBox");
const loading = $("loading");
const loadingText = $("loadingText");
const results = $("results");

fetch("/api/health")
  .then((r) => r.json())
  .then((d) => {
    $("statusBadge").textContent = d.authenticated ? "Authenticated" : "Anonymous (60 req/hr)";
  })
  .catch(() => { $("statusBadge").textContent = "offline"; });

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    ownerInput.value = chip.dataset.owner;
    repoInput.value = chip.dataset.repo;
    form.requestSubmit();
  });
});

$("againBtn").addEventListener("click", () => {
  results.hidden = true;
  ownerInput.value = "";
  repoInput.value = "";
  ownerInput.focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const owner = ownerInput.value.trim();
  const repo = repoInput.value.trim();
  if (!owner || !repo) return;

  errorBox.hidden = true;
  results.hidden = true;
  loading.hidden = false;
  submitBtn.disabled = true;
  loadingText.textContent = "Fetching repository data…";

  try {
    const resp = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ owner, repo }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || "Something went wrong.");
    render(data);
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.hidden = false;
  } finally {
    loading.hidden = true;
    submitBtn.disabled = false;
  }
});

function scoreColor(score) {
  if (score >= 70) return getCss("--good");
  if (score >= 40) return getCss("--warning");
  return getCss("--critical");
}
function getCss(varName) {
  return getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
}

function render(data) {
  const ring = $("ringFg");
  const circumference = 327;
  const offset = circumference - (circumference * data.health_score) / 100;
  ring.style.stroke = scoreColor(data.health_score);
  ring.style.strokeDashoffset = circumference;

  $("repoName").textContent = `${data.owner}/${data.repo}`;
  $("repoUrl").textContent = data.url;
  $("repoUrl").href = data.url;

  animateNumber($("scoreNum"), data.health_score);
  requestAnimationFrame(() => { ring.style.strokeDashoffset = offset; });

  const m = data.metadata;
  $("meta").innerHTML = [
    `<span><b>${m.language || "Unknown"}</b> language</span>`,
    `<span><b>${m.forks}</b> forks</span>`,
    `<span><b>${m.watchers}</b> watchers</span>`,
    `<span><b>${m.open_issues}</b> open issues</span>`,
    `<span><b>${m.open_prs}</b> open PRs</span>`,
  ].join("");

  const a = data.activity;
  $("commits30d").textContent = a.commits_last_30d;
  $("commits7d").textContent = a.commits_last_7d;
  $("avgCommits").textContent = a.avg_commits_per_week;

  const c = data.contributors;
  $("contributors").textContent = c.total;
  $("busFactor").textContent = c.bus_factor;
  $("stars").textContent = data.metadata.stars;

  $("committersList").innerHTML = c.top_committers
    .map(
      (tc) =>
        `<div class="committer-item"><span class="login">${escapeHtml(tc.login)}</span><span class="count">${tc.commit_count} commits</span></div>`
    )
    .join("");

  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

function animateNumber(el, target) {
  let current = 0;
  const step = Math.max(1, Math.round(target / 30));
  const tick = () => {
    current = Math.min(target, current + step);
    el.textContent = current;
    if (current < target) requestAnimationFrame(tick);
  };
  tick();
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
