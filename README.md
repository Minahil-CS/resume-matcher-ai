# resume-matcher-ai

Week 1: project setup and a reproducible synthetic dataset. No API keys, CPU only.

## Setup (Python 3.12+)

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```
3. Generate data and run tests:
   ```bash
   python -m matcher.data_gen
   pytest
   ```

Expected output:
```
candidates: 300 rows
jobs: 80 rows
outcomes: 1200 rows
```

## Data (`data/synthetic/`)

| File | Fields |
|---|---|
| candidates.jsonl | candidate_id, city, years_exp, raw_skills, resume_text |
| jobs.jsonl | job_id, title, required_skills, preferred_skills, created_at |
| outcomes.jsonl | candidate_id, job_id, applied_at, shortlisted |

- Fixed seed (42) and fixed date window (Jan to Jun 2026), so output is byte-identical between runs.
- Deliberate messiness: mixed casing, trailing spaces, aliases (`Node.js` / `NodeJS`), sparse and fresh-graduate profiles.
- `shortlisted` probability rises with skill overlap and experience. All data is synthetic.
