from matcher.ranking.hybrid_matcher import score_match

JOB = {"required_skills": ["python", "fastapi", "sql"], "preferred_skills": ["docker"],
       "min_years": 1, "description": "Python FastAPI SQL developer. Docker is a plus."}


def test_full_match_scores_high():
    result = score_match("Python, FastAPI, SQL and Docker developer", 2, JOB)
    assert result["score"] > 85 and result["missing_required"] == []


def test_mandatory_cap():
    result = score_match("Python Docker developer. SQL-free FastAPI-less.", 5, {**JOB, "required_skills": ["java", "kotlin", "scala"]})
    assert result["score"] <= 55.0


def test_cap_applies_when_score_would_exceed_it():
    config = {"weights": {"mandatory": 0.0, "preferred": 0.5, "similarity": 0.0, "experience": 0.5},
              "cap": {"min_mandatory_coverage": 0.5, "max_score": 55.0}}
    result = score_match("Docker", 3, JOB, config)
    assert result["cap_applied"] and result["score"] == 55.0


def test_bounds_and_determinism():
    for resume in ["", "the and of", "Python FastAPI SQL Docker " * 50]:
        first = score_match(resume, 10, JOB)
        assert 0.0 <= first["score"] <= 100.0
        assert first == score_match(resume, 10, JOB)


def test_job_skill_spelling_is_normalised():
    job = {**JOB, "required_skills": ["Python", "Vue.js"]}
    assert score_match("python and vue", 1, job)["missing_required"] == []
