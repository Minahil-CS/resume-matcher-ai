"""Hybrid ranker: canonical skills + TF-IDF similarity + experience."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from matcher.taxonomy.normalizer import extract_skills

CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "ranking.json"


def load_config(path: Path = CONFIG_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), stop_words="english")


def _similarity(a: str, b: str, fitted: TfidfVectorizer | None = None) -> float:
    try:
        if fitted is None:
            # Vocabulary comes from the job only, so names and cities are ignored
            matrix = build_vectorizer().fit([b]).transform([a, b])
        else:
            matrix = fitted.transform([a, b])
    except ValueError:  # empty or stop-word-only text
        return 0.0
    return float(cosine_similarity(matrix[0], matrix[1])[0, 0])


def _canonical(skills: list[str]) -> set[str]:
    """Normalise job skills the same way as resume text."""
    found: set[str] = set()
    for skill in skills:
        found.update(extract_skills(skill)["canonical_skills"] or [skill.lower()])
    return found


def score_match(resume: str, years: float, job: dict, config: dict | None = None,
                vectorizer: TfidfVectorizer | None = None) -> dict:
    config = config or load_config()
    weights, cap = config["weights"], config["cap"]
    have = set(extract_skills(resume)["canonical_skills"])
    required = _canonical(job["required_skills"])
    preferred = _canonical(job["preferred_skills"])
    min_years = job.get("min_years", 0)

    coverage = {
        "mandatory": len(have & required) / len(required) if required else 0.0,
        "preferred": len(have & preferred) / len(preferred) if preferred else 0.0,
        "similarity": _similarity(resume, job["description"], vectorizer),
        "experience": min(max(years, 0) / min_years, 1.0) if min_years else 1.0,
    }
    # No recognised skill means no evidence: years alone must not earn points
    if not have:
        coverage = dict.fromkeys(coverage, 0.0)
    breakdown = {k: round(100 * weights[k] * v, 2) for k, v in coverage.items()}
    score = min(max(sum(breakdown.values()), 0.0), 100.0)
    capped = coverage["mandatory"] < cap["min_mandatory_coverage"] and score > cap["max_score"]
    return {
        "score": round(cap["max_score"] if capped else score, 2),
        "matched_required": sorted(have & required),
        "missing_required": sorted(required - have),
        "score_breakdown": breakdown,
        "cap_applied": capped,
    }
