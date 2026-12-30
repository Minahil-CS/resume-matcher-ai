"""Seeded synthetic data generator. Run: python -m matcher.data_gen"""
import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Fixed window (never use now(): it would break reproducibility)
START = datetime(2026, 1, 1, tzinfo=timezone.utc)
END = datetime(2026, 7, 1, tzinfo=timezone.utc)

CITIES = ["Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad",
          "Multan", "Peshawar", "Quetta", "Sialkot", "Gujranwala"]

# canonical skill -> messy spellings
ALIASES = {
    "Python": ["Python", "python ", "PYTHON", "Python3"],
    "SQL": ["SQL", "sql", " Sql"],
    "Node.js": ["Node.js", "NodeJS", "node js"],
    "JavaScript": ["JavaScript", "javascript", "JS"],
    "React": ["React", "ReactJS", "react.js"],
    "Machine Learning": ["Machine Learning", "ML", "machine-learning"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit Learn"],
    "FastAPI": ["FastAPI", "fast api", "Fastapi"],
    "Docker": ["Docker", "docker "],
    "Git": ["Git", "git", "GIT"],
    "AWS": ["AWS", "Amazon Web Services", "aws"],
    "Excel": ["Excel", "MS Excel", "excel "],
}

ROLES = {
    "ML Engineer": ["Python", "Machine Learning", "scikit-learn", "SQL", "Docker"],
    "Backend Developer": ["Python", "FastAPI", "SQL", "Docker", "Git"],
    "Frontend Developer": ["JavaScript", "React", "Git", "Node.js"],
    "Full Stack Developer": ["JavaScript", "React", "Node.js", "SQL", "Git"],
    "Data Analyst": ["SQL", "Excel", "Python"],
    "Cloud Engineer": ["AWS", "Docker", "Python", "Git"],
}


def _stamp(rng, start, end):
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randrange(seconds))


def _iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_dataset(seed=42, n_candidates=300, n_jobs=80, n_outcomes=1200):
    rng = random.Random(seed)
    skills = list(ALIASES)

    candidates, truth = [], {}
    for i in range(1, n_candidates + 1):
        cid = f"C{i:04d}"
        role = rng.choice(list(ROLES))
        roll = rng.random()
        if roll < 0.10:  # sparse profile
            years, count = rng.randint(0, 2), 1
        elif roll < 0.30:  # fresh graduate
            years, count = 0, rng.randint(2, 3)
        else:
            years, count = rng.randint(1, 10), rng.randint(3, 6)
        pool = ROLES[role]
        chosen = rng.sample(pool, min(count, len(pool)))
        extras = [s for s in skills if s not in chosen]
        chosen += rng.sample(extras, max(0, count - len(chosen)))
        raw = [rng.choice(ALIASES[s]) for s in chosen]
        truth[cid] = (set(chosen), years)
        if roll < 0.10:
            text = rng.choice(["", "Looking for a job.", f"{raw[0]} learner"])
        elif years == 0:
            text = f"Fresh graduate seeking a {role} role. Skills: {', '.join(raw)}."
        else:
            text = f"{role} with {years} years of experience in {', '.join(raw)}."
        candidates.append({"candidate_id": cid, "city": rng.choice(CITIES),
                           "years_exp": years, "raw_skills": raw,
                           "resume_text": text})

    jobs, job_info = [], {}
    for i in range(1, n_jobs + 1):
        jid = f"J{i:03d}"
        title = rng.choice(list(ROLES))
        required = rng.sample(ROLES[title], rng.randint(2, 3))
        preferred = rng.sample([s for s in skills if s not in required], rng.randint(1, 3))
        created = _stamp(rng, START, END - timedelta(days=14))
        job_info[jid] = (set(required), set(preferred), created)
        jobs.append({"job_id": jid, "title": title, "required_skills": required,
                     "preferred_skills": preferred, "created_at": _iso(created)})

    pairs = [(c["candidate_id"], j["job_id"]) for c in candidates for j in jobs]
    outcomes = []
    for cid, jid in rng.sample(pairs, n_outcomes):
        have, years = truth[cid]
        required, preferred, created = job_info[jid]
        chance = (0.05 + 0.60 * len(have & required) / len(required)
                  + 0.15 * len(have & preferred) / len(preferred)
                  + 0.01 * years)
        outcomes.append({"candidate_id": cid, "job_id": jid,
                         "applied_at": _iso(_stamp(rng, created, END)),
                         "shortlisted": int(rng.random() < chance)})
    outcomes.sort(key=lambda o: (o["applied_at"], o["candidate_id"], o["job_id"]))

    return {"candidates": candidates, "jobs": jobs, "outcomes": outcomes}


def write_jsonl(dataset, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in dataset.items():
        body = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
        (out / f"{name}.jsonl").write_bytes(body.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/synthetic")
    args = parser.parse_args()
    dataset = generate_dataset(args.seed)
    write_jsonl(dataset, args.out)
    for name, rows in dataset.items():
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
