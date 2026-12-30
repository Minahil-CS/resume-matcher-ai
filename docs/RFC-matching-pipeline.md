# RFC: Smart Resume-to-Job Matching Assistant

**Status:** Proposed | **Scale:** 50,000 candidates, 5,000 active jobs | **Goal:** a ranked, explainable match, not a black-box percentage

## 1. Two-Stage Architecture

`Candidate → Skill normaliser → Stage 1: Recall (top 100) → Stage 2: Re-rank → API response`

Scoring every pair means 250 million combinations, so matching is split in two.

| Stage | Job | Method | p95 target |
|---|---|---|---|
| 1. Recall | 5,000 jobs → 100 | Inverted index (`skill → job_ids`) plus vector search on resume and job text; merge and de-duplicate | < 25 ms |
| 2. Re-rank | Score 100 jobs | Transparent weighted formula with matched and missing skills | < 125 ms |

Job embeddings and the index are built when a job is posted or edited, not at request time. Candidate embeddings are cached until the resume changes. Closed jobs are removed from both.

## 2. Canonical Skill Taxonomy

Text is lower-cased, trimmed and space-collapsed, then looked up in a versioned alias file.

| Raw variants | Canonical |
|---|---|
| Vue3, Vue.js | `vue` |
| sklearn, scikit learn | `scikit-learn` |
| Postgres, PostgreSQL | `postgresql` |
| NodeJS, node js | `node.js` |
| ReactJS, React.js | `react` |
| JS, JavaScript | `javascript` |
| ML, machine-learning | `machine-learning` |
| Amazon Web Services | `aws` |
| Python3 | `python` |
| MS Excel | `excel` |

Unknown skills are kept unchanged and logged for manual review; they are never guessed.

**Mandatory vs nice-to-have:** `required_skills` are mandatory and `preferred_skills` are optional.

| Component | Points |
|---|---|
| Required skills (matched / total) | 60 |
| Preferred skills (matched / total) | 20 |
| Text similarity | 10 |
| Experience, `min(years_exp / 5, 1)` | 10 |

If 50% or more of the required skills are missing, the score is capped at 49, so similar wording cannot hide a skill gap.

## 3. Explainable API Contract

`GET /v1/candidates/{candidate_id}/matches` returns a list of objects like this:

```json
{
  "job_id": "J014",
  "score": 61,
  "matched_required": ["python", "sql"],
  "missing_required": ["fastapi"],
  "score_breakdown": {
    "required_skills": 40,
    "preferred_skills": 10,
    "text_similarity": 7,
    "experience": 4,
    "cap_applied": false
  },
  "model_version": "rules-v1+taxonomy-v1",
  "upskilling_tip": "Build a small REST API with FastAPI to cover the missing required skill."
}
```

The breakdown components always add up to the score before any cap. Tips come from a fixed template per skill.

## 4. Anti-Leakage, Fairness and Fallback

**Chronological split:** train on January to April, validate on May, test on June, using `applied_at`. A random split would let the model learn from future decisions. Features use only information available at `applied_at`, and `shortlisted` is never an input.

**Excluded from scoring and embeddings:** name, gender, age, date of birth, graduation year, photo, city and address, and university name. These are removed from resume text before embedding. Experience is capped at 5 years to limit its use as an age proxy. Shortlist rates are compared across groups offline, where such data is lawfully available, to detect bias.

**Metrics:** Recall@100 for Stage 1; NDCG@10 for Stage 2.

## 5. Service Targets and Failure Modes

**SLO (target, to be load-tested in later weeks):** end-to-end p95 < 150 ms.

| Failure | Fallback |
|---|---|
| Embedding model fails to load or times out | Use the inverted index and rules only; similarity = 0; `model_version` = `rules-only-v1` |
| Re-ranker exceeds its time budget | Return Stage 1 order by required-skill overlap, marked as degraded |
| No recognised skills in resume | Return no score; ask the candidate to add skills |
| Index is unavailable | Return HTTP 503 with a retry message |
