"""Seeded synthetic candidates, jobs and application outcomes (stdlib only).

Usage: python -m matcher.data_gen [--seed 42] [--out data/synthetic]
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

N_CANDIDATES, N_JOBS, N_APPLICATIONS = 300, 60, 1200
# Fixed window: never use datetime.now(), it would break reproducibility.
START = datetime(2026, 1, 1)
END = datetime(2026, 6, 30, 23, 59, 59)

CITIES = ["Karachi", "Lahore", "Dubai", "London", "Berlin", "Toronto", "Singapore", "Bengaluru"]

# Canonical skill -> messy spellings. Used only to create noise.
ALIASES = {
    "python": ["Python", "python ", "PYTHON", "python3"],
    "node.js": ["Node.js", "NodeJS", "nodejs", "Node"],
    "javascript": ["JavaScript", "javascript", "JS"],
    "typescript": ["TypeScript", "typescript", "TS"],
    "react": ["React", "React.js", "ReactJS"],
    "sql": ["SQL", "sql", " Sql"],
    "postgresql": ["PostgreSQL", "Postgres", "postgres "],
    "docker": ["Docker", "docker"],
    "kubernetes": ["Kubernetes", "K8s", "k8s"],
    "aws": ["AWS", "aws", "Amazon Web Services"],
    "fastapi": ["FastAPI", "Fast API", "fastapi"],
    "machine learning": ["Machine Learning", "ML", "machine-learning"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit Learn"],
    "pandas": ["Pandas", "pandas "],
    "git": ["Git", "git", "GIT"],
}

ROLES = {
    "Backend Engineer": ["python", "fastapi", "sql", "postgresql", "docker", "git", "node.js"],
    "Frontend Engineer": ["javascript", "typescript", "react", "node.js", "git"],
    "Data Scientist": ["python", "sql", "pandas", "scikit-learn", "machine learning"],
    "ML Engineer": ["python", "machine learning", "scikit-learn", "docker", "aws", "fastapi"],
    "DevOps Engineer": ["docker", "kubernetes", "aws", "git", "python"],
}


def _timestamp(rng: random.Random, low: datetime, high: datetime) -> datetime:
    return low + timedelta(seconds=rng.randint(0, int((high - low).total_seconds())))


def _messy(rng: random.Random, skill: str) -> str:
    return rng.choice(ALIASES[skill])


def generate_candidates(rng: random.Random) -> tuple[list[dict], dict[str, set[str]]]:
    """Return candidate records plus their clean skills (used for labels only)."""
    records, truth = [], {}
    for i in range(1, N_CANDIDATES + 1):
        cid = f"C{i:04d}"
        role = rng.choice(list(ROLES))
        fresh = rng.random() < 0.2
        years = 0 if fresh else rng.randint(1, 15)
        count = rng.randint(0, 2) if fresh else rng.randint(2, len(ROLES[role]))
        skills = rng.sample(ROLES[role], count)
        if not fresh and rng.random() < 0.3:  # cross-domain skill
            extra = rng.choice(sorted(set(ALIASES) - set(skills)))
            skills.append(extra)
        raw = [_messy(rng, s) for s in skills]
        if raw and rng.random() < 0.1:  # duplicate under another spelling
            raw.append(_messy(rng, rng.choice(skills)))

        if fresh and not raw:
            text = "Recent graduate looking for a first role."
        elif fresh:
            text = f"Fresh graduate. Coursework and projects with {', '.join(raw)}."
        else:
            text = f"{role} with {years} years of experience. Skills: {', '.join(raw)}."

        records.append({"candidate_id": cid, "city": rng.choice(CITIES), "years_exp": years,
                        "raw_skills": raw, "resume_text": text})
        truth[cid] = set(skills)
    return records, truth


def generate_jobs(rng: random.Random) -> tuple[list[dict], dict[str, tuple]]:
    """Return job records plus (required, preferred, created) used for labels."""
    records, truth = [], {}
    step = (END - START - timedelta(days=14)) / (N_JOBS - 1)
    for i in range(N_JOBS):
        jid = f"J{i + 1:03d}"
        title = rng.choice(list(ROLES))
        pool = ROLES[title]
        picked = rng.sample(pool, rng.randint(3, len(pool)))
        cut = rng.randint(2, min(4, len(picked)))
        required, preferred = picked[:cut], picked[cut:]
        created = START + step * i
        created = created.replace(microsecond=0)
        records.append({"job_id": jid, "title": title,
                        "required_skills": [_messy(rng, s) for s in required],
                        "preferred_skills": [_messy(rng, s) for s in preferred],
                        "created_at": created.isoformat()})
        truth[jid] = (set(required), set(preferred), created)
    return records, truth


def generate_applications(rng: random.Random, candidates: dict, jobs: dict) -> list[dict]:
    """Unique (candidate, job) pairs. City never influences the label."""
    years = {cid: info[1] for cid, info in candidates.items()}
    pairs = [(c, j) for c in candidates for j in jobs]
    records = []
    for cid, jid in rng.sample(pairs, N_APPLICATIONS):
        skills = candidates[cid][0]
        required, preferred, created = jobs[jid]
        req = len(skills & required) / len(required)
        pref = len(skills & preferred) / len(preferred) if preferred else 0.0
        probability = 0.03 + 0.65 * req + 0.15 * pref + 0.01 * min(years[cid], 10)
        applied = _timestamp(rng, created, min(created + timedelta(days=30), END))
        records.append({"candidate_id": cid, "job_id": jid, "applied_at": applied.isoformat(),
                        "shortlisted": int(rng.random() < probability)})
    records.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))
    return records


def _write_jsonl(path: Path, records: list[dict]) -> None:
    # newline="\n" keeps the bytes identical on Windows, macOS and Linux.
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")


def generate(out_dir: Path | str = "data/synthetic", seed: int = 42) -> dict[str, Path]:
    rng = random.Random(seed)  # local RNG: no hidden global state
    candidates, skills = generate_candidates(rng)
    jobs, job_truth = generate_jobs(rng)
    cand_truth = {c["candidate_id"]: (skills[c["candidate_id"]], c["years_exp"]) for c in candidates}
    applications = generate_applications(rng, cand_truth, job_truth)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, records in (("candidates", candidates), ("jobs", jobs),
                          ("applications", applications)):
        paths[name] = out / f"{name}.jsonl"
        _write_jsonl(paths[name], records)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/synthetic")
    args = parser.parse_args()
    for path in generate(args.out, args.seed).values():
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
