"""Build the frozen synthetic golden set (8 jobs x 15 candidates)."""
import hashlib
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "golden"

# family, title, required (core first), preferred, other stack
JOBS = [
    ("AI/ML", "Machine Learning Engineer", ["Python", "Scikit-learn", "Pandas"], ["Docker", "PyTorch"], ["Java", "Excel", "Tableau"]),
    ("AI/ML", "NLP Engineer", ["Python", "NLP", "PyTorch"], ["FastAPI", "LLM"], ["R", "Excel", "Power BI"]),
    ("Backend", "Python Backend Developer", ["Python", "FastAPI", "SQL"], ["Docker", "Redis"], ["Java", "Spring Boot", "MySQL"]),
    ("Backend", "Node Backend Developer", ["Node.js", "Express", "MongoDB"], ["Docker", "TypeScript"], ["PHP", "MySQL", "Linux"]),
    ("Frontend", "React Developer", ["React", "JavaScript", "CSS"], ["TypeScript", "Git"], ["Angular", "Java", "HTML"]),
    ("Frontend", "Vue Developer", ["Vue.js", "JavaScript", "HTML"], ["Tailwind", "Git"], ["React", "PHP", "Bootstrap"]),
    ("Data", "Data Analyst", ["SQL", "Excel", "Power BI"], ["Python", "Tableau"], ["Java", "Android", "Git"]),
    ("Data", "Data Engineer", ["Python", "SQL", "Spark"], ["Airflow", "AWS"], ["C#", ".NET", "Azure"]),
]


def build() -> list[dict]:
    rng = random.Random(42)
    rows = []
    for n, (family, title, req, pref, other) in enumerate(JOBS, 1):
        job = {"job_id": f"G{n}", "family": family, "title": title, "required_skills": req,
               "preferred_skills": pref, "min_years": 1,
               "description": f"{title} needed. Must know {', '.join(req)}. Nice to have {', '.join(pref)}. Build and maintain production projects."}
        profiles = []
        for i in range(3):
            sparse = i == 0
            profiles.append((3, req + rng.sample(pref, 1), sparse, False))
            profiles.append((2, req[:1] + rng.sample(req[1:], 1), sparse, False))
            profiles.append((1, req[:1] + other[1:2], sparse, False))
        profiles += [(0, other + pref[:1], False, True)] * 4
        profiles += [(0, ["Communication", "MS Word"], False, False)] * 2
        for i, (label, skills, sparse, hard) in enumerate(profiles, 1):
            names = [s.lower() if rng.random() < 0.3 else s for s in rng.sample(skills, len(skills))]
            years = 0 if sparse else rng.randint(1, 4)
            if sparse:
                text = f"Fresh graduate. {', '.join(names)}."
            elif hard:
                text = f"{title} with {years} years. Built {title} production projects using {', '.join(names)}."
            else:
                text = f"Developer with {years} years. Worked on {rng.choice(['a university', 'a client', 'an internship'])} project using {', '.join(names)}."
            rows.append({"job": job, "candidate_id": f"G{n}-{i:02d}", "resume_text": text,
                         "years_exp": years, "label": label, "sparse": sparse, "hard_negative": hard})
    return rows


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(r, sort_keys=True) + "\n" for r in build()).encode()
    (OUT / "golden_v1.jsonl").write_bytes(body)
    (OUT / "golden_v1.sha256").write_bytes((hashlib.sha256(body).hexdigest() + "\n").encode())
    print("rows:", body.count(b"\n"))
