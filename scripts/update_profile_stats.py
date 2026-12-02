#!/usr/bin/env python3
"""Generate self-hosted GitHub profile cards from the public REST API."""

import html
import json
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

OWNER = "rahmani143"
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[1]
COLORS = {
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "C++": "#F34B7D",
    "C": "#555555",
    "Rust": "#DEA584",
    "Shell": "#89E051",
    "PowerShell": "#012456",
    "Java": "#B07219",
    "Go": "#00ADD8",
    "Verilog": "#B2B7F8",
}


def api_json(path):
    token = os.environ.get("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-readme-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"{API}{path}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"GitHub API request failed for {path}: {error}") from error


def public_repositories():
    repositories = []
    page = 1
    while True:
        batch = api_json(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise RuntimeError("GitHub API returned an unexpected repository response")
        repositories.extend(repo for repo in batch if not repo.get("fork", False))
        if len(batch) < 100:
            return repositories
        page += 1


def card_start(title, subtitle):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img">',
        f'<title>{html.escape(title)}</title>',
        '<rect x="1" y="1" width="493" height="193" rx="8" fill="#0d1117" stroke="#30363d"/>',
        f'<text x="24" y="34" fill="#58a6ff" font-family="Verdana, sans-serif" font-size="17" font-weight="600">{html.escape(title)}</text>',
        f'<text x="24" y="55" fill="#8b949e" font-family="Verdana, sans-serif" font-size="11">{html.escape(subtitle)}</text>',
    ]


def save_svg(name, lines):
    output = ROOT / "assets" / name
    output.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(lines + ["</svg>", ""])
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as temp:
        temp.write(content)
        temp_path = Path(temp.name)
    temp_path.replace(output)


def make_overview(repositories, language_count):
    total_stars = sum(repo.get("stargazers_count", 0) for repo in repositories)
    total_forks = sum(repo.get("forks_count", 0) for repo in repositories)
    values = [
        ("Public repositories", len(repositories)),
        ("Stars", total_stars),
        ("Forks", total_forks),
    ]
    lines = card_start("GitHub Overview", "Public repositories · refreshed daily")
    for index, (label, value) in enumerate(values):
        x = 24 + index * 151
        lines.extend([
            f'<rect x="{x}" y="78" width="135" height="86" rx="6" fill="#161b22" stroke="#30363d"/>',
            f'<text x="{x + 14}" y="119" fill="#f0f6fc" font-family="Verdana, sans-serif" font-size="25" font-weight="600">{value:,}</text>',
            f'<text x="{x + 14}" y="143" fill="#8b949e" font-family="Verdana, sans-serif" font-size="11">{html.escape(label)}</text>',
        ])
    lines.append(f'<text x="24" y="182" fill="#8b949e" font-family="Verdana, sans-serif" font-size="10">{language_count} languages detected across owned repositories</text>')
    save_svg("profile-stats.svg", lines)


def make_languages(languages):
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)[:6]
    total = sum(languages.values())
    lines = card_start("Top Languages", "Based on source bytes across owned public repositories")
    if not ranked or total == 0:
        lines.append('<text x="24" y="105" fill="#8b949e" font-family="Verdana, sans-serif" font-size="13">No language data available yet</text>')
    else:
        for index, (name, amount) in enumerate(ranked):
            y = 78 + index * 18
            percent = amount * 100 / total
            width = max(2, 290 * percent / (ranked[0][1] * 100 / total))
            color = COLORS.get(name, "#8b949e")
            lines.extend([
                f'<text x="24" y="{y + 10}" fill="#c9d1d9" font-family="Verdana, sans-serif" font-size="11">{html.escape(name)}</text>',
                f'<rect x="150" y="{y}" width="290" height="8" rx="4" fill="#21262d"/>',
                f'<rect x="150" y="{y}" width="{width:.1f}" height="8" rx="4" fill="{color}"/>',
                f'<text x="465" y="{y + 8}" text-anchor="end" fill="#8b949e" font-family="Verdana, sans-serif" font-size="10">{percent:.1f}%</text>',
            ])
    save_svg("top-languages.svg", lines)


def main():
    repositories = public_repositories()
    languages = {}
    for repository in repositories:
        name = repository.get("name")
        if not name:
            continue
        for language, size in api_json(f"/repos/{OWNER}/{name}/languages").items():
            languages[language] = languages.get(language, 0) + size
    make_overview(repositories, len(languages))
    make_languages(languages)


if __name__ == "__main__":
    main()
